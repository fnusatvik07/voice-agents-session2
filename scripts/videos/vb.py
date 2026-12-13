"""Small helpers shared by the s2v09-s2v16 videos (built on vstyle, which is left untouched)."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parent)); from vstyle import *  # noqa: E401,E402,F403
import wave
import numpy as np

BG = {TEAL: TEAL_BG, VIOLET: VIOLET_BG, AMBER: AMBER_BG, PINK: PINK_BG, RED: "#33121A", INK: SLATE_BG,
      MUTED: SLATE_BG, GRID: SLATE_BG}
DATA = TEAL      # data frames (blue)
SYSTEM = PINK    # system frames (violet)
CONTROL = AMBER  # control frames


def scene_of(t, caps):
    """caps = [(start, text), ...] -> (scene index, seconds since that scene began)."""
    i = 0
    for k, (s, _) in enumerate(caps):
        if t >= s:
            i = k
    return i, t - caps[i][0]


def txt(ax, x, y, s, size=15, color=INK, ha="left", va="center", bold=False, alpha=1.0, mono=False):
    return ax.text(x, y, s, fontsize=size, color=color, ha=ha, va=va, alpha=alpha,
                   fontweight="bold" if bold else "normal", family=MONO if mono else SANS)


def card(ax, x, y, w, h, text="", ec=INK, bg=None, size=14, alpha=1.0, color=None, lw=2.0, bold=True, mono=False):
    p = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.16", fc=bg or BG.get(ec, SLATE_BG), ec=ec,
                       lw=lw, alpha=alpha)
    ax.add_patch(p)
    if text:
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=size, color=color or ec,
                fontweight="bold" if bold else "normal", alpha=alpha, family=MONO if mono else SANS,
                linespacing=1.25)
    return p


def dot(ax, x, y, col, r=0.14, alpha=1.0):
    ax.plot([x], [y], "o", ms=r * 60, color=col, alpha=alpha, zorder=6)


def wav_env(maxsec=None):
    w = wave.open(str(AUDIO / "turn1_greeting.wav"))
    x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(float)
    sr = w.getframerate()
    return x, sr


_X, _SR = wav_env()
WAV_SECONDS = len(_X) / _SR


def draw_wave(ax, x0, x1, yc, half, tmax, upto, col=TEAL, alpha=1.0, bins_per_sec=60):
    """Envelope of the real recording between 0..tmax seconds mapped to x0..x1, drawn up to `upto` seconds."""
    nb = int(tmax * bins_per_sec)
    k = int(_SR / bins_per_sec)
    n = min(nb, len(_X) // k)
    env = np.abs(_X[: n * k]).reshape(n, k).max(1)
    env = env / env.max()
    ts = (np.arange(n) + 0.5) / bins_per_sec
    m = ts <= upto
    xs = x0 + ts / tmax * (x1 - x0)
    ax.fill_between(xs[m], yc - half * env[m], yc + half * env[m], color=col, lw=0.4, alpha=alpha)
    ax.plot([x0, x1], [yc, yc], color=GRID, lw=1, alpha=0.7, zorder=0)
