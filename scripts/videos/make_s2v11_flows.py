"""s2v11: Flows split a call into nodes (greet -> order_help -> goodbye), each with its own task and tools."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parent)); from vb import *  # noqa: E401,E402,F403

NAME = "s2v11_flows"
CAPS = [(0.0, "One big prompt with every tool gets confused"),
        (8.0, "A Flow splits the call into nodes"),
        (15.0, "Each node has its own task and only its own tools"),
        (23.0, "Calling a function moves the call to the next node"),
        (31.0, "flow_manager.state remembers things across nodes"),
        (38.0, "The goodbye node hangs up when it is done")]
DUR = 45.0

NX = [0.6, 5.9, 11.2]
NWID = 4.2
NY, NHT = 4.15, 1.1
NODE = [("greet", VIOLET), ("order_help", VIOLET), ("goodbye", VIOLET)]


def s0(ax, u):
    a = fade(u, 0.2, 0.5)
    ax.add_patch(FancyBboxPatch((0.6, 1.3), 14.8, 4.6, boxstyle="round,pad=0,rounding_size=0.25", fc=PAPER, ec=GRID,
                                lw=1.8, alpha=a))
    txt(ax, 8.0, 5.45, "ONE PROMPT for the whole call", 20, INK, "center", bold=True, alpha=a)
    tools = ["order_status", "check_stock", "start_return", "refund", "store_hours", "transfer_to_human"]
    for i, name in enumerate(tools):
        a = fade(u, 0.8 + 0.4 * i, 0.4)
        x = 1.0 + (i % 3) * 4.8
        y = 3.85 - (i // 3) * 0.95
        card(ax, x, y, 4.2, 0.7, name, AMBER, size=16, alpha=a, mono=True)
    a = fade(u, 3.8, 0.5)
    card(ax, 3.0, 1.6, 10.0, 0.8, "greeting... but it calls refund too early", RED, size=18, alpha=a)


def nodes(ax, u, scene):
    for i, (name, col) in enumerate(NODE):
        a = fade(u, 0.3 + 0.5 * i, 0.4) if scene == 1 else 1.0
        card(ax, NX[i], NY, NWID, NHT, name, col, size=20, alpha=a, mono=True)
        if i < 2:
            arrow(ax, NX[i] + NWID + 0.05, NY + NHT / 2, NX[i + 1] - 0.05, NY + NHT / 2, color=INK, alpha=a, lw=2.6)


def tasks(ax, u):
    data = [("Greet the caller.\nAsk how to help.", ["caller_has_order"]),
            ("Tell where the order is.\nAsk if that is all.", ["caller_is_done"]),
            ("Thank the caller.\nSay goodbye.", [])]
    for i, (task, fns) in enumerate(data):
        a = fade(u, 0.5 + 1.0 * i, 0.5)
        txt(ax, NX[i], 3.65, "task", 13, MUTED, alpha=a)
        txt(ax, NX[i], 3.0, task, 15, INK, alpha=a)
        txt(ax, NX[i], 2.1, "tools", 13, MUTED, alpha=a)
        if fns:
            for fn in fns:
                card(ax, NX[i], 1.35, NWID, 0.6, fn, AMBER, size=14, alpha=a, mono=True)
        else:
            txt(ax, NX[i], 1.65, "none", 15, MUTED, alpha=a)


def s3(ax, u):
    # token travels greet -> order_help, with the return line
    txt(ax, 8.0, 6.4, "return {...}, order_help_node()", 19, AMBER, "center", mono=True, alpha=fade(u, 0.2, 0.4))
    txt(ax, 8.0, 5.95, "result for the AI  +  the next node", 15, MUTED, "center", alpha=fade(u, 0.5, 0.4))
    card(ax, NX[0], 1.35, NWID, 0.6, "caller_has_order", AMBER, size=14, mono=True,
         alpha=1.0)
    txt(ax, NX[0], 2.1, "tools", 13, MUTED)
    p = prog(u, 1.8, 3.6)
    x = NX[0] + NWID * 0.5 + (NX[1] - NX[0]) * p
    dot(ax, x, NY + NHT + 0.2, AMBER, r=0.17)
    # which node is active
    return 0 if p < 1 else 1


def draw(fig, t):
    ax = stage(fig, "Flows: a call in steps", "Voice Agents Cohort · Session 2 · Notebook 4")
    s, u = scene_of(t, CAPS)
    if s == 0:
        s0(ax, u)
    else:
        active = None
        if s == 3:
            p = prog(u, 1.8, 3.6)
            active = 0 if p < 0.5 else 1
        elif s == 4:
            active = 1
        elif s == 5:
            active = 2
        nodes(ax, u, s)
        if active is not None:
            card(ax, NX[active] - 0.08, NY - 0.08, NWID + 0.16, NHT + 0.16, "", AMBER, bg="none", lw=3.5)
        if s == 1:
            txt(ax, 8.0, 3.0, "greet  ->  order_help  ->  goodbye", 20, MUTED, "center", mono=True,
                alpha=fade(u, 2.4, 0.5))
        elif s == 2:
            tasks(ax, u)
        elif s == 3:
            s3(ax, u)
            card(ax, NX[1], 1.35, NWID, 0.6, "caller_is_done", AMBER, size=14, mono=True, alpha=fade(u, 3.4, 0.5))
            txt(ax, NX[1], 2.1, "new task, new tools", 13, VIOLET, bold=True, alpha=fade(u, 3.4, 0.5))
        elif s == 4:
            a = fade(u, 0.4, 0.5)
            card(ax, 5.2, 1.3, 9.6, 1.8, "", PINK, size=14, alpha=a)
            txt(ax, 5.6, 2.75, "flow_manager.state", 16, PINK, bold=True, alpha=a, mono=True)
            txt(ax, 5.6, 2.2, 'order: {"item": "X200 headphones",', 15, INK, alpha=fade(u, 1.2, 0.5), mono=True)
            txt(ax, 5.6, 1.7, '        "status": "shipped"}', 15, INK, alpha=fade(u, 1.2, 0.5), mono=True)
            arrow(ax, NX[0] + 2.1, NY - 0.1, 7.0, 3.2, color=PINK, alpha=fade(u, 0.8, 0.5))
            txt(ax, 0.6, 2.2, "saved while\nin greet", 14, MUTED, alpha=fade(u, 0.8, 0.5))
            txt(ax, 11.8, 6.15, "still there in order_help", 16, PINK, "center", bold=True, alpha=fade(u, 2.5, 0.5))
        elif s == 5:
            a = fade(u, 0.3, 0.5)
            card(ax, 9.4, 1.6, 6.0, 1.9, "", AMBER, alpha=a)
            txt(ax, 9.7, 3.05, "post_actions=[", 15, AMBER, alpha=a, mono=True)
            txt(ax, 9.7, 2.5, '  {"type": "end_conversation"}', 14, INK, alpha=a, mono=True)
            txt(ax, 9.7, 1.95, "]", 15, AMBER, alpha=a, mono=True)
            b = fade(u, 2.5, 0.5)
            card(ax, 0.6, 1.6, 7.6, 1.2, "bot says goodbye, then the call ends", RED, size=16, alpha=b)
    captions(fig, t, CAPS)


if __name__ == "__main__":
    render(NAME, DUR, draw, title="Flows: a call in steps",
           subtitle="Greet, help, say goodbye: each step with its own focus", accent=VIOLET)
