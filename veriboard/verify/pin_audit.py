"""Protel2 网表解析与逐引脚审计（断言裁判）."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

_NET_BLOCK = re.compile(r"\(\s*\r?\n([^\s(]+)\s*\r?\n([^)]*?)\)", re.S)
_PIN_LINE = re.compile(r"^(\S+)\s+")


@dataclass
class AuditResult:
    """逐引脚审计结果（退出码语义：passed=True → 0）."""

    passed: bool
    checked: int
    mismatches: list[dict[str, str]] = field(default_factory=list)
    unexpected: list[dict[str, str]] = field(default_factory=list)

    def summary(self) -> str:
        lines = [
            f"AUDIT {'PASSED' if self.passed else 'FAILED'}: checked={self.checked} "
            f"mismatch={len(self.mismatches)} unexpected={len(self.unexpected)}"
        ]
        for m in self.mismatches:
            lines.append(f"  MISMATCH {m['pin']}: want={m['want']} got={m['got']}")
        for u in self.unexpected:
            lines.append(f"  UNEXPECTED {u['pin']}: net={u['net']}")
        return "\n".join(lines)


def parse_protel2_netlist(text: str) -> dict[str, str]:
    """解析 Protel2 网表文本 → {引脚: 网络名}（引脚形如 'U1-5'）.

    组件段（[ ... ]）与网络段（( ... )）混合；只取网络段。
    """
    mapping: dict[str, str] = {}
    for m in _NET_BLOCK.finditer(text):
        net_name = m.group(1).strip()
        body = m.group(2)
        for line in body.splitlines():
            line = line.strip()
            if not line:
                continue
            pm = _PIN_LINE.match(line)
            if not pm:
                continue
            pin = pm.group(1)
            if "-" not in pin:
                continue
            if pin in mapping and mapping[pin] != net_name:
                # 同一引脚出现在两个网络 = 解析异常或真实短路，直接暴露
                raise ValueError(f"引脚 {pin} 同时出现在网络 {mapping[pin]} 和 {net_name}")
            mapping[pin] = net_name
    return mapping


def audit(
    actual: dict[str, str],
    expected: dict[str, str],
    allow_auto_names: bool = False,
) -> AuditResult:
    """逐引脚比对.

    allow_auto_names=True 时，期望网络名与实际 $1Nxx 之间不做严格名匹配，
    仅按成员集合等价判定（用于允许 EDA 重新编号自动网络的场景）。
    """
    mismatches: list[dict[str, str]] = []
    unexpected: list[dict[str, str]] = []
    checked = 0

    if allow_auto_names:
        # 按成员集合等价判定：网络名无关（EDA 可能重新编号自动网络 $1Nxx）
        actual_nets: dict[str, set[str]] = {}
        for pin, net in actual.items():
            actual_nets.setdefault(net, set()).add(pin)
        expected_nets: dict[str, set[str]] = {}
        for pin, net in expected.items():
            expected_nets.setdefault(net, set()).add(pin)
        actual_sets = {frozenset(pins) for pins in actual_nets.values()}
        for net, pins in expected_nets.items():
            checked += len(pins)
            if frozenset(pins) not in actual_sets:
                mismatches.append({"pin": f"[net {net}]", "want": str(sorted(pins)), "got": "missing"})
    else:
        for pin, want in expected.items():
            checked += 1
            got = actual.get(pin)
            if got != want:
                mismatches.append({"pin": pin, "want": want, "got": got if got is not None else "<floating>"})
        for pin, net in actual.items():
            if pin not in expected:
                unexpected.append({"pin": pin, "net": net})

    return AuditResult(
        passed=(not mismatches and not unexpected),
        checked=checked,
        mismatches=mismatches,
        unexpected=unexpected,
    )
