# Class day: Voice Agents · Session 2

Everything you need on one page: what to open, the commands, the order of the class, and what to do when something breaks.

## 1 · Before class (10 minutes)

```bash
cd session2
make seed          # fresh store: orders, no returns, no calls, dates moved to today
make start         # dashboard + phone agent + ngrok, all in the background
make status        # every line should say ok
make open          # opens the dashboard, the Call Journey page and the deck
```

To narrate live in a terminal (colourful frame-by-frame log next to the projected dashboard): `make show` (phone) or `make show-web` (browser). Ctrl+C stops only the agent.

Then call the number yourself once (on the dashboard header) and check it answers.

| What | Where |
|---|---|
| **Dashboard** (put it on the projector) | http://localhost:8091 |
| **Slide deck** | https://claude.ai/artifact/ScoVigYehMn3WMVgFUkmWg |
| **Call Journey** (step through one call in the code) | https://claude.ai/artifact/FDKc2zXLqYGNrmXJg4SsCe |
| **Talk in the browser** (instead of the phone) | `make start-web`, then http://localhost:7860/client |
| **Notebooks** | `notebooks/` in VS Code: each "🎬 Watch first" cell opens its video in your video player |

The two claude.ai pages are private until you share them from their **Share** menu.

## 2 · The 90 minutes

| Time | Block | Show |
|---|---|---|
| 0–5 | Opening | `assets/videos/session2_conveyor_belt.mp4` (5-min explainer) or `session2_intro.mp4` (2-min real call) |
| 5–40 | The ideas | Notebooks 1–5 with their concept videos (16 in `assets/videos/s2v*.mp4`) |
| 40–55 | The agent, block by block | Notebook 6, then the **Call Journey** page tab by tab |
| 55–80 | The Acme project, live | the dashboard on the projector, a live call (script below), then the code: `bots/acme_agent.py`, `bots/acme_flow.py`, `store/db.py` |
| 80–90 | Compare and questions | the deck's comparison slide (Pipecat · LiveKit · Vapi) |

## 3 · The live call (about 1 minute)

1. *(wait for the greeting)*
2. "Hi! Where is my order **1042**?" → one short filler, then "shipped, arriving Friday"
3. "Can you tell me your return policy?" → **cut in** while it answers:
4. "Sorry, got it. I'd like to return the **red mini speaker** from order **1050**, it's too quiet." → it checks, asks "Shall I start the return?"
5. "Yes, please." → the return appears in the dashboard's **Database** tab
6. "That's all, thanks." → hang up; the summary appears

More to try: "What do you sell?" · "Do you have the X200 headphones in white?" (out of stock: it offers black) · "I want to return the webcam from order 1047" (too old: a polite no) · "I'm Aisha Khan, where are my earbuds?" · "Can I talk to a person?" (rings the human-agent number).

Run `make seed` again before a second demo: a return can only be created once.

## 4 · When something breaks

| Symptom | Fix |
|---|---|
| The phone rings but nobody answers, or "an application error has occurred" | `make status`. If ngrok or the agent is DOWN: `make start` |
| The dashboard shows nothing | refresh the page, then `make status`; if it is DOWN: `make start` |
| The agent cuts itself off on speaker | use headphones, or call from a phone |
| "That return already exists" | `make seed` |
| See what the agent is doing | `make logs` (Ctrl+C to stop watching) |
| Stop everything after class | `make stop` (the number stops answering, so nobody can run up costs) |

## 5 · Explaining the code

Follow one call, in the order it happens (details in [learn/PROJECT_WALKTHROUGH.md](learn/PROJECT_WALKTHROUGH.md) and on the Call Journey page):

1. `main()` starts Pipecat's web server (the "front door") → bottom of `bots/acme_agent.py`
2. Twilio asks `POST /`, gets "stream the audio to /ws" → Pipecat's code
3. `/ws` opens → our `bot()` → `run_bot()` builds the pipeline (blocks 4a–4h)
4. The caller connects → block 4i: the bot greets
5. Each turn: input → STT → user aggregator (VAD + Smart Turn) → LLM ⇄ tools (`bots/acme_flow.py` → `store/db.py`) → TTS → output → assistant aggregator
6. Hang up → block 4j: summary → database → dashboard → stop

In VS Code, **Cmd+K Cmd+0** folds a file to its block headers; open one block at a time.
