"""Drive Acme's Flow and tools with TYPED messages (no audio), through the real OpenAI LLM.

Where it sits in the system: it replaces the caller, the phone and the voice pipeline with typed text, and
keeps the real parts: the LLM, the Flow (bots/acme_flow.py), the tools and the database (store/db.py).

    uv run python tests/test_acme_text.py

It proves six things against the real database (a temporary copy, so your acme.db is untouched):
order lookup, stock check, a return is created, store hours, a transfer request is handled,
and "what can I buy?" gets a short spoken answer.
Needs OPENAI_API_KEY. No microphone, no Cartesia, no Deepgram.
"""

# ---------------------------------------------------------------- 1. setup: a throwaway database, no phone

import asyncio
import os
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "bots"))
sys.path.insert(0, str(ROOT))

# work on a throwaway copy of the database, and never talk to a dashboard
_tmp = Path(tempfile.mkdtemp()) / "acme.db"
shutil.copy(ROOT / "store" / "acme.db", _tmp)
os.environ["ACME_DB"] = str(_tmp)

from dotenv import load_dotenv  # noqa: E402

load_dotenv(ROOT / ".env", override=True)
for k in ("TWILIO_ACCOUNT_SID", "TWILIO_AUTH_TOKEN", "HUMAN_AGENT_NUMBER"):
    os.environ.pop(k, None)  # a typed chat is never a phone call: transfers must be declined gracefully

from loguru import logger  # noqa: E402
from pipecat.frames.frames import EndFrame, LLMMessagesAppendFrame  # noqa: E402
from pipecat.pipeline.pipeline import Pipeline  # noqa: E402
from pipecat.pipeline.worker import PipelineWorker  # noqa: E402
from pipecat.processors.aggregators.llm_context import LLMContext  # noqa: E402
from pipecat.processors.aggregators.llm_response_universal import LLMContextAggregatorPair  # noqa: E402
from pipecat.services.openai.llm import OpenAILLMService  # noqa: E402
from pipecat.flows import FlowManager  # noqa: E402
from pipecat.workers.runner import WorkerRunner  # noqa: E402

import acme_flow  # noqa: E402
from store import db  # noqa: E402

logger.remove()  # quiet: we print our own transcript


# ---------------------------------------------------------------- 2. helpers: one typed "call"
async def wait_for_reply(context, after: int, timeout=60) -> str:
    """The bot's next text reply, once it has gone quiet for a second."""
    loop = asyncio.get_running_loop()
    end = loop.time() + timeout
    while loop.time() < end:
        replies = [m for m in context.get_messages()[after:] if m.get("role") == "assistant"
                   and isinstance(m.get("content"), str) and m["content"].strip()]
        if replies:
            n = len(context.get_messages())
            await asyncio.sleep(1.5)
            if len(context.get_messages()) == n:
                return replies[-1]["content"]
        await asyncio.sleep(0.2)
    return "(no reply)"


async def chat(messages: list[str], verbose: bool = True) -> dict:
    """Run one 'call': the bot greets, then we type each message. Returns what happened
    (replies, nodes, tool names and the full message list, which tests/conversation_eval.py reads)."""
    say = print if verbose else (lambda *a, **k: None)
    llm = OpenAILLMService(api_key=os.environ["OPENAI_API_KEY"], settings=OpenAILLMService.Settings(
        model=os.getenv("LLM_MODEL", "gpt-5.4-mini")))
    context = LLMContext()
    pair = LLMContextAggregatorPair(context)
    worker = PipelineWorker(Pipeline([pair.user(), llm, pair.assistant()]), idle_timeout_secs=None)
    runner = WorkerRunner(handle_sigint=False)
    await runner.add_workers(worker)
    out = {"nodes": [], "tools": [], "replies": [], "messages": []}

    flow = FlowManager(worker=worker, llm=llm, context_aggregator=pair)
    flow.state["call_id"] = "test-call"

    async def conversation():
        n = len(context.get_messages())
        await flow.initialize(acme_flow.first_node())
        say(f"  bot: {await wait_for_reply(context, n)}")
        for text in messages:
            n = len(context.get_messages())
            say(f"  you: {text}")
            await worker.queue_frame(LLMMessagesAppendFrame(messages=[{"role": "user", "content": text}], run_llm=True))
            reply = await wait_for_reply(context, n)
            out["replies"].append(reply)
            out["nodes"].append(flow.current_node)
            out["messages"] = context.get_messages()   # kept up to date: the call may end itself (caller_is_done)
            out["tools"] = [c["function"]["name"] for m in out["messages"] for c in (m.get("tool_calls") or [])]
            say(f"  bot: {reply}   [node: {flow.current_node}]")
        await worker.queue_frame(EndFrame())

    asyncio.create_task(conversation())
    await asyncio.wait_for(runner.run(), timeout=300)
    return out


def check(label: str, ok: bool, results: list):
    print(f"  -> {'PASS' if ok else 'FAIL'}: {label}\n")
    results.append((label, ok))


# ---------------------------------------------------------------- 3. the six checks
async def main():
    results: list = []
    contains = lambda text, *words: any(w in text.lower() for w in words)

    print("1. Order lookup")
    r = await chat(["Hi, where is my order 1042?"])
    check("order_status called, reply mentions Friday",
          "order_status" in r["tools"] and contains(r["replies"][-1], "friday"), results)

    print("2. Stock check")
    r = await chat(["Do you have the X200 headphones in black? How much are they?"])
    check("check_stock called, reply mentions the price (129)",
          "check_stock" in r["tools"] and contains(r["replies"][-1], "129", "one hundred twenty"), results)

    print("3. Return (order 1050, Mini speaker)")
    before = len(db.recent_returns(100))
    r = await chat(["I want to return my Mini speaker from order 1050.",
                    "It's too quiet for me.", "Yes, please go ahead and create the return."])
    after = db.recent_returns(100)
    check(f"create_return called and a row was added ({before} -> {len(after)} returns): {after[0] if after else None}",
          "create_return" in r["tools"] and len(after) == before + 1 and after[0]["order_number"] == "1050", results)

    print("4. Store hours")
    r = await chat(["What time do you close on Saturday?"])
    check("store_info called, reply mentions 8",
          "store_info" in r["tools"] and contains(r["replies"][-1], "8", "eight"), results)

    print("5. Transfer to a human (no Twilio configured -> handled gracefully)")
    r = await chat(["I need to talk to a real person please."])
    check("transfer_to_human called, bot stays on the line and explains",
          "transfer_to_human" in r["tools"] and r["nodes"][-1] == "help", results)

    print("6. What can I buy? (the question from the first real phone call)")
    r = await chat(["Hi, what all can I purchase?"])
    check("list_products called, reply names a product",
          "list_products" in r["tools"] and contains(r["replies"][-1], "headphone", "speaker", "x200")
          and "\n" not in r["replies"][-1].strip() and "$" not in r["replies"][-1], results)

    print("Summary")
    for label, ok in results:
        print(f"  {'PASS' if ok else 'FAIL'}  {label[:90]}")
    sys.exit(0 if all(ok for _, ok in results) else 1)


if __name__ == "__main__":
    asyncio.run(main())
