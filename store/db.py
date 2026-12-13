"""Acme Electronics' database: small, typed query functions used by the agent's tools.

Where it sits in the system:
    LLM -> tool (bots/acme_flow.py) -> THIS FILE -> SQLite (store/acme.db)
    dashboard/server.py also uses it to show orders, returns and past calls.

Every function opens the SQLite file, runs one query and returns plain dicts, so the
results can be handed straight to the LLM as a tool result.

Create the database first:  uv run python store/seed.py
(There is nothing to run here; this file is imported.)
"""

# ---------------------------------------------------------------- 1. imports and settings
import os
import re
import sqlite3
from datetime import date, datetime
from pathlib import Path

DB_PATH = Path(os.getenv("ACME_DB", Path(__file__).parent / "acme.db"))
RETURN_WINDOW_DAYS = 30


# ---------------------------------------------------------------- 2. helpers
def connect() -> sqlite3.Connection:
    """Open the database; rows can then be read like dicts."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def _rows(sql: str, args: tuple = ()) -> list[dict]:
    """Run one SELECT and return every row as a dict."""
    with connect() as conn:
        return [dict(r) for r in conn.execute(sql, args).fetchall()]


def _weekday(iso: str | None) -> str | None:
    """'2026-12-18' -> 'Friday'"""
    return date.fromisoformat(iso).strftime("%A") if iso else None


# ---------------------------------------------------------------- 3. orders and customers
def get_order(order_number: str) -> dict | None:
    """One order with its customer's name, or None."""
    rows = _rows(
        "SELECT o.*, c.name AS customer FROM orders o JOIN customers c ON c.id = o.customer_id "
        "WHERE o.number = ?",
        (order_number.strip().lstrip("#"),),
    )
    if not rows:
        return None
    order = rows[0]
    order["arrival_day"] = _weekday(order["arrival_date"])
    return order


def find_customer(name: str = "", order_number: str = "") -> dict | None:
    """Find a customer by (part of) their name, or by one of their order numbers."""
    if order_number:
        order = get_order(order_number)
        if order:
            rows = _rows("SELECT * FROM customers WHERE id = ?", (order["customer_id"],))
            return rows[0] if rows else None
    if name.strip():
        rows = _rows("SELECT * FROM customers WHERE lower(name) LIKE ?", (f"%{name.strip().lower()}%",))
        return rows[0] if rows else None
    return None


def orders_for_customer(customer_id: int) -> list[dict]:
    """All orders of one customer, newest first (so "where are my earbuds?" can be answered from a name)."""
    rows = _rows("SELECT number, items, status, arrival_date FROM orders WHERE customer_id = ? ORDER BY number DESC",
                 (customer_id,))
    for order in rows:
        order["arrival_day"] = _weekday(order["arrival_date"])
    return rows


# ---------------------------------------------------------------- 4. products
def check_stock(product: str, colour: str = "") -> list[dict]:
    """Products whose name matches, optionally filtered by colour."""
    sql = "SELECT name, colour, price, stock FROM products WHERE lower(name) LIKE ?"
    args: list = [f"%{product.strip().lower()}%"]
    if colour.strip():
        sql += " AND lower(colour) = ?"
        args.append(colour.strip().lower())
    return _rows(sql, tuple(args))


def alternatives(product: str, colour: str) -> list[dict]:
    """Other colours of the same product that are in stock: what we offer when one colour is sold out."""
    return [row for row in check_stock(product) if row["colour"] != colour.strip().lower() and row["stock"] > 0]


def list_products() -> list[dict]:
    """Everything the store sells: one row per product name, with its colours and lowest price."""
    return _rows("SELECT name, group_concat(DISTINCT colour) AS colours, min(price) AS price, sum(stock) AS stock "
                 "FROM products GROUP BY name ORDER BY name")


# ---------------------------------------------------------------- 5. returns
FILLER_WORDS = {"the", "a", "an", "my", "one", "from", "order", "of"}
COLOURS = {"black", "white", "red", "grey", "gray", "silver", "blue", "green", "pink", "gold"}


def _words(text: str) -> set[str]:
    """'Mini speaker (red)' -> {'mini', 'speaker', 'red'}: lower case, no punctuation, no filler words."""
    return {w for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in FILLER_WORDS}


def match_item(order: dict, item: str) -> str | None:
    """Which line of the order the caller means, or None.

    Callers say things in their own words: "the red mini speaker" must match "Mini speaker (red)".
    So we compare WORDS, in any order: a line matches when every word the caller said is in it
    (or, for very short answers like "speaker", when the line's product name is in what they said)."""
    said = _words(item)
    for line in order["items"].split(", "):
        name = line.partition(" (")[0]
        wrong_colour = (said & COLOURS) - _words(line)        # "blue mini speaker" is not the red one
        if said and not wrong_colour and (said <= _words(line) or _words(name) <= said):
            return line
    return None


def _return_problem(order: dict | None, item: str) -> str | None:
    """Why this return is not allowed, written so the LLM can say it kindly, or None if it is fine."""
    if not order:
        return "There is no order with that number. Ask the caller to read the digits again."
    if not match_item(order, item):
        return (f"Order {order['number']} does not contain '{item}'; it has {order['items']}. "
                "Ask which of these they mean.")
    if order["status"] != "delivered":
        return (f"Order {order['number']} has not arrived yet ({order['status']}), so there is nothing to return. "
                "Offer to tell them when it should arrive.")
    days = (date.today() - date.fromisoformat(order["arrival_date"])).days
    if days > RETURN_WINDOW_DAYS:
        return (f"Delivered {days} days ago, which is past our {RETURN_WINDOW_DAYS}-day return window, so we cannot "
                "return it. Apologise, say that plainly and offer the best alternative. "
                "Do not promise a refund, a repair or a warranty.")
    return None


def check_return(order_number: str, item: str) -> dict:
    """Is this return allowed? Asked BEFORE the caller is asked to confirm, so we never promise the impossible."""
    problem = _return_problem(get_order(order_number), item)
    if problem:
        return {"allowed": False, "why_not": problem}
    return {"allowed": True, "policy": get_store_info("return_policy")["value"]}


def create_return(order_number: str, item: str, reason: str) -> dict:
    """Create a return if the order exists, contains the item, and was delivered within 30 days."""
    order = get_order(order_number)
    problem = _return_problem(order, item)
    if problem:
        return {"ok": False, "error": problem}
    item = match_item(order, item)                 # save the store's own name, e.g. "Mini speaker (red)"
    with connect() as conn:
        already = conn.execute("SELECT 1 FROM returns WHERE order_number = ? AND lower(item) = ?",
                               (order["number"], item.strip().lower())).fetchone()
        if already:
            return {"ok": False, "error": "A return for this item already exists, so tell the caller it is already in progress."}
        cursor = conn.execute(
            "INSERT INTO returns (order_number, item, reason, status, created) VALUES (?, ?, ?, 'requested', ?)",
            (order["number"], item.strip(), reason.strip(), datetime.now().isoformat(timespec="seconds")),
        )
    return {"ok": True, "return_id": cursor.lastrowid, "order_number": order["number"], "item": item.strip(),
            "next_step": "We email a prepaid return label; the refund arrives 5 to 7 days after we receive the item."}


# ---------------------------------------------------------------- 6. store information
# Words a caller might say -> the topic name stored in the database.
TOPIC_WORDS = {"hour": "hours", "open": "hours", "close": "hours", "closing": "hours", "time": "hours",
               "where": "address", "address": "address", "location": "address",
               "return": "return_policy", "refund": "return_policy", "policy": "return_policy",
               "ship": "shipping", "deliver": "shipping"}


def get_store_info(topic: str) -> dict:
    """Look up hours / address / returns / shipping. Matches the topic loosely."""
    rows = _rows("SELECT topic, value FROM store_info")
    asked = topic.strip().lower()
    wanted = next((name for word, name in TOPIC_WORDS.items() if word in asked), asked)
    for row in rows:
        if row["topic"] == wanted:
            return row
    return {"error": f"No information about '{topic}'. Topics: " + ", ".join(r["topic"] for r in rows)}


# ---------------------------------------------------------------- 7. calls (written by the agent)
def start_call(call_id: str, started: str) -> None:
    """Add a row when a call connects."""
    with connect() as conn:
        conn.execute("INSERT OR REPLACE INTO calls (call_id, started) VALUES (?, ?)", (call_id, started))


def finish_call(call_id: str, ended: str, transcript: str, summary: str, outcome: str) -> None:
    """Fill in the row when the caller leaves."""
    with connect() as conn:
        conn.execute("UPDATE calls SET ended=?, transcript=?, summary=?, outcome=? WHERE call_id=?",
                     (ended, transcript, summary, outcome, call_id))


# ---------------------------------------------------------------- 8. for the dashboard
def recent_orders(n: int = 8) -> list[dict]:
    return _rows("SELECT o.number, c.name AS customer, o.items, o.status, o.arrival_date "
                 "FROM orders o JOIN customers c ON c.id = o.customer_id ORDER BY o.number DESC LIMIT ?", (n,))


def recent_returns(n: int = 8) -> list[dict]:
    return _rows("SELECT id, order_number, item, reason, status, created FROM returns ORDER BY id DESC LIMIT ?", (n,))


def recent_calls(n: int = 30) -> list[dict]:
    return _rows("SELECT call_id, started, ended, transcript, summary, outcome FROM calls ORDER BY started DESC LIMIT ?", (n,))
