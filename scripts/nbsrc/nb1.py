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

Before any code, we need the **why**: what problem frames and pipelines solve. Once you see the problem, the design of Pipecat feels obvious.
""")
    nb.md(r"""
## The big picture: what does a voice agent actually do?
Think about a phone call with a person. While you talk, they are **listening**. When you stop, they **think** and **answer**. If you cut in, they **stop talking** and listen again. All of this happens continuously and overlaps.

A voice agent has to do the same jobs, with software:
""")
    nb.diagram("voice_agent_jobs")
    nb.md(r"""
| Job | What it means | The tool that does it |
|---|---|---|
| **hear** | the caller's voice arrives as a stream of tiny audio pieces (every 20 ms on a phone line) | the **transport** (browser, phone line) |
| **listen** | turn sound into words | **STT**: speech-to-text (AssemblyAI, Deepgram…) |
| **think** | decide what to say, maybe look something up | an **LLM** (OpenAI, Claude, Gemini…) plus **tools** |
| **speak** | turn words into sound | **TTS**: text-to-speech (Cartesia, ElevenLabs…) |
| **play** | send that sound back to the caller | the **transport** again |
| **turn-taking** | has the caller *finished*, or just paused for breath? | **VAD** and **Smart Turn** |
| **interruptions** | the caller talked over the bot: stop, now | an **interruption** signal |

### Why not just call three functions?
The obvious first attempt is one line of code:

```python
reply_audio = tts(llm(stt(recording)))      # listen, then think, then speak
```

It works, but it makes a terrible phone call:

1. **It's slow.** Each step waits for the **whole** result of the one before. The caller sits in silence while all three finish.
2. **It can't be interrupted.** Once the function runs, nothing can stop it half-way.
3. **It can't do two things at once.** It can't listen for an interruption *while* it speaks.
""")
    nb.video("s2v01_why_frames", "why Pipecat is built on frames")
    nb.diagram("waiting_vs_streaming")
    nb.md(r"""
The fix is to **stop passing whole results around**. Instead:
- cut everything into **small pieces**: a few milliseconds of audio, a few words of text;
- give every job its **own stage** that handles pieces **as they arrive**, so all stages work at the same time;
- send **signals** (like "the caller interrupted") through the same channel as the content, so every stage hears them immediately.

That is exactly what Pipecat is built on:

| The idea | Pipecat's name | Where you learn it |
|---|---|---|
| a small piece of content, or a signal | a **frame** | this notebook |
| a stage that does one job | a **processor** (`FrameProcessor`) | this notebook |
| the stages, joined in order | a **pipeline** (`Pipeline`) | this notebook |
| the engine that runs a pipeline | a **worker** and a **runner** | Notebook 2 |
| the stages that call AI companies | **services** (STT, LLM, TTS) | Notebook 3 |
| the conversation's memory, tools, plans | **context**, **tools**, **Flows** | Notebook 4 |
| deciding who speaks when | **turn strategies**, **interruptions** | Notebook 5 |
| the ears and mouth | a **transport** | Notebook 6 |
""")
    nb.diagram("pipeline_flow")
    nb.md(callout("analogy", "An <b>assembly line</b>. Parts (frames) ride a conveyor belt through workstations (processors). Each station does one job to the parts it recognises and lets everything else ride past. Stations work at the same time, so the first finished product comes out long before the last part goes in. And a red alarm (a system frame) can stop the whole line instantly."))
    nb.md(r"""
## 0 · Setup
Run this cell first. It loads your API keys (not needed today), hides Pipecat's chatty logs, and loads a few helpers we wrote for these notebooks (`pipecat_helpers.py`). The helpers only *show* what Pipecat does; they don't change how it works.
""")
    nb.code(SETUP)

    # ------------------------------------------------------------------ 1
    nb.md(r"""
## 1 · What is a frame?
**The problem it solves.** The stages of a voice agent pass very different things to each other: raw audio, partial transcripts, words of a reply, tool calls, and signals such as "the caller started talking" or "stop". If every stage invented its own format, you could never plug one stage into another.

**The idea.** Put *everything* in one standard envelope: the **frame**. A frame is a small Python object with:
- a **type** (its class name) that says *what it is*: some text, a piece of audio, "the user started speaking", "stop"…
- **data**: whatever it carries, for example the text itself;
- an **id** and **name** that Pipecat adds, so you can follow one frame through the logs.

Because every stage speaks "frames", any stage can be connected to any other.
""")
    nb.video("s2v02_frames_and_kinds", "frames, and the three kinds")
    nb.diagram("frame_anatomy")
    nb.md(r"""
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

Some frames carry content. Others carry **no data at all**: their type *is* the message. `UserStartedSpeakingFrame` simply means "the caller began talking", and `EndFrame` means "finish, then stop".
""")
    nb.diagram("frame_examples")

    # ------------------------------------------------------------------ 2
    nb.md(r"""
## 2 · The three kinds of frames
**The problem it solves.** Imagine the bot is half-way through a long answer and the caller says *"stop, wrong order"*. Two things must happen at once:
- the rest of the bot's answer, already queued up in the pipeline, must be **thrown away**, or the bot keeps talking over the caller;
- the caller's own voice must **never** be thrown away, or the bot misses what they said.

So the pipeline must treat frames differently depending on what they are. Pipecat does this by putting every frame into one of **three kinds**:
""")
    nb.diagram("three_kinds")
    nb.md(r"""
| Kind | What it's for | Examples | When the caller interrupts |
|---|---|---|---|
| **System frame** | urgent signals, and the caller's voice | `StartFrame`, `InputAudioRawFrame` (the caller's voice), `InterruptionFrame`, `UserStartedSpeakingFrame` | **kept**: they jump the queue and are handled immediately |
| **Data frame** | the content | `TextFrame`, `TranscriptionFrame`, `LLMTextFrame`, `TTSAudioRawFrame` (the bot's voice) | **thrown away** if still waiting |
| **Control frame** | instructions about the flow, in order with the content | `LLMFullResponseStartFrame`, `TTSStartedFrame`, `EndFrame` | **thrown away** if still waiting, except a few marked *uninterruptible*, such as `EndFrame` |

Notebook 2 shows an interruption happening, frame by frame.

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
Here are the main frames you'll see in a real voice agent, **in the order they happen** during one turn, labelled with the job that produces them. You don't need to memorise them; come back to this table whenever you meet a new frame.

| Order | Job | Frame | Made by | Means |
|---|---|---|---|---|
| 1 | — | `StartFrame` | Pipecat | the pipeline is starting |
| 2 | hear | `InputAudioRawFrame` × many | the transport | a small piece of the caller's voice |
| 3 | turn-taking | `UserStartedSpeakingFrame` | turn detection | the caller started talking |
| 4 | listen | `InterimTranscriptionFrame` × many | STT | "so far I heard…" (a guess that keeps improving) |
| 5 | listen | `TranscriptionFrame` | STT | the final words |
| 6 | turn-taking | `UserStoppedSpeakingFrame` | turn detection | the caller has finished: time to reply |
| 7 | think | `LLMFullResponseStartFrame` | LLM | the reply begins |
| 8 | think | `LLMTextFrame` × many | LLM | a few words of the reply |
| 9 | think | `FunctionCallInProgressFrame` | LLM | the AI is using a tool |
| 10 | think | `LLMFullResponseEndFrame` | LLM | the reply is complete |
| 11 | speak | `TTSStartedFrame` → `TTSAudioRawFrame` × many → `TTSStoppedFrame` | TTS | the bot's voice, piece by piece |
| 12 | play | `BotStartedSpeakingFrame` / `BotStoppedSpeakingFrame` | the transport | the caller is hearing the bot |
| 13 | — | `EndFrame` | you, or Pipecat | finish everything and stop |

Notice the pattern: every job **streams**. Audio comes in many pieces, the transcript arrives as guesses before the final words, the reply arrives a few words at a time, and the voice goes out in pieces. Nothing waits for "the whole thing".
""")

    # ------------------------------------------------------------------ 4
    nb.md(r"""
## 4 · What is a processor?
**The problem it solves.** A voice agent has many jobs, and you want to change them independently: try a different speech-to-text company, add a profanity filter, log every reply. If all the jobs were tangled together in one big function, every change would risk breaking everything else.

**The idea.** Give every job its own small box with **the same shape**: frames go in, frames come out. That box is a **processor**. Each one:
1. **receives** frames, one at a time, from its queue;
2. **decides** what to do with each one: pass it on, change it, add new frames, or drop it;
3. **pushes** frames to the next processor.
""")
    nb.video("s2v03_inside_a_processor", "inside a processor")
    nb.diagram("processor_anatomy")
    nb.md(r"""
Because every processor has the same shape, they snap together in any order, and you can test one on its own. Every part of a voice agent is a processor: the speech-to-text service, the LLM, the text-to-speech service, even the microphone and speaker connections. And you can write your own.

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
    nb.md(callout("idea", "Every processor follows three rules: <b>pass on everything you don't handle</b>, <b>react to the frames you care about</b>, and <b>push your own frames</b> when you have something to say. The AI services you'll meet in Notebook 3 are just processors that follow these rules too."))

    # ------------------------------------------------------------------ 5
    nb.md(r"""
## 5 · Your first pipeline
**The idea.** A **pipeline** is a list of processors, in order. Pipecat links each one to the next, so whatever one processor pushes becomes the input of the next. Frames enter on the left and flow to the right. **The order of the list is the order of the work.**

You never call a processor yourself. You put frames in at the start, and the pipeline delivers them, stage by stage, with every stage running at the same time.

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

But wait: the table only shows the **finished** result. Where did the splitting and the dropping happen? We can't see them, because **a watch is just another processor at one place in the line**. It records only the frames that *reach* it. Ours sits at the very end:

```
SplitWords → NoCheese → Shout → watch      ← sees only what comes out of the end
```

It's like a camera at the end of an assembly line: it films the finished products, not the work done at each station.

To see what **each** processor outputs, put a watch **after each one**. Every watch passes frames on unchanged, so adding them doesn't change the result:
""")
    nb.code(r'''w_in    = watch("① what goes in")
w_split = watch("② after SplitWords")
w_nocheese = watch("③ after NoCheese")
w_shout = watch("④ after Shout")

await run([w_in, SplitWords(), w_split, NoCheese(), w_nocheese, Shout(), w_shout],
          frames=[TextFrame("a turkey sandwich with swiss cheese please"), EndFrame()])

show_stages(w_in, w_split, w_nocheese, w_shout)     # one column per watch, side by side''')
    nb.md(r"""
Now read the table **column by column, left to right**, and you can see each processor's work:

| Column | What it shows |
|---|---|
| ① what goes in | one `TextFrame` with the whole sentence |
| ② after `SplitWords` | **7** frames, one per word: frames were **added** |
| ③ after `NoCheese` | **6** frames: `'cheese'` is gone, the frame was **dropped** |
| ④ after `Shout` | the same 6, in CAPITALS: frames were **changed** |

`StartFrame` and `EndFrame` appear in **every** column: each processor passed them on untouched, because they aren't text (rule 2: pass on what you don't handle).
""")
    nb.md(callout("idea", "A watch shows you <b>one point</b> in the pipeline, not the whole pipeline. To see where something changes, put watches on both sides of it. In Notebook 2 you'll meet <b>observers</b>, which see every hop between every processor without you adding anything to the pipeline."))
    nb.md(r"""

**The order in the list is the order of the work.** Swap `NoCheese` and `Shout` and "cheese" would arrive as "CHEESE"; `NoCheese` still catches it because it lower-cases the text before checking. Try it.
""")
    nb.md(callout("try", "Change the sentence, or reorder the processors in the list, and run the cell again. Can you make <code>NoCheese</code> stop working? (Hint: put it <i>before</i> <code>SplitWords</code>: then it sees the whole sentence and drops all of it.)"))

    # ------------------------------------------------------------------ 7
    nb.md(r"""
## 7 · Frames can also travel backwards (upstream)
Most frames travel **downstream** (left → right): the caller's voice moves towards the AI, the AI's reply moves towards the speaker.

**The problem.** Sometimes a later stage knows something an earlier stage needs. Only the output at the very end knows *when the caller actually starts hearing the bot*, but turn detection near the start needs to know that, to decide whether the caller is interrupting.

**The idea.** A processor can push a frame **upstream** (right → left), back towards the earlier stages.
""")
    nb.diagram("downstream_upstream")
    nb.md(r"""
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
| **Why frames and pipelines** | a call is a continuous stream that must be handled in small pieces, by stages working at the same time, and must be interruptible |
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
