<div align="center">

<img src="assets/images/readme/cover.png" alt="The whole map: Ear, Listener, Turn judge, Thinker, Speaker, Mouth, with frames riding the pipeline" width="760">

# Voice Agents · Session 2

### Build an AI phone agent that answers a real phone number

Call it, and it looks up your order, checks stock, starts a return, and talks back, while a live dashboard shows **every step**.

![Python](https://img.shields.io/badge/python-3.11%E2%80%933.13-3776AB?logo=python&logoColor=white)
![Pipecat](https://img.shields.io/badge/Pipecat-1.18-6B4CE6)
![Twilio](https://img.shields.io/badge/Twilio-phone%20number-F22F46?logo=twilio&logoColor=white)
![OpenAI](https://img.shields.io/badge/OpenAI-LLM-412991?logo=openai&logoColor=white)
![AssemblyAI / Deepgram](https://img.shields.io/badge/AssemblyAI%20%2F%20Deepgram-listen-0A7EA4)
![Cartesia](https://img.shields.io/badge/Cartesia-speak-E8590C)
![uv](https://img.shields.io/badge/uv-managed-DE5FE9)
![Level](https://img.shields.io/badge/level-after%20session%201-2ea44f)

</div>

---

## 🎬 Watch first

<table>
<tr>
<td width="50%" align="center"><a href="assets/videos/session2_intro.mp4"><img src="assets/images/readme/intro-call.png" alt="A real phone call to the agent, with captions, next to the live dashboard"></a><br><b>A real call, in 2 minutes</b><br><sub><code>session2_intro.mp4</code> · the agent answers a real phone number; the dashboard shows each step.</sub></td>
<td width="50%" align="center"><a href="assets/videos/session2_conveyor_belt.mp4"><img src="assets/videos/posters/session2_conveyor_belt.png" alt="The conveyor belt explainer: the whole map"></a><br><b>The conveyor belt, in 5 minutes</b><br><sub><code>session2_conveyor_belt.mp4</code> · how a voice agent works: frames riding a pipeline.</sub></td>
</tr>
</table>

<sub>GitHub opens the video page when you click; to hear it with sound, download the file. All 18 videos are listed in [Videos](#-videos).</sub>

## ✨ What we build

**Acme Electronics** (a made-up store) gets an AI phone line. You dial a real number and the agent:

| You say | The agent |
|---|---|
| “Where is my order 1042?” | looks it up in the database: “Your order 1042 has shipped and should arrive on Friday.” |
| “Do you have the X200 headphones in black?” | checks stock and price; if a colour is sold out, offers the one in stock |
| “I want to return my speaker.” | checks the 30-day policy first, then creates the return |
| “What time do you close?” | answers from the store's information |
| “Can I talk to a person?” | transfers the call to a human (needs `HUMAN_AGENT_NUMBER`) |

<div align="center">
<img src="assets/images/readme/dash-live.png" alt="The live dashboard during a call: the conversation with tool calls, reply delay, the flow step and call details" width="100%">
<br><sub><b>The live dashboard</b> (<code>make dashboard</code>): the conversation as it happens, each tool the AI chose with its arguments and result, the reply delay, an interruption marker and the flow step. Sample data on a seeded database.</sub>
</div>

## 🧠 How it works

A voice agent is a **conveyor belt**. Your voice rides it as small packets called **frames**, and each station (a *processor*) does one job: hear, decide when you are done, think, speak. The belt is a Pipecat `Pipeline`, and the same frames flow whether the call comes from a browser or a phone.

<div align="center">
<img src="assets/images/readme/architecture.png" alt="Architecture: the phone network and Twilio, ngrok, the Pipecat runner on our laptop (POST /, /ws, bot()), our seven-stage agent with tools and SQLite, the AI services in the cloud, and the dashboard" width="100%">
<br><sub><b>The whole system.</b> Blue is our code, amber is Pipecat's, purple is outside services. Numbered arrows: ① Twilio POSTs that a call came in, ② we answer with XML that says &ldquo;stream the audio to /ws&rdquo;, ③ the WebSocket carries audio both ways (8 kHz &micro;-law), ④ Pipecat calls <code>bot()</code> once per call. Step through it on the Call Journey page.</sub>
</div>

| # | Stage | What it does | Where in the code |
|---|---|---|---|
| 1 | `transport.input()` | the caller's voice arrives as audio frames | `bots/acme_agent.py` block 4e |
| 2 | `stt` (Deepgram or AssemblyAI) | speech to text, streaming | `bots/acme_agent.py` block 2 |
| 3 | `user_aggregator` | VAD + Smart Turn decide the caller is done; adds the text to the memory | `bots/acme_agent.py` |
| 4 | `llm` (OpenAI) | thinks, and calls tools when it needs facts | `bots/acme_flow.py` |
| 5 | `tts` (Cartesia) | text to speech, sentence by sentence | `bots/acme_agent.py` |
| 6 | `transport.output()` | the voice goes back to the phone | `bots/acme_agent.py` |
| 7 | `assistant_aggregator` | remembers what the bot actually said (even if you cut it off) | `bots/acme_agent.py` |

Tools (`order_status`, `check_stock`, `check_return`, `create_return`, `store_info`, `identify_caller`, `list_products`, `transfer_to_human`, `caller_is_done`) live in [`bots/acme_flow.py`](bots/acme_flow.py) and ask SQLite through [`store/db.py`](store/db.py). The conversation is a small Pipecat **Flow**: one `help` node (greets, then answers with tools), then `wrap_up` or `transfer`. Events for the dashboard leave through [`bots/dashboard_events.py`](bots/dashboard_events.py) and never slow a call down.

<table>
<tr>
<td width="50%" align="center"><img src="assets/images/readme/one-turn.png" alt="One turn through the seven stages, with the frames shown as coloured tags"><br><sub><b>One turn:</b> &ldquo;Where is my order 1042?&rdquo; moving through the seven stages.</sub></td>
<td width="50%" align="center"><img src="assets/images/readme/hangup.png" alt="Hang up: Twilio closes the WebSocket, on_client_disconnected, summary, SQLite, dashboard, runner.cancel"><br><sub><b>Hang up:</b> summary, save, tell the dashboard, stop.</sub></td>
</tr>
</table>

## 📞 A call, step by step

1. **Twilio** gets the call and `POST`s to `/` on our public ngrok address; we answer with XML: &ldquo;stream this call to `/ws`&rdquo;.
2. Twilio opens a **WebSocket** to `/ws`; the audio flows both ways.
3. The Pipecat runner calls our **`bot()`** function once for this call. It builds the pipeline and a `FlowManager`.
4. The agent **greets first**; the caller talks; the seven stages turn voice into text, an answer and voice again.
5. When the AI needs a fact it calls a **tool**, which asks **SQLite**. A short &ldquo;Let me check that for you&rdquo; fills the silence while it runs.
6. If the caller talks over the agent, the agent stops (at least 2 words are needed, so &ldquo;uh-huh&rdquo; does not cut it off).
7. On hang up the agent writes a **summary**, saves the call, tells the dashboard and shuts down. The next caller gets a brand-new agent.

The **Call Journey** page ([`scripts/walkthrough/`](scripts/walkthrough/), built by `make journey`) walks through all of this, one moment at a time, with the real code and line numbers.

<div align="center">
<img src="assets/diagrams/phone_call_path.svg" alt="The path of a phone call from the caller to the laptop" width="90%">
</div>

## 🚀 Quick start

You need **Python 3.11 to 3.13**, [**uv**](https://docs.astral.sh/uv/), [**make**](https://www.gnu.org/software/make/) and API keys (table below).

```bash
git clone https://github.com/fnusatvik07/voice-agents-session2.git && cd voice-agents-session2
cp .env.example .env          # paste your keys (see below)
make setup                    # install everything
make keys                     # which keys are set (yes/no, never the values)
make seed                     # create store/acme.db
make start-web                # dashboard + agent in the BROWSER, in the background
```

Then open **http://localhost:7860/client** and talk to the agent (use headphones), and **http://localhost:8091** for the dashboard.

**On a real phone** (needs Twilio keys and [ngrok](https://ngrok.com); the Twilio and ngrok setup is explained in Notebook 6):

```bash
make start NGROK_HOST=your-name.ngrok-free.dev   # dashboard + phone agent + ngrok
make status                                      # every line should say ok
make stop                                        # stop everything
```

Point your Twilio number's &ldquo;A call comes in&rdquo; webhook at `https://your-name.ngrok-free.dev`, then call the number (it is shown in the dashboard header). The dashboard is optional: the agent runs the same without it.

| Key in `.env` | Where to get it | Used for | Required? |
|---|---|---|---|
| `OPENAI_API_KEY` | platform.openai.com | the LLM, and the post-call summary | yes |
| `CARTESIA_API_KEY` | cartesia.ai | speaking | yes |
| `DEEPGRAM_API_KEY` | console.deepgram.com | listening in the project | no: without it the agent listens with AssemblyAI |
| `ASSEMBLYAI_API_KEY` | assemblyai.com | listening in the notebooks, and in the project when there is no Deepgram key | yes, unless you have Deepgram |
| `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, `TWILIO_PHONE_NUMBER` | console.twilio.com | the phone line | only for phone calls |
| `HUMAN_AGENT_NUMBER` | a phone number, e.g. `+15551234567` | where &ldquo;talk to a person&rdquo; transfers the call | only for transfers; without it the agent explains and carries on |
| `LLM_MODEL` | | which OpenAI model (default `gpt-5.4-mini`) | no |
| `LIVEKIT_*`, `VAPI_API_KEY` | | the two comparisons | optional |

> If port 8091 is busy, start the dashboard with `DASHBOARD_PORT=8092` and the agent with `DASHBOARD_URL=http://localhost:8092`.

Teaching this in class? [**`CLASS.md`**](CLASS.md) is the one-page runbook: what to open, the commands, the order of the 90 minutes, and what to do when something breaks.

## 🧰 Make commands

Run `make` to list them all.

| Command | What it does |
|---|---|
| `make setup` | install everything with uv |
| `make keys` | show which API keys are set (never the values) |
| `make seed` | reset the store database (fresh orders, no returns, no calls) |
| `make dashboard` | the live dashboard on :8091 (foreground) |
| `make agent` | the agent in the browser on :7860 (foreground) |
| `make phone` · `make ngrok` | the agent on the phone line, and the public address Twilio calls |
| `make start` · `make start-web` | everything in the background: with the phone and ngrok, or browser only |
| `make stop` · `make status` · `make logs` | stop everything, check every connection, follow the agent's log |
| `make test` | six typed-conversation checks (needs `OPENAI_API_KEY`) |
| `make eval` | 17 scripted callers scored by an AI judge |
| `make notebooks` | rebuild and run the six notebooks |
| `make diagrams` · `make journey` | redraw the concept diagrams, rebuild the Call Journey page |
| `make open` | open the dashboard, the Call Journey page and the deck |

## 📓 Learn Pipecat: six notebooks

Before the project, six notebooks teach the Pipecat SDK from zero, every line explained, with live demos you can run and hear. Each opens with a &ldquo;Watch first&rdquo; cell that plays its videos in your system video player.

```bash
uv run jupyter lab notebooks
```

| # | Notebook | You learn | Videos | Keys needed |
|---|---|---|---|---|
| 1 | [Frames and processors](notebooks/1_frames_and_processors.ipynb) | what a frame is, the three kinds, writing your own processor, your first pipeline | `s2v01`, `s2v02`, `s2v03` | none |
| 2 | [Pipelines and workers](notebooks/2_pipelines_and_workers.ipynb) | `Pipeline`, `PipelineWorker`, `WorkerRunner`; `EndFrame` vs `CancelFrame`; observers; an interruption, seen happening | `s2v04`, `s2v05`, `s2v06` | none |
| 3 | [Services: listen, think, speak](notebooks/3_services_listen_think_speak.ipynb) | AssemblyAI, OpenAI and Cartesia inside a pipeline; a complete voice turn on a real recording; swapping a service | `s2v07`, `s2v08` | OpenAI, AssemblyAI, Cartesia |
| 4 | [Memory, tools and flows](notebooks/4_memory_tools_and_flows.ipynb) | `LLMContext`, tools, the &ldquo;let me check that&hellip;&rdquo; filler, Pipecat Flows | `s2v09`, `s2v10`, `s2v11` | OpenAI, Cartesia |
| 5 | [Turn-taking and interruptions](notebooks/5_turn_taking_and_interruptions.ipynb) | VAD and Smart Turn on a real recording, turn strategies, tuning interruptions | `s2v12`, `s2v13`, `s2v14` | none |
| 6 | [Transports and a complete agent](notebooks/6_transports_and_a_complete_agent.ipynb) | browser and phone transports, Twilio's audio format, [`bots/simple_agent.py`](bots/simple_agent.py) block by block | `s2v15`, `s2v16` | for running the agent |

The written companion is [`learn/PIPECAT_GUIDE.md`](learn/PIPECAT_GUIDE.md); the teacher's tour of the project code, in presenting order, is [`learn/PROJECT_WALKTHROUGH.md`](learn/PROJECT_WALKTHROUGH.md).

### Concepts at a glance

<table>
<tr>
<td width="50%"><img src="assets/diagrams/pipeline_flow.svg" alt="Pipeline flow"></td>
<td width="50%"><img src="assets/diagrams/voice_turn_frames.svg" alt="The frames of one voice turn"></td>
</tr>
<tr>
<td width="50%"><img src="assets/diagrams/three_kinds.svg" alt="The three kinds of frames"></td>
<td width="50%"><img src="assets/diagrams/interruption.svg" alt="An interruption"></td>
</tr>
<tr>
<td width="50%"><img src="assets/diagrams/turn_taking_problem.svg" alt="The turn-taking problem"></td>
<td width="50%"><img src="assets/diagrams/transport_ends.svg" alt="The two ends of a transport"></td>
</tr>
</table>

<sub>23 diagrams in [`assets/diagrams/`](assets/diagrams/), drawn by [`scripts/diagrams.py`](scripts/diagrams.py).</sub>

## 🖥️ The dashboard

One page ([`dashboard/`](dashboard/), FastAPI plus a single HTML page), five tabs. It is read-only: it only shows what the agent sends and what is in `store/acme.db`. Add `#tab=calls` (or `live`, `decisions`, `database`, `system`) and `#theme=dark` to the URL to open a tab or the dark theme directly.

| Tab | What you see |
|---|---|
| 🎙 **Live call** | the conversation as it happens, tool calls with arguments and results, reply delay, interruptions, the flow step, call details |
| 🗂 **Calls** | every call, with its summary, outcome, stats and full transcript |
| 🧠 **Agent decisions** | every tool the AI chose to use, across all calls, filterable by tool |
| 🗄 **Database** | orders, returns, products and customers, read-only |
| 🔌 **System** | is each connection healthy: dashboard, agent, ngrok, Twilio, keys, database |

<table>
<tr>
<td width="50%"><img src="assets/images/readme/dash-calls.png" alt="Calls tab"><br><sub><b>Calls:</b> every call with its summary and transcript.</sub></td>
<td width="50%"><img src="assets/images/readme/dash-decisions.png" alt="Agent decisions tab"><br><sub><b>Agent decisions:</b> every tool the AI chose, with arguments and results.</sub></td>
</tr>
<tr>
<td width="50%"><img src="assets/images/readme/dash-database.png" alt="Database tab showing the returns table"><br><sub><b>Database:</b> the new return appears here after the call.</sub></td>
<td width="50%"><img src="assets/images/readme/dash-system.png" alt="System tab with ten green checks"><br><sub><b>System:</b> ten connection checks (tunnel addresses redacted).</sub></td>
</tr>
<tr>
<td colspan="2" align="center"><img src="assets/images/readme/dash-live-dark.png" alt="Live call tab in the dark theme" width="75%"><br><sub><b>Live call, dark theme.</b></sub></td>
</tr>
</table>

## 🧪 Tests and the conversation eval

**Six typed checks** ([`tests/test_acme_text.py`](tests/test_acme_text.py), `make test`) replace the caller, phone and voice with typed text, and keep the real LLM, flow, tools and database (a temporary copy). They prove: order lookup, stock check, a return is created, store hours, a transfer request is handled, and &ldquo;what can I buy?&rdquo; gets a short spoken answer.

**A conversation eval** ([`tests/conversation_eval.py`](tests/conversation_eval.py), `make eval`) plays 17 scripted callers (Indian English, a frustrated caller, a sold-out product, a refused return, an unknown order, a product we do not sell&hellip;) through the real flow. A stronger LLM (`gpt-5.5`) reads each conversation and scores 8 criteria from 1 to 5 against the real database. We ran it, read the low scores and their reasons, fixed the smallest thing, and ran it again, four rounds. Results and every transcript: [`tests/eval_results.md`](tests/eval_results.md).

| | before | after 4 rounds |
|---|---|---|
| **overall average** | 4.2 | **4.8** |
| graceful &ldquo;no&rdquo; | 3.1 | 4.9 |
| handled fully | 3.9 | 4.6 |
| confirms before acting | 3.3 | 5.0 |
| lowest single score | 1 | 4 |

The biggest wins came from **tool results that say what to do next** (a sold-out colour returns the colours in stock), then one new small tool, then short prompt wording. The judge is an LLM, so scores move by about 0.1 between runs: read the low rows, not the decimals. Details in [`learn/PROJECT_WALKTHROUGH.md`](learn/PROJECT_WALKTHROUGH.md).

## 🎥 Videos

Click a picture to open the video. The sixteen short videos are the ones the notebooks play.

| | Video | Notebook | Length |
|---|---|---|---|
| <a href="assets/videos/session2_intro.mp4"><img src="assets/images/readme/thumbs/session2_intro.jpg" width="160" alt="Intro: a real call"></a> | **Intro** · a real call to the agent | all | 1:59 |
| <a href="assets/videos/session2_conveyor_belt.mp4"><img src="assets/images/readme/thumbs/session2_conveyor_belt.jpg" width="160" alt="The conveyor belt explainer"></a> | **The conveyor belt** · how a voice agent works | all | 5:33 |
| <a href="assets/videos/s2v01_why_frames.mp4"><img src="assets/images/readme/thumbs/s2v01_why_frames.jpg" width="160" alt="Why frames"></a> | **01** · Why frames | Notebook 1 | 1:21 |
| <a href="assets/videos/s2v02_frames_and_kinds.mp4"><img src="assets/images/readme/thumbs/s2v02_frames_and_kinds.jpg" width="160" alt="Frames and their three kinds"></a> | **02** · Frames and their three kinds | Notebook 1 | 1:28 |
| <a href="assets/videos/s2v03_inside_a_processor.mp4"><img src="assets/images/readme/thumbs/s2v03_inside_a_processor.jpg" width="160" alt="Inside a processor"></a> | **03** · Inside a processor | Notebook 1 | 1:29 |
| <a href="assets/videos/s2v04_pipeline_worker_runner.mp4"><img src="assets/images/readme/thumbs/s2v04_pipeline_worker_runner.jpg" width="160" alt="Pipeline, worker and runner"></a> | **04** · Pipeline, worker and runner | Notebook 2 | 1:04 |
| <a href="assets/videos/s2v05_end_vs_cancel.mp4"><img src="assets/images/readme/thumbs/s2v05_end_vs_cancel.jpg" width="160" alt="EndFrame vs CancelFrame"></a> | **05** · EndFrame vs CancelFrame | Notebook 2 | 0:59 |
| <a href="assets/videos/s2v06_interruption.mp4"><img src="assets/images/readme/thumbs/s2v06_interruption.jpg" width="160" alt="An interruption, step by step"></a> | **06** · An interruption, step by step | Notebook 2 | 1:15 |
| <a href="assets/videos/s2v07_what_is_a_service.mp4"><img src="assets/images/readme/thumbs/s2v07_what_is_a_service.jpg" width="160" alt="What is a service?"></a> | **07** · What is a service? | Notebook 3 | 1:18 |
| <a href="assets/videos/s2v08_one_voice_turn.mp4"><img src="assets/images/readme/thumbs/s2v08_one_voice_turn.jpg" width="160" alt="One voice turn"></a> | **08** · One voice turn | Notebook 3 | 1:16 |
| <a href="assets/videos/s2v09_llm_has_no_memory.mp4"><img src="assets/images/readme/thumbs/s2v09_llm_has_no_memory.jpg" width="160" alt="The LLM has no memory"></a> | **09** · The LLM has no memory | Notebook 4 | 1:03 |
| <a href="assets/videos/s2v10_tool_calls_and_filler.mp4"><img src="assets/images/readme/thumbs/s2v10_tool_calls_and_filler.jpg" width="160" alt="Tool calls and the filler"></a> | **10** · Tool calls and the filler | Notebook 4 | 1:15 |
| <a href="assets/videos/s2v11_flows.mp4"><img src="assets/images/readme/thumbs/s2v11_flows.jpg" width="160" alt="Flows"></a> | **11** · Flows | Notebook 4 | 1:11 |
| <a href="assets/videos/s2v12_vad.mp4"><img src="assets/images/readme/thumbs/s2v12_vad.jpg" width="160" alt="VAD: is someone speaking?"></a> | **12** · VAD: is someone speaking? | Notebook 5 | 1:19 |
| <a href="assets/videos/s2v13_smart_turn.mp4"><img src="assets/images/readme/thumbs/s2v13_smart_turn.jpg" width="160" alt="Smart Turn: are you done?"></a> | **13** · Smart Turn: are you done? | Notebook 5 | 1:18 |
| <a href="assets/videos/s2v14_barge_in.mp4"><img src="assets/images/readme/thumbs/s2v14_barge_in.jpg" width="160" alt="Barge-in"></a> | **14** · Barge-in | Notebook 5 | 1:17 |
| <a href="assets/videos/s2v15_transports.mp4"><img src="assets/images/readme/thumbs/s2v15_transports.jpg" width="160" alt="Transports"></a> | **15** · Transports | Notebook 6 | 1:19 |
| <a href="assets/videos/s2v16_phone_call_path.mp4"><img src="assets/images/readme/thumbs/s2v16_phone_call_path.jpg" width="160" alt="A phone call, step by step"></a> | **16** · A phone call, step by step | Notebook 6 | 1:25 |

<div align="center">
<a href="assets/videos/s2v06_interruption.mp4"><img src="assets/images/readme/video-frames.png" alt="Four frames from the concept videos: inside a processor, an interruption, tool calls and the filler, a phone call step by step" width="85%"></a>
<br><sub>Four of the sixteen concept videos.</sub>
</div>

## 🗂️ Project structure

```text
bots/
  acme_agent.py          the voice pipeline, turn-taking, filler, post-call summary
  acme_flow.py           the conversation (help -> wrap_up / transfer) and the tools
  dashboard_events.py    sends live events to the dashboard (fire and forget)
  simple_agent.py        the small complete agent from Notebook 6
store/
  seed.py                builds store/acme.db (dates are relative to today)
  db.py                  the typed query functions the tools use
dashboard/
  server.py              FastAPI: receives events, serves the page and read-only data
  index.html, static/    the one-page UI (five tabs, light and dark)
notebooks/               six notebooks + pipecat_helpers.py
learn/                   PIPECAT_GUIDE.md, PROJECT_WALKTHROUGH.md
tests/                   test_acme_text.py, conversation_eval.py, eval_results.md
assets/
  diagrams/              23 concept diagrams (SVG)
  videos/                2 overview videos + 16 concept videos (+ posters/)
  images/readme/         the pictures in this README
scripts/                 how the notebooks, diagrams, videos, deck and walkthrough are made
Makefile                 one-word commands for everything
CLASS.md                 the class-day runbook
.env.example             the keys you need (copy to .env)
```

<details>
<summary><b>Rebuild the materials</b> (diagrams, notebooks, videos, deck, walkthrough)</summary>

<br>

| What | Command |
|---|---|
| Concept diagrams | `make diagrams` (`uv run python scripts/diagrams.py`) |
| Notebooks (from `scripts/nbsrc/*.py`) | `uv run python scripts/build_notebooks.py` (add `--execute` to run them; `make notebooks` does both) |
| Call Journey page | `make journey` (`python3 scripts/walkthrough/build.py`) |
| A concept video | `.venv/bin/python scripts/videos/make_s2v06_interruption.py` (one script per video, in `scripts/videos/`) |
| The conveyor-belt explainer | `python scripts/videos/conveyor/build.py` (`tts`, `render`, `assemble`) |
| The 2-minute intro (a real call) | `uv run python scripts/promo/render.py --final` (call script: `scripts/promo/CALL_SCRIPT.md`) |
| Slide deck | sources in `scripts/deck/project/`; check with `python scripts/deck/check.py` |

</details>

## ⚖️ One agent, three ways

We **build** it with Pipecat, then **compare** the same agent with the two other popular choices:

| | **Pipecat** (we build with this) | **LiveKit Agents** | **Vapi** |
|---|---|---|---|
| What it is | open-source Python framework | open-source framework + cloud | hosted platform |
| Code | a pipeline you can see: `stt -> llm -> tts` | an `AgentSession` that runs the pipeline for you | none: a dashboard |
| Phone calls | Twilio streams the call over a WebSocket | native SIP; buy numbers directly | built in |
| Best for | learning, flexibility, any provider | phone at scale, multi-party, video | launching fast |

> The LiveKit and Vapi versions are planned comparisons, not built yet.

## 🙏 Credits

**Previous session:** [voice-agents-session1](https://github.com/fnusatvik07/voice-agents-session1), how a voice agent works, built by hand. Built with [**Pipecat**](https://github.com/pipecat-ai/pipecat) and [Pipecat Flows](https://github.com/pipecat-ai/pipecat-flows). Listening by Deepgram or AssemblyAI, speaking by Cartesia, the LLM by OpenAI, the phone line by Twilio.
