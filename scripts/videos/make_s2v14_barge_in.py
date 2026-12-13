"""s2v14: interruptions (barge-in): InterruptionFrame, decided by any voice, and how to tune it."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parent)); from vb import *  # noqa: E401,E402,F403
from matplotlib.patches import Rectangle  # noqa: E402

NAME = "s2v14_barge_in"
CAPS = [(0.0, "People cut in, and the bot has to notice"),
        (7.0, "A user turn starts while the bot is speaking"),
        (14.0, "InterruptionFrame: the rest of the reply is dropped"),
        (22.0, "It is decided by any voice, not by the words"),
        (30.0, "min_words=3: 'mm-hm' no longer stops the bot"),
        (39.0, "Mute strategies: some moments can't be interrupted"),
        (47.0, "Use headphones: echo looks like an interruption")]
DUR = 54.0

REPLY = "Your order 1042 shipped on Monday, and it arrives on Friday with free delivery."
CHUNKS = ["Your order", "1042", "shipped", "on Monday", "arrives", "on Friday"]


def s0(ax, u):
    card(ax, 0.6, 4.3, 2.8, 1.2, "Bot", AMBER, size=22, alpha=fade(u, 0.2, 0.4))
    card(ax, 12.6, 4.3, 2.8, 1.2, "Caller", TEAL, size=22, alpha=fade(u, 0.2, 0.4))
    a = fade(u, 0.8, 0.4)
    k = 28
    for i in range(k):
        h = 0.15 + 0.55 * abs(math.sin(i * 0.9 + u * 6) * math.cos(i * 0.37)) if u > 0.8 else 0.1
        ax.add_patch(Rectangle((3.8 + i * 0.3, 4.9 - h / 2), 0.2, h, fc=AMBER, ec="none", alpha=a))
    txt(ax, 8.0, 3.4, '"' + REPLY + '"', 15, AMBER, "center", alpha=fade(u, 1.2, 0.5))
    card(ax, 9.6, 1.7, 5.8, 0.9, '"Actually, wait!"', TEAL, size=18, alpha=fade(u, 3.6, 0.5))
    arrow(ax, 14.3, 2.7, 14.3, 4.2, color=TEAL, alpha=fade(u, 3.6, 0.5), lw=2.4)
    txt(ax, 0.6, 2.15, "the bot should stop and listen", 18, INK, bold=True, alpha=fade(u, 5.0, 0.5))


def s1(ax, u):
    X0, SC = 3.0, 1.5       # seconds -> x
    txt(ax, 0.6, 5.3, "Bot", 18, AMBER, bold=True)
    txt(ax, 0.6, 3.8, "Caller", 18, TEAL, bold=True)
    for y in (5.3, 3.8):
        ax.plot([X0, X0 + 8 * SC], [y, y], color=GRID, lw=1, zorder=0)
    ph = 8.0 * clamp((u - 0.4) / 5.0)
    w = min(ph, 8.0)
    ax.add_patch(Rectangle((X0, 5.05), w * SC, 0.5, fc=AMBER, ec="none"))
    if ph > 0.6:
        txt(ax, X0 + 0.15, 5.3, "bot speaking", 14, PAPER, bold=True)
    if ph > 3.5:
        cw = ph - 3.5
        ax.add_patch(Rectangle((X0 + 3.5 * SC, 3.55), cw * SC, 0.5, fc=TEAL, ec="none"))
        txt(ax, X0 + 3.5 * SC + 0.15, 3.8, "caller speaks", 14, PAPER, bold=True)
    ax.plot([X0 + ph * SC] * 2, [3.3, 5.8], color=INK, lw=1.6, alpha=0.7, zorder=0)
    b = fade(u, 3.0, 0.5)
    if b > 0:
        x = X0 + 3.5 * SC
        ax.plot([x, x], [3.3, 5.8], color=RED, lw=2, ls=(0, (3, 3)), alpha=b)
        card(ax, 3.0, 1.4, 10.0, 1.2, "", RED, alpha=b)
        txt(ax, 8.0, 2.2, "a user turn starts while the bot is still speaking", 18, RED, "center", bold=True, alpha=b)
        txt(ax, 8.0, 1.75, "that is a barge-in", 15, INK, "center", alpha=b)


def s2(ax, u):
    x = lambda i: 0.8 + i * 2.5
    txt(ax, 0.8, 4.65, "the bot's reply, waiting in the queue to be spoken", 14, MUTED)
    drop = prog(u, 4.0, 5.0)
    for i, c in enumerate(CHUNKS):
        a = fade(u, 0.2 + 0.2 * i, 0.3)
        heard = i < 2
        col = MUTED if heard else TEAL
        if not heard and u > 3.6:
            col = RED
        al = a * (1 - 0.9 * drop if (not heard and u > 3.6) else 1.0)
        card(ax, x(i), 3.6, 2.2, 0.8, c, col, size=14, alpha=al)
    txt(ax, x(0) + 2.35, 3.15, "already heard", 14, MUTED, "center", alpha=fade(u, 1.0, 0.4))
    a = fade(u, 2.0, 0.4)
    card(ax, 9.4, 5.5, 4.8, 0.85, "InterruptionFrame", PINK, size=17, alpha=a, mono=True)
    arrow(ax, 11.8, 5.45, 11.8, 4.5, color=PINK, alpha=a, lw=2.6)
    txt(ax, 0.8, 5.92, "system frame: jumps the queue", 15, PINK, alpha=fade(u, 2.6, 0.4))
    b = fade(u, 4.2, 0.5)
    txt(ax, 8.0, 1.7, "never spoken: dropped", 21, RED, "center", bold=True, alpha=b)
    txt(ax, 8.0, 1.05, "the bot goes quiet and listens", 16, INK, "center", alpha=fade(u, 5.2, 0.5))


def bubbles(ax, u, second_ok, mute_first):
    a = fade(u, 0.2, 0.4)
    card(ax, 0.6, 4.7, 5.2, 0.9, '"mm-hm"', MUTED if mute_first else TEAL, size=19, alpha=a)
    card(ax, 0.6, 3.1, 5.2, 0.9, '"No, wait, wrong order!"' if second_ok else '"No, wait!"', TEAL, size=19, alpha=a)
    b = fade(u, 1.2, 0.4)
    card(ax, 9.0, 3.7, 6.4, 1.5, "", PINK, alpha=b)
    txt(ax, 12.2, 4.75, "InterruptionFrame", 18, PINK, "center", bold=True, alpha=b, mono=True)
    txt(ax, 12.2, 4.2, "the bot stops", 17, INK, "center", alpha=b)
    return b


def s3(ax, u):
    bubbles(ax, u, False, False)
    b = fade(u, 1.2, 0.4)
    arrow(ax, 5.9, 5.15, 8.9, 4.7, color=TEAL, alpha=b, lw=2.4)
    arrow(ax, 5.9, 3.55, 8.9, 4.2, color=TEAL, alpha=b, lw=2.4)
    txt(ax, 8.0, 2.0, "Any voice starts a turn.  The words do not matter.", 20, INK, "center", bold=True,
        alpha=fade(u, 3.0, 0.5))
    txt(ax, 8.0, 1.3, "VAD hears sound, it does not read the sentence.", 16, MUTED, "center", alpha=fade(u, 4.2, 0.5))


def s4(ax, u):
    bubbles(ax, u, True, True)
    b = fade(u, 1.2, 0.4)
    c = fade(u, 2.2, 0.4)
    arrow(ax, 5.9, 5.15, 8.4, 5.15, color=RED, alpha=c, lw=2.4)
    txt(ax, 7.1, 5.55, "1 word: ignored", 14, RED, "center", bold=True, alpha=c)
    arrow(ax, 5.9, 3.55, 8.9, 4.2, color=TEAL, alpha=fade(u, 3.4, 0.4), lw=2.4)
    txt(ax, 7.0, 3.0, "4 words: a real turn", 14, TEAL, "center", bold=True, alpha=fade(u, 3.4, 0.4))
    txt(ax, 8.0, 1.7, "MinWordsUserTurnStartStrategy(min_words=3)", 18, INK, "center", mono=True, alpha=fade(u, 4.6, 0.5))


def s5(ax, u):
    data = [(0.6, "MuteUntilFirstBot\nCompleteUserMuteStrategy", "The greeting can't be interrupted", AMBER, "greeting"),
            (8.3, "FunctionCall\nUserMuteStrategy", "Not while a tool is running", VIOLET, "tool running")]
    for i, (x, name, sub, col, bar) in enumerate(data):
        a = fade(u, 0.3 + 1.6 * i, 0.5)
        card(ax, x, 2.5, 7.1, 3.4, "", col, alpha=a)
        txt(ax, x + 3.55, 5.2, name, 15, col, "center", bold=True, mono=True, alpha=a)
        ax.add_patch(Rectangle((x + 0.6, 3.55), 5.9, 0.5, fc=col, ec="none", alpha=a))
        txt(ax, x + 3.55, 3.8, bar, 14, PAPER, "center", bold=True, alpha=a)
        txt(ax, x + 3.55, 2.95, sub, 17, INK, "center", alpha=a)
        txt(ax, x + 3.55, 4.4, "caller speaks: ignored", 14, RED, "center", bold=True, alpha=fade(u, 1.0 + 1.6 * i, 0.5))
    txt(ax, 8.0, 1.6, "so an interruption can't cancel a half-finished order", 17, MUTED, "center",
        alpha=fade(u, 4.6, 0.5))


def s6(ax, u):
    items = [(0.6, 2.6, "Bot's voice", AMBER), (4.2, 3.0, "Your speakers", AMBER), (8.4, 3.2, "Your microphone", TEAL),
             (12.7, 2.7, "VAD: a voice!", PINK)]
    for i, (x, w, name, col) in enumerate(items):
        a = fade(u, 0.3 + 0.8 * i, 0.4)
        card(ax, x, 4.2, w, 1.1, name, col, size=16, alpha=a)
        if i < 3:
            nx = items[i + 1][0]
            arrow(ax, x + w + 0.05, 4.75, nx - 0.05, 4.75, color=INK, alpha=a, lw=2.4)
    txt(ax, 8.0, 3.2, "The bot hears itself and interrupts itself.", 20, RED, "center", bold=True, alpha=fade(u, 3.6, 0.5))
    card(ax, 4.0, 1.4, 8.0, 1.0, "Headphones fix it", TEAL, size=22, alpha=fade(u, 4.8, 0.5))
    txt(ax, 8.0, 0.8, "phone networks cancel most echo, a browser does not", 15, MUTED, "center", alpha=fade(u, 5.6, 0.5))


def draw(fig, t):
    ax = stage(fig, "Interruptions (barge-in)", "Voice Agents Cohort · Session 2 · Notebook 5")
    s, u = scene_of(t, CAPS)
    [s0, s1, s2, s3, s4, s5, s6][s](ax, u)
    captions(fig, t, CAPS)


if __name__ == "__main__":
    render(NAME, DUR, draw, title="Interruptions (barge-in)",
           subtitle="When the caller talks over the bot", accent=AMBER)
