"""s2v08 · One voice turn: STT -> user_agg -> LLM -> TTS -> output -> assistant_agg, shared LLMContext, overlap."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parent)); from s2a_common import *  # noqa: E401,E702,F403

NAME, DUR = "s2v08_one_voice_turn", 66.0
ST = [0, 17, 31, 40, 50]
CAPS = [(0, "One voice turn: frames flow from stage to stage"),
        (ST[1], "The LLM has no memory: two aggregators share a context"),
        (ST[2], "user_agg adds the caller's words and triggers the LLM"),
        (ST[3], "assistant_agg saves what the bot actually said"),
        (ST[4], "TTS starts on the first sentence: overlap = fast")]
STAGES = [("STT", TEAL, TEAL_BG), ("user_agg", PINK, PINK_BG), ("LLM", VIOLET, VIOLET_BG), ("TTS", AMBER, AMBER_BG),
          ("output", INK, SLATE_BG), ("assistant_agg", PINK, PINK_BG)]
GAPS = ["Transcription\nFrame", "LLMContext", "LLMText\nFrame", "TTSAudioRaw\nFrame", "BotStopped\nSpeaking"]
BW, GAP, BY = 2.15, 0.42, 5.45
BX = [0.5 + (BW + GAP) * i for i in range(6)]
CXS = [x + BW / 2 for x in BX]
GX = [x + BW + GAP / 2 for x in BX[:5]]


def row(ax, glow=(), gaps_alpha=None, a=1.0):
    for i, ((n, c, bg), x) in enumerate(zip(STAGES, BX)):
        g = i in glow
        box(ax, x, BY, BW, 0.8, n, fc=bg if g else SLATE_BG, ec=c, color=c, size=13 if len(n) > 10 else 15, alpha=a, lw=3.2 if g else 1.8)
        if i < 5:
            arrow(ax, x + BW + 0.03, BY + 0.4, x + BW + GAP - 0.03, BY + 0.4, color=MUTED, alpha=a, lw=1.8, head=9)
    for i, (g, x) in enumerate(zip(GAPS, GX)):
        al = 1.0 if gaps_alpha is None else gaps_alpha[i]
        T(ax, x, 4.75, g, 13, INK, bold=True, alpha=al * a)
    T(ax, 0.5 + BW / 2, 6.5, "voice in", 13, MUTED, alpha=a)


def context_box(ax, a, msgs=()):
    box(ax, 2.0, 0.7, 12.9, 2.5, "", fc=PINK_BG, ec=PINK, lw=2.4, alpha=a)
    T(ax, 8.45, 2.85, "LLMContext: the conversation so far", 17, PINK, bold=True, alpha=a)
    for k, (txt, al) in enumerate(msgs):
        T(ax, 2.6, 2.1 - 0.6 * k, txt, 16, INK, "left", True, al, family=MONO)


def s0(ax, lt):
    gp = []
    x = lerp(0.2, 15.8, clamp((lt - 1.0) / 14.0))
    for g in GX:
        gp.append(fade(lt, 1.0 + 14.0 * (g - 0.2) / 15.6 - 0.2, 0.4))
    glow = [i for i, c in enumerate(CXS) if abs(x - c) < BW / 2 + 0.1]
    row(ax, glow, gp)
    kind = SYS if x < 0.5 + BW + GAP else DAT
    if lt >= 1.0:
        chip(ax, x, BY - 0.2, "", kind, kind, w=0.34, h=0.34, lw=1.0)
    T(ax, 8, 3.0, "each stage: frames in, frames out", 20, INK, bold=True, alpha=fade(lt, 9.0, 0.6))


def s1(ax, lt):
    row(ax, ())
    a = fade(lt, 1.0, 0.5)
    for x in (CXS[1], CXS[5]):
        ax.plot([x, x], [BY, 3.2], color=PINK, lw=2.2, alpha=a, ls=(0, (4, 3)), zorder=0)
    context_box(ax, a)
    T(ax, 2.6, 2.0, "shared by user_agg and assistant_agg", 16, MUTED, "left", alpha=fade(lt, 4.0, 0.5))
    T(ax, 8.45, 1.1, "the LLM itself forgets everything between calls", 16, RED, bold=True, alpha=fade(lt, 8.0, 0.5))


def s2(ax, lt):
    row(ax, (1, 2))
    for x in (CXS[1], CXS[5]):
        ax.plot([x, x], [BY, 3.2], color=PINK, lw=2.2, ls=(0, (4, 3)), zorder=0, alpha=0.6)
    context_box(ax, 1.0, [('user: "can I get a sandwich?"', fade(lt, 1.5, 0.5))])
    b = fade(lt, 4.0, 0.5)
    arrow(ax, CXS[1] + 1.0, BY + 0.4, CXS[2] - 1.0, BY + 0.4, color=PINK, alpha=b, lw=3.0, head=12)
    T(ax, 9.0, 3.9, "adds the words to the context, then tells the LLM: reply now", 15, PINK, bold=True, alpha=b)


def s3(ax, lt):
    row(ax, (5,))
    for x in (CXS[1], CXS[5]):
        ax.plot([x, x], [BY, 3.2], color=PINK, lw=2.2, ls=(0, (4, 3)), zorder=0, alpha=0.6)
    context_box(ax, 1.0, [('user: "can I get a sandwich?"', 1.0), ('assistant: "Sure! What kind?"', fade(lt, 1.5, 0.5))])
    T(ax, 10.0, 3.9, "saves what the bot actually said", 15, PINK, bold=True, alpha=fade(lt, 3.5, 0.5))


X0, SC_ = 3.6, 4.2


def s4(ax, lt):
    row(ax, (2, 3))
    a = fade(lt, 0.3, 0.5)
    T(ax, 0.5, 3.3, "LLM writes", 15, VIOLET, "left", True, a)
    T(ax, 0.5, 2.4, "TTS speaks", 15, AMBER, "left", True, a)
    for y in (3.3, 2.4):
        hline(ax, X0, X0 + 2.8 * SC_, y, GRID, 1, a)
    hline(ax, X0, X0 + 2.8 * SC_, 1.5, INK, 1.4, a)
    for s in range(3):
        ax.plot([X0 + s * SC_] * 2, [1.43, 1.57], color=INK, lw=1.4, alpha=a)
        T(ax, X0 + s * SC_, 1.15, f"{s} s", 13, MUTED, alpha=a)
    T(ax, 15.5, 1.15, "illustrative times", 13, MUTED, "right", alpha=a, style="italic")
    blocks = [(3.3, 0.0, 0.6, VIOLET_BG, VIOLET, "sentence 1"), (3.3, 0.6, 1.3, VIOLET_BG, VIOLET, "sentence 2"),
              (2.4, 0.6, 1.7, AMBER_BG, AMBER, "speaks sentence 1"), (2.4, 1.7, 2.6, AMBER_BG, AMBER, "speaks 2")]
    ph = 2.8 * clamp((lt - 0.6) / 7.0)
    for y, s0_, s1, bg, c, lab in blocks:
        if ph <= s0_:
            continue
        e = min(s1, ph)
        box(ax, X0 + s0_ * SC_, y - 0.2, (e - s0_) * SC_, 0.4, "", fc=bg, ec=c, lw=1.6, r=0.07)
        if ph >= s1:
            T(ax, X0 + (s0_ + s1) / 2 * SC_, y, lab, 13, c, bold=True)
    if 0.6 <= lt <= 7.8:
        ax.plot([X0 + ph * SC_] * 2, [1.5, 3.6], color=INK, lw=2)
    if ph >= 0.6:
        m = fade(lt, 0.6 + 0.6 / 2.8 * 7.0, 0.4)
        ax.plot([X0 + 0.6 * SC_] * 2, [1.5, 3.75], color=PINK, lw=2.2, ls=(0, (4, 3)), alpha=m)
        T(ax, X0 + 0.6 * SC_ + 0.15, 3.95, "TTS starts here: the LLM is still writing", 15, PINK, "left", True, m)
    if ph >= 1.3:
        o = fade(lt, 0.6 + 1.3 / 2.8 * 7.0, 0.4)
        T(ax, 13.9, 3.3, "both working\nat once", 14, INK, bold=True, alpha=o)


def draw(fig, t):
    ax = stage(fig, "One voice turn: the cascade")
    i, lt = scene_of(t, ST)
    [s0, s1, s2, s3, s4][i](ax, lt)
    captions(fig, t, CAPS)


if __name__ == "__main__":
    render(NAME, DUR, draw, title="One voice turn", subtitle="STT, aggregators, LLM, TTS: and a shared memory", accent=VIOLET)
