"""s2v13: a silence timer can't tell a breath from the end; Smart Turn listens to HOW the voice ends.

Probabilities are the real ones from Notebook 5 (data_turn1_vad_smartturn.json) on turn1_greeting.wav.
"""
import sys, json, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parent)); from vb import *  # noqa: E401,E402,F403
from matplotlib.patches import Rectangle  # noqa: E402

NAME = "s2v13_smart_turn"
ST = {round(a, 2): (d, p) for a, d, p in json.loads((pathlib.Path(__file__).parent /
                                                      "data_turn1_vad_smartturn.json").read_text())["st"]}
CAPS = [(0.0, "A silence timer can't tell a breath from the end"),
        (7.0, "A short timer cuts in at the breath"),
        (14.0, "A long timer is safe, but every reply is slow"),
        (21.0, "Smart Turn listens to HOW the voice ends"),
        (28.0, "Mid-sentence pauses: about 1%, 'not yet'"),
        (35.0, "Right after 'mustard?': still unsure"),
        (42.0, "After 0.7 s of quiet: 'finished'"),
        (50.0, "A local model, about 50 ms, on by default")]
DUR = 57.0

TMAX = 6.4
X0, X1 = 0.7, 15.3
SC = (X1 - X0) / TMAX
WY, WH = 5.0, 0.85
END = 5.34


def xs(s):
    return X0 + s * SC


def base(ax, a=1.0):
    draw_wave(ax, X0, X1, WY, WH, TMAX, 99, TEAL, alpha=a)
    for s in range(7):
        txt(ax, xs(s), 1.15, f"{s} s", 13, MUTED, "center")


def flag(ax, sec, prob, dec, alpha=1.0, w=1.1):
    done = dec == "COMPLETE"
    col = VIOLET if done else AMBER
    x = xs(sec)
    ax.plot([x, x], [WY - WH - 0.05, 3.3], color=col, lw=2, alpha=alpha)
    card(ax, x - w / 2, 2.15, w, 1.15, f"{prob * 100:.0f}%\n{'finished' if done else 'not yet'}", col, size=13,
         alpha=alpha)


def s0(ax, u):
    base(ax)
    for i, x in enumerate([xs(3.98), xs(4.6), xs(5.9)]):
        a = fade(u, 1.0 + 1.0 * i, 0.4)
        txt(ax, x, 6.3, "?", 24, INK, "center", bold=True, alpha=a)
        ax.plot([x, x], [6.0, WY + WH + 0.1], color=MUTED, lw=1.2, alpha=a)
    txt(ax, 8.0, 3.2, "Every one of these is a silence.  Which one is the end?", 19, INK, "center", bold=True,
        alpha=fade(u, 4.0, 0.5))


def s1(ax, u):
    base(ax)
    ph = 3.4 + 0.7 * clamp((u - 0.5) / 2.5)
    ax.plot([xs(ph)] * 2, [WY - WH - 0.1, WY + WH], color=INK, lw=1.8, alpha=0.8, zorder=0)
    a = fade(u, 3.2, 0.5)
    ax.add_patch(Rectangle((xs(3.9), WY - WH), xs(4.06) - xs(3.9), 2 * WH, fc=RED, ec="none", alpha=0.45 * a))
    card(ax, 3.0, 2.0, 10.0, 1.2, "", RED, alpha=a)
    txt(ax, 8.0, 2.85, "SHORT TIMER: the bot answers at the breath", 18, RED, "center", bold=True, alpha=a)
    txt(ax, 8.0, 2.35, "...and talks over the rest of the order", 16, INK, "center", alpha=fade(u, 4.2, 0.5))


def s2(ax, u):
    base(ax)
    ph = 4.0 + 2.4 * clamp((u - 0.5) / 4.0)
    ax.plot([xs(ph)] * 2, [WY - WH - 0.1, WY + WH], color=INK, lw=1.8, alpha=0.8, zorder=0)
    w = max(0.0, ph - END)
    if w > 0:
        ax.add_patch(Rectangle((xs(END), 3.55), w * SC, 0.4, fc=RED, ec="none"))
    a = fade(u, 3.5, 0.5)
    txt(ax, xs(END) - 0.2, 3.75, "waiting...", 16, RED, "right", bold=True, alpha=a)
    card(ax, 3.0, 1.75, 10.0, 1.2, "", AMBER, alpha=fade(u, 4.6, 0.5))
    txt(ax, 8.0, 2.6, "LONG TIMER: no mistakes, but dead air every turn", 18, AMBER, "center", bold=True,
        alpha=fade(u, 4.6, 0.5))
    txt(ax, 8.0, 2.1, "the caller thinks the line went dead", 16, INK, "center", alpha=fade(u, 5.4, 0.5))


def s3(ax, u):
    a = fade(u, 0.3, 0.5)
    card(ax, 0.6, 3.6, 4.0, 1.5, "the audio\nso far", TEAL, size=18, alpha=a)
    b = fade(u, 1.5, 0.5)
    arrow(ax, 4.7, 4.35, 5.9, 4.35, color=INK, alpha=b, lw=2.6)
    card(ax, 6.0, 3.6, 4.4, 1.5, "Smart Turn\nlocal model, ~50 ms", VIOLET, size=18, alpha=b)
    c = fade(u, 2.8, 0.5)
    arrow(ax, 10.5, 4.35, 11.7, 4.35, color=INK, alpha=c, lw=2.6)
    card(ax, 11.8, 3.6, 3.6, 1.5, "probability\nthe turn is done", AMBER, size=17, alpha=c)
    d = fade(u, 4.0, 0.5)
    txt(ax, 8.0, 2.3, "It listens to the tone, the rhythm, and whether the sentence sounds complete", 16, INK,
        "center", alpha=d)
    ax.add_patch(Rectangle((2.0, 1.3), 12.0, 0.4, fc=SLATE_BG, ec=GRID, alpha=d))
    g = prog(u, 4.5, 6.5)
    ax.add_patch(Rectangle((2.0, 1.3), 12.0 * g * 0.9, 0.4, fc=VIOLET, ec="none", alpha=d))
    txt(ax, 1.8, 1.5, "0%", 14, MUTED, "right", alpha=d)
    txt(ax, 14.2, 1.5, "100%", 14, MUTED, "left", alpha=d)


def marks(ax, u, secs, delay=0.8, step=0.9):
    for i, sec in enumerate(secs):
        d, p = ST[sec]
        flag(ax, sec, p, d, alpha=fade(u, delay + step * i, 0.5))


def s4(ax, u):
    base(ax)
    marks(ax, u, [4.05, 4.6])
    txt(ax, 3.2, 3.0, "mid-sentence pauses", 17, INK, "center", bold=True, alpha=fade(u, 1.0, 0.5))
    txt(ax, 3.2, 2.45, "a voice that clearly\nsounds unfinished", 15, MUTED, "center", alpha=fade(u, 2.0, 0.5))


def s5(ax, u):
    base(ax)
    marks(ax, u, [4.05, 4.6], delay=-9, step=0)
    marks(ax, u, [5.5], delay=0.8)
    txt(ax, 3.2, 3.0, "only 0.2 s after the question", 17, INK, "center", bold=True, alpha=fade(u, 1.5, 0.5))
    txt(ax, 3.2, 2.45, "too soon to be sure", 15, MUTED, "center", alpha=fade(u, 2.2, 0.5))


def s6(ax, u):
    base(ax)
    marks(ax, u, [4.05, 4.6, 5.5], delay=-9, step=0)
    a = fade(u, 0.5, 0.5)
    ax.plot([xs(END), xs(6.0)], [4.55, 4.55], color=INK, lw=2, alpha=a)
    for x in (xs(END), xs(6.0)):
        ax.plot([x, x], [4.45, 4.65], color=INK, lw=2, alpha=a)
    txt(ax, xs(5.67), 5.1, "0.7 s\nquiet", 14, INK, "center", alpha=a)
    d, p = ST[6.0]
    flag(ax, 6.0, p, d, alpha=fade(u, 1.8, 0.5), w=1.1)
    card(ax, 0.8, 2.0, 7.8, 1.2, "", VIOLET, alpha=fade(u, 3.2, 0.5))
    txt(ax, 4.7, 2.8, "Now the bot may answer", 19, VIOLET, "center", bold=True, alpha=fade(u, 3.2, 0.5))
    txt(ax, 4.7, 2.35, "and the caller was never cut off", 15, INK, "center", alpha=fade(u, 3.8, 0.5))


def s7(ax, u):
    items = [("runs on your computer", "no cloud call for this decision", TEAL),
             ("about 50 ms", "fast enough to ask at every pause", AMBER),
             ("on by default", "since Pipecat 1.12", VIOLET)]
    for i, (h, sub, col) in enumerate(items):
        a = fade(u, 0.4 + 0.9 * i, 0.5)
        x = 0.6 + i * 5.1
        card(ax, x, 3.6, 4.8, 1.8, "", col, alpha=a)
        txt(ax, x + 2.4, 4.8, h, 19, col, "center", bold=True, alpha=a)
        txt(ax, x + 2.4, 4.1, sub, 14, INK, "center", alpha=a)
    txt(ax, 8.0, 2.4, "LocalSmartTurnAnalyzerV3", 22, INK, "center", mono=True, alpha=fade(u, 3.4, 0.5))
    txt(ax, 8.0, 1.7, "VAD notices speech quickly.  Smart Turn decides when to reply.", 16, MUTED, "center",
        alpha=fade(u, 4.4, 0.5))


def draw(fig, t):
    ax = stage(fig, "Smart Turn: done or pausing?", "Voice Agents Cohort · Session 2 · Notebook 5")
    s, u = scene_of(t, CAPS)
    [s0, s1, s2, s3, s4, s5, s6, s7][s](ax, u)
    captions(fig, t, CAPS)


if __name__ == "__main__":
    render(NAME, DUR, draw, title="Smart Turn: done or pausing?",
           subtitle="Telling a breath from the end of a sentence", accent=VIOLET)
