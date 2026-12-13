"""Concept diagrams for the Session 2 notebooks, written as SVG to assets/diagrams/.

    uv run python scripts/diagrams.py          # write every diagram
    uv run python scripts/diagrams.py --png    # also render PNG previews (needs Chrome) into $PREVIEW_DIR

The notebooks embed these files (see nb_common.NB.diagram), so rebuild the notebooks after changing one.
Times and sizes marked "illustrative" are examples to explain an idea, not measurements.
"""
import os
import subprocess
import sys
from pathlib import Path

from svg import (CONTROL, DATA, FAINT, GREEN, GREY, INK, KIND, LINE, MUTED, PINK, RED, SVG, SYSTEM, TEAL, tint)

OUT = Path(__file__).resolve().parent.parent / "assets" / "diagrams"
DIAGRAMS = {}


def diagram(fn):
    DIAGRAMS[fn.__name__] = fn
    return fn


def move_css(name, dist, dur, axis="X"):
    """A looping 'slide along' animation for frame dots."""
    return (f"@keyframes {name}{{0%{{transform:translate{axis}(0);opacity:0}}12%{{opacity:1}}88%{{opacity:1}}"
            f"100%{{transform:translate{axis}({dist}px);opacity:0}}}}"
            f".{name}{{animation:{name} {dur}s linear infinite}}")


# ════════════════════════════════════════════════════════════════════ Notebook 1
@diagram
def voice_agent_jobs():
    s = SVG(960, 360, "What a voice agent has to do", "Five jobs in a row, plus two that watch the whole time")
    boxes = [("🎤", "hear", "the caller's voice\narrives in tiny pieces", GREY),
             ("👂", "listen", "turn the sound\ninto words (STT)", TEAL),
             ("🧠", "think", "decide what to say\n(an LLM, maybe tools)", SYSTEM),
             ("🗣️", "speak", "turn the words\ninto sound (TTS)", GREEN),
             ("🔊", "play", "send the voice back\nto the caller", GREY)]
    x0, w, gap, y, h = 30, 150, 40, 90, 120
    for i, (icon, t, sub, c) in enumerate(boxes):
        x = x0 + i * (w + gap)
        s.box(x, y, w, h, t, sub, colour=c, mono=False, title_size=17, icon=icon)
        if i < 4:
            s.line(x + w + 4, y + h / 2, x + w + gap - 4, y + h / 2, colour=MUTED, sw=2.5)
    # the two jobs that watch everything
    s.rect(30, 238, 900, 96, fill="#F8FAFC", stroke=FAINT, sw=1.5, dash="6 5")
    s.text(50, 264, "…and at the same time, all the time:", size=13.5, colour=MUTED, weight=600)
    s.box(50, 276, 420, 46, "", "", colour=CONTROL)
    s.text(70, 305, "⏱️  Has the caller finished their turn, or just paused?", size=14, colour=CONTROL, weight=700)
    s.box(490, 276, 420, 46, "", "", colour=RED)
    s.text(510, 305, "✋  Did they talk over the bot? Then stop speaking, now.", size=14, colour=RED, weight=700)
    return s


@diagram
def waiting_vs_streaming():
    s = SVG(960, 425, "Why work in small pieces?",
            "Same caller, same AI services. The only difference is when each step is allowed to start (illustrative times).")
    x0, px = 210, 170  # x of 0 s, pixels per second

    def bar(lane_y, t0, t1, label, c, row=0):
        y = lane_y + row * 30
        s.rect(x0 + t0 * px, y, (t1 - t0) * px, 24, fill=tint(c, "33"), stroke=c, sw=1.5, r=6)
        s.text(x0 + (t0 + t1) / 2 * px, y + 16.5, label, size=12, colour=c, weight=700, anchor="middle")

    def lane(y, title, sub, bars, silence, first_sound):
        s.text(30, y + 22, title, size=15, weight=800)
        s.text(30, y + 42, sub, size=12, colour=MUTED)
        for b in bars:
            bar(y, *b)
        t0, t1 = silence
        yy = y + 132
        s.line(x0 + t0 * px, yy, x0 + t1 * px, yy, colour=RED, sw=2, head=False)
        for t in (t0, t1):
            s.line(x0 + t * px, yy - 6, x0 + t * px, yy + 6, colour=RED, sw=2, head=False)
        s.text(x0 + (t0 + t1) / 2 * px, yy + 20, f"🔇 caller hears silence: {t1 - t0:.1f} s", size=12.5, colour=RED,
               weight=700, anchor="middle")
        s.text(x0 + first_sound * px + 6, y + 14, "🔊 first sound", size=12, colour=GREEN, weight=700)
        s.line(x0 + first_sound * px, y - 2, x0 + first_sound * px, y + 118, colour=GREEN, sw=1.5, dash="4 4", head=False)

    lane(82, "One step at a time", "each step waits for the\nwhole result of the one before",
         [(0, 1.5, "caller speaks", GREY, 0), (1.5, 2.1, "listen", TEAL, 1), (2.1, 3.1, "think", SYSTEM, 2),
          (3.1, 3.8, "speak", GREEN, 3)], (1.5, 3.8), 3.8)
    lane(240, "Small pieces, all at once", "each step starts on the first\npieces that reach it",
         [(0, 1.5, "caller speaks", GREY, 0), (0.1, 1.65, "listen (while they talk)", TEAL, 1),
          (1.65, 2.5, "think", SYSTEM, 2), (1.95, 2.9, "speak", GREEN, 3)], (1.5, 2.1), 2.1)
    for t in range(0, 5):
        s.text(x0 + t * px, 414, f"{t} s", size=11, colour=FAINT, anchor="middle")
    return s


@diagram
def frame_anatomy():
    s = SVG(960, 360, "A frame is a labelled parcel", "Every frame has a type (what it is), its data, and an id Pipecat adds")
    x, y, w = 40, 80, 400
    s.rect(x, y, w, 250, fill="#FFFFFF", stroke=DATA, sw=2.5, r=14)
    s.add(f'<path d="M{x} {y + 14} a14 14 0 0 1 14 -14 h{w - 28} a14 14 0 0 1 14 14 v36 h-{w} z" fill="{DATA}"/>')
    s.text(x + 20, y + 33, "TranscriptionFrame", size=18, colour="#FFFFFF", weight=800, mono=True)
    for i, (k, v) in enumerate([("text", '"can I get a sandwich?"'), ("user_id", '"caller"'), ("timestamp", '"12:01:07"')]):
        s.text(x + 20, y + 85 + i * 30, k, size=14, colour=MUTED, mono=True)
        s.text(x + 130, y + 85 + i * 30, v, size=14, colour=INK, mono=True, weight=600)
    s.line(x + 16, y + 186, x + w - 16, y + 186, colour=LINE, sw=1.5, head=False, dash="4 4")
    s.text(x + 20, y + 214, "id", size=13, colour=FAINT, mono=True); s.text(x + 130, y + 214, "1873", size=13, colour=FAINT, mono=True)
    s.text(x + 20, y + 236, "name", size=13, colour=FAINT, mono=True)
    s.text(x + 130, y + 236, '"TranscriptionFrame#4"', size=13, colour=FAINT, mono=True)
    # call-outs
    for yy, num, t, sub in [(y + 25, "①", "the type says what it is", "the class name: processors check it with isinstance()"),
                            (y + 100, "②", "the data it carries", "different types carry different fields"),
                            (y + 222, "③", "an id and a name", "added automatically, to follow it in logs")]:
        s.line(x + w + 50, yy, x + w + 8, yy, colour=MUTED, sw=1.5)
        s.text(x + w + 60, yy + 5, f"{num} {t}", size=15, weight=700)
        s.text(x + w + 82, yy + 24, sub, size=12.5, colour=MUTED)
    return s


@diagram
def frame_examples():
    s = SVG(960, 250, "Different types carry different data", "Some frames carry content, some are just a signal: their type is the whole message")
    cards = [("InputAudioRawFrame", SYSTEM, ["audio  = 3,200 bytes", "sample_rate = 16000", "num_channels = 1"], "0.1 s of the caller's voice"),
             ("LLMTextFrame", DATA, ['text = "Sure! "'], "a few words of the AI's reply"),
             ("UserStartedSpeakingFrame", SYSTEM, ["(no data)"], "a signal: the caller began talking"),
             ("EndFrame", CONTROL, ["(no data)"], "an instruction: finish, then stop")]
    w, gap = 210, 20
    for i, (name, c, fields, means) in enumerate(cards):
        x = 30 + i * (w + gap)
        s.rect(x, 80, w, 140, fill=tint(c, "10"), stroke=c, sw=2, r=12)
        s.text(x + w / 2, 104, name, size=12.5 if len(name) > 20 else 14, colour=c, weight=800, anchor="middle", mono=True)
        for j, f in enumerate(fields):
            s.text(x + 16, 134 + j * 21, f, size=12, colour=INK if "no data" not in f else FAINT, mono=True)
        s.text(x + w / 2, 208, means, size=11.5, colour=MUTED, anchor="middle", italic=True)
    return s


@diagram
def pipeline_flow():
    """Animated: frames flowing through the five stages of a voice agent."""
    s = SVG(960, 300, "A pipeline: stages joined in a line, frames flowing through",
            "Each stage only handles the frames it understands, and passes the rest along (animated)")
    stages = [("🎤", "input", "transport", GREY), ("👂", "STT", "listen", TEAL), ("🧠", "LLM", "think", SYSTEM),
              ("🗣️", "TTS", "speak", GREEN), ("🔊", "output", "transport", GREY)]
    gaps = [("InputAudio", "RawFrame", SYSTEM), ("Transcription", "Frame", DATA), ("LLMText", "Frame", DATA), ("TTSAudio", "RawFrame", DATA)]
    x0, w, gap, y, h = 30, 112, 87, 120, 96
    for i, (icon, t, sub, c) in enumerate(stages):
        x = x0 + i * (w + gap)
        s.box(x, y, w, h, t, sub, colour=c, icon=icon, title_size=16)
        if i < 4:
            gx = x + w
            lab1, lab2, fc = gaps[i]
            s.text(gx + gap / 2, y - 22, lab1, size=11, colour=fc, weight=700, anchor="middle", mono=True)
            s.text(gx + gap / 2, y - 8, lab2, size=11, colour=fc, weight=700, anchor="middle", mono=True)
            s.line(gx + 3, y + h / 2, gx + gap - 3, y + h / 2, colour=LINE, sw=2)
            for k in range(3):
                s.add(f'<circle class="m{i}" cx="{gx + 8}" cy="{y + h / 2}" r="6.5" fill="{fc}" '
                      f'style="animation-delay:-{k * 0.6:.1f}s"/>')
            s.style(move_css(f"m{i}", gap - 18, 1.8))
    s.text(480, 262, "voice in  →  words  →  reply words  →  reply voice  →  voice out", size=14, colour=MUTED,
           weight=600, anchor="middle")
    s.legend_kinds(330, 284)
    return s


@diagram
def three_kinds():
    s = SVG(960, 396, "Three kinds of frames", "The kind decides how a frame travels, and what happens to it when the caller interrupts")
    cols = [("SYSTEM", SYSTEM, "🚑", "like an ambulance", ["jumps the queue: handled", "the moment it arrives"],
             "✅ always kept", ["InputAudioRawFrame", "InterruptionFrame", "UserStartedSpeakingFrame", "StartFrame"]),
            ("DATA", DATA, "📦", "like parcels on a belt", ["waits its turn and is", "handled in order"],
             "🗑️ thrown away if still waiting", ["TranscriptionFrame", "LLMTextFrame", "TTSAudioRawFrame", "TextFrame"]),
            ("CONTROL", CONTROL, "🚦", "like signs on the road", ["waits its turn, in order", "with the data around it"],
             "🗑️ thrown away if still waiting*", ["LLMFullResponseStartFrame", "TTSStartedFrame", "TTSStoppedFrame", "EndFrame*"])]
    w, gap = 290, 20
    for i, (name, c, icon, like, travel, interrupt, ex) in enumerate(cols):
        x = 30 + i * (w + gap)
        s.rect(x, 78, w, 284, fill=tint(c, "0D"), stroke=c, sw=2, r=14)
        s.add(f'<path d="M{x} {78 + 14} a14 14 0 0 1 14 -14 h{w - 28} a14 14 0 0 1 14 14 v30 h-{w} z" fill="{c}"/>')
        s.text(x + 16, 101, f"{icon}  {name} frames", size=15.5, colour="#FFFFFF", weight=800)
        s.text(x + 16, 140, like, size=14, colour=c, weight=700, italic=True)
        s.text(x + 16, 166, "Travels:", size=12, colour=MUTED, weight=700)
        s.text(x + 16, 184, "\n".join(travel), size=13, colour=INK)
        s.text(x + 16, 234, "When the caller interrupts:", size=12, colour=MUTED, weight=700)
        s.text(x + 16, 254, interrupt, size=13.5, colour=GREEN if "kept" in interrupt else RED, weight=700)
        for j, e in enumerate(ex):
            s.text(x + 16, 284 + j * 19, e, size=12, colour=c, mono=True, weight=600)
    s.text(930, 384, "* a few important frames, such as EndFrame and tool results, are marked uninterruptible and survive",
           size=11, colour=MUTED, anchor="end", italic=True)
    return s


@diagram
def processor_anatomy():
    s = SVG(960, 370, "Inside a processor", "Frames wait in its queue; process_frame() looks at each one and decides what to push on")
    s.text(40, 118, "from the", size=12, colour=MUTED); s.text(40, 134, "previous stage", size=12, colour=MUTED)
    s.line(30, 158, 150, 158, colour=MUTED, sw=2.5)
    s.rect(160, 80, 640, 236, fill="#F8FAFC", stroke=INK, sw=2.2, r=16)
    s.text(180, 106, "class MyProcessor(FrameProcessor)", size=14, colour=INK, weight=700, mono=True)
    # queue
    s.rect(180, 128, 190, 60, fill="#FFFFFF", stroke=LINE, sw=1.5, r=10)
    s.text(275, 210, "its queue: frames wait here", size=12, colour=MUTED, anchor="middle")
    for k, c in enumerate([DATA, DATA, CONTROL, DATA]):
        s.rect(192 + k * 42, 140, 34, 36, fill=c, stroke=c, sw=1, r=8)
    s.line(372, 158, 418, 158, colour=MUTED, sw=2)
    # process_frame
    s.box(420, 120, 170, 76, "process_frame()", "called once per frame", colour=DATA, title_size=14)
    # decisions
    opts = [("pass it on", "push_frame(frame)", GREEN), ("change it", "push a new frame", DATA),
            ("add frames", "push several", SYSTEM), ("drop it", "just don't push", RED)]
    for k, (t, sub, c) in enumerate(opts):
        yy = 100 + k * 44
        s.path(f"M592 158 C 615 158, 610 {yy + 14}, 636 {yy + 14}", colour=c, sw=1.6)
        s.text(642, yy + 12, t, size=13, colour=c, weight=700)
        s.text(642, yy + 28, sub, size=11, colour=MUTED, mono=True)
    s.line(800, 158, 930, 158, colour=MUTED, sw=2.5)
    s.text(812, 134, "to the", size=12, colour=MUTED); s.text(812, 150, "next stage", size=12, colour=MUTED)
    s.text(180, 300, "Rule 1: call super().process_frame() first.   Rule 2: push on every frame you don't handle.",
           size=13, colour=INK, weight=600)
    s.text(480, 350, "Every part of Pipecat is a processor: speech-to-text, the LLM, text-to-speech, the microphone and speaker.",
           size=12.5, colour=MUTED, anchor="middle", italic=True)
    return s


@diagram
def downstream_upstream():
    s = SVG(960, 290, "Two directions", "Most frames go downstream, towards the speaker. A later stage can send news back upstream.")
    names = ["input", "STT", "user_agg", "LLM", "TTS", "output"]
    x0, w, gap, y = 40, 115, 41, 120
    for i, n in enumerate(names):
        x = x0 + i * (w + gap)
        s.box(x, y, w, 56, n, "", colour=GREY if n in ("input", "output") else DATA, title_size=14)
    s.line(x0, y - 18, x0 + 6 * w + 5 * gap, y - 18, colour=DATA, sw=3)
    s.text(x0, y - 30, "↓ DOWNSTREAM (the normal way): voice → words → reply → voice", size=13, colour=DATA, weight=700)
    xe = x0 + 6 * w + 5 * gap
    s.line(xe, y + 78, x0, y + 78, colour=SYSTEM, sw=3)
    s.text(xe, y + 102, "↑ UPSTREAM: \"the bot started speaking\" travels back so earlier stages know", size=13,
           colour=SYSTEM, weight=700, anchor="end")
    s.chip(xe - 210, y + 66, "BotStartedSpeakingFrame", SYSTEM)
    s.text(480, 268, "push_frame(frame, FrameDirection.UPSTREAM) sends a frame to the previous stage instead of the next.",
           size=12.5, colour=MUTED, anchor="middle", mono=False)
    return s


# ════════════════════════════════════════════════════════════════════ Notebook 2
@diagram
def worker_runner():
    s = SVG(960, 400, "Who runs the pipeline?", "Three objects, nested like boxes. In a phone agent: one call = one pipeline + one worker.")
    s.rect(30, 78, 900, 300, fill=tint(GREY, "0A"), stroke=GREY, sw=2.2, r=18)
    s.text(50, 104, "WorkerRunner", size=17, colour=GREY, weight=800, mono=True)
    s.text(200, 104, "keeps the program alive; runs every worker; stops them cleanly on Ctrl+C", size=13, colour=MUTED)
    for k, (yy, label) in enumerate([(122, "call #1"), (262, "call #2")]):
        hgt = 124 if k == 0 else 96
        s.rect(50, yy, 860, hgt, fill=tint(CONTROL, "0D"), stroke=CONTROL, sw=2, r=14)
        s.text(70, yy + 26, "PipelineWorker", size=15, colour=CONTROL, weight=800, mono=True)
        s.text(70, yy + 44, label, size=12, colour=MUTED)
        if k == 0:
            s.text(230, yy + 26, "sends StartFrame · owns the queue you feed · handles interruptions · stops on EndFrame",
                   size=12.5, colour=MUTED)
        names = [("Source", GREY), ("STT", DATA), ("LLM", DATA), ("TTS", DATA), ("Sink", GREY)]
        px, py = 210, yy + (56 if k == 0 else 40)
        s.rect(px - 14, py - 12, 680, 60, fill="#FFFFFF", stroke=DATA, sw=1.6, r=10, dash="5 4")
        s.text(px - 4, py + 60, "Pipeline: the processors, in order", size=11.5, colour=DATA) if k == 0 else None
        for i, (n, c) in enumerate(names):
            x = px + i * 132
            s.box(x, py, 100, 36, n, "", colour=c, title_size=13, dash="4 3" if c == GREY else None)
            if i < 4:
                s.line(x + 102, py + 18, x + 130, py + 18, colour=MUTED, sw=1.8)
    s.text(480, 392, "Source and Sink are added for you: the pipeline's entrance and exit.", size=12, colour=MUTED,
           anchor="middle", italic=True)
    return s


@diagram
def end_vs_cancel():
    s = SVG(960, 350, "Two ways to stop", "Both go into the same queue. Their kind decides where they end up.")
    for row, (name, kind, c, y, joins, result) in enumerate([
            ("EndFrame", "control", CONTROL, 104, "joins the back of the queue",
             "→ everything before it is finished first, then the pipeline stops (polite goodbye)"),
            ("CancelFrame", "system", SYSTEM, 236, "jumps straight to the front",
             "→ the pipeline stops now; the waiting words are never handled (caller hung up)")]):
        s.text(40, y - 16, f"{name}  ({kind} frame): {joins}", size=15, colour=c, weight=800)
        s.rect(40, y, 560, 52, fill="#F8FAFC", stroke=LINE, sw=1.5, r=10)
        s.text(612, y + 31, "→ next stage", size=13, colour=MUTED)
        s.text(612, y + 49, "(takes the front first)", size=11, colour=FAINT)
        words = ["word 6", "word 5", "word 4", "word 3", "word 2", "word 1"]   # word 1 is at the front (right)
        for k, wd in enumerate(words):
            s.chip(54 + (k + (1 if row == 0 else 0)) * 76, y + 14, wd, DATA, w=68)
        if row == 0:
            s.chip(54, y + 14, "End", CONTROL, w=68)
        else:
            s.chip(54 + 6 * 76, y + 14, "Cancel", SYSTEM, w=68)
            s.path(f"M 30 {y + 26} C 30 {y - 26}, 400 {y - 22}, {54 + 6 * 76 + 34} {y + 10}", colour=SYSTEM, sw=1.8, dash="5 4")
        s.text(40, y + 76, result, size=13, colour=INK)
    return s


@diagram
def observer():
    s = SVG(960, 290, "An observer watches every hop", "It isn't a stage in the line. The worker tells it about every frame passed between stages.")
    names = ["Source", "Hello", "Shout", "Sink"]
    x0, w, gap, y = 90, 130, 90, 170
    for i, n in enumerate(names):
        x = x0 + i * (w + gap)
        s.box(x, y, w, 56, n, "", colour=GREY if n in ("Source", "Sink") else DATA, title_size=14)
        if i < 3:
            mx = x + w + gap / 2
            s.line(x + w + 3, y + 28, x + w + gap - 3, y + 28, colour=MUTED, sw=2)
            s.path(f"M480 128 Q {mx} 130 {mx} {y + 18}", colour=SYSTEM, sw=1.4, dash="4 4")
            s.text(mx, y + 52, "hop", size=11, colour=FAINT, anchor="middle")
    s.box(360, 74, 240, 54, "👁️ HopPrinter", "on_push_frame(data)", colour=SYSTEM, title_size=14, sub_size=11.5)
    s.text(480, 268, "data.source · data.destination · data.frame · data.direction", size=13, colour=SYSTEM, anchor="middle",
           mono=True, weight=600)
    return s


@diagram
def interruption():
    """Animated: the bot's queued words are thrown away when an InterruptionFrame passes."""
    s = SVG(960, 330, "An interruption, step by step", "The bot has a reply queued up. The caller talks over it. (animated, loops every 6 s)")
    T = 6
    s.box(40, 140, 120, 70, "LLM", "writes the reply", colour=SYSTEM, title_size=15)
    s.box(800, 140, 120, 70, "🔊 output", "the caller hears", colour=GREY, title_size=15)
    s.rect(200, 135, 560, 80, fill="#F8FAFC", stroke=LINE, sw=1.5, r=12)
    s.text(480, 236, "frames waiting to be spoken", size=12, colour=MUTED, anchor="middle")
    # eight word chips: the first two get spoken (slide right & vanish into the speaker), the rest are flushed
    for k in range(8):
        x = 700 - k * 64
        spoken = k < 2
        name = f"w{k}"
        if spoken:
            start = 8 + k * 14
            kf = (f"@keyframes {name}{{0%,{start}%{{transform:translateX(0);opacity:1}}"
                  f"{start + 10}%{{transform:translateX({760 - x}px);opacity:0}}100%{{opacity:0}}}}")
        else:
            hit = max(38.5, 38 + (x - 270) / 50)          # the moment the InterruptionFrame reaches this chip
            kf = (f"@keyframes {name}{{0%,{hit:.1f}%{{opacity:1;transform:translateY(0)}}"
                  f"{hit + 4:.1f}%{{opacity:0;transform:translateY(28px)}}96%{{opacity:0;transform:translateY(0)}}100%{{opacity:1}}}}")
        s.style(kf + f".{name}{{animation:{name} {T}s ease-in-out infinite}}")
        s.chip(x, 163, f"word{k + 1}", DATA, w=56, cls=name)
    # the interruption frame racing through
    s.style(f"@keyframes intr{{0%,36%{{transform:translateX(0);opacity:0}}38%{{opacity:1}}"
            f"52%{{transform:translateX(700px);opacity:1}}56%,100%{{transform:translateX(700px);opacity:0}}}}"
            f".intr{{animation:intr {T}s linear infinite}}")
    s.chip(130, 100, "InterruptionFrame", SYSTEM, cls="intr")
    # captions that change over time
    caps = [(0, 34, "1 · The bot is speaking: its words are queued and played one by one.", MUTED),
            (35, 55, "2 · The caller talks: an InterruptionFrame (system) jumps through every queue…", SYSTEM),
            (56, 100, "3 · …and every waiting data frame is thrown away. The bot goes quiet and listens.", RED)]
    for k, (a, b, t, c) in enumerate(caps):
        s.style(f"@keyframes cap{k}{{0%,{max(a - 0.1, 0)}%{{opacity:{1 if a == 0 else 0}}}{a}%,{b}%{{opacity:1}}"
                f"{b + 0.1}%,100%{{opacity:0}}}}.cap{k}{{animation:cap{k} {T}s step-end infinite}}")
        s.text(480, 290, t, size=14.5, colour=c, weight=700, anchor="middle", cls=f"cap{k}")
    s.legend_kinds(330, 314)
    return s


# ════════════════════════════════════════════════════════════════════ Notebook 3
@diagram
def service_anatomy():
    s = SVG(960, 300, "A service is a processor with a phone line to an AI company",
            "Frames come in, go over the internet as they arrive, and the answers come back as new frames")
    s.rect(300, 90, 360, 150, fill=tint(TEAL, "10"), stroke=TEAL, sw=2.2, r=16)
    s.text(480, 118, "AssemblyAISTTService", size=15, colour=TEAL, weight=800, anchor="middle", mono=True)
    s.text(480, 138, "(a FrameProcessor, like the ones you write)", size=12, colour=MUTED, anchor="middle")
    s.chip(40, 152, "InputAudioRawFrame", SYSTEM); s.line(212, 164, 296, 164, colour=MUTED, sw=2)
    s.line(664, 164, 740, 164, colour=MUTED, sw=2); s.chip(746, 140, "Interim…Frame", DATA); s.chip(746, 172, "TranscriptionFrame", DATA)
    s.text(40, 200, "voice, every 20–100 ms", size=12, colour=MUTED)
    s.text(746, 216, "\"so far…\" guesses,\nthen the final words", size=12, colour=MUTED)
    s.box(330, 160, 140, 58, "send", "audio pieces →", colour=TEAL, title_size=13, mono=False)
    s.box(490, 160, 140, 58, "receive", "← words", colour=TEAL, title_size=13, mono=False)
    s.line(400, 238, 400, 270, colour=TEAL, sw=1.8); s.line(560, 270, 560, 240, colour=TEAL, sw=1.8)
    s.text(480, 288, "☁️  one open connection (WebSocket) to the provider for the whole call", size=13, colour=TEAL,
           weight=700, anchor="middle")
    return s


@diagram
def voice_turn_frames():
    s = SVG(960, 420, "One voice turn, frame by frame", "Which frames leave each stage, and where the conversation memory sits")
    stages = [("STT", TEAL, "listen"), ("user_agg", CONTROL, "collects the\nturn"), ("LLM", SYSTEM, "think"),
              ("TTS", GREEN, "speak"), ("output", GREY, "play"), ("assistant_agg", CONTROL, "saves the\nreply")]
    x0, w, gap, y = 30, 120, 36, 150
    outs = ["Transcription", "LLMContext", "LLMText", "TTSAudioRaw", "BotStopped…", ""]
    for i, (n, c, sub) in enumerate(stages):
        x = x0 + i * (w + gap)
        s.box(x, y, w, 74, n, sub, colour=c, title_size=13.5 if len(n) > 8 else 15)
        if i < 5:
            s.line(x + w + 2, y + 37, x + w + gap - 2, y + 37, colour=MUTED, sw=2)
            s.text(x + w + gap / 2, y - 12, outs[i], size=10.5, colour=DATA, anchor="middle", mono=True, weight=700)
    s.text(30, 118, "🎤 voice in →", size=12.5, colour=MUTED, weight=600)
    # the context
    s.rect(140, 290, 780, 80, fill=tint(CONTROL, "12"), stroke=CONTROL, sw=2, r=12, dash="6 4")
    s.text(530, 318, "LLMContext: the conversation so far", size=15, colour=CONTROL, weight=800, anchor="middle", mono=False)
    s.text(530, 342, "user: \"can I get a sandwich?\"    assistant: \"Sure! What kind?\"    user: …", size=12.5,
           colour=INK, anchor="middle", mono=True)
    ua = x0 + 1 * (w + gap) + w / 2; aa = x0 + 5 * (w + gap) + w / 2; lm = x0 + 2 * (w + gap) + w / 2
    s.path(f"M{ua} {y + 76} L{ua} 288", colour=CONTROL, sw=1.8); s.text(ua - 8, 262, "adds the\ncaller's words", size=11, colour=CONTROL, anchor="end")
    s.path(f"M{aa} {y + 76} L{aa} 288", colour=CONTROL, sw=1.8); s.text(aa - 8, 262, "adds what the\nbot really said", size=11, colour=CONTROL, anchor="end")
    s.path(f"M{lm} 288 L{lm} {y + 78}", colour=SYSTEM, sw=1.8); s.text(lm + 8, 262, "reads all of it\nevery turn", size=11, colour=SYSTEM)
    s.text(480, 400, "The two aggregators share one LLMContext. That shared list is the bot's memory.", size=13, colour=MUTED,
           anchor="middle", italic=True)
    return s


# ════════════════════════════════════════════════════════════════════ Notebook 4
@diagram
def llm_memory():
    s = SVG(960, 360, "An LLM has no memory. The context is its memory.",
            "Every turn, the whole conversation so far is sent again. The LLM reads it from the top and adds one reply.")
    turns = [["system: You are Acme's assistant…", "user: Hi, I'm Sam.", "→ assistant: Hi Sam!"],
             ["system: You are Acme's assistant…", "user: Hi, I'm Sam.", "assistant: Hi Sam!",
              "user: Do you sell headphones?", "→ assistant: Yes, the X200."],
             ["system: You are Acme's assistant…", "user: Hi, I'm Sam.", "assistant: Hi Sam!",
              "user: Do you sell headphones?", "assistant: Yes, the X200.", "user: What's my name?", "→ assistant: Sam!"]]
    w, gap = 285, 22
    for i, msgs in enumerate(turns):
        x = 30 + i * (w + gap)
        s.text(x, 96, f"Turn {i + 1}: the LLM reads {len(msgs) - 1} messages", size=14, weight=800)
        for j, m in enumerate(msgs):
            new = m.startswith("→")
            role = m.lstrip("→ ").split(":")[0]
            c = {"system": GREY, "user": DATA, "assistant": GREEN}[role]
            yy = 108 + j * 30
            s.rect(x, yy, w, 25, fill=tint(c, "30" if new else "12"), stroke=c if new else tint(c, "55"), sw=1.5 if new else 1, r=6)
            s.text(x + 10, yy + 17, m.lstrip("→ "), size=11.5, colour=c, mono=True, weight=700 if new else 400)
    s.text(30, 342, "Longer call → more to read every turn → slower and more expensive. Keep instructions short; summarise long calls.",
           size=12.5, colour=MUTED, italic=True)
    return s


@diagram
def tool_call_loop():
    s = SVG(960, 410, "How a tool call works", "The LLM can't run code. It asks you to run a function, then answers with the result.")
    lanes = [("📞 caller", GREY), ("🧠 LLM", SYSTEM), ("🐍 your Python function", GREEN), ("🗣️ TTS", TEAL)]
    xs = [110, 360, 610, 850]
    for (n, c), x in zip(lanes, xs):
        s.text(x, 98, n, size=14, colour=c, weight=800, anchor="middle")
        s.line(x, 108, x, 390, colour=tint(c, "66"), sw=2, head=False, dash="3 5")
    steps = [(0, 1, 134, '"Where is order 1042?"', DATA),
             (1, 2, 184, 'call order_status(order_number="1042")', SYSTEM),
             (1, 3, 229, '(right away) "Let me check that for you."', TEAL),
             (2, 1, 284, 'result: {"status": "shipped", "arriving": "Friday"}', GREEN),
             (1, 3, 339, '"It shipped, and arrives Friday."', DATA)]
    for a, b, y, label, c in steps:
        s.line(xs[a] + (6 if b > a else -6), y, xs[b] + (-8 if b > a else 8), y, colour=c, sw=2.2)
        tw = len(label) * 7.3 + 10
        s.rect((xs[a] + xs[b]) / 2 - tw / 2, y - 23, tw, 20, fill="#FFFFFF", stroke="none", sw=0, r=4)
        s.text((xs[a] + xs[b]) / 2, y - 8, label, size=12, colour=c, anchor="middle", mono=True, weight=600)
    s.text(xs[3] + 20, 246, "the filler", size=11, colour=TEAL, anchor="end", italic=True)
    s.text(xs[1] - 10, 312, "the result is added to the context as a\n\"tool\" message, then the LLM replies", size=11.5,
           colour=MUTED, anchor="end", italic=True)
    return s


@diagram
def flow_nodes():
    s = SVG(960, 330, "A Flow: the call as a map of steps", "Each node brings its own instructions and its own tools. A tool call moves the call to the next node.")
    nodes = [("greet", "Greet; ask how to help.", ["caller_has_order()"]),
             ("order_help", "Say where the order is;\nanything else?", ["caller_is_done()"]),
             ("goodbye", "Thank them, say goodbye.", ["(none) → then hang up"])]
    w, gap, y = 240, 90, 110
    for i, (n, task, fns) in enumerate(nodes):
        x = 40 + i * (w + gap)
        s.rect(x, y, w, 150, fill=tint(SYSTEM, "0D"), stroke=SYSTEM, sw=2.2, r=16)
        s.text(x + w / 2, y + 30, n, size=17, colour=SYSTEM, weight=800, anchor="middle", mono=True)
        s.text(x + 16, y + 58, "task:", size=11.5, colour=MUTED, weight=700)
        s.text(x + 16, y + 76, task, size=12.5, colour=INK)
        s.text(x + 16, y + 118, "tools:", size=11.5, colour=MUTED, weight=700)
        s.text(x + 16, y + 136, fns[0], size=12, colour=GREEN, mono=True, weight=700)
        if i < 2:
            s.line(x + w + 4, y + 75, x + w + gap - 4, y + 75, colour=GREEN, sw=2.5)
            s.text(x + w + gap / 2, y + 66, "when the AI", size=10.5, colour=GREEN, anchor="middle")
            s.text(x + w + gap / 2, y + 96, "calls it", size=10.5, colour=GREEN, anchor="middle")
    s.text(40, 296, "flow_manager.state: a notebook that lasts the whole call, e.g. {\"order\": {...}}", size=13, colour=CONTROL,
           mono=False, weight=700)
    s.text(40, 316, "Fewer instructions and fewer tools at each step means fewer mistakes.", size=12.5, colour=MUTED, italic=True)
    return s


# ════════════════════════════════════════════════════════════════════ Notebook 5
@diagram
def turn_taking_problem():
    s = SVG(960, 400, "When has the caller finished?", "A pause for breath and the end of a sentence are both silence (illustrative)")
    x0, px = 150, 104
    words = [(0.2, 0.75, "Hi there!"), (1.1, 4.0, "Can I get a turkey sandwich with Swiss cheese,"), (4.15, 4.5, "lettuce,"),
             (4.65, 5.3, "and mustard?")]
    s.text(30, 112, "caller", size=13, colour=GREY, weight=800)
    for a, b, t in words:
        s.rect(x0 + a * px, 96, (b - a) * px, 26, fill=tint(GREY, "26"), stroke=GREY, sw=1.2, r=6)
        s.text(x0 + (a + b) / 2 * px, 113.5, t, size=10.5 if len(t) > 7 else 11, colour=INK, anchor="middle", weight=600)
    rows = [("silence timer\n(0.3 s)", RED, [(0.75 + 0.3, "✗ cuts in"), (4.0 + 0.3, "✗ cuts in"), (5.3 + 0.3, "✓")]),
            ("silence timer\n(1.5 s)", CONTROL, [(5.3 + 1.5, "✓ but slow")]),
            ("Smart Turn", GREEN, [(5.3 + 0.55, "✓ listens to how\nthe voice ends")])]
    for r, (name, c, marks) in enumerate(rows):
        y = 170 + r * 62
        s.text(30, y + 6, name, size=12.5, colour=c, weight=800)
        s.line(x0, y + 10, x0 + 6.9 * px, y + 10, colour=LINE, sw=1, head=False)
        for t, lab in marks:
            s.add(f'<path d="M{x0 + t * px} {y - 8} l8 18 h-16 z" fill="{c}"/>')
            far = t > 5.7
            s.text(x0 + t * px + (-12 if far else 12), y + 4, lab, size=11.5, colour=c, weight=700, anchor="end" if far else "start")
    for t in range(0, 8):
        s.text(x0 + t * px, 352, f"{t} s", size=11, colour=FAINT, anchor="middle")
    s.text(30, 380, "Too short cuts people off. Too long feels slow. Smart Turn hears whether the sentence sounds finished.",
           size=12.5, colour=MUTED, italic=True)
    return s


@diagram
def vad_states():
    s = SVG(960, 320, "VAD turns a stream of yes/no into four states", "start_secs and stop_secs stop a cough or a breath from flipping the state")
    st = [("QUIET", GREY), ("STARTING", CONTROL), ("SPEAKING", GREEN), ("STOPPING", CONTROL)]
    w, gap, y = 170, 70, 110
    for i, (n, c) in enumerate(st):
        x = 40 + i * (w + gap)
        s.box(x, y, w, 56, n, "", colour=c, title_size=15)
    lab = ["voice heard", "voice lasts\nstart_secs", "quiet heard", ""]
    for i in range(3):
        x = 40 + i * (w + gap) + w
        s.line(x + 3, y + 28, x + gap - 3, y + 28, colour=MUTED, sw=2)
        s.text(x + gap / 2, y - 18, lab[i], size=11, colour=MUTED, anchor="middle")
    s.path(f"M845 {y + 58} C 845 290, 125 290, 125 {y + 62}", colour=MUTED, sw=1.8)
    s.text(480, 300, "quiet lasts stop_secs → back to QUIET, and VAD says the caller stopped", size=11.5, colour=MUTED, anchor="middle")
    s.line(485, y + 32, 485, 184, colour=SYSTEM, sw=1.2, head=False, dash="3 3")
    cw = s.chip(375, 186, "VADUserStartedSpeakingFrame", SYSTEM)
    s.chip(480 - cw / 2, 248, "VADUserStoppedSpeakingFrame", SYSTEM)
    return s


@diagram
def turn_decisions():
    s = SVG(960, 330, "The three decisions, and who makes them", "All three live in the user aggregator. You can swap the strategy for each one.")
    rows = [("1", "Has the caller started speaking?", "VAD hears a voice, or STT returns words", "start strategies",
             "UserStartedSpeakingFrame", SYSTEM),
            ("2", "Has the caller finished their turn?", "Smart Turn says the sentence is complete", "stop strategies",
             "UserStoppedSpeakingFrame → LLM replies", SYSTEM),
            ("3", "Should the bot stop talking?", "a turn starts while the bot is speaking", "mute strategies can block it",
             "InterruptionFrame", SYSTEM)]
    for i, (n, q, who, cfg, frame, c) in enumerate(rows):
        y = 84 + i * 80
        s.circle(56, y + 30, 18, DATA); s.text(56, y + 36, n, size=16, colour="#FFFFFF", weight=800, anchor="middle")
        s.text(90, y + 24, q, size=15, weight=800)
        s.text(90, y + 46, "decided when: " + who, size=12.5, colour=MUTED)
        s.text(90, y + 64, "configure with: " + cfg, size=12, colour=CONTROL, weight=600)
        s.chip(620, y + 16, frame, c)
    return s


# ════════════════════════════════════════════════════════════════════ Notebook 6
@diagram
def transport_ends():
    s = SVG(960, 330, "The transport: the agent's ears and mouth",
            "Swap the transport and the same pipeline talks through a browser, a phone line or your laptop")
    s.box(250, 130, 460, 80, "STT → user_agg → LLM → TTS", "the same pipeline every time", colour=DATA, title_size=15)
    s.box(80, 130, 140, 80, "input()", "sound → frames", colour=GREY, title_size=14, icon="")
    s.box(740, 130, 140, 80, "output()", "frames → sound", colour=GREY, title_size=14)
    s.line(222, 170, 248, 170, colour=MUTED, sw=2); s.line(712, 170, 738, 170, colour=MUTED, sw=2)
    s.rect(64, 108, 832, 124, fill="none", stroke=GREY, sw=1.5, r=18, dash="6 5")
    s.text(76, 100, "transport", size=12, colour=GREY, weight=700)
    plugs = [("🌐 browser", "SmallWebRTC", TEAL), ("📞 phone", "Twilio WebSocket + serializer", PINK),
             ("📱 app", "Daily / LiveKit", SYSTEM), ("💻 laptop", "local audio", GREY)]
    for i, (t, sub, c) in enumerate(plugs):
        x = 70 + i * 215
        s.box(x, 258, 195, 52, t, sub, colour=c, mono=False, title_size=13.5, sub_size=11)
    return s


@diagram
def phone_call_path():
    s = SVG(960, 340, "A phone call's path to your agent", "Two steps: Twilio asks a question over HTTP, then streams audio over a WebSocket")
    stops = [("📞", "caller", "dials your number", GREY), ("☎️", "Twilio", "the phone network", PINK),
             ("🌍", "ngrok", "public address →\nyour laptop", TEAL), ("🖥️", "runner :7860", "web server", CONTROL),
             ("🤖", "bot()", "a new pipeline\nfor this call", DATA)]
    x0, w, gap, y = 30, 150, 42, 92
    for i, (icon, t, sub, c) in enumerate(stops):
        x = x0 + i * (w + gap)
        s.box(x, y, w, 110, t, sub, colour=c, icon=icon, mono=False, title_size=15)
    xt, xr = x0 + 1 * (w + gap) + w / 2, x0 + 3 * (w + gap) + w / 2
    s.path(f"M{xt} 206 L{xt} 238 L{xr} 238 L{xr} 210", colour=CONTROL, sw=2)
    s.text((xt + xr) / 2, 232, "① POST /   \"a call came in: what do I do?\"", size=12.5, colour=CONTROL, anchor="middle", weight=700)
    s.path(f"M{xr - 12} 210 L{xr - 12} 254 L{xt + 12} 254 L{xt + 12} 210", colour=CONTROL, sw=1.5, dash="4 4")
    s.text((xt + xr) / 2, 272, "reply: \"stream the audio to wss://…/ws\"", size=12, colour=CONTROL, anchor="middle")
    s.path(f"M{xt} 290 L{xr + w / 2 + 96} 290", colour=PINK, sw=3)
    s.text((xt + xr) / 2 + 60, 312, "② WebSocket /ws: the caller's audio and the bot's audio, both ways, for the whole call",
           size=12.5, colour=PINK, anchor="middle", weight=700)
    return s


@diagram
def phone_audio():
    s = SVG(960, 300, "The serializer translates phone audio", "Twilio speaks 8,000 Hz μ-law in JSON. The pipeline speaks plain PCM frames.")
    s.box(40, 90, 260, 150, "", "", colour=PINK); s.text(170, 118, "Twilio JSON", size=15, colour=PINK, weight=800, anchor="middle", mono=True)
    s.text(60, 150, '{"event": "media",\n "media": {"payload":\n   "base64 μ-law…"}}', size=12, colour=INK, mono=True)
    s.box(660, 90, 260, 150, "", "", colour=DATA); s.text(790, 118, "Pipecat frames", size=15, colour=DATA, weight=800, anchor="middle", mono=True)
    s.text(680, 150, "InputAudioRawFrame\n  16,000 Hz, 2 bytes\nOutputAudioRawFrame\n  24,000 Hz, 2 bytes", size=12, colour=INK, mono=True)
    s.box(360, 120, 240, 90, "", "", colour=CONTROL); s.text(480, 150, "TwilioFrameSerializer", size=13.5, colour=CONTROL, weight=800, anchor="middle", mono=True)
    s.line(302, 140, 356, 140, colour=MUTED, sw=2); s.line(602, 140, 656, 140, colour=MUTED, sw=2)
    s.line(656, 192, 602, 192, colour=MUTED, sw=2); s.line(356, 192, 302, 192, colour=MUTED, sw=2)
    s.text(480, 186, "deserialize() →", size=11.5, colour=CONTROL, anchor="middle", mono=True)
    s.text(480, 202, "← serialize()", size=11.5, colour=CONTROL, anchor="middle", mono=True)
    s.text(480, 268, "20 ms of caller audio: 160 bytes on the phone line  →  640 bytes in the pipeline", size=13, colour=INK,
           anchor="middle", weight=600)
    s.text(480, 288, "0.1 s of bot audio: 4,800 bytes in the pipeline  →  800 bytes on the phone line", size=13, colour=INK,
           anchor="middle", weight=600)
    return s


# ════════════════════════════════════════════════════════════════════ build
def png_preview(svg_path: Path):
    chrome = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
    w, h = (int(v) for v in svg_path.read_text().split('viewBox="0 0 ')[1].split('"')[0].split())
    out = Path(os.environ.get("PREVIEW_DIR", "/tmp")) / svg_path.with_suffix(".png").name
    subprocess.run([chrome, "--headless", "--disable-gpu", "--hide-scrollbars", f"--screenshot={out}",
                    f"--window-size={w},{h}", "--virtual-time-budget=2500", svg_path.as_uri()], capture_output=True)
    return out


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    only = [a for a in sys.argv[1:] if not a.startswith("--")]
    for name, fn in DIAGRAMS.items():
        if only and name not in only:
            continue
        path = OUT / f"{name}.svg"
        path.write_text(fn().render())
        print("wrote", path.relative_to(OUT.parent.parent))
        if "--png" in sys.argv:
            png_preview(path)
