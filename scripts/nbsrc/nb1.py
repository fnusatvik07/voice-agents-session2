from nb_common import NB, SETUP, banner, callout


def build():
    nb = NB()
    nb.md(banner(1, "Frames and processors", "The two ideas everything in Pipecat is built on. No API keys needed."))
    nb.md(r"""
## What you'll learn
1. **What a frame is**: the small message that carries everything in Pipecat.
2. **The three kinds of frames**, and why the difference matters.
3. **What a processor is**: a stage that receives frames and passes frames on.
4. **How to write your own processor**, line by line.
5. **Your first pipeline**: processors joined together, with every frame made visible.

## Where this fits
In Session 1 we built a voice agent by hand: **messages** (`stt_output`, `agent_chunk`, `tts_chunk`) travelled through three **stages** (`_stt_stream`, `_agent_stream`, `_tts_stream`).
Pipecat is the same idea as a framework, with different names:

| Session 1 (by hand) | Pipecat |
|---|---|
| a message | a **frame** |
| a stage | a **processor** |
| `pipeline = A \| B \| C` | `Pipeline([a, b, c])` |

So everything in this notebook should feel familiar. It is just the "official" version.
""")
    nb.md(r"""
## 0 · Setup
Run this cell first. It loads your API keys (not needed today), hides Pipecat's chatty logs, and loads a few helpers we wrote for these notebooks (`pipecat_helpers.py`). The helpers only *show* what Pipecat does; they don't change how it works.
""")
    nb.code(SETUP)

    # ------------------------------------------------------------------ 1
    nb.md(r"""
## 1 · What is a frame?
A **frame** is a small Python object that travels through the pipeline. It has two things:
- a **type** (its class name), which says *what it is*: some text, a piece of audio, "the user started speaking", "stop"…
- **data**: whatever it carries, for example the text itself.

Let's make one. `TextFrame` is the simplest frame there is: it carries some text.
""")
    nb.code(r'''from pipecat.frames.frames import TextFrame      # import the frame class

frame = TextFrame("can I get a sandwich?")         # create a frame that carries this text

print("type :", type(frame).__name__)             # the class name says what it is
print("text :", frame.text)                        # the data it carries
print("name :", frame.name)                        # Pipecat gives every frame a unique name…
print("id   :", frame.id)                          # …and a unique id number''')
    nb.md(r"""
| Line | What it does |
|---|---|
| `from pipecat.frames.frames import TextFrame` | All of Pipecat's frame types live in one module: `pipecat.frames.frames`. |
| `TextFrame("can I get a sandwich?")` | Creates the frame. A frame is a Python **dataclass**: a simple object that holds data. |
| `frame.text` | The data this frame carries. Different frame types carry different data: audio frames have `.audio`, transcription frames have `.text` and `.user_id`, and so on. |
| `frame.name`, `frame.id` | Added automatically. Handy when you're following one frame through the pipeline in the logs. |
""")

    # ------------------------------------------------------------------ 2
    nb.md(r"""
## 2 · The three kinds of frames
Every frame belongs to one of **three kinds**. The kind decides **what happens to the frame when the user interrupts the bot**: the single most important behaviour in a voice agent.

| Kind | What it's for | Examples | When the user interrupts |
|---|---|---|---|
| **System frame** | urgent signals | `StartFrame`, `InputAudioRawFrame` (the user's voice), `InterruptionFrame`, `UserStartedSpeakingFrame` | **kept**: they jump the queue and are handled immediately |
| **Data frame** | the content | `TextFrame`, `TranscriptionFrame`, `LLMTextFrame`, `TTSAudioRawFrame` (the bot's voice) | **thrown away** if still waiting |
| **Control frame** | instructions about the flow | `EndFrame`, `LLMFullResponseStartFrame`, `TTSStartedFrame` | **thrown away** if still waiting |

Why? Imagine the bot is half-way through a long answer and the user says *"stop, wrong order"*. The rest of the answer (data frames still waiting in the queues) must be thrown away immediately, but the user's own voice (system frames) must never be lost. Notebook 2 shows this happening.

Let's check the kind of a few real frames:
""")
    nb.code(r'''from pipecat.frames.frames import (StartFrame, EndFrame, InputAudioRawFrame, TranscriptionFrame,
                                   LLMTextFrame, TTSAudioRawFrame, InterruptionFrame, TTSStartedFrame)
import pandas as pd

examples = [
    StartFrame(),                                                        # "the pipeline is starting"
    InputAudioRawFrame(audio=bytes(3200), sample_rate=16000, num_channels=1),   # 0.1 s of the user's voice
    InterruptionFrame(),                                                 # "the user interrupted: stop talking"
    TranscriptionFrame(text="can I get a sandwich?", user_id="caller", timestamp="now"),   # what the user said
    LLMTextFrame("Sure!"),                                               # a piece of the AI's reply
    TTSAudioRawFrame(audio=bytes(4800), sample_rate=24000, num_channels=1),     # 0.1 s of the bot's voice
    TTSStartedFrame(),                                                   # "the bot's voice is starting"
    EndFrame(),                                                          # "finish everything, then stop"
]
pd.DataFrame([(type(f).__name__, kind_of(f), detail_of(f)) for f in examples],
             columns=["frame", "kind", "carries"]).style.hide(axis="index")''')
    nb.md(r"""
`kind_of()` is one of our helpers; it simply checks `isinstance(frame, SystemFrame)`, `DataFrame` or `ControlFrame`. Notice:
- **The user's voice** (`InputAudioRawFrame`) is a **system** frame: never thrown away.
- **The bot's voice** (`TTSAudioRawFrame`) is a **data** frame: thrown away when the user interrupts.
""")
    nb.md(callout("idea", "When you read Pipecat code, always ask: <i>what kind of frame is this?</i> It tells you how the frame behaves when the user interrupts."))

    # ------------------------------------------------------------------ 3
    nb.md(r"""
## 3 · The frames of one voice call
Here are the main frames you'll see in a real voice agent, **in the order they happen** during one turn. You don't need to memorise them; come back to this table whenever you meet a new frame.

| Order | Frame | Made by | Means | Session 1 name |
|---|---|---|---|---|
| 1 | `StartFrame` | Pipecat | the pipeline is starting | — |
| 2 | `InputAudioRawFrame` × many | the transport | a small piece of the caller's voice | voice piece |
| 3 | `UserStartedSpeakingFrame` | turn detection | the caller started talking | — |
| 4 | `InterimTranscriptionFrame` × many | STT | "so far I heard…" | `stt_chunk` |
| 5 | `TranscriptionFrame` | STT | the final words | `stt_output` |
| 6 | `UserStoppedSpeakingFrame` | turn detection | the caller has finished | — |
| 7 | `LLMFullResponseStartFrame` | LLM | the reply begins | — |
| 8 | `LLMTextFrame` × many | LLM | a few words of the reply | `agent_chunk` |
| 9 | `FunctionCallInProgressFrame` | LLM | the AI is using a tool | `tool_call` |
| 10 | `LLMFullResponseEndFrame` | LLM | the reply is complete | `agent_end` |
| 11 | `TTSStartedFrame` → `TTSAudioRawFrame` × many → `TTSStoppedFrame` | TTS | the bot's voice | `tts_chunk` |
| 12 | `BotStartedSpeakingFrame` / `BotStoppedSpeakingFrame` | the transport | the caller is hearing the bot | — |
| 13 | `EndFrame` | you, or Pipecat | finish everything and stop | — |
""")

    # ------------------------------------------------------------------ 4
    nb.md(r"""
## 4 · What is a processor?
A **processor** is a stage in the pipeline. It does one job:
1. it **receives** frames, one at a time;
2. it decides what to do with each one;
3. it **pushes** frames to the next processor.

Every part of a voice agent is a processor: the speech-to-text service, the LLM, the text-to-speech service, even the microphone and speaker connections. And you can write your own.

Here is the smallest useful processor: it turns all text into CAPITALS and passes everything else on untouched.
""")
    nb.code(r'''from pipecat.frames.frames import Frame, TextFrame
from pipecat.processors.frame_processor import FrameDirection, FrameProcessor

class Shout(FrameProcessor):                                    # 1. a processor is a class based on FrameProcessor
    """Turns text into CAPITALS. Every other frame passes through unchanged."""

    async def process_frame(self, frame: Frame, direction: FrameDirection):   # 2. called once for every frame
        await super().process_frame(frame, direction)           # 3. ALWAYS first: let Pipecat do its own bookkeeping

        if isinstance(frame, TextFrame):                        # 4. is this a frame I care about?
            loud = TextFrame(frame.text.upper())                #    make a new frame with CAPITAL text…
            await self.push_frame(loud, direction)              #    …and push that one on instead
        else:
            await self.push_frame(frame, direction)             # 5. everything else: pass it on, unchanged''')
    nb.md(r"""
Line by line:

| Code | What it does |
|---|---|
| `class Shout(FrameProcessor)` | Our processor is a normal Python class that **inherits** from Pipecat's `FrameProcessor`, so it gets all the plumbing for free: queues, start/stop, interruptions. |
| `async def process_frame(self, frame, direction)` | Pipecat calls this method **once for every frame** that reaches our processor. It's `async` because processors can wait for things (a network reply, a timer) without blocking the others. |
| `frame` | The frame that just arrived. |
| `direction` | Which way the frame is travelling: `DOWNSTREAM` (left → right, the normal way) or `UPSTREAM` (right → left; see section 7). |
| `await super().process_frame(frame, direction)` | **Always the first line.** Lets `FrameProcessor` handle the special frames it cares about, e.g. remembering the audio settings from `StartFrame`, or stopping on `EndFrame`. Forget this line and your pipeline won't start properly. |
| `isinstance(frame, TextFrame)` | Checks the frame's type. This is how a processor decides which frames it reacts to. |
| `await self.push_frame(loud, direction)` | Sends a frame to the **next** processor, in the same direction it was going. |
| `else: await self.push_frame(frame, direction)` | Passes on every frame we don't care about. **If you forget this, those frames stop here**, including `EndFrame`, and the pipeline never finishes. |
""")
    nb.md(callout("idea", "These are the same three rules as Session 1: <b>pass everything on</b>, <b>react to the frames you care about</b>, <b>add your own</b>. Every processor in Pipecat, including the AI services, follows them."))

    # ------------------------------------------------------------------ 5
    nb.md(r"""
## 5 · Your first pipeline
A **pipeline** is a list of processors in order. Frames enter on the left and flow to the right.

We'll put our `Shout` processor first, then a **watch**: one of our helpers that records every frame passing through it (and passes it on unchanged), so we can see what happened.
""")
    nb.code(r'''draw_pipeline(["Shout()", "watch()"], title="Our first pipeline",
              notes=["turns text into CAPITALS", "records every frame it sees"])''')
    nb.code(r'''from pipecat.frames.frames import EndFrame

w = watch()                                          # a recorder we can look at afterwards

await run([Shout(), w],                              # the pipeline: Shout, then the watch
          frames=[TextFrame("can I get a sandwich?"),   # frames to put in at the start…
                  TextFrame("with swiss cheese"),
                  EndFrame()])                       # …and "finish everything, then stop"

show_frames(w)''')
    nb.md(r"""
What happened:

| Code | What it does |
|---|---|
| `run([...], frames=[...])` | Our helper builds a `Pipeline` from the list, starts it, puts the frames in, and waits until it has finished. (Notebook 2 shows what `run` does inside: a **worker** and a **runner**.) |
| `TextFrame(...)` × 2 | The two messages we want to process. |
| `EndFrame()` | Tells the pipeline "when you've finished everything before me, stop". Without it the pipeline would wait for more frames forever. |
| `show_frames(w)` | Shows everything the watch recorded, colour-coded by kind. |

Look at the table:
- **`StartFrame` arrived first, although we never sent it.** Pipecat sends it automatically when a pipeline starts, so every processor can get ready.
- Our two `TextFrame`s arrived **in CAPITALS**: `Shout` did its job.
- `EndFrame` arrived last, and then the pipeline stopped.
""")

    # ------------------------------------------------------------------ 6
    nb.md(r"""
## 6 · Processors can change, add and remove frames
A processor isn't limited to one frame in, one frame out. It can:
- **add** frames (one frame in, several out);
- **remove** frames (simply don't push them on);
- **change** frames (as `Shout` did).

Here are two more processors: one **splits** text into single words (adds frames), one **filters out** any frame containing a forbidden word (removes frames).
""")
    nb.code(r'''class SplitWords(FrameProcessor):
    """One TextFrame in -> one TextFrame per word out (adds frames)."""
    async def process_frame(self, frame, direction):
        await super().process_frame(frame, direction)
        if isinstance(frame, TextFrame):
            for word in frame.text.split():                      # for every word…
                await self.push_frame(TextFrame(word), direction) # …push a frame of its own
        else:
            await self.push_frame(frame, direction)

class NoCheese(FrameProcessor):
    """Drops any text frame that mentions cheese (removes frames)."""
    async def process_frame(self, frame, direction):
        await super().process_frame(frame, direction)
        if isinstance(frame, TextFrame) and "cheese" in frame.text.lower():
            return                                               # don't push it: the frame stops here
        await self.push_frame(frame, direction)''')
    nb.code(r'''draw_pipeline(["SplitWords()", "NoCheese()", "Shout()", "watch()"], title="Four processors in a row",
              notes=["1 frame → 1 per word", "drops 'cheese'", "CAPITALS", "records"])

w = watch()
await run([SplitWords(), NoCheese(), Shout(), w],
          frames=[TextFrame("a turkey sandwich with swiss cheese please"), EndFrame()])
show_frames(w)''')
    nb.md(r"""
One sentence went in. `SplitWords` turned it into **7** frames, `NoCheese` dropped one ("cheese"), and `Shout` made the other 6 into CAPITALS.

**The order in the list is the order of the work.** Swap `NoCheese` and `Shout` and "cheese" would arrive as "CHEESE"; `NoCheese` still catches it because it lower-cases the text before checking. Try it.
""")
    nb.md(callout("try", "Change the sentence, or reorder the processors in the list, and run the cell again. Can you make <code>NoCheese</code> stop working? (Hint: put it <i>before</i> <code>SplitWords</code>: then it sees the whole sentence and drops all of it.)"))

    # ------------------------------------------------------------------ 7
    nb.md(r"""
## 7 · Frames can also travel backwards (upstream)
Most frames travel **downstream** (left → right): the user's voice moves towards the AI, the AI's reply moves towards the speaker.

Sometimes a later processor needs to tell an **earlier** one something. Example from a real agent: the speaker output (near the end) tells the earlier processors *"the bot has started speaking"*, so turn detection knows the bot is busy. That message travels **upstream** (right → left).

Here a processor at the end sends a frame **back upstream** whenever it sees a question.
""")
    nb.code(r'''class AnswerBack(FrameProcessor):
    """At the end of the pipeline: when a question passes by, send a note back upstream."""
    async def process_frame(self, frame, direction):
        await super().process_frame(frame, direction)
        await self.push_frame(frame, direction)                                  # pass the original on, as always
        if isinstance(frame, TextFrame) and frame.text.endswith("?"):
            await self.push_frame(TextFrame("(a question went past)"),          # a new frame…
                                  FrameDirection.UPSTREAM)                      # …sent BACKWARDS

w = watch()                       # the watch is now FIRST, so it can see frames coming back
await run([w, AnswerBack()], frames=[TextFrame("hello"), TextFrame("can I get a sandwich?"), EndFrame()])
show_frames(w)''')
    nb.md(r"""
Look at the **direction** column: the frame `'(a question went past)'` is marked **↑ up**. It was created by `AnswerBack` at the end of the pipeline and travelled back to the watch at the start.

| Code | What it does |
|---|---|
| `FrameDirection.UPSTREAM` | Pushes the frame to the **previous** processor instead of the next one. |
| The watch is first this time | Upstream frames move right → left, so to see them we put the watch at the **start**. |
""")

    # ------------------------------------------------------------------ 8
    nb.md(r"""
## 8 · Seeing the flow as a picture
`frame_timeline` draws every recorded frame as a dot: one row per frame type, coloured by kind, placed at the time it arrived. In later notebooks, with real AI services, this picture shows exactly when the user spoke, when the AI started replying and when the voice came back.
""")
    nb.code(r'''w = watch()
await run([SplitWords(), Shout(), w], frames=[TextFrame("one small sandwich please"), EndFrame()])
frame_timeline(w, "One sentence, split into words and shouted")''')

    # ------------------------------------------------------------------ recap
    nb.md(r"""
## ✅ Recap

| Idea | In one sentence |
|---|---|
| **Frame** | a small object with a type and data; everything in Pipecat travels as frames |
| **Three kinds** | **system** (urgent, never dropped), **data** (content), **control** (flow); data and control are dropped when the user interrupts |
| **Processor** | a class with `process_frame()`: receive a frame, react to the ones you care about, `push_frame()` on |
| **The golden rules** | call `super().process_frame()` first, and pass on every frame you don't handle |
| **Pipeline** | a list of processors; frames flow left → right (downstream) and can be sent back (upstream) |
| **`StartFrame` / `EndFrame`** | Pipecat sends the start; you send the end ("finish, then stop") |

**Next, Notebook 2 · Pipelines and workers:** what actually runs a pipeline, how to stop it, how to watch every hop, and how an interruption throws away waiting frames.
""")
    nb.md(callout("try", "Write a processor called <code>CountWords</code> that prints how many words each <code>TextFrame</code> has, and passes every frame on. Put it in a pipeline and run it."))
    return nb
