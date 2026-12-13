"""Class mode: a colourful, narrated terminal log of one phone call. Off unless CLASS_LOG=1.

Where it sits in the system:
    pipeline hops --FrameTapObserver (bots/dashboard_events.py)--> THIS FILE --> one clear line per moment, in the terminal
    Pipecat's own DEBUG flood is switched off, so the screen shows only the story below.

Each line:   +time  icon  what happened                         [kind] FrameName  Station -> Station
    kind colours match the notebooks and the dashboard:  system = violet, data = blue, control = amber.

Run it with `make show` (phone) or `make show-web` (browser). Nothing here changes what the agent does.
"""

# ---------------------------------------------------------------- 1. imports and colours
import json
import os
import re
import sys
import time

from loguru import logger
from pipecat.frames.frames import (
    BotStartedSpeakingFrame, BotStoppedSpeakingFrame, FunctionCallInProgressFrame, FunctionCallResultFrame,
    InterimTranscriptionFrame, InterruptionFrame, LLMFullResponseEndFrame, LLMFullResponseStartFrame, LLMTextFrame,
    TranscriptionFrame, UserStartedSpeakingFrame, UserStoppedSpeakingFrame,
)

R, BOLD, DIM, GREY = "\033[0m", "\033[1m", "\033[2m", "\033[90m"
def fg(n): return f"\033[38;5;{n}m"
KIND_COLOUR = {"system": fg(141), "data": fg(75), "control": fg(214)}   # violet, blue, amber
GREEN, ORANGE, RED, CYAN, WHITE = fg(113), fg(209), fg(203), fg(80), fg(255)
STATION_NAME = {"ear": "Ear", "listener": "Listener", "turn": "Turn judge", "thinker": "Thinker",
                "speaker": "Speaker", "mouth": "Mouth", "notebook": "Notebook"}
LINE = "━" * 100
WIDTH = 62                    # how wide the left (story) column is before the [kind] column starts
AUDIO_EVERY_SECS = 3.0        # the audio counter line appears this often while audio flows
INTERIM_EVERY_SECS = 0.5      # partial transcripts arrive many times a second: show at most this often


def enabled() -> bool:
    return os.getenv("CLASS_LOG") == "1"


def visible_len(text: str) -> int:
    return len(re.sub(r"\033\[[0-9;]*m", "", text))


def clip(text: str, n: int = 70) -> str:
    text = " ".join(str(text).split())
    return text if len(text) <= n else text[: n - 1] + "…"


# ---------------------------------------------------------------- 2. silencing Pipecat's DEBUG flood
def terminal_sink(message) -> None:
    """The only loguru handler in class mode: narrates two runner lines, shows warnings and errors, drops the rest."""
    record = message.record
    text = record["message"]
    if text.startswith("POST ") and text.endswith(" XML"):
        stamp(f"☎  {BOLD}POST /{R}  Twilio asks \"a call came in, what now?\"  {GREY}→ we answer: stream the call to wss://…/ws{R}")
    elif text == "WebSocket connection accepted":
        stamp(f"🔌 {BOLD}WebSocket /ws connected{R}  {GREY}· Twilio sends the voice here as little audio messages{R}")
    elif record["level"].no >= 30:   # WARNING and above are worth a teacher's attention
        stamp(f"{RED}⚠  {record['level'].name.lower()}: {clip(text, 110)}{R}")


def install() -> None:
    """Make every handler Pipecat's runner adds on stderr our terminal sink instead (it calls logger.add after import)."""
    logger.remove()
    original_add = logger.add

    def add(sink, *args, **kwargs):
        if sink is sys.stderr:                # the runner's DEBUG handler: replace it with ours
            return original_add(terminal_sink, level="DEBUG", format="{message}")
        return original_add(sink, *args, **kwargs)

    logger.add = add
    original_add(terminal_sink, level="DEBUG", format="{message}")


def stamp(text: str) -> None:
    print(f" {GREY}{time.strftime('%H:%M:%S')}{R}  {text}", flush=True)


# ---------------------------------------------------------------- 3. one call's narrator
class CallNarrator:
    """Turns frame hops into lines. Each frame is shown once (the first hop it makes), not at every station."""

    def __init__(self, call_id: str, is_phone: bool, stt, llm, tts):
        self.t0 = time.monotonic()
        self.seen: set[int] = set()
        self.bot_speaking = False
        self.reply, self.reply_chunks = "", 0
        self.tools: dict[str, float] = {}         # tool_call_id -> when it started
        self.audio = {"in": 0, "out": 0}
        self.audio_since = time.monotonic()
        self.last_interim = 0.0
        name = lambda obj, tail: type(obj).__name__.replace(tail, "")
        print(f"\n{WHITE}{LINE}{R}")
        print(f" 📞 {BOLD}New call{R}  {GREY}{call_id}{R}  ({'phone' if is_phone else 'browser'})")
        print(f"{WHITE}{LINE}{R}")
        self.line("🏗 ", f"pipeline built: {BOLD}input → STT({name(stt, 'STTService')}) → user_agg → LLM({getattr(llm._settings, 'model', '?')})"
                         f" → TTS({name(tts, 'TTSService')}) → output → assistant_agg{R}")

    # -- printing
    def line(self, icon: str, story: str, frame=None, src=None, dst=None, kind=None) -> None:
        left = f"{icon} {story}"
        right = ""
        if frame:
            colour = KIND_COLOUR[kind]
            arrow = f"  {DIM}{STATION_NAME[src]} → {STATION_NAME[dst]}{R}" if src and dst else ""
            right = f"{colour}[{kind}]{R} {colour}{frame}{R}{arrow}"
        gap = " " * max(2, WIDTH - visible_len(left))
        print(f" {GREY}+{time.monotonic() - self.t0:6.1f}s{R}  {left}{gap}{right}", flush=True)

    # -- called by the FrameTapObserver
    def hop(self, frame, src: str, dst: str, kind: str) -> None:
        name = type(frame).__name__
        first = frame.id not in self.seen
        if first:
            self.seen.add(frame.id)
            if len(self.seen) > 5000:
                self.seen.clear()
        if isinstance(frame, LLMTextFrame):        # words: counted on every first hop, printed when the reply ends
            if first:
                self.reply += frame.text; self.reply_chunks += 1
            return
        if not first:
            return
        args = (name, src, dst, kind)
        if isinstance(frame, UserStartedSpeakingFrame):
            self.line("🗣 ", "caller started speaking", *args)
        elif isinstance(frame, InterimTranscriptionFrame):
            if time.monotonic() - self.last_interim > INTERIM_EVERY_SECS:
                self.last_interim = time.monotonic()
                self.line("…", f"{DIM}\"{clip(frame.text, 40)}\"{R}", *args)
        elif isinstance(frame, TranscriptionFrame):
            self.line("📝", f"{BOLD}\"{clip(frame.text, 44)}\"{R}", *args)
        elif isinstance(frame, UserStoppedSpeakingFrame):
            self.line("⏹ ", "caller finished  (Smart Turn)", *args)
        elif isinstance(frame, LLMFullResponseStartFrame):
            self.reply, self.reply_chunks = "", 0
            self.line("🧠", "LLM thinking…", *args)
        elif isinstance(frame, LLMFullResponseEndFrame):
            if self.reply.strip():
                self.line("🧠", f"reply: \"{clip(self.reply, 40)}\"  {GREY}(LLMText ×{self.reply_chunks}){R}", *args)
        elif isinstance(frame, FunctionCallInProgressFrame):
            self.tools[frame.tool_call_id] = time.monotonic()
            arguments = ", ".join(f"{k}={json.dumps(v, ensure_ascii=False)}" for k, v in (frame.arguments or {}).items())
            self.line("🔧", f"tool {BOLD}{frame.function_name}{R}({clip(arguments, 38)})", *args)
        elif isinstance(frame, FunctionCallResultFrame):
            took = time.monotonic() - self.tools.pop(frame.tool_call_id, time.monotonic())
            self.line("🔧", f"  ↳ {clip(json.dumps(frame.result, ensure_ascii=False, default=str), 40)}  {GREY}({took * 1000:.0f} ms){R}", *args)
        elif isinstance(frame, BotStartedSpeakingFrame):
            self.bot_speaking = True
            self.line("🔊", "bot speaking …", *args)
        elif isinstance(frame, BotStoppedSpeakingFrame):
            self.bot_speaking = False
            self.line("🔊", "bot finished", *args)
        elif isinstance(frame, InterruptionFrame) and self.bot_speaking:
            self.line("✋", f"{BOLD}INTERRUPTION{R}: caller talked over the bot → queued words dropped", *args)

    def audio_frame(self, src: str, dst: str, kind: str) -> None:
        self.audio["in" if src == "ear" else "out"] += 1

    def tick(self) -> None:
        """Every few seconds, ONE compact line for the audio (about 50 frames a second each way), never one per frame."""
        now = time.monotonic()
        if now - self.audio_since < AUDIO_EVERY_SECS:
            return
        seconds, self.audio_since = now - self.audio_since, now
        n_in, n_out = self.audio["in"], self.audio["out"]
        self.audio = {"in": 0, "out": 0}
        if n_in or n_out:
            print(f" {GREY}+{now - self.t0:6.1f}s  🎙 audio frames: in ~{n_in / seconds:.0f}/s (Ear → Listener)"
                  f" · out ~{n_out / seconds:.0f}/s (Speaker → Mouth){R}", flush=True)

    # -- called from acme_agent.py
    def filler(self, text: str) -> None:
        self.line("💬", f"filler: \"{text}\"")

    def ended(self, summary: str, outcome: str) -> None:
        self.line("📞", f"{BOLD}call ended{R} → summary: \"{clip(summary, 60)}\"  {GREY}(outcome: {outcome}){R}")
        print(f"{WHITE}{LINE}{R}\n", flush=True)


def for_call(call_id: str, is_phone: bool, stt, llm, tts):
    """The narrator for one call, or None when class mode is off."""
    return CallNarrator(call_id, is_phone, stt, llm, tts) if enabled() else None
