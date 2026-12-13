"""One draw function per scene: draw(ax, t, C, dur).

t   = seconds since the scene started
C   = start time of each narration line in this scene (so every reveal is tied to the voice)
ax  = stage axes, data coordinates x 0..16, y 0..6.68 (title/caption are drawn by build.py)
"""
from belt import *  # noqa: F401,F403

A = fade          # A(t, t0, d) -> 0..1 fade-in starting at t0


def pill(ax, x, y, w, h, text, col, alpha=1.0, size=13, fill=None, tcol=None):
    rbox(ax, x - w / 2, y - h / 2, w, h, fill or mix(PAPER, col, 0.22), col, lw=1.8, alpha=alpha, r=h / 2, z=4)
    ax.text(x, y, text, ha="center", va="center", fontsize=size, color=tcol or col, fontweight="bold", alpha=alpha, family=SANS, zorder=5)


def tag(ax, x, y, text, col=INK, alpha=1.0, size=13, bold=True, ha="center"):
    ax.text(x, y, text, ha=ha, va="center", fontsize=size, color=col, fontweight="bold" if bold else "normal", alpha=alpha, family=SANS, zorder=7)


def check(ax, x, y, col=VIOLET, s=0.3, alpha=1.0, lw=4):
    ax.plot([x - s, x - s * 0.3, x + s], [y, y - s * 0.7, y + s * 0.8], color=col, lw=lw, alpha=alpha, solid_capstyle="round", zorder=7)


def cross(ax, x, y, col=RED, s=0.28, alpha=1.0, lw=4):
    ax.plot([x - s, x + s], [y - s, y + s], color=col, lw=lw, alpha=alpha, solid_capstyle="round", zorder=7)
    ax.plot([x - s, x + s], [y + s, y - s], color=col, lw=lw, alpha=alpha, solid_capstyle="round", zorder=7)


def pitch(ax, x0, y0, w, h, pts, col, alpha=1.0, lw=3):
    """A little pitch contour: pts are 0..1 heights, left to right."""
    xs = [x0 + w * i / (len(pts) - 1) for i in range(len(pts))]
    ys = [y0 + h * p for p in pts]
    from matplotlib.path import Path
    import numpy as _np
    xx = _np.linspace(xs[0], xs[-1], 60)
    yy = _np.interp(xx, xs, ys)
    k = _np.ones(9) / 9
    yy = _np.convolve(_np.pad(yy, 4, mode="edge"), k, mode="valid")
    ax.plot(xx, yy, color=col, lw=lw, alpha=alpha, solid_capstyle="round", zorder=4)


# =============================================================================== 1. the phone call
def s01(ax, t, C, dur):
    px1, px2, py = 2.5, 13.5, 3.5
    you_talk = (C[1] + 0.3 < t < C[1] + 2.3) or (C[3] + 1.4 < t < C[3] + 2.9)
    them_talk = (C[2] + 0.9 < t < C[2] + 2.7) or (C[3] + 0.1 < t < C[3] + 1.6)
    pa = 1 - prog(t, C[5] - 0.3, C[5] + 0.3)
    a0 = A(t, 0.0, 0.5) * pa
    person(ax, px1, py, TEAL, 1.5, a0, you_talk, t)
    person(ax, px2, py, AMBER, 1.5, a0, them_talk, t)
    tag(ax, px1, 1.95, "You", TEAL, a0, 17)
    tag(ax, px2, 1.95, "Them", AMBER, a0, 17)
    # what each side is doing, in words
    def status(x, txt, col):
        tag(ax, x, 1.45, txt, col, a0, 13, bold=False)
    if t < C[1]:
        pass
    elif t < C[2]:
        status(px1, "talking" if t < C[1] + 2.3 else "", TEAL)
        status(px2, "listening", AMBER)
    elif t < C[3]:
        status(px1, "pause...", TEAL)
        status(px2, "answering" if t > C[2] + 0.9 else "", AMBER)
    elif t < C[4] + 3:
        status(px1, "cuts in!" if t > C[3] + 1.4 else "", TEAL)
        status(px2, "stops" if t > C[3] + 1.7 else "talking", AMBER)
    wave(ax, px1 + 1.3, px2 - 1.3, t, C[1] + 0.3, C[1] + 2.3, TEAL, y=4.5, alpha=a0)
    wave(ax, px2 - 1.3, px1 + 1.3, t, C[2] + 0.9, C[2] + 2.7, AMBER, y=3.65, alpha=a0)
    wave(ax, px2 - 1.3, px1 + 1.3, t, C[3] + 0.1, C[3] + 1.7, AMBER, y=3.65, alpha=a0)
    wave(ax, px1 + 1.3, px2 - 1.3, t, C[3] + 1.4, C[3] + 2.9, TEAL, y=4.5, alpha=a0)
    if C[3] + 1.7 < t < C[4] + 2.0:
        al = A(t, C[3] + 1.7, 0.2) * pa
        pill(ax, 11.4, 5.5, 1.9, 0.55, "STOP", RED, al, 14)
    if C[2] + 0.1 < t < C[2] + 0.9:
        tag(ax, 8.0, 3.7, "...", INK, prog(t, C[2] + 0.1, C[2] + 0.4) * 0.9, 30)
    # the three hard questions
    qs = [("When have you\nfinished?", TEAL), ("How do I answer\nfast?", VIOLET), ("How do I stop\nmid-sentence?", AMBER)]
    for i, (q, col) in enumerate(qs):
        al = A(t, C[5] + 0.1 + 0.55 * i, 0.4) * (1 - prog(t, C[6] - 0.3, C[6] + 0.3))
        if al > 0:
            card(ax, 0.8 + i * 5.1, 2.6, 4.4, 1.8, q, col, size=18, alpha=al)
    # title card at the end
    al = A(t, C[6] + 0.3, 0.6)
    if al > 0:
        tag(ax, 8, 4.35, "How a voice agent works", INK, al, 34)
        tag(ax, 8, 3.25, "the conveyor belt", SIGN, al, 34)
        ax.plot([7.0, 9.0], [2.55, 2.55], color=AMBER, lw=3, alpha=al)


# =============================================================================== 2. the slow way
ROOMS = [(0.4, "Listener", "writes down what you said", TEAL), (5.75, "Thinker", "decides the reply", VIOLET),
         (11.1, "Speaker", "reads it out loud", AMBER)]
RW, RY, RH = 4.5, 2.3, 3.6
RC = [r[0] + RW / 2 for r in ROOMS]


def s02(ax, t, C, dur):
    # rooms and the people in them appear one by one
    for i, (x, name, job, col) in enumerate(ROOMS):
        a = A(t, 0.0 if i == 0 else C[0] + 0.5 + 0.5 * i, 0.5)
        rbox(ax, x, RY, RW, RH, mix(PAPER, col, 0.08), col, lw=2, alpha=a, r=0.25)
        shown = A(t, C[1 + i], 0.4)
        if shown > 0:
            person(ax, RC[i], 4.55, col, 1.0, shown, talking=False)
            tag(ax, RC[i], 3.9, name, col, shown, 20)
            tag(ax, RC[i], 3.48, job, INK, shown * 0.9, 13.5, bold=False)
    # --- the slow way: events on a story clock -------------------------------------
    t_talk0, t_talk1 = C[4] + 0.3, C[4] + 2.8
    t_l0, t_l1 = C[4] + 3.0, C[4] + 4.4
    t_c1a, t_c1b = C[4] + 4.5, C[4] + 6.3
    t_t0, t_t1 = C[5] + 0.0, C[5] + 1.5
    t_c2a, t_c2b = C[5] + 1.6, C[5] + 2.8
    t_s0, t_s1 = C[5] + 2.9, C[5] + 3.9
    run1 = prog(t, C[7] - 0.4, C[7] + 0.2)      # the first story fades out before "cut in"
    # timeline (illustrative)
    X0, S = 1.0, 1.55
    tl_a = A(t, t_talk0 - 0.2, 0.3) * (1 - run1)
    yb = 1.0
    if tl_a > 0:
        tag(ax, X0 - 0.1, yb, "time", MUTED, tl_a, 11, False, "right")
        segs = [(t_talk0, t_talk1, TEAL, "you talk", 3.0), (t_l0, t_l1, TEAL, "", 0.9), (t_t0 + (t_t0 < t_l1) * 0, t_t1, VIOLET, "", 1.2),
                (t_s0, t_s1, AMBER, "", 0.6)]
        x = X0
        widths = [(t_talk1 - t_talk0) * 1.6, 1.3, 1.9, 1.0]
        cols = [TEAL, mix(TEAL_BG, TEAL, 0.6), VIOLET, AMBER]
        times = [(t_talk0, t_talk1), (t_l0, t_l1), (t_t0, t_t1), (t_s0, t_s1)]
        marks = [None, "Listener", "Thinker", "Speaker"]
        starts_x = []
        for k, ((ta, tb), w, col) in enumerate(zip(times, widths, cols)):
            starts_x.append(x)
            f = clamp((t - ta) / max(tb - ta, 1e-6))
            if f > 0:
                rbox(ax, x, yb - 0.2, w * f, 0.4, col, col, lw=0, alpha=tl_a, r=0.05, z=3)
            if f > 0.6 and marks[k]:
                ax.text(x + w / 2, yb - 0.55, marks[k], ha="center", va="center", fontsize=12, color=col, alpha=tl_a, family=SANS)
            x += w
        ax.text(X0 + widths[0] / 2, yb - 0.55, "you talk", ha="center", va="center", fontsize=12, color=TEAL, alpha=tl_a * (t > t_talk0 + 1), family=SANS)
        if t > C[6] + 0.2:
            sil = A(t, C[6] + 0.2, 0.5) * tl_a
            xa, xb = X0 + widths[0], x
            ax.plot([xa, xa, xb, xb], [1.55, 1.7, 1.7, 1.55], color=RED, lw=2.5, alpha=sil)
            tag(ax, (xa + xb) / 2, 1.95, "silence: 2 to 3 seconds", RED, sil, 15)
            tag(ax, xb + 0.3, 1.0, "illustrative", MUTED, sil, 10.5, False, "left")
    # the crate (the whole sentence in one box) and the worker who carries it
    if t > t_talk1 and run1 < 1:
        cx = RC[0] + 0.0
        if t < t_c1a:
            cx = RC[0]
        elif t < t_c1b:
            cx = lerp(RC[0], RC[1], prog(t, t_c1a, t_c1b))
        elif t < t_c2a:
            cx = RC[1]
        else:
            cx = lerp(RC[1], RC[2], prog(t, t_c2a, t_c2b))
        lab = "sentence" if t < t_t1 else "reply"
        if (t_c1a < t < t_c1b) or (t_c2a < t < t_c2b):
            person(ax, cx - 1.0, 2.42, INK, 0.5, A(t, t_c1a, 0.2) * (1 - run1))
        al = (A(t, t_talk1, 0.4)) * (1 - run1)
        crate(ax, cx, 2.8, 1.3, 0.8, TEAL if lab == "sentence" else VIOLET, "", al)
        ax.text(cx, 2.8, lab, ha="center", va="center", fontsize=12, color=INK, fontweight="bold", alpha=al, zorder=7, family=SANS)
    # waiting messages in rooms that have nothing to do yet
    for i, (tw0, tw1) in ((1, (C[4] + 0.2, t_c1b)), (2, (C[4] + 0.2, t_c2b))):
        if tw0 < t < tw1 and run1 < 1:
            tag(ax, RC[i], 2.8, "waiting for the whole box...", MUTED, A(t, tw0, 0.5) * (1 - run1), 12, False)
    # work indicators: three dots when a room is working
    for i, (ta, tb) in enumerate([(t_l0, t_l1), (t_t0, t_t1), (t_s0, t_s1)]):
        if ta < t < tb and run1 < 1:
            for d in range(3):
                ax.add_patch(Circle((RC[i] + 1.4 + d * 0.22, 4.95), 0.07, fc=ROOMS[i][3], ec="none", alpha=0.4 + 0.6 * (int((t - ta) * 4) % 3 == d), zorder=6))
    if t_s1 < t < C[7] - 0.4:
        sp = A(t, t_s1, 0.3)
        pill(ax, RC[2], 6.25, 2.6, 0.5, "first sound!", AMBER, sp, 13)
    # --- cutting in ---------------------------------------------------------------
    if t > C[7]:
        a = A(t, C[7] + 0.1, 0.4)
        # a second box already on its way between room 1 and room 2
        f = prog(t, C[7] + 0.1, C[7] + 6.0)
        cx = lerp(RC[0] + 0.8, RC[1] - 0.6, f)
        crate(ax, cx, 2.8, 1.3, 0.8, TEAL, "", a)
        ax.text(cx, 2.8, "sentence", ha="center", va="center", fontsize=12, color=INK, fontweight="bold", alpha=a, zorder=7, family=SANS)
        bub = A(t, C[7] + 1.0, 0.3)
        if bub > 0:
            card(ax, 0.6, 6.0, 2.0, 0.6, "wait!", TEAL, size=15, alpha=bub)
        no = A(t, C[7] + 3.3, 0.4)
        if no > 0:
            pill(ax, 8.0, 1.5, 5.6, 0.7, "Nobody can stop the box", RED, no, 16)
            cross(ax, cx, 2.8, RED, 0.42, no, 6)


# =============================================================================== 3. the conveyor belt
SLICE_PERIOD = 0.30
WORDS = ["Where", "is", "my", "order", "1042", "please"]
REPLY = ["Your", "order", "shipped", "Monday", "arrives", "Friday"]


def s03_chips(C):
    """All chips of the scene, built from the cue times (so they stay in step with the voice)."""
    t_on = {"ear": C[2] + 0.9, "listener": C[2] + 3.3, "judge": C[3] + 0.4, "thinker": C[3] + 4.4, "speaker": C[4] + 0.6,
            "mouth": C[4] + 2.9}
    chips = []
    # voice slices from the Ear; consumed by the Listener once the Listener exists
    k = 0
    ts = C[1] + 0.6
    end = C[6] + 6.0
    while ts < end:
        reach = ts + (SX["listener"] - 0.3) / BELT_SPEED
        stop = 3.0 if reach > t_on["listener"] else 15.8
        chips.append(Chip(wp=[(ts, 0.3), (ts + (stop - 0.3) / BELT_SPEED, stop)]))
        ts += SLICE_PERIOD
    # words out of the Listener
    w0 = C[5] + 0.8
    i = 0
    while w0 + i * 1.0 < C[6] + 6.0:
        ts = w0 + i * 1.0
        chips.append(Chip(label=WORDS[i % len(WORDS)], wp=[(ts, 4.6), (ts + (8.4 - 4.6) / BELT_SPEED, 8.4)], size=11.5))
        i += 1
    # reply words out of the Thinker
    r0 = C[6] + 3.4
    i = 0
    while r0 + i * 0.85 < C[8] + 3.0:
        ts = r0 + i * 0.85
        chips.append(Chip(label=REPLY[i % len(REPLY)], wp=[(ts, 9.9), (ts + (11.0 - 9.9) / BELT_SPEED, 11.0)], size=11.5))
        i += 1
    # sound out of the Speaker
    s0 = C[6] + 4.4
    i = 0
    while s0 + i * SLICE_PERIOD < C[8] + 3.0:
        ts = s0 + i * SLICE_PERIOD
        chips.append(Chip(wp=[(ts, 12.4), (ts + (15.7 - 12.4) / BELT_SPEED, 15.7)]))
        i += 1
    return chips, t_on


_CACHE = {}


def s03(ax, t, C, dur):
    key = tuple(C)
    if key not in _CACHE:
        _CACHE[key] = s03_chips(C)
    chips, t_on = _CACHE[key]
    race = prog(t, C[7] + 0.2, C[7] + 0.7) * (1 - prog(t, C[8] - 0.3, C[8] + 0.3))   # comparison panel
    belt_a = 1 - 0.8 * race
    draw_belt(ax, t, alpha=1 - race)
    # the big box that gets cut into slices
    if t < C[1] + 2.2:
        a = A(t, 0.1, 0.4) * (1 - prog(t, C[1] - 0.2, C[1] + 1.0))
        if a > 0:
            crate(ax, 8.0, BELT_Y + 0.85, 3.4, 1.3, TEAL, "", a)
            tag(ax, 8.0, BELT_Y + 0.85, "your whole sentence", INK, a, 13)
        if t > C[1] + 0.2:
            ab = A(t, C[1] + 1.6, 0.4)
            ax.annotate("", xy=(1.5, BELT_Y + 0.55), xytext=(1.5, BELT_Y + 1.7), arrowprops=dict(arrowstyle="-|>", color=INK, lw=2, alpha=ab))
    # stations appear when they are introduced
    gl = {}
    shown = {}
    for key_ in STATIONS:
        shown[key_] = A(t, t_on[key_], 0.5)
    allchips = chips
    for key_ in STATIONS:
        if shown[key_] > 0:
            g = glow_at(allchips, t, SX[key_])
            draw_station(ax, key_, g, shown[key_] * (1 - race))
            gl[key_] = g
    nb = A(t, t_on["mouth"] + 2.0, 0.5)
    if nb > 0:
        draw_notebook(ax, 0.5 + 0.5 * math.sin(t * 3) if t > C[6] else 0.0, nb * (1 - race))
    draw_chips(ax, allchips, t * 1.0) if race < 0.99 else None
    # "20 ms" callout on the first slices
    c20 = A(t, C[1] + 2.2, 0.4) * (1 - prog(t, C[2] - 0.2, C[2] + 0.4))
    if c20 > 0:
        ax.plot([1.0, 2.2], [BELT_Y - 0.55, BELT_Y - 0.55], color=INK, lw=2, alpha=c20)
        tag(ax, 1.6, BELT_Y - 0.9, "one slice = 20 ms", INK, c20, 13)
    # what each station does, as small tags below the belt
    for key_, off, txt in (("listener", 0.5, "slices in  >  words out"), ("thinker", 2.4, "words in  >  reply out"), ("speaker", 4.3, "reply in  >  sound out")):
        al = A(t, C[5] + off, 0.4) * (1 - prog(t, C[6] + 2.0, C[6] + 3.0)) * (1 - race)
        if al > 0 and key_ != "thinker":
            tag(ax, SX[key_], BELT_Y - 0.85, txt, SIGN, al, 11.5)
        elif al > 0:
            tag(ax, SX[key_] - 0.3, BELT_Y - 0.62, txt, SIGN, al, 11.5)
    # "still talking / still writing" markers
    if C[6] + 1.4 < t < C[7]:
        al = A(t, C[6] + 1.4, 0.4)
        pill(ax, 4.1, 5.75, 3.3, 0.55, "you: still talking", TEAL, al, 12.5)
    if C[6] + 3.9 < t < C[7]:
        al = A(t, C[6] + 3.9, 0.4)
        pill(ax, 9.3, 5.75, 3.3, 0.55, "Thinker: still writing", VIOLET, al, 12.5)
    if C[6] + 5.0 < t < C[7]:
        al = A(t, C[6] + 5.0, 0.4)
        pill(ax, 13.2, 5.75, 3.5, 0.55, "bot: already speaking", AMBER, al, 12.5)
    # the race: slow way vs belt (illustrative)
    if race > 0.01:
        tr = t - (C[7] + 0.6)
        S = 3.6
        X0 = 3.3
        tag(ax, 8, 6.05, "Time until you hear the first sound", INK, race, 15)
        for y, lab, col, T in ((4.6, "Slow way", RED, 2.5), (3.0, "Conveyor belt", TEAL, 0.6)):
            tag(ax, X0 - 0.2, y, lab, col, race, 15, True, "right")
            rbox(ax, X0, y - 0.28, 2.5 * S, 0.56, "#17171C", GRID, lw=1.2, alpha=race, r=0.1, z=2)
            f = clamp(tr / T) if tr > 0 else 0
            if f > 0:
                rbox(ax, X0, y - 0.28, T * S * f, 0.56, col, col, lw=0, alpha=race, r=0.1, z=3)
            if tr >= T:
                tag(ax, X0 + T * S + 0.25, y, f"first sound: ~{T:g} s", col, race * A(t, C[7] + 0.6 + T, 0.3), 15, True, "left")
        tag(ax, 8, 1.7, "(illustrative numbers)", MUTED, race, 12, False)
    # naming
    pk = A(t, C[8] + 1.2, 0.4) * (1 - race)
    if pk > 0:
        tag(ax, 0.5, 0.95, "tiny pieces = packets", INK, pk, 14, True, "left")
        tag(ax, 0.5, 0.55, "(Pipecat calls them frames)", SIGN, pk, 12, False, "left")
        ax.annotate("", xy=(1.7, BELT_Y - 0.35), xytext=(1.7, 1.2), arrowprops=dict(arrowstyle="-|>", color=INK, lw=1.8, alpha=pk))
    pp = A(t, C[8] + 3.6, 0.4) * (1 - race)
    if pp > 0:
        ax.plot([0.3, 0.3, 15.7, 15.7], [6.0, 6.2, 6.2, 6.0], color=SIGN, lw=2.5, alpha=pp)
        tag(ax, 8, 6.5, "the belt = a pipeline", SIGN, pp, 16)
    for i, key_ in enumerate(STATIONS):
        al = A(t, C[8] + 5.4 + 0.3 * i, 0.4) * (1 - race)
        if al > 0:
            tag(ax, SX[key_], STN_Y + STN_H + 0.3, "processor", MUTED, al, 11.5, False)
    st = A(t, C[9] + 0.2, 0.5)
    if st > 0:
        tag(ax, 12.6, 1.5, "= streaming", INK, st, 30)
        tag(ax, 12.6, 0.95, "small pieces, sent as they happen", MUTED, st, 12.5, False)



def stations(ax, chips, t, keys=None, alpha=1.0, dim=(), flash=None, sub=True):
    """Draw stations; each pulses when a chip is passing under it."""
    for k in keys or STATIONS:
        a = alpha[k] if isinstance(alpha, dict) else alpha
        if a <= 0:
            continue
        fl = flash.get(k, 0.0) if flash else 0.0
        draw_station(ax, k, glow_at(chips, t, SX[k]), a, sub=sub, dim=k in dim, flash=fl)


def mk(kind, label, x, y, a=1.0, scale=1.0):
    return {"x": x, "y": y, "alpha": a, "kind": kind, "label": label, "scale": scale}


# =============================================================================== 4. three kinds of items
def s04(ax, t, C, dur):
    draw_belt(ax, t)
    words = ["Hello", "how", "can", "I", "help", "you", "today"]
    signs = [(C[2] + 0.6, "START"), (C[2] + 3.4, "END"), (C[2] + 6.0, "STOP")]
    chips = []
    k, ts = 0, 0.2
    while ts < dur:
        if all(abs(ts - s_[0]) > 0.5 for s_ in signs):
            chips.append(Chip(label=words[k % len(words)], wp=[(ts, 0.3), (ts + 15.5 / BELT_SPEED, 15.8)], size=13.5))
            k += 1
        ts += 0.7
    for ts_, lab in signs:
        chips.append(Chip(kind="sign", label=lab, wp=[(ts_, 0.3), (ts_ + 15.5 / BELT_SPEED, 15.8)], size=13.5))
    for ts_, lab in ((C[3] + 0.7, "caller talking!"), (C[3] + 3.6, "STOP!")):
        chips.append(Chip(kind="alarm", label=lab, y=BELT_Y + 0.75, wp=[(ts_, 0.3), (ts_ + 14.7 / 8.0, 15.0)], size=12))
    draw_chips(ax, chips, t)
    cards = [(0.35, "Parcels", PARCEL, ["a slice of your voice", "a word", "a piece of the reply"], "data frames", C[1] + 0.2),
             (5.5, "Signs", SIGN, ["reply starts here", "reply ends here", "finish and stop"], "control frames", C[2] + 0.2),
             (10.65, "Alarms", ALARM, ["urgent!", "the caller started talking", "skips the queue"], "system frames", C[3] + 0.2)]
    for x, name, col, lines, pc, t0 in cards:
        a = A(t, t0, 0.5)
        if a <= 0:
            continue
        rbox(ax, x, 4.1, 4.9, 2.4, mix(PAPER, col, 0.13), col, lw=2.2, alpha=a, r=0.22)
        tag(ax, x + 2.45, 6.05, name, col, a, 23)
        for j, ln in enumerate(lines):
            tag(ax, x + 2.45, 5.5 - j * 0.38, ln, INK, a * 0.95, 14, False)
        tag(ax, x + 2.45, 4.3, "in Pipecat: " + pc, col, a * A(t, C[4] + 0.2 + 0.6 * cards.index((x, name, col, lines, pc, t0)), 0.4), 12.5, False)


# =============================================================================== 5. you cut the bot off
def s05(ax, t, C, dur):
    ta0, V = C[2] + 2.4, 6.0                      # alarm leaves the Ear at ta0 and travels at V units/s
    passat = lambda x: ta0 + (x - SX["ear"]) / V
    chips = []
    # the bot's reply: words on the belt toward the Mouth (swept when the alarm reaches them)
    words = ["Your", "order", "1042", "shipped", "Monday", "arrives", "Friday", "free", "delivery"]
    def maybe_fall(ts, x0, x1):
        end = ts + (x1 - x0) / BELT_SPEED
        th = (SX["ear"] - V * ta0 - x0 + BELT_SPEED * ts) / (BELT_SPEED - V)
        return th if ts < th < end and th > ta0 else None
    ts, k = -3.0, 0
    while ts < passat(9.9):
        chips.append(Chip(label=words[k % len(words)], wp=[(ts, 9.9), (ts + 5.8 / BELT_SPEED, 15.7)], fall=maybe_fall(ts, 9.9, 15.7)))
        ts += 0.8; k += 1
    ts = -3.0
    while ts < passat(12.4):
        chips.append(Chip(wp=[(ts, 12.4), (ts + 3.3 / BELT_SPEED, 15.7)], fall=maybe_fall(ts, 12.4, 15.7)))
        ts += 0.3
    # trays: parcels waiting inside each station (they get swept too)
    for key_ in ("listener", "judge", "thinker", "speaker", "mouth"):
        th = passat(SX[key_])
        for j, dx in enumerate((-0.5, 0.0, 0.5)):
            if key_ in ("listener", "judge") and th < ta0:
                continue
            chips.append(Chip(scale=0.62, y=STN_Y + STN_H + 0.35, wp=[(0.3, SX[key_] + dx), (99, SX[key_] + dx)], stay=True,
                              fall=th + 0.05 * j, fall_to=2.2))
    # your voice: slices from the Ear, then words from the Listener
    ts = C[1] + 0.6
    while ts < C[4] + 6.0:
        chips.append(Chip(wp=[(ts, 0.3), (ts + 2.7 / BELT_SPEED, 3.0)]))
        ts += 0.3
    ws = ["wait,", "that's", "the", "wrong", "order!"]
    ts, k = passat(4.6) + 0.5, 0
    while k < 5:
        chips.append(Chip(label=ws[k], wp=[(ts, 4.6), (ts + 3.8 / BELT_SPEED, 8.4)]))
        ts += 0.9; k += 1
    # the alarm
    chips.append(Chip(kind="alarm", label="interruption", y=BELT_Y + 0.0, wp=[(ta0, SX["ear"]), (ta0 + 13.2 / V, 14.7)], size=12))
    # --- draw
    draw_belt(ax, t)
    flash = {k_: clamp(1 - abs(t - passat(SX[k_]) - 0.1) / 0.5) for k_ in STATIONS}
    stations(ax, chips, t, flash=flash)
    draw_chips(ax, chips, t)
    # you
    ap = A(t, C[1] + 0.1, 0.4) * (1 - prog(t, C[3] + 1.0, C[3] + 1.6))
    if ap > 0:
        person(ax, 1.5, 5.45, TEAL, 0.55, ap, talking=t < C[1] + 3.0, t=t)
        card(ax, 2.5, 5.8, 5.4, 0.7, "\"Wait, that's the wrong order!\"", TEAL, size=14, alpha=ap)
    # bot state
    quiet = t > passat(SX["mouth"]) + 0.15
    pa = A(t, 0.3, 0.4) * (1 - prog(t, C[5] - 0.4, C[5]))
    if pa > 0:
        if not quiet:
            pill(ax, 13.0, 6.2, 3.4, 0.55, "BOT: speaking", AMBER, pa, 13)
        else:
            pill(ax, 13.0, 6.2, 4.4, 0.55, "BOT: quiet, listening", TEAL, pa, 13)
    # why it works
    a5 = A(t, C[5] + 0.3, 0.5) * (1 - prog(t, C[6] - 0.3, C[6] + 0.1))
    a6 = A(t, C[6] + 0.3, 0.5)
    if a5 > 0:
        for i in range(11):
            x = 2.0 + i * 1.18
            draw_chip(ax, mk("parcel", "", x, 6.1, a5), 11)
            if i < 10:
                ax.plot([x + 0.59] * 2, [5.65, 6.55], color=SIGN, lw=2, ls=(0, (3, 2)), alpha=a5)
        tag(ax, 8, 5.3, "a place to cut, between any two pieces", SIGN, a5, 14)
    if a6 > 0:
        crate(ax, 8.0, 6.0, 4.2, 1.0, TEAL, "", a6)
        tag(ax, 8.0, 6.0, "one big box", INK, a6, 15)
        tag(ax, 8, 5.2, "no place to cut", RED, a6, 15)


# =============================================================================== 6. finished, or just breathing?
PH = [(0.8, 6.0, "Can I get a turkey sandwich"), (7.3, 10.9, "with Swiss cheese"), (12.2, 15.2, "and mustard?")]


def in_voice(x):
    return any(a <= x <= b for a, b, _ in PH)


def s06(ax, t, C, dur):
    YW = 5.5
    # question
    q = A(t, 0.2, 0.5) * (1 - prog(t, C[1] - 0.3, C[1] + 0.2))
    if q > 0:
        tag(ax, 8, 4.6, "Done?   Or just breathing?", INK, q, 32)
    # the waveform of the sentence, drawn as it is spoken
    rev = [(C[1] + 0.0, C[1] + 1.8), (C[1] + 2.3, C[1] + 3.3), (C[1] + 3.6, C[1] + 4.7)]
    for (x0, x1, words), (ta, tb) in zip(PH, rev):
        f = clamp((t - ta) / (tb - ta))
        n = int((x1 - x0) / 0.22)
        for i in range(n):
            if i / n < f:
                h = 0.14 + 0.5 * abs(math.sin(i * 0.9 + x0) * math.cos(i * 0.37))
                ax.add_patch(FancyBboxPatch((x0 + i * 0.22, YW - h / 2), 0.13, h, boxstyle="round,pad=0,rounding_size=0.06", fc=TEAL, ec="none", zorder=3))
        if f > 0:
            tag(ax, (x0 + x1) / 2, YW - 0.85, words, INK, min(1, f * 3), 14, False)
    # silence timer cases
    c2 = A(t, C[2] + 0.5, 0.4) * (1 - prog(t, C[3] - 0.3, C[3] + 0.2))
    if c2 > 0:
        ax.plot([6.65, 6.65], [YW - 1.2, 3.4], color=RED, lw=2, ls=(0, (3, 3)), alpha=c2)
        pill(ax, 6.65, 3.0, 4.6, 0.7, "jumps in at the first breath", RED, c2, 13)
        tag(ax, 6.65, 2.35, "too eager", RED, c2, 16)
    c2b = A(t, C[2] + 3.6, 0.4) * (1 - prog(t, C[3] - 0.3, C[3] + 0.2))
    if c2b > 0:
        ax.plot([15.2, 15.2], [YW - 1.2, 3.4], color=AMBER, lw=2, ls=(0, (3, 3)), alpha=c2b)
        pill(ax, 12.6, 3.0, 4.6, 0.7, "waits... and waits...", AMBER, c2b, 13)
        tag(ax, 12.6, 2.35, "too slow", AMBER, c2b, 16)
    # VAD: a tiny detector, ~30 checks per second
    SY = 3.9
    vad = A(t, C[3] + 0.3, 0.4) * (1 - 0.6 * prog(t, C[4] - 0.2, C[4] + 0.4))
    if vad > 0:
        cur = 0.8 + 14.4 * clamp((t - (C[3] + 1.0)) / 4.8)
        n = 120
        for i in range(n):
            x = 0.8 + i * 0.12
            if x <= cur:
                on = in_voice(x)
                rbox(ax, x, SY - 0.17, 0.1, 0.34, TEAL if on else "#202028", TEAL if on else GRID, lw=0.6, alpha=vad, r=0.03, z=3)
        if cur < 15.2:
            ax.plot([cur, cur], [SY - 0.4, SY + 0.4], color=INK, lw=2, alpha=vad)
        if t < C[4]:
            pill(ax, 2.2, 3.15, 2.6, 0.55, "VAD", TEAL, vad, 14)
            tag(ax, 3.7, 3.15, "voice?  yes / no,  about 30 times a second", INK, vad, 13, False, "left")
    # Smart Turn: how does it end?
    cards = [(0.5, "after \"sandwich\"", [0.35, 0.4, 0.5, 0.62, 0.6], "tone hangs: not done", AMBER, C[4] + 0.3),
             (5.6, "after \"cheese\"", [0.3, 0.45, 0.6, 0.78, 0.9], "tone rises: not done", AMBER, C[4] + 3.3),
             (10.7, "after \"mustard\"", [0.85, 0.72, 0.55, 0.35, 0.15], "tone falls, sentence complete: done!", VIOLET, C[4] + 6.6)]
    if t > C[4]:
        a = A(t, C[4], 0.4)
        pill(ax, 8, 3.1, 5.6, 0.55, "Turn judge  (Smart Turn)", TEAL, a * (1 - prog(t, C[5] - 0.2, C[5] + 0.3)), 14)
    for i, (x, hd, pts, verdict, col, t0) in enumerate(cards):
        a = A(t, t0, 0.5)
        if t > C[5]:
            a *= 1 - 0.8 * (i < 2) * prog(t, C[5], C[5] + 0.5)
        if a <= 0:
            continue
        rbox(ax, x, 0.4, 4.8, 2.3, mix(PAPER, col, 0.1), col, lw=2, alpha=a, r=0.2)
        tag(ax, x + 2.4, 2.4, hd, MUTED, a, 13, False)
        pitch(ax, x + 0.5, 1.05, 3.8, 1.0, pts, col, a, 4)
        tag(ax, x + 2.4, 0.68, verdict, col, a, 12.5)
        if i == 2:
            check(ax, x + 4.25, 2.35, VIOLET, 0.2, a, 4)
    th = A(t, C[5] + 0.2, 0.5)
    if th > 0:
        ax.annotate("", xy=(13.1, 3.05), xytext=(13.1, 2.75), arrowprops=dict(arrowstyle="-|>", color=VIOLET, lw=2.5, alpha=th))
        pill(ax, 13.1, 3.4, 3.4, 0.6, "Thinker starts", VIOLET, th, 15)


# =============================================================================== 7. "mm-hm"
def s07(ax, t, C, dur):
    lanes = 1 - prog(t, C[3] - 0.4, C[3] + 0.1)
    xb = lambda tt: 2.2 + 0.95 * (tt - 0.3)
    t_stop = C[2] + 2.9
    if lanes > 0:
        tag(ax, 0.6, 5.6, "Bot", AMBER, lanes, 18, True, "left")
        tag(ax, 0.6, 4.5, "You", TEAL, lanes, 18, True, "left")
        for y in (5.6, 4.5):
            ax.plot([2.2, 15.4], [y, y], color=GRID, lw=1, zorder=0, alpha=lanes)
        end = xb(min(t, t_stop))
        if t > 0.3:
            rbox(ax, 2.2, 5.35, end - 2.2, 0.5, AMBER, AMBER, lw=0, alpha=lanes, r=0.12, z=3)
            if t < t_stop:
                tag(ax, 2.5, 5.6, "bot speaking", INK_ON, lanes, 12, True, "left")
        tm = 2.7
        if t > tm:
            rbox(ax, xb(tm), 4.28, 1.1, 0.44, TEAL, TEAL, lw=0, alpha=lanes, r=0.1, z=3)
            tag(ax, xb(tm) + 0.55, 4.5, "mm-hm", INK_ON, lanes, 12)
            kp = A(t, C[1] + 0.2, 0.4)
            tag(ax, xb(tm) + 0.55, 3.8, "just listening: bot keeps talking", TEAL, kp * lanes, 13)
        if t > t_stop:
            rbox(ax, xb(t_stop) + 0.1, 4.28, 2.9, 0.44, TEAL, TEAL, lw=0, alpha=lanes, r=0.1, z=3)
            tag(ax, xb(t_stop) + 1.55, 4.5, "wait, that's wrong", INK_ON, lanes, 12)
            pill(ax, xb(t_stop) - 0.4, 6.35, 1.8, 0.5, "STOP", RED, A(t, t_stop, 0.2) * lanes, 13)
        for i, (y, left, mid, right, col, t0) in enumerate([(2.5, "\"mm-hm\"", "1 word", "not enough: keep talking", MUTED, C[2] + 0.4),
                                                           (1.1, "\"wait, that's wrong\"", "3 words", "interrupts: bot stops", VIOLET, C[2] + 2.2)]):
            a = A(t, t0, 0.4) * lanes
            if a > 0:
                rbox(ax, 0.6, y - 0.5, 14.8, 1.0, mix(PAPER, col, 0.1), col, lw=1.8, alpha=a, r=0.2)
                tag(ax, 0.9, y, left, TEAL, a, 15, True, "left")
                tag(ax, 6.4, y, mid, INK, a, 16, True, "center")
                tag(ax, 8.0, y, ">", INK, a, 16)
                tag(ax, 8.6, y, right, col, a, 15, True, "left")
        if t > C[2] + 0.2:
            tag(ax, 8, 3.35, "the rule: a couple of words to count", SIGN, A(t, C[2] + 0.2, 0.4) * lanes, 14)
    # looking something up: interruptions are off for a moment
    a = A(t, C[3] + 0.2, 0.5)
    if a > 0:
        done = t > C[3] + 5.2
        card(ax, 5.8, 3.5, 7.6, 1.6, "", VIOLET, alpha=a)
        tag(ax, 9.6, 4.65, "Bot: looking up order 1042...", VIOLET, a, 16)
        f = clamp((t - (C[3] + 0.5)) / 4.7)
        rbox(ax, 6.2, 3.75, 6.8, 0.3, "#17171C", GRID, lw=1, alpha=a, r=0.1, z=3)
        if f > 0:
            rbox(ax, 6.2, 3.75, 6.8 * f, 0.3, VIOLET, VIOLET, lw=0, alpha=a, r=0.1, z=4)
        lock(ax, 2.8, 4.3, VIOLET if done else RED, 2.0, a, opened=done)
        tag(ax, 2.8, 3.2, "interruptions back on" if done else "interruptions off", VIOLET if done else RED, a, 14)
        for ts_ in (C[3] + 1.5, C[3] + 3.3):
            if t > ts_:
                x = 0.4 + 3.2 * (t - ts_)
                if x < 2.2:
                    draw_chip(ax, mk("parcel", "hey!", x, 5.5, a), 12)
                elif t < ts_ + 1.6:
                    draw_chip(ax, mk("parcel", "hey!", 2.2, 5.5 - 6 * (t - ts_ - 1.2) ** 2 if t > ts_ + 1.2 else 5.5, a * (1 - prog(t, ts_ + 1.2, ts_ + 1.6))), 12)
        tag(ax, 9.6, 2.5, "your voice is ignored for a moment, so the action isn't cancelled", INK, a * 0.9, 13, False)


# =============================================================================== 8. "Hey Siri"
def s08(ax, t, C, dur):
    GX = 5.4
    tw = C[1] + 7.4                                     # "Hey Siri" arrives at the gate
    t_open = tw - 0.1
    mute_t = C[3] + 0.4
    chips = []
    amb = ["traffic", "lunch?", "okay", "so", "anyway", "ha", "right"]
    ts, k = 0.9, 0
    while ts < C[1] + 5.0:
        chips.append(Chip(label=amb[k % 7], wp=[(ts, 0.3), (ts + (GX - 0.5 - 0.3) / BELT_SPEED, GX - 0.5)], fall=ts + (GX - 0.5 - 0.3) / BELT_SPEED, fall_to=1.2))
        ts += 1.0; k += 1
    for j, w in enumerate(("Hey", "Siri")):
        a0 = tw - 4.7 / BELT_SPEED + 0.4 * j
        chips.append(Chip(label=w, kind="sign", wp=[(a0, 0.3), (a0 + (8.4 - 0.3) / BELT_SPEED, 8.4)]))
    for j, w in enumerate(("what's", "the", "weather")):
        a0 = tw + 0.9 + 0.8 * j - 4.7 / BELT_SPEED
        chips.append(Chip(label=w, wp=[(a0, 0.3), (a0 + (8.4 - 0.3) / BELT_SPEED, 8.4)]))
    ts = C[2] + 0.2
    while ts < mute_t:
        chips.append(Chip(wp=[(ts, 0.3), (ts + 2.7 / BELT_SPEED, 3.0)]))
        ts += 0.9
    draw_belt(ax, t)
    opened = prog(t, t_open, t_open + 0.35)
    dim = {k_: 1.0 - 0.65 * (1 - opened) for k_ in ("judge", "thinker", "speaker", "mouth")}
    al = {k_: dim.get(k_, 1.0) for k_ in STATIONS}
    stations(ax, chips, t, alpha=al)
    draw_chips(ax, chips, t)
    ga = A(t, C[1] + 0.1, 0.5)
    if ga > 0:
        base = BELT_Y - 0.3 + 1.25 * opened
        rbox(ax, GX - 0.1, base, 0.2, 1.3, SIGN, SIGN, lw=0, alpha=ga, r=0.04, z=4)
        tag(ax, GX, BELT_Y - 0.8, "wake gate", SIGN, ga, 14)
        tag(ax, GX, BELT_Y - 1.2, "open" if opened > 0.5 else "closed", SIGN if opened > 0.5 else RED, ga, 12, False)
    # the smart speaker
    sa = A(t, 0.2, 0.5) * (1 - prog(t, C[3] - 0.3, C[3] + 0.2))
    if sa > 0:
        for r in (0.9, 1.3):
            rr = r + 0.2 * math.sin(t * 2 + r)
            ax.add_patch(Arc((14.7, 5.95), rr * 1.4, rr * 1.4, theta1=20, theta2=160, ec=TEAL, lw=1.6, alpha=0.4 * sa))
        rbox(ax, 14.2, 5.5, 1.0, 0.9, "#2B2B34", INK, lw=2, alpha=sa, r=0.2, z=4)
        ax.add_patch(Circle((14.7, 6.1), 0.08, fc=TEAL, ec="none", alpha=sa, zorder=5))
        tag(ax, 13.4, 5.95, "smart speaker", MUTED, sa, 12, False, "right")
    if t > mute_t - 0.3:
        ma = A(t, mute_t - 0.3, 0.4)
        mic(ax, 1.5, 5.7, TEAL, 1.3, ma, slash=True)
        pill(ax, 3.7, 5.85, 1.8, 0.5, "MUTE", RED, ma, 13)
        tag(ax, 8, 6.3, "muted: nothing goes on the belt", RED, ma, 15)


# =============================================================================== 9. looking something up
def s09(ax, t, C, dur):
    chips = []
    ws = ["Where", "is", "my", "order", "1042"]
    for k, w in enumerate(ws):
        a0 = C[0] + 0.6 + 0.55 * k
        chips.append(Chip(label=w, wp=[(a0, 4.6), (a0 + 3.8 / BELT_SPEED, 8.4)]))
    # "One moment."
    a0 = C[2] + 0.5
    chips.append(Chip(label="One moment.", wp=[(a0, 9.9), (a0 + 1.1 / BELT_SPEED, 11.0)]))
    for j in range(7):
        b0 = a0 + 0.9 + 0.3 * j
        chips.append(Chip(wp=[(b0, 12.4), (b0 + 3.3 / BELT_SPEED, 15.7)]))
    # the final answer
    for k, w in enumerate(("Shipped,", "arriving", "Friday")):
        b0 = C[3] + 1.5 + 0.8 * k
        chips.append(Chip(label=w, wp=[(b0, 9.9), (b0 + 1.1 / BELT_SPEED, 11.0)]))
    for j in range(9):
        b0 = C[3] + 2.5 + 0.3 * j
        chips.append(Chip(wp=[(b0, 12.4), (b0 + 3.3 / BELT_SPEED, 15.7)]))
    draw_belt(ax, t)
    stations(ax, chips, t)
    draw_chips(ax, chips, t)
    qa = A(t, 0.1, 0.5) * (1 - prog(t, C[2], C[2] + 0.5))
    if qa > 0:
        person(ax, 1.0, 5.55, TEAL, 0.5, qa, talking=t < 3.0, t=t)
        card(ax, 1.9, 5.7, 5.6, 0.75, "\"Where is my order 1042?\"", TEAL, size=14, alpha=qa)
    # database the Thinker cannot see
    da = A(t, C[1] + 0.6, 0.5)
    if da > 0:
        database(ax, 14.0, 6.05, VIOLET, 1.3, 0.8, da)
        tag(ax, 14.0, 5.35, "store database", MUTED, da, 12, False)
        if t < C[1] + 4.0:
            ax.plot([10.5, 13.3], [5.2, 5.9], color=RED, lw=2, ls=(0, (3, 3)), alpha=da)
            lock(ax, 11.9, 5.55, RED, 0.9, da)
            tag(ax, 11.9, 6.5, "can't see it", RED, da, 12)
    ta = A(t, C[1] + 3.0, 0.5)
    if ta > 0:
        rbox(ax, 7.9, 5.75, 2.8, 0.8, VIOLET_BG, VIOLET, lw=2.2, alpha=ta, r=0.18, z=3)
        tag(ax, 9.3, 6.15, "Tool", VIOLET, ta, 16)
        ax.annotate("", xy=(12.6, 6.1), xytext=(10.7, 6.1), arrowprops=dict(arrowstyle="<|-|>", color=VIOLET, lw=2, alpha=ta))
        # a chip going down to the tool and back up
        f = prog(t, C[1] + 3.9, C[1] + 4.7)
        if 0 < f < 1:
            draw_chip(ax, mk("parcel", "order 1042?", 9.3, lerp(5.2, 5.6, f), 1.0, 0.85), 11)
        up = prog(t, C[3] + 0.2, C[3] + 1.0)
        if 0 < up < 1:
            draw_chip(ax, mk("parcel", "shipped, Friday", 9.3, lerp(5.6, 5.2, up), 1.0, 0.85), 11)
        if C[1] + 4.7 < t < C[3] + 0.2:
            tag(ax, 9.3, 5.4, "working...", MUTED, 1.0, 11, False)
    if C[2] + 0.4 < t < C[3]:
        tag(ax, 13.6, 2.0, "the line is not silent", AMBER, A(t, C[2] + 0.4, 0.4), 14)


# =============================================================================== 10. different doors, same belt
def s10(ax, t, C, dur):
    BX0, BX1 = 4.5, 11.5
    draw_belt(ax, t, BX0, BX1)
    chips = []
    ts = 0.2
    while ts < dur:
        chips.append(Chip(wp=[(ts, BX0 + 0.1), (ts + (BX1 - BX0 - 0.2) / BELT_SPEED, BX1 - 0.1)]))
        ts += 0.5
    minis = [(5.5, "Listener", TEAL, TEAL_BG), (8.0, "Thinker", VIOLET, VIOLET_BG), (10.5, "Speaker", AMBER, AMBER_BG)]
    for cx, name, col, bg in minis:
        g = glow_at(chips, t, cx, 1.1)
        rbox(ax, cx - 0.95, STN_Y, 1.9, STN_H, mix(bg, col, 0.28 * g), col, lw=2 + 1.5 * g, r=0.18, z=2)
        tag(ax, cx, STN_Y + STN_H / 2, name, col, 1.0, 14)
        ax.plot([cx, cx], [STN_Y, BELT_Y + 0.3], color=col, lw=2, alpha=0.5, zorder=1.4)
    draw_chips(ax, chips, t)
    tag(ax, 8.0, 1.5, "the same belt", INK, 1.0, 17)
    names = [("Browser", 5.2), ("Phone\nnumber", 3.4), ("App", 1.6)]
    act = int(max(0, t - (C[1] + 0.4)) / 1.7) % 3
    for side, x0 in (("L", 0.3), ("R", 13.0)):
        for i, (nm, y) in enumerate(names):
            ta = C[1] + 0.3 + 0.9 * i if side == "L" else C[1] + 0.3 + 0.9 * i
            a = A(t, ta, 0.5)
            if a <= 0:
                continue
            hot = (i == act and t > C[1] + 0.4)
            col = TEAL if side == "L" else AMBER
            rbox(ax, x0, y - 0.65, 2.7, 1.3, mix(PAPER, col, 0.28 if hot else 0.1), col, lw=3 if hot else 1.8, alpha=a, r=0.2)
            ix = x0 + 0.55
            if i == 0:     # browser window
                rbox(ax, ix - 0.35, y - 0.28, 0.7, 0.56, "#2B2B34", INK, lw=1.5, alpha=a, r=0.05, z=4)
                ax.plot([ix - 0.35, ix + 0.35], [y + 0.14, y + 0.14], color=INK, lw=1.2, alpha=a, zorder=5)
                for d in range(3):
                    ax.add_patch(Circle((ix - 0.24 + d * 0.12, y + 0.21), 0.025, fc=INK, ec="none", alpha=a, zorder=5))
            elif i == 1:   # phone
                rbox(ax, ix - 0.22, y - 0.36, 0.44, 0.72, "#2B2B34", INK, lw=1.5, alpha=a, r=0.08, z=4)
                ax.add_patch(Circle((ix, y - 0.26), 0.04, fc=INK, ec="none", alpha=a, zorder=5))
            else:          # app tiles
                for dx in (-0.17, 0.17):
                    for dy in (-0.17, 0.17):
                        rbox(ax, ix + dx - 0.14, y + dy - 0.14, 0.28, 0.28, "#2B2B34", INK, lw=1.3, alpha=a, r=0.06, z=4)
            tag(ax, x0 + 1.05, y, nm, INK, a, 14, True, "left")
    tr = A(t, C[2] + 0.2, 0.5)
    if tr > 0:
        for x in (3.3, 11.6):
            rbox(ax, x, 0.95, 1.1, 5.1, mix(PAPER, SIGN, 0.12), SIGN, lw=2.2, alpha=tr, r=0.2, z=2)
            ax.text(x + 0.55, 3.5, "transport", rotation=90, ha="center", va="center", fontsize=17, color=SIGN, fontweight="bold", alpha=tr, family=SANS)
        tag(ax, 8.0, 0.65, "swap the door, keep the belt", SIGN, A(t, C[2] + 3.5, 0.5), 15)


# =============================================================================== 11. the whole map
def s11(ax, t, C, dur):
    end = A(t, C[3] + 0.3, 0.6)
    k = 1 - end
    chips = []
    ts = 0.0
    words = ["Where", "is", "my", "order", "1042", "Shipped,", "Friday"]
    j = 0
    while ts < dur:
        chips.append(Chip(label=words[j % 7], wp=[(ts, 0.3), (ts + 15.5 / BELT_SPEED, 15.8)]))
        ts += 1.0; j += 1
    chips.append(Chip(kind="sign", label="START", wp=[(1.2, 0.3), (1.2 + 15.5 / BELT_SPEED, 15.8)], size=12))
    chips.append(Chip(kind="sign", label="END", wp=[(C[1] + 4.0, 0.3), (C[1] + 4.0 + 15.5 / BELT_SPEED, 15.8)], size=12))
    for tt0 in (C[2] + 0.5, C[2] + 4.5):
        chips.append(Chip(kind="alarm", label="interruption", y=BELT_Y + 0.65, wp=[(tt0, 0.3), (tt0 + 15.5 / 7.0, 15.8)], size=12))
    sa = A(t, 0.1, 0.6)
    draw_belt(ax, t, alpha=k)
    jg = A(t, C[2] + 1.4, 0.4)
    stations(ax, chips, t, alpha=sa * k)
    draw_notebook(ax, 0.0, sa * k)
    draw_chips(ax, [c for c in chips], t) if end < 0.2 else None
    # naming (second line)
    p1 = A(t, C[1] + 0.8, 0.4) * (1 - prog(t, C[2], C[2] + 0.4)) * k
    if p1 > 0:
        tag(ax, 0.5, 0.95, "packets = frames", INK, p1, 14, True, "left")
        ax.annotate("", xy=(1.7, BELT_Y - 0.35), xytext=(1.7, 1.2), arrowprops=dict(arrowstyle="-|>", color=INK, lw=1.8, alpha=p1))
    pb = A(t, C[1] + 3.0, 0.4) * k
    if pb > 0:
        ax.plot([0.3, 0.3, 7.0], [6.4, 6.55, 6.55], color=SIGN, lw=2.5, alpha=pb)
        ax.plot([9.0, 15.7, 15.7], [6.55, 6.55, 6.4], color=SIGN, lw=2.5, alpha=pb)
        tag(ax, 8, 6.55, "pipeline", SIGN, pb, 16)
    for i, key_ in enumerate(STATIONS):
        al = A(t, C[1] + 4.6 + 0.25 * i, 0.4) * (1 - prog(t, C[2] + 0.6, C[2] + 1.0)) * k
        if al > 0:
            tag(ax, SX[key_], STN_Y + STN_H + 0.3, "processor", MUTED, al, 11.5, False)
    # the four extras
    if t > C[2]:
        a1 = A(t, C[2] + 0.5, 0.4) * k
        tag(ax, 3.0, 5.4, "alarm = interruption", ALARM, a1, 13)
        a2 = A(t, C[2] + 2.2, 0.4) * k
        tag(ax, 6.7, 5.4, "knows when you're done", TEAL, a2, 12.5)
        a3 = A(t, C[2] + 4.0, 0.4) * k
        if a3 > 0:
            rbox(ax, 8.0, 5.65, 2.6, 0.55, VIOLET_BG, VIOLET, lw=2, alpha=a3, r=0.15, z=3)
            tag(ax, 9.3, 5.92, "tool", VIOLET, a3, 15)
            ax.annotate("", xy=(9.3, 5.1), xytext=(9.3, 5.6), arrowprops=dict(arrowstyle="<|-|>", color=VIOLET, lw=2, alpha=a3))
        a4 = A(t, C[2] + 5.6, 0.4) * k
        if a4 > 0:
            pill(ax, 1.5, 5.9, 2.2, 0.5, "transport", SIGN, a4, 13)
            pill(ax, 14.5, 5.9, 2.2, 0.5, "transport", SIGN, a4, 13)
            ax.annotate("", xy=(1.5, 5.1), xytext=(1.5, 5.6), arrowprops=dict(arrowstyle="-|>", color=SIGN, lw=2, alpha=a4))
            ax.annotate("", xy=(14.5, 5.6), xytext=(14.5, 5.1), arrowprops=dict(arrowstyle="-|>", color=SIGN, lw=2, alpha=a4))
    if end > 0:
        tag(ax, 8, 4.3, "Today we build this belt,", INK, end, 34)
        tag(ax, 8, 3.3, "station by station, with Pipecat.", INK, end, 34)
        ax.plot([7.0, 9.0], [2.6, 2.6], color=AMBER, lw=3, alpha=end)
        tag(ax, 8, 1.8, "Voice Agents Cohort  ·  Session 2", MUTED, end * A(t, C[3] + 2.0, 0.6), 17, False)


DRAW = {k: v for k, v in list(globals().items()) if len(k) == 3 and k[0] == "s" and k[1:].isdigit()}
