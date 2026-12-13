"""s2v09: the LLM has no memory; the LLMContext list is resent in full every turn."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parent)); from vb import *  # noqa: E401,E402,F403

NAME = "s2v09_llm_has_no_memory"
CAPS = [(0.0, "The AI forgets everything between requests"),
        (7.0, "The memory is a list that we keep and resend"),
        (14.0, "Turn 1: the AI reads 2 messages"),
        (20.0, "Turn 2: the whole list again, now 4 messages"),
        (26.0, "Turn 3: 6 messages, so it knows: Sam!"),
        (33.0, "A longer call means slower and costlier")]
DUR = 40.0

ROLE_COL = {"user": TEAL, "bot": AMBER}
TURNS = [[("user", "Hi, my name is Sam."), ("bot", "Hi Sam! How can I help?")],
         [("user", "I want headphones."), ("bot", "Sure! Any budget?")],
         [("user", "What's my name?"), ("bot", "Sam!")]]


def s0(ax, u):
    for k, (x, head) in enumerate([(0.5, "Request 1"), (8.6, "Request 2")]):
        a = fade(u, 0.2 + 3.2 * k, 0.5)
        txt(ax, x + 3.45, 5.6, head, 20, MUTED, "center", bold=True, alpha=a)
        ax.add_patch(FancyBboxPatch((x, 1.9), 6.9, 3.2, boxstyle="round,pad=0,rounding_size=0.2", fc=PAPER, ec=GRID,
                                    lw=1.6, alpha=a))
    a = fade(u, 0.7, 0.4)
    card(ax, 0.9, 3.7, 6.1, 0.8, "Hi, my name is Sam.", TEAL, size=16, alpha=a)
    a = fade(u, 1.7, 0.4)
    card(ax, 0.9, 2.4, 6.1, 0.8, "Nice to meet you, Sam!", AMBER, size=16, alpha=a)
    a = fade(u, 3.9, 0.4)
    card(ax, 9.0, 3.7, 6.1, 0.8, "What's my name?", TEAL, size=16, alpha=a)
    a = fade(u, 5.0, 0.4)
    card(ax, 9.0, 2.4, 6.1, 0.8, "Sorry, I don't know.", RED, size=16, alpha=a)
    a = fade(u, 3.2, 0.5)
    ax.plot([8.05, 8.05], [2.0, 5.0], color=RED, lw=2, ls=(0, (3, 3)), alpha=a)
    txt(ax, 8.05, 1.0, "nothing carried over", 17, RED, "center", bold=True, alpha=fade(u, 5.2, 0.4))


def s1(ax, u):
    a = fade(u, 0.1, 0.5)
    card(ax, 0.5, 2.9, 3.7, 1.5, "LLM", VIOLET, size=24, alpha=a)
    txt(ax, 2.35, 2.35, "remembers nothing", 15, MUTED, "center", alpha=a)
    txt(ax, 6.0, 6.1, "LLMContext = an ordered list of messages", 17, INK, bold=True, alpha=fade(u, 0.5, 0.4))
    rows = [("system", "You are Acme's phone assistant.", MUTED), ("user", "Hi, my name is Sam.", TEAL),
            ("assistant", "Hi Sam! How can I help?", AMBER), ("tool", '{"status": "shipped"}', PINK)]
    for i, (role, text, col) in enumerate(rows):
        a = fade(u, 1.0 + 0.7 * i, 0.4)
        y = 4.85 - i * 0.95
        card(ax, 6.0, y, 1.9, 0.7, role, col, size=14, alpha=a)
        card(ax, 8.05, y, 7.45, 0.7, text, col, size=14, alpha=a, bold=False)
    a = fade(u, 4.2, 0.5)
    arrow(ax, 5.8, 3.65, 4.4, 3.65, color=AMBER, alpha=a, lw=3)
    txt(ax, 8.0, 0.95, "The whole list is sent again on every turn", 18, AMBER, "center", bold=True, alpha=fade(u, 4.5, 0.5))


def cols(ax, u, scene):
    xs = [0.4, 5.55, 10.7]
    for k in range(3):
        if scene < 2 + k:
            continue
        uk = u if scene == 2 + k else 99
        x = xs[k]
        txt(ax, x + 2.45, 6.2, f"Turn {k + 1}", 20, INK, "center", bold=True)
        msgs = [m for tt in TURNS[: k + 1] for m in tt]
        for j, (role, text) in enumerate(msgs):
            new = j >= 2 * k
            t0 = (0.4 + 0.25 * j) if not new else (1.2 + 0.8 * (j - 2 * k))
            a = fade(uk, t0, 0.35) if scene == 2 + k else 1.0
            dim = 1.0 if new else 0.6
            y = 5.3 - j * 0.66
            big = (k == 2 and j == 5)
            card(ax, x, y, 4.9, 0.54, f"{role}: {text}", ROLE_COL[role], size=13, alpha=a * dim, bold=big,
                 lw=3.2 if big else 2.0)
        n = 2 * (k + 1)
        a = fade(uk, 2.6, 0.4) if scene == 2 + k else 1.0
        txt(ax, x + 2.45, 1.3, f"the AI reads {n} messages", 16, VIOLET, "center", bold=True, alpha=a)
        if k == 2:
            txt(ax, x + 2.45, 0.7, '"What\'s my name?"  ->  "Sam!"', 15, AMBER, "center", bold=True,
                alpha=fade(uk, 3.8, 0.4) if scene == 4 else 1.0)


def s5(ax, u):
    base, mh = 1.7, 3.5
    txt(ax, 0.6, 6.15, "Messages the AI re-reads on each turn", 17, INK, bold=True)
    ax.plot([0.6, 15.4], [base, base], color=GRID, lw=1.2)
    N = 10
    for i in range(N):
        a = fade(u, 0.3 + 0.35 * i, 0.4)
        n = 2 * (i + 1)
        h = n / (2 * N) * mh * a
        x = 1.0 + i * 1.4
        f = i / (N - 1)
        col = VIOLET if f < 0.35 else (AMBER if f < 0.7 else RED)
        ax.add_patch(Rectangle((x, base), 1.0, max(h, 0.001), fc=col, ec="none"))
        if a > 0.9:
            txt(ax, x + 0.5, base + h + 0.25, str(n), 14, col, "center", bold=True)
        txt(ax, x + 0.5, base - 0.35, str(i + 1), 14, MUTED, "center", alpha=fade(u, 0.3 + 0.35 * i, 0.4))
    txt(ax, 8.0, 0.55, "turn number", 14, MUTED, "center")
    a = fade(u, 4.2, 0.5)
    card(ax, 10.2, 5.95, 2.3, 0.6, "slower", AMBER, size=16, alpha=a)
    card(ax, 12.8, 5.95, 2.5, 0.6, "costlier", RED, size=16, alpha=fade(u, 5.0, 0.5))


def draw(fig, t):
    ax = stage(fig, "The AI has no memory", "Voice Agents Cohort · Session 2 · Notebook 4")
    i, u = scene_of(t, CAPS)
    [s0, s1, lambda a, u: cols(a, u, 2), lambda a, u: cols(a, u, 3), lambda a, u: cols(a, u, 4), s5][i](ax, u)
    captions(fig, t, CAPS)


from matplotlib.patches import Rectangle  # noqa: E402

if __name__ == "__main__":
    render(NAME, DUR, draw, title="The AI has no memory", subtitle="Why the whole conversation is sent again every turn",
           accent=VIOLET)
