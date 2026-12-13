from nb_common import NB, SETUP, banner, callout


def build():
    nb = NB()
    nb.md(banner(6, "Transports and a complete agent", "Connect real ears and a real mouth: the browser microphone, or a phone line. Then the whole agent in one file, explained block by block."))
    nb.md(r"""
## What you'll learn
1. **What a transport is**: the part that connects the pipeline to the outside world.
2. **Phone audio**: what Twilio actually sends and receives, and how Pipecat converts it.
3. **A complete agent in one file** (`bots/simple_agent.py`), explained block by block.
4. **Running it** in your browser, and then on a real phone number.
""")
    nb.code(SETUP)

    # ------------------------------------------------------------------ 1
    nb.md(r"""
## 1 · What is a transport?
**The problem.** In Notebooks 1–5 we put frames in by hand (`queue_frame`) and collected the voice ourselves. A real agent needs **real ears and a real mouth**, and they come in very different forms: a browser tab, a phone call, a mobile app. Each speaks its own network protocol and its own audio format. You don't want to rewrite your agent for each one.

**The idea.** Put all of that at the two **ends** of the pipeline, in one component: the **transport**. It turns whatever the outside world sends into frames, and frames back into whatever the outside world expects. The middle of the pipeline never knows whether the caller is on a phone or in a browser.
""")
    nb.video("s2v15_transports", "transports: ears and mouth")
    nb.diagram("transport_ends")
    nb.md(r"""
A transport gives you two processors:
- **`transport.input()`**, the **first** stage: turns the caller's incoming audio into `InputAudioRawFrame`s;
- **`transport.output()`**, near the **end**: turns `TTSAudioRawFrame`s back into sound for the caller, **at the right speed**, and sends `BotStartedSpeakingFrame` / `BotStoppedSpeakingFrame`.

Swap the transport and the same agent talks through a different channel:

| Transport | The caller uses | Good for |
|---|---|---|
| **SmallWebRTC** | a browser tab with a microphone | development: free, nothing to sign up for |
| **Daily** / **LiveKit** | a web or mobile app (WebRTC rooms) | apps with video, many users |
| **FastAPI WebSocket** + a **serializer** | a **phone** via Twilio, Telnyx, Plivo, Exotel | **phone lines** |
| **Local audio** | your laptop's microphone and speakers | quick tests |
""")
    nb.md(r"""
In code, the full pipeline is the one from Notebook 3 with the transport's two halves added. Note that `transport.output()` comes **before** `assistant_agg`, so only what the caller actually heard is remembered:
""")
    nb.code(r'''draw_pipeline(["transport.input()", "STT", "user_agg", "LLM", "TTS", "transport.output()", "assistant_agg"],
              title="The complete agent: the transport is at both ends",
              highlight=[0, 5],
              notes=["caller's voice in", "listen", "turn-taking", "think", "speak", "bot's voice out", "remember"])''')

    # ------------------------------------------------------------------ 2
    nb.md(r"""
## 2 · Phone audio: what Twilio sends
When someone calls your Twilio number, Twilio opens a **WebSocket** (a connection that stays open so both sides can send messages at any time) to your server and sends the call audio as small **JSON messages**.

**The problem.** The phone network and your pipeline describe sound differently. Phone lines were designed decades ago to squeeze voice into as little data as possible: fewer measurements per second, and each measurement squashed into 1 byte with a trick called **μ-law**. AI speech services want cleaner audio.

| | Phone line (Twilio) | Our pipeline |
|---|---|---|
| measurements per second | **8,000** (phone quality) | 16,000 in, 24,000 out |
| bytes per measurement | **1** (squeezed with **μ-law**) | 2 (plain PCM) |
| a 20 ms message | **160 bytes** | 640 bytes at 16,000 Hz |

**The idea.** A **serializer**: a translator that sits inside the transport and converts in both directions.
""")
    nb.diagram("phone_audio")
    nb.md(r"""
The **serializer** converts between the two. `TwilioFrameSerializer` turns Twilio's JSON into `InputAudioRawFrame`s, and the bot's `TTSAudioRawFrame`s back into Twilio's JSON. Let's run it by hand:
""")
    nb.code(r'''import base64, json
from pipecat.frames.frames import OutputAudioRawFrame
from pipecat.serializers.twilio import TwilioFrameSerializer

serializer = TwilioFrameSerializer(
    stream_sid="MZ-demo-stream",                                          # Twilio's id for this call's audio
    params=TwilioFrameSerializer.InputParams(auto_hang_up=False),        # don't try to hang up via Twilio's API
)
from types import SimpleNamespace
await serializer.setup(SimpleNamespace(audio_in_sample_rate=16000))      # our pipeline hears at 16,000 Hz

# ── what Twilio SENDS us: 20 ms of the caller's voice ──
twilio_message = json.dumps({"event": "media", "streamSid": "MZ-demo-stream",
                             "media": {"payload": base64.b64encode(bytes([0xFF] * 160)).decode()}})
frame = await serializer.deserialize(twilio_message)
print("Twilio → pipeline")
print("  message :", twilio_message[:90], "…")
print(f"  becomes : {type(frame).__name__}, {frame.sample_rate:,} Hz, {len(frame.audio)} bytes")''')
    nb.md(r"""
| Code | What it does |
|---|---|
| `TwilioFrameSerializer(stream_sid=...)` | One serializer per call. `stream_sid` identifies the call's audio stream; the runner fills it in from Twilio's first message. |
| `auto_hang_up=False` | When the pipeline ends, the serializer can hang up the call through Twilio's API; that needs your Twilio keys. We turn it off for this demo. |
| `serializer.setup(...)` | Tells it the sample rate our pipeline listens at (16,000 Hz), so it knows what to convert the caller's audio to. In a real call, the pipeline does this automatically when it starts; here we pass just that one number. |
| `serializer.deserialize(message)` | Twilio JSON → frame: decode base64, expand μ-law (1 byte → 2), convert 8,000 Hz → 16,000 Hz. **160 bytes became 640.** |
""")
    nb.code(r'''# ── what we SEND Twilio: 0.1 s of the bot's voice ──
bot_voice = OutputAudioRawFrame(audio=bytes(4800), sample_rate=24000, num_channels=1)   # 0.1 s at 24,000 Hz
message = await serializer.serialize(bot_voice)
payload = base64.b64decode(json.loads(message)["media"]["payload"])
print("pipeline → Twilio")
print(f"  frame   : {type(bot_voice).__name__}, {bot_voice.sample_rate:,} Hz, {len(bot_voice.audio):,} bytes")
print(f"  becomes : {message[:80]} …")
print(f"  payload : {len(payload)} bytes of μ-law at 8,000 Hz")''')
    nb.md(r"""
`serializer.serialize(frame)` does the opposite: 24,000 Hz → 8,000 Hz, 2 bytes → 1 byte (μ-law), base64, JSON. **4,800 bytes became 800**: the same 0.1 seconds of sound.

You never call these yourself. The runner creates the serializer for every call, and `transport.input()` / `transport.output()` use it. But now you know exactly what travels down the phone line.
""")
    nb.md(callout("idea", "Phone audio is 8,000 Hz, 1 byte: the lowest quality in the whole pipeline. That's one reason speech-to-text makes more mistakes on calls than in a browser, and why phone-tuned STT models exist."))

    # ------------------------------------------------------------------ 3
    nb.md(r"""
## 3 · The complete agent, block by block
Everything from this series fits in **one file**: [`bots/simple_agent.py`](../bots/simple_agent.py). It's Acme Electronics' order line: it greets the caller, looks up orders with a tool, says "let me check that…" while it does, and remembers the conversation.

The cell below reads the file and shows it one block at a time, so what you read here is always exactly the code that runs.
""")
    nb.code(r'''AGENT = (ROOT / "bots" / "simple_agent.py").read_text()

def show_block(number):
    """Show one numbered block ('# ---- 3. ...') of the agent file."""
    parts = AGENT.split("# ----------------------------------------------------------------")
    block = next(p for p in parts if p.strip().startswith(f"{number}."))
    title, code = block.strip().split("\n", 1)
    display(Markdown(f"**Block {title.strip()}**\n```python\n{code.strip()}\n```"))

print(f"bots/simple_agent.py: {len(AGENT.splitlines())} lines")''')

    nb.code(r'''show_block(1)''')
    nb.md(r"""
**Block 1 · Imports and keys.** Each import is something you've used in this series:

| Import | Used for | Notebook |
|---|---|---|
| `SileroVADAnalyzer` | hearing when the caller speaks | 5 |
| `LLMRunFrame`, `TTSSpeakFrame` | "LLM, reply now" / "say this" | 3, 4 |
| `Pipeline`, `PipelineWorker`, `WorkerRunner` | building and running the pipeline | 2 |
| `LLMContext`, `LLMContextAggregatorPair`, `LLMUserAggregatorParams` | memory and turn-taking | 3, 4, 5 |
| `RunnerArguments`, `create_transport` | the dev runner: **new here** (block 4) | 6 |
| the three services, `FunctionCallParams` | listen, think, speak; tools | 3, 4 |
| `TransportParams`, `FastAPIWebsocketParams` | settings for the browser / phone transport | 6 |

`load_dotenv(override=True)` reads your keys from `.env` into `os.environ`.
""")
    nb.code(r'''show_block(2)''')
    nb.md(r"""
**Block 2 · The data and the tool.** Exactly Notebook 4's tool: `params` first, the docstring tells the AI what it does, `params.result_callback(...)` hands back the result. `logger.info` prints a line in the terminal when it runs, handy during a live demo. `INSTRUCTIONS` is the bot's standing instructions; note *"your words will be spoken aloud"*.

In the Session 2 project, `ORDERS` becomes a real SQLite database.
""")
    nb.code(r'''show_block(3)''')
    nb.md(r"""
**Block 3 · One call = one pipeline.** `run_bot` runs **once for every call**, so every caller gets fresh services, a fresh conversation and their own pipeline.

| Part | What it does | Notebook |
|---|---|---|
| **3a** | creates the three services: AssemblyAI listens, OpenAI thinks, Cartesia speaks | 3 |
| **3b** | the filler: when the AI picks a tool, say "Let me check that for you." | 4 |
| **3c** | the conversation (with the tool) and the aggregators; `SileroVADAnalyzer` for turn-taking (Smart Turn is on by default) | 4, 5 |
| **3d** | the pipeline. Note `transport.input()` first, `transport.output()` **before** `assistant_aggregator`, so only what the caller actually heard is remembered | 1, 6 |
| **3e** | the worker and the runner. `idle_timeout_secs` ends a call after a long silence; `handle_sigint` lets Ctrl+C stop cleanly | 2 |
| **3f** | **transport events**: `on_client_connected` adds a "greet the caller" instruction and sends `LLMRunFrame`, so **the bot speaks first**. `on_client_disconnected` stops everything when the caller hangs up | new |
""")
    nb.code(r'''show_block(4)''')
    nb.md(r"""
**Block 4 · Connect a transport and start.** This is Pipecat's **development runner**: one file that works with many transports.

| Code | What it does |
|---|---|
| `transport_params` | settings for each transport you support. `audio_in_enabled` / `audio_out_enabled`: this agent hears and speaks. |
| `async def bot(runner_args)` | the runner calls this **for every new caller**. |
| `create_transport(runner_args, transport_params)` | builds the right transport for how you started the program: browser or phone. For Twilio it also creates the `TwilioFrameSerializer` from section 2. |
| `main()` | starts a small web server on port **7860**: a test page for the browser, plus the webhook and WebSocket for Twilio. |
""")

    # ------------------------------------------------------------------ 4
    nb.md(r"""
## 4 · Run it in your browser
Open a **terminal** (not this notebook) in the `session2` folder:

```bash
uv run bots/simple_agent.py
```

Then open **http://localhost:7860/client**, click **Connect**, allow the microphone, and talk:

> *"Hi, where's my order? It's 1042."*

You'll hear the greeting, then *"Let me check that for you"*, then the answer. Try **interrupting** it mid-sentence. Press **Ctrl+C** in the terminal to stop.

| What happens | Where in the code |
|---|---|
| the page connects to the server (WebRTC) | the runner, `create_transport` → SmallWebRTC |
| *"Hi, thanks for calling Acme…"* | `on_client_connected` → `LLMRunFrame` |
| you speak; it waits until you finish | `SileroVADAnalyzer` + Smart Turn |
| *"Let me check that for you"* | `on_function_calls_started` |
| `tool order_status(1042) -> …` appears in the terminal | `order_status` |
| you interrupt; it stops at once | `InterruptionFrame` (Notebooks 2 and 5) |
""")
    nb.md(callout("warn", "Use <b>headphones</b>. Otherwise the microphone hears the bot through your speakers, thinks you're interrupting, and the bot keeps cutting itself off."))

    # ------------------------------------------------------------------ 5
    nb.md(r"""
## 5 · Run it on a real phone number
The **same file** answers phone calls. You need three things:

| You need | Why | Where |
|---|---|---|
| a **Twilio** account and phone number | the number people call | twilio.com → Phone Numbers → Buy a number |
| **ngrok** | gives your laptop a public web address Twilio can reach | ngrok.com (free), then `ngrok http 7860` |
| this agent running with `-t twilio` | so the runner speaks Twilio's language | below |

**Step by step:**

```bash
# terminal 1: a public address for port 7860
ngrok http 7860                      # copy the host it shows, e.g. abc123.ngrok-free.app

# terminal 2: the agent, in phone mode
uv run bots/simple_agent.py -t twilio -x abc123.ngrok-free.app
```

Then in Twilio: **Phone Numbers → your number → Voice configuration → "A call comes in" → Webhook → `https://abc123.ngrok-free.app/` (HTTP POST)** → Save. Now call the number.

**What happens on a call.** Notice it's two separate conversations between Twilio and your server: first a quick HTTP question ("what should I do with this call?"), then a long-lived WebSocket that carries the audio both ways until someone hangs up.

| Step | |
|---|---|
| 1 | Someone calls your Twilio number. |
| 2 | Twilio asks your webhook (`POST /`) what to do. The runner replies *"connect the audio to `wss://abc123…/ws`"*. |
| 3 | Twilio opens that WebSocket and starts sending the caller's audio (section 2's JSON). |
| 4 | The runner calls `bot()`: a new pipeline for this call, with a `TwilioFrameSerializer`. |
| 5 | The conversation runs exactly as in the browser. |
| 6 | The caller hangs up → `on_client_disconnected` → `runner.cancel()`. |
""")
    nb.video("s2v16_phone_call_path", "a phone call's path")
    nb.diagram("phone_call_path")
    nb.md(callout("try", "Change <code>INSTRUCTIONS</code> in <code>bots/simple_agent.py</code>, add order <code>\"1044\"</code> to <code>ORDERS</code>, restart the agent and ask about it. Nothing else needs to change."))

    # ------------------------------------------------------------------ recap
    nb.md(r"""
## ✅ Series recap: Pipecat in one page

| Notebook | You learned |
|---|---|
| **1 · Frames and processors** | everything is a frame (system / data / control); a processor receives frames and pushes them on |
| **2 · Pipelines and workers** | `Pipeline` + `PipelineWorker` + `WorkerRunner`; `EndFrame` vs `CancelFrame`; observers; interruptions empty the queues |
| **3 · Services** | STT, LLM and TTS are processors that call AI companies; swap one with one line |
| **4 · Memory, tools and flows** | `LLMContext` is the memory; tools with `params.result_callback`; the filler; Flows for multi-step calls |
| **5 · Turn-taking** | VAD hears voice; Smart Turn hears *finished*; strategies and mute settings control interruptions |
| **6 · Transports** | the transport is the ears and mouth; serializers speak the phone line's format; one file runs in a browser or on a phone |

**Next, the Session 2 project:** we turn `simple_agent.py` into Acme Electronics' full support line: a real database, more tools (stock, returns, store hours, transfer to a human), a Flow, a live call dashboard, and a real phone number the class can call. Then we build the same agent in LiveKit and Vapi and compare.
""")
    return nb
