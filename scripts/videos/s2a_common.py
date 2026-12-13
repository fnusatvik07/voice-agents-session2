"""Small helpers shared by the s2v01-s2v08 videos (uses only the vstyle palette)."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parent)); from vstyle import *  # noqa: E401,E702,F403

SYS, SYS_BG = PINK, PINK_BG      # system frame  = violet
DAT, DAT_BG = TEAL, TEAL_BG      # data frame    = blue
CTL, CTL_BG = AMBER, AMBER_BG    # control frame = amber


def cw(label, size=13):
    """Rough width of a chip for a label."""
    return max(0.9, 0.138 * size / 13 * max(len(s) for s in label.split("\n")) + 0.45)


def chip(ax, cx, cy, label, col, bg, size=13, w=None, h=0.5, alpha=1.0, lw=1.8, tc=None, bold=True):
    w = w or cw(label, size)
    box(ax, cx - w / 2, cy - h / 2, w, h, label, fc=bg, ec=col, color=tc or col, size=size, alpha=alpha, lw=lw,
        r=0.12, bold=bold)
    return w


def T(ax, x, y, s, size=15, color=INK, ha="center", bold=False, alpha=1.0, va="center", family=None, style=None):
    return ax.text(x, y, s, fontsize=size, color=color, ha=ha, va=va, alpha=alpha,
                   fontweight="bold" if bold else "normal", family=family or SANS, style=style)


def scene_of(t, starts):
    """-> (index, local time) of the scene that contains t."""
    i = 0
    for k, s in enumerate(starts):
        if t >= s:
            i = k
    return i, t - starts[i]


def hline(ax, x1, x2, y, col=GRID, lw=1.2, alpha=1.0, ls="-"):
    ax.plot([x1, x2], [y, y], color=col, lw=lw, alpha=alpha, ls=ls)


def cross(ax, x, y, s=0.16, col=RED, lw=3, alpha=1.0):
    ax.plot([x - s, x + s], [y - s, y + s], color=col, lw=lw, alpha=alpha)
    ax.plot([x - s, x + s], [y + s, y - s], color=col, lw=lw, alpha=alpha)
