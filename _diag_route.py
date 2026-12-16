import asyncio
import sys

from octop_harness import ChatRequest

from veriboard.agent import load_provider, build_agent


async def main() -> None:
    print("B1: building agent", flush=True)
    p = load_provider("ark")
    agent = build_agent(p)
    print("B2: built, calling model=ark/deepseek-v4.1-flash-1214", flush=True)
    req = ChatRequest(
        messages=[{"role": "user", "content": "只回复：OK"}],
        model="ark/deepseek-v4.1-flash-1214",
    )
    r = await asyncio.wait_for(agent.call(req), timeout=45)
    print("B3: returned", flush=True)
    msgs = r.get("messages", [])
    reply = getattr(msgs[-1], "content", "") if msgs else str(r)[:150]
    print(f"reply: {reply!r}", flush=True)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except Exception as exc:  # noqa: BLE001
        print(f"EXC: {type(exc).__name__}: {str(exc)[:300]}", flush=True)
        sys.exit(1)
