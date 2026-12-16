# 运行记录：火山引擎 Ark · glm-5-3-flash

- 模型名称与版本：glm-5-3-flash（火山引擎 Ark，OpenAI 兼容端点 ark.cn-beijing.volces.com/api/coding/v3）
- 宿主环境：octop-harness 1.0.15（已废弃路线，记录保留）/ 原始 requests 冒烟
- 运行命令：POST /chat/completions {model, messages, max_tokens}
- 断言输出：**部分通过**
  - 单轮对话冒烟：PASS（finish=stop，推理 89tok + 正文）
  - 设计规格生成：**FAIL（模型行为）**——16K token 全部消耗于推理链、正文为空（finish=length），且 thinking 参数不可关闭
- 结论：该模型在此提示词上存在过度思考病理；不作为规格生成主力，保留于矩阵作对比样本
- 关键日志：usage.completion_tokens_details.reasoning_tokens=16384（截断于预算）
