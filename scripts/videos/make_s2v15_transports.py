"""s2v15: the transport is the ears and mouth at both ends of the pipeline; swap it, keep the pipeline."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parent)); from vb import *  # noqa: E401,E402,F403

NAME = "s2v15_transports"
CAPS = [(0.0, "A real agent needs ears and a mouth"),
        (7.0, "The transport sits at both ends of the pipeline"),
        (14.0, "input(): sound comes in and becomes frames"),
        (22.0, "output(): frames go out as sound, at the right speed"),
        (30.0, "Swap the transport, keep the same pipeline"),
        (39.0, "output() comes before assistant_agg")]
DUR = 46.0

PX = lambda i: 0.35 + i * 2.2
PY, PW, PH = 2.75, 1.85, 0.85
STAGES = [("transport\n.input()", PINK), ("STT", TEAL), ("user_agg", MUTED), ("LLM", VIOLET), ("TTS", AMBER),
          ("transport\n.output()", PINK), ("assistant\n_agg", MUTED)]


def pipeline(ax, u, hl=(), dim_mid=False, appear=0.0):
    for i, (name, col) in enumerate(STAGES):
        a = fade(u, appear + 0.15 * i, 0.4) if appear >= 0 else 1.0
        if dim_mid and i not in hl and i not in (0, 5):
            a *= 0.75
        card(ax, PX(i), PY, PW, PH, name, col, size=13, alpha=a, lw=3.6 if i in hl else 2.0)
        if i < 6:
            arrow(ax, PX(i) + PW + 0.03, PY + PH / 2, PX(i + 1) - 0.03, PY + PH / 2, color=INK, alpha=a, lw=2.0,
                  head=11)


def s0(ax, u):
    pipeline(ax, u, appear=0.2)
    a = fade(u, 2.0, 0.5)
    card(ax, 0.35, 5.0, 3.4, 0.9, "caller speaks", TEAL, size=17, alpha=a)
    arrow(ax, 1.3, 4.95, 1.3, 3.7, color=TEAL, alpha=a, lw=2.6)
    b = fade(u, 3.4, 0.5)
    card(ax, 10.2, 5.0, 3.4, 0.9, "caller hears", AMBER, size=17, alpha=b)
    arrow(ax, 11.9, 3.7, 11.9, 4.95, color=AMBER, alpha=b, lw=2.6)
    txt(ax, 8.0, 1.5, "a browser tab, a phone line, an app: each speaks its own language", 17, INK, "center",
        alpha=fade(u, 4.5, 0.5))


def s1(ax, u):
    pipeline(ax, u, hl=(0, 5), appear=-1)
    a = fade(u, 0.6, 0.5)
    txt(ax, 1.3, 4.4, "ears", 24, PINK, "center", bold=True, alpha=a)
    txt(ax, 11.9, 4.4, "mouth", 24, PINK, "center", bold=True, alpha=fade(u, 1.6, 0.5))
    txt(ax, 8.0, 1.6, "one component, at each end, talks to the outside world", 18, INK, "center",
        alpha=fade(u, 3.0, 0.5))
    txt(ax, 6.5, 4.4, "the middle never knows", 16, MUTED, "center", alpha=fade(u, 4.0, 0.5))


def s2(ax, u):
    pipeline(ax, u, hl=(0,), appear=-1)
    a = fade(u, 0.3, 0.4)
    # sound wiggle at left
    xs_ = np.linspace(0.4, 1.9, 80)
    ax.plot(xs_, 5.3 + 0.35 * np.sin(xs_ * 11 + u * 8) * np.sin(xs_ * 2.2), color=TEAL, lw=2.4, alpha=a)
    txt(ax, 1.15, 4.6, "sound", 15, TEAL, "center", alpha=a)
    p = prog(u, 1.6, 3.2)
    if p > 0:
        x = 2.0 + 2.9 * p
        card(ax, x, 4.15, 3.2, 0.6, "InputAudioRawFrame", DATA, size=14, mono=True, alpha=1.0)
    txt(ax, 8.0, 1.9, "sound in  ->  frames for the pipeline", 20, INK, "center", bold=True, alpha=fade(u, 3.6, 0.5))
    txt(ax, 8.0, 1.3, "frames are what every other processor understands", 16, MUTED, "center", alpha=fade(u, 4.6, 0.5))


def s3(ax, u):
    pipeline(ax, u, hl=(5,), appear=-1)
    p = prog(u, 0.4, 2.0)
    x = 5.5 + 2.5 * p
    card(ax, x, 4.15, 3.0, 0.6, "TTSAudioRawFrame", DATA, size=14, mono=True, alpha=1.0 - 0.8 * prog(u, 2.0, 2.6) if p >= 1 else 1.0)
    a = fade(u, 2.2, 0.5)
    xs_ = np.linspace(11.2, 12.8, 60)
    ax.plot(xs_, 5.3 + 0.3 * np.sin(xs_ * 11 - u * 8), color=AMBER, lw=2.4, alpha=a)
    txt(ax, 12.0, 4.6, "sound", 15, AMBER, "center", alpha=a)
    txt(ax, 8.0, 1.9, "frames out  ->  sound, played at the right speed", 20, INK, "center", bold=True,
        alpha=fade(u, 3.0, 0.5))
    txt(ax, 8.0, 1.3, "it also reports BotStartedSpeakingFrame and BotStoppedSpeakingFrame", 15, MUTED, "center",
        mono=False, alpha=fade(u, 4.2, 0.5))


def s4(ax, u):
    pipeline(ax, u, hl=(), dim_mid=False, appear=-1)
    opts = [("Browser", "SmallWebRTC"), ("Phone", "Twilio WebSocket\n+ serializer"), ("App", "Daily / LiveKit"),
            ("Laptop", "local audio")]
    cur = int(clamp((u - 1.0) / 1.8, 0, 3.99))
    for i, (who, how) in enumerate(opts):
        a = fade(u, 0.3 + 0.2 * i, 0.4)
        on = i == cur and u > 1.0
        card(ax, 0.35 + i * 3.95, 4.45, 3.7, 1.35, "", PINK if on else MUTED, alpha=a * (1.0 if on else 0.6),
             lw=3.2 if on else 1.6)
        txt(ax, 0.35 + i * 3.95 + 1.85, 5.4, who, 17, INK if on else MUTED, "center", bold=True, alpha=a)
        txt(ax, 0.35 + i * 3.95 + 1.85, 4.85, how, 14, PINK if on else MUTED, "center", alpha=a)
    b = fade(u, 1.0, 0.5)
    txt(ax, 1.3, 2.2, "swap this", 15, PINK, "center", bold=True, alpha=b)
    txt(ax, 11.9, 2.2, "swap this", 15, PINK, "center", bold=True, alpha=b)
    txt(ax, 6.6, 2.2, "everything in the middle stays the same", 15, INK, "center", alpha=b)
    txt(ax, 8.0, 1.2, "same agent, different channel", 20, INK, "center", bold=True, alpha=fade(u, 5.0, 0.5))


def s5(ax, u):
    pipeline(ax, u, hl=(5, 6), appear=-1)
    a = fade(u, 0.4, 0.5)
    arrow(ax, PX(5) + PW + 0.03, PY + PH / 2, PX(6) - 0.03, PY + PH / 2, color=PINK, lw=3.2, head=12)
    card(ax, 3.0, 4.6, 10.0, 1.2, "", PINK, alpha=a)
    txt(ax, 8.0, 5.4, "assistant_agg remembers what the bot said", 18, INK, "center", bold=True, alpha=a)
    txt(ax, 8.0, 4.95, "after it was really played to the caller", 16, PINK, "center", alpha=a)
    txt(ax, 8.0, 1.8, "Caller interrupts half-way?  Only the half they heard is saved.", 19, AMBER, "center",
        bold=True, alpha=fade(u, 2.6, 0.5))


def draw(fig, t):
    ax = stage(fig, "Transports: ears and mouth", "Voice Agents Cohort · Session 2 · Notebook 6")
    s, u = scene_of(t, CAPS)
    [s0, s1, s2, s3, s4, s5][s](ax, u)
    captions(fig, t, CAPS)


if __name__ == "__main__":
    render(NAME, DUR, draw, title="Transports: ears and mouth",
           subtitle="How the pipeline meets the outside world", accent=PINK)
