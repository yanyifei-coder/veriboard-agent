"""设计规格（Design Spec）结构与校验.

规格是 LLM 的产出物与整个断言链的锚点：

{
  "project": {"friendlyName": "...", "name": "breathing-555-led", "description": "..."},
  "board": {"width_mm": 45, "height_mm": 35},
  "components": [
    {"designator": "U1", "libName": "TP4056_C382139",
     "symbolUuid": "...", "libraryUuid": "...", "x": 700, "y": 400, "note": "解析变体: TP4056_C382139"}
  ],
  "nets": [
    {"name": "BAT", "members": ["U1-5", "C2-1", ...]}
  ]
}

约束：一个引脚只能属于一个网络；NC 引脚不出现（悬空）。
网络名允许 $1Nxx（EDA 自动编号）或语义名（GND/BAT/...）。
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

_DESIGNATOR_RE = re.compile(r"^[A-Za-z][A-Za-z0-9]{0,7}$")
_PIN_RE = re.compile(r"^([A-Za-z][A-Za-z0-9]{0,7})-(.+)$")


class SpecError(ValueError):
    """规格不合法（字段缺失/类型错误/引脚重复归属）."""


@dataclass
class Component:
    designator: str
    lib_name: str
    symbol_uuid: str
    library_uuid: str
    x: float
    y: float
    note: str = ""


@dataclass
class Net:
    name: str
    members: list[str] = field(default_factory=list)


@dataclass
class Spec:
    friendly_name: str
    project_name: str
    description: str
    width_mm: float
    height_mm: float
    components: list[Component]
    nets: list[Net]

    def pin_to_net(self) -> dict[str, str]:
        """编译：引脚 → 网络名；引脚重复归属直接抛错."""
        mapping: dict[str, str] = {}
        for net in self.nets:
            for member in net.members:
                if member in mapping:
                    raise SpecError(f"引脚 {member} 同时属于 {mapping[member]} 和 {net.name}")
                mapping[member] = net.name
        return mapping


def parse_pin(pin: str) -> tuple[str, str]:
    """'U1-5' → ('U1', '5')；Type-C 引脚号含字母（A5/B12）同样支持."""
    m = _PIN_RE.match(pin)
    if not m:
        raise SpecError(f"引脚格式不合法: {pin!r}（期望 位号-引脚号，如 U1-5 / J1-A5）")
    return m.group(1), m.group(2)


def validate(data: dict[str, Any]) -> Spec:
    """校验并装载规格；失败抛 SpecError（信息精确到字段）。"""
    if not isinstance(data, dict):
        raise SpecError("规格必须是 JSON 对象")
    for key in ("project", "components", "nets"):
        if key not in data:
            raise SpecError(f"缺少必填顶层字段: {key}")

    project = data["project"]
    if not isinstance(project, dict) or not str(project.get("friendlyName", "")).strip():
        raise SpecError("project.friendlyName 必填且非空")

    board = data.get("board") or {}
    try:
        width = float(board.get("width_mm", 45))
        height = float(board.get("height_mm", 35))
    except (TypeError, ValueError) as exc:
        raise SpecError("board.width_mm/height_mm 必须是数字") from exc
    if not (5 <= width <= 400 and 5 <= height <= 400):
        raise SpecError(f"板子尺寸超出 5~400mm: {width}x{height}")

    comps: list[Component] = []
    seen_des: set[str] = set()
    raw_comps = data["components"]
    if not isinstance(raw_comps, list) or not raw_comps:
        raise SpecError("components 必须是非空数组")
    for i, c in enumerate(raw_comps):
        if not isinstance(c, dict):
            raise SpecError(f"components[{i}] 必须是对象")
        des = str(c.get("designator", "")).strip()
        if not _DESIGNATOR_RE.match(des):
            raise SpecError(f"components[{i}].designator 不合法: {des!r}")
        if des in seen_des:
            raise SpecError(f"位号重复: {des}")
        seen_des.add(des)
        for req in ("libName", "symbolUuid", "libraryUuid"):
            if not str(c.get(req, "")).strip():
                raise SpecError(f"components[{i}] ({des}) 缺少 {req}")
        try:
            x, y = float(c["x"]), float(c["y"])
        except (KeyError, TypeError, ValueError) as exc:
            raise SpecError(f"components[{i}] ({des}) 缺少或非法的 x/y") from exc
        comps.append(
            Component(
                designator=des,
                lib_name=str(c["libName"]),
                symbol_uuid=str(c["symbolUuid"]),
                library_uuid=str(c["libraryUuid"]),
                x=x,
                y=y,
                note=str(c.get("note", "")),
            )
        )

    nets: list[Net] = []
    seen_net: set[str] = set()
    raw_nets = data["nets"]
    if not isinstance(raw_nets, list):
        raise SpecError("nets 必须是数组")
    for i, n in enumerate(raw_nets):
        if not isinstance(n, dict):
            raise SpecError(f"nets[{i}] 必须是对象")
        name = str(n.get("name", "")).strip()
        if not name:
            raise SpecError(f"nets[{i}] 缺少 name")
        if name in seen_net:
            raise SpecError(f"网络名重复: {name}")
        seen_net.add(name)
        members = n.get("members", [])
        if not isinstance(members, list):
            raise SpecError(f"nets[{i}] ({name}) members 必须是数组")
        for member in members:
            pin = str(member).strip()
            try:
                des, _ = parse_pin(pin)
            except SpecError as exc:
                raise SpecError(f"nets[{i}] ({name}): {exc}") from exc
            if des not in seen_des:
                raise SpecError(f"nets[{i}] ({name}) 引用未定义位号: {des}")
        nets.append(Net(name=name, members=[str(m).strip() for m in members]))

    return Spec(
        friendly_name=str(project["friendlyName"]),
        project_name=str(project.get("name", "") or "veriboard-project"),
        description=str(project.get("description", "")),
        width_mm=width,
        height_mm=height,
        components=comps,
        nets=nets,
    )


def load(data: dict[str, Any]) -> Spec:
    """validate 的别名（LLM 产出统一入口）。"""
    return validate(data)
