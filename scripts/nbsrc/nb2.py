from nb_common import NB, SETUP, banner, callout


def build():
    nb = NB()
    nb.md(banner(2, "Pipelines and workers", "What actually runs a pipeline, how it starts and stops, and how an interruption throws away waiting frames. No API keys needed."))
    nb.md(r"""
## What you'll learn
1. **Pipeline, worker, runner**: the three objects that run every Pipecat agent, and what each one does.
2. **Putting frames in while it runs**, like a live microphone.
3. **Two ways to stop**: `EndFrame` (finish first) and `CancelFrame` (stop now).
4. **Observers**: watching every hop between processors without changing the pipeline.
5. **Interruptions**: why data frames are thrown away and system frames are not, seen happening.
""")
    nb.md(r"""
## The big picture: a pipeline is a plan, not a program
`Pipeline([stt, llm, tts])` only **describes** the stages and their order, like a recipe. Something still has to actually **cook**:

- start every stage and tell it the audio settings;
- keep a **queue** for every stage, so a slow stage doesn't block a fast one;
- accept new frames **while it runs** (the caller keeps talking);
- react to **interruptions** by emptying those queues;
- **stop cleanly**: politely when the conversation ends, instantly when the caller hangs up;
- and on a phone line, do all of this for **many calls at once**, each one separate.

Pipecat splits this into three objects, so each has one clear job:
""")
    nb.video("s2v04_pipeline_worker_runner", "pipeline, worker, runner")
    nb.diagram("worker_runner")
    nb.md(callout("analogy", "A <b>restaurant</b>. The <b>pipeline</b> is the recipe: the steps, in order. A <b>worker</b> is the cook making one order from that recipe, from start to finish. The <b>runner</b> is the kitchen manager: it opens the kitchen, lets many cooks work at once, and closes up properly at the end of the night."))
    nb.code(SETUP)
    nb.code(r'''from pipecat.frames.frames import Frame, TextFrame, EndFrame, CancelFrame
from pipecat.processors.frame_processor import FrameDirection, FrameProcessor

class Shout(FrameProcessor):                         # the processor from Notebook 1
    async def process_frame(self, frame, direction):
        await super().process_frame(frame, direction)
        if isinstance(frame, TextFrame):
            frame = TextFrame(frame.text.upper())
        await self.push_frame(frame, direction)''')

    # ------------------------------------------------------------------ 1
    nb.md(r"""
## 1 · Pipeline, worker, runner
In Notebook 1 our `run()` helper hid these three objects. Every Pipecat agent uses exactly these three:

| Object | Its job | Analogy |
|---|---|---|
| **`Pipeline`** | the processors, in order | the assembly line |
| **`PipelineWorker`** | runs **one** pipeline: sends `StartFrame`, keeps the queues, handles interruptions, takes frames you put in, finishes on `EndFrame` | the shift supervisor for that line |
| **`WorkerRunner`** | runs one or more workers until they're all finished; stops them cleanly on Ctrl+C | the factory manager |

In a phone agent: **one call = one pipeline + one worker.** The runner keeps the program going.
""")
    nb.md(callout("warn", "Older tutorials and blog posts use <code>PipelineTask</code> and <code>PipelineRunner</code>. Those names were <b>renamed in Pipecat 1.3</b> to <code>PipelineWorker</code> and <code>WorkerRunner</code>. The old names still work but are deprecated; use the new ones."))
    nb.code(r'''from pipecat.pipeline.pipeline import Pipeline
from pipecat.pipeline.worker import PipelineWorker
from pipecat.workers.runner import WorkerRunner

w = watch()
pipeline = Pipeline([Shout(), w])                    # 1. the processors, in order
worker = PipelineWorker(pipeline)                    # 2. a worker that runs this pipeline
runner = WorkerRunner(handle_sigint=False)           # 3. a runner (False: don't grab Ctrl+C inside a notebook)

await worker.queue_frames([TextFrame("hello"), TextFrame("one sandwich please"), EndFrame()])   # 4. frames to process
await runner.add_workers(worker)                     # 5. give the worker to the runner
await runner.run()                                   # 6. run until every worker has finished

show_frames(w)''')
    nb.md(r"""
| Line | What it does |
|---|---|
| `Pipeline([Shout(), w])` | Joins the processors. Pipecat links each one to the next, and adds an invisible entrance and exit at the ends. |
| `PipelineWorker(pipeline)` | Creates the worker. In a real agent you also pass settings here, e.g. `idle_timeout_secs` (hang up after N seconds of silence) or `observers=[...]` (section 4). |
| `WorkerRunner(handle_sigint=False)` | Creates the runner. In a real program keep the default (`True`) so Ctrl+C stops the agent cleanly. |
| `worker.queue_frames([...])` | Puts frames in at the **start** of the pipeline. They wait in the worker's queue until the pipeline is running. |
| `runner.add_workers(worker)` | Hands the worker to the runner. |
| `runner.run()` | Starts everything: `StartFrame` goes through first, then your frames, and `run()` returns once `EndFrame` has reached the end. |

This is exactly what our `run()` helper does for you in the other notebooks.
""")

    # ------------------------------------------------------------------ 2
    nb.md(r"""
## 2 · Putting frames in while it runs
**The problem.** In a real call nobody hands you all the frames at the start. The caller's voice arrives a new piece every 20 ms, **while the pipeline is already busy** with the earlier pieces.

**The idea.** The worker has an input queue that you can add to at any time. Python's `asyncio` lets two jobs share the time: while one job waits (for the next piece of audio, for a network reply), the other gets to run. So we run two things at the same time:
- the **runner**, which keeps the pipeline going;
- a **feeder** that calls `worker.queue_frame(...)` every now and then, like a microphone.
""")
    nb.code(r'''import asyncio

w = watch()
worker = PipelineWorker(Pipeline([Shout(), w]))
runner = WorkerRunner(handle_sigint=False)
await runner.add_workers(worker)

async def feeder():                                   # pretends to be a microphone sending words
    for word in ["can", "I", "get", "a", "sandwich"]:
        await worker.queue_frame(TextFrame(word))     # put one frame in…
        await asyncio.sleep(0.3)                      # …then wait 0.3 s, like real speech
    await worker.queue_frame(EndFrame())              # done: finish and stop

await asyncio.gather(runner.run(), feeder())          # run BOTH at the same time
frame_timeline(w, "Frames arriving over time, one every 0.3 s")''')
    nb.md(r"""
| Line | What it does |
|---|---|
| `worker.queue_frame(frame)` | Puts **one** frame in at the start of the pipeline, now. |
| `asyncio.sleep(0.3)` | Waits without blocking anything else. |
| `asyncio.gather(runner.run(), feeder())` | Runs the pipeline and the feeder **together**. Each one pauses at its `await`, which gives the other a turn. In a real agent the transport is the feeder: it queues the caller's audio as it arrives. |

The timeline shows the frames spread out over time, just like a voice arriving piece by piece.
""")

    # ------------------------------------------------------------------ 3
    nb.md(r"""
## 3 · Two ways to stop: `EndFrame` vs `CancelFrame`
**The problem.** A call can end in two very different ways:
- **the conversation is over**: the bot should finish its goodbye sentence *before* hanging up;
- **the caller hung up**: nobody is listening, so stop immediately and don't waste money on speech nobody hears.

**The idea.** Two stop frames, of two different **kinds**. The kind decides where each one lands in the queue:
""")
    nb.video("s2v05_end_vs_cancel", "two ways to stop")
    nb.diagram("end_vs_cancel")
    nb.md(r"""
| Frame | Kind | Meaning | Used when |
|---|---|---|---|
| `EndFrame` | control | "finish **everything that's already queued**, then stop" | the conversation ended normally: say goodbye, then hang up |
| `CancelFrame` | system | "stop **now**, drop whatever is waiting" | the caller hung up: no one is listening any more |

To see the difference, we'll use a **slow** processor that takes 0.25 s per frame, queue 8 words, and stop each way.
""")
    nb.code(r'''class Slow(FrameProcessor):
    """Takes 0.25 s to handle each text frame, like a busy service."""
    async def process_frame(self, frame, direction):
        await super().process_frame(frame, direction)
        if isinstance(frame, TextFrame):
            await asyncio.sleep(0.25)
        await self.push_frame(frame, direction)

words = [TextFrame(f"word {i}") for i in range(1, 9)]

w_end = watch()
await run([Slow(), w_end], frames=words + [EndFrame()])            # stop politely

async def cancel_after_a_moment(worker):
    await asyncio.sleep(0.8)
    await worker.queue_frame(CancelFrame())                          # stop now
w_cancel = watch()
await run([Slow(), w_cancel], frames=[TextFrame(f"word {i}") for i in range(1, 9)], feed=cancel_after_a_moment)

count = lambda w: sum(r["frame"] == "TextFrame" for r in w.rows)
print(f"with EndFrame   : {count(w_end)} of 8 words got through")
print(f"with CancelFrame: {count(w_cancel)} of 8 words got through")''')
    nb.md(r"""
- **`EndFrame`**: all 8 words got through. `EndFrame` waited in the queue behind them, so it only arrived after everything else.
- **`CancelFrame`**: only the first few got through. It's a **system** frame, so it jumped the queue and stopped the pipeline immediately.
""")

    # ------------------------------------------------------------------ 4
    nb.md(r"""
## 4 · Observers: watching every hop
**The problem.** You want to **see** what happens inside a live agent: log every frame, measure how long the LLM took, show a dashboard. Our `watch()` is a processor, so to use it you have to **change the pipeline** and put it at one particular point. You don't want to rewire a working agent just to look at it.

**The idea.** An **observer**. You give it to the worker, and the worker tells it about **every** frame that moves between **any** two processors. It isn't a stage in the line, so it can't slow down or break the pipeline. Real agents use observers for logging, measuring delays, and dashboards.
""")
    nb.diagram("observer")
    nb.code(r'''from pipecat.observers.base_observer import BaseObserver, FramePushed

class HopPrinter(BaseObserver):
    """Prints every hop a text frame makes."""
    async def on_push_frame(self, data: FramePushed):                    # called for EVERY hop of EVERY frame
        if isinstance(data.frame, TextFrame):
            print(f"{type(data.source).__name__:>16}  →  {type(data.destination).__name__:<16} {data.frame.text!r}")

class Hello(FrameProcessor):
    async def process_frame(self, frame, direction):
        await super().process_frame(frame, direction)
        await self.push_frame(frame, direction)

worker = PipelineWorker(Pipeline([Hello(), Shout()]), observers=[HopPrinter()])    # observers go to the WORKER
runner = WorkerRunner(handle_sigint=False)
await worker.queue_frames([TextFrame("one sandwich"), EndFrame()])
await runner.add_workers(worker)
await runner.run()''')
    nb.md(r"""
| Code | What it does |
|---|---|
| `class HopPrinter(BaseObserver)` | An observer is a class based on `BaseObserver`. |
| `on_push_frame(self, data)` | Called every time **any** processor pushes **any** frame to another. |
| `data.source`, `data.destination` | The processor that sent it, and the one receiving it. |
| `data.frame`, `data.direction` | The frame itself, and which way it's going. |
| `PipelineWorker(..., observers=[HopPrinter()])` | Observers are given to the **worker**, not put in the pipeline. |

Two things to notice:
- The frame changed from `'one sandwich'` to `'ONE SANDWICH'` at the hop out of `Shout`.
- You see processors you never added (`PipelineSource`, `PipelineSink`, `RTVIProcessor`). Those are the pipeline's own entrance and exit, plus `RTVIProcessor`, which Pipecat adds so a browser or phone app can follow the conversation. You'll meet RTVI again in Notebook 6.
""")

    # ------------------------------------------------------------------ 5
    nb.md(r"""
## 5 · Interruptions: seeing waiting frames thrown away
Now the most important behaviour in a voice agent.

**The situation:** the bot is speaking a long answer, word by word. The caller says *"no, stop!"*. The bot must stop **at once**, and everything it was about to say must be **thrown away**.

**How Pipecat does it:** an `InterruptionFrame` (a **system** frame) rushes through the pipeline. Every processor it reaches **empties its queue of data and control frames**. In a real agent this is sent automatically when turn detection hears the caller speak (Notebook 5). Here we send it ourselves.

Here's the whole idea in one picture:
""")
    nb.video("s2v06_interruption", "an interruption, step by step")
    nb.diagram("interruption", "Animated: the bot speaks two words, then the InterruptionFrame races through and the waiting words are thrown away.")
    nb.md(r"""
Now let's make it happen. We use the slow processor again as our "speaker" (one word every 0.25 s), queue 12 words, and interrupt after 1 second.
""")
    nb.md(callout("warn", "<b>There is no caller and no microphone in this cell.</b> Nobody says \"stop\". We <i>fake</i> the moment the caller talks with a timer: <code>caller_interrupts</code> waits 1 second, then sends the interruption itself. "
                  "This cell is only about what happens <i>after</i> an interruption is decided: how the waiting words get thrown away. "
                  "<i>How</i> a real agent decides that the caller is talking over the bot is Notebook 5. (Spoiler: it never looks at <i>which</i> words the caller says. Any speech while the bot is talking counts.)"))
    nb.code(r'''from pipecat.frames.frames import InterruptionFrame, InterruptionWorkerFrame

class Speaker(FrameProcessor):
    """Pretends to speak: one word every 0.25 s. Has NO interruption code: FrameProcessor handles that."""
    async def process_frame(self, frame, direction):
        await super().process_frame(frame, direction)
        if isinstance(frame, TextFrame):
            await asyncio.sleep(0.25)                                    # "saying" the word takes time
        await self.push_frame(frame, direction)

async def caller_interrupts(worker):
    await asyncio.sleep(1.0)                                             # the caller lets the bot talk for 1 s…
    await worker.queue_frame(InterruptionWorkerFrame())                  # …then talks over it
    await asyncio.sleep(0.6)
    await worker.queue_frame(EndFrame())

w = watch()
reply = [TextFrame(f"word{i}") for i in range(1, 13)]                    # a 12-word reply, all queued at once
await run([Speaker(), w], frames=reply, feed=caller_interrupts)

spoken = [r["carries"] for r in w.rows if r["frame"] == "TextFrame"]
print(f"the bot managed to say {len(spoken)} of 12 words:", ", ".join(s.strip("'") for s in spoken))
show_frames(w)''')
    nb.md(r"""
| Code | What it does |
|---|---|
| `InterruptionWorkerFrame()` | Asks the **worker** to interrupt. The worker turns it into an `InterruptionFrame` and sends it through the pipeline immediately (it's a system frame). |
| `InterruptionFrame` in the table | You can see it arrive in the middle of the words. |
| The words after it | **Never arrived.** They were data frames waiting in the queue, and the interruption threw them away. |

That's it: interruptions in a voice agent are simply **"a system frame that empties the queues"**. Notebook 5 shows how Pipecat decides *when* to send it: when it hears the caller start talking over the bot.
""")
    nb.md(callout("idea", "This is why the <b>kind</b> of a frame matters. The bot's words (data frames) were thrown away. The interruption itself (a system frame) went straight through. In a real call, the caller's voice is also a system frame, so it's never lost."))
    nb.code(r'''frame_timeline(w, "The interruption arrives, and the remaining words never come")''')

    # ------------------------------------------------------------------ recap
    nb.md(r"""
## ✅ Recap

| Idea | In one sentence |
|---|---|
| **Why three objects** | the pipeline is the plan; the worker runs one call; the runner keeps the program alive for many calls |
| **`Pipeline`** | the processors, in order |
| **`PipelineWorker`** | runs one pipeline (one call): start, queues, interruptions, finish |
| **`WorkerRunner`** | runs the workers until they're done; stops them cleanly on Ctrl+C |
| **`queue_frame(s)`** | put frames in, before or while it runs |
| **`EndFrame` / `CancelFrame`** | finish first, then stop / stop now |
| **Observer** | sees every hop between processors without being in the pipeline |
| **Interruption** | a system frame (`InterruptionFrame`) that throws away waiting data and control frames |

**Next, Notebook 3 · Services:** real AI inside the pipeline. AssemblyAI listens, OpenAI thinks, Cartesia speaks, and you'll hear the result.
""")
    nb.md(callout("try", "In section 5, interrupt sooner (change <code>1.0</code> to <code>0.4</code>) or later (<code>2.5</code>). How many words get through each time?"))
    return nb
