<div align="center">

# Voice Agents · Session 2

### Build a real phone agent: call it, and it helps you

**Pipecat** · **Deepgram** · **Twilio** · a real store database · compared with **LiveKit** and **Vapi**

![Python](https://img.shields.io/badge/python-3.11%2B-3776AB?logo=python&logoColor=white)
![Pipecat](https://img.shields.io/badge/Pipecat-1.18-6B4CE6)
![Twilio](https://img.shields.io/badge/Twilio-phone%20number-F22F46?logo=twilio&logoColor=white)
![Level](https://img.shields.io/badge/level-after%20session%201-2ea44f)

</div>

---

## 🎯 What we build

**Acme Electronics** (a made-up store) gets an AI phone line. You dial a real number and the agent:

| You say | The agent |
|---|---|
| “Where is my order 1042?” | looks it up in the database: “Shipped yesterday, arriving Friday.” |
| “Do you have the X200 headphones in black?” | checks stock and price |
| “I want to return my speaker.” | explains the policy and creates a return |
| “What time do you close?” | answers from the store's information |
| “Can I talk to a person?” | transfers the call to a human |

## 🧠 What this session teaches

Session 1 built the pipeline by hand. Session 2 adds the engineering that makes a voice agent real:

| Layer | What we add |
|---|---|
| **Framework** | the same `LISTEN → THINK → SPEAK` pipeline, in **Pipecat** |
| **Conversation** | interruptions (talk over the agent and it stops), knowing when you've finished (Smart Turn), “let me check that…” while a tool runs |
| **Connection** | a **real phone number** (Twilio): the call's audio arrives over a WebSocket, just like Session 1's browser |
| **Brain** | a conversation flow (one "help" node that greets then answers with tools, then wrap up or transfer), tools on a real database, transfer to a human, a summary after the call |
| **Choices** | swap any part in one line: Deepgram ↔ AssemblyAI, Cartesia ↔ ElevenLabs, Sandwich ↔ Speech-to-Speech |

## ⚖️ One agent, three ways

We **build** it with Pipecat, then **compare** the same agent with the two other popular choices:

| | **Pipecat** (we build with this) | **LiveKit Agents** | **Vapi** |
|---|---|---|---|
| What it is | open-source Python framework | open-source framework + cloud | hosted platform |
| Code | a pipeline you can see: `stt → llm → tts` | an `AgentSession` that runs the pipeline for you | none: a dashboard |
| Phone calls | Twilio streams the call over a WebSocket | native SIP; buy numbers directly | built in |
| Best for | learning, flexibility, any provider | phone at scale, multi-party, video | launching fast |

## 📓 Learn Pipecat first: six notebooks

Before building the project, these notebooks teach the Pipecat SDK from zero, every line explained, with live demos you can run and hear.

| # | Notebook | You learn | Keys needed |
|---|---|---|---|
| 1 | [Frames and processors](notebooks/1_frames_and_processors.ipynb) | what a frame is, the three kinds, writing your own processor, your first pipeline | none |
| 2 | [Pipelines and workers](notebooks/2_pipelines_and_workers.ipynb) | `Pipeline`, `PipelineWorker`, `WorkerRunner`; `EndFrame` vs `CancelFrame`; observers; an interruption, seen happening | none |
| 3 | [Services: listen, think, speak](notebooks/3_services_listen_think_speak.ipynb) | AssemblyAI, OpenAI and Cartesia inside a pipeline; a complete voice turn on a real recording; swapping a service | OpenAI, AssemblyAI, Cartesia |
| 4 | [Memory, tools and flows](notebooks/4_memory_tools_and_flows.ipynb) | `LLMContext`, tools, the "let me check that…" filler, Pipecat Flows | OpenAI, Cartesia |
| 5 | [Turn-taking and interruptions](notebooks/5_turn_taking_and_interruptions.ipynb) | VAD and Smart Turn on a real recording, turn strategies, tuning interruptions | none |
| 6 | [Transports and a complete agent](notebooks/6_transports_and_a_complete_agent.ipynb) | browser and phone transports, Twilio's audio format, [`bots/simple_agent.py`](bots/simple_agent.py) block by block | for running the agent |

```bash
cd session2
uv sync                       # install everything (Python 3.11–3.13)
cp .env.example .env          # then add your keys
uv run jupyter lab notebooks  # open the notebooks

uv run bots/simple_agent.py   # the complete agent → http://localhost:7860/client
```

The written companion is [learn/PIPECAT_GUIDE.md](learn/PIPECAT_GUIDE.md).

## ▶️ Run the project

```bash
uv sync
cp .env.example .env                      # add your keys (table below)
uv run python store/seed.py               # 1. create store/acme.db (run again any time to reset)
uv run dashboard/server.py                # 2. live dashboard: http://localhost:8091
uv run bots/acme_agent.py                 # 3. the agent, in the browser: http://localhost:7860/client
uv run python tests/test_acme_text.py     # optional: test the flow and tools with typed messages (needs OPENAI_API_KEY)
```

**On a real phone** (needs the Twilio keys; see Notebook 6 for the Twilio and ngrok setup):

```bash
ngrok http 7860                                          # note the host, e.g. abc123.ngrok-free.app
uv run bots/acme_agent.py -t twilio -x abc123.ngrok-free.app
# point your Twilio number's "A call comes in" webhook at https://abc123.ngrok-free.app
```

The dashboard is optional: the agent runs the same without it. If port 8091 is busy, start it with
`DASHBOARD_PORT=8092` and start the agent with `DASHBOARD_URL=http://localhost:8092`.

| File | What it is |
|---|---|
| [`store/seed.py`](store/seed.py), [`store/db.py`](store/db.py) | the database and the typed query functions the tools use |
| [`bots/acme_flow.py`](bots/acme_flow.py) | the conversation (one "help" node, wrap up, transfer) and the tools, no audio |
| [`bots/acme_agent.py`](bots/acme_agent.py) | the voice pipeline, turn-taking, filler, post-call summary |
| [`bots/dashboard_events.py`](bots/dashboard_events.py) | sends live events to the dashboard (fire and forget) |
| [`dashboard/`](dashboard/) | the live call dashboard (FastAPI + one HTML page); shows `TWILIO_PHONE_NUMBER` in its header |
| [`learn/PROJECT_WALKTHROUGH.md`](learn/PROJECT_WALKTHROUGH.md) | the teacher's guide to this code, in presenting order |

## 🗂️ Plan

| Step | Status |
|---|---|
| Store database (products, customers, orders, returns) | done: [`store/`](store/) |
| The agent in Pipecat, talking in the browser | done: [`bots/acme_agent.py`](bots/acme_agent.py) |
| Interruptions, Smart Turn, fillers | done (min 2 words to interrupt, no interrupting a running tool) |
| Twilio phone number + transfer to a human | code done; untested until you add a Twilio number |
| Conversation flow + post-call summary | done: [`bots/acme_flow.py`](bots/acme_flow.py) |
| Live dashboard of every call (like Session 1's Agent Studio) | done: [`dashboard/`](dashboard/) |
| The same agent in LiveKit (comparison) | to build |
| The same agent in Vapi (comparison) | to build |
| Slides, videos, class guide | to build |

## 🔑 You will need

| Key | For | Required? |
|---|---|---|
| `OPENAI_API_KEY` | the LLM (and the post-call summary) | yes |
| `CARTESIA_API_KEY` | speaking | yes |
| `DEEPGRAM_API_KEY` | listening in the project (free credit on sign-up) | no: without it the agent listens with AssemblyAI |
| `ASSEMBLYAI_API_KEY` | listening in the notebooks, and in the project when there is no Deepgram key | yes, unless you have Deepgram |
| `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN` + one phone number | the phone line, and redirecting the call to a human | only for phone calls |
| `HUMAN_AGENT_NUMBER` | the number "talk to a person" transfers to (e.g. `+15551234567`) | only for transfers; without it the agent explains it would transfer, and carries on |
| `LLM_MODEL` | which OpenAI model (default `gpt-5.4-mini`) | no |
| `LIVEKIT_*` (free cloud project) · `VAPI_API_KEY` | the two comparisons | later |

**Previous session:** [voice-agents-session1](https://github.com/fnusatvik07/voice-agents-session1): how a voice agent works, built by hand.
