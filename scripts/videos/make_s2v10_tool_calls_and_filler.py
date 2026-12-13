"""s2v10: tool calls (the AI asks, your code runs) and the filler line while the tool works."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parent)); from vb import *  # noqa: E401,E402,F403
from matplotlib.patches import Rectangle  # noqa: E402

NAME = "s2v10_tool_calls_and_filler"
CAPS = [(0.0, "The AI cannot see your database"),
        (7.0, "So it ASKS you to run a function"),
        (14.0, "Your Python function looks up the order"),
        (21.0, "The result goes into the context as a tool message"),
        (29.0, "Then the AI answers from real data"),
        (36.0, "But the caller hears silence while the tool runs"),
        (44.0, "The filler: say something while it works")]
DUR = 52.0

NODES = {"llm": (0.5, "LLM", VIOLET), "code": (6.1, "Your Python code", AMBER), "db": (11.7, "Orders data", TEAL)}
NW, NY, NH = 3.8, 5.0, 1.1


def nodes(ax, u, scene, hide_db_link=False):
    for key, (x, name, col) in NODES.items():
        if key == "code" and scene == 0:
            continue
        card(ax, x, NY, NW, NH, name, col, size=17)
    txt(ax, 2.4, NY - 0.35, "can't run code", 14, MUTED, "center")
    txt(ax, 13.6, NY - 0.35, "order 1042: X200 headphones", 14, MUTED, "center")


def pill(ax, x, y, w, text, col, alpha=1.0, mono=True, size=15):
    card(ax, x, y, w, 0.7, text, col, size=size, alpha=alpha, mono=mono, bold=False)


def ctx(ax, u, scene):
    txt(ax, 0.5, 3.25, "the context (the AI's memory)", 14, MUTED)
    rows = [(0, TEAL, "user", "Where is my order 1042?"),
            (1, AMBER, "assistant", 'calls order_status(order_number="1042")'),
            (3, PINK, "tool", '{"status": "shipped", "arriving": "Friday"}'),
            (4, AMBER, "assistant", "It shipped, and it arrives Friday.")]
    for k, (min_scene, col, role, text) in enumerate(rows):
        if scene < min_scene:
            continue
        start = 0.3 if scene > min_scene else 1.0 if min_scene else 0.5
        a = fade(u if scene == min_scene else 99, start, 0.4)
        y = 2.55 - k * 0.62
        card(ax, 0.5, y, 1.7, 0.5, role, col, size=13, alpha=a)
        card(ax, 2.35, y, 8.0, 0.5, text, col, size=13, alpha=a, bold=False, mono=(role != "user" and k != 3 or k == 1 or k == 2))


def timeline(ax, u, filler):
    X0, SC = 3.2, 2.2           # 0 s at x 3.2, 5 s at 14.2
    txt(ax, 0.5, 5.55, "Tool runs", 15, VIOLET, bold=True)
    txt(ax, 0.5, 4.2, "Caller hears", 15, AMBER, bold=True)
    for y in (5.55, 4.2):
        ax.plot([X0, X0 + 5 * SC], [y, y], color=GRID, lw=1, zorder=0)
    ph = 5.0 * clamp((u - 0.5) / 5.0)
    card(ax, X0 + 1.0 * SC, 5.3, 2.5 * SC, 0.5, "order_status runs, 1.5 s", VIOLET, size=13, alpha=fade(u, 0.3, 0.4))
    if not filler:
        w = min(ph, 3.5)
        if ph > 0:
            ax.add_patch(Rectangle((X0, 3.95), w * SC, 0.5, fc=RED, ec="none"))
        if ph > 1.8:
            txt(ax, X0 + 1.75 * SC, 4.2, "silence", 15, PAPER, "center", bold=True)
        if ph > 3.5:
            card(ax, X0 + 3.5 * SC, 3.95, 1.5 * SC, 0.5, "the answer", AMBER, size=13)
        txt(ax, 8.0, 2.4, '"Hello? Are you there?"', 22, RED, "center", bold=True, alpha=fade(u, 4.0, 0.5))
    else:
        txt(ax, 8.0, 6.35, '@llm.event_handler("on_function_calls_started")', 15, INK, "center", mono=True,
            alpha=fade(u, 0.2, 0.4))
        if ph > 0:
            card(ax, X0, 3.95, min(ph, 1.5) * SC, 0.5, "filler" if ph >= 1.0 else "", AMBER, size=13)
        if ph > 0.5:
            txt(ax, X0 + 0.75 * SC, 4.2, "filler" if ph < 1.5 else "Let me check that for you.", 13, AMBER,
                "center", bold=True) if False else None
        if ph >= 1.5:
            ax.add_patch(Rectangle((X0 + 1.5 * SC, 3.95), 2.0 * SC, 0.5, fc=GRID, ec="none", alpha=0.7))
            txt(ax, X0 + 2.5 * SC, 4.2, "(tool still running)", 13, MUTED, "center")
        if ph > 3.5:
            card(ax, X0 + 3.5 * SC, 3.95, 1.5 * SC, 0.5, "the answer", AMBER, size=13)
        a = fade(u, 0.5, 0.5)
        card(ax, 3.0, 2.2, 10.0, 0.9, '"Let me check that for you."', AMBER, size=22, alpha=a)
        txt(ax, 8.0, 1.4, "tts.queue_frame(TTSSpeakFrame(...)) speaks it at once", 15, MUTED, "center", mono=True,
            alpha=fade(u, 2.0, 0.5))
    # playhead
    ax.plot([X0 + ph * SC] * 2, [3.7, 6.0], color=INK, lw=1.8, alpha=0.8 if u > 0.5 else 0, zorder=0)


def draw(fig, t):
    ax = stage(fig, "Tool calls and the filler", "Voice Agents Cohort · Session 2 · Notebook 4")
    s, u = scene_of(t, CAPS)
    if s <= 4:
        nodes(ax, u, s)
        # message pill + arrows per scene
        if s == 0:
            card(ax, 5.0, 3.55, 6.0, 0.7, "Where is my order 1042?", TEAL, size=16, alpha=fade(u, 0.4, 0.4))
            a = fade(u, 2.2, 0.5)
            ax.plot([4.5, 11.6], [5.55, 5.55], color=RED, lw=2.2, ls=(0, (4, 3)), alpha=a)
            ax.plot([7.8, 8.2], [5.3, 5.8], color=RED, lw=4, alpha=a)
            txt(ax, 8.0, 6.3, "no way to look inside", 15, RED, "center", bold=True, alpha=a)
            txt(ax, 8.0, 4.85, "It can only guess", 16, MUTED, "center", alpha=fade(u, 4.0, 0.5))
        elif s == 1:
            x = 4.3 + 1.7 * prog(u, 0.6, 2.2)
            a = fade(u, 0.3, 0.3)
            arrow(ax, 4.4, 5.55, 6.0, 5.55, color=AMBER, alpha=a, lw=3)
            pill(ax, 3.0, 3.55, 10.0, 'order_status(order_number="1042")', AMBER, fade(u, 0.8, 0.5), size=17)
            txt(ax, 8.0, 3.0, "The AI fills in the arguments from the conversation", 16, MUTED, "center",
                alpha=fade(u, 3.0, 0.5))
            dot(ax, 4.4 + 1.6 * prog(u, 0.6, 1.8), 5.55, AMBER, alpha=a)
        elif s == 2:
            arrow(ax, 10.0, 5.55, 11.6, 5.55, color=AMBER, lw=3, alpha=fade(u, 0.3, 0.3))
            arrow(ax, 11.6, 5.25, 10.0, 5.25, color=TEAL, lw=3, alpha=fade(u, 2.0, 0.3))
            pill(ax, 2.5, 3.55, 11.0, '{"status": "shipped", "arriving": "Friday"}', TEAL, fade(u, 2.4, 0.5), size=17)
            txt(ax, 8.0, 3.0, "await params.result_callback(result)", 15, MUTED, "center", mono=True,
                alpha=fade(u, 3.6, 0.5))
        elif s == 3:
            arrow(ax, 6.0, 5.25, 4.4, 5.25, color=PINK, lw=3, alpha=fade(u, 0.3, 0.3))
            pill(ax, 2.5, 3.55, 11.0, '{"status": "shipped", "arriving": "Friday"}', TEAL, 1.0, size=17)
        elif s == 4:
            pill(ax, 4.0, 3.55, 8.0, "It shipped, and it arrives Friday.", AMBER, fade(u, 0.5, 0.5), mono=False, size=17)
        ctx(ax, u, s)
    else:
        timeline(ax, u, filler=(s == 6))
    captions(fig, t, CAPS)


if __name__ == "__main__":
    render(NAME, DUR, draw, title="Tool calls and the filler",
           subtitle="How the AI looks things up, and what to say while it does", accent=VIOLET)
