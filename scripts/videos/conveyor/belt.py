"""The conveyor-belt drawing kit: ONE belt, drawn the same way in every scene.

  * a horizontal belt (BELT_Y) with ticks that scroll at BELT_SPEED
  * stations: labelled boxes above the belt (they glow when a chip passes under them)
  * chips: small rounded items that ride the belt
        parcel = blue (content), sign = amber (instruction), alarm = violet (urgent)
  * tiny icons (person, crate, database, lock...) drawn with matplotlib patches, no emoji

Built on the house style in ../vstyle.py (left untouched). Data coordinates: x 0..16, y 0..HS (~6.68).
"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from vb import *  # noqa: E402,F401,F403  (vstyle + txt/card/dot helpers)
from matplotlib.patches import Circle, Ellipse, Wedge, Arc, Polygon, Rectangle  # noqa: E402

# ---- colour roles --------------------------------------------------------------------
PARCEL = TEAL                 # blue: content
SIGN = "#FFC83D"              # amber/yellow: instructions (kept apart from the orange "speak" colour)
ALARM = PINK                  # violet: urgent
INK_ON = "#0B0B0E"            # text on bright chips
SIGN_BG = "#33290B"

BELT_Y = 2.8
BELT_SPEED = 3.2              # units per second, the same in every scene
STN_Y, STN_H, STN_W = 3.85, 1.15, 2.3

# key: (x centre, title, subtitle, colour, background)
STATIONS = {
    "ear":      (1.5,  "Ear",        "microphone",     TEAL,   TEAL_BG),
    "listener": (4.1,  "Listener",   "speech-to-text", TEAL,   TEAL_BG),
    "judge":    (6.7,  "Turn judge", "are you done?",  TEAL,   TEAL_BG),
    "thinker":  (9.3,  "Thinker",    "the AI brain",   VIOLET, VIOLET_BG),
    "speaker":  (11.9, "Speaker",    "text-to-speech", AMBER,  AMBER_BG),
    "mouth":    (14.5, "Mouth",      "sound out",      AMBER,  AMBER_BG),
}
SX = {k: v[0] for k, v in STATIONS.items()}


def mix(c1, c2, a):
    """Blend two hex colours (a=0 -> c1, a=1 -> c2)."""
    import matplotlib.colors as mc
    r1, r2 = mc.to_rgb(c1), mc.to_rgb(c2)
    return tuple(r1[i] + (r2[i] - r1[i]) * a for i in range(3))


def rbox(ax, x, y, w, h, fc, ec, lw=2.0, alpha=1.0, r=0.18, z=2, ls="-"):
    p = FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={r}", fc=fc, ec=ec, lw=lw,
                       alpha=alpha, zorder=z, ls=ls)
    ax.add_patch(p)
    return p


# ---- the belt ----------------------------------------------------------------------------
def draw_belt(ax, t, x0=0.2, x1=15.8, alpha=1.0, moving=True):
    """Belt band with scrolling ticks. `moving=False` freezes it."""
    rbox(ax, x0, BELT_Y - 0.27, x1 - x0, 0.54, "#17171C", GRID, lw=1.6, alpha=alpha, r=0.27, z=1)
    off = (t * BELT_SPEED if moving else 0.0) % 0.5
    x = x0 + 0.25 - off
    while x < x1 - 0.2:
        if x > x0 + 0.2:
            ax.plot([x, x], [BELT_Y - 0.17, BELT_Y - 0.1], color=GRID, lw=2, alpha=alpha, zorder=1.5)
        x += 0.5


# ---- stations ------------------------------------------------------------------------------
def glow_at(chips, t, x, reach=1.25):
    """0..1: how close the nearest visible chip on the belt is to x (so a station pulses as items pass)."""
    g = 0.0
    for c in chips:
        p = c.at(t)
        if p and p["alpha"] > 0.4 and abs(p["y"] - BELT_Y) < 0.3:
            g = max(g, 1 - abs(p["x"] - x) / reach)
    return clamp(g * 1.4)


def draw_station(ax, key, glow=0.0, alpha=1.0, sub=True, dim=False, link=True, y=STN_Y, label=None, w=STN_W, flash=0.0, tsize=15.5):
    cx, title, subtitle, col, bg = STATIONS[key]
    if dim:
        alpha *= 0.35
    if glow > 0:   # soft halo
        rbox(ax, cx - w / 2 - 0.1, y - 0.1, w + 0.2, STN_H + 0.2, "none", col, lw=1.5, alpha=0.5 * glow * alpha, r=0.26, z=1.8)
    fc = mix(bg, col, 0.28 * glow)
    rbox(ax, cx - w / 2, y, w, STN_H, fc, col, lw=2.0 + 1.6 * glow, alpha=alpha, z=2)
    if link:
        ax.plot([cx, cx], [y, BELT_Y + 0.3], color=col, lw=2, alpha=0.5 * alpha, zorder=1.4)
    if flash > 0:   # alarm passing: violet outline
        rbox(ax, cx - w / 2 - 0.06, y - 0.06, w + 0.12, STN_H + 0.12, "none", ALARM, lw=4.5 * flash, alpha=flash * alpha, r=0.24, z=2.5)
    ty = y + STN_H * (0.62 if sub else 0.5)
    ax.text(cx, ty, label or title, ha="center", va="center", fontsize=tsize, color=col, fontweight="bold",
            alpha=alpha, family=SANS, zorder=3)
    if sub:
        ax.text(cx, y + STN_H * 0.26, subtitle, ha="center", va="center", fontsize=10.5, color=INK,
                alpha=0.8 * alpha, family=SANS, zorder=3)


def draw_notebook(ax, glow=0.0, alpha=1.0):
    cx = SX["thinker"]
    y = BELT_Y - 1.85
    rbox(ax, cx - 1.15, y, 2.3, 0.85, mix(VIOLET_BG, VIOLET, 0.25 * glow), VIOLET, lw=2 + glow, alpha=alpha, z=2, ls=(0, (4, 3)))
    ax.text(cx, y + 0.43, "Notebook", ha="center", va="center", fontsize=14.5, color=VIOLET, fontweight="bold", alpha=alpha, family=SANS, zorder=3)
    ax.text(cx + 1.7, y + 0.43, "remembers", ha="left", va="center", fontsize=10.5, color=MUTED, alpha=alpha, family=SANS)
    ax.plot([cx, cx], [BELT_Y - 0.3, y + 0.85], color=VIOLET, lw=2, alpha=0.5 * alpha, ls=(0, (3, 3)), zorder=1.4)


# ---- chips ---------------------------------------------------------------------------------
KIND_FILL = {"parcel": PARCEL, "sign": SIGN, "alarm": ALARM}


class Chip:
    """One item on the belt.

    wp     : waypoints [(t, x), ...]; x is linear between them (the belt moves at constant speed)
    labels : [(x_from, text, kind), ...] -> what the chip is called once it is past x_from
             (so a slice of voice can turn into a word at the Listener, and so on)
    fall   : time at which it is swept off the belt (it drops and fades)
    stay   : keep showing after the last waypoint
    """

    def __init__(self, kind="parcel", label="", wp=(), labels=None, fall=None, stay=False, y=BELT_Y, size=11.5, scale=1.0, fall_to=3.2):
        self.kind, self.label, self.wp = kind, label, list(wp)
        self.scale, self.fall_to = scale, fall_to
        self.labels = labels or []
        self.fall, self.stay, self.y, self.size = fall, stay, y, size

    def at(self, t):
        t0, t1 = self.wp[0][0], self.wp[-1][0]
        if t < t0 - 1e-9:
            return None
        end = t1 + (1e9 if self.stay else 0.2)
        if self.fall is not None:
            end = min(end, self.fall + 0.75)
        if t > end:
            return None
        x = self.wp[-1][1]
        for (ta, xa), (tb, xb) in zip(self.wp, self.wp[1:]):
            if ta <= t <= tb:
                x = xa + (xb - xa) * (t - ta) / max(tb - ta, 1e-9)
                break
        kind, label = self.kind, self.label
        for xf, lab, k in self.labels:
            if x >= xf:
                label, kind = lab, k
        y, a = self.y, clamp((t - t0) / 0.18)
        if self.fall is not None and t > self.fall:
            u = t - self.fall
            y = self.y - self.fall_to * u * u * 1.3
            a *= clamp(1 - u / 0.7)
        elif not self.stay:
            a *= clamp((t1 + 0.2 - t) / 0.2) if t > t1 else 1
        return {"x": x, "y": y, "alpha": a, "kind": kind, "label": label, "scale": self.scale}


def draw_chip(ax, p, size=11.5):
    if not p or p["alpha"] <= 0.01:
        return
    lab = p["label"]
    w = 0.30 if not lab else 0.34 + 0.125 * len(lab) * size / 11.5
    sc = p.get("scale", 1.0)
    w *= sc
    h = 0.42 * sc
    col = KIND_FILL[p["kind"]]
    rbox(ax, p["x"] - w / 2, p["y"] - h / 2, w, h, col, "#FFFFFF" if p["kind"] == "alarm" else col,
         lw=1.6 if p["kind"] == "alarm" else 0.8, alpha=p["alpha"], r=0.12, z=5)
    if lab:
        ax.text(p["x"], p["y"], lab, ha="center", va="center", fontsize=size, color=INK_ON, fontweight="bold",
                alpha=p["alpha"], family=SANS, zorder=6)


def draw_chips(ax, chips, t):
    for c in chips:
        draw_chip(ax, c.at(t), c.size)


def stream(t0, n, dt, x0, x1, speed=BELT_SPEED, **kw):
    """n chips that enter at x0 every dt seconds and ride to x1 at `speed`."""
    out = []
    for i in range(n):
        ts = t0 + i * dt
        out.append(Chip(wp=[(ts, x0), (ts + (x1 - x0) / speed, x1)], **kw))
    return out


# ---- small icons -----------------------------------------------------------------------------
def person(ax, x, y, col=INK, s=1.0, alpha=1.0, talking=False, t=0.0, fc="#2B2B34"):
    """Head + shoulders, with eyes; the mouth opens when `talking`."""
    ax.add_patch(Wedge((x, y - 0.1 * s), 0.78 * s, 0, 180, fc=fc, ec=col, lw=2, alpha=alpha, zorder=3))
    ax.add_patch(Circle((x, y + 0.62 * s), 0.42 * s, fc=fc, ec=col, lw=2, alpha=alpha, zorder=4))
    for dx in (-0.15, 0.15):
        ax.add_patch(Circle((x + dx * s, y + 0.7 * s), 0.045 * s, fc=col, ec="none", alpha=alpha, zorder=5))
    if talking:
        m = 0.05 + 0.07 * abs(math.sin(t * 12))
        ax.add_patch(Ellipse((x, y + 0.48 * s), 0.18 * s, m * 2 * s, fc=col, ec="none", alpha=alpha, zorder=5))
    else:
        ax.add_patch(Arc((x, y + 0.5 * s), 0.26 * s, 0.14 * s, theta1=200, theta2=340, ec=col, lw=1.6, alpha=alpha, zorder=5))


def crate(ax, x, y, w=1.0, h=0.75, col=PARCEL, label="", alpha=1.0, size=11):
    rbox(ax, x - w / 2, y - h / 2, w, h, mix(PAPER, col, 0.25), col, lw=2.2, alpha=alpha, r=0.08, z=6)
    ax.plot([x - w / 2, x + w / 2], [y, y], color=col, lw=1.2, alpha=0.5 * alpha, zorder=6.2)
    ax.plot([x, x], [y - h / 2, y + h / 2], color=col, lw=1.2, alpha=0.5 * alpha, zorder=6.2)
    if label:
        ax.text(x, y - h / 2 - 0.22, label, ha="center", va="center", fontsize=size, color=col, alpha=alpha, family=SANS, fontweight="bold")


def database(ax, x, y, col=VIOLET, w=1.3, h=0.9, alpha=1.0):
    for k in range(3):
        ax.add_patch(Rectangle((x - w / 2, y - h / 2 + k * h / 3), w, h / 3, fc=mix(PAPER, col, 0.2), ec="none", alpha=alpha, zorder=3))
        ax.add_patch(Ellipse((x, y - h / 2 + k * h / 3), w, 0.28, fc=mix(PAPER, col, 0.2), ec=col, lw=1.6, alpha=alpha, zorder=3.1))
    ax.add_patch(Ellipse((x, y + h / 2), w, 0.28, fc=mix(PAPER, col, 0.35), ec=col, lw=1.8, alpha=alpha, zorder=3.2))
    ax.plot([x - w / 2, x - w / 2], [y - h / 2, y + h / 2], color=col, lw=1.8, alpha=alpha, zorder=3.3)
    ax.plot([x + w / 2, x + w / 2], [y - h / 2, y + h / 2], color=col, lw=1.8, alpha=alpha, zorder=3.3)


def lock(ax, x, y, col=RED, s=1.0, alpha=1.0, opened=False):
    ax.add_patch(Arc((x + (0.22 * s if opened else 0), y + (0.4 if opened else 0.22) * s), 0.44 * s, 0.56 * s, theta1=0, theta2=180, ec=col, lw=3, alpha=alpha, zorder=4))
    rbox(ax, x - 0.3 * s, y - 0.28 * s, 0.6 * s, 0.5 * s, mix(PAPER, col, 0.3), col, lw=2, alpha=alpha, r=0.06, z=4.2)
    ax.add_patch(Circle((x, y - 0.03 * s), 0.06 * s, fc=col, ec="none", alpha=alpha, zorder=5))


def mic(ax, x, y, col=TEAL, s=1.0, alpha=1.0, slash=False):
    rbox(ax, x - 0.15 * s, y - 0.05 * s, 0.3 * s, 0.55 * s, mix(PAPER, col, 0.3), col, lw=2, alpha=alpha, r=0.15 * s, z=4)
    ax.add_patch(Arc((x, y + 0.1 * s), 0.6 * s, 0.6 * s, theta1=200, theta2=340, ec=col, lw=2, alpha=alpha, zorder=4))
    ax.plot([x, x], [y - 0.2 * s, y - 0.4 * s], color=col, lw=2, alpha=alpha, zorder=4)
    ax.plot([x - 0.2 * s, x + 0.2 * s], [y - 0.4 * s, y - 0.4 * s], color=col, lw=2, alpha=alpha, zorder=4)
    if slash:
        ax.plot([x - 0.45 * s, x + 0.45 * s], [y + 0.55 * s, y - 0.5 * s], color=RED, lw=3.5, alpha=alpha, zorder=6)


def wave(ax, x0, x1, t, ts, te, col, rtl=False, speed=BELT_SPEED * 1.4, n=None, amp=0.45, y=BELT_Y + 1.0, alpha=1.0):
    """A packet of sound bars travelling from x0 to x1 (or right-to-left), sent between ts and te."""
    n = n or int(abs(x1 - x0) / 0.26)
    d = -1 if rtl else 1
    for i in range(n):
        x = x0 + d * i * (abs(x1 - x0) / n)
        dist = abs(x - x0)                      # how far from the source
        front = speed * (t - ts)                 # wave front
        back = speed * (t - te) if t > te else -1  # tail (after the sender stops)
        if dist < front and dist > back:
            h = 0.08 + amp * abs(math.sin(i * 0.9 - t * 9) * math.cos(i * 0.31))
            ax.add_patch(FancyBboxPatch((x - 0.07, y - h / 2), 0.14, h, boxstyle="round,pad=0,rounding_size=0.07",
                                        fc=col, ec="none", alpha=alpha, zorder=3))


# ---- timing / scene plumbing ------------------------------------------------------------------
def fin(fig, t, dur, d=0.35):
    """Fade the whole frame in at the start and out at the end of a scene."""
    a = max(1 - prog(t, 0, d), prog(t, dur - d, dur))
    if a > 0.003:
        fig.add_artist(plt.Rectangle((0, 0), 1, 1, color=PAPER, alpha=a, transform=fig.transFigure, zorder=100))


def sign_label(ax, x, y, text, col, alpha=1.0, size=14, bold=True, ha="center"):
    ax.text(x, y, text, ha=ha, va="center", fontsize=size, color=col, fontweight="bold" if bold else "normal",
            alpha=alpha, family=SANS, zorder=7)
