"""Build "How a voice agent works: the conveyor belt".

    python build.py tts                 # speak every line (Cedar, cached on disk)
    python build.py timeline            # print scene start/end times
    python build.py still s03_belt 12.5 40   # PNG stills of a scene at given scene-seconds (for checking)
    python build.py render [ids...]     # render scenes (in parallel) to silent mp4s
    python build.py assemble            # join scenes, lay voice + ducked music bed, write final files

Method is the same as Session 1: scenes are rendered separately, then joined with a generated music
bed ducked under the voice.  Picture timing is driven by the *measured* length of each spoken line,
so the animation can never run ahead of (or behind) the voice.
"""
import sys, hashlib, json, subprocess, pathlib
import wave as wavemod
import numpy as np


def moving_avg(x, n):
    """Centred moving average via cumulative sums (np.convolve with a long window is far too slow)."""
    c = np.cumsum(np.pad(x, (n // 2 + 1, n // 2)))
    return (c[n:] - c[:-n])[: len(x)] / n

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import belt  # noqa: E402  (also imports vstyle: palette, stage(), caption())
from belt import *  # noqa: E402,F401,F403
import vstyle  # noqa: E402
from script import SCENES  # noqa: E402

ROOT = vstyle.ROOT
NAME = "session2_conveyor_belt"
VOICE = "cedar"
STYLE = ("You are a warm, curious, energetic storyteller explaining something fascinating to complete beginners. "
         "Brisk but never rushed. Vary your pace: speed up through lists, slow down and pause before a reveal. "
         "Lean on the key word in each sentence. Smile when you use an everyday comparison. "
         "Short natural pauses at commas and ellipses. Sound like a person talking to a friend: never flat, never salesy, never announcer-like.")
AUDIO = ROOT / "assets" / "audio" / "narration" / NAME
SCRATCH = pathlib.Path("/private/tmp/claude-502/-Users-datasense-Desktop-voice-agents-session2/9c734d71-5520-4f4c-b36f-0b46c4d09925/scratchpad/conveyor")
SR = 24000
FPS = 24
TAIL = 0.5


def wav_path(sid, i, text):
    h = hashlib.sha1(f"{VOICE}|{STYLE}|{text}".encode()).hexdigest()[:10]
    return AUDIO / sid / f"{i:02d}_{h}.wav"


def speak(args):
    sid, i, text = args
    p = wav_path(sid, i, text)
    if p.exists():
        return p
    from dotenv import load_dotenv
    from openai import OpenAI
    load_dotenv(ROOT / ".env")
    r = OpenAI().audio.speech.create(model="gpt-4o-mini-tts", voice=VOICE, input=text, instructions=STYLE, response_format="wav")
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(r.content)
    return p


TEMPO = 1.08   # Cedar reads a little slowly for a 5-minute explainer: pitch-preserving 8% speed-up


def read_wav(p):
    """Samples of a cached line, sped up by TEMPO (the stretched copy is cached in the scratchpad)."""
    fast = SCRATCH / "fast" / (p.parent.name + "_" + p.name)
    if not fast.exists():
        fast.parent.mkdir(parents=True, exist_ok=True)
        ff("-i", p, "-af", f"atempo={TEMPO}", fast)
    with wavemod.open(str(fast)) as w:
        assert w.getframerate() == SR, w.getframerate()
        return np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16)


def do_tts():
    from concurrent.futures import ThreadPoolExecutor
    jobs = [(s["id"], i, ln[0]) for s in SCENES for i, ln in enumerate(s["lines"])]
    with ThreadPoolExecutor(6) as ex:
        list(ex.map(speak, jobs))
    print("tts ok:", len(jobs), "lines")


def timeline():
    """Per scene: line start times (scene-local), scene duration and global offset."""
    out, off = [], 0.0
    for s in SCENES:
        t, starts = s["lead"], []
        for i, (text, cap, gap) in enumerate(s["lines"]):
            d = len(read_wav(wav_path(s["id"], i, text))) / SR
            starts.append(t)
            t += d + gap
        dur = t + TAIL
        out.append(dict(s, starts=starts, dur=dur, off=off))
        off += dur
    return out


def draw_scene(sc, fig, t):
    import scenes
    C, dur = sc["starts"], sc["dur"]
    ax = vstyle.stage(fig, sc["title"])
    scenes.DRAW[sc["id"][:3]](ax, t, C, dur)
    cap = None
    for (text, c, gap), st in zip(sc["lines"], C):
        if c is not None and t >= st:
            cap = (st, c)
    if cap:
        vstyle.caption(fig, cap[1], alpha=fade(t, cap[0], 0.3))
    belt.fin(fig, t, dur)


def render_scene(sid):
    import matplotlib
    matplotlib.use("Agg")
    from matplotlib.animation import FFMpegWriter, FuncAnimation
    sc = next(s for s in timeline() if s["id"] == sid)
    fig = plt.figure(figsize=(12.8, 7.2), dpi=100)
    n = int(round(sc["dur"] * FPS))
    anim = FuncAnimation(fig, lambda i: draw_scene(sc, fig, i / FPS), frames=n, blit=False)
    out = SCRATCH / f"{sid}.mp4"
    anim.save(str(out), writer=FFMpegWriter(fps=FPS, codec="libx264", bitrate=3500, extra_args=["-pix_fmt", "yuv420p", "-preset", "fast"]))
    plt.close(fig)
    return sid


def do_render(ids):
    from concurrent.futures import ProcessPoolExecutor
    ids = ids or [s["id"] for s in SCENES]
    with ProcessPoolExecutor(8) as ex:
        for sid in ex.map(render_scene, ids):
            print("rendered", sid, flush=True)


def do_still(sid, times):
    sc = next(s for s in timeline() if s["id"] == sid)
    fig = plt.figure(figsize=(12.8, 7.2), dpi=100)
    (SCRATCH / "stills").mkdir(exist_ok=True)
    for t in times:
        draw_scene(sc, fig, float(t))
        fig.savefig(SCRATCH / "stills" / f"{sid}_{float(t):05.1f}.png", dpi=100, facecolor=PAPER)
    # contact sheet (2 columns) so several moments can be checked in one look
    from PIL import Image
    ims = [Image.open(SCRATCH / "stills" / f"{sid}_{float(t):05.1f}.png").convert("RGB").resize((800, 450)) for t in times]
    rows = (len(ims) + 1) // 2
    sheet = Image.new("RGB", (1600, 450 * rows), (0, 0, 0))
    for k, im in enumerate(ims):
        sheet.paste(im, ((k % 2) * 800, (k // 2) * 450))
    sheet.save(SCRATCH / "stills" / f"{sid}_sheet.png")
    print("scene", sid, "dur %.1f" % sc["dur"], "line starts", [round(x, 1) for x in sc["starts"]])


# ------------------------------------------------------------------------------ music + assemble
def music(seconds, seed=1, sr=48000):
    """Soft generated bed: slow Cmaj7 / Am7 / Fmaj7 / G6 pad + a quiet arpeggio (same recipe as Session 1)."""
    rng = np.random.default_rng(seed)
    n = int(seconds * sr); t = np.arange(n) / sr
    note = lambda m: 440 * 2 ** ((m - 69) / 12)
    chords = [[48, 55, 64, 71], [45, 52, 60, 67], [41, 48, 57, 64], [43, 50, 59, 64]]
    bar = 4.0
    pad = np.zeros(n)
    for k in range(int(seconds / bar) + 2):
        ch = chords[k % 4]; s = k * bar - 1.0; e = s + bar + 2.0
        i0, i1 = max(0, int(s * sr)), min(n, int(e * sr))
        if i0 >= i1:
            continue
        tt = t[i0:i1] - s
        env = np.minimum(1, tt / 1.5) * np.minimum(1, (e - s - tt) / 1.5)
        for m in ch:
            f = note(m)
            for det in (-0.003, 0.003):
                ph = rng.uniform(0, 6.28)
                pad[i0:i1] += env * (np.sin(2 * np.pi * f * (1 + det) * tt + ph) + 0.3 * np.sin(4 * np.pi * f * tt + ph) + 0.1 * np.sin(6 * np.pi * f * tt))
    arp = np.zeros(n)
    for j in range(int(seconds / 0.5)):
        ch = chords[int(j * 0.5 / bar) % 4]
        m = ch[[0, 2, 1, 3, 2, 1, 3, 0][j % 8]] + 24
        i0 = int(j * 0.5 * sr); i1 = min(n, i0 + int(1.4 * sr))
        tt = t[i0:i1] - j * 0.5
        arp[i0:i1] += np.exp(-tt / 0.45) * np.sin(2 * np.pi * note(m) * tt) * (0.55 + 0.45 * (j % 2 == 0))
    x = pad / np.abs(pad).max() * 0.8 + arp / np.abs(arp).max() * 0.35
    x *= 1 + 0.12 * np.sin(2 * np.pi * 0.07 * t)
    x = np.convolve(x, np.ones(24) / 24, mode="same")
    x *= np.minimum(1, t / 3) * np.minimum(1, (seconds - t) / 4)
    return x / np.sqrt(np.mean(x ** 2))


def ff(*a):
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", *map(str, a)], check=True)


def do_assemble():
    tl = timeline()
    total = tl[-1]["off"] + tl[-1]["dur"]
    # 1. video: concat the scene files (identical encode settings)
    lst = SCRATCH / "concat.txt"
    lst.write_text("".join(f"file '{SCRATCH / (s['id'] + '.mp4')}'\n" for s in tl))
    ff("-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", SCRATCH / "video_only.mp4")
    # 2. voice track (every line at its measured start), 24 kHz -> 48 kHz
    vo = np.zeros(int((total + 1) * SR))
    for s in tl:
        for i, (text, cap, gap) in enumerate(s["lines"]):
            d = read_wav(wav_path(s["id"], i, text)) / 32768.0
            k = int((s["off"] + s["starts"][i]) * SR)
            vo[k:k + len(d)] += d
    w24 = SCRATCH / "voice24.wav"
    with wavemod.open(str(w24), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(vo, -1, 1) * 32767).astype(np.int16).tobytes())
    ff("-i", w24, "-ar", 48000, "-af", "loudnorm=I=-19:TP=-2:LRA=9", SCRATCH / "voice48.wav")
    with wavemod.open(str(SCRATCH / "voice48.wav")) as w:
        voice = np.frombuffer(w.readframes(w.getnframes()), np.int16) / 32768.0
    sr = 48000
    bgm = music(len(voice) / sr, seed=7)
    # 3. duck the music under the voice (about -35 dB under speech, -27 dB in gaps)
    win = int(0.25 * sr)
    env = np.sqrt(moving_avg(voice ** 2, win))
    talking = np.clip(env / 0.03, 0, 1)
    talking = moving_avg(talking, int(0.6 * sr))
    gain = 0.045 - 0.028 * talking
    mixd = voice + bgm[: len(voice)] * gain
    mixd /= max(1.0, np.abs(mixd).max() / 0.97)
    with wavemod.open(str(SCRATCH / "mix.wav"), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((mixd * 32767).astype(np.int16).tobytes())
    # 4. final files
    V = ROOT / "assets" / "videos"
    (V / "posters").mkdir(exist_ok=True); (V / "small").mkdir(exist_ok=True)
    out = V / f"{NAME}.mp4"
    ff("-i", SCRATCH / "video_only.mp4", "-i", SCRATCH / "mix.wav", "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-crf", "20",
       "-preset", "medium", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-ac", "2", "-t", f"{total:.2f}", "-movflags", "+faststart", out)
    # poster: a frame from the final map scene (so it shows the whole belt)
    ff("-ss", f"{tl[-1]['off'] + tl[-1]['starts'][3] + 0.1:.2f}", "-i", out, "-frames:v", "1", V / "posters" / f"{NAME}.png")
    ff("-i", out, "-vf", "scale=960:-2", "-c:v", "libx264", "-crf", "30", "-preset", "medium", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "96k", "-movflags", "+faststart", V / "small" / f"{NAME}.mp4")
    ff("-i", out, "-vf", "scale=960:-2", "-c:v", "libvpx-vp9", "-crf", "36", "-b:v", "0", "-row-mt", "1", "-c:a", "libopus", "-b:a", "64k", V / "small" / f"{NAME}.webm")
    print("wrote", out, "%.1fs" % total)


if __name__ == "__main__":
    cmd, *a = sys.argv[1:]
    if cmd == "tts":
        do_tts()
    elif cmd == "timeline":
        for s in timeline():
            print(f"{s['id']:12s} off {s['off']:6.1f}  dur {s['dur']:5.1f}  lines {[round(x,1) for x in s['starts']]}")
        t = timeline()[-1]; print("TOTAL %.1f s" % (t["off"] + t["dur"]))
    elif cmd == "still":
        do_still(a[0], a[1:])
    elif cmd == "render":
        do_render(a)
    elif cmd == "assemble":
        do_assemble()
