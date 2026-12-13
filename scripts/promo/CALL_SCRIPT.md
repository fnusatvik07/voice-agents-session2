# The call for the Session 2 intro video (60 to 90 seconds)

Speak naturally, at a normal pace, in a quiet room. Pause about one second after each of the agent's answers; the
agent answers in about a second, so do not talk over it except where the script says INTERRUPT. Data below is the
real store data (`store/seed.py`), so every answer on the call is true.

| # | You say | What the agent should do (for the video) |
|---|---|---|
| 1 | (wait) | Greets you: "Thanks for calling Acme Electronics, how can I help?" Let it finish. |
| 2 | "Hi! Where is my order 1042?" | Says "Let me check that for you" (the FILLER), then: shipped yesterday, arrives Friday. |
| 3 | "Great. Can you tell me your return policy?" | Starts the long answer: 30 days from delivery, receipt or order number, undamaged, refund in 5 to 7 days. |
| 4 | **INTERRUPT** about 3 seconds into that answer, at "...within thirty days...": "Sorry, got it. I'd like to return the red mini speaker from order 1050, it's too quiet." | The agent stops mid-sentence (the INTERRUPTION), looks the order up, says it can be returned, asks "Shall I start the return?" |
| 5 | "Yes, please." | Creates the return. The recorder flips the dashboard to the Database tab, where a new row appears in Returns. |
| 6 | "That's all, thanks." | Says goodbye. Hang up after its last word. |

Say "more than two words" when you interrupt: the agent needs at least 2 words to treat it as a real interruption
(`MIN_WORDS_TO_INTERRUPT = 2`), a single "uh-huh" will not stop it.

Backup for step 3 if the agent answers the policy too briefly to interrupt: ask "What products do you have?" and cut in
at "...headphones, earbuds..." with "Sorry, just the speakers, please. I'd like to return the red mini speaker from order 1050."

Facts: order 1042 = X200 headphones (black), shipped, arrives Friday. Order 1050 = Mini speaker (red), delivered 7 days ago,
inside the 30-day return window. A return for the same item can only be created once: before a second take, re-seed
(step 0 below), or the agent will say it already exists.

## On the day, in order (every command from `/Users/datasense/Desktop/voice-agents/session2`)

0. Clean slate and recording switched on. The agent that is running now was started WITHOUT `RECORD_CALLS=1`, so it must be
   restarted once. Stop it (Ctrl+C in its terminal), then:
   ```
   uv run python store/seed.py                     # fresh data (also clears old test calls and returns)
   RECORD_CALLS=1 uv run bots/acme_agent.py -t twilio -x rasping-fading-depose.ngrok-free.dev
   ```
   Optional but recommended: restart the dashboard too (Ctrl+C, then `uv run dashboard/server.py`) so the Live tab starts
   empty. Check `http://localhost:8091` shows the Live call tab. Later, the agent log shows `recording started: RE...` right after you call.
1. Start the screen recorder FIRST (it waits 2.5 s, then records for the number of seconds you give; use call length + 15):
   ```
   uv run python scripts/promo/record_dashboard.py 110
   ```
2. Right away, call the Acme number from your phone (it is shown at the top of the dashboard) and do the call above.
   Hang up when done. The recorder stops by itself after 110 s and saves `dash/frames`, `meta.json`, `state.json`.
3. Wait about 30 seconds for Twilio to finish the file, then download, split and transcribe it:
   ```
   uv run python scripts/promo/fetch_recording.py
   ```
   Read the printed lines: it names which channel is the agent (the one that speaks first) and lists every sentence with
   its time. If the channels are the wrong way round, run it again with `--swap`. If a word was transcribed wrongly, edit
   `call/captions.json` in the work folder (see below).
4. Render the draft and watch it:
   ```
   uv run python scripts/promo/render.py            # -> assets/videos/session2_intro_DRAFT.mp4
   ```
   The render prints `alignment check: ...` (dashboard events vs the recorded voice). If the badges look early or late, put the
   difference in `scripts/promo/voiceover.json` under `call` as `"offset": 0.8` (seconds) and render again.
   If the call part is longer than 42 s, the renderer drops silences automatically; for full control give the stretches to keep:
   `"cuts": [[0, 14], [24, 41], [52, 70]]` (recording seconds).
5. Final file:
   ```
   uv run python scripts/promo/render.py --final   # -> assets/videos/session2_intro.mp4
   ```

Work folder (frames, recording, voice-over clips, caches): `/private/tmp/claude-502/-Users-datasense-Desktop-voice-agents-session2/9c734d71-5520-4f4c-b36f-0b46c4d09925/scratchpad/promo`
(override with the `PROMO_DIR` environment variable). Voice-over text and on-screen words: `scripts/promo/voiceover.json`.
