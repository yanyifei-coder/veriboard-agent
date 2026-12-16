# TC-03：增量改版契约校验（LED 4 颗 → 6 颗）

- **需求**：在 TC-01 已冻结工程上追加「LED 呼吸灯从 4 颗改成 6 颗」
- **验证什么**：增量改版的**约束冻结**语义——基线 86 条连接必须原样保留（0 回归），新增只允许声明的新元件（R13/R14/LED7/LED8）与新网络（N5/N6）

## 运行命令（L1，无需 EDA）

```powershell
python scripts/verify_pipeline.py increment-check --base cases/TC01_555呼吸灯/spec.expected.json --derived cases/TC03_增量改版/spec.increment.json
```

## 预期结果

```
INCREMENT CHECK: base=86 pins, derived=94 pins, regressions=0, additions=8, new components=['R13', 'R14', 'LED7', 'LED8'], new nets=['N5', 'N6']
退出码 0
```

任何一条基线连接被改动（回归）都会以退出码 1 列出 `REGRESSION pin: want -> got`。

## 全流程版（L2，需 EDA）

宿主 Agent 在 TC-01 工程上执行增量：新增 2 路 LED 支路（OUT 总线延长）→ 画板 → 取网表 → `audit --spec spec.increment.json` → 94 引脚全部匹配 + 原网络无回归。

## 工件

- `spec.increment.json`：增量后规格（34 元件 / 24 网络 / 94 引脚）
