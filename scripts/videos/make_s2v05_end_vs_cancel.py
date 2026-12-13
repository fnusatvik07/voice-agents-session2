"""s2v05 · EndFrame (control) waits its turn; CancelFrame (system) jumps the queue."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parent)); from s2a_common import *  # noqa: E401,E702,F403

NAME, DUR = "s2v05_end_vs_cancel", 52.0
ST = [0, 9, 22, 35]
CAPS = [(0, "Two ways to stop a pipeline"),
        (ST[1], "EndFrame waits its turn: all 8 words, then stop"),
        (ST[2], "CancelFrame jumps the queue: stop now"),
        (ST[3], "Goodbye: EndFrame.  Caller hung up: CancelFrame")]
XS = [1.4 + 1.5 * i for i in range(9)]
STEP, T0 = 0.5, 1.0


def lane(ax, kind, y, lt, alpha=1.0):
    is_end = kind == "end"
    c = CTL if is_end else SYS
    T(ax, 0.4, y + 0.85, "EndFrame  (control frame): joins the back of the queue" if is_end else
      "CancelFrame  (system frame): jumps to the front", 17, c, "left", True, alpha)
    cancel_at = 3.0
    ndone = int(clamp((lt - T0) / STEP, 0, 8)) if lt >= T0 else 0
    if not is_end:
        ndone = min(ndone, 3)
    dropped = (not is_end) and lt >= cancel_at
    for i in range(8):
        done = i < ndone
        drop = dropped and not done
        if done:
            chip(ax, XS[i], y, f"word{i + 1}", DAT, DAT, 14, w=1.3, h=0.55, alpha=alpha, tc=PAPER)
        elif drop:
            chip(ax, XS[i], y, f"word{i + 1}", RED, SLATE_BG, 14, w=1.3, h=0.55, alpha=alpha * 0.8, lw=1.4)
            cross(ax, XS[i], y, 0.14, RED, 2.5, alpha)
        else:
            chip(ax, XS[i], y, f"word{i + 1}", DAT, DAT_BG, 14, w=1.3, h=0.55, alpha=alpha)
    # processing pointer
    if T0 <= lt and ndone < 8 and not dropped:
        arrow(ax, XS[ndone], y + 0.75, XS[ndone], y + 0.38, color=INK, alpha=alpha, lw=2)
    if is_end:
        fin = lt >= T0 + 8 * STEP
        chip(ax, XS[8], y, "EndFrame", CTL, CTL if fin else CTL_BG, 14, w=1.5, h=0.55, alpha=alpha, tc=PAPER if fin else None)
        T(ax, 8, y - 0.8, f"{ndone} of 8 words got through" + ("  -  then it stops" if fin else ""), 18,
          INK, bold=True, alpha=alpha * (1 if lt >= 0.8 else 0))
    else:
        p = prog(lt, 2.0, cancel_at)
        if lt < 2.0:
            chip(ax, 13.6, y - 0.9, "CancelFrame", SYS, SYS_BG, 14, w=1.9, h=0.55, alpha=alpha * fade(lt, 0.4, 0.4) if lt > 0.4 else 0)
        else:
            x = lerp(13.6, XS[3], p)
            yy = y - 0.9
            chip(ax, x, yy, "CancelFrame", SYS, SYS_BG, 14, w=1.9, h=0.55, alpha=alpha)
            if p > 0.99:
                arrow(ax, XS[3], yy + 0.3, XS[3], y - 0.32, color=SYS, alpha=alpha, lw=2.4)
        if lt >= cancel_at:
            T(ax, 8, y - 1.65, "3 of 8 words got through  -  stopped now", 18, RED, bold=True, alpha=alpha * fade(lt, cancel_at, 0.4))


def s3(ax, lt):
    for k, (x, c, bg, head, l1, l2, l3) in enumerate([
            (0.5, CTL, CTL_BG, "EndFrame", "the conversation is over", "finish what is queued,", "then stop"),
            (8.3, SYS, SYS_BG, "CancelFrame", "the caller hung up", "stop now, drop the rest", "nobody is listening")]):
        a = fade(lt, 0.3 + 5.0 * k, 0.5)
        box(ax, x, 0.9, 7.2, 5.0, "", fc=bg, ec=c, lw=2.4, alpha=a)
        T(ax, x + 3.6, 5.2, head, 26, c, bold=True, alpha=a, family=MONO)
        T(ax, x + 3.6, 4.2, l1, 20, INK, bold=True, alpha=a)
        T(ax, x + 3.6, 3.1, l2, 20, INK, alpha=a)
        T(ax, x + 3.6, 2.4, l3, 20, INK, alpha=a)
        T(ax, x + 3.6, 1.5, "a polite goodbye" if k == 0 else "no wasted speech", 17, c, alpha=a, style="italic")


def draw(fig, t):
    ax = stage(fig, "Two ways to stop: EndFrame and CancelFrame")
    i, lt = scene_of(t, ST)
    if i == 0:
        lane(ax, "end", 5.2, 0.0, fade(lt, 0.2, 0.6)); lane(ax, "cancel", 2.5, 0.0, fade(lt, 3.0, 0.6))
    elif i == 1:
        lane(ax, "end", 5.2, lt + 0.0); lane(ax, "cancel", 2.5, 0.0, 0.35)
    elif i == 2:
        lane(ax, "end", 5.2, 20.0, 0.35); lane(ax, "cancel", 2.5, lt)
    else:
        s3(ax, lt)
    captions(fig, t, CAPS)


if __name__ == "__main__":
    render(NAME, DUR, draw, title="Two ways to stop", subtitle="EndFrame waits. CancelFrame does not.", accent=AMBER)
