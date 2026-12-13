"""s2v12: VAD scores every 32 ms slice of the real turn1_greeting.wav; four states; it hears every pause."""
import sys, json, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parent)); from vb import *  # noqa: E401,E402,F403
from matplotlib.patches import Rectangle  # noqa: E402

NAME = "s2v12_vad"
DATA = json.loads((pathlib.Path(__file__).parent / "data_turn1_vad_smartturn.json").read_text())
CONF = DATA["conf"]
SLICE = 0.032
TMAX = 6.4
CAPS = [(0.0, "On a call there is no Enter key"),
        (7.0, "VAD scores every 32 ms slice from 0 to 1"),
        (14.0, "Above 0.7 means: this is a voice"),
        (21.0, "Four states filter out clicks and blips"),
        (29.0, "It notices every pause, even a breath"),
        (36.0, "VAD knows sound, not 'finished'")]
DUR = 43.0

X0, X1 = 0.7, 15.3
SC = (X1 - X0) / TMAX
WY, WH = 5.0, 0.85
CB, CH = 1.7, 1.7
THR = CB + 0.7 * CH
GAPS = [(0.58, 1.28, "after 'Hi there!'"), (3.90, 4.06, ""), (4.54, 4.67, "")]


def xs(sec):
    return X0 + sec * SC


def conf_at(sec):
    return CONF[min(len(CONF) - 1, int(sec / SLICE))]


def axes(ax, upto, a=1.0, conf=True):
    draw_wave(ax, X0, X1, WY, WH, TMAX, upto, TEAL, alpha=a)
    if conf:
        ax.plot([X0, X1], [CB, CB], color=GRID, lw=1, zorder=0)
        txt(ax, X0 - 0.15, CB + CH, "1", 13, MUTED, "right")
        txt(ax, X0 - 0.15, CB, "0", 13, MUTED, "right")
    for s in range(7):
        txt(ax, xs(s), 1.15, f"{s} s", 13, MUTED, "center", alpha=a)


def curve(ax, upto, col=TEAL):
    n = int(upto / SLICE)
    if n < 2:
        return
    ts = np.arange(n) * SLICE
    ax.plot(X0 + ts * SC, CB + np.array(CONF[:n]) * CH, color=col, lw=2.0)


def s0(ax, u):
    axes(ax, 99 if u > 0.5 else 0, conf=False)
    a = fade(u, 1.2, 0.5)
    txt(ax, 8.0, 3.7, '"Hi there! Can I get a turkey sandwich with Swiss cheese, lettuce, and mustard?"', 16, INK,
        "center", alpha=a)
    b = fade(u, 3.2, 0.5)
    card(ax, 4.2, 1.9, 2.4, 0.9, "Enter", MUTED, size=20, alpha=b)
    ax.plot([4.1, 6.7], [2.8, 1.9], color=RED, lw=4, alpha=b)
    txt(ax, 7.1, 2.35, "no such key on a phone call", 17, RED, bold=True, alpha=fade(u, 4.2, 0.5))


def s1(ax, u):
    ph = TMAX * clamp((u - 0.6) / 5.6)
    axes(ax, ph)
    curve(ax, ph)
    ax.plot([xs(ph)] * 2, [CB - 0.1, CB + CH + 0.05], color=INK, lw=1.6, alpha=0.8, zorder=0)
    ax.plot([xs(ph)] * 2, [WY - WH - 0.05, WY + WH], color=INK, lw=1.6, alpha=0.8, zorder=0)
    txt(ax, X0, 3.78, "confidence:  how sure is VAD that this slice is a human voice?", 14, MUTED)
    c = conf_at(min(ph, TMAX - 0.05))
    txt(ax, X1, 3.78, f"{c:.2f}", 18, TEAL, "right", bold=True)


def s2(ax, u):
    axes(ax, 99)
    curve(ax, TMAX)
    a = fade(u, 0.6, 0.5)
    ax.plot([X0, X1], [THR, THR], color=RED, lw=2, ls=(0, (4, 3)), alpha=a)
    txt(ax, X1, THR + 0.2, "threshold 0.7", 14, RED, "right", bold=True, alpha=a)
    b = fade(u, 2.5, 0.8)
    n = int(TMAX / SLICE)
    for i in range(n):
        if CONF[i] >= 0.7:
            ax.add_patch(Rectangle((X0 + i * SLICE * SC, WY - WH), SLICE * SC, 2 * WH, fc=TEAL, ec="none",
                                   alpha=0.22 * b))
    txt(ax, X0, 3.78, "blue = slices above 0.7: someone is speaking", 14, TEAL, alpha=fade(u, 3.0, 0.5))


STATES = [("QUIET", "no voice", MUTED), ("STARTING", "voice, not yet 0.2 s", AMBER),
          ("SPEAKING", "voice detected", TEAL), ("STOPPING", "quiet, not yet 0.2 s", AMBER)]


def s3(ax, u):
    bx = [0.6, 4.5, 8.4, 12.3]
    for i, (name, desc, col) in enumerate(STATES):
        a = fade(u, 0.3 + 0.5 * i, 0.4)
        card(ax, bx[i], 4.6, 3.0, 1.0, name, col, size=19, alpha=a)
        txt(ax, bx[i] + 1.5, 4.15, desc, 14, col if col != MUTED else MUTED, "center", alpha=a)
        if i < 3:
            arrow(ax, bx[i] + 3.05, 5.1, bx[i + 1] - 0.05, 5.1, color=INK, alpha=a, lw=2.4)
    a = fade(u, 2.6, 0.5)
    ax.plot([13.8, 13.8, 2.1], [3.65, 3.2, 3.2], color=INK, lw=2.2, alpha=a)
    ax.plot([2.1, 2.1], [3.2, 3.62], color=INK, lw=2.2, alpha=a)
    arrow(ax, 2.1, 3.4, 2.1, 4.0, color=INK, alpha=a)
    for k, (name, val) in enumerate([("confidence", "0.7"), ("start_secs", "0.2"), ("stop_secs", "0.2")]):
        b = fade(u, 3.4 + 0.5 * k, 0.4)
        card(ax, 3.0 + k * 3.7, 1.6, 3.4, 0.8, f"{name} {val}", TEAL, size=15, alpha=b, mono=True)
    txt(ax, 8.0, 0.8, "a cough or a tiny gap never gets through", 17, INK, "center", bold=True, alpha=fade(u, 5.0, 0.5))
    p = prog(u, 1.0, 6.0) * 3.0
    k = min(3, int(p))
    dot(ax, bx[k] + 1.5, 6.0, AMBER, r=0.17)


def s4(ax, u):
    axes(ax, 99)
    curve(ax, TMAX)
    for i, (a0, a1, lab) in enumerate(GAPS[1:]):
        al = fade(u, 0.6 + 0.9 * i, 0.5)
        ax.add_patch(Rectangle((xs(a0) - 0.05, CB - 0.05), xs(a1) - xs(a0) + 0.1, WY + WH - CB + 0.05, fc=RED, ec="none",
                               alpha=0.35 * al))
    a = fade(u, 0.6, 0.5)
    ax.plot([xs(3.98)] * 2, [WY + WH, 6.15], color=RED, lw=1.8, alpha=a)
    txt(ax, xs(3.98) + 0.1, 6.4, "breath after 'Swiss cheese,'", 14, RED, "right", bold=True, alpha=a)
    b = fade(u, 1.5, 0.5)
    ax.plot([xs(4.6)] * 2, [WY + WH, 6.15], color=RED, lw=1.8, alpha=b)
    txt(ax, xs(4.6) - 0.1, 6.4, "and after 'lettuce,'", 14, RED, "left", bold=True, alpha=b)
    txt(ax, X0, 3.78, "the confidence dips at every pause", 14, MUTED, alpha=fade(u, 2.6, 0.5))
    ax.plot([xs(4.0)], [CB + conf_at(4.0) * CH], "o", ms=7, color=RED, alpha=fade(u, 2.6, 0.5))


def s5(ax, u):
    axes(ax, 99, conf=False)
    for a0, a1, _ in GAPS:
        ax.add_patch(Rectangle((xs(a0), WY - WH), xs(a1) - xs(a0), 2 * WH, fc=RED, ec="none", alpha=0.35))
    a = fade(u, 0.3, 0.5)
    card(ax, 0.7, 2.3, 7.0, 1.5, "", TEAL, alpha=a)
    txt(ax, 4.2, 3.35, "VAD knows", 16, MUTED, "center", alpha=a)
    txt(ax, 4.2, 2.8, "sound  or  no sound", 21, TEAL, "center", bold=True, alpha=a)
    b = fade(u, 2.0, 0.5)
    card(ax, 8.3, 2.3, 7.0, 1.5, "", RED, alpha=b)
    txt(ax, 11.8, 3.35, "VAD cannot tell", 16, MUTED, "center", alpha=b)
    txt(ax, 11.8, 2.8, "a breath  from  the end", 21, RED, "center", bold=True, alpha=b)


def draw(fig, t):
    ax = stage(fig, "VAD: is anyone speaking?", "Voice Agents Cohort · Session 2 · Notebook 5")
    s, u = scene_of(t, CAPS)
    [s0, s1, s2, s3, s4, s5][s](ax, u)
    captions(fig, t, CAPS)


if __name__ == "__main__":
    render(NAME, DUR, draw, title="VAD: is anyone speaking?",
           subtitle="How the agent hears a voice, 32 ms at a time", accent=TEAL)
