"""VeriBoard Agent 层：octop-harness 运行时接入.

职责划分（可验证承诺的技术根基）：
- LLM（经 octop-harness 多厂商路由）：任务分解、设计决策、产出设计规格、
  根据断言差异决定自愈策略；
- 以下工具全部确定性执行，注册进 HarnessAgentConfig.tools：
  draw_schematic / verify / pcb_flow / export（W3 起逐步接线）。

模型路由：ProviderConfig(protocol="openai")，任意 OpenAI 兼容端点
（火山 Ark / DeepSeek / GLM 开放平台 / Qwen DashScope / Kimi …）。
凭证一律走环境变量或未入库的 .env。
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent  # veriboard/agent.py -> veriboard -> repo root
ENV_FILE = REPO_ROOT / ".env"


def load_env(env_file: Path | None = None) -> dict[str, str]:
    """轻量 .env 加载（不引第三方依赖），已存在的环境变量优先."""
    env_file = env_file or ENV_FILE
    loaded: dict[str, str] = {}
    if env_file.exists():
        for line in env_file.read_text(encoding="utf-8-sig").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            loaded[key.strip()] = value.strip()
            os.environ.setdefault(key.strip(), value.strip())
    return loaded


@dataclass(frozen=True)
class ProviderSpec:
    """一个 OpenAI 兼容端点的接入参数（来自 .env / 环境变量）.

    models: 同一端点下的多模型清单（多模型横向实测的基础）。
    """

    provider_id: str
    base_url: str
    api_key: str
    model_id: str
    models: tuple[str, ...] = ()


def load_provider(provider_id: str = "ark") -> ProviderSpec:
    """读取 <ID>_API_BASE / <ID>_API_KEY / <ID>_MODEL[_N]（.env 或环境变量）.

    ARK_MODEL 为主模型（default_model），ARK_MODEL_2..N 为同端点附加模型。
    """
    pid = provider_id.upper()
    env = dict(os.environ)
    env.update(load_env())
    base = env.get(f"{pid}_API_BASE")
    key = env.get(f"{pid}_API_KEY")
    model = env.get(f"{pid}_MODEL")
    missing = [n for n, v in (("API_BASE", base), ("API_KEY", key), ("MODEL", model)) if not v]
    if missing:
        raise RuntimeError(f"缺少 {pid}_{' / '.join(missing)} —— 请配置 .env 或环境变量")
    extra: list[str] = []
    for i in range(2, 10):
        m = env.get(f"{pid}_MODEL_{i}")
        if not m:
            break
        extra.append(m)
    models = tuple([model] + extra)
    return ProviderSpec(
        provider_id=provider_id, base_url=base, api_key=key, model_id=model, models=models
    )


def build_agent(
    provider: ProviderSpec,
    tools: list[Any] | None = None,
    system_prompt: str = "",
    workspace_dir: Path | None = None,
):
    """构建 HarnessAgent：Provider 路由 + 确定性工具集.

    default_model 格式: "<provider_id>:<model_id>"（octop-harness 约定）。
    """
    from octop_harness import HarnessAgentConfig, ModelConfig, ProviderConfig

    provider_cfg = ProviderConfig(
        id=provider.provider_id,
        base_url=provider.base_url,
        api_key=provider.api_key,
        protocol="openai",
        models=[ModelConfig(id=m) for m in provider.models],
    )
    config = HarnessAgentConfig(
        name="veriboard",
        workspace_dir=str(workspace_dir or (REPO_ROOT / "workspace")),
        providers=[provider_cfg],
        default_model=f"{provider.provider_id}/{provider.model_id}",
        system_prompt=system_prompt or VERIBOARD_SYSTEM_PROMPT,
        tools=list(tools or []),
        bootstrap_enabled=False,
        memory_enabled=False,
        web_search_tools=[],
    )
    from octop_harness.agent import HarnessAgent

    # 日志收进仓库 workspace（.gitignore 已排除），避免依赖 ~/.octop-harness 的创建时序
    from octop_harness.observability.logging import ensure_logging

    log_dir = Path(workspace_dir or (REPO_ROOT / "workspace")) / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    ensure_logging(log_dir)
    # 预建 workspace 子目录，避免 skills 加载警告
    ws = Path(workspace_dir or (REPO_ROOT / "workspace"))
    (ws / "skills").mkdir(parents=True, exist_ok=True)
    (ws / "_builtin_skills").mkdir(parents=True, exist_ok=True)

    return HarnessAgent(config)


VERIBOARD_SYSTEM_PROMPT = """你是 VeriBoard —— 可验证 AI 硬件设计 Agent。

工作准则：
1. 你的设计决策最终以「设计规格 JSON」表达（元件清单 + 连接表），交给确定性工具执行；
2. 画板、断言、PCB、导出全部由确定性工具完成，你不得绕过 verify 闸门宣布成功；
3. verify 返回差异明细时，你必须分析根因并给出针对性修复，而不是盲目重试；
4. 断言未通过（退出码非 0）时，永远不能宣称任务完成。
"""


async def call_and_close(agent, request):
    """便捷封装：调用后关闭 agent（harness 后台线程不退出会挂住进程）."""
    try:
        return await agent.call(request)
    finally:
        try:
            await agent.aclose()
        except Exception:  # noqa: BLE001 - 关闭失败不应掩盖业务结果
            pass
