"""画板工具：设计规格 → 嘉立创EDA CLI 确定性执行 → 实际网表.

策略（全部来自热身练习的已验证路径）：
- 建工程（eprj3）后使用自动创建的 Board1+Schematic1_1；
- Source API 放置元件（designator 显式指定）；
- 每个引脚一根短桩线（30mil，按引脚朝向）+ 网络名 —— 画布按名合并网络；
  不需要长距离走线，不依赖几何连通（Source 写导线不做连通合并的规避）；
- 双屏障：waitForPersistReady（磁盘）+ waitForAllDocsConsistent（画布）；
- 激活图页后取 Protel2 网表，供断言层审计。
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

from .eda_session import EdaSession, EdaError


@dataclass
class DrawResult:
    project_id: str
    project_path: str | None
    session_id: str
    netlist: str
    placed: list[str]
    errors: list[str]


_BUILD_JS_TEMPLATE = r"""
const SPEC = __SPEC__;
const id = {}; // identity 填充于运行时
const out = { placed: [], errors: [], projectId: null, schematicName: null, pageName: null, path: null };

// 1) 建工程（eprj3）
const projectId = await eda.dmt_Project.createProject(
    SPEC.project.friendlyName,
    SPEC.project.name || undefined,
    undefined, undefined,
    SPEC.project.description || undefined,
    undefined, 'eprj3');
if (!projectId) { return { ok: false, error: { code: 'CREATE_FAILED', message: 'createProject 未返回 uuid' } }; }
out.projectId = projectId;
if (!(await eda.dmt_Project.waitForReady())) out.errors.push('waitForReady(timeout) after create');
let cur = await eda.dmt_Project.getCurrentProjectInfo();
if (!cur || cur.uuid !== projectId) {
    const opened = await eda.dmt_Project.openProject(projectId);
    if (!(await eda.dmt_Project.waitForReady())) out.errors.push('waitForReady(timeout) after open');
    cur = await eda.dmt_Project.getCurrentProjectInfo();
}
out.path = cur && cur.path ? cur.path : null;

// 2) 使用自动创建的原理图（4.1.128 createProject 自带 Board1+Schematic1_1+P1）
const schs = await eda.dmt_Schematic.getAllSchematicsInfo();
const sch = (schs || []).find(s => s.parentBoardName !== undefined && s.parentBoardName !== null) || (schs || [])[0];
if (!sch) return { ok: false, error: { code: 'NO_SCHEMATIC', message: '工程内无原理图' } };
out.schematicName = sch.name;
const page = (sch.page || [])[0];
out.pageName = page ? page.name : null;
const ID = { projectId: projectId, schematicName: sch.name, pageName: out.pageName };

// 3) 放置元件
const lib = SPEC.libraryUuid || '0819f05c4eef4c71ace90d822a990e87';
for (const c of SPEC.components) {
    const r = await eda.sch_SourcePrimitiveComponent.add({
        projectId: ID.projectId, schematicName: ID.schematicName, pageName: ID.pageName,
        libraryUuid: c.libraryUuid || lib, name: c.libName, x: c.x, y: c.y, designator: c.designator
    });
    if (!r.ok) out.errors.push('place ' + c.designator + ': ' + r.error.code);
    else out.placed.push(c.designator);
}

// 4) 引脚网络映射（designator-pinNumber -> net）
const pinNet = {};
for (const n of SPEC.nets) for (const m of n.members) pinNet[m] = n.name;

// 5) 逐元件取绝对引脚几何，生成短桩线 + 网络名
const comps = await eda.sch_PrimitiveComponent.getAll();
const pidOf = {};
for (const c of comps) { try { pidOf[c.getState_Designator()] = c.getState_PrimitiveId(); } catch (e) {} }
for (const c of SPEC.components) {
    const pid = pidOf[c.designator];
    if (!pid) { out.errors.push('no primitiveId for ' + c.designator); continue; }
    const g = await eda.sch_SourcePin.getGeometry(Object.assign({}, ID, { primitiveId: pid }));
    if (!g.ok) { out.errors.push('pins ' + c.designator + ': ' + g.error.code); continue; }
    for (const p of g.value || []) {
        const key = c.designator + '-' + p.pinNumber;
        const net = pinNet[key];
        if (!net) continue; // NC 引脚悬空
        let dx = 0, dy = 0;
        if (p.side === 'left') dx = -30; else if (p.side === 'right') dx = 30;
        else if (p.side === 'top') dy = 30; else dy = -30;
        const w = await eda.sch_PrimitiveWire.create([p.x, p.y, p.x + dx, p.y + dy], net);
        if (!w) out.errors.push('stub ' + key + ': create null');
    }
}

// 6) 双屏障
const persist = await eda.sch_SourceDocument.waitForPersistReady({ projectId: projectId });
const consistent = await eda.sch_Document.waitForAllDocsConsistent({ timeoutMs: 60000 });
out.persist = persist && persist.ok === false ? JSON.stringify(persist.error) : 'ok';
out.consistent = consistent && consistent.ok === false ? JSON.stringify(consistent.error) : 'ok';
return { ok: true, value: out };
"""


def draw_spec(
    session: EdaSession, spec: dict[str, Any], timeout_s: int = 600
) -> DrawResult:
    """在 EDA 中按规格画板（新建工程），返回放置结果与实际网表."""
    js = _BUILD_JS_TEMPLATE.replace("__SPEC__", json.dumps(spec, ensure_ascii=False))
    value = session.invoke_code(js, timeout_s=timeout_s)
    if not isinstance(value, dict) or value.get("ok") is not True:
        err = (value or {}).get("error", {}) if isinstance(value, dict) else {}
        raise EdaError(str(err.get("code", "DRAW_FAILED")), str(err.get("message", ""))[:300], detail=value)
    inner = value.get("value", {}) or {}

    # 激活图页后取网表（网表仅对已打开并激活的文档有效）
    page_uuid_js = (
        "const pages = await eda.dmt_Schematic.getAllSchematicPagesInfo();\n"
        "const tabId = await eda.dmt_EditorControl.openDocument(pages[0].uuid);\n"
        "await eda.dmt_EditorControl.waitForDocumentReady(tabId, 60000);\n"
        "await new Promise(res => eda.sys_Timer.setTimeoutTimer('nl-' + Math.random(), 1500, res));\n"
        "const nl = await eda.sch_Netlist.getNetlist('Protel2');\n"
        "return { ok: true, value: nl === undefined ? '' : nl };"
    )
    nl_value = session.invoke_code(page_uuid_js, timeout_s=180)
    netlist = nl_value if isinstance(nl_value, str) else ""

    return DrawResult(
        project_id=str(inner.get("projectId", "")),
        project_path=inner.get("path"),
        session_id=session.session_id or "",
        netlist=netlist,
        placed=list(inner.get("placed", [])),
        errors=list(inner.get("errors", [])),
    )
