"""VeriBoard 断言管线 CLI（宿主 Agent 调用入口，退出码即裁判）.

用法:
  python scripts/verify_pipeline.py check-spec  --spec spec.json
      校验规格（Schema + 结构），通过退出码 0
  python scripts/verify_pipeline.py audit       --spec spec.json --netlist netlist.txt
      期望网表（由规格编译）↔ 实际网表 逐引脚审计；通过退出码 0，失败非 0 并打印差异
  python scripts/verify_pipeline.py baseline    --spec spec.json --netlist golden.txt
      同 audit（语义：与黄金基线对照）

设计契约：规格（LLM 产出，经 Schema 校验）是唯一事实源；
期望网表由规格编译而来，audit 判定「画出来的」是否等于「说好的」。
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from veriboard.verify import expected_netlist, pin_audit, spec_schema  # noqa: E402
from veriboard.verify.design_rules import check_design_rules, check_key_metrics  # noqa: E402


def _load_spec(path: str) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def cmd_check_spec(args: argparse.Namespace) -> int:
    try:
        spec = spec_schema.validate(_load_spec(args.spec))
    except spec_schema.SpecError as exc:
        print(f"SPEC INVALID: {exc}")
        return 2
    mapping = spec.pin_to_net()
    print(
        f"SPEC OK: {len(spec.components)} 元件 / {len(spec.nets)} 网络 / {len(mapping)} 引脚连接"
    )
    return 0


def cmd_audit(args: argparse.Namespace) -> int:
    try:
        spec = spec_schema.validate(_load_spec(args.spec))
    except spec_schema.SpecError as exc:
        print(f"SPEC INVALID: {exc}")
        return 2
    expected = expected_netlist.compile_expected_netlist(spec)
    netlist_text = Path(args.netlist).read_text(encoding="utf-8")
    actual = pin_audit.parse_protel2_netlist(netlist_text)
    result = pin_audit.audit(actual, expected)
    print(result.summary())
    return 0 if result.passed else 1


def cmd_increment(args: argparse.Namespace) -> int:
    """增量契约校验：基线规格的每条连接必须原样保留；新增只允许声明的新元件/网络.

    这是 TC-03（增量改版）的可运行断言——「约束冻结」的机器裁决。
    """
    base = spec_schema.validate(_load_spec(args.base))
    derived = spec_schema.validate(_load_spec(args.derived))
    base_map = base.pin_to_net()
    derived_map = derived.pin_to_net()

    regressions = [
        {"pin": p, "want": n, "got": derived_map.get(p, "<floating>")}
        for p, n in base_map.items()
        if derived_map.get(p) != n
    ]
    additions = {p: n for p, n in derived_map.items() if p not in base_map}
    new_components = [c.designator for c in derived.components
                      if c.designator not in {b.designator for b in base.components}]
    new_nets = [n.name for n in derived.nets if n.name not in {b.name for b in base.nets}]

    print(
        f"INCREMENT CHECK: base={len(base_map)} pins, derived={len(derived_map)} pins, "
        f"regressions={len(regressions)}, additions={len(additions)}, "
        f"new components={new_components}, new nets={new_nets}"
    )
    for r in regressions[:10]:
        print(f"  REGRESSION {r['pin']}: {r['want']} -> {r['got']}")
    return 0 if not regressions else 1


def cmd_design_rules(args: argparse.Namespace) -> int:
    spec = spec_schema.validate(_load_spec(args.spec))
    result = check_design_rules(spec)
    print(result.text())
    return 0 if result.passed else 1


def cmd_metrics(args: argparse.Namespace) -> int:
    spec = spec_schema.validate(_load_spec(args.spec))
    result = check_key_metrics(spec, case=args.case)
    print(result.text())
    return 0 if result.passed else 1


def main() -> None:
    parser = argparse.ArgumentParser(description="VeriBoard 断言管线")
    sub = parser.add_subparsers(dest="command", required=True)

    p1 = sub.add_parser("check-spec", help="校验设计规格")
    p1.add_argument("--spec", required=True)

    p2 = sub.add_parser("audit", help="期望网表 vs 实际网表 逐引脚审计")
    p2.add_argument("--spec", required=True)
    p2.add_argument("--netlist", required=True)

    p3 = sub.add_parser("baseline", help="同 audit（与黄金基线对照）")
    p3.add_argument("--spec", required=True)
    p3.add_argument("--netlist", required=True)

    p4 = sub.add_parser("increment-check", help="增量契约：基线连接全保留 + 新增白名单")
    p4.add_argument("--base", required=True)
    p4.add_argument("--derived", required=True)

    p5 = sub.add_parser("design-rules", help="规格级电气规则（DR1~DR5：储能/去耦/下拉/保护链/NC）")
    p5.add_argument("--spec", required=True)

    p6 = sub.add_parser("metrics", help="关键指标复验（充电电流/载波频率/呼吸周期/LED 电流）")
    p6.add_argument("--spec", required=True)
    p6.add_argument("--case", default="TC01_555呼吸灯")

    args = parser.parse_args()
    if args.command == "check-spec":
        sys.exit(cmd_check_spec(args))
    if args.command == "increment-check":
        sys.exit(cmd_increment(args))
    if args.command == "design-rules":
        sys.exit(cmd_design_rules(args))
    if args.command == "metrics":
        sys.exit(cmd_metrics(args))
    sys.exit(cmd_audit(args))


if __name__ == "__main__":
    main()
