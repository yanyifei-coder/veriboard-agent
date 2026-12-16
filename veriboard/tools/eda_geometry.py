"""几何服务：符号引脚几何、变体探测、绝对引脚坐标.

核心教训（热身练习）：同名库器件可能解析到引脚布局不同的 C 编号变体，
布线前必须用「试探放置 → 读绝对引脚 → 删除」或 SCH_SourcePin.getGeometry
获取真实坐标，绝不信任库定义的相对坐标。
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .eda_session import EdaError, EdaSession

JS_DIR = Path(__file__).resolve().parent.parent / "_js_templates"


@dataclass(frozen=True)
class Identity:
    """Source API 寻址三元组."""

    project_id: str
    schematic_name: str
    page_name: str

    def as_dict(self) -> dict[str, str]:
        return {
            "projectId": self.project_id,
            "schematicName": self.schematic_name,
            "pageName": self.page_name,
        }


@dataclass(frozen=True)
class PinInfo:
    pin_number: str
    pin_name: str
    x: float
    y: float


def _check_source_result(value: Any, context: str) -> Any:
    """Source 方法内层结果检查：{ok: true, value} | {ok: false, error}."""
    if isinstance(value, dict) and value.get("ok") is False:
        err = value.get("error") or {}
        raise EdaError(
            str(err.get("code", "SOURCE_ERROR")), f"{context}: {err.get('message', '')}", detail=err
        )
    if isinstance(value, dict) and "value" in value:
        return value["value"]
    return value


def get_symbol_pins(session: EdaSession, symbol_uuid: str, library_uuid: str) -> list[PinInfo]:
    """库符号相对引脚坐标（getGeometry）；查无结果返回空列表."""
    code = (
        f"const g = await eda.lib_Symbol.getGeometry({json.dumps(symbol_uuid)}, "
        f"{json.dumps(library_uuid)});\n"
        "if (!g) return { ok: true, value: [] };\n"
        "return { ok: true, value: (g.pins || []).map(p => ({ num: p.pinNumber, "
        "name: p.pinName, x: p.x, y: p.y })) };"
    )
    result = _check_source_result(session.invoke_code(code), "getGeometry")
    return [PinInfo(str(p["num"]), str(p["name"]), float(p["x"]), float(p["y"])) for p in result or []]


def absolute_component_pins(session: EdaSession, identity: Identity, primitive_id: str) -> list[PinInfo]:
    """已放置器件的真实绝对引脚坐标（SCH_SourcePin.getGeometry，v4.1.91+）."""
    code = (
        (
            "const opts = Object.assign({}, __CLI_ID__, { primitiveId: __PID__ });\n"
            "const r = await eda.sch_SourcePin.getGeometry(opts);\n"
            "return r;\n"
        )
        .replace("__PID__", json.dumps(primitive_id))
        .replace("__CLI_ID__", json.dumps(identity.as_dict()))
    )
    result = _check_source_result(session.invoke_code(code), "SourcePin.getGeometry")
    return [
        PinInfo(str(p["pinNumber"]), str(p["pinName"]), float(p["x"]), float(p["y"])) for p in result or []
    ]


def probe_symbol_pins(
    session: EdaSession,
    identity: Identity,
    library_uuid: str,
    lib_name: str,
    probe_xy: tuple[float, float] = (3200.0, 1400.0),
    probe_designator_prefix: str = "TPROBE",
) -> list[PinInfo]:
    """试探放置 → 读绝对引脚 → 删除（try/finally 保证清理）.

    返回相对坐标引脚表（与 getGeometry 同构，但来自真实解析变体）。
    """
    px, py = probe_xy
    des = f"{probe_designator_prefix}{abs(hash((lib_name, identity.project_id))) % 10000:04d}"
    code = (
        (
            "const id = __ID__; const lib = __LIB__; const name = __NAME__;\n"
            "const t = await eda.sch_SourcePrimitiveComponent.add(\n"
            "    Object.assign({}, id, { libraryUuid: lib, name: name,\n"
            "      x: __PX__, y: __PY__, designator: __DES__ }));\n"
            "if (!t.ok) return t;\n"
            "const pid = t.value && (t.value.primitiveId || t.value.id);\n"
            "const g = await eda.sch_SourcePin.getGeometry(Object.assign({}, id, { primitiveId: pid }));\n"
            "let pins = [];\n"
            "if (g.ok && g.value) pins = g.value.map(p => ({ num: p.pinNumber, name: p.pinName, "
            "x: p.x - __PX__, y: p.y - __PY__ }));\n"
            "const rm = await eda.sch_SourcePrimitiveComponent.remove(\n"
            "    Object.assign({}, id, { primitiveId: pid }));\n"
            "return { ok: true, value: { pins: pins, removed: rm.ok, pid: pid } };"
        )
        .replace("__ID__", json.dumps(identity.as_dict()))
        .replace("__LIB__", json.dumps(library_uuid))
        .replace("__NAME__", json.dumps(lib_name))
        .replace("__PX__", str(px))
        .replace("__PY__", str(py))
        .replace("__DES__", json.dumps(des))
    )
    result = _check_source_result(session.invoke_code(code), "probe_symbol_pins")
    return [
        PinInfo(str(p["num"]), str(p["name"]), float(p["x"]), float(p["y"])) for p in result.get("pins", [])
    ]
