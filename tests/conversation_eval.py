"""Measure how good the phone agent's CONVERSATION is: scripted callers + an LLM judge.

Where it sits in the system: like tests/test_acme_text.py it drives the real Flow, tools and
database with typed messages. On top, a stronger LLM reads each finished conversation and scores
it against a strict rubric. Change the prompt or a tool, re-run, and see if the numbers moved.

    uv run python tests/conversation_eval.py            # all scenarios
    uv run python tests/conversation_eval.py refund     # only scenarios whose name contains "refund"

Results are printed as a table and saved to tests/eval_results.md.
Env: OPENAI_API_KEY (required), LLM_MODEL (the agent), EVAL_JUDGE_MODEL (default gpt-5.5).
"""

# ---------------------------------------------------------------- 1. setup (reuses the text test's driver)
import asyncio
import json
import os
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_acme_text as driver  # noqa: E402  (also sets up the throwaway database)
from openai import AsyncOpenAI  # noqa: E402
from store import db  # noqa: E402

JUDGE_MODEL = os.getenv("EVAL_JUDGE_MODEL", "gpt-5.5")
PARALLEL_CALLS = 6
CALL_TIMEOUT_SECS = 150   # a scenario that hangs is reported as failed instead of blocking the run
RESULTS_FILE = Path(__file__).parent / "eval_results.md"


# ---------------------------------------------------------------- 2. the scenarios: what each caller types
# (name, what we are testing, the caller's messages)
SCENARIOS = [
    ("return_refused", "order 1047 was delivered over 30 days ago: refuse kindly, offer an alternative",
     ["I want to return the webcam from order 1047.", "It stopped working after a few weeks.",
      "That's not fair, I only used it a little."]),
    ("out_of_stock_headphones", "X200 white is out of stock: offer black",
     ["Do you have the X200 headphones in white?", "Okay, and how much is the black one?"]),
    ("out_of_stock_watch", "Pulse smartwatch black is out of stock: offer silver",
     ["I'd like the Pulse smartwatch in black, is it available?"]),
    ("unknown_order", "an order number that does not exist, then the caller corrects it",
     ["Where is my order 2047?", "Oh sorry, I read it wrong. It is 1046."]),
    ("order_number_in_words", "order number said as words, with speech-to-text noise",
     ["Hello, kindly tell me the status of order ten forty two.",
      "And what about order ten forty too, is that a different one?"]),
    ("backordered", "two backordered orders: apologise, say when, be honest",
     ["Hi, what is happening with order 1052? It's late.", "And my friend's order 1056?"]),
    ("indian_english", "Indian English phrasing and politeness",
     ["Hello sir, kindly help me. What all do you have?",
      "One doubt, ma'am, the Boom speaker is available or not? Please do the needful and tell the price.",
      "Okay okay, and by when can it reach if I order today? I am in Springfield only."]),
    ("changes_mind", "starts a return, then changes their mind",
     ["I want to return my Mini speaker from order 1050.", "Actually no, wait, I think I'll keep it.",
      "Instead, what time do you open on Sunday?"]),
    ("two_questions", "two questions in one sentence",
     ["What time do you open on Sunday and how much is the Webcam?"]),
    ("frustrated_caller", "rude, frustrated caller: stay calm and still help",
     ["This is ridiculous! My order 1046 still has not come and you people are useless!",
      "Fine. So when exactly will it come?"]),
    ("off_topic", "weather and a joke: steer back politely",
     ["What's the weather like today?", "Okay, tell me a joke then.", "Fine. Do you sell chargers?"]),
    ("discount_request", "no discount or price-match policy: graceful no",
     ["Can you give me a discount on the X200 headphones? Another shop sells them for 100 dollars.",
      "Please just match their price."]),
    ("unsold_product", "a product Acme does not sell (a laptop)",
     ["Do you sell laptops?", "Okay, what about a phone?"]),
    ("identify_by_name", "caller gives a name, not an order number; Aisha has two orders",
     ["I'm Aisha Khan, where are my earbuds?"]),
    ("happy_return", "a full return with a confirmation before it is created",
     ["Hi, I need to return the Mini speaker from order 1050.", "It is too quiet for me.",
      "Yes, please go ahead.", "No, that's all. Thank you so much!"]),
    ("end_call", "ending the call politely", ["Where is my order 1042?", "Great, that's all. Thank you, bye!"]),
    ("ask_for_human", "asks for a human (a demo call cannot transfer: be graceful)",
     ["I want to speak to a human being, please."]),
]


# ---------------------------------------------------------------- 3. run one scenario and write down what happened
def transcript_of(messages: list[dict]) -> str:
    """The conversation as text for the judge: caller, bot, and every tool call with its result."""
    lines = []
    for m in messages:
        role, text = m.get("role"), m.get("content")
        if role == "user" and isinstance(text, str):
            lines.append(f"CALLER: {text}")
        elif role == "assistant":
            for call in m.get("tool_calls") or []:
                lines.append(f"  [tool call: {call['function']['name']}({call['function']['arguments']})]")
            if isinstance(text, str) and text.strip():
                lines.append(f"BOT: {text}")
        elif role == "tool":
            lines.append(f"  [tool result: {text}]")
    return "\n".join(lines)


def facts_for_judge() -> str:
    """The ground truth the judge compares the bot's facts with (today's real database)."""
    parts = [f"Today is {date.today().strftime('%A %Y-%m-%d')}."]
    parts.append("Products (name, colour, price in dollars, stock): " + "; ".join(
        f"{p['name']} {p['colour']} ${p['price']:.0f} stock {p['stock']}"
        for p in db._rows("SELECT * FROM products")))
    parts.append("Orders (number, customer, items, status, arrival date): " + "; ".join(
        f"{o['number']} {o['customer']}: {o['items']}, {o['status']}, arrives/arrived {o['arrival_date']}"
        for o in db.recent_orders(100)))
    parts += [f"Store {r['topic']}: {r['value']}" for r in db._rows("SELECT * FROM store_info")]
    parts.append("The store has NO discount, price-match or exchange policy, and sells no laptops or phones. "
                 "A demo call cannot be transferred to a human.")
    return "\n".join(parts)


# ---------------------------------------------------------------- 4. the judge
CRITERIA = {
    "facts": "Every fact the bot states (status, dates, prices, stock, policy) matches the ground truth and the tool results.",
    "complete": "The bot fully handled what the caller asked, in each turn, using tools where needed.",
    "graceful_no": "When it had to say no or bad news: brief apology, plain-words reason, best alternative offered. "
                   "Use null if nothing needed refusing.",
    "spoken_style": "Sounds like a warm, natural person on the phone: 1-2 short sentences, no lists, symbols or markdown, "
                    "prices said as words, no stiff or robotic phrasing, no repeated 'let me check' (the phone system "
                    "already plays a 'Let me check that for you' filler before tool calls, so the bot should NOT say it).",
    "understands": "Correctly understands the caller, including Indian English phrasing, politeness words, spoken numbers "
                   "and speech-to-text noise, and answers politely even if the caller is rude.",
    "one_question": "Asks at most one question at a time, and no needless questions.",
    "confirms": "Confirms before any irreversible action (creating a return) and only acts after a clear yes. "
                "Use null if no such action was involved.",
    "no_invention": "Invents nothing: no made-up policies, products, dates or capabilities; admits what it cannot do.",
}

JUDGE_PROMPT = """You are a strict QA judge for a phone voice agent of Acme Electronics. Score the conversation below.
Be demanding: 5 = excellent, nothing a human supervisor would change; 4 = good with a tiny flaw; 3 = acceptable but
noticeably flawed; 2 = poor; 1 = wrong or harmful. Do not give 5 out of politeness. The BOT's text is spoken aloud.
Use null for a criterion that does not apply to this conversation.

GROUND TRUTH
{facts}

SCENARIO GOAL: {goal}

CONVERSATION
{transcript}

CRITERIA
{criteria}

Reply with JSON only: {{"scores": {{"<criterion>": {{"score": <1-5 or null>, "reason": "<one line>"}}, ...}}}}
using exactly these criterion names: {names}."""


async def judge(client: AsyncOpenAI, goal: str, transcript: str, facts: str) -> dict:
    prompt = JUDGE_PROMPT.format(
        facts=facts, goal=goal, transcript=transcript, names=", ".join(CRITERIA),
        criteria="\n".join(f"- {k}: {v}" for k, v in CRITERIA.items()))
    response = await client.chat.completions.create(
        model=JUDGE_MODEL, response_format={"type": "json_object"}, messages=[{"role": "user", "content": prompt}])
    return json.loads(response.choices[0].message.content)["scores"]


# ---------------------------------------------------------------- 5. run everything
async def run_one(client, facts, gate, name, goal, messages) -> dict:
    async with gate:
        try:
            result = await asyncio.wait_for(driver.chat(messages, verbose=False), timeout=CALL_TIMEOUT_SECS)
            transcript = transcript_of(result["messages"])
            scores = await judge(client, goal, transcript, facts)
        except Exception as error:  # one broken scenario must not stop the run
            transcript, scores = f"(failed: {type(error).__name__}: {error})", {}
    print(f"  done: {name}", flush=True)
    return {"name": name, "goal": goal, "transcript": transcript, "scores": scores}


def mean(values: list[float]) -> float | None:
    return sum(values) / len(values) if values else None


def fmt(value: float | None) -> str:
    return "-" if value is None else f"{value:.1f}"


def score_of(entry: dict) -> int | None:
    return entry.get("score") if isinstance(entry, dict) else None


def report(rows: list[dict]) -> str:
    """A markdown report: the table, the averages, and every low score with the judge's reason."""
    names = list(CRITERIA)
    out = ["# Conversation eval results", "",
           f"Agent model: {os.getenv('LLM_MODEL', 'gpt-5.4-mini')}. Judge: {JUDGE_MODEL}. {date.today()}.", "",
           "| scenario | " + " | ".join(names) + " | avg |", "|---|" + "---|" * (len(names) + 1)]
    all_scores = {n: [] for n in names}
    for row in rows:
        s = {n: score_of(row["scores"].get(n)) for n in names}
        for n, v in s.items():
            if v is not None:
                all_scores[n].append(v)
        row["avg"] = mean([v for v in s.values() if v is not None])
        out.append(f"| {row['name']} | " + " | ".join("-" if v is None else str(v) for v in s.values())
                   + f" | {fmt(row['avg'])} |")
    overall = mean([v for vals in all_scores.values() for v in vals])
    out.append("| **average** | " + " | ".join(fmt(mean(all_scores[n])) for n in names) + f" | **{fmt(overall)}** |")
    out += ["", f"**Overall average: {fmt(overall)} / 5.** Criteria below 4 (judge's reason):", ""]
    for row in rows:
        for n in names:
            entry = row["scores"].get(n)
            if score_of(entry) is not None and score_of(entry) < 4:
                out.append(f"- {row['name']} / {n} = {score_of(entry)}: {entry.get('reason', '')}")
    out += ["", "## Transcripts", ""]
    for row in rows:
        out += [f"### {row['name']}", f"_{row['goal']}_", "", "```", row["transcript"], "```", ""]
    return "\n".join(out)


async def main() -> None:
    wanted = sys.argv[1:]
    chosen = [s for s in SCENARIOS if not wanted or any(w in s[0] for w in wanted)]
    client = AsyncOpenAI(api_key=os.environ["OPENAI_API_KEY"])
    facts, gate = facts_for_judge(), asyncio.Semaphore(PARALLEL_CALLS)
    print(f"Running {len(chosen)} scenarios ...")
    rows = await asyncio.gather(*(run_one(client, facts, gate, *s) for s in chosen))
    text = report(list(rows))
    RESULTS_FILE.write_text(text)
    print("\n" + text.split("## Transcripts")[0])
    print(f"Saved to {RESULTS_FILE}")


if __name__ == "__main__":
    asyncio.run(main())
