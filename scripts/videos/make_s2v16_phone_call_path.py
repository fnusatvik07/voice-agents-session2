"""s2v16: the path of one phone call: Twilio -> ngrok -> your laptop; HTTP POST, then a WebSocket, via a serializer."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parent)); from vb import *  # noqa: E401,E402,F403

NAME = "s2v16_phone_call_path"
CAPS = [(0.0, "A phone call has to reach your laptop"),
        (7.0, "ngrok gives the laptop a public address"),
        (14.0, "Step 1, HTTP POST: 'a call came in, what now?'"),
        (23.0, "Step 2, a WebSocket carries the audio both ways"),
        (31.0, "The serializer translates the phone's audio"),
        (40.0, "Hang up: the pipeline stops")]
DUR = 47.0

NY, NH = 4.4, 1.1
NODES = [("caller", 0.4, 2.6, "Caller\ndials", TEAL), ("twilio", 4.4, 2.6, "Twilio\nphone number", PINK),
         ("ngrok", 8.6, 2.6, "ngrok\npublic address", AMBER), ("laptop", 12.4, 3.2, "Your laptop\nrunner + bot", VIOLET)]


def N(key):
    return next(n for n in NODES if n[0] == key)


def nodes(ax, u, show=("caller", "twilio", "ngrok", "laptop"), start=0.2, step=0.6, links=True, red=()):
    for i, (key, x, w, name, col) in enumerate(NODES):
        if key not in show:
            continue
        a = fade(u, start + step * i, 0.4) if start >= 0 else 1.0
        card(ax, x, NY, w, NH, name, RED if key in red else col, size=15, alpha=a)
    if links:
        keys = [k for k in ("caller", "twilio", "ngrok", "laptop") if k in show]
        for k1, k2 in zip(keys, keys[1:]):
            a1, a2 = N(k1), N(k2)
            arrow(ax, a1[1] + a1[2] + 0.04, NY + NH / 2, a2[1] - 0.04, NY + NH / 2, color=MUTED, lw=2.0, head=11,
                  alpha=fade(u, start + step * keys.index(k2), 0.4) if start >= 0 else 1.0)


def pill(ax, x, y, w, text, col, alpha=1.0, size=15, mono=True, h=0.75):
    card(ax, x, y, w, h, text, col, size=size, alpha=alpha, mono=mono, bold=False)


def s0(ax, u):
    nodes(ax, u, show=("caller", "twilio", "laptop"), links=False)
    a = fade(u, 2.2, 0.5)
    arrow(ax, 3.05, 4.95, 4.35, 4.95, color=TEAL, alpha=a, lw=2.6)
    arrow(ax, 7.05, 4.95, 12.3, 4.95, color=RED, alpha=fade(u, 3.4, 0.5), lw=2.6)
    txt(ax, 9.7, 5.6, "?", 26, RED, "center", bold=True, alpha=fade(u, 3.4, 0.5))
    txt(ax, 9.7, 4.35, "no public address", 15, RED, "center", bold=True, alpha=fade(u, 4.0, 0.5))
    txt(ax, 8.0, 2.4, "Twilio is on the internet.  Your laptop is not reachable from outside.", 18, INK, "center",
        alpha=fade(u, 5.0, 0.5))


def s1(ax, u):
    nodes(ax, u, start=-1)
    a = fade(u, 0.8, 0.5)
    txt(ax, 9.9, 3.85, "abc123.ngrok-free.app", 14, AMBER, "center", mono=True, alpha=a)
    pill(ax, 4.0, 2.3, 8.0, "ngrok http 7860", AMBER, fade(u, 2.0, 0.5), size=19)
    txt(ax, 8.0, 1.5, "a tunnel from the public address to port 7860 on your laptop", 16, INK, "center",
        alpha=fade(u, 3.4, 0.5))


def s2(ax, u):
    nodes(ax, u, start=-1)
    a = fade(u, 0.3, 0.5)
    txt(ax, 0.5, 3.55, "Step 1", 19, TEAL, bold=True, alpha=a)
    arrow(ax, 0.6, 2.9, 2.0, 2.9, color=TEAL, alpha=a, lw=2.6)
    pill(ax, 2.4, 2.5, 13.0, 'HTTP POST /    "A call came in. What do I do?"', TEAL, a, size=16)
    b = fade(u, 3.0, 0.5)
    arrow(ax, 2.0, 1.5, 0.6, 1.5, color=AMBER, alpha=b, lw=2.6)
    pill(ax, 2.4, 1.1, 13.0, 'reply:  "Stream the audio to wss://abc123.ngrok-free.app/ws"', AMBER, b, size=16)
    txt(ax, 0.5, 0.45, "Twilio asks, the runner answers: a short question and answer", 15, MUTED, alpha=fade(u, 5.0, 0.5))


def s3(ax, u):
    nodes(ax, u, start=-1)
    a = fade(u, 0.3, 0.5)
    txt(ax, 0.5, 3.55, "Step 2", 19, AMBER, bold=True, alpha=a)
    # the open socket, drawn under the nodes so it does not cross any box
    for xx in (5.7, 14.0):
        ax.plot([xx, xx], [NY - 0.02, 3.75], color=MUTED, lw=1.6, alpha=a)
    ax.plot([5.7, 14.0], [3.95, 3.95], color=TEAL, lw=3.5, alpha=a)
    ax.plot([5.7, 14.0], [3.75, 3.75], color=AMBER, lw=3.5, alpha=a)
    for k in range(4):
        p = ((u * 0.4 + k / 4) % 1.0)
        dot(ax, 5.7 + 8.3 * p, 3.95, TEAL, alpha=a)
        dot(ax, 14.0 - 8.3 * p, 3.75, AMBER, alpha=a)
    pill(ax, 2.4, 2.5, 13.0, "WebSocket  wss://.../ws   audio both ways, 20 ms at a time", AMBER, fade(u, 1.0, 0.5), size=16)
    txt(ax, 0.5, 1.4, "It stays open for the whole call, until someone hangs up.", 18, INK,
        alpha=fade(u, 3.4, 0.5), bold=True)
    txt(ax, 0.5, 0.75, "The runner then creates a new pipeline for this call.", 15, MUTED, alpha=fade(u, 4.6, 0.5))


def s4(ax, u):
    cols = 4.3
    rows = [(4.2, "Twilio sends", "8,000 Hz, mu-law\n1 byte per sample\n160 bytes per 20 ms", "Pipeline hears", "16,000 Hz, 16-bit PCM\n2 bytes per sample\n640 bytes per 20 ms", TEAL, 0.3),
            (1.7, "Pipeline speaks", "24,000 Hz, 16-bit PCM\n2 bytes per sample", "Twilio gets", "8,000 Hz, mu-law\n1 byte per sample", AMBER, 3.6)]
    for y, h1, t1, h2, t2, col, t0 in rows:
        a = fade(u, t0, 0.5)
        card(ax, 0.5, y, cols, 2.0, "", col, alpha=a)
        txt(ax, 0.5 + cols / 2, y + 1.68, h1, 15, col, "center", bold=True, alpha=a)
        txt(ax, 0.5 + cols / 2, y + 0.8, t1, 14, INK, "center", alpha=a)
        b = fade(u, t0 + 0.8, 0.5)
        card(ax, 5.85, y + 0.5, 4.3, 1.0, "TwilioFrame\nSerializer", PINK, size=16, alpha=b, mono=True)
        arrow(ax, 4.85, y + 1.0, 5.8, y + 1.0, color=INK, alpha=b, lw=2.4)
        arrow(ax, 10.2, y + 1.0, 11.15, y + 1.0, color=INK, alpha=b, lw=2.4)
        c = fade(u, t0 + 1.4, 0.5)
        card(ax, 11.2, y, cols, 2.0, "", VIOLET, alpha=c)
        txt(ax, 11.2 + cols / 2, y + 1.68, h2, 15, VIOLET, "center", bold=True, alpha=c)
        txt(ax, 11.2 + cols / 2, y + 0.8, t2, 14, INK, "center", alpha=c)


def s5(ax, u):
    a = fade(u, 0.3, 0.4)
    nodes(ax, u, start=-1, red=("caller",) if u > 0.6 else ())
    txt(ax, 1.7, 3.85, "hangs up", 16, RED, "center", bold=True, alpha=fade(u, 0.6, 0.4))
    pill(ax, 2.4, 2.6, 13.0, "on_client_disconnected  ->  runner.cancel()", RED, fade(u, 1.8, 0.5), size=17)
    txt(ax, 0.5, 1.6, "The WebSocket closes, the pipeline stops, the call is over.", 18, INK, bold=True,
        alpha=fade(u, 3.2, 0.5))
    txt(ax, 0.5, 0.9, "The next caller gets a brand new pipeline.", 15, MUTED, alpha=fade(u, 4.4, 0.5))


def draw(fig, t):
    ax = stage(fig, "A phone call, step by step", "Voice Agents Cohort · Session 2 · Notebook 6")
    s, u = scene_of(t, CAPS)
    [s0, s1, s2, s3, s4, s5][s](ax, u)
    captions(fig, t, CAPS)


if __name__ == "__main__":
    render(NAME, DUR, draw, title="A phone call, step by step",
           subtitle="From a phone ringing to your agent answering", accent=PINK)
