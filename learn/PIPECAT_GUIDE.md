# Pipecat, explained (version 1.18)

Everything here is checked against Pipecat 1.18's real code and its official examples.

## 1 · The idea in one sentence

**Pipecat is Session 1's `LISTEN | THINK | SPEAK` pipeline, made into a framework.**
It does the plumbing we wrote by hand (streaming, passing messages, the WebSocket) and adds what we skipped: interruptions, smart turn-taking, phone calls, flows.

| Session 1 (LangChain, by hand) | Pipecat |
|---|---|
| a message (`stt_output`, `agent_chunk`, `tts_chunk`) | a **frame** (`TranscriptionFrame`, `LLMTextFrame`, `TTSAudioRawFrame`) |
| a stage (`_stt_stream`, `_agent_stream`, `_tts_stream`) | a **processor** (`AssemblyAISTTService`, `OpenAILLMService`, `CartesiaTTSService`) |
| `pipeline = A \| B \| C` | `Pipeline([a, b, c])` |
| our WebSocket server | a **transport** (browser WebRTC, Twilio phone, …) |
| `pipeline.atransform(...)` | a **worker** run by a **runner** |

## 2 · The five building blocks

### ① Frames: the messages
Everything that moves through Pipecat is a frame: a small Python object with a type and some data. There are **three kinds**, and the difference matters:

| Kind | Examples | Behaviour |
|---|---|---|
| **SystemFrame** | `StartFrame`, `InputAudioRawFrame`, `UserStartedSpeakingFrame`, `InterruptionFrame` | jumps the queue; **never thrown away** |
| **DataFrame** | `TranscriptionFrame`, `LLMTextFrame`, `TTSAudioRawFrame`, `TTSSpeakFrame` | processed in order; **thrown away when the user interrupts** |
| **ControlFrame** | `EndFrame`, `LLMFullResponseStartFrame` / `EndFrame`, `TTSStartedFrame` | processed in order; also thrown away on interrupt |

This is how interruptions work: when you talk over the bot, an `InterruptionFrame` (a system frame) rushes through the pipeline, and every processor drops the reply text and audio still waiting in its queue.

The frames you'll see in a voice agent, in order:
```
InputAudioRawFrame            the caller's voice, a small piece at a time
UserStartedSpeakingFrame      the caller began talking (VAD noticed)
InterimTranscriptionFrame     "can I get a…"          (like stt_chunk)
TranscriptionFrame            "can I get a sandwich?" (like stt_output)
UserStoppedSpeakingFrame      the caller has finished (Smart Turn decided)
LLMFullResponseStartFrame     the reply begins
LLMTextFrame × many           "Sure", "!", " One", …  (like agent_chunk)
FunctionCallInProgressFrame   the LLM is using a tool
LLMFullResponseEndFrame       the reply is complete (like agent_end)
TTSStartedFrame
TTSAudioRawFrame × many       the voice                (like tts_chunk)
TTSStoppedFrame
BotStartedSpeakingFrame / BotStoppedSpeakingFrame
```

### ② Processors: the stages
A processor receives frames, does something, and passes frames on. Every service (STT, LLM, TTS) is a processor, and you can write your own:

```python
from pipecat.frames.frames import Frame, TextFrame
from pipecat.processors.frame_processor import FrameDirection, FrameProcessor

class Shout(FrameProcessor):
    async def process_frame(self, frame: Frame, direction: FrameDirection):
        await super().process_frame(frame, direction)     # always first: lets Pipecat handle Start/End/etc.
        if isinstance(frame, TextFrame):
            await self.push_frame(TextFrame(frame.text.upper()), direction)   # change it
        else:
            await self.push_frame(frame, direction)       # pass everything else on, untouched
```

These are Session 1's three rules: **pass everything on, react to the frames you care about, add new ones.**
`push_frame` sends a frame to the next processor. Frames normally flow **downstream** (left to right), but a processor can also push **upstream** (right to left), for example to tell earlier stages the bot has started speaking.

### ③ Pipeline: the order
```python
pipeline = Pipeline([
    transport.input(),      # the caller's audio comes in (browser or phone)
    stt,                    # LISTEN: audio → TranscriptionFrame
    user_aggregator,        # adds what the caller said to the conversation memory
    llm,                    # THINK: memory → LLMTextFrames (and tool calls)
    tts,                    # SPEAK: text → TTSAudioRawFrames
    transport.output(),     # the bot's audio goes out
    assistant_aggregator,   # adds what the bot actually said to the memory
])
```

### ④ Worker and runner: running it
```python
worker = PipelineWorker(pipeline)            # runs one pipeline: queues, interruptions, start/stop
runner = WorkerRunner()                      # runs workers until the call ends; handles Ctrl+C
await runner.add_workers(worker)
await worker.queue_frames([LLMRunFrame()])   # push frames in from outside, e.g. "say hello first"
await runner.run()
```
⚠️ Older tutorials say `PipelineTask` and `PipelineRunner`. Those names are deprecated since 1.3; use `PipelineWorker` and `WorkerRunner`.

### ⑤ Transports: how the caller connects
The transport is the edge of the pipeline: `transport.input()` and `transport.output()`.
- **SmallWebRTC**: talk from your browser (testing, demos).
- **Twilio** (a WebSocket transport with `TwilioFrameSerializer`): a real phone call. The serializer translates Twilio's phone audio (8,000 measurements a second, compressed) into Pipecat frames and back.
- Also Daily, LiveKit, Telnyx, Plivo, Vonage and others.

**The same pipeline works with every transport.** Only the first and last item change.

## 3 · The pieces around the pipeline

**Services.** `OpenAILLMService`, `AssemblyAISTTService`, `DeepgramSTTService`, `CartesiaTTSService`, `ElevenLabsTTSService` and many more. Swapping a provider means changing one line.

**Context and aggregators (memory).** `LLMContext` holds the conversation. `LLMContextAggregatorPair(context)` gives two processors:
- the **user aggregator** collects the caller's words into the context once their turn ends;
- the **assistant aggregator** sits after `transport.output()`, so it records only what the bot **actually said**. If you interrupt it halfway, only the half you heard goes into memory.

**Tools.** A tool is an async function whose docstring the LLM reads, as in Session 1:
```python
async def order_status(params: FunctionCallParams, order_number: str):
    """Look up an order's delivery status.

    Args:
        order_number: the order number the caller gives, e.g. "1042".
    """
    await params.result_callback({"status": "shipped", "arriving": "Friday"})

context = LLMContext(tools=[order_status])
```
The **filler** ("let me check that…") is a single event handler:
```python
@llm.event_handler("on_function_calls_started")
async def say_filler(service, calls):
    await tts.queue_frame(TTSSpeakFrame("Let me check that for you."))
```

**Turn-taking and interruptions.** These are the defaults, so you get them without writing anything:
- **start** of the caller's turn: VAD hears speech, or a transcription arrives;
- **end** of the caller's turn: **Smart Turn v3**, a small local model that listens to the audio and predicts "has the caller finished?", not just "was there silence?";
- interrupting the bot is on.

You can tune them, for example "only count it as an interruption after 3 words":
```python
LLMContextAggregatorPair(context, user_params=LLMUserAggregatorParams(
    user_turn_strategies=UserTurnStrategies(start=[MinWordsUserTurnStartStrategy(min_words=3)]),
    vad_analyzer=SileroVADAnalyzer(),
))
```

**Events.** For example, `@transport.event_handler("on_client_connected")` can make the bot greet first, and `on_client_disconnected` can end the worker.

**Flows** (`pipecat.flows`, now built in). A conversation as named steps, each with its own instructions and tools: greet → identify the caller → help → wrap up. Good for support lines.

**The development runner.** `from pipecat.runner.run import main; main()` turns your `bot.py` into a local server. It serves a browser test page (WebRTC) and a WebSocket that Twilio can call. The same file also deploys to Pipecat Cloud.

## 4 · The whole agent: the official shape

```python
async def run_bot(transport, runner_args):
    stt = AssemblyAISTTService(api_key=...)                                  # LISTEN
    llm = OpenAILLMService(api_key=..., settings=OpenAILLMService.Settings(
        system_instruction="You are Acme Electronics' phone assistant…"))    # THINK
    tts = CartesiaTTSService(api_key=..., settings=CartesiaTTSService.Settings(voice=...))   # SPEAK

    context = LLMContext(tools=[order_status, check_stock, start_return])
    user_agg, bot_agg = LLMContextAggregatorPair(context)

    pipeline = Pipeline([transport.input(), stt, user_agg, llm, tts, transport.output(), bot_agg])
    worker = PipelineWorker(pipeline)
    runner = WorkerRunner()
    await runner.add_workers(worker)

    @transport.event_handler("on_client_connected")
    async def greet(transport, client):
        context.add_message({"role": "developer", "content": "Greet the caller."})
        await worker.queue_frames([LLMRunFrame()])

    @transport.event_handler("on_client_disconnected")
    async def bye(transport, client):
        await runner.cancel()

    await runner.run()

async def bot(runner_args):                      # Pipecat's runner calls this for every new call
    transport = await create_transport(runner_args)
    await run_bot(transport, runner_args)

if __name__ == "__main__":
    from pipecat.runner.run import main
    main()                                       # python bot.py → a local server: browser or phone
```

## 5 · What Session 2's project will be

```
session2/
├── store/
│   ├── data.py            the Acme Electronics database: products, customers, orders, returns (SQLite)
│   └── tools.py           order_status · check_stock · start_return · store_info · transfer_to_human
├── agent/
│   └── bot.py             the Pipecat agent: the pipeline above + tools + filler + greeting
├── phone/
│   └── README.md          connect a Twilio number: 3 steps
├── dashboard/             a live view of every call (like Session 1's Agent Studio)
├── compare/
│   ├── livekit_bot.py     the same agent in LiveKit Agents
│   └── vapi.md            the same agent in Vapi (dashboard steps)
├── learn/
│   └── PIPECAT_GUIDE.md   this guide
└── Makefile               make bot · make phone · make dashboard · make livekit
```

How a phone call flows through it:
```
Caller dials the Twilio number
   → Twilio opens a WebSocket to bot.py   (the call's audio, 8 kHz)
   → TwilioFrameSerializer  →  InputAudioRawFrame
   → STT → user_agg → LLM (tools → SQLite) → TTS → transport.output()
   → TwilioFrameSerializer → back to Twilio → the caller's phone
```
