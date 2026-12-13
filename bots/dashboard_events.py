"""Sends live events from the agent to the dashboard (dashboard/server.py).

Where it sits in the system:
    pipeline and tools (bots/acme_agent.py, bots/acme_flow.py) -> publish() -> HTTP POST /event
        -> dashboard/server.py -> WebSocket -> the browser page

Fire-and-forget: each event is an HTTP POST made in a background task with a short
timeout. If the dashboard is not running the error is swallowed, so the agent never
notices (a dashboard problem must never slow down or break a phone call).

An event is a small dict: {"type": "user_text", "call_id": "...", "ts": 1.7e9, ...}
Types: call_started, call_ended, user_text, bot_text, tool_call, node, latency,
       interruption, summary, frames (batches of pipeline hops for the Conveyor tab)

You do not run this file; it is imported by the agent.
"""

# ---------------------------------------------------------------- 1. imports and settings
import asyncio
import json
import os
import time

import httpx
from pipecat.frames.frames import (
    AudioRawFrame, BotStartedSpeakingFrame, BotStoppedSpeakingFrame, CancelFrame, ControlFrame, DataFrame, EndFrame,
    InterruptionFrame, SystemFrame,
)
from pipecat.observers.base_observer import BaseObserver, FramePushed
from pipecat.processors.aggregators.llm_response_universal import LLMAssistantAggregator, LLMUserAggregator
from pipecat.services.llm_service import LLMService
from pipecat.services.stt_service import STTService
from pipecat.services.tts_service import TTSService
from pipecat.transports.base_input import BaseInputTransport
from pipecat.transports.base_output import BaseOutputTransport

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


# ---------------------------------------------------------------- 4. watching every hop for the Conveyor tab
# The seven stations of the course's conveyor belt, matched by CLASS (the pipeline holds the real objects).
STATIONS = [
    (BaseInputTransport, "ear"), (STTService, "listener"), (LLMUserAggregator, "turn"), (LLMService, "thinker"),
    (TTSService, "speaker"), (BaseOutputTransport, "mouth"), (LLMAssistantAggregator, "notebook"),
]
# Frames that fire constantly and teach nothing: skipped. Matched by class name anywhere in the frame's MRO.
NOISE = {"MetricsFrame", "UserSpeakingFrame", "BotSpeakingFrame", "ServiceMetadataFrame", "AggregatedTextProgressFrame",
         "HeartbeatFrame"}
FLUSH_SECS = 0.15      # how often the buffer is sent
MAX_ITEMS = 120        # most individual hops in one batch (protects the browser)
MAX_BUFFER = 2000      # most hops held between two flushes (protects memory if the dashboard is slow)


def station_of(processor) -> str | None:
    """Which station a processor is, or None (Pipeline source/sink, RTVI, ... are not on the belt)."""
    for cls, name in STATIONS:
        if isinstance(processor, cls):
            return name
    return None


def kind_of(frame) -> str:
    return "system" if isinstance(frame, SystemFrame) else "control" if isinstance(frame, ControlFrame) else "data"


def short_text(frame) -> str:
    """The words a frame carries, or the tool name + arguments for function calls (max 80 characters)."""
    text = getattr(frame, "text", None)
    if not isinstance(text, str):
        name = getattr(frame, "function_name", None)
        if name is None and getattr(frame, "function_calls", None):
            name = ", ".join(c.function_name for c in frame.function_calls)
        if name is None:
            return ""
        args = getattr(frame, "arguments", None)
        text = f"{name}({json.dumps(args, ensure_ascii=False)})" if args else str(name)
    text = " ".join(text.split())
    return text if len(text) <= 80 else text[:79] + "…"


class FrameTapObserver(BaseObserver):
    """Reports each frame hop between the seven stations, so the Conveyor tab can show real frames moving.

    Cheap on purpose: on_push_frame only appends to a list. A background task wakes every ~150 ms and sends
    ONE "frames" event. Audio frames (50+ per second) are only counted per hop, never sent one by one."""

    def __init__(self, call_id: str, narrator=None):
        super().__init__()
        self._call_id = call_id
        self._narrator = narrator              # optional: bots/class_log.py prints the same hops as a story
        self._t0 = time.monotonic()
        self._hops: list[dict] = []
        self._audio: dict[tuple, int] = {}      # (frame class, src, dst) -> how many since the last flush
        self._task: asyncio.Task | None = None

    async def on_push_frame(self, data: FramePushed):
        try:
            src, dst = station_of(data.source), station_of(data.destination)
            if src is None or dst is None:
                return
            frame = data.frame
            names = {c.__name__ for c in type(frame).__mro__}
            if names & NOISE or any("TransportMessage" in n for n in names):
                return
            if self._task is None:
                self._task = asyncio.get_running_loop().create_task(self._flush_loop())
            name = type(frame).__name__
            if self._narrator:
                if isinstance(frame, AudioRawFrame):
                    self._narrator.audio_frame(src, dst, kind_of(frame))
                else:
                    self._narrator.hop(frame, src, dst, kind_of(frame))
            if isinstance(frame, AudioRawFrame):
                key = (name, kind_of(frame), src, dst)
                self._audio[key] = self._audio.get(key, 0) + 1
            elif len(self._hops) < MAX_BUFFER:
                self._hops.append({"t": round((time.monotonic() - self._t0) * 1000), "frame": name, "kind": kind_of(frame),
                                   "src": src, "dst": dst, "dir": "up" if data.direction.name == "UPSTREAM" else "down",
                                   "text": short_text(frame)})
            if isinstance(frame, (EndFrame, CancelFrame)):
                self._flush()                   # the call is over: send what is left, then stop the timer
                self._stop()
        except Exception:
            pass                                # an observer must never break the call

    def _flush(self) -> None:
        if not self._hops and not self._audio:
            return
        items, self._hops = self._hops[:MAX_ITEMS], self._hops[MAX_ITEMS:]
        dropped = len(self._hops)
        self._hops = []                         # whatever did not fit is dropped, not queued (stay live, not late)
        for (frame, kind, src, dst), count in self._audio.items():
            items.append({"frame": frame, "kind": kind, "src": src, "dst": dst, "count": count})
        self._audio = {}
        publish(self._call_id, "frames", items=items, dropped=dropped)

    async def _flush_loop(self) -> None:
        try:
            while True:
                await asyncio.sleep(FLUSH_SECS)
                self._flush()
                if self._narrator:
                    self._narrator.tick()
        except Exception:
            pass

    def _stop(self) -> None:
        if self._task:
            self._task.cancel()
            self._task = None
