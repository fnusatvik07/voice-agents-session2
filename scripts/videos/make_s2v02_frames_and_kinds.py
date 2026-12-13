"""s2v02 · A frame is a labelled parcel; the three kinds and why they exist."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parent)); from s2a_common import *  # noqa: E401,E702,F403

NAME, DUR = "s2v02_frames_and_kinds", 76.0
ST = [0, 13, 25, 37, 57, 67]
CAPS = [(0, "A frame is a labelled parcel"),
        (ST[1], "Different types carry different data"),
        (ST[2], "Callers interrupt: what must be dropped?"),
        (ST[3], "Three kinds of frames"),
        (ST[4], "System frames jump the queue"),
        (ST[5], "Interruption: data dropped, the voice kept")]


def s0(ax, lt):
    box(ax, 3.2, 1.9, 9.6, 4.1, "", fc=CARD, ec=INK, lw=2.6, alpha=fade(lt, 0, 0.5))
    rows = [(5.0, "type", "TranscriptionFrame", 22), (3.85, "data", 'text = "can I get a sandwich?"', 18),
            (2.7, "id", "id = 42   (added by Pipecat)", 18)]
    for k, (y, lab, val, sz) in enumerate(rows):
        a = fade(lt, 1.0 + 2.5 * k, 0.5)
        T(ax, 3.8, y, lab, 17, MUTED, "left", True, a)
        T(ax, 5.9, y, val, sz, INK, "left", True, a, family=MONO)
        if k < 2:
            hline(ax, 3.6, 12.4, y - 0.58, GRID, 1.2, a)
    T(ax, 8, 1.25, "a frame is a small Python object: a type, plus the data that type carries", 15, MUTED,
      alpha=fade(lt, 8.0, 0.6))


def s1(ax, lt):
    cards = [("TranscriptionFrame", ['text:', '"can I get a sandwich?"'], "the words the caller said"),
             ("InputAudioRawFrame", ["audio = 3,200 bytes", "sample_rate = 16000"], "0.1 s of the caller's voice"),
             ("EndFrame", ["(no data)", ""], "the type IS the message:\nfinish, then stop")]
    for k, ((name, lines, note), x) in enumerate(zip(cards, [0.5, 5.7, 10.9])):
        a = fade(lt, 0.4 + 2.2 * k, 0.5)
        box(ax, x, 1.7, 4.6, 4.2, "", fc=CARD, ec=INK, lw=2.2, alpha=a)
        T(ax, x + 2.3, 5.25, name, 15, INK, bold=True, alpha=a, family=MONO)
        hline(ax, x + 0.3, x + 4.3, 4.85, GRID, 1.2, a)
        for j, ln in enumerate(lines):
            T(ax, x + 2.3, 4.25 - 0.5 * j, ln, 14, INK, alpha=a, family=MONO)
        T(ax, x + 2.3, 2.5, note, 15, AMBER if k == 2 else MUTED, bold=(k == 2), alpha=a)


def s2(ax, lt):
    T(ax, 8, 6.1, "the bot's reply: words still waiting in the queue", 16, MUTED, alpha=fade(lt, 0.2))
    words = ["Sure,", "we", "have", "turkey", "and", "ham"]
    for k, w in enumerate(words):
        chip(ax, 2.6 + 2.0 * k, 5.2, w, INK, SLATE_BG, 15, w=1.5, h=0.6, alpha=fade(lt, 0.5 + 0.3 * k, 0.4))
    a = fade(lt, 3.5, 0.5)
    chip(ax, 8, 2.2, 'the caller: "stop, wrong order!"', INK, SLATE_BG, 17, h=0.8, alpha=a)
    b = fade(lt, 5.5, 0.5)
    T(ax, 8, 4.1, "these must be THROWN AWAY", 19, RED, bold=True, alpha=b)
    cross(ax, 4.1, 4.1, 0.18, RED, 4, b); cross(ax, 11.9, 4.1, 0.18, RED, 4, b)
    c = fade(lt, 8.0, 0.5)
    T(ax, 8, 1.1, "this must NEVER be thrown away", 19, INK, bold=True, alpha=c)


def s3(ax, lt):
    cols = [(0.4, SYS, SYS_BG, "SYSTEM", "like an ambulance", ["jumps the queue", "always kept"],
             ["InputAudioRawFrame", "InterruptionFrame", "StartFrame"]),
            (5.6, DAT, DAT_BG, "DATA", "like parcels on a belt", ["keeps its order", "dropped if waiting"],
             ["TranscriptionFrame", "LLMTextFrame", "TTSAudioRawFrame"]),
            (10.8, CTL, CTL_BG, "CONTROL", "like signs on the road", ["keeps its order", "dropped if waiting*"],
             ["TTSStartedFrame", "EndFrame*", ""])]
    for k, (x, c, bg, name, sub, rules, ex) in enumerate(cols):
        a = fade(lt, 0.4 + 5.0 * k, 0.5)
        box(ax, x, 0.7, 4.8, 5.5, "", fc=PAPER, ec=c, lw=2.4, alpha=a)
        T(ax, x + 2.4, 5.6, name, 24, c, bold=True, alpha=a)
        T(ax, x + 2.4, 5.0, sub, 15, MUTED, alpha=a)
        for j, r in enumerate(rules):
            T(ax, x + 2.4, 4.3 - 0.55 * j, r, 17, INK, bold=(j == 1), alpha=a)
        for j, e in enumerate(ex):
            if e:
                chip(ax, x + 2.4, 2.65 - 0.65 * j, e, c, bg, 14, w=3.6, h=0.5, alpha=a)
    T(ax, 10.8 + 2.4, 0.4 - 0.0, "", 13)
    T(ax, 8, 0.3, "* a few, such as EndFrame, are marked uninterruptible and survive", 13, MUTED, alpha=fade(lt, 12, 0.5))


QX = [4.4 + 1.3 * k for k in range(5)]       # queue slots, front = rightmost
QW = ["Sure,", "we", "have", "ham", "and"]


def belt(ax, lt, phase):
    hline(ax, 0.6, 15.4, 3.0, GRID, 2.0)
    box(ax, 12.6, 2.45, 2.8, 1.1, "speaker", fc=SLATE_BG, ec=INK, size=17, lw=2.0)
    T(ax, 3.5, 3.0 - 0.7, "", 13)
    T(ax, 7.4, 1.8, "data frames waiting in the queue", 15, DAT, bold=True)
    drop = prog(lt, 2.0, 3.2) if phase == 5 else 0
    for k, (x, w) in enumerate(zip(QX, QW)):
        y = 3.0 - 2.2 * drop * (0.6 + 0.2 * k) if phase == 5 else 3.0
        al = 1 - drop if phase == 5 else 1.0
        col, bg = (RED, SLATE_BG) if (phase == 5 and lt > 1.2) else (DAT, DAT_BG)
        chip(ax, x, y, w, col, bg, 15, w=1.1, h=0.6, alpha=al)
    # voice chip
    if phase == 4:
        p = prog(lt, 2.0, 5.5)
        x = lerp(2.0, 11.3, p)
        y = 3.0 + 1.5 * math.sin(math.pi * p)
        a = fade(lt, 0.8, 0.4)
        chip(ax, x, y, "caller voice", SYS, SYS_BG, 14, w=2.0, h=0.6, alpha=a)
        T(ax, 6.5, 5.9, "system frame: jumps the queue", 18, SYS, bold=True, alpha=fade(lt, 4.5, 0.5))
    else:
        p = prog(lt, 4.5, 6.0)
        chip(ax, lerp(11.3, 12.0, p), 3.0, "caller voice", SYS, SYS_BG, 14, w=2.0, h=0.6) if p < 0.99 else None
        if p >= 0.99:
            chip(ax, 12.0, 3.0, "caller voice", SYS, SYS_BG, 14, w=2.0, h=0.6)
        T(ax, 6.5, 5.6, "InterruptionFrame: drop everything waiting", 18, SYS, bold=True, alpha=fade(lt, 0.3, 0.4))
        T(ax, 6.0, 1.2, "data: thrown away", 18, RED, bold=True, alpha=fade(lt, 3.0, 0.5))
        T(ax, 13.0, 4.4, "system: kept", 18, SYS, bold=True, alpha=fade(lt, 5.5, 0.5))


def draw(fig, t):
    ax = stage(fig, "Frames and their three kinds")
    i, lt = scene_of(t, ST)
    if i == 0:
        s0(ax, lt)
    elif i == 1:
        s1(ax, lt)
    elif i == 2:
        s2(ax, lt)
    elif i == 3:
        s3(ax, lt)
    else:
        belt(ax, lt, i)
    captions(fig, t, CAPS)


if __name__ == "__main__":
    render(NAME, DUR, draw, title="Frames and their kinds", subtitle="The parcels that flow through a pipeline", accent=PINK)
