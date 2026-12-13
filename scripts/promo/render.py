"""Build the ~2 minute Session 2 intro video: PIL frames + numpy audio -> mp4 (ffmpeg).

Same approach as Session 1's scripts/promo/render.py, now driven by voiceover.json.

    uv run python scripts/promo/render.py                  # draft -> assets/videos/session2_intro_DRAFT.mp4
    uv run python scripts/promo/render.py --final          # -> assets/videos/session2_intro.mp4
    uv run python scripts/promo/render.py --placeholder    # force the "call goes here" card
    uv run python scripts/promo/render.py --frames-only 6  # just write 6 preview frames (fast, no audio)

The call segment (video seconds 8..~50) has two modes:
  * REAL  : WORK/call/{recording.wav, caller.wav, agent.wav, call.json, captions.json}   (fetch_recording.py)
            WORK/dash/{frames/, meta.json, state.json}                                    (record_dashboard.py)
            Dashboard frames and both voices are aligned on the wall clock; silences are trimmed;
            captions come from the transcript; badges mark the filler, the interruption and the return.
  * PLACEHOLDER (when those files are missing): a "call goes here" card over a dashboard screenshot, with silence.

Timeline:  A hook ~8 s | B the call ~42 s | C how it works ~35 s | D what you'll learn ~25 s | E call to action ~10 s.
Scenes C, D, E last as long as their voice-over needs, so the total lands near 2 minutes.
"""
import argparse, bisect, hashlib, json, math, multiprocessing as mp, re, subprocess, wave
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from common import CHROME, ROOT, WORK, load_env

HERE = Path(__file__).parent
FPS, W, H, SR = 30, 1920, 1080, 48000
FONTS = Path.home() / "Library/Fonts"
def font(weight, size): return ImageFont.truetype(str(FONTS / f"Poppins-{weight}.otf"), size)
# the Session 1 look: near-black background, warm white text, blue / green / orange / violet accents
BG, INK, MUTED = (14, 14, 17), (242, 240, 234), (150, 150, 160)
BLUE, GREEN, ORANGE, VIOLET = (61, 165, 255), (166, 226, 46), (255, 107, 44), (185, 140, 255)
ACCENTS = [BLUE, GREEN, ORANGE, VIOLET, BLUE]
ease = lambda x: max(0.0, min(1.0, x)) ** 2 * (3 - 2 * max(0.0, min(1.0, x)))
mix_c = lambda c, a: tuple(int(BG[j] + (c[j] - BG[j]) * a) for j in range(3))   # colour faded from the background

SCRIPT = json.load(open(HERE / "voiceover.json"))
VO_DIR = WORK / "vo"; VO_DIR.mkdir(exist_ok=True)
DIAG_DIR = WORK / "diagrams"; DIAG_DIR.mkdir(exist_ok=True)
OUT = WORK / "out"; OUT.mkdir(exist_ok=True)


# ------------------------------------------------------------------ 1. voice-over (OpenAI gpt-4o-mini-tts, Cedar)
def read_mono(path):
    with wave.open(str(path)) as w:
        sr, ch = w.getframerate(), w.getnchannels()
        a = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, ch)[:, 0].astype(np.float32) / 32768
    return sr, a


def resample(a, sr, to=SR):
    if sr == to: return a
    n = int(len(a) * to / sr)
    return np.interp(np.arange(n) * sr / to, np.arange(len(a)), a).astype(np.float32)


def voice_clip(line_id, text):
    """The spoken line as 48 kHz mono samples, silence trimmed. Cached by the text, so edits cost one API call."""
    tts = SCRIPT["tts"]
    key = hashlib.sha1((text + tts["instructions"] + tts["voice"] + tts["model"]).encode()).hexdigest()[:8]
    path = VO_DIR / f"{line_id}_{key}.wav"
    if not path.exists():
        load_env()
        from openai import OpenAI
        with OpenAI().audio.speech.with_streaming_response.create(
                model=tts["model"], voice=tts["voice"], input=text, instructions=tts["instructions"],
                response_format="wav") as r:
            r.stream_to_file(path)
    sr, a = read_mono(path)
    a = resample(a, sr)
    loud = np.where(np.abs(a) > 0.01)[0]
    return a[max(0, loud[0] - int(0.05 * SR)): loud[-1] + int(0.15 * SR)] if len(loud) else a


# ------------------------------------------------------------------ 2. diagrams: SVG -> PNG with headless Chrome
def diagram_png(name):
    svg = ROOT / "assets/diagrams" / f"{name}.svg"
    png = DIAG_DIR / f"{name}.png"
    if not png.exists():
        m = re.search(r'width="(\d+)" height="(\d+)"', svg.read_text()[:300])
        w, h = int(m.group(1)), int(m.group(2))
        subprocess.run([CHROME, "--headless=new", "--hide-scrollbars", "--force-device-scale-factor=2",
                        f"--window-size={w},{h}", f"--screenshot={png}", f"file://{svg}"],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return Image.open(png).convert("RGB")


# ------------------------------------------------------------------ 3. the call: real data or a placeholder
def sentences(text):
    return [s for s in re.split(r"(?<=[.!?])\s+", text.strip()) if s]


def load_call(force_placeholder):
    """Returns a dict describing the call scene (mode, duration, segments, captions, badges, frame source)."""
    call_dir, dash_dir = WORK / "call", WORK / "dash"
    real = (not force_placeholder and (call_dir / "caller.wav").exists() and (dash_dir / "meta.json").exists()
            and (call_dir / "call.json").exists())
    if not real:
        shot = next(iter(sorted((WORK / "dash_test" / "frames").glob("*.jpg"))[len(list((WORK / "dash_test" / "frames").glob("*.jpg"))) // 2:]), None) \
            if (WORK / "dash_test" / "frames").exists() else None
        return {"mode": "placeholder", "dur": float(SCRIPT["call"]["placeholder_seconds"]), "shot": shot}

    meta, dmeta = json.load(open(call_dir / "call.json")), json.load(open(dash_dir / "meta.json"))
    caps = json.load(open(call_dir / "captions.json")) if (call_dir / "captions.json").exists() else []
    state = json.load(open(dash_dir / "state.json")) if (dash_dir / "state.json").exists() else {"live": []}
    rec0 = meta["rec_start_epoch"] + SCRIPT["call"].get("offset", 0.0)
    sr_c, caller = read_mono(call_dir / "caller.wav"); _, agent = read_mono(call_dir / "agent.wav")
    total = len(caller) / sr_c

    # which call in the dashboard state is ours: the one that started closest to the recording
    calls = [c for c in state["live"] if c.get("started")]
    mine = min(calls, key=lambda c: abs(c["started"] - rec0)) if calls else None
    badges = []            # (rec seconds start, end, text, colour)
    if mine:
        for t in mine["tools"]:
            r = t["ts"] - rec0
            if t["name"] == "create_return":
                badges.append((r, r + 5.5, "RETURN CREATED  ·  a new row in the Database", GREEN))
            elif t["name"] not in ("caller_is_done", "transfer_to_human"):
                badges.append((r, r + 3.0, f"TOOL CALL  ·  {t['name']}()  reads the database", VIOLET))
        badges += [(t - rec0 - 0.3, t - rec0 + 2.6, "INTERRUPTED  ·  the agent stops mid-sentence", ORANGE)
                   for t in mine.get("interruption_log", [])]
    agent_caps = [c for c in caps if c["who"] == "agent"]
    for c in agent_caps:
        if re.search(r"let me check|checking that", c["text"], re.I):
            badges.append((c["start"], c["end"] + 1.2, "FILLER  ·  spoken while the tool runs", BLUE))
    if mine and not mine.get("interruption_log"):          # no event: guess from overlapping speech
        for c in caps:
            if c["who"] == "caller" and any(a["start"] < c["start"] < a["end"] - 0.3 for a in agent_caps):
                badges.append((c["start"] - 0.3, c["start"] + 2.4, "INTERRUPTED  ·  the agent stops mid-sentence", ORANGE))
    badges.sort()

    # captions: one line per sentence, time split by length
    lines = []
    for c in caps:
        ss = sentences(c["text"]); n = sum(len(s) for s in ss) or 1; t = c["start"]
        for s in ss:
            d = (c["end"] - c["start"]) * len(s) / n
            lines.append((t, t + d, c["who"], s)); t += d

    # alignment check: the dashboard publishes a caller's words shortly AFTER they stop talking (~0.3 to 1.5 s)
    if mine:
        gaps = []
        for u in [t for t in mine.get("transcript", []) if t["who"] == "caller"]:
            ends = [c["end"] for c in caps if c["who"] == "caller" and c["end"] <= u["ts"] - rec0 + 2]
            if ends: gaps.append(u["ts"] - rec0 - ends[-1])
        if gaps: print(f"alignment check: caller words reach the dashboard {np.median(gaps):.1f}s after the voice stops (expect 0.3 to 1.5; "
                       f"if far off, set \"offset\" in voiceover.json call by that difference)")

    # which parts of the recording to show
    segs = SCRIPT["call"]["cuts"]
    if not segs:
        from fetch_recording import speech_segments
        talk = sorted(speech_segments(caller, sr_c) + speech_segments(agent, sr_c))
        for pad, gap in ((0.35, 1.3), (0.25, 0.9), (0.2, 0.6)):
            segs = []
            for s, e in talk:
                s, e = max(0, s - pad), min(total, e + pad)
                if segs and s - segs[-1][1] < gap: segs[-1][1] = max(segs[-1][1], e)
                else: segs.append([s, e])
            if sum(e - s for s, e in segs) <= SCRIPT["call"]["target_seconds"]: break
    plan, v = [], 0.0
    for s, e in segs:
        plan.append((v, s, e)); v += e - s
    print(f"call: using {len(plan)} stretches of the recording, {v:.1f}s in the video (target {SCRIPT['call']['target_seconds']}s)")

    frames = sorted((dash_dir / "frames").glob("*.jpg"))
    return {"mode": "real", "dur": v, "plan": plan, "rec0": rec0, "lines": lines, "badges": badges,
            "frames": frames, "ftimes": dmeta["frames"], "caller": caller, "agent": agent, "sr": sr_c}


# ------------------------------------------------------------------ 4. the timeline
def build_timeline(call):
    A = 8.0
    t = A
    tl = {"A": (0.0, A), "B": (t, t + call["dur"])}
    t += call["dur"]
    vo, beats = {}, {}                                         # voice-over clips, and when each one starts
    def add(line_id, text, at):
        vo[line_id] = voice_clip(line_id, text); beats[line_id] = at
    # C: one diagram per line
    c0 = t; C = []
    for item in SCRIPT["how"]:
        add(item["id"], item["text"], t + 0.4)
        d = max(6.0, len(vo[item["id"]]) / SR + 1.4)
        C.append((t, t + d, item)); t += d
    tl["C"] = (c0, t)
    # D: intro, then one card per line
    d0 = t; L = SCRIPT["learn"]
    add("d0", L["intro"], t + 0.3); t += max(2.6, len(vo["d0"]) / SR + 0.6)
    D = []
    for i, card in enumerate(L["cards"]):
        add(card["id"], card["text"], t + 0.15)
        d = len(vo[card["id"]]) / SR + 0.4
        D.append((t, t + d, i)); t += d
    t += 0.5; tl["D"] = (d0, t)
    # E: call to action
    add(SCRIPT["cta"]["id"], SCRIPT["cta"]["text"], t + 0.8)
    e = max(8.5, len(vo[SCRIPT["cta"]["id"]]) / SR + 2.6)
    tl["E"] = (t, t + e)
    return tl, C, D, vo, beats, t + e


# ------------------------------------------------------------------ 5. drawing helpers
def text(d, xy, s, f, fill=INK, anchor="la"): d.text(xy, s, font=f, fill=fill, anchor=anchor)
def fade(img, a): return Image.blend(Image.new("RGB", img.size, BG), img, max(0.0, min(1.0, a)))
def pill(d, xy, s, col, f, fg=(20, 12, 6)):
    x, y = xy; tw = d.textlength(s, font=f)
    d.rounded_rectangle((x, y, x + tw + 40, y + 56), 28, fill=col); text(d, (x + 20, y + 28), s, f, fg, "lm")
    return tw + 40
def wrap(d, s, f, maxw):
    lines, cur = [], ""
    for word in s.split():
        if d.textlength((cur + " " + word).strip(), font=f) <= maxw: cur = (cur + " " + word).strip()
        else: lines.append(cur); cur = word
    return lines + [cur] if cur else lines
def glow(color, cx, cy, r, alpha=0.35):
    """A soft radial light, as an RGBA layer (used as a quiet background)."""
    yy, xx = np.mgrid[0:H, 0:W]
    a = np.clip(1 - np.hypot(xx - cx, yy - cy) / r, 0, 1) ** 2 * alpha
    layer = np.zeros((H, W, 4), np.uint8); layer[..., :3] = color; layer[..., 3] = (a * 255).astype(np.uint8)
    return Image.fromarray(layer, "RGBA")
_bg_cache = {}
def backdrop(kind):
    if kind not in _bg_cache:
        im = Image.new("RGBA", (W, H), BG + (255,))
        spots = {"hook": [(ORANGE, 520, 540, 800, 0.30), (BLUE, 1500, 300, 700, 0.14)],
                 "plain": [(BLUE, 1700, 100, 900, 0.10), (ORANGE, 100, 1000, 800, 0.08)],
                 "cta": [(ORANGE, 400, 700, 900, 0.30), (BLUE, 1600, 250, 800, 0.22), (VIOLET, 1000, 1100, 700, 0.15)]}[kind]
        for c, x, y, r, a in spots: im = Image.alpha_composite(im, glow(c, x, y, r, a))
        _bg_cache[kind] = im.convert("RGB")
    return _bg_cache[kind].copy()


# ------------------------------------------------------------------ 6. scene A: the hook (phone rings, someone answers)
RINGS = [(0.5, 1.7), (2.1, 3.3)]; PICKUP = 3.5
def scene_a(t, T):
    img = backdrop("hook"); d = ImageDraw.Draw(img, "RGBA")
    cx, cy = 520, 540
    ringing = any(a <= t < b for a, b in RINGS)
    if ringing:                                                # expanding rings around the phone
        for k in range(3):
            ph = ((t * 1.6) + k / 3) % 1
            d.ellipse((cx - 190 - 230 * ph, cy - 330 - 230 * ph, cx + 190 + 230 * ph, cy + 330 + 230 * ph), outline=ORANGE + (int(150 * (1 - ph)),), width=4)
    # the phone (a little shake while it rings)
    shake = math.sin(t * 60) * 3 if ringing else 0
    x0, y0, x1, y1 = cx - 170 + shake, cy - 300, cx + 170 + shake, cy + 300
    d.rounded_rectangle((x0, y0, x1, y1), 46, fill=(24, 24, 30), outline=(90, 90, 105), width=4)
    d.rounded_rectangle((x0 + 18, y0 + 18, x1 - 18, y1 - 18), 32, fill=(18, 18, 22))
    answered = t >= PICKUP
    text(d, (cx + shake, y0 + 100), "Acme Electronics", font("SemiBold", 30), INK, "mm")
    text(d, (cx + shake, y0 + 145), f"{int(t - PICKUP) // 60:02d}:{int(max(0, t - PICKUP)) % 60:02d}" if answered else "incoming call", font("Medium", 24), GREEN if answered else MUTED, "mm")
    if answered:                                               # a voice waveform once the call is answered
        for i in range(21):
            h = 14 + 70 * abs(math.sin(t * 7 + i * 0.7)) * abs(math.sin(i * 0.35 + 1)) * ease((t - PICKUP) / 0.4)
            xx = cx + shake - 150 + i * 15
            d.rounded_rectangle((xx, cy - h / 2 + 20, xx + 8, cy + h / 2 + 20), 4, fill=ORANGE)
        d.ellipse((cx + shake - 36, y1 - 130, cx + shake + 36, y1 - 58), fill=(220, 60, 60)); text(d, (cx + shake, y1 - 94), "end", font("SemiBold", 20), INK, "mm")
    else:
        d.ellipse((cx + shake - 36 - 80, y1 - 130, cx + shake + 36 - 80, y1 - 58), fill=(220, 60, 60))
        d.ellipse((cx + shake - 36 + 80, y1 - 130, cx + shake + 36 + 80, y1 - 58), fill=(60, 190, 100))
    # the two lines of text
    h = SCRIPT["hook"]
    a1, a2 = ease((t - 0.9) / 0.5), ease((t - 4.1) / 0.5)
    for i, (s, a, y) in enumerate(((h["line1"], a1, 400), (h["line2"], a2, 640))):
        for j, ln in enumerate(wrap(d, s, font("Bold", 84), 900)):
            text(d, (880, y + j * 100 + int((1 - a) * 26)), ln, font("Bold", 84), (INK if i == 0 else ORANGE) + (int(255 * a),))
    return fade(img, min(ease(t / 0.3), ease((T - t) / 0.4)))


# ------------------------------------------------------------------ 7. scene B: the call
WIN_W, WIN_H = 1296, 810
WIN = ((W - WIN_W) // 2, 92, (W - WIN_W) // 2 + WIN_W, 92 + WIN_H)
def dashboard_card(shot, dim=0.0):
    base = backdrop("plain"); d = ImageDraw.Draw(base)
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(sh).rounded_rectangle((WIN[0] + 4, WIN[1] + 16, WIN[2] + 4, WIN[3] + 16), 22, fill=(0, 0, 0, 170))
    sh = sh.filter(ImageFilter.GaussianBlur(18)); base.paste(sh, (0, 0), sh)
    if shot is not None:
        im = shot.convert("RGB").resize((WIN_W, WIN_H), Image.LANCZOS)
        if dim: im = Image.blend(im, Image.new("RGB", im.size, BG), dim)
        mask = Image.new("L", im.size, 0); ImageDraw.Draw(mask).rounded_rectangle((0, 0, *im.size), 18, fill=255)
        base.paste(im, WIN[:2], mask)
    return base

def caption_bar(img, who, s, t_in):
    """Big clean caption at the bottom: a coloured speaker tag and up to two lines of text."""
    d = ImageDraw.Draw(img, "RGBA"); f = font("Medium", 46)
    lines = wrap(d, s, f, 1560)[:2]
    col = BLUE if who == "caller" else ORANGE
    h = 56 + 58 * len(lines) + 14
    y0 = H - 22 - h
    a = ease(t_in / 0.15)
    d.rounded_rectangle((170, y0, W - 170, H - 22), 26, fill=(14, 14, 17, int(238 * a)), outline=col + (int(255 * a),), width=3)
    text(d, (214, y0 + 36), "CALLER" if who == "caller" else "AGENT", font("SemiBold", 22), col, "lm")
    for i, ln in enumerate(lines): text(d, (214, y0 + 56 + 29 + i * 58), ln, f, INK, "lm")

def badge(img, s, col):
    d = ImageDraw.Draw(img, "RGBA"); f = font("SemiBold", 28)
    tw = d.textlength(s, font=f)
    d.rounded_rectangle((WIN[0], 20, WIN[0] + tw + 44, 76), 28, fill=col + (255,)); text(d, (WIN[0] + 22, 48), s, f, (20, 12, 6), "lm")

def scene_b_placeholder(t, T, call):
    shot = Image.open(call["shot"]) if call.get("shot") else None
    img = dashboard_card(shot, dim=0.55); d = ImageDraw.Draw(img, "RGBA")
    cx, cy = W // 2, WIN[1] + WIN_H // 2
    d.rounded_rectangle((cx - 560, cy - 190, cx + 560, cy + 190), 36, fill=(14, 14, 17, 245), outline=ORANGE + (255,), width=4)
    text(d, (cx, cy - 95), "THE REAL CALL GOES HERE", font("Bold", 62), INK, "mm")
    text(d, (cx, cy - 15), "placeholder: draft render without the recording", font("Medium", 32), MUTED, "mm")
    text(d, (cx, cy + 45), "live dashboard footage + both voices + big captions", font("Medium", 32), MUTED, "mm")
    d.rounded_rectangle((cx - 460, cy + 120, cx + 460, cy + 134), 7, fill=(60, 60, 70, 255))
    d.rounded_rectangle((cx - 460, cy + 120, cx - 460 + 920 * t / T, cy + 134), 7, fill=ORANGE + (255,))
    caption_bar(img, "caller", "Where is my order 1042?", 1)           # shows what the real captions will look like
    return fade(img, min(ease(t / 0.3), ease((T - t) / 0.3)))

def rec_time(call, t):
    for v, s, e in call["plan"]:
        if v <= t < v + (e - s): return s + t - v
    return call["plan"][-1][2]

def scene_b_real(t, T, call):
    r = rec_time(call, t)
    i = max(0, bisect.bisect_right(call["ftimes"], call["rec0"] + r) - 1)
    img = dashboard_card(Image.open(call["frames"][i]))
    act = [b for b in call["badges"] if b[0] <= r < b[1]]
    if act: b = max(act, key=lambda b: (b[3] != VIOLET, b[0])); badge(img, b[2], b[3])   # filler / interruption / return beat plain tool badges
    for s, e, who, line in call["lines"]:
        if s <= r < e + 0.25: caption_bar(img, who, line, r - s); break
    return fade(img, min(ease(t / 0.3), ease((T - t) / 0.3)))


# ------------------------------------------------------------------ 8. scene C: how it works (voice-over over the diagrams)
def scene_c(t, T, C, tl):
    tt = tl["C"][0] + t
    s, e, item = next(c for c in C if c[0] <= tt < c[1])
    lt, dur = tt - s, e - s
    img = backdrop("plain"); d = ImageDraw.Draw(img, "RGBA")
    text(d, (160, 92), "HOW IT WORKS", font("SemiBold", 28), ORANGE)
    text(d, (160, 134), item["title"], font("Bold", 64), INK)
    dg = diagram_png(item["diagram"]); k = min(1500 / dg.width, 590 / dg.height) * (1 + 0.03 * lt / dur)
    dw, dh = int(dg.width * k), int(dg.height * k)
    card = dg.resize((dw, dh), Image.LANCZOS)
    cx, cy = W // 2, 530
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(sh).rounded_rectangle((cx - dw // 2, cy - dh // 2 + 14, cx + dw // 2, cy + dh // 2 + 14), 22, fill=(0, 0, 0, 160))
    sh = sh.filter(ImageFilter.GaussianBlur(16)); img.paste(sh, (0, 0), sh)
    mask = Image.new("L", card.size, 0); ImageDraw.Draw(mask).rounded_rectangle((0, 0, *card.size), 20, fill=255)
    img.paste(card, (cx - dw // 2, cy - dh // 2), mask)
    # the voice-over line as a caption
    f = font("Medium", 44); lines = wrap(d, item["text"], f, 1560)
    for i, ln in enumerate(lines[:3]): text(d, (W // 2, 905 + i * 58), ln, f, INK, "mm")
    return fade(img, min(ease(lt / 0.35), ease((dur - lt) / 0.35)))


# ------------------------------------------------------------------ 9. scene D: what you'll learn (5 cards)
def scene_d(t, T, D, tl):
    tt = tl["D"][0] + t
    img = backdrop("plain"); d = ImageDraw.Draw(img, "RGBA")
    L = SCRIPT["learn"]
    text(d, (160, 96), "IN THIS SESSION", font("SemiBold", 30), ORANGE)
    text(d, (160, 140), L["title"], font("Bold", 84), INK)
    for (s, e, i), card in zip(D, L["cards"]):
        a = ease((tt - s) / 0.4)
        nxt = D[i + 1][0] if i + 1 < len(D) else 1e9
        active = s <= tt < nxt
        y = 300 + i * 136 + int((1 - a) * 26)
        col = ACCENTS[i]
        if a <= 0: continue
        d.rounded_rectangle((160, y, W - 160, y + 114), 28, fill=(26, 26, 32, int(255 * a)), outline=(mix_c(col, a) if active else mix_c((70, 70, 82), a)), width=4 if active else 2)
        d.ellipse((196, y + 21, 268, y + 93), fill=mix_c(col, a)); text(d, (232, y + 57), str(i + 1), font("Bold", 38), BG, "mm")
        text(d, (304, y + 38), card["title"], font("SemiBold", 44), mix_c(INK, a), "lm")
        text(d, (304, y + 83), card["sub"], font("Regular", 28), mix_c(MUTED, a), "lm")
    return fade(img, min(ease(t / 0.35), ease((T - t) / 0.4)))


# ------------------------------------------------------------------ 10. scene E: call to action
def scene_e(t, T):
    img = backdrop("cta"); d = ImageDraw.Draw(img, "RGBA")
    c = SCRIPT["cta"]; a = ease((t - 0.3) / 0.6)
    text(d, (160, 330), c["kicker"], font("SemiBold", 36), ORANGE + (int(255 * a),))
    text(d, (156, 380), c["title"], font("Bold", 190), INK + (int(255 * a),))
    text(d, (162, 620), c["tagline"], font("Medium", 54), (205, 203, 196, int(255 * ease((t - 0.9) / 0.6))))
    x = 162
    for i, (s, col) in enumerate([("LISTEN", BLUE), ("THINK", GREEN), ("SPEAK", ORANGE)]):
        if ease((t - 1.3 - i * 0.2) / 0.4) > 0.5: x += pill(d, (x, 740), s, col, font("SemiBold", 28)) + 16
    return fade(img, min(ease(t / 0.5), ease((T - t) / 0.9)))


# ------------------------------------------------------------------ 11. frames
G = {}                                                         # set in main(), inherited by the worker processes (fork)
def render_frame(i):
    tl, call, C, D = G["tl"], G["call"], G["C"], G["D"]
    t = i / FPS
    if t < tl["A"][1]: img = scene_a(t, tl["A"][1])
    elif t < tl["B"][1]:
        T = tl["B"][1] - tl["B"][0]; lt = t - tl["B"][0]
        img = scene_b_real(lt, T, call) if call["mode"] == "real" else scene_b_placeholder(lt, T, call)
    elif t < tl["C"][1]: img = scene_c(t - tl["C"][0], tl["C"][1] - tl["C"][0], C, tl)
    elif t < tl["D"][1]: img = scene_d(t - tl["D"][0], tl["D"][1] - tl["D"][0], D, tl)
    else: img = scene_e(t - tl["E"][0], tl["E"][1] - tl["E"][0])
    img.save(OUT / f"v{i:05d}.jpg", quality=92)
    return i


# ------------------------------------------------------------------ 12. audio: ring, music, voice-over, call, ducking
def put(mix, x, at, gain=1.0):
    i = int(at * SR)
    if i < 0 or i >= len(mix): return
    j = min(len(mix), i + len(x)); mix[i:j] += gain * x[: j - i]

def ring_tone(total):
    """Two phone rings (440 + 480 Hz, chopped at 20 Hz like a bell) and a soft click when it is picked up."""
    out = np.zeros(int(total * SR), np.float32)
    for a, b in RINGS:
        t = np.arange(int((b - a) * SR)) / SR
        tone = np.sin(2 * np.pi * 440 * t) + np.sin(2 * np.pi * 480 * t)
        tone *= 0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 20 * t)) * 0.9
        tone *= np.minimum(1, np.minimum(t / 0.02, (b - a - t) / 0.05))
        put(out, (tone * 0.16).astype(np.float32), a)
    t = np.arange(int(0.06 * SR)) / SR
    put(out, (np.random.default_rng(1).standard_normal(len(t)) * np.exp(-t * 90) * 0.25).astype(np.float32), PICKUP)
    return out

def music(total):
    """Gentle generated bed: soft pad on Am - F - C - G plus a sparse bell-like arpeggio. No licence needed."""
    n = int(total * SR); t = np.arange(n) / SR
    hz = lambda m: 440 * 2 ** ((m - 69) / 12)
    chords = [(57, 60, 64), (53, 57, 60), (48, 52, 55), (55, 59, 62)]
    bar = 60 / 84 * 4
    pad = np.zeros(n, np.float32)
    for k in range(int(total / bar) + 2):
        notes = chords[k % 4]; s = k * bar
        i0, i1 = int(max(0, s - 1.0) * SR), min(n, int((s + bar + 1.0) * SR))
        if i0 >= n: break
        tt = t[i0:i1]; env = np.clip((tt - (s - 1.0)) / 1.4, 0, 1) * np.clip(((s + bar + 1.0) - tt) / 1.4, 0, 1)
        seg = np.zeros(len(tt))
        for m in notes + (notes[0] - 12,):
            for det in (-0.004, 0.004): seg += np.sin(2 * np.pi * hz(m) * (1 + det) * tt) * 0.5
        pad[i0:i1] += (seg * env * 0.07).astype(np.float32)
    arp = np.zeros(n, np.float32); step = 60 / 84 / 2
    for k in range(int(total / step)):
        if k % 8 in (1, 3, 4, 6, 7):                           # sparse pattern, not every eighth note
            m = chords[(k // 8) % 4][[0, 1, 2, 1, 2, 0, 1, 2][k % 8]] + 12
            tt = np.arange(int(1.1 * SR)) / SR
            note = (np.sin(2 * np.pi * hz(m) * tt) + 0.3 * np.sin(2 * np.pi * hz(m) * 2 * tt)) * np.exp(-tt * 3.2) * np.minimum(1, tt / 0.005)
            put(arp, (note * 0.05).astype(np.float32), k * step)
    m = pad + arp
    fade = np.minimum(1, np.clip((t - TL_START_MUSIC) / 2.0, 0, 1)) * np.clip((total - t) / 3.0, 0, 1)
    return m * fade
TL_START_MUSIC = 3.6

def duck_curve(voice, total):
    """Music gain over time: 1 when nobody speaks, 0.18 while the voice-over or the call is talking."""
    hop = SR // 50; n = len(voice) // hop
    rms = np.sqrt((voice[: n * hop].reshape(n, hop) ** 2).mean(1))
    target = np.where(rms > 0.012, 0.18, 1.0); g = np.empty(n); cur = 1.0
    for i, x in enumerate(target):                              # fast attack (0.15 s), slow release (0.7 s)
        cur += (x - cur) * (1 - math.exp(-0.02 / (0.15 if x < cur else 0.7))); g[i] = cur
    return np.interp(np.arange(len(voice)) / SR, np.arange(n) * 0.02, g).astype(np.float32)

def build_audio(tl, vo, beats, call, total, path):
    n = int((total + 0.5) * SR)
    voice = np.zeros(n, np.float32)
    for k, clip in vo.items(): put(voice, clip, beats[k], 1.0)
    if call["mode"] == "real":                                 # both sides of the call, levelled separately
        b0 = tl["B"][0]
        for ch in ("caller", "agent"):
            x = call[ch]; act = np.abs(x) > 0.02
            gain = float(np.clip(0.14 / (np.sqrt((x[act] ** 2).mean()) if act.any() else 1), 0.5, 8))
            for v, s, e in call["plan"]:
                seg = resample(x[int(s * call["sr"]): int(e * call["sr"])], call["sr"]) * gain
                ramp = int(0.03 * SR); seg[:ramp] *= np.linspace(0, 1, ramp); seg[-ramp:] *= np.linspace(1, 0, ramp)
                put(voice, seg.astype(np.float32), b0 + v, 0.9)
    bed = music(total + 0.5)[:n] * 0.30
    bed *= duck_curve(voice, total)
    mix = np.zeros(n, np.float32); mix += ring_tone(total + 0.5)[:n] + voice + bed
    peak = np.abs(mix).max()
    if peak > 0.95: mix *= 0.95 / peak
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix * 32767).astype(np.int16).tobytes())


# ------------------------------------------------------------------ 13. main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--final", action="store_true"); ap.add_argument("--placeholder", action="store_true")
    ap.add_argument("--frames-only", type=int, metavar="N", help="write N evenly spaced preview frames and stop")
    ap.add_argument("--at", help="with --frames-only: comma-separated seconds to preview")
    ap.add_argument("--out")
    a = ap.parse_args()

    call = load_call(a.placeholder)
    tl, C, D, vo, beats, total = build_timeline(call)
    G.update(tl=tl, call=call, C=C, D=D)
    print(f"mode={call['mode']}  total {total:.1f}s  " + "  ".join(f"{k} {v[0]:.0f}-{v[1]:.0f}" for k, v in tl.items()))
    for f in OUT.glob("*.jpg"): f.unlink()
    n = int(total * FPS)
    if a.frames_only:
        idx = [int(float(x) * FPS) for x in a.at.split(",")] if a.at else [int((k + 0.5) * n / a.frames_only) for k in range(a.frames_only)]
        for i in idx: render_frame(i)
        print("preview frames:", ", ".join(f"v{i:05d}.jpg (t={i / FPS:.1f}s)" for i in idx), "in", OUT)
        return
    with mp.get_context("fork").Pool(8) as pool:
        for k, _ in enumerate(pool.imap_unordered(render_frame, range(n), chunksize=8)):
            if k % 600 == 0: print(f"  frames {k}/{n}", flush=True)
    wav = WORK / "mix.wav"
    build_audio(tl, vo, beats, call, total, wav)
    out = Path(a.out) if a.out else ROOT / "assets/videos" / ("session2_intro.mp4" if a.final else "session2_intro_DRAFT.mp4")
    out.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-framerate", str(FPS), "-i", str(OUT / "v%05d.jpg"), "-i", str(wav),
                    "-c:v", "libx264", "-crf", "20", "-preset", "medium", "-pix_fmt", "yuv420p", "-ac", "2", "-c:a", "aac",
                    "-b:a", "160k", "-t", f"{total:.2f}", "-movflags", "+faststart", str(out)], check=True)
    print("wrote", out)


if __name__ == "__main__":
    main()
