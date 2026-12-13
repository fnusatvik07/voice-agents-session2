"""s2v06 · An interruption, step by step: 12 words queued, caller talks at 1.0 s, 3 of 12 get through."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parent)); from s2a_common import *  # noqa: E401,E702,F403
from matplotlib.patches import Rectangle

NAME, DUR = "s2v06_interruption", 64.0
ST = [0, 9, 18, 34, 46, 53]
CAPS = [(0, "12 words queued, one word every 0.25 s"),
        (ST[1], "At 1.0 s the bot is part-way through word 4"),
        (ST[2], "ANY voice while the bot talks = interruption"),
        (ST[3], "InterruptionFrame (a system frame) races through"),
        (ST[4], "Result: 3 of 12 words got through"),
        (ST[5], "The notebook fakes the caller with a timer")]
XS = [1.0 + 1.25 * i for i in range(12)]
QY, CW_, CH_ = 4.2, 1.1, 0.6
TI = 1.0


def word(ax, i, state, p=1.0, alpha=1.0):
    """i = 0..11. state: queued / speaking / done / cancelled / dropped"""
    x, lab = XS[i], f"word{i + 1}"
    if state in ("queued",):
        chip(ax, x, QY, lab, DAT, DAT_BG, 13, w=CW_, h=CH_, alpha=alpha, lw=1.5)
    elif state in ("speaking", "cancelled"):
        col = RED if state == "cancelled" else DAT
        chip(ax, x, QY, lab, col, DAT_BG, 13, w=CW_, h=CH_, alpha=alpha, lw=2.0)
        ax.add_patch(Rectangle((x - CW_ / 2 + 0.03, QY - CH_ / 2 + 0.03), (CW_ - 0.06) * p, CH_ - 0.06,
                               fc=DAT, ec="none", alpha=0.75 * alpha, zorder=4))
        T(ax, x, QY, lab, 13, PAPER if p > 0.5 else INK, bold=True, alpha=alpha).set_zorder(6)
    elif state == "done":
        chip(ax, x, QY, lab, DAT, DAT, 13, w=CW_, h=CH_, alpha=alpha, tc=PAPER, lw=1.5)
    else:
        chip(ax, x, QY, lab, RED, SLATE_BG, 13, w=CW_, h=CH_, alpha=alpha, lw=1.4, tc=RED)


def queue_at(ax, ts):
    for i in range(12):
        s = 0.05 + 0.25 * i
        p = clamp((ts - s) / 0.25)
        word(ax, i, "queued" if p <= 0 else ("done" if p >= 1 else "speaking"), p)
    T(ax, 8, 3.35, "the Speaker's queue: it handles one word every 0.25 s", 15, MUTED)
    T(ax, 15.6, 6.2, f"t = {ts:.2f} s", 20, INK, "right", True, family=MONO)


def after(ax, r):
    """r = 0..1 progress of the 'thrown away' animation."""
    for i in range(12):
        if i < 3:
            word(ax, i, "done")
        elif i == 3:
            word(ax, i, "cancelled", 0.8)
        else:
            a = 1 - 0.65 * prog(r, 0, 1)
            word(ax, i, "dropped", alpha=a)
            if r > 0.2:
                cross(ax, XS[i], QY, 0.14, RED, 2.5, alpha=a)


def s2(ax, lt):
    queue_at(ax, TI)
    a = fade(lt, 0.3, 0.5)
    # waveform
    xs = [1.0 + 0.12 * k for k in range(30)]
    for k, x in enumerate(xs):
        h = 0.15 + 0.5 * abs(math.sin(k * 0.7 + lt * 6)) * (0.5 + 0.5 * math.sin(k * 0.23))
        ax.plot([x, x], [2.2 - h, 2.2 + h], color=TEAL, lw=3, alpha=a, solid_capstyle="round")
    T(ax, 2.7, 1.35, "the caller's voice", 15, TEAL, bold=True, alpha=a)
    b = fade(lt, 2.0, 0.5)
    arrow(ax, 4.9, 2.2, 6.1, 2.2, alpha=b)
    box(ax, 6.2, 1.7, 3.4, 1.0, "VAD hears\na voice?", fc=CARD, ec=INK, size=16, alpha=b, lw=2.2)
    c = fade(lt, 4.0, 0.5)
    arrow(ax, 9.7, 2.2, 10.9, 2.2, alpha=c)
    box(ax, 11.0, 1.7, 4.4, 1.0, "yes: interrupt!", fc=SYS_BG, ec=SYS, color=SYS, size=17, alpha=c, lw=2.4)
    d = fade(lt, 7.0, 0.5)
    for x, w in [(7.0, '"stop!"'), (9.2, '"wait..."'), (11.9, '"um, actually"')]:
        chip(ax, x, 0.65, w, MUTED, SLATE_BG, 13, h=0.5, alpha=d, lw=1.4, tc=INK)
    T(ax, 3.6, 0.65, "any of these:", 14, MUTED, "center", alpha=d)
    T(ax, 15.6, 0.65, "", 13)
    e = fade(lt, 10.0, 0.5)
    T(ax, 8, 3.5 + 0.0, "", 13)
    T(ax, 8, 5.7, "it never looks at WHICH words are said", 19, RED, bold=True, alpha=e)


def s3(ax, lt):
    p = prog(lt, 0.8, 2.6)
    if lt < 3.0:
        queue_at(ax, TI)
        chip(ax, lerp(2.4, XS[3], p), lerp(6.0, 5.2, p), "InterruptionFrame", SYS, SYS_BG, 14, w=2.6, h=0.5)
    else:
        after(ax, clamp((lt - 3.0) / 3.5))
        T(ax, 15.6, 6.2, f"t = {TI:.2f} s", 20, INK, "right", True, family=MONO)
        T(ax, 8, 3.35, "word4 cancelled mid-word", 16, RED, bold=True, alpha=fade(lt, 3.0, 0.4))
        T(ax, 11.4, 5.2, "words 5 to 12: thrown away", 16, RED, bold=True, alpha=fade(lt, 3.6, 0.4))
    T(ax, 8, 2.2, "a system frame does not wait in line", 19, SYS, bold=True, alpha=fade(lt, 1.0, 0.5))


def s4(ax, lt):
    after(ax, 1.0)
    T(ax, 15.6, 6.2, f"t = {TI:.2f} s", 20, INK, "right", True, family=MONO)
    a = fade(lt, 0.5, 0.6)
    T(ax, 8, 2.4, "3 of 12 words", 44, INK, bold=True, alpha=a)
    T(ax, 8, 1.3, "spoken before the interruption", 18, MUTED, alpha=a)


def s5(ax, lt):
    a = fade(lt, 0.3, 0.5)
    chip(ax, 8, 5.6, "notebook: a timer fakes the caller at t = 1.0 s", MUTED, SLATE_BG, 17, h=0.7, alpha=a, tc=INK)
    code = ["class Speaker(FrameProcessor):", "    async def process_frame(self, frame, direction):",
            "        await super().process_frame(frame, direction)", "        ...   # no interruption code here"]
    box(ax, 0.7, 1.5, 14.6, 3.2, "", fc=SLATE_BG, ec=GRID, lw=1.6, alpha=fade(lt, 1.5, 0.5))
    for k, ln in enumerate(code):
        b = fade(lt, 1.8 + 0.6 * k, 0.4)
        T(ax, 1.1, 4.1 - 0.7 * k, ln, 16, SYS if k == 2 else INK, "left", k == 2, b, family=MONO)
    c = fade(lt, 5.5, 0.5)
    T(ax, 8, 0.95, "FrameProcessor handles interruptions, inside super().process_frame()", 17, SYS, bold=True, alpha=c)


def draw(fig, t):
    ax = stage(fig, "An interruption, step by step")
    i, lt = scene_of(t, ST)
    if i == 0:
        queue_at(ax, 0.0)
        T(ax, 8, 2.2, "12 words, all queued at once", 22, INK, bold=True, alpha=fade(lt, 1.0, 0.5))
    elif i == 1:
        queue_at(ax, TI * prog(lt, 0.8, 6.8))
    elif i == 2:
        s2(ax, lt)
    elif i == 3:
        s3(ax, lt)
    elif i == 4:
        s4(ax, lt)
    else:
        s5(ax, lt)
    captions(fig, t, CAPS)


if __name__ == "__main__":
    render(NAME, DUR, draw, title="An interruption, step by step", subtitle="Three of twelve words got through", accent=PINK)
