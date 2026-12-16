"""渲染画板 JS：spec.json → draw.js（宿主 Agent 经 lceda-pro invoke --code-file 执行）.

用法: python scripts/render_draw_js.py --spec spec.json --out draw.js
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

TEMPLATE = r"""
const SPEC = __SPEC__;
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

// 5) 逐元件取绝对引脚几何，生成短桩线 + 网络名（画布按名合并网络）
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

// 6) 双屏障（磁盘 + 画布）
const persist = await eda.sch_SourceDocument.waitForPersistReady({ projectId: projectId });
const consistent = await eda.sch_Document.waitForAllDocsConsistent({ timeoutMs: 60000 });
out.persist = persist && persist.ok === false ? JSON.stringify(persist.error) : 'ok';
out.consistent = consistent && consistent.ok === false ? JSON.stringify(consistent.error) : 'ok';
return { ok: true, value: out };
"""

NETLIST_JS = r"""
const pages = await eda.dmt_Schematic.getAllSchematicPagesInfo();
const tabId = await eda.dmt_EditorControl.openDocument(pages[0].uuid);
await eda.dmt_EditorControl.waitForDocumentReady(tabId, 60000);
await new Promise(res => eda.sys_Timer.setTimeoutTimer('nl-' + Math.random(), 1500, res));
const nl = await eda.sch_Netlist.getNetlist('Protel2');
return { ok: true, value: nl === undefined ? '' : nl };
"""


def main() -> None:
    parser = argparse.ArgumentParser(description="渲染画板 JS")
    parser.add_argument("--spec", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--netlist", action="store_true", help="改为渲染取网表 JS")
    args = parser.parse_args()
    spec = json.loads(Path(args.spec).read_text(encoding="utf-8"))
    js = NETLIST_JS if args.netlist else TEMPLATE.replace("__SPEC__", json.dumps(spec, ensure_ascii=False))
    Path(args.out).write_text(js, encoding="utf-8")
    print(f"WROTE {args.out} ({len(js)} chars)")


if __name__ == "__main__":
    main()
