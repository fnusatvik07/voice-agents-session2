"""s2v03 · Inside a processor: queue -> process_frame() -> pass on / change / add / drop; one watch vs many."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parent)); from s2a_common import *  # noqa: E401,E702,F403

NAME, DUR = "s2v03_inside_a_processor", 78.0
ST = [0, 13, 26, 40, 58]
CAPS = [(0, "A processor: a queue, then process_frame()"),
        (ST[1], "Example: three small processors in a row"),
        (ST[2], "A watch at the end sees only the finished output"),
        (ST[3], "Put a watch after each processor"),
        (ST[4], "A watch shows one point, not the whole line")]

SENT = "a turkey sandwich with swiss cheese please"
WORDS = SENT.split()
CX = [1.9, 5.8, 9.7, 13.6]
PX = [3.85, 7.75, 11.65]
PN = [("SplitWords", "adds frames:\n1 sentence becomes 7"), ("NoCheese", "drops frames:\nany text with cheese"),
      ("Shout", "changes frames:\ntext to CAPITALS")]


def s0(ax, lt):
    a = fade(lt, 0.0, 0.5)
    T(ax, 2.6, 5.7, "its queue", 15, MUTED, alpha=a)
    box(ax, 0.6, 2.6, 4.0, 2.7, "", fc=SLATE_BG, ec=INK, lw=2.0, alpha=a)
    for k in range(3):
        chip(ax, 2.6, 4.7 - 0.8 * k, ["frame", "frame", "frame"][k], DAT, DAT_BG, 14, w=2.2, h=0.55,
             alpha=fade(lt, 0.5 + 0.4 * k, 0.4))
    arrow(ax, 4.7, 3.95, 5.7, 3.95, alpha=a)
    b = fade(lt, 2.0, 0.5)
    box(ax, 5.8, 2.9, 3.6, 2.1, "process_frame()", fc=CARD, ec=INK, size=17, alpha=b, lw=2.4)
    T(ax, 7.6, 2.4, "called once for each frame", 14, MUTED, alpha=b)
    outs = ["pass it on", "change it", "add new frames", "drop it"]
    for k, o in enumerate(outs):
        c = fade(lt, 4.0 + 1.6 * k, 0.5)
        y = 5.7 - 1.25 * k
        col = RED if k == 3 else INK
        chip(ax, 12.9, y, o, col, SLATE_BG, 16, w=3.6, h=0.7, alpha=c, lw=2.0)
        arrow(ax, 9.5, 3.95, 11.0, y, color=col, alpha=c * 0.8, lw=1.6)
    T(ax, 8, 1.1, "Rule: call super().process_frame() first, and push on what you do not handle", 15, MUTED,
      alpha=fade(lt, 10.5, 0.6))


def pipeline_row(ax, a=1.0):
    for (n, sub), x in zip(PN, PX):
        box(ax, x - 1.3, 5.55, 2.6, 0.7, n, fc=CARD, ec=INK, size=16, alpha=a, lw=2.2)
    for x0, x1 in [(0.6, 2.5), (5.2, 6.4), (9.1, 10.3), (13.0, 14.0)]:
        arrow(ax, x0, 5.9, x1, 5.9, color=MUTED, alpha=a, lw=1.8)
    arrow(ax, 13.0, 5.9, 15.4, 5.9, color=MUTED, alpha=a, lw=1.8)


def col_items(idx):
    if idx == 0:
        return [SENT]
    if idx == 1:
        return WORDS
    if idx == 2:
        return [w for w in WORDS if w != "cheese"]
    return [w.upper() for w in WORDS if w != "cheese"]


HEADS = ["1  what goes in", "2  after SplitWords", "3  after NoCheese", "4  after Shout"]


def column(ax, idx, a, lt=0.0, t0=0.0, watch=True):
    x = CX[idx]
    T(ax, x, 4.85, HEADS[idx], 14, INK, bold=True, alpha=a)
    items = col_items(idx)
    if idx == 0:
        chip(ax, x, 3.5, "a turkey sandwich\nwith swiss\ncheese please", DAT, DAT_BG, 13, w=3.0, h=1.25, alpha=a)
        n = "1 frame"
    else:
        for k, w in enumerate(items):
            chip(ax, x, 4.25 - 0.42 * k, w, DAT, DAT_BG, 13, w=2.0, h=0.34, alpha=a * fade(lt, t0 + 0.12 * k, 0.25), lw=1.4)
        n = f"{len(items)} frames"
    T(ax, x, 0.55, n, 15, DAT, bold=True, alpha=a)
    if watch:
        chip(ax, x, 1.1, "watch()", INK, SLATE_BG, 13, w=1.5, h=0.38, alpha=a, lw=1.4)


def hidden(ax, idx, a):
    x = CX[idx]
    box(ax, x - 1.5, 1.6, 3.0, 3.0, "?", fc=PAPER, ec=GRID, color=MUTED, size=40, alpha=a, lw=1.6)
    T(ax, x, 4.85, HEADS[idx], 14, MUTED, bold=True, alpha=a)


def s1(ax, lt):
    pipeline_row(ax)
    column(ax, 0, fade(lt, 0.5, 0.5), watch=False)
    for k, ((n, sub), x) in enumerate(zip(PN, PX)):
        a = fade(lt, 4.0 + 3.0 * k, 0.5)
        T(ax, x, 2.0, sub, 15, [DAT, RED, AMBER][k], bold=True, alpha=a)


def s2(ax, lt):
    pipeline_row(ax)
    column(ax, 0, 1.0)
    hidden(ax, 1, fade(lt, 0.5, 0.5))
    hidden(ax, 2, fade(lt, 0.5, 0.5))
    column(ax, 3, fade(lt, 3.0, 0.6), lt, 3.0)
    chip(ax, 7.75, 0.55, "a camera at the end of the line", RED, SLATE_BG, 14, w=4.6, h=0.5, alpha=fade(lt, 7.5, 0.6))


def s3(ax, lt):
    pipeline_row(ax)
    labs = [("added", DAT), ("dropped", RED), ("changed", AMBER)]
    for k in range(4):
        t0 = 0.5 + 5.5 * k
        column(ax, k, fade(lt, t0, 0.5), lt, t0 + 0.4)
        if k:
            T(ax, PX[k - 1], 2.2, labs[k - 1][0], 15, labs[k - 1][1], bold=True, alpha=fade(lt, t0 + 3.0, 0.5))


def draw(fig, t):
    ax = stage(fig, "Inside a processor")
    i, lt = scene_of(t, ST)
    if i == 0:
        s0(ax, lt)
    elif i == 1:
        s1(ax, lt)
    elif i == 2:
        s2(ax, lt)
    else:
        s3(ax, lt + (40.0 if i == 4 else 0.0))
    captions(fig, t, CAPS)


if __name__ == "__main__":
    render(NAME, DUR, draw, title="Inside a processor", subtitle="And why one watch is not enough", accent=TEAL)
