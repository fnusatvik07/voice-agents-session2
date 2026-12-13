"""s2v07 · What is a service: a processor holding one open WebSocket to an AI company (AssemblyAI STT example)."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parent)); from s2a_common import *  # noqa: E401,E702,F403

NAME, DUR = "s2v07_what_is_a_service", 60.0
ST = [0, 9, 22, 35, 49]
CAPS = [(0, "AI models run on other companies' computers"),
        (ST[1], "A service = a processor + one open WebSocket"),
        (ST[2], "Audio goes out as it arrives: a frame every 0.1 s"),
        (ST[3], "Answers stream back as new frames"),
        (ST[4], "Swap companies: change one line")]
SX0, SX1 = 8.0, 11.6          # the connection between service and company


def s0(ax, lt):
    a = fade(lt, 0.2, 0.5)
    box(ax, 0.5, 1.9, 4.8, 3.7, "your agent", fc=SLATE_BG, ec=INK, size=20, alpha=a, lw=2.4)
    cos = [("AssemblyAI", "listens", TEAL, TEAL_BG, 5.0), ("OpenAI", "thinks", VIOLET, VIOLET_BG, 3.75),
           ("Cartesia", "speaks", AMBER, AMBER_BG, 2.5)]
    for k, (n, job, c, bg, y) in enumerate(cos):
        b = fade(lt, 1.0 + 1.4 * k, 0.5)
        box(ax, 10.3, y - 0.45, 5.2, 0.9, f"{n}  ({job})", fc=bg, ec=c, size=17, alpha=b, lw=2.2)
        arrow(ax, 5.4, 3.75 + 0.3 * (1 - k), 10.2, y, color=RED, alpha=b * 0.85, lw=1.8)
    T(ax, 7.6, 6.0, "their computers, not yours", 15, MUTED, alpha=fade(lt, 1.0, 0.5))
    T(ax, 8, 1.2, "3 companies = 3 different APIs and message formats", 18, RED, bold=True, alpha=fade(lt, 6.0, 0.5))


def base(ax, a=1.0, company="AssemblyAI"):
    chip(ax, 1.5, 3.6, "your\npipeline", MUTED, SLATE_BG, 15, w=2.2, h=1.1, alpha=a, tc=INK)
    arrow(ax, 2.7, 3.6, 3.1, 3.6, color=MUTED, alpha=a)
    box(ax, 3.2, 2.8, 4.8, 1.6, "AssemblyAISTTService\n(a processor)", fc=CARD, ec=INK, size=16, alpha=a, lw=2.4)
    box(ax, SX1, 2.6, 4.0, 2.0, f"{company}\nthe company's\ncomputers", fc=SLATE_BG, ec=TEAL, color=TEAL, size=16, alpha=a, lw=2.4)
    for y in (4.1, 3.1):
        hline(ax, SX0, SX1, y, MUTED, 2.0, a)
    T(ax, 9.8, 5.45, "WebSocket: one open connection", 17, INK, bold=True, alpha=a)
    T(ax, 9.8, 5.0, "for the whole call", 15, MUTED, alpha=a)
    arrow(ax, 9.8, 4.85 - 0.0, 9.8, 4.45 - 0.0, color=MUTED, alpha=a * 0.0)


def s1(ax, lt):
    base(ax, fade(lt, 0.2, 0.6))
    T(ax, 5.6, 1.7, "to the rest of the pipeline it is just a processor:", 17, INK, alpha=fade(lt, 7.0, 0.5))
    T(ax, 5.6, 1.1, "frames in, frames out", 22, INK, bold=True, alpha=fade(lt, 8.5, 0.5))


def s2(ax, lt):
    base(ax)
    T(ax, 9.8, 4.55 + 0.0, "", 13)
    for k in range(5):
        pos = (lt * 1.9 + k * 0.72) % 3.0 + 0.3
        chip(ax, SX0 + pos, 4.1, "", SYS, SYS, w=0.34, h=0.34, lw=1.0)
    T(ax, 3.2, 1.6, "InputAudioRawFrame  every 0.1 s", 19, SYS, "left", True, family=MONO)
    T(ax, 3.2, 0.95, "sent straight away: it never waits for the caller to finish", 16, MUTED, "left",
      alpha=fade(lt, 4.0, 0.5))


def s3(ax, lt):
    base(ax)
    for k in range(5):
        pos = (lt * 1.9 + k * 0.72) % 3.0 + 0.3
        chip(ax, SX1 - pos, 3.1, "", DAT, DAT, w=0.34, h=0.34, lw=1.0)
    for k in range(3):                               # the incoming audio keeps going too
        pos = (lt * 1.9 + k * 1.2) % 3.0 + 0.3
        chip(ax, SX0 + pos, 4.1, "", SYS, SYS, w=0.34, h=0.34, lw=1.0, alpha=0.5)
    items = [('InterimTranscriptionFrame\n"I scream"', DAT, DAT_BG, "a guess"),
             ('InterimTranscriptionFrame\n"ice cream"', DAT, DAT_BG, "a better guess"),
             ('TranscriptionFrame\n"ice cream"', DAT, DAT, "the final words")]
    for k, ((lab, c, bg, note), x) in enumerate(zip(items, [2.6, 8.0, 13.4])):
        a = fade(lt, 1.0 + 3.5 * k, 0.5)
        chip(ax, x, 1.45, lab, c, bg, 13, w=4.5, h=0.95, alpha=a, tc=PAPER if bg == DAT else None)
        T(ax, x, 0.62, note, 14, MUTED, alpha=a)
        if k:
            arrow(ax, x - 2.6, 1.45, x - 2.3, 1.45, color=MUTED, alpha=a, lw=1.6, head=9)


def s4(ax, lt):
    a = fade(lt, 0.3, 0.5)
    swap = prog(lt, 4.5, 5.5)
    T(ax, 0.8, 5.5, "the only line that changes:", 17, MUTED, "left", alpha=a)
    box(ax, 0.8, 3.9, 11.0, 1.0, "", fc=SLATE_BG, ec=GRID, lw=1.6, alpha=a)
    T(ax, 1.2, 4.4, "stt = AssemblyAISTTService(api_key=...)", 18, INK if swap < 0.5 else MUTED, "left", True, a,
      family=MONO)
    if swap > 0.5:
        hline(ax, 1.2, 8.8, 4.4, RED, 2.5)
    b = fade(lt, 5.0, 0.5)
    box(ax, 0.8, 2.5, 11.0, 1.0, "", fc=SLATE_BG, ec=SYS, lw=2.2, alpha=b)
    T(ax, 1.2, 3.0, "stt = DeepgramSTTService(api_key=...)", 18, SYS, "left", True, b, family=MONO)
    chip(ax, 14.0, 4.4, "AssemblyAI" if swap < 0.5 else "Deepgram", TEAL, TEAL_BG, 17, w=3.0, h=0.9)
    T(ax, 8, 1.3, "the rest of the pipeline does not change", 20, INK, bold=True, alpha=fade(lt, 8.0, 0.5))


def draw(fig, t):
    ax = stage(fig, "What is a service?")
    i, lt = scene_of(t, ST)
    [s0, s1, s2, s3, s4][i](ax, lt)
    captions(fig, t, CAPS)


if __name__ == "__main__":
    render(NAME, DUR, draw, title="What is a service?", subtitle="A processor with one open line to an AI company", accent=TEAL)
