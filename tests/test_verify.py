"""断言层单元测试：规格校验、期望网表编译、Protel2 解析、逐引脚审计.

基线裁决测试：TC-01 期望规格 ↔ 热身练习已验证的 86 引脚网表（docs/warmup/）
必须 100% 匹配 —— 这是对规格反编译正确性的最终裁决。
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from veriboard.verify import expected_netlist, pin_audit, spec_schema

REPO_ROOT = Path(__file__).resolve().parent.parent
BASELINE_NETLIST = REPO_ROOT / "docs" / "warmup" / "netlist_TC01_86pin_verified.txt"
TC01_SPEC = REPO_ROOT / "cases" / "TC01_555呼吸灯" / "spec.expected.json"


@pytest.fixture
def tc01_spec_data() -> dict:
    return json.loads(TC01_SPEC.read_text(encoding="utf-8"))


@pytest.fixture
def baseline_text() -> str:
    assert BASELINE_NETLIST.exists(), f"基线网表缺失: {BASELINE_NETLIST}"
    return BASELINE_NETLIST.read_text(encoding="utf-8")


# ---- 规格校验 --------------------------------------------------------------


class TestSpecSchema:
    def test_valid_tc01_spec_loads(self, tc01_spec_data: dict) -> None:
        spec = spec_schema.validate(tc01_spec_data)
        assert len(spec.components) == 30
        assert len(spec.nets) == 22

    def test_missing_top_field_rejected(self, tc01_spec_data: dict) -> None:
        data = {k: v for k, v in tc01_spec_data.items() if k != "nets"}
        with pytest.raises(spec_schema.SpecError, match="nets"):
            spec_schema.validate(data)

    def test_duplicate_designator_rejected(self, tc01_spec_data: dict) -> None:
        data = json.loads(json.dumps(tc01_spec_data))
        data["components"].append(dict(data["components"][0]))
        with pytest.raises(spec_schema.SpecError, match="位号重复"):
            spec_schema.validate(data)

    def test_duplicate_pin_membership_rejected(self, tc01_spec_data: dict) -> None:
        data = json.loads(json.dumps(tc01_spec_data))
        data["nets"][0]["members"].append(data["nets"][1]["members"][0])
        spec = spec_schema.validate(data)
        with pytest.raises(spec_schema.SpecError, match="同时属于"):
            spec.pin_to_net()

    def test_undefined_designator_in_net_rejected(self, tc01_spec_data: dict) -> None:
        data = json.loads(json.dumps(tc01_spec_data))
        data["nets"].append({"name": "BOGUS", "members": ["XX9-1"]})
        with pytest.raises(spec_schema.SpecError, match="未定义位号"):
            spec_schema.validate(data)

    def test_board_size_bounds(self, tc01_spec_data: dict) -> None:
        data = json.loads(json.dumps(tc01_spec_data))
        data["board"]["width_mm"] = 1000
        with pytest.raises(spec_schema.SpecError, match="尺寸"):
            spec_schema.validate(data)


# ---- 期望网表编译 ----------------------------------------------------------


class TestExpectedNetlist:
    def test_compile_86_pins(self, tc01_spec_data: dict) -> None:
        spec = spec_schema.load(tc01_spec_data)
        mapping = expected_netlist.compile_expected_netlist(spec)
        assert len(mapping) == 86
        assert mapping["U1-5"] == "BAT"
        assert mapping["U4-3"] == "OUT"
        assert mapping["D1-1"] == "ND1"


# ---- Protel2 解析与审计 ----------------------------------------------------


class TestPinAudit:
    def test_parse_baseline_86_pins(self, baseline_text: str) -> None:
        mapping = pin_audit.parse_protel2_netlist(baseline_text)
        assert len(mapping) == 86, f"基线应含 86 引脚，实际 {len(mapping)}"

    def test_baseline_matches_expected_spec(self, tc01_spec_data: dict, baseline_text: str) -> None:
        """裁决测试：规格反编译 ↔ 已验证网表 100% 匹配."""
        spec = spec_schema.load(tc01_spec_data)
        expected = expected_netlist.compile_expected_netlist(spec)
        actual = pin_audit.parse_protel2_netlist(baseline_text)
        result = pin_audit.audit(actual, expected)
        assert result.passed, result.summary()

    def test_mismatch_detected(self, baseline_text: str) -> None:
        actual = pin_audit.parse_protel2_netlist(baseline_text)
        corrupted = dict(actual)
        corrupted["U1-5"] = "VBUS"  # BAT 引脚被错误接到 VBUS
        result = pin_audit.audit(corrupted, actual)
        assert not result.passed
        assert result.mismatches[0]["pin"] == "U1-5"

    def test_missing_pin_detected(self, baseline_text: str) -> None:
        actual = pin_audit.parse_protel2_netlist(baseline_text)
        actual.pop("B1-1")
        result = pin_audit.audit(actual, actual)
        # 实际缺引脚 → 期望里有、实际里没有
        expected_full = dict(actual)
        expected_full["B1-1"] = "BAT"
        result2 = pin_audit.audit(actual, expected_full)
        assert not result2.passed
        assert result2.mismatches[0]["got"] == "<floating>"
        del result, expected_full

    def test_unexpected_pin_detected(self, baseline_text: str) -> None:
        actual = pin_audit.parse_protel2_netlist(baseline_text)
        polluted = dict(actual)
        polluted["XX9-9"] = "GHOST"
        result = pin_audit.audit(polluted, actual)
        assert not result.passed
        assert result.unexpected[0]["pin"] == "XX9-9"

    def test_auto_name_equivalence(self, baseline_text: str) -> None:
        """EDA 重新编号自动网络的等价判定（allow_auto_names=True）。"""
        actual = pin_audit.parse_protel2_netlist(baseline_text)
        renamed = {}
        for pin, net in actual.items():
            renamed[pin] = f"$AUTO_{net}" if net.startswith("$1N") else net
        result = pin_audit.audit(renamed, actual, allow_auto_names=True)
        assert result.passed, result.summary()
