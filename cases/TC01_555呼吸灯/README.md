# TC-01：555 呼吸灯板基线断言

- **需求**：「做一块锂电池供电的 555 呢吸灯板，要能 Type-C 充电」
- **验证什么**：断言工具链的正确性——期望网表编译器与热身练习已人工验证的 86 引脚网表 100% 对齐；同时作为全流程（L2）的设计契约基线

## 运行命令（L1，无需 EDA，任何装了 Python 3.12+ 的机器）

```powershell
python scripts/verify_pipeline.py audit --spec cases/TC01_555呼吸灯/spec.expected.json --netlist docs/warmup/netlist_TC01_86pin_verified.txt
```

## 预期结果

```
AUDIT PASSED: checked=86 mismatch=0 unexpected=0
退出码 0
```

## 全流程版（L2，需 Windows + 嘉立创EDA专业版 ≥4.1.118）

见主 README「全流程运行」一节：宿主 Agent 按 skill/SKILL.md 执行 规格→画板→取网表→audit，预期同为 86/86 退出码 0。

## 工件

- `spec.expected.json`：黄金规格（30 元件 / 22 网络，含元件目录 uuid）
- `catalog.json`：元件目录（真实库条目 + 引脚表，LLM 连接的硬约束）
- `../../docs/warmup/`：热身练习全套证据（含人工验证的基线网表）
