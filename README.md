# VeriBoard — 可验证 AI 硬件设计 Agent

> 嘉立创EDA AI驱动硬件开发工具生态热身赛 · AI Agent 赛道（Agent Skill 形态）
> 话题：#嘉立创EDA AI生态热身赛

**锚定官方灵感方向 1「许愿式硬件开发」，核心创新为可验证性闭环**：AI Agent 从一句自然语言需求自动完成元件选型、原理图绘制、PCB 布局布线与 Gerber/BOM 导出，每份产出经三层确定性验收——

1. **网表逐引脚断言** 100% 匹配（比常规 ERC/DRC 更严格，精确到每个引脚的网络归属）
2. **PCB DRC** 0 违规
3. **剩余飞线** 归零

验收脚本随本仓库开源，评委可一键复跑（退出码即裁判）。同一 Skill 在多家模型/宿主横向实测（每家附模型名称与版本、运行命令、运行记录）。

## 与官方 easyeda-cli-skill 的关系

本项目站在[官方 easyeda-cli-skill](https://github.com/easyeda/easyeda-cli-skill)（Apache-2.0）肩膀上：官方 skill 是**CLI 操作说明书**（怎么检测/调用/导出）；VeriBoard 在其上叠加官方没有的**工程闭环**——断言层（规格↔网表逐引脚裁决）、画板方法论（短桩线+网络名、变体引脚探测、静默丢线自愈）、需求澄清对齐（Stage 0）、故障知识库。详见 `docs/立项草案` 的差异对照表。

## 架构

```
宿主 Agent（DSH / Claude Code / Codex / Qwen Code …，多模型实测对象）
  └─ 按 skill/SKILL.md 工作流执行：
     Stage 0  需求澄清对齐（槽位填充 + 假设台账 + R 编号需求基线）
     Stage 1  设计规格 JSON（Schema 校验，scripts/verify_pipeline.py check-spec）
     Stage 2  确定性画板（scripts/render_draw_js.py + lceda-pro invoke）
     Stage 3  断言裁决（scripts/verify_pipeline.py audit，退出码裁判）
     Stage 4  PCB + 导出（板框/自动布局/ULTRA_FAST 布线/Gerber/BOM）
```

## 安装步骤

1. **Python 3.12+**（断言管线与测试，纯标准库，无需 pip 依赖）
2. **嘉立创EDA专业版桌面客户端 ≥4.1.118**（[下载](https://lceda.cn/page/download)；浏览器版不支持 CLI）
3. **Git**（可选，克隆仓库）
4. 可选（跑 Python 单测）：`pip install pytest`

```powershell
git clone https://github.com/yanyifei-coder/veriboard-agent.git
cd veriboard-agent
python --version   # 确认 3.12+
```

## 可运行测试案例（3 个 L1 无需 EDA，评委一键复跑）

### TC-01：555 呼吸灯板基线断言（86 引脚）

```powershell
python scripts/verify_pipeline.py audit --spec cases/TC01_555呼吸灯/spec.expected.json --netlist docs/warmup/netlist_TC01_86pin_verified.txt
```

**预期结果**：`AUDIT PASSED: checked=86 mismatch=0 unexpected=0`，退出码 0。
（期望网表编译器 ↔ 热身练习人工验证网表 100% 对齐；详见 [cases/TC01](cases/TC01_555呼吸灯/README.md)）

### TC-03：增量改版契约校验（LED 4→6 颗）

```powershell
python scripts/verify_pipeline.py increment-check --base cases/TC01_555呼吸灯/spec.expected.json --derived cases/TC03_增量改版/spec.increment.json
```

**预期结果**：`INCREMENT CHECK: base=86 pins, derived=94 pins, regressions=0, additions=8, new components=[R13, R14, LED7, LED8], new nets=[N5, N6]`，退出码 0。
（约束冻结语义：基线连接 0 回归；详见 [cases/TC03](cases/TC03_增量改版/README.md)）

### TC-04：故障注入与自愈演示（静默丢线防线）

```powershell
python cases/TC04_故障自愈/run_selfheal_demo.py
```

**预期结果**：四步叙事（破坏→检出 FAIL→按规格修复→复审 PASS），退出码 0。
（对真实故障「画布 API 静默丢线 26/86 根」的机器级防线；详见 [cases/TC04](cases/TC04_故障自愈/README.md)）

### TC-02：WS2812 幻彩灯板（L2 全流程，需 EDA）

见 [cases/TC02](cases/TC02_WS2812灯板/README.md)——非预设答案的自主设计 + Stage 0 需求澄清实战。

## 全流程运行（L2，需 Windows + 嘉立创EDA专业版）

```powershell
python -m veriboard.pipeline "做一块锂电池供电的 555 呼吸灯板，要能 Type-C 充电" --case TC01_555呼吸灯
```

预期：规格生成（Schema 校验）→ EDA 画板（30 元件/82 导线）→ 网表逐引脚断言 86/86 → DRC 0 违规 → 飞线 0 → Gerber 导出，退出码 0，报告落 `cases/TC01…/runs/<时间戳>/`。

## 已验证里程碑

- 热身练习（官方要求）：原理图 30 元件/22 网络，**网表 86/86 引脚人工验证**；PCB 自动布局布线 **DRC 0 违规、飞线 0**；Gerber/BOM 已导出（[docs/warmup](docs/warmup/)）
- 断言工具链：规格↔基线 100% 对齐裁决测试 + 20 项单测
- 多模型矩阵：Ark 端点 glm-5-3-flash / deepseek-v4.1-flash-1214 / doubao-seed-2.1-lite 实测记录（records/ 持续扩充）

## 文档

- [立项草案](docs/立项草案-VeriBoard-AI%20Agent赛道.md)（官方选题对标 + 不予立项 6 坑合规自查）
- [热身练习完整报告](docs/warmup/555呼吸灯板-热身练习报告.md)
- [skill/SKILL.md](skill/SKILL.md)：宿主 Agent 工作流规范（VeriBoard 核心交付）

## License

Apache-2.0（含官方 easyeda-cli-skill 派生声明，见 tools/）
