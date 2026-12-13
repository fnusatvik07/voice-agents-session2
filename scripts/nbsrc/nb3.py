from nb_common import NB, SETUP, banner, callout


def build():
    nb = NB()
    nb.md(banner(3, "Services: listen, think, speak", "Real AI inside the pipeline: Cartesia speaks, OpenAI thinks, AssemblyAI listens. Then all three together, on a real recording."))
    nb.md(r"""
## What you'll learn
1. **What a service is**: a processor that talks to an AI company.
2. **SPEAK** with Cartesia: text in, voice out, and you'll hear it.
3. **THINK** with OpenAI: a question in, a reply out, word by word.
4. **THINK → SPEAK**: the reply spoken aloud as it's written.
5. **LISTEN** with AssemblyAI: a real recording in, words out, live.
6. **All three together**: a complete voice turn, entirely inside a notebook.
7. **Swapping a service**: changing one line to use a different company.

You need the keys in `session2/.env`: `OPENAI_API_KEY`, `ASSEMBLYAI_API_KEY`, `CARTESIA_API_KEY`.
""")
    nb.code(SETUP)

    # ------------------------------------------------------------------ 1
    nb.md(r"""
## 1 · What is a service?
**The problem.** Listening, thinking and speaking are done by big AI models that run on other companies' computers: AssemblyAI, OpenAI, Cartesia. Each company has its own API, its own message format and its own way of streaming. You don't want that mess inside your agent's logic, and you want to be able to switch companies.

**The idea.** Wrap each company in a **processor**. A **service** is simply a **processor that talks to an AI company over the internet**. On the outside it follows exactly the same rules as the processors you wrote in Notebook 1: frames in, frames out. On the inside it keeps **one open connection** to the company for the whole call, sends your frames over it as they arrive, and turns the answers that stream back into new frames.
""")
    nb.video("s2v07_what_is_a_service", "what a service is")
    nb.diagram("service_anatomy")
    nb.md(r"""
Because the outside is always "frames in, frames out", the pipeline doesn't care which company is inside. That is why swapping a provider is a one-line change (section 7).

| Job | Service class | Frames in | Frames out |
|---|---|---|---|
| 👂 **LISTEN** (speech-to-text) | `AssemblyAISTTService`, `DeepgramSTTService`, … | `InputAudioRawFrame` (voice) | `InterimTranscriptionFrame`, `TranscriptionFrame` (words) |
| 🧠 **THINK** (the LLM) | `OpenAILLMService`, `AnthropicLLMService`, `GoogleLLMService`, … | the conversation so far (`LLMContext`) | `LLMTextFrame` (words of the reply), function calls |
| 🗣️ **SPEAK** (text-to-speech) | `CartesiaTTSService`, `ElevenLabsTTSService`, `OpenAITTSService`, … | text (`LLMTextFrame`, `TTSSpeakFrame`) | `TTSAudioRawFrame` (voice) |

Every service is installed as an "extra": `pip install "pipecat-ai[openai,assemblyai,cartesia]"`. Pipecat supports **dozens** of companies, and they're all used the same way.
""")

    # ------------------------------------------------------------------ 2
    nb.md(r"""
## 2 · SPEAK: text → voice (Cartesia)
The simplest service to try. We send a `TTSSpeakFrame` ("please say this") and collect the voice that comes back.

To hear it, we need the audio bytes, so we write a tiny processor that **collects** every `TTSAudioRawFrame` it sees.
""")
    nb.code(r'''from pipecat.frames.frames import TTSSpeakFrame, TTSAudioRawFrame, EndFrame
from pipecat.processors.frame_processor import FrameProcessor
from pipecat.services.cartesia.tts import CartesiaTTSService

class CollectAudio(FrameProcessor):
    """Keeps every piece of the bot's voice, so we can play it afterwards."""
    def __init__(self):
        super().__init__()
        self.audio, self.sample_rate = bytearray(), 24000
    async def process_frame(self, frame, direction):
        await super().process_frame(frame, direction)
        if isinstance(frame, TTSAudioRawFrame):
            self.audio.extend(frame.audio)                 # add this piece of voice to the pile
            self.sample_rate = frame.sample_rate
        await self.push_frame(frame, direction)

tts = CartesiaTTSService(
    api_key=os.environ["CARTESIA_API_KEY"],                # your Cartesia key
    settings=CartesiaTTSService.Settings(
        voice="86e30c1d-714b-4074-a1f2-1cb6b552fb49",       # which voice (any id from the Cartesia playground)
    ),
)''')
    nb.md(r"""
| Code | What it does |
|---|---|
| `CartesiaTTSService(api_key=..., settings=...)` | Creates the service. It opens a connection to Cartesia when the pipeline starts. |
| `CartesiaTTSService.Settings(voice=...)` | Every service has a `Settings` class for its options: the voice, the model, the language, the speed. |
| `CollectAudio` | Our own processor, like the ones in Notebook 1. It keeps the audio bytes of every `TTSAudioRawFrame`. |
""")
    nb.code(r'''draw_pipeline(["CartesiaTTSService", "watch()", "CollectAudio()"], title="SPEAK on its own",
              notes=["text → voice", "records frames", "keeps the voice"])

w, voice = watch(), CollectAudio()
await run([tts, w, voice], frames=[TTSSpeakFrame("Hi! Welcome to Acme Electronics. How can I help you today?"), EndFrame()])

show_frames(w)
print(f"{len(voice.audio):,} bytes of voice at {voice.sample_rate:,} Hz = {len(voice.audio) / 2 / voice.sample_rate:.1f} seconds")
play(voice.audio, voice.sample_rate)''')
    nb.md(r"""
What came out of the service:
- `TTSStartedFrame`, then **many** `TTSAudioRawFrame`s (the voice, a small piece at a time), then `TTSStoppedFrame`.
- The audio arrives in pieces **while it's being made**, so in a real call the caller hears the first words before the last ones exist. That is **streaming**, and it's why the bot can start talking quickly.
- Digital audio is just a list of numbers: the height of the sound wave, measured many times a second. Here it's 24,000 measurements a second, 2 bytes each, so 48,000 bytes per second of voice. Divide the bytes by 48,000 and you get the seconds above.
""")

    # ------------------------------------------------------------------ 3
    nb.md(r"""
## 3 · THINK: a question → a reply (OpenAI)
**The problem.** An LLM has **no memory**: every request starts from nothing. If you only sent it the caller's latest sentence ("yes, the large one"), it would have no idea what "the large one" means.

**The idea.** Keep the **whole conversation so far** in one list, and send all of it every time. Pipecat calls that list the **`LLMContext`**: a list of messages, like a chat history.

Two processors keep it up to date, the **context aggregators**:
- The **user aggregator** (before the LLM) collects what the caller said, adds it to the context, then asks the LLM to reply.
- The **assistant aggregator** (at the very end) adds what the bot said to the context, so the next turn remembers it.

Why "aggregator"? Because the words arrive in **pieces** (many transcription frames, many `LLMTextFrame`s). The aggregators **gather the pieces** into one complete message before saving it.
""")
    nb.code(r'''from pipecat.frames.frames import LLMRunFrame, LLMFullResponseEndFrame
from pipecat.processors.aggregators.llm_context import LLMContext
from pipecat.processors.aggregators.llm_response_universal import LLMContextAggregatorPair
from pipecat.services.openai.llm import OpenAILLMService

llm = OpenAILLMService(
    api_key=os.environ["OPENAI_API_KEY"],
    settings=OpenAILLMService.Settings(
        model=os.getenv("LLM_MODEL", "gpt-5.4-mini"),                   # which model
        system_instruction="You work at Acme Electronics. Answer in one short sentence, "
                           "with no emojis or lists, because your words will be spoken.",
    ),
)

context = LLMContext()                                                   # an empty conversation
context.add_message({"role": "user", "content": "What kinds of things do you sell?"})   # the user's question
user_agg, assistant_agg = LLMContextAggregatorPair(context)             # the two helpers that update it''')
    nb.md(r"""
| Code | What it does |
|---|---|
| `OpenAILLMService(...)` | The LLM service. `system_instruction` is the bot's standing instructions: who it is and how to talk. |
| `LLMContext()` | The conversation: a list of messages `{"role": ..., "content": ...}`. Roles are `"user"`, `"assistant"`, and `"developer"`/`"system"` for instructions. |
| `context.add_message(...)` | Adds a message by hand. In a real call the user aggregator does this with what the caller said. |
| `LLMContextAggregatorPair(context)` | Gives two processors that share the same context: `user_agg` and `assistant_agg`. |
""")
    nb.code(r'''draw_pipeline(["user_agg", "OpenAILLMService", "watch()", "assistant_agg"], title="THINK on its own",
              notes=["context → LLM", "context → reply", "records", "saves the reply"])

w = watch()
await run([user_agg, llm, w, assistant_agg],
          frames=[LLMRunFrame()],                                     # "LLM: reply to the context now"
          until=lambda f: isinstance(f, LLMFullResponseEndFrame))     # stop once the reply is complete
show_frames(w)''')
    nb.md(r"""
| Code | What it does |
|---|---|
| `LLMRunFrame()` | Means "LLM, reply to the conversation now". In a real call the user aggregator sends this by itself when the caller finishes speaking. |
| `until=...LLMFullResponseEndFrame` | Our helper stops the pipeline once the whole reply has gone past. |

The reply arrived as `LLMFullResponseStartFrame`, then **many** `LLMTextFrame`s (a few words each; the table joins them into one line), then `LLMFullResponseEndFrame`. The start and end frames are like brackets: they tell the later stages "a reply begins here" and "that was the whole reply".

And the **assistant aggregator** saved the reply into the conversation:
""")
    nb.code(r'''for m in context.get_messages():
    print(f"{m['role']:>9}: {m['content']}")''')

    # ------------------------------------------------------------------ 4
    nb.md(r"""
## 4 · THINK → SPEAK: the reply, spoken
Put the TTS service **after** the LLM. The `LLMTextFrame`s flow straight into it, and it starts speaking **as soon as it has the first sentence**, not after the whole reply.

Why the first *sentence*, and not the first word? A voice needs to know where the sentence is going to sound natural: the rise of a question, the pause at a comma. So the TTS service gathers words until a sentence ends, then sends that sentence off while the LLM is still writing the next one.
""")
    nb.md(callout("warn", "A service object belongs to <b>one</b> pipeline run: when the pipeline ends, the service closes its connection. So each section below creates a <b>fresh</b> service. In a real agent this happens naturally: every call builds its own pipeline."))
    nb.code(r'''from pipecat.frames.frames import TTSStoppedFrame

tts = CartesiaTTSService(api_key=os.environ["CARTESIA_API_KEY"],       # fresh services: each one belongs to one pipeline
                         settings=CartesiaTTSService.Settings(voice="86e30c1d-714b-4074-a1f2-1cb6b552fb49"))
llm = OpenAILLMService(api_key=os.environ["OPENAI_API_KEY"], settings=OpenAILLMService.Settings(
    model=os.getenv("LLM_MODEL", "gpt-5.4-mini"),
    system_instruction="You work at Acme Electronics. Short answers, no emojis or lists: your words will be spoken."))
context = LLMContext()
context.add_message({"role": "user", "content": "Do you sell headphones? Answer in two short sentences."})
user_agg, assistant_agg = LLMContextAggregatorPair(context)

draw_pipeline(["user_agg", "OpenAI LLM", "Cartesia TTS", "watch()", "CollectAudio()", "assistant_agg"],
              title="THINK → SPEAK", notes=["", "writes", "speaks", "records", "keeps voice", "remembers"])
w, voice = watch(), CollectAudio()
await run([user_agg, llm, tts, w, voice, assistant_agg], frames=[LLMRunFrame()],
          until=lambda f: isinstance(f, TTSStoppedFrame))
frame_timeline(w, "The LLM writes and the TTS speaks, overlapping in time")
play(voice.audio, voice.sample_rate)''')
    nb.md(r"""
In the timeline, the voice (`TTSAudioRawFrame`) starts **before** the text has finished: the two services work at the same time. This overlap is what makes a voice agent feel fast: the caller hears the first sentence while the rest of the reply is still being written.
""")

    # ------------------------------------------------------------------ 5
    nb.md(r"""
## 5 · LISTEN: a recording → words (AssemblyAI)
Now the other end. We play a recording of a customer into the pipeline **exactly like a live microphone**: one `InputAudioRawFrame` of 0.1 s (3,200 bytes) every 0.1 s.

Speech-to-text also streams: the service sends each piece to AssemblyAI the moment it arrives, so the words are ready almost as soon as the caller stops, instead of only starting to transcribe at the end.
""")
    nb.code(r'''from pipecat.frames.frames import InputAudioRawFrame
from pipecat.services.assemblyai.stt import AssemblyAISTTService

stt = AssemblyAISTTService(api_key=os.environ["ASSEMBLYAI_API_KEY"])

pieces, rate = wav_pieces("turn1_greeting.wav")              # the recording, cut into 0.1 s pieces
print(f"{len(pieces)} pieces of {len(pieces[0]):,} bytes at {rate:,} Hz")
play(b"".join(pieces), rate)''')
    nb.code(r'''async def microphone(worker):
    """Plays the recording into the pipeline in real time, then 2 s of silence, then stops."""
    await asyncio.sleep(0.5)                                             # give the service a moment to connect
    for piece in pieces + [bytes(3200)] * 20:                            # the voice, then silence
        await worker.queue_frame(InputAudioRawFrame(audio=piece, sample_rate=rate, num_channels=1))
        await asyncio.sleep(0.1)                                         # one piece every 0.1 s
    await worker.queue_frame(EndFrame())

draw_pipeline(["AssemblyAISTTService", "watch()"], title="LISTEN on its own", notes=["voice → words", "records"])
w = watch(hide_noise=True)
await run([stt, w], feed=microphone, timeout=30)
show_frames(w)''')
    nb.md(r"""
| Code | What it does |
|---|---|
| `AssemblyAISTTService(api_key=...)` | The speech-to-text service. It streams the audio to AssemblyAI as it arrives. |
| `InputAudioRawFrame(audio=piece, sample_rate=rate, num_channels=1)` | One piece of voice: the bytes, how many measurements a second (16,000), and mono. In a real call, the **transport** makes these frames from the microphone. |
| `feed=microphone` | Our feeder runs at the same time as the pipeline (Notebook 2, section 2). |

The table shows `InterimTranscriptionFrame` updating while the voice was still arriving ("so far I heard…"; the table keeps only the latest), then one `TranscriptionFrame` with the final words.

Why two kinds? **Interim** guesses arrive fast but can change ("I scream" → "ice cream") as more audio comes in. They're useful for noticing that the caller is talking. The **final** transcription is what gets added to the conversation.
""")
    nb.code(r'''frame_timeline(w, "Voice pieces in; guesses while it plays; the final words at the end")''')

    # ------------------------------------------------------------------ 6
    nb.md(r"""
## 6 · All three together: one complete voice turn
Now the whole chain, exactly as a real agent wires it: **voice in → LISTEN → THINK → SPEAK → voice out**. This is called the **cascade** (or "sandwich"): speech-to-text and text-to-speech wrapped around a text LLM. The only thing missing is a real microphone and speaker (that's the transport, Notebook 6).

Here is every stage, the frames that leave it, and how the two aggregators share the conversation:
""")
    nb.video("s2v08_one_voice_turn", "one voice turn, frame by frame")
    nb.diagram("voice_turn_frames")
    nb.md(r"""
One new piece: **`vad_analyzer=SileroVADAnalyzer()`**. The user aggregator uses it to notice speech starting and stopping, so it knows **when the caller has finished** and it's time to ask the LLM. Notebook 5 is all about this.
""")
    nb.code(r'''from pipecat.audio.vad.silero import SileroVADAnalyzer
from pipecat.processors.aggregators.llm_response_universal import LLMUserAggregatorParams

stt = AssemblyAISTTService(api_key=os.environ["ASSEMBLYAI_API_KEY"])          # fresh services for a new pipeline
tts = CartesiaTTSService(api_key=os.environ["CARTESIA_API_KEY"],
                         settings=CartesiaTTSService.Settings(voice="86e30c1d-714b-4074-a1f2-1cb6b552fb49"))
llm = OpenAILLMService(api_key=os.environ["OPENAI_API_KEY"], settings=OpenAILLMService.Settings(
    model=os.getenv("LLM_MODEL", "gpt-5.4-mini"),
    system_instruction="You take sandwich orders on the phone. Reply in one short sentence."))
context = LLMContext()
user_agg, assistant_agg = LLMContextAggregatorPair(
    context, user_params=LLMUserAggregatorParams(vad_analyzer=SileroVADAnalyzer()))   # hears when the caller stops

pieces, rate = wav_pieces("turn1_greeting.wav")
async def microphone(worker):
    await asyncio.sleep(0.5)
    for piece in pieces + [bytes(3200)] * 60:                            # voice, then up to 6 s of silence
        await worker.queue_frame(InputAudioRawFrame(audio=piece, sample_rate=rate, num_channels=1))
        await asyncio.sleep(0.1)

draw_pipeline(["STT", "user_agg", "LLM", "TTS", "watch()", "CollectAudio()", "assistant_agg"],
              title="A complete voice turn", notes=["listen", "+ VAD", "think", "speak", "records", "keeps voice", "remembers"])
w, voice = watch(), CollectAudio()
await run([stt, user_agg, llm, tts, w, voice, assistant_agg], feed=microphone,
          until=lambda f: isinstance(f, TTSStoppedFrame), timeout=30)
show_frames(w)''')
    nb.code(r'''print("The customer said:"); display(play(b"".join(pieces), rate))
print("The agent replied:"); display(play(voice.audio, voice.sample_rate))
for m in context.get_messages():
    print(f"{m['role']:>9}: {m['content']}")''')
    nb.md(r"""
Follow the table:
1. `UserStartedSpeakingFrame`: the caller began.
2. `UserStoppedSpeakingFrame`: Pipecat decided the caller had **finished**.
3. `LLMContextUserTurnFrame`: the user aggregator added the sentence to the conversation and asked the LLM.
4. `LLMFullResponseStartFrame` … `TTSStartedFrame` … `TTSStoppedFrame`: the reply, written and spoken.

You built a complete voice turn in about 10 lines of Pipecat. Each line in the pipeline list is one job, and the frames between them are exactly the ones in the picture above.
""")
    nb.md(callout("idea", "Notice what's <b>not</b> in this pipeline: the user's words never appear as a separate step. The user aggregator collects them, and the LLM reads the whole <code>LLMContext</code>. That's why the bot remembers earlier turns."))

    # ------------------------------------------------------------------ 7
    nb.md(r"""
## 7 · Swapping a service: one line
Because every service follows the same frames-in, frames-out rules, **changing company means changing one line**. Here's the same sentence spoken by OpenAI's text-to-speech (its "cedar" voice) instead of Cartesia:
""")
    nb.code(r'''from pipecat.services.openai.tts import OpenAITTSService

tts_openai = OpenAITTSService(api_key=os.environ["OPENAI_API_KEY"],
                              settings=OpenAITTSService.Settings(voice="cedar"))    # ← the only line that changed

voice = CollectAudio()
await run([tts_openai, voice], frames=[TTSSpeakFrame("Hi! Welcome to Acme Electronics. How can I help you today?"), EndFrame()])
play(voice.audio, voice.sample_rate)''')
    nb.md(r"""
The same works for the others:

| To use… | Change |
|---|---|
| Deepgram instead of AssemblyAI | `stt = DeepgramSTTService(api_key=...)` |
| ElevenLabs instead of Cartesia | `tts = ElevenLabsTTSService(api_key=..., settings=...)` |
| Claude or Gemini instead of OpenAI | `llm = AnthropicLLMService(...)` / `GoogleLLMService(...)` |

The pipeline line `Pipeline([stt, user_agg, llm, tts, ...])` never changes.

## ✅ Recap

| Idea | In one sentence |
|---|---|
| **Why services** | each AI company's API is hidden inside a processor, so the pipeline only ever sees frames |
| **Service** | a processor that talks to an AI company; same frames-in, frames-out rules |
| **SPEAK** | text frames → `TTSStartedFrame`, `TTSAudioRawFrame` × many, `TTSStoppedFrame` |
| **THINK** | `LLMContext` → `LLMFullResponseStartFrame`, `LLMTextFrame` × many, `LLMFullResponseEndFrame` |
| **LISTEN** | `InputAudioRawFrame` × many → `InterimTranscriptionFrame`s, then `TranscriptionFrame` |
| **Context aggregators** | the user one adds what the caller said and triggers the LLM; the assistant one saves what the bot said |
| **Swapping** | change one line; the pipeline stays the same |

**Next, Notebook 4 · Memory, tools and flows:** the bot remembers, uses tools on real data, says "let me check that…", and follows a conversation plan.
""")
    nb.md(callout("try", "In section 4, change the <code>system_instruction</code> to make the bot a grumpy shop assistant, then run the cell again and listen."))
    return nb
