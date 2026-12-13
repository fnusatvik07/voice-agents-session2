# Brief for every Session 2 concept video

Audience: beginners learning the Pipecat SDK (v1.18). Each video explains ONE concept from one notebook,
with ONE concrete example (the Acme Electronics phone line, or the "turkey sandwich" recording), and is
played in class before the matching notebook section, and on the slide deck.

## Length and voice
- 45-90 seconds each. Narrated (Cedar voice) + big on-screen captions, exactly like Session 1's videos.
- Narration file: scripts/videos/narration/<name>.json = {"voice": "cedar", "lines": [title line, one line per caption]}.
  Write lines like a warm teacher talking to beginners: concrete, short sentences, one idea per line.
- Explain the WHY first (the problem), then the idea, then how Pipecat names it. Never say "in Session 1 we…".

## Hard rules (same kit as Session 1)
- Use scripts/videos/vstyle.py (read it first; do NOT edit it). One script per video:
  scripts/videos/make_<name>.py, run from the session2 folder: `.venv/bin/python scripts/videos/make_<name>.py`
  Import: `import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parent)); from vstyle import *`
- Look at 2 Session 1 examples first for style and structure:
  ../scripts/videos/make_v07_no_enter_key.py and ../scripts/videos/make_v11_waiting_vs_streaming.py (+ their narration JSON).
- render(name, duration, draw, title=..., subtitle=..., accent=...) -> assets/videos/<name>.mp4 + posters/<name>.png.
- Stage: x 0..16, y 0..HS (≈6.68); keep inside x 0.3..15.7, y 0.2..HS-0.2. Captions go below the stage via captions().
- Palette ONLY from vstyle. Frame kinds must match the notebooks: system frame = violet, data frame = blue-ish
  (use vstyle's closest blue/teal consistently), control frame = amber. TEAL = listen/STT, VIOLET = think/LLM,
  AMBER = speak/TTS, RED = waiting/dropped.
- NO emoji. Plain text; arrows drawn with arrow(). Text >= 13 pt. Nothing may overlap.
- Captions: max ~60 chars, each shown >= 3 s, 5-10 per video.
- Technical facts must match the notebooks (read the matching scripts/nbsrc/nbN.py section!). Key facts:
  frames have a type + data; 3 kinds: system (jumps the queue, never dropped), data (in order, dropped on
  interruption), control (in order, dropped on interruption, except uninterruptible ones like EndFrame);
  processor = process_frame(): call super() first, push on what you don't handle; a watch() sees only the
  frames that reach its position; Pipeline / PipelineWorker / WorkerRunner; EndFrame waits its turn,
  CancelFrame stops now; an interruption is decided from ANY speech while the bot talks (VAD), never from
  which words are said; Smart Turn judges if the sentence sounds finished; VAD slices are 32 ms; phone audio
  8,000 Hz μ-law 1 byte, pipeline 16,000 Hz in / 24,000 Hz out 2 bytes; 20 ms Twilio message = 160 bytes.
- After rendering, also make a small copy for embedding:
  `ffmpeg -loglevel error -y -i assets/videos/<name>.mp4 -vf scale=960:-2 -c:v libx264 -crf 30 -preset slow -c:a aac -b:a 64k assets/videos/small/<name>.mp4`

## Verify before you finish (mandatory)
For each video extract 5 frames at different times with ffmpeg into your scratchpad and LOOK at them with Read.
Fix overlap, clipped text, wrong facts, empty frames; re-render. Check total duration with ffprobe.

## Report back
For each video: file name, duration, one line on what it shows. Anything you could not do.
