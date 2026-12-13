"""Small helpers for the Pipecat notebooks.

They let the notebooks focus on Pipecat itself:
  watch()          a processor that records every frame passing through it
  show_frames()    those frames as a colour-coded table
  frame_timeline() those frames as a picture over time
  show_stages()    several watches side by side (one per point in the pipeline)
  show_video()     open a concept video in your computer's video player
  draw_pipeline()  a picture of a pipeline's boxes
  run()            run a pipeline (optionally until something happens)
  play()           play audio bytes in the notebook
  wav_pieces()     a recording cut into 0.1 s pieces, like a live microphone
"""
import asyncio
import time
import wave
from pathlib import Path

import numpy as np

from pipecat.frames.frames import (ControlFrame, DataFrame, EndFrame, Frame, SystemFrame)
from pipecat.pipeline.pipeline import Pipeline
from pipecat.pipeline.worker import PipelineWorker
from pipecat.processors.frame_processor import FrameDirection, FrameProcessor
from pipecat.workers.runner import WorkerRunner

ROOT = Path(__file__).resolve().parent.parent
RECORDINGS = ROOT / "assets" / "audio"

KIND_COLOUR = {"system": "#7C3AED", "data": "#2563EB", "control": "#D97706", "other": "#6B7280"}
NOISE = {"OutputTransportMessageUrgentFrame", "OutputTransportMessageFrame", "MetricsFrame", "LLMServiceMetadataFrame",
         "AggregatedTextProgressFrame", "SpeechControlParamsFrame", "HeartbeatFrame", "LLMContextAssistantTurnFrame",
         "LLMAssistantPushAggregationFrame", "STTMetadataFrame", "UserSpeakingFrame", "BotSpeakingFrame"}


def kind_of(frame: Frame) -> str:
    """Which of the three kinds a frame is."""
    if isinstance(frame, SystemFrame):
        return "system"
    if isinstance(frame, DataFrame):
        return "data"
    if isinstance(frame, ControlFrame):
        return "control"
    return "other"


def detail_of(frame: Frame) -> str:
    """A short, readable description of what a frame carries."""
    for attr in ("text", "function_name"):
        if getattr(frame, attr, None):
            return repr(getattr(frame, attr))[:80]
    if getattr(frame, "audio", None):
        return f"{len(frame.audio):,} bytes of audio at {frame.sample_rate:,} Hz"
    if getattr(frame, "result", None) is not None:
        return repr(frame.result)[:80]
    return ""


class FrameWatch(FrameProcessor):
    """A see-through processor: records every frame, then passes it on unchanged."""

    def __init__(self, name="watch", hide_noise=True, print_live=False, **kwargs):
        super().__init__(name=name, **kwargs)
        self.rows, self.start = [], time.time()
        self.hide_noise, self.print_live = hide_noise, print_live

    async def process_frame(self, frame: Frame, direction: FrameDirection):
        await super().process_frame(frame, direction)
        name = type(frame).__name__
        if not (self.hide_noise and name in NOISE):
            row = {"time": round(time.time() - self.start, 2), "frame": name, "kind": kind_of(frame),
                   "direction": "↓ down" if direction == FrameDirection.DOWNSTREAM else "↑ up",
                   "carries": detail_of(frame)}
            self.rows.append(row)
            if self.print_live:
                print(f"{row['time']:6.2f}s  {row['kind']:<8} {name:<32} {row['carries']}")
        await self.push_frame(frame, direction)


def watch(name="watch", **kwargs) -> FrameWatch:
    return FrameWatch(name=name, **kwargs)


def show_frames(w: FrameWatch, limit: int | None = None, collapse=True):
    """Show recorded frames as a table; repeated frames in a row are collapsed into one line ('× 12')."""
    import pandas as pd
    from IPython.display import HTML, display
    rows = []
    for r in w.rows:
        if collapse and rows and rows[-1]["frame"] == r["frame"] and r["frame"] in (
                "LLMTextFrame", "TTSAudioRawFrame", "InputAudioRawFrame", "InterimTranscriptionFrame", "TTSTextFrame"):
            rows[-1]["count"] += 1
            if r["frame"] in ("LLMTextFrame",):
                rows[-1]["carries"] = (rows[-1]["carries"].strip("'") + r["carries"].strip("'"))[:80]
            elif r["frame"] == "InterimTranscriptionFrame":
                rows[-1]["carries"] = r["carries"]
            continue
        rows.append({**r, "count": 1})
    rows = rows[:limit] if limit else rows
    df = pd.DataFrame(rows, columns=["time", "kind", "frame", "count", "direction", "carries"])
    df["count"] = df["count"].map(lambda c: f"× {c}" if c > 1 else "")
    pill = lambda k: f"background:{KIND_COLOUR[k]};color:white;border-radius:10px;padding:1px 8px;font-weight:600"
    sty = (df.style.hide(axis="index")
           .map(lambda k: pill(k), subset=["kind"])
           .set_properties(subset=["frame"], **{"font-family": "monospace", "font-weight": "600"})
           .set_properties(subset=["carries"], **{"font-family": "monospace", "color": "#374151"})
           .set_properties(**{"text-align": "left", "font-size": "13px"})
           .format({"time": "{:.2f}s"}))
    display(HTML(sty.to_html()))


def frame_timeline(w: FrameWatch, title="Frames over time"):
    """A picture: every frame as a dot, one row per frame type, coloured by kind."""
    import matplotlib.pyplot as plt
    names = list(dict.fromkeys(r["frame"] for r in w.rows))
    fig, ax = plt.subplots(figsize=(11, 0.42 * len(names) + 1.2))
    for r in w.rows:
        ax.scatter(r["time"], names.index(r["frame"]), s=36, color=KIND_COLOUR[r["kind"]], zorder=3)
    ax.set_yticks(range(len(names)), names, fontfamily="monospace", fontsize=9)
    ax.invert_yaxis(); ax.grid(axis="x", alpha=.3); ax.set_xlabel("seconds")
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for k, c in KIND_COLOUR.items():
        if k != "other":
            ax.scatter([], [], color=c, label=f"{k} frame")
    ax.legend(loc="lower right", fontsize=9, frameon=False)
    ax.set_title(title, loc="left", fontweight="bold")
    plt.tight_layout(); plt.show()


def show_stages(*watches):
    """Several watches side by side: what each point of the pipeline saw, in order.
    Put a watch after each processor to see that processor's output."""
    import pandas as pd
    from IPython.display import HTML, display
    cols = {}
    for w in watches:
        cols[w.name] = [f"{r['frame']} {r['carries']}".strip() for r in w.rows]
    n = max(len(v) for v in cols.values())
    df = pd.DataFrame({k: v + [""] * (n - len(v)) for k, v in cols.items()})
    sty = (df.style.hide(axis="index")
           .set_properties(**{"font-family": "monospace", "font-size": "12.5px", "text-align": "left"}))
    display(HTML(sty.to_html()))


def show_video(name: str):
    """Open one of the concept videos in your computer's own video player (with sound).

    Why not play it inside the notebook? VS Code's notebook player can't reliably play video and
    sound, so we hand the file to the system player instead: QuickTime on a Mac, the Films & TV app
    on Windows, the default player on Linux. Close its window when you're done."""
    import os, subprocess, sys
    path = ROOT / "assets" / "videos" / f"{name}.mp4"
    if os.environ.get("NB_BUILD"):                    # building the notebooks: don't pop up 16 players
        print(f"(video: {path.name})")
        return
    if sys.platform == "darwin":
        subprocess.run(["open", str(path)])
    elif sys.platform.startswith("win"):
        os.startfile(str(path))                       # noqa: available on Windows only
    else:
        subprocess.run(["xdg-open", str(path)])
    print(f"▶ Opened {path.name} in your video player. Close its window when you're done.")


def draw_pipeline(stages, title="", highlight=None, notes=None):
    """A picture of a pipeline: boxes left to right, frames flowing along the arrows."""
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyBboxPatch
    n = len(stages); w, gap = 2.3, 0.55
    fig, ax = plt.subplots(figsize=(max(6, n * (w + gap) * 0.95), 2.4 if notes else 1.9))
    colours = ["#2563EB", "#16A34A", "#D97706", "#7C3AED", "#DB2777", "#0891B2", "#4B5563"]
    for i, s in enumerate(stages):
        x = i * (w + gap)
        on = highlight is None or i in highlight
        c = colours[i % len(colours)] if on else "#C4C7CE"
        ax.add_patch(FancyBboxPatch((x, 0), w, 1, boxstyle="round,pad=0,rounding_size=0.15", fc=c + "22", ec=c, lw=2.5))
        ax.text(x + w / 2, 0.5, s, ha="center", va="center", fontsize=11, fontweight="bold", color=c, family="monospace")
        if notes:
            ax.text(x + w / 2, -0.32, notes[i], ha="center", va="center", fontsize=9, color="#4B5563")
        if i < n - 1:
            ax.annotate("", xy=(x + w + gap - 0.05, 0.5), xytext=(x + w + 0.05, 0.5),
                        arrowprops=dict(arrowstyle="-|>", color="#4B5563", lw=2))
    ax.set_xlim(-0.2, n * (w + gap) - gap + 0.2); ax.set_ylim(-0.6 if notes else -0.2, 1.35)
    ax.axis("off")
    if title:
        ax.set_title(title, loc="left", fontweight="bold")
    plt.tight_layout(); plt.show()


async def run(pipeline_or_list, frames=(), until=None, feed=None, timeout=60, quiet=True):
    """Run a pipeline once.

    frames:  frames to put in at the start (e.g. [TextFrame("hi"), EndFrame()])
    until:   a test on frames reaching the end, e.g. lambda f: isinstance(f, LLMFullResponseEndFrame);
             when it's true, the pipeline is told to finish (EndFrame)
    feed:    an async function(worker) that puts frames in over time (like a live microphone)
    """
    from loguru import logger
    if quiet:
        logger.remove(); logger.add(lambda m: None)
    stages = list(pipeline_or_list) if isinstance(pipeline_or_list, (list, tuple)) else [pipeline_or_list]

    from pipecat.observers.base_observer import BaseObserver

    class _StopWhen(BaseObserver):
        """Watches every frame anywhere in the pipeline; once `until` is true, asks the pipeline to finish."""
        fired = False
        async def on_push_frame(self, data):
            if until and not self.fired and until(data.frame):
                self.fired = True
                await worker.queue_frame(EndFrame())

    worker = PipelineWorker(Pipeline(stages), observers=[_StopWhen()] if until else [])
    runner = WorkerRunner(handle_sigint=False)
    await runner.add_workers(worker)
    if frames:
        await worker.queue_frames(list(frames))
    jobs = [runner.run()] + ([feed(worker)] if feed else [])
    try:
        await asyncio.wait_for(asyncio.gather(*jobs), timeout)
    except asyncio.TimeoutError:
        await runner.cancel()
        print(f"(stopped after {timeout} s)")
    return worker


def play(audio: bytes, sample_rate: int):
    """Play raw 16-bit audio in the notebook."""
    from IPython.display import Audio
    return Audio(np.frombuffer(bytes(audio), dtype=np.int16).astype(np.float32) / 32768, rate=sample_rate, normalize=False)


def wav_pieces(name="turn1_greeting.wav", ms=100):
    """A recording as a list of small pieces (default 0.1 s = 3,200 bytes at 16 kHz)."""
    with wave.open(str(RECORDINGS / name)) as w:
        rate, pcm = w.getframerate(), w.readframes(w.getnframes())
    size = int(rate * ms / 1000) * 2
    return [pcm[i:i + size] for i in range(0, len(pcm), size)], rate


# ---------------------------------------------------------------- typing to a pipeline (no audio)
async def _wait_for_reply(context, after: int, timeout=40):
    """Wait until the bot has written a new text reply into the context, and has gone quiet."""
    start = time.time()
    while time.time() - start < timeout:
        msgs = context.get_messages()[after:]
        replies = [m for m in msgs if m.get("role") == "assistant" and isinstance(m.get("content"), str) and m["content"].strip()]
        if replies:
            n = len(context.get_messages())
            await asyncio.sleep(1.0)                      # quiet for a second? then it's the final reply
            if len(context.get_messages()) == n:
                return replies[-1]["content"]
        await asyncio.sleep(0.2)
    return "(no reply)"


async def chat(stages, context, messages, on_start=None, timeout=120, show=True):
    """Type messages to the bot one by one and print each reply. Returns the worker.

    on_start: an async function(worker) run first (e.g. start a Flow, which makes the bot speak first)
    """
    from pipecat.frames.frames import LLMMessagesAppendFrame
    transcript = []

    async def typer(worker):
        if on_start:
            n = len(context.get_messages())
            await on_start(worker)
            reply = await _wait_for_reply(context, n)
            transcript.append(("bot", reply))
            if show: print(f"🤖 bot: {reply}\n")
        for text in messages:
            if show: print(f"🧑 you: {text}")
            n = len(context.get_messages())
            await worker.queue_frame(LLMMessagesAppendFrame(messages=[{"role": "user", "content": text}], run_llm=True))
            reply = await _wait_for_reply(context, n)
            transcript.append(("you", text)); transcript.append(("bot", reply))
            if show: print(f"🤖 bot: {reply}\n")
        await worker.queue_frame(EndFrame())

    return await run(stages, feed=typer, timeout=timeout)


def show_context(context):
    """The conversation the LLM sees, as a table (tool calls and tool results included)."""
    import json as _json
    import pandas as pd
    from IPython.display import HTML, display
    rows = []
    for m in context.get_messages():
        role, content = m.get("role"), m.get("content")
        if m.get("tool_calls"):
            content = "🔧 calls " + ", ".join(f"{c['function']['name']}({c['function']['arguments']})" for c in m["tool_calls"])
        elif role == "tool":
            content = "↳ " + str(content)
        elif isinstance(content, list):
            content = " ".join(p.get("text", "") for p in content if isinstance(p, dict))
        rows.append((role, str(content)[:160]))
    colour = {"user": "#2563EB", "assistant": "#16A34A", "tool": "#7C3AED", "developer": "#6B7280", "system": "#6B7280"}
    df = pd.DataFrame(rows, columns=["role", "message"])
    sty = (df.style.hide(axis="index")
           .map(lambda r: f"background:{colour.get(r, '#6B7280')};color:white;border-radius:10px;padding:1px 8px;font-weight:600", subset=["role"])
           .set_properties(**{"text-align": "left", "font-size": "13px"}))
    display(HTML(sty.to_html()))
