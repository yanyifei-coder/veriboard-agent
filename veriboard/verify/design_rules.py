"""规格级设计规则与关键指标复验（Stage 1 断言的 ERC 层）.

设计契约：Schema 校验只保证结构合法；本模块保证**设计本身**满足可计算的
电气规则与量化指标——官方挑战目标『闭环复验电气规则…与受影响的关键指标』
的机器实现。

规则集（全部可从规格+目录语义计算，无外部依赖）：
  DR1  每个电源网络（VBUS/BAT）至少挂 1 颗储能电容（C*）
  DR2  Type-C CC1/CC2 各接 5.1kΩ（±20%）下拉
  DR3  U1/U4 类芯片的电源引脚网络含去耦电容
  DR4  电池负极必须经保护链回 GND（B1-2 与 DW01A CSI/VSS 同网络）
  DR5  NC 引脚不得出现在任何网络（悬空）

关键指标（TC-01 拓扑可算）：
  M1  充电电流 = 1200mV / R_PROG，断言 400~600mA（默认目标 500mA）
  M2  555 载波频率 = 1.44/((Ra+2Rb)·C4)，断言 900Hz~2kHz
  M3  呼吸调制周期 = R8·C5，断言 2~8s
  M4  单路 LED 电流 = (V_OH-Vf)/R，断言 1~20mA
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

from veriboard.verify import spec_schema

POWER_NETS = {"VBUS", "BAT"}
DECOUPLING_CATALOG = ("CL21B104", "C0805X5R106", "C0805X7R103")


def _res_ohms(lib_name: str) -> float | None:
    """从 RC0805FR-07 命名解析阻值（Ω）：
    5K11/2K4 → 千位K+小数位（×1000）；10KL/470KL → 整数K（×1000）；470RL/10RL → 整数R。"""
    m = re.match(r"RC0805FR-07(.+?L)$", lib_name)
    if not m:
        return None
    code = m.group(1)
    mm = re.fullmatch(r"(\d+)K(\d*)L", code)
    if mm:
        whole, frac = mm.group(1), mm.group(2)
        return float(f"{whole}.{frac or '0'}") * 1000.0
    mm = re.fullmatch(r"(\d+)R(\d*)L", code)
    if mm:
        whole, frac = mm.group(1), mm.group(2)
        return float(f"{whole}.{frac or '0'}")
    return None


def _cap_farads(lib_name: str) -> float | None:
    """从容值三位编码解析法拉：106→10×10⁶ pF=10µF、104→100nF、103→10nF。"""
    m = re.search(r"(?:X5R|X7R|N|C|MKX5R5BB)?(\d{3})(K|J|M|C)", lib_name)
    if not m:
        return None
    code = m.group(1)
    pf = float(code[:2]) * 10.0 ** float(code[2])
    return pf * 1e-12


@dataclass
class RuleReport:
    passed: bool
    checks: list[dict] = field(default_factory=list)

    def text(self) -> str:
        lines = [f"DESIGN RULES {'PASSED' if self.passed else 'FAILED'} ({len(self.checks)} checks)"]
        for c in self.checks:
            mark = "PASS" if c["passed"] else "FAIL"
            lines.append(f"  [{mark}] {c['id']}: {c['detail']}")
        return "\n".join(lines)


def _components_by_designator(spec: spec_schema.Spec) -> dict:
    return {c.designator: c for c in spec.components}


def _pins_of_net(spec: spec_schema.Spec, net: str) -> list[tuple[str, str]]:
    out: list[tuple[str, str]] = []
    for n in spec.nets:
        if n.name == net:
            for member in n.members:
                des, pin = spec_schema.parse_pin(member)
                out.append((des, pin))
    return out


def check_design_rules(spec: spec_schema.Spec) -> RuleReport:
    checks: list[dict] = []
    comps = _components_by_designator(spec)

    def add(rule_id: str, passed: bool, detail: str) -> None:
        checks.append({"id": rule_id, "passed": passed, "detail": detail})

    def net_has_cap(net: str) -> bool:
        for des, _ in _pins_of_net(spec, net):
            c = comps.get(des)
            if c and c.lib_name.startswith(("C0805", "CL21")):
                return True
        return False

    # DR1 电源网络储能电容
    for net in sorted(POWER_NETS):
        add("DR1", net_has_cap(net), f"电源网络 {net} {'有' if net_has_cap(net) else '缺'}储能电容")

    # DR2 CC 下拉 5.1k ±20%
    for cc_net, j_pin in (("CC1", "J1-A5"), ("CC2", "J1-B5")):
        pull = None
        for des, _ in _pins_of_net(spec, cc_net):
            c = comps.get(des)
            if c and c.designator != "J1":
                r = _res_ohms(c.lib_name)
                if r:
                    pull = r
        ok = pull is not None and 4080.0 <= pull <= 6120.0
        add("DR2", ok, f"{cc_net} 下拉 {pull if pull else '缺失'}Ω（要求 5.1kΩ ±20%）")

    # DR3 主控电源去耦
    for chip, vpin in (("U1", "4"), ("U4", "8")):
        c = comps.get(chip)
        net = None
        if c:
            for n in spec.nets:
                if f"{chip}-{vpin}" in n.members:
                    net = n.name
        has = False
        if net:
            for des, _ in _pins_of_net(spec, net):
                cc = comps.get(des)
                if cc and any(cc.lib_name.startswith(d) for d in DECOUPLING_CATALOG):
                    has = True
        add("DR3", has, f"{chip} 电源网络 {net} {'含' if has else '缺'}去耦电容")

    # DR4 保护链连通（B1-2 与 DW01A CSI/VSS 同网络）
    b1_net = next((n.name for n in spec.nets if "B1-2" in n.members), None)
    dw_nets = {n.name for n in spec.nets if "U2-2" in n.members or "U2-6" in n.members}
    add("DR4", b1_net is not None and b1_net in dw_nets, f"电池负极保护链 {b1_net} ∈ {sorted(dw_nets) or '无'}")

    # DR5 NC 引脚悬空
    nc_leak = [f"{n.name}:{m}" for n in spec.nets for m in n.members if m.startswith("U2-4")]
    add("DR5", not nc_leak, "NC 引脚 U2-4 " + ("悬空" if not nc_leak else f"误接 {nc_leak}"))

    return RuleReport(passed=all(c["passed"] for c in checks), checks=checks)


@dataclass
class MetricReport:
    passed: bool
    metrics: list[dict] = field(default_factory=list)

    def text(self) -> str:
        lines = [f"KEY METRICS {'PASSED' if self.passed else 'FAILED'} ({len(self.metrics)} metrics)"]
        for m in self.metrics:
            mark = "PASS" if m["passed"] else "FAIL"
            lines.append(f"  [{mark}] {m['id']}: {m['value']}（{m['detail']}）")
        return "\n".join(lines)


def check_key_metrics(spec: spec_schema.Spec, case: str = "TC01_555呼吸灯") -> MetricReport:
    metrics: list[dict] = []
    comps = _components_by_designator(spec)
    lib_of = lambda des: comps[des].lib_name if des in comps else ""  # noqa: E731

    def add(mid: str, value: str, passed: bool, detail: str) -> None:
        metrics.append({"id": mid, "value": value, "passed": passed, "detail": detail})

    if case.startswith("TC01") or case.startswith("TC03"):
        # M1 充电电流 = 1200mV / R_PROG(kΩ) → mA
        r_prog = _res_ohms(lib_of("R3"))
        if r_prog:
            i_ma = 1200000.0 / r_prog
            add("M1 充电电流", f"{i_ma:.0f}mA", 400 <= i_ma <= 600, "400~600mA（目标 500mA，=1200mV/R3）")
        else:
            add("M1 充电电流", "?", False, "R3 阻值不可解析")

        # M2 555 载波频率
        ra, rb = _res_ohms(lib_of("R6")), _res_ohms(lib_of("R7"))
        c4 = _cap_farads(lib_of("C4"))
        if ra and rb and c4:
            f = 1.44 / ((ra + 2 * rb) * c4)
            add("M2 载波频率", f"{f:.0f}Hz", 900 <= f <= 2000, "900Hz~2kHz（=1.44/((R6+2·R7)·C4)）")
        else:
            add("M2 载波频率", "?", False, "R6/R7/C4 不可解析")

        # M3 呼吸调制周期
        r8, c5 = _res_ohms(lib_of("R8")), _cap_farads(lib_of("C5"))
        if r8 and c5:
            t = r8 * c5
            add("M3 呼吸周期", f"{t:.1f}s", 2 <= t <= 8, "2~8s（=R8·C5）")
        else:
            add("M3 呼吸周期", "?", False, "R8/C5 不可解析")

        # M4 单路 LED 电流
        r9 = _res_ohms(lib_of("R9"))
        if r9:
            i_led = (3.3 - 2.0) / r9 * 1000.0
            add("M4 LED 电流", f"{i_led:.1f}mA", 1 <= i_led <= 20, "1~20mA（≈(3.3V-Vf)/R9）")
        else:
            add("M4 LED 电流", "?", False, "R9 阻值不可解析")

    return MetricReport(passed=all(m["passed"] for m in metrics), metrics=metrics)


def check_design_rules_file(spec_path: str) -> RuleReport:
    return check_design_rules(spec_schema.validate(json.loads(Path(spec_path).read_text(encoding="utf-8"))))


def check_key_metrics_file(spec_path: str, case: str = "TC01_555呼吸灯") -> MetricReport:
    return check_key_metrics(spec_schema.validate(json.loads(Path(spec_path).read_text(encoding="utf-8"))), case)
