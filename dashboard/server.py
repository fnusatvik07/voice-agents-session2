"""Live dashboard server for the Acme phone line.

Where it sits in the system:
    agent (bots/dashboard_events.py) --POST /event--> THIS SERVER --WebSocket /ws--> dashboard/index.html
                                                           |
                                                           +-- reads past calls, orders, returns from store/acme.db

    uv run dashboard/server.py        ->  http://localhost:8091   (another port: DASHBOARD_PORT=8092)

The page is dashboard/index.html + static/style.css + static/app.js (no build step).

The agent POSTs small events to /event. This server keeps the live calls in memory,
pushes every event to the open browser page, and the page draws it.
"""

# ---------------------------------------------------------------- 1. imports and shared state
import asyncio
import os
import sqlite3
import sys
import time
from pathlib import Path

import httpx
import uvicorn
from dotenv import load_dotenv
from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from store import db  # noqa: E402

load_dotenv()

DEFAULT_PORT = 8091
RECENT_CALLS = 30       # how many past calls the page lists
RECENT_ROWS = 8         # rows in each database table on the page
CHECK_TIMEOUT = 2.0     # seconds each connection check may take
AGENT_URL = "http://localhost:7860/"          # the Pipecat agent server
NGROK_API = "http://127.0.0.1:4040/api/tunnels"  # ngrok's local API
HERE = Path(__file__).parent

app = FastAPI()
live: dict[str, dict] = {}          # call_id -> everything we know about that call
viewers: set[WebSocket] = set()     # open dashboard pages
events_received = 0                 # how many events the agent has sent us


# ---------------------------------------------------------------- 2. what we remember about a call
def new_call(call_id: str) -> dict:
    """An empty call record; apply() fills it in as events arrive."""
    return {"call_id": call_id, "started": None, "ended": None, "channel": "", "caller": None, "node": "",
            "transcript": [], "tools": [], "latencies": [], "interruptions": 0, "summary": "", "outcome": "",
            # timelines with timestamps, so the page can draw things in order (added for the tabs):
            "latency_log": [], "interruption_log": [], "node_log": []}


STALE_SECS = 300   # a "live" call with no news for 5 minutes was cut off (e.g. the agent restarted mid-call)


def apply(event: dict) -> None:
    """Update the in-memory call with one event."""
    call = live.setdefault(event["call_id"], new_call(event["call_id"]))
    kind, ts = event["type"], event["ts"]
    call["last_event"] = ts
    if kind == "call_started":
        call.update(started=ts, channel=event.get("channel", ""), caller=event.get("caller"))
    elif kind == "call_ended":
        call["ended"] = ts
    elif kind in ("user_text", "bot_text"):
        who = "caller" if kind == "user_text" else "agent"
        call["transcript"].append({"who": who, "text": event["text"], "ts": ts})
    elif kind == "tool_call":
        tool = {key: event.get(key) for key in ("name", "args", "result", "duration_ms")}
        call["tools"].append({**tool, "ts": ts})
    elif kind == "node":
        call["node"] = event["name"]
        call["node_log"].append({"name": event["name"], "ts": ts})
    elif kind == "latency":
        call["latencies"].append(event["seconds"])
        call["latency_log"].append({"seconds": event["seconds"], "ts": ts})
    elif kind == "interruption":
        call["interruptions"] += 1
        call["interruption_log"].append(ts)
    elif kind == "summary":
        call.update(summary=event["summary"], outcome=event["outcome"])


def past_calls() -> list[dict]:
    """Finished calls from the database that this server did not see live."""
    out = []
    for row in db.recent_calls(RECENT_CALLS):
        if row["call_id"] in live:
            continue
        call = new_call(row["call_id"])
        call.update(summary=row["summary"] or "", outcome=row["outcome"] or "", past=True,
                    started_iso=row["started"], ended_iso=row["ended"])
        for line in (row["transcript"] or "").splitlines():
            who, _, text = line.partition(": ")
            call["transcript"].append({"who": who.lower(), "text": text, "ts": 0})
        out.append(call)
    return out


# ---------------------------------------------------------------- 3. the routes
@app.post("/event")
async def receive(event: dict):
    """The agent sends every event here. Remember it, then push it to every open page."""
    global events_received
    events_received += 1
    if event.get("type") != "frames":   # frame hops (Conveyor tab) are only passed on: not stored, no call record
        apply(event)
    for ws in list(viewers):
        try:
            await ws.send_json(event)
        except Exception:
            viewers.discard(ws)
    return {"ok": True}


@app.get("/api/state")
async def state():
    """Everything the page needs when it first opens or reconnects."""
    now = time.time()
    for call in live.values():       # close calls that never sent "call_ended", so they don't stay LIVE forever
        if not call["ended"] and now - call.get("last_event", now) > STALE_SECS:
            call["ended"] = call["last_event"]
    return {"live": list(live.values()), "past": past_calls()}


@app.get("/api/info")
async def info():
    """The number to call, shown in the page header (empty if TWILIO_PHONE_NUMBER is not set)."""
    return {"phone_number": os.getenv("TWILIO_PHONE_NUMBER", "")}


@app.get("/api/db")
async def database():
    return {"orders": db.recent_orders(RECENT_ROWS), "returns": db.recent_returns(RECENT_ROWS)}


# ---------------------------------------------------------------- 3b. the Database tab (read-only)
def read_table(sql: str) -> list[dict]:
    """Run one SELECT on a read-only connection, so this page can never change the data."""
    try:
        conn = sqlite3.connect(f"file:{db.DB_PATH}?mode=ro", uri=True)
        conn.row_factory = sqlite3.Row
        with conn:
            return [dict(r) for r in conn.execute(sql).fetchall()]
    except sqlite3.Error:
        return []


@app.get("/api/tables")
async def tables():
    """All four tables for the Database tab. Newest first; products sorted by name."""
    return {
        "orders": read_table("SELECT o.number, c.name AS customer, o.items, o.status, o.ship_date, o.arrival_date "
                             "FROM orders o LEFT JOIN customers c ON c.id = o.customer_id ORDER BY o.number DESC"),
        "returns": read_table("SELECT id, order_number, item, reason, status, created FROM returns ORDER BY id DESC"),
        "products": read_table("SELECT id, name, colour, price, stock FROM products ORDER BY name, colour"),
        "customers": read_table("SELECT id, name, phone, email FROM customers ORDER BY id"),
    }


# ---------------------------------------------------------------- 3c. connection health (the System tab)
# Every check returns {"id", "label", "status": ok|warn|bad, "detail"}. No secret is ever put in a result:
# only booleans, status words and the public phone number / tunnel address.
def result(id_: str, label: str, status: str, detail: str, **extra) -> dict:
    return {"id": id_, "label": label, "status": status, "detail": detail, **extra}


async def check_agent(client: httpx.AsyncClient) -> dict:
    """Is the Pipecat agent server answering on port 7860?"""
    try:
        r = await client.get(AGENT_URL)
        return result("agent", "Agent server", "ok", f"answering at {AGENT_URL} (HTTP {r.status_code})")
    except Exception:
        return result("agent", "Agent server", "bad", f"nothing answers at {AGENT_URL}. Start it with: uv run bots/acme_agent.py")


async def check_ngrok(client: httpx.AsyncClient) -> tuple[dict, str]:
    """Is ngrok running, and does its tunnel point at the agent's port? Also returns the public URL for Twilio."""
    try:
        tunnels = (await client.get(NGROK_API)).json().get("tunnels", [])
    except Exception:
        return result("ngrok", "ngrok tunnel", "bad", "ngrok is not running (nothing at 127.0.0.1:4040)"), ""
    if not tunnels:
        return result("ngrok", "ngrok tunnel", "bad", "ngrok is running but has no tunnel open"), ""
    tunnel = next((t for t in tunnels if t.get("public_url", "").startswith("https")), tunnels[0])
    public, target = tunnel.get("public_url", ""), tunnel.get("config", {}).get("addr", "")
    if target.rstrip("/").endswith(":7860"):
        return result("ngrok", "ngrok tunnel", "ok", f"{public}  forwards to  {target}", url=public), public
    return result("ngrok", "ngrok tunnel", "warn", f"{public} forwards to {target}, not port 7860", url=public), public


async def check_twilio(client: httpx.AsyncClient, ngrok_url: str) -> list[dict]:
    """Twilio account status, and whether our number's voice webhook is the ngrok URL + '/'."""
    sid, token, number = (os.getenv(k, "") for k in ("TWILIO_ACCOUNT_SID", "TWILIO_AUTH_TOKEN", "TWILIO_PHONE_NUMBER"))
    if not (sid and token):
        return [result("twilio", "Twilio account", "warn", "TWILIO_ACCOUNT_SID / TWILIO_AUTH_TOKEN not set (browser calls still work)")]
    base = f"https://api.twilio.com/2010-04-01/Accounts/{sid}"
    try:
        account = await client.get(f"{base}.json", auth=(sid, token))
        if account.status_code != 200:
            return [result("twilio", "Twilio account", "bad", f"Twilio rejected the credentials (HTTP {account.status_code})")]
        rows = [result("twilio", "Twilio account", "ok" if account.json().get("status") == "active" else "warn",
                       f"account is {account.json().get('status', 'unknown')}")]
        if not number:
            return rows + [result("webhook", "Twilio webhook", "warn", "TWILIO_PHONE_NUMBER is not set")]
        found = await client.get(f"{base}/IncomingPhoneNumbers.json", auth=(sid, token), params={"PhoneNumber": number})
        numbers = found.json().get("incoming_phone_numbers", [])
        if not numbers:
            return rows + [result("webhook", "Twilio webhook", "bad", f"{number} is not a number on this Twilio account")]
        hook = numbers[0].get("voice_url") or ""
        if not ngrok_url:
            return rows + [result("webhook", "Twilio webhook", "warn", f"{number} calls {hook or 'nothing'} (ngrok is down, cannot compare)")]
        want = ngrok_url.rstrip("/") + "/"
        if hook == want:
            return rows + [result("webhook", "Twilio webhook", "ok", f"{number} rings {hook}  (matches ngrok)")]
        return rows + [result("webhook", "Twilio webhook", "bad", f"{number} calls {hook or 'nothing'} but ngrok is {want}. Update the number's voice webhook.")]
    except Exception:
        return [result("twilio", "Twilio account", "warn", "could not reach api.twilio.com within 2 s")]


def check_keys() -> list[dict]:
    """Which API keys are configured: yes / no only, never the value."""
    names = {"OpenAI": "OPENAI_API_KEY", "AssemblyAI": "ASSEMBLYAI_API_KEY", "Deepgram": "DEEPGRAM_API_KEY",
             "Cartesia": "CARTESIA_API_KEY", "Twilio": "TWILIO_AUTH_TOKEN"}
    keys = {label: bool(os.getenv(var)) for label, var in names.items()}
    missing_needed = [k for k in ("OpenAI", "Cartesia") if not keys[k]] + ([] if keys["Deepgram"] or keys["AssemblyAI"] else ["speech-to-text"])
    keys_row = result("keys", "API keys configured", "bad" if missing_needed else "ok",
                      ", ".join(f"{k}: {'yes' if v else 'no'}" for k, v in keys.items()), keys=keys)
    stt = "Deepgram" if keys["Deepgram"] else ("AssemblyAI" if keys["AssemblyAI"] else "none")
    stt_row = result("stt", "Speech-to-text in use", "ok" if stt != "none" else "bad",
                     f"{stt} ({'Deepgram key found' if keys['Deepgram'] else 'no Deepgram key, so falling back to AssemblyAI'})")
    return [keys_row, stt_row]


def check_database() -> dict:
    """Is the SQLite file there, and how many rows does each table hold?"""
    if not Path(db.DB_PATH).exists():
        return result("database", "Database file", "bad", "store/acme.db not found. Run: uv run python store/seed.py")
    counts = {}
    for table in ("orders", "returns", "products", "customers", "calls"):
        rows = read_table(f"SELECT count(*) AS n FROM {table}")
        counts[table] = rows[0]["n"] if rows else 0
    detail = ", ".join(f"{n} {t}" for t, n in counts.items())
    return result("database", "Database file", "ok", f"{Path(db.DB_PATH).name}: {detail}", counts=counts)


@app.get("/api/health")
async def health():
    """Run every connection check at once (each limited to ~2 s) and return them as a list of status rows."""
    async with httpx.AsyncClient(timeout=CHECK_TIMEOUT) as client:
        agent_row, (ngrok_row, ngrok_url) = await asyncio.gather(check_agent(client), check_ngrok(client))
        twilio_rows = await check_twilio(client, ngrok_url)   # needs the tunnel address, so it runs after ngrok
    now_live = sum(1 for c in live.values() if not c["ended"])
    checks = [
        result("dashboard", "Dashboard server", "ok", f"this page is served here; {len(viewers)} browser page(s) connected over WebSocket"),
        agent_row, ngrok_row, *twilio_rows, *check_keys(), check_database(),
        result("calls", "Live calls", "ok", f"{now_live} in progress, {len(live)} seen since this server started"),
        result("events", "Events received", "ok" if events_received else "warn",
               f"{events_received} from the agent" if events_received else "none yet: the agent has not sent anything"),
    ]
    return {"checked_at": time.time(), "checks": checks}


@app.websocket("/ws")
async def ws_endpoint(ws: WebSocket):
    """One open dashboard page. We only send to it; whatever it sends is ignored."""
    await ws.accept()
    viewers.add(ws)
    try:
        while True:
            await ws.receive_text()
    except (WebSocketDisconnect, asyncio.CancelledError):
        viewers.discard(ws)


STARTED = str(int(time.time()))   # changes on every server start: appended to the css/js links so browsers re-fetch them


@app.get("/")
async def index():
    html = (HERE / "index.html").read_text().replace("__V__", STARTED)
    return HTMLResponse(html, headers={"Cache-Control": "no-store"})


class FreshStaticFiles(StaticFiles):
    """Static files that the browser must re-check every time (a stale app.js once made a new tab button do nothing)."""

    async def get_response(self, path, scope):
        response = await super().get_response(path, scope)
        response.headers["Cache-Control"] = "no-cache"
        return response


app.mount("/static", FreshStaticFiles(directory=HERE / "static"), name="static")


# ---------------------------------------------------------------- 4. start
if __name__ == "__main__":
    port = int(os.getenv("DASHBOARD_PORT", str(DEFAULT_PORT)))
    uvicorn.run(app, host="127.0.0.1", port=port, log_level="warning")
