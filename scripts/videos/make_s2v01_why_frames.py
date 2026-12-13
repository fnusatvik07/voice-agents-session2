"""s2v01 · Why frames: tts(llm(stt(audio))) vs small pieces flowing at the same time."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parent)); from s2a_common import *  # noqa: E401,E702,F403

NAME, DUR = "s2v01_why_frames", 70.0
ST = [0, 12, 27, 38, 49, 61]
CAPS = [(0, "The simple way: tts(llm(stt(audio)))"),
        (ST[1], "Problem 1: each step waits for the whole result"),
        (ST[2], "Problem 2: it cannot be interrupted"),
        (ST[3], "Problem 3: it does only one thing at a time"),
        (ST[4], "Fix: small pieces flowing through stages at once"),
        (ST[5], "So Pipecat is built on frames and a pipeline")]

X0, SCL, TMIN = 3.5, 2.55, -1.2
LANE_Y = [5.6, 4.7, 3.8, 2.9, 2.0]
LANE_N = [("caller", INK), ("listen", TEAL), ("think", VIOLET), ("speak", AMBER), ("caller hears", RED)]
AXY = 1.2
WAITING = [(0, -1.2, 0, SLATE_BG, INK, "caller speaks"), (1, 0, 0.5, TEAL_BG, TEAL, "0.5"),
           (2, 0.5, 1.3, VIOLET_BG, VIOLET, "0.8"), (3, 1.3, 2.3, AMBER_BG, AMBER, "1.0"),
           (4, 0, 2.3, RED, RED, "silence 2.3 s"), (4, 2.3, 3.2, AMBER, AMBER, "reply")]
STREAM = [(0, -1.2, 0, SLATE_BG, INK, "caller speaks"), (1, -1.2, 0.1, TEAL_BG, TEAL, "listens as they talk"),
          (2, -0.1, 1.2, VIOLET_BG, VIOLET, "writes word by word"), (3, 0.2, 1.6, AMBER_BG, AMBER, "speaks 1st sentence"),
          (4, 0, 0.6, RED, RED, "0.6 s"), (4, 0.6, 3.2, AMBER, AMBER, "reply plays")]


def X(s):
    return X0 + (s - TMIN) * SCL


def panel(ax, lt, blocks, first, title):
    a = fade(lt, 0.0, 0.4)
    T(ax, 0.4, 6.45, title, 17, INK, "left", True, a)
    T(ax, 15.6, 6.45, "illustrative times", 14, MUTED, "right", alpha=a, style="italic")
    for (n, c), y in zip(LANE_N, LANE_Y):
        T(ax, 0.4, y, n, 14, c, "left", True, a)
        hline(ax, X(TMIN), X(3.2), y, GRID, 1, a)
    hline(ax, X(TMIN), X(3.2), AXY, INK, 1.4, a)
    for s in range(-1, 4):
        ax.plot([X(s), X(s)], [AXY - 0.07, AXY + 0.07], color=INK, lw=1.4, alpha=a)
        T(ax, X(s), AXY - 0.32, f"{s} s", 13, MUTED, alpha=a)
    ax.plot([X(0), X(0)], [AXY, LANE_Y[0] + 0.3], color=MUTED, lw=1.2, ls=(0, (3, 3)), alpha=a)
    T(ax, X(0.5), AXY - 0.75, "time after the caller stops talking", 14, MUTED, alpha=a, style="italic")
    ph = TMIN + (3.2 - TMIN) * clamp((lt - 0.8) / 7.0)
    for lane, s0, s1, fc, ec, label in blocks:
        if ph <= s0:
            continue
        e = min(s1, ph)
        y = LANE_Y[lane]
        box(ax, X(s0), y - 0.2, X(e) - X(s0), 0.4, "", fc=fc, ec=ec, lw=1.6, alpha=a, r=0.07).set_zorder(3)
        if ph >= s1 and (X(s1) - X(s0)) > cw(label, 13) * 0.8:
            ax.text((X(s0) + X(s1)) / 2, y, label, ha="center", va="center", fontsize=13, fontweight="bold",
                    color=PAPER if fc in (RED, AMBER) else ec, zorder=7)
    if 0.8 <= lt <= 8.2:
        ax.plot([X(ph), X(ph)], [AXY, LANE_Y[0] + 0.3], color=INK, lw=2, zorder=6)
    if ph >= first:
        ma = fade(lt, 0.8 + (first - TMIN) / (3.2 - TMIN) * 7.0, 0.4)
        ax.plot([X(first), X(first)], [LANE_Y[4] - 0.3, LANE_Y[0] + 0.45], color=PINK, lw=2.2, ls=(0, (4, 3)), alpha=ma)
        T(ax, X(first) + 0.15, 6.0, f"first sound at {first:.1f} s", 15, PINK, "left", True, ma)


def s0(ax, lt):
    a = fade(lt, 0.3, 0.6)
    T(ax, 8, 4.9, "tts( llm( stt( audio ) ) )", 36, INK, bold=True, alpha=a, family=MONO)
    items = [("audio", INK, SLATE_BG), ("STT", TEAL, TEAL_BG), ("text", INK, SLATE_BG), ("LLM", VIOLET, VIOLET_BG),
             ("reply", INK, SLATE_BG), ("TTS", AMBER, AMBER_BG), ("audio", INK, SLATE_BG)]
    xs = [1.4 + 2.2 * i for i in range(7)]
    for i, ((lab, c, bg), x) in enumerate(zip(items, xs)):
        b = fade(lt, 2.0 + 0.9 * i, 0.4)
        chip(ax, x, 3.0, lab, c, bg, 16, w=1.5, h=0.7, alpha=b)
        if i:
            arrow(ax, x - 1.28, 3.0, x - 0.82, 3.0, color=MUTED, alpha=b)
    T(ax, 8, 1.7, "each step hands a finished result to the next", 17, MUTED, alpha=fade(lt, 9.0, 0.6))


def s2(ax, lt):
    T(ax, 1.0, 5.6, "the bot's whole reply, already being made", 16, VIOLET, "left", True, fade(lt, 0.2))
    box(ax, 1.0, 4.4, 14, 0.7, "", fc=SLATE_BG, ec=GRID, lw=1.4)
    p = clamp(lt / 9.0)
    box(ax, 1.0, 4.4, 14 * max(p, 0.01), 0.7, "", fc=AMBER_BG, ec=AMBER, lw=1.6)
    T(ax, 1.0 + 14 * p - 0.1 if p > 0.25 else 3.0, 4.75, "speaking...", 14, AMBER, "right" if p > 0.25 else "left", True)
    a = fade(lt, 3.0, 0.5)
    chip(ax, 8, 2.6, 'caller: "wait, stop!"', INK, SLATE_BG, 17, h=0.8, alpha=a)
    arrow(ax, 8, 3.05, 8, 4.3, color=RED, alpha=a)
    r = fade(lt, 4.0, 0.4)
    cross(ax, 8, 3.7, 0.2, RED, 4, r)
    T(ax, 8.5, 3.7, "nobody is listening", 15, RED, "left", True, r)
    T(ax, 8, 1.3, "the function is already running: nothing can reach into it", 16, MUTED, alpha=fade(lt, 5.5, 0.6))


def s3(ax, lt):
    names = [("stt()", TEAL, TEAL_BG), ("llm()", VIOLET, VIOLET_BG), ("tts()", AMBER, AMBER_BG)]
    xs = [3.0, 8.0, 13.0]
    act = 0 if lt < 2.2 else (1 if lt < 4.2 else 2)
    for i, ((n, c, bg), x) in enumerate(zip(names, xs)):
        on = i == act
        box(ax, x - 1.3, 3.5, 2.6, 1.0, n, fc=bg if on else SLATE_BG, ec=c if on else GRID, color=c if on else MUTED,
            size=20, lw=2.6 if on else 1.4)
        T(ax, x, 3.0, "working" if on else "idle", 15, c if on else MUTED, bold=on)
        if i:
            arrow(ax, x - 3.6, 4.0, x - 1.4, 4.0, color=MUTED)
    a = fade(lt, 5.5, 0.5)
    chip(ax, 3.0, 1.4, "caller talks again", INK, SLATE_BG, 16, h=0.7, alpha=a)
    arrow(ax, 3.0, 1.8, 3.0, 2.8, color=RED, alpha=a)
    T(ax, 4.6, 1.4, "not heard: the listening step is busy elsewhere", 15, RED, "left", True, fade(lt, 6.5, 0.5))


def s5(ax, lt):
    names = [("STT", TEAL, TEAL_BG), ("LLM", VIOLET, VIOLET_BG), ("TTS", AMBER, AMBER_BG)]
    xs = [3.4, 8.0, 12.6]
    a = fade(lt, 0.0, 0.5)
    T(ax, 8, 6.2, "a frame = one small piece", 16, MUTED, alpha=fade(lt, 2.0, 0.6))
    n = 9
    for k in range(n):
        pos = ((lt * 1.7 + k * 1.6) % 14.4) + 0.8      # 0.8 .. 15.2
        col = [TEAL, VIOLET, AMBER][min(2, int((pos - 0.8) / 4.8))]
        bg = [TEAL_BG, VIOLET_BG, AMBER_BG][min(2, int((pos - 0.8) / 4.8))]
        chip(ax, pos, 3.2, "", col, col, w=0.42, h=0.42, alpha=a, lw=1.0)
    for (nm, c, bg), x in zip(names, xs):
        box(ax, x - 1.2, 3.8, 2.4, 1.0, nm, fc=bg, ec=c, size=22, alpha=a, lw=2.4)
    for x in xs:
        arrow(ax, x + 1.25, 4.3, x + 2.1, 4.3, color=MUTED, alpha=a) if x < 12 else None
    T(ax, 8, 2.3, "every stage works at the same time", 18, INK, bold=True, alpha=fade(lt, 3.0, 0.6))
    b = fade(lt, 5.5, 0.6)
    chip(ax, 4.3, 1.1, "frames: the small pieces", PINK, PINK_BG, 17, h=0.75, alpha=b)
    chip(ax, 11.6, 1.1, "pipeline: the stages", PINK, PINK_BG, 17, h=0.75, alpha=b)


def draw(fig, t):
    ax = stage(fig, "Why frames and a pipeline?")
    i, lt = scene_of(t, ST)
    if i == 0:
        s0(ax, lt)
    elif i == 1:
        panel(ax, lt, WAITING, 2.3, "One step at a time")
    elif i == 2:
        s2(ax, lt)
    elif i == 3:
        s3(ax, lt)
    elif i == 4:
        panel(ax, lt, STREAM, 0.6, "Small pieces, all at once")
    else:
        s5(ax, lt)
    captions(fig, t, CAPS)


if __name__ == "__main__":
    render(NAME, DUR, draw, title="Why frames?", subtitle="A phone call that goes wrong", accent=RED)
