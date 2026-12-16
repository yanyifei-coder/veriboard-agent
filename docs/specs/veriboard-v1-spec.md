# VeriBoard v1 — 可验证 AI 硬件设计 Agent Skill 规格

> 状态：ready-for-agent　|　赛道：嘉立创EDA AI生态热身赛 AI Agent 赛道（Agent Skill 形态）
> 事实源：本规格 + cases/*/spec.expected.json（黄金基线）

## Problem Statement

AI Agent 生成硬件设计的产出**无法被信任**：画布 API 静默丢线（实战 26/86 根）、同名器件解析到引脚不同的变体、设计缺陷（漏滤波电容）静默通过 Schema 校验——用户拿到"看起来对"的图纸却不敢打样。官方 easyeda-cli-skill 只教"怎么操作 CLI"，没有回答"画得对不对"。从参赛者视角：AI 生成硬件缺乏可裁决的正确性验收，评审也无法低成本复跑核验。

## Solution

VeriBoard：一个可安装到任意 SKILL.md 兼容宿主（DSH / Claude Code / Codex / Qwen Code…）的 **Agent Skill**。宿主 Agent 按工作流执行：**需求澄清对齐（Stage 0）→ 设计规格（Stage 1）→ 确定性画板（Stage 2）→ 断言裁决（Stage 3）→ PCB 与制造文件导出（Stage 4）**。规格 JSON 是唯一事实源；每份产出经确定性断言矩阵裁决——规格级设计规则（DR1-5）、关键指标复验（M1-4）、网表逐引脚审计、DRC + 飞线归零——**退出码即验收**，验收脚本随仓库开源、评委一键复跑。同一 Skill 在多宿主/多模型横向实测，运行记录留痕。

## User Stories

1. As 参赛评委, I want 一条命令复跑断言并以退出码判定, so that 不装 EDA 也能核验工具链正确性
2. As 参赛评委, I want 每个案例的 README 写明安装步骤、运行命令与预期结果, so that 快速对照核验
3. As 参赛评委, I want 与官方 skill 的差异对照表, so that 判断增量价值而非复刻
4. As 硬件创客, I want 一句话需求生成可打样的完整工程（原理图/PCB/BOM/Gerber）, so that 不精通 EDA 也能出板
5. As 硬件创客, I want 断言失败时输出逐引脚差异明细, so that 精确知道哪里画错
6. As 硬件创客, I want Stage 0 槽位澄清提问不超过 5 个且全带推荐默认值, so that 对齐意图但不被问烦
7. As 硬件创客, I want 未回答的槽位进入假设台账, so that 默认决策不静默发生
8. As 硬件工程师, I want 需求基线带 R 编号并贯穿规格与断言报告, so that 变更与缺陷可追溯
9. As 硬件工程师, I want 规格级设计规则（储能/去耦/下拉/保护链/NC 悬空）在画板前拦截缺陷, so that 漏电容类错误不进 EDA
10. As 硬件工程师, I want 关键指标复验（充电电流/载波频率/呼吸周期/LED 电流）, so that 增量改版后受影响指标仍在规格内
11. As 硬件工程师, I want 网表逐引脚断言, so that 连接级正确性 100% 机器裁决
12. As 硬件工程师, I want 增量改版的约束冻结检查（基线连接 0 回归）, so that 改 LED 数量不会误伤保护电路
13. As 多模型评测者, I want 同一 Skill 在不同宿主/模型上运行相同案例, so that 横向对比公平可比
14. As 多模型评测者, I want 统一的运行记录模板（模型版本/命令/断言输出/日志）, so that 赛事"每家注明模型名称及版本"合规
15. As 宿主 Agent, I want SKILL.md 工作流规范（阶段闸门 + 出口条件）, so that 任何 SKILL.md 兼容宿主都能执行
16. As 宿主 Agent, I want 预置元件目录（真实库 uuid + 引脚表）作为连接硬约束, so that 选型与连线不幻觉
17. As 宿主 Agent, I want 画板 JS 渲染器（规格→invoke 脚本）, so that 不必记忆 EDA API 细节
18. As 宿主 Agent, I want CLI 调用助手（文件重定向 + 输出落定等待）, so that 启动器延迟不误判为失败
19. As 开发者, I want 黄金基线裁决测试（规格↔人工验证网表 100% 对齐）, so that 断言器自身可信
20. As 开发者, I want 自愈演示案例（破坏→检出→修复→转绿）, so that 静默丢线防线可见可证
21. As 开发者, I want pytest 覆盖规格校验/编译器/审计器的边界, so that 重构安全
22. As 开发者, I want 故障知识库（变体/丢线/枚举传值/启动器延迟）封装进脚本护栏, so that 踩过的坑不再踩
23. As 项目负责人, I want 从立项起真实连续的 commit 记录, so that 赛事合规
24. As 项目负责人, I want 需求基线直接转化为目标验收表, so that 评审"对照立项目标逐项核验"有据可查

## Implementation Decisions

- **交付形态**：Agent Skill（宿主 Agent 执行），非自研运行时——octop-harness/deepagents 路线已决策下架（启动器输出捕获/进程树/桥接注册是独立运行时的固有复杂度，宿主已解决）
- **唯一事实源**：`spec.json`（经 Schema 校验）——期望网表由规格编译而来；断言判定"画出来的 == 说好的"
- **断言矩阵（全部退出码裁判）**：`check-spec`（结构）→ `design-rules`（DR1 电源储能 / DR2 CC 下拉 5.1k±20% / DR3 去耦 / DR4 保护链 / DR5 NC 悬空）→ `metrics`（M1 充电电流 400-600mA / M2 载波 900Hz-2kHz / M3 呼吸周期 2-8s / M4 LED 电流 1-20mA，从型号名解析参数计算）→ `increment-check`（基线 0 回归 + 新增白名单）→ `audit`（网表逐引脚）→ L2 层 DRC 0 违规 + 飞线 0
- **EDA 边界单缝隙**：所有 lceda-pro 调用经 `scripts/eda_session.ps1`（文件重定向捕获 + 输出落定等待——launcher 父进程秒退、子进程延迟 15~30s 写 JSON 的实测教训）；画板 JS 由 `scripts/render_draw_js.py` 从规格渲染，经 `invoke --code-file` 执行
- **布线策略**：短桩线（30mil 按引脚朝向）+ 网络名——画布按名合并网络，禁止依赖几何连通（Source API 写导线不做连通合并的实测规避）
- **库事实护栏**：同名器件可能解析到引脚布局不同的 C 编号变体（DW01A→DW01A_C2927799），引脚坐标必须经试探放置或 SCH_SourcePin.getGeometry 实测，禁止信任库定义相对坐标
- **案例结构**：`cases/<TC>/` = SPEC.md + README.md（安装/运行/预期三节）+ catalog.json（真实库条目+引脚表）+ spec*.json + runs/<时间戳>/（spec/netlist/audit/report）
- **多模型实测记录**：`records/<宿主>-<模型>/` 统一模板（模型名称与版本、运行命令、断言输出、关键日志）——Ark 三模型（glm-5-3-flash / deepseek-v4.1-flash-1214 / doubao-seed-2.1-lite）已冒烟，glm-5-3-flash 在设计任务上过度思考（16K token 无正文）已记录
- **Stage 0 设计**（本规格新增确认）：按电路类别定义槽位 Schema，批量提问 ≤5 全带默认值，未答项入假设台账（可计算的自动计算），出口闸门 = 所有槽位已填或已显式假设；产出 R 编号需求基线
- **官方 skill 关系**：Apache-2.0 派生 + LICENSE 署名保留 + 差异对照表进 README（操作说明书 vs 工程闭环的定位声明）

## Testing Decisions

- **好测试的标准**：只测外部行为——断言管线以文件为输入、退出码为输出，不测实现细节
- **测试缝隙**：最高缝隙 = `verify_pipeline.py` CLI（全部 L1 断言共用，不新增）；唯一新缝隙 = EDA 边界（eda_session.ps1 + render_draw_js.py，收敛为单点）；LLM 边界无代码缝隙（spec.json 文件即契约）
- **已测**：pytest 20 项（规格校验/编译器/审计器边界 + 基线裁决 86/86 对齐 + 自愈演示）；设计规则与指标已在黄金规格上全绿（DR 8/8、M 4/4）
- **先例**：`scripts/verify_pipeline.py` 子命令模式；`cases/TC04/run_selfheal_demo.py` 的破坏→检出→修复→复审叙事模式
- **L2 测试**：真实画板→激活图页→Protel2 网表→audit，产物落 `runs/<时间戳>/`（spec/netlist/audit/report 四件套）

## Out of Scope

- 自研 Agent 运行时（已下架；宿主 Agent 负责编排）
- 元件目录的实时库搜索自动化（v1 用预置目录 + 会话内搜索辅助）
- 演示视频制作、PCB 交互式手工微调、SI/PI 仿真、多板/多页原理图
- 成本约束自动核算（目录单价字段为后续增强，当前以料号白名单约束）

## Further Notes

- 赛事硬门槛对照：≥3 可运行案例（TC-01/03/04 L1 已上线）✓、README 安装/运行/预期三节 ✓、真实连续 commit ✓、中文 README ✓
- 待办顺序：用户退出 EDA → TC-01 L2 端到端（规格→画板→86/86→DRC→Gerber，四件套落 runs/）→ SKILL.md 定稿（吸收 Stage 0）→ 演示视频（≥60s + 话题）
- 事故即素材：glm-5-3-flash 过度思考、DeepSeek 漏电容、静默丢线 26/86——全部转化为记录与规则，这是"可验证"叙事的实证底盘
