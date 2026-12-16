"""期望网表编译：Spec → {引脚: 网络名}."""

from __future__ import annotations

from .spec_schema import Spec, SpecError


def compile_expected_netlist(spec: Spec) -> dict[str, str]:
    """编译规格为期望网表映射.

    - 一个引脚只能属于一个网络（Spec.pin_to_net 保证）；
    - NC 引脚（不在任何网络中）天然悬空，不产生条目。
    """
    mapping = spec.pin_to_net()
    if not mapping:
        raise SpecError("规格未定义任何网络连接")
    return mapping
