"""Shared look for every class video (so they all match the notebook diagrams).

Usage in a video script:

    from vstyle import *

    def draw(fig, t):                 # t = seconds since the start of the video
        ax = stage(fig, "Sound is a wiggle", "Step 1 · What is voice?")
        ...draw on ax using data coordinates 0..16 (x) and 0..HS≈6.68 (y)...
        caption(fig, "Your voice pushes the air back and forth")

    render("01_sound_is_a_wiggle", duration=18, draw=draw)

render() writes assets/videos/<name>.mp4 (1280x720, H.264, 24 fps) and
assets/videos/posters/<name>.png (the last frame, for slides).
"""

from __future__ import annotations

import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.animation import FFMpegWriter, FuncAnimation  # noqa: E402
from matplotlib.patches import FancyBboxPatch  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
HS = 16.0 * (0.69 * 720) / (0.93 * 1280)   # ≈ 6.68: stage height in data units
OUT = ROOT / "assets" / "videos"
AUDIO = ROOT / "assets" / "audio"

# ---- palette: dark stage, one bright colour per job ------------------------------------
# (the names are kept from the first version so every video script still works:
#  TEAL = listen / sound, VIOLET = think, AMBER = speak, PINK = one-model / highlight)
INK = "#F2F0EA"        # text, person/browser
MUTED = "#8E8E98"      # secondary text
GRID = "#2E2E36"       # hairlines
PAPER = "#0E0E11"      # background (near black)
SLATE_BG = "#1B1B21"   # neutral fill
CARD = "#24242C"       # raised card fill (was white)
TEAL, TEAL_BG = "#3DA5FF", "#0F2538"        # listen / sound / mic      (electric blue)
VIOLET, VIOLET_BG = "#A6E22E", "#1E2810"    # think / LLM               (lime)
AMBER, AMBER_BG = "#FF6B2C", "#36190C"      # speak / TTS / volume      (orange)
PINK, PINK_BG = "#B98CFF", "#251B36"        # speech-to-speech / highlight (violet)
RED = "#FF4D5E"                              # waiting / latency
SERIF = "Poppins"
SANS = "Poppins"
MONO = "Menlo"

FPS = 24
W = 16.0               # the main stage is W units wide and HS units high (see stage())

plt.rcParams.update({
    "font.family": [SANS, "DejaVu Sans"],   # DejaVu fills in symbols Poppins lacks
    "font.size": 14,
    "axes.edgecolor": GRID,
    "figure.facecolor": PAPER,
    "savefig.facecolor": PAPER,
})


# ---- easing / timing helpers ------------------------------------------------------------
def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def prog(t, start, end):
    """0 before `start`, 1 after `end`, smooth in between (ease in-out)."""
    if end <= start:
        return 1.0 if t >= end else 0.0
    x = clamp((t - start) / (end - start))
    return x * x * (3 - 2 * x)


def fade(t, start, dur=0.4):
    """Alpha that fades in from `start` over `dur` seconds."""
    return prog(t, start, start + dur)


def lerp(a, b, x):
    return a + (b - a) * x


# ---- layout helpers -----------------------------------------------------------------------
def stage(fig, title: str, kicker: str = "Voice Agents Cohort · Session 2"):
    """Clear the figure and return the main axes (data coords 0..16 x 0..HS≈6.68) with the title drawn."""
    fig.clf()
    fig.add_artist(plt.Rectangle((0, 0), 1, 1, color=PAPER, transform=fig.transFigure, zorder=-10))
    fig.text(0.035, 0.948, kicker, fontsize=12, color=MUTED, va="center", family=SANS)
    fig.text(0.035, 0.889, title, fontsize=27, color=INK, va="center", family=SERIF, fontweight="semibold")
    fig.add_artist(plt.Line2D([0.035, 0.965], [0.838, 0.838], color=GRID, lw=1.0, transform=fig.transFigure))
    ax = fig.add_axes([0.035, 0.13, 0.93, 0.69])
    ax.set_xlim(0, W)
    ax.set_ylim(0, HS)               # 1 unit in x == 1 unit in y, so circles stay round
    ax.axis("off")
    return ax


def caption(fig, text: str, alpha: float = 1.0, color: str = INK):
    """Subtitle under the stage (one short sentence)."""
    if not text:
        return
    fig.add_artist(plt.Line2D([0.46, 0.54], [0.098, 0.098], color=AMBER, lw=2.0, alpha=alpha,
                              transform=fig.transFigure))
    fig.text(0.5, 0.052, text, ha="center", va="center", fontsize=20, color=color, alpha=alpha, family=SANS)


_CAPTIONS: list = []


def captions(fig, t, items):
    """items = [(start_second, "text"), ...]; shows the latest one that has started, fading in."""
    global _CAPTIONS
    _CAPTIONS = list(items)
    current = None
    for start, text in items:
        if t >= start:
            current = (start, text)
    if current:
        caption(fig, current[1], alpha=fade(t, current[0], 0.35))


def box(ax, x, y, w, h, text="", fc=SLATE_BG, ec=INK, color=None, size=15, bold=True, alpha=1.0, lw=2.0, r=0.18):
    """Rounded box with centred text. (x, y) is the bottom-left corner."""
    p = FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={r}", fc=fc, ec=ec, lw=lw, alpha=alpha)
    ax.add_patch(p)
    if text:
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=size, color=color or ec,
                fontweight="bold" if bold else "normal", alpha=alpha)
    return p


def arrow(ax, x1, y1, x2, y2, color=INK, lw=2.2, alpha=1.0, head=14):
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                arrowprops=dict(arrowstyle=f"-|>,head_length={head/30},head_width={head/55}", color=color, lw=lw, alpha=alpha))


def title_card(fig, t, title, subtitle, accent=TEAL, dur=1.6, number=""):
    """Opening card for the first `dur` seconds. Returns True while the card is showing."""
    if t >= dur:
        return False
    fig.clf()
    fig.add_artist(plt.Rectangle((0, 0), 1, 1, color=PAPER, transform=fig.transFigure, zorder=-10))
    a = fade(t, 0, 0.45)
    out = 1 - prog(t, dur - 0.35, dur)            # gentle fade out into the scene
    a = a * out
    fig.text(0.09, 0.66, f"Voice Agents Cohort · Session 2{('  ·  Video ' + number) if number else ''}", fontsize=15,
             color=MUTED, alpha=a, family=SANS)
    fig.text(0.09, 0.53, title, fontsize=50, color=INK, alpha=a, va="center", family=SERIF, fontweight="bold")
    fig.add_artist(plt.Line2D([0.09, 0.15], [0.445, 0.445], color=accent, lw=4, alpha=a, transform=fig.transFigure))
    fig.text(0.09, 0.38, subtitle, fontsize=23, color=MUTED, alpha=a, va="center", family=SANS, fontweight="light")
    return True


# ---- narration (Cedar voice) ---------------------------------------------------------------
NARRATION = Path(__file__).resolve().parent / "narration"
VOICE = "cedar"
VOICE_STYLE = ("A warm, patient teacher explaining to complete beginners. Clear and friendly, "
               "calm unhurried pace, natural pauses between ideas. Never salesy.")


def _tts(text: str, path: Path) -> Path:
    """Speak `text` with the Cedar voice into `path` (24 kHz wav), cached on disk."""
    if path.exists():
        return path
    from dotenv import load_dotenv
    from openai import OpenAI
    load_dotenv(ROOT / ".env")
    r = OpenAI().audio.speech.create(model="gpt-4o-mini-tts", voice=VOICE, input=text,
                                     instructions=VOICE_STYLE, response_format="wav")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(r.content)
    return path


def _read_wav(path: Path):
    import wave
    import numpy as np
    with wave.open(str(path)) as w:
        sr = w.getframerate()
        data = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16)
    return sr, data


def _voice_lines(name: str, n_caps: int, has_card: bool):
    """Load narration/<name>.json -> list of wav paths (card line first if there is a card)."""
    import hashlib
    import json
    f = NARRATION / f"{name}.json"
    if not f.exists():
        return None
    lines = json.loads(f.read_text())["lines"]
    want = n_caps + (1 if has_card else 0)
    if len(lines) != want:
        raise SystemExit(f"{f.name}: has {len(lines)} lines, needs {want} (title + one per caption)")
    out = []
    for i, text in enumerate(lines):
        h = hashlib.sha1(f"{VOICE}|{VOICE_STYLE}|{text}".encode()).hexdigest()[:10]
        out.append(_tts(text, AUDIO / "narration" / name / f"{i:02d}_{h}.wav"))
    return out


# ---- rendering ----------------------------------------------------------------------------
def render(name: str, duration: float, draw, title: str | None = None, subtitle: str = "", accent=TEAL,
           hold_end: float = 1.5):
    """Render draw(fig, t) to assets/videos/<name>.mp4 (+ poster).

    If scripts/videos/narration/<name>.json exists, each line is spoken in the Cedar voice:
    line 0 over the title card, then one line per caption. A scene that is shorter than its
    line is slowed down (up to 1.5x) and then held, so the picture never runs ahead of the voice.
    """
    import subprocess
    import numpy as np
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "posters").mkdir(exist_ok=True)
    fig = plt.figure(figsize=(12.8, 7.2), dpi=100)

    # find the caption times by drawing the last frame once
    draw(fig, duration)
    caps = [s for s, _ in _CAPTIONS] or [0.0]
    content_end = duration + hold_end
    bounds = [0.0] + caps[1:] + [content_end]             # scene i = [bounds[i], bounds[i+1]]
    leads = [caps[0]] + [0.0] * (len(caps) - 1)           # first caption may start a bit late

    wavs = _voice_lines(name, len(caps), bool(title))
    clips = [_read_wav(p) for p in wavs] if wavs else None
    lens = [len(d) / sr for sr, d in clips] if clips else None

    # output timeline -------------------------------------------------------------------
    card = 0.0
    if title:
        card = max(1.6, (lens[0] + 0.9) if lens else 1.6)
    voice_lens = (lens[1:] if title else lens) if lens else [0.0] * len(caps)
    scenes = []                                    # (out_start, out_len, c0, c1, rate, voice_at)
    tout = card
    for i in range(len(caps)):
        c0, c1 = bounds[i], bounds[i + 1]
        orig = max(c1 - c0, 1e-6)
        need = leads[i] + voice_lens[i] + 0.7 if lens else 0.0
        L = max(orig, need)
        rate = min(L, 1.5 * orig) / orig
        scenes.append((tout, L, c0, c1, rate, tout + leads[i] * rate + 0.1))
        tout += L
    total = tout

    def content_time(T):
        for (s, L, c0, c1, rate, _) in scenes:
            if T < s + L:
                return min(c1, c0 + (T - s) / rate)
        return content_end

    n = int(round(total * FPS))

    def frame(i):
        T = i / FPS
        if title and title_card(fig, T, title, subtitle, accent, card, name[1:3] if name.startswith("v") else ""):
            return []
        draw(fig, min(content_time(T - 0.0 if not title else T), duration))
        return []

    anim = FuncAnimation(fig, frame, frames=n, blit=False)
    path = OUT / f"{name}.mp4"
    silent = OUT / f".{name}.silent.mp4"
    anim.save(str(silent), writer=FFMpegWriter(fps=FPS, codec="libx264", bitrate=2600,
                                               extra_args=["-pix_fmt", "yuv420p"]))
    draw(fig, duration)
    fig.savefig(OUT / "posters" / f"{name}.png", dpi=100, facecolor=PAPER)
    plt.close(fig)

    if clips:
        sr = clips[0][0]
        track = np.zeros(int((total + 0.5) * sr), dtype=np.int32)
        starts = ([0.35] if title else []) + [v for *_, v in scenes]
        for (csr, d), st in zip(clips, starts):
            k = int(st * sr)
            track[k:k + len(d)] += d[: max(0, len(track) - k)]
        track = np.clip(track, -32768, 32767).astype(np.int16)
        import wave
        wav = OUT / f".{name}.voice.wav"
        with wave.open(str(wav), "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(track.tobytes())
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(silent), "-i", str(wav), "-c:v", "copy",
                        "-c:a", "aac", "-b:a", "128k", "-t", f"{total:.2f}", "-movflags", "+faststart", str(path)],
                       check=True)
        wav.unlink()
    else:
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(silent), "-c", "copy",
                        "-movflags", "+faststart", str(path)], check=True)
    silent.unlink()
    print(f"wrote {path.relative_to(ROOT)}  ({total:.1f}s, {'voiced' if clips else 'silent'}, "
          f"{path.stat().st_size // 1024} KB)")
    return path


def probe(name: str, duration: float, draw, **_):
    """Print the caption list (used to write narration files)."""
    fig = plt.figure(figsize=(12.8, 7.2), dpi=50)
    draw(fig, duration)
    plt.close(fig)
    import json
    print(json.dumps({"name": name, "duration": duration, "title": _.get("title"), "captions": _CAPTIONS}))


__all__ = [k for k in dir() if not k.startswith("_")] + ["plt", "math"]
