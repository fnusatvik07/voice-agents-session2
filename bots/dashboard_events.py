"""Sends live events from the agent to the dashboard (dashboard/server.py).

Where it sits in the system:
    pipeline and tools (bots/acme_agent.py, bots/acme_flow.py) -> publish() -> HTTP POST /event
        -> dashboard/server.py -> WebSocket -> the browser page

Fire-and-forget: each event is an HTTP POST made in a background task with a short
timeout. If the dashboard is not running the error is swallowed, so the agent never
notices (a dashboard problem must never slow down or break a phone call).

An event is a small dict: {"type": "user_text", "call_id": "...", "ts": 1.7e9, ...}
Types: call_started, call_ended, user_text, bot_text, tool_call, node, latency,
       interruption, summary

You do not run this file; it is imported by the agent.
"""

# ---------------------------------------------------------------- 1. imports and settings
import asyncio
import os
import time

import httpx
from pipecat.frames.frames import BotStartedSpeakingFrame, BotStoppedSpeakingFrame, InterruptionFrame
from pipecat.observers.base_observer import BaseObserver, FramePushed

POST_TIMEOUT_SECS = 0.5   # never wait long for the dashboard
RETRY_AFTER_SECS = 5      # after a failure, stay quiet this long

_client = httpx.AsyncClient(timeout=POST_TIMEOUT_SECS)
_down_until = 0.0                        # while now < this, skip sending
_background: set[asyncio.Task] = set()   # keeps references so running tasks are not garbage collected


# ---------------------------------------------------------------- 2. sending one event
async def _post(event: dict) -> None:
    global _down_until
    try:
        url = os.getenv("DASHBOARD_URL", "http://localhost:8091")  # read late: .env loads after import
        await _client.post(f"{url}/event", json=event)
    except Exception:
        _down_until = time.time() + RETRY_AFTER_SECS  # dashboard is not running


def publish(call_id: str, type_: str, **data) -> None:
    """Send one event. Returns immediately; never raises."""
    if time.time() < _down_until:
        return
    event = {"type": type_, "call_id": call_id, "ts": time.time(), **data}
    try:
        task = asyncio.get_running_loop().create_task(_post(event))
    except RuntimeError:
        return  # no running event loop (for example in a plain script)
    _background.add(task)
    task.add_done_callback(_background.discard)


# ---------------------------------------------------------------- 3. watching the pipeline for interruptions
class InterruptionObserver(BaseObserver):
    """Reports each time the caller talks over the bot.

    Pipecat sends an InterruptionFrame at the start of EVERY caller turn (to clear anything waiting), even when
    the bot is silent. Only the ones that arrive while the bot is speaking are real interruptions, so we track
    whether the bot is speaking and count only those."""

    def __init__(self, call_id: str):
        super().__init__()
        self._call_id = call_id
        self._seen: set[int] = set()
        self._bot_speaking = False

    async def on_push_frame(self, data: FramePushed):
        frame = data.frame
        if frame.id in self._seen:            # the same frame is seen at every processor: handle it once
            return
        if isinstance(frame, BotStartedSpeakingFrame):
            self._seen.add(frame.id); self._bot_speaking = True
        elif isinstance(frame, BotStoppedSpeakingFrame):
            self._seen.add(frame.id); self._bot_speaking = False
        elif isinstance(frame, InterruptionFrame):
            self._seen.add(frame.id)
            if self._bot_speaking:
                publish(self._call_id, "interruption")
