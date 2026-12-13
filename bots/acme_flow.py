"""The conversation plan and the tools of Acme Electronics' phone agent (Pipecat Flows).

Where it sits in the system:
    caller -> Twilio -> ngrok -> Pipecat runner -> pipeline (bots/acme_agent.py)
        -> the LLM calls the TOOLS in this file -> store/db.py -> SQLite (store/acme.db)
    every tool call and node change is also sent to the dashboard as an event.

The plan has one working node:

    help  (greets on the first turn, then answers using the tools)
      |-> wrap_up   when the caller has no more questions
      |-> transfer  when the caller wants a human (real phone calls only)

Why only one working node: every move between nodes costs one extra LLM round trip,
about 2 seconds of silence on a phone call. So the bot changes node only when the
conversation really changes. Identifying the caller is a tool inside "help", not a node.

This file has no audio and no transport, so tests/test_acme_text.py can drive it with
typed messages. bots/acme_agent.py wraps the voice pipeline around it.

Each call has a `state` dict (flow_manager.state). The agent puts these in it:
    call_id, twilio_call_sid (phone calls only), customer (after identify_caller)

You do not run this file; it is imported by bots/acme_agent.py.
"""

# ---------------------------------------------------------------- 1. imports and the bot's role
import functools
import os
import sys
import time
from pathlib import Path

import httpx
from loguru import logger

from pipecat.flows import FlowManager, NodeConfig

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # so `store` can be imported
from store import db  # noqa: E402

from dashboard_events import publish  # noqa: E402

TWILIO_TIMEOUT_SECS = 10


# ---------------------------------------------------------------- 2. tracking: tell the dashboard about every tool
def tracked(tool):
    """Wrap a tool: time it, then publish the call, its result and any new node to the dashboard.

    Every tool returns (result, next_node). next_node is None to stay in the same node.
    """

    @functools.wraps(tool)
    async def wrapper(flow_manager: FlowManager, *args, **kwargs):
        started = time.perf_counter()
        outcome = await tool(flow_manager, *args, **kwargs)
        result, next_node = outcome

        call_id = flow_manager.state.get("call_id", "unknown")
        duration_ms = round((time.perf_counter() - started) * 1000)
        logger.info(f"tool {tool.__name__}({kwargs}) -> {result}")
        publish(call_id, "tool_call", name=tool.__name__, args=kwargs, result=result, duration_ms=duration_ms)
        if next_node:
            publish(call_id, "node", name=next_node["name"])
        return outcome

    return wrapper


# ---------------------------------------------------------------- 3. the lookup tools
# The LLM reads each docstring (and its Args) to decide when to call the tool.
def split_item(item: str) -> tuple[str, str]:
    """'X200 headphones (white)' -> ('X200 headphones', 'white')"""
    name, _, rest = item.partition(" (")
    return name.strip(), rest.rstrip(")").strip()


@tracked
async def order_status(flow_manager: FlowManager, order_number: str):
    """Look up where an order is: its status, items and arrival date. Needs the digits, not a name.

    Args:
        order_number: the order number the caller gives, e.g. "1042".
    """
    order = db.get_order(order_number)
    if not order:
        # A friendly reason plus what to do next: this is what makes the bot sound helpful, not stuck.
        return {"error": "No order with that number.",
                "what_to_say": "Say sorry, you could not find it, read the digits back and ask them to check the "
                               "number. Do not guess another number."}, None
    fields = ("number", "items", "status", "ship_date", "arrival_date", "arrival_day")
    result = {field: order[field] for field in fields}
    if order["status"] == "backordered":  # bad news: bring the alternative along
        name, colour = split_item(order["items"])
        result["what_to_say"] = ("Apologise for the wait, give the expected date, and offer the in-stock "
                                 "alternative (if any) as something they can have sooner.")
        result["in_stock_alternatives"] = db.alternatives(name, colour)
    return result, None


@tracked
async def list_products(flow_manager: FlowManager):
    """List what Acme Electronics sells. Use when the caller asks what you sell or what they can buy."""
    names = [product["name"] for product in db.list_products()]
    # The caller is on the phone: a long list read aloud is painful, so we tell the LLM how to answer.
    return {"products": names,
            "how_to_answer": "Spoken aloud: name only THREE kinds of product (for example headphones, speakers and "
                             "chargers) in one short sentence, no prices, then ask what they are looking for."}, None


@tracked
async def check_stock(flow_manager: FlowManager, product: str, colour: str = ""):
    """Check whether a product is in stock, its colours and its price.

    Args:
        product: the product name, e.g. "X200 headphones" or "Mini speaker".
        colour: the colour the caller wants, e.g. "black". Leave empty for any colour.
    """
    found = db.check_stock(product, colour)
    if not found and colour and db.check_stock(product):  # we sell it, just not in that colour
        return {"matches": db.check_stock(product),
                "what_to_say": f"There is no {colour} version. Say which colours exist."}, None
    if not found:
        return {"error": "Acme does not sell that.",
                "what_to_say": "Say sorry, we do not sell it, then mention a few things we do sell "
                               "(call list_products if unsure)."}, None
    result = {"matches": found}
    sold_out = [row for row in found if row["stock"] == 0]
    if sold_out:  # bad news: bring the alternative along
        alternatives = db.alternatives(sold_out[0]["name"], sold_out[0]["colour"])
        result["what_to_say"] = "Apologise briefly that this one is sold out, and offer the alternative if there is one."
        result["in_stock_alternatives"] = alternatives
    return result, None


@tracked
async def store_info(flow_manager: FlowManager, topic: str):
    """Look up store information.

    Args:
        topic: one of "hours", "address", "return_policy" or "shipping".
    """
    return db.get_store_info(topic), None


@tracked
async def identify_caller(flow_manager: FlowManager, name: str = "", order_number: str = ""):
    """Look the caller up by the name or order number they gave. Returns their orders too, so you can
    answer "where are my earbuds?" from a name alone.

    Args:
        name: the caller's name, if they gave one.
        order_number: an order number, if they gave one.
    """
    customer = db.find_customer(name, order_number)
    flow_manager.state["customer"] = customer
    if customer:
        return {"found": True, "customer": customer["name"],
                "orders": db.orders_for_customer(customer["id"])}, None
    return {"found": False, "what_to_say": "Say you could not find that name and ask for an order number."}, None


# ---------------------------------------------------------------- 4. the action tool: create a return
@tracked
async def check_return(flow_manager: FlowManager, order_number: str, item: str):
    """Check if an item can be returned, BEFORE asking the caller to confirm. Returns the policy or the reason it cannot.

    Args:
        order_number: the order number, e.g. "1050".
        item: the product, e.g. "Mini speaker".
    """
    result = db.check_return(order_number, item)
    if not result["allowed"]:  # only promise what we can really do
        result["alternative"] = ("Offer to pass them to a colleague who can look at it (transfer_to_human)."
                                 if can_transfer(flow_manager.state) else
                                 "Offer to help with something else, like a new one (check_stock).")
    return result, None


@tracked
async def create_return(flow_manager: FlowManager, order_number: str, item: str, reason: str):
    """Create a return. Only call this after you asked \"Shall I start the return?\" and the caller then said yes.

    Args:
        order_number: the order number, e.g. "1050".
        item: the product being returned, e.g. "Mini speaker".
        reason: why the caller is returning it, in a few words.
    """
    return db.create_return(order_number, item, reason), None


# ---------------------------------------------------------------- 5. the tools that change the node
@tracked
async def caller_is_done(flow_manager: FlowManager):
    """The caller has no more questions and is ready to hang up."""
    return {"ok": True}, wrap_up_node()


@tracked
async def transfer_to_human(flow_manager: FlowManager, reason: str):
    """Hand the call to a human colleague. Use when the caller asks for a person, or you cannot help.

    Args:
        reason: why the caller wants a person, in a few words.
    """
    flow_manager.state["transfer_reason"] = reason
    if can_transfer(flow_manager.state):
        return {"transferring": True}, transfer_node()
    # Browser test or no Twilio keys: stay in "help" and let the LLM explain.
    logger.info(f"TRANSFER requested but not performed (not a Twilio call, or keys missing): {reason}")
    return {"transferring": False,
            "note": "The call cannot be transferred right now. Apologise briefly and offer to keep helping "
                    "yourself. Do not offer to take a message: you cannot."}, None


# ---------------------------------------------------------------- 6. the transfer itself (Twilio REST API)
def can_transfer(state: dict) -> bool:
    """True only on a real phone call with all the Twilio settings present."""
    needed = ("TWILIO_ACCOUNT_SID", "TWILIO_AUTH_TOKEN", "HUMAN_AGENT_NUMBER")
    return bool(state.get("twilio_call_sid")) and all(os.getenv(name) for name in needed)


async def redirect_call_to_human(action: dict, flow_manager: FlowManager):
    """Runs after the bot said "connecting you": tell Twilio to dial the human. Our audio stream then ends."""
    account_sid, auth_token = os.environ["TWILIO_ACCOUNT_SID"], os.environ["TWILIO_AUTH_TOKEN"]
    call_sid = flow_manager.state["twilio_call_sid"]
    twiml = f"<Response><Dial>{os.environ['HUMAN_AGENT_NUMBER']}</Dial></Response>"
    url = f"https://api.twilio.com/2010-04-01/Accounts/{account_sid}/Calls/{call_sid}.json"
    async with httpx.AsyncClient(timeout=TWILIO_TIMEOUT_SECS) as client:
        response = await client.post(url, data={"Twiml": twiml}, auth=(account_sid, auth_token))
    logger.info(f"Twilio redirect to human: HTTP {response.status_code}")
    flow_manager.state["transferred"] = response.is_success


# ---------------------------------------------------------------- 7. the nodes
LOOKUP_TOOLS = {"order_status", "check_stock", "identify_caller", "list_products"}
"""Tools that feel like "looking something up" to a caller (an order, stock, their account, the product list). Only these get a
short filler line (see bots/acme_agent.py, block 4c). A person answering the phone would not say "let me check"
before reciting the return policy or confirming a return they just agreed to, so those tools get no filler."""

ROLE = (
    "You are the phone assistant for Acme Electronics, an electronics store. You sound like a warm, friendly "
    "person, never like a script. Every reply is spoken aloud: one or two short sentences in plain words, no "
    "lists, symbols, emojis or markdown, and numbers said the way people say them ('one hundred twenty nine "
    "dollars', 'on Friday'). Ask at most one question at a time. Use the caller's name once you know it. "
    "Callers may speak Indian English ('kindly', 'do the needful', 'what all do you have', 'one doubt', sir, "
    "ma'am): understand it naturally and answer in simple, polite English. If the caller is upset, say sorry in "
    "a few words and fix the problem; never argue. When you must say no: apologise briefly, give the reason in "
    "plain words, then offer the best alternative, like 'Sorry, the white one is sold out, but the black one is "
    "in stock at the same price. Would you like that?'. Never invent order, stock or policy facts: use the "
    "tools, and if you do not know, say so. Do not say you are checking: the phone line already does that."
)
"""Who the bot is, for the whole call. Set once on the first node; Pipecat Flows keeps it for every
later node (role_message stays until a node sets a new one)."""

HELP_INSTRUCTIONS = (
    "Help with what the caller asks, using your tools. Answer directly; never say you will check "
    "something without calling a tool. Tool results may include 'what_to_say' hints: follow them.\n"
    "- What do you sell / what can I buy: call list_products.\n"
    "- Orders: call order_status with the digits (spoken numbers like 'ten forty two' are 1042). Say the status and "
    "the arrival day. If they give only a name, call identify_caller: it returns their orders.\n"
    "- Stock or price: call check_stock with the product and colour. Sold out: say sorry and offer the alternative.\n"
    "- Store hours, address, shipping: call store_info.\n"
    "- Returns: FIRST call check_return. If it is not allowed, apologise, explain why in plain words and offer the "
    "alternative in the result. If it is allowed, give the policy in one sentence, get the reason if you do not "
    "have it. If the reason is missing, ask ONLY for the reason now. Once you know it, reply with a short summary "
    "(item, order, reason) and ask 'Shall I start the return?'. A reason is NOT a yes: call create_return only "
    "when the caller's NEXT message is a clear yes. Then say the return number and what happens next.\n"
    "- Things we do not offer (discounts, price matching, products we do not sell, weather, jokes): say sorry "
    "kindly in one sentence, and steer back to what you can do.\n"
    "- If they ask for a person or you cannot help: call transfer_to_human.\n"
    "When they say goodbye or have no more questions, call caller_is_done."
)
GREETING = "Hi, thanks for calling Acme Electronics. How can I help you today?"
FIRST_TURN_GREETING = (f'Your first reply is exactly this one sentence, said once, and nothing else: "{GREETING}" '
                       "Then wait for the caller. ")   # one fixed sentence: on a real call the model once said its greeting twice


def help_node(first_turn: bool = False) -> NodeConfig:
    """The main node. On the first turn it greets the caller; after that it just helps."""
    greeting = FIRST_TURN_GREETING if first_turn else ""
    return NodeConfig(
        name="help",
        role_message=ROLE if first_turn else None,      # the bot's personality: set once, kept all call
        task_messages=[{"role": "developer", "content": greeting + HELP_INSTRUCTIONS}],
        functions=[list_products, order_status, check_stock, check_return, create_return, store_info, identify_caller,
                   transfer_to_human, caller_is_done],
    )


def first_node() -> NodeConfig:
    """Where every call starts (used by bots/acme_agent.py and by the test)."""
    return help_node(first_turn=True)


def transfer_node() -> NodeConfig:
    return NodeConfig(
        name="transfer",
        task_messages=[{"role": "developer", "content":
            "Tell the caller in one short sentence that you are connecting them to a colleague now."}],
        post_actions=[{"type": "function", "handler": redirect_call_to_human}],
    )


def wrap_up_node() -> NodeConfig:
    return NodeConfig(
        name="wrap_up",
        task_messages=[{"role": "developer", "content":
            "Thank the caller for calling Acme Electronics and say goodbye in one short sentence."}],
        post_actions=[{"type": "end_conversation"}],
    )
