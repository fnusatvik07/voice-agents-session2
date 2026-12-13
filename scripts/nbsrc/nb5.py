from nb_common import NB, SETUP, banner, callout


def build():
    nb = NB()
    nb.md(banner(5, "Turn-taking and interruptions", "How Pipecat knows the caller started talking, when they've really finished, and when the bot should stop and listen."))
    nb.md(r"""
## What you'll learn
1. **The three questions** every voice agent answers, many times a second.
2. **VAD** (voice activity detection): *is someone speaking right now?* Run on a real recording and drawn as a picture.
3. **Smart Turn**: *have they finished, or are they just pausing?* A small AI model, run on the same recording.
4. **Turn strategies**: how Pipecat combines these, and how to change them.
5. **Interruptions**: letting the caller talk over the bot, and when *not* to.

In Session 1 we decided the caller had finished after a fixed amount of silence. You saw the problem: too short cuts people off, too long feels slow. This notebook is how Pipecat does better.
""")
    nb.code(SETUP)

    # ------------------------------------------------------------------ 1
    nb.md(r"""
## 1 · The three questions

| Question | Answered by | Frames it produces |
|---|---|---|
| **Has the caller started speaking?** | VAD, or the first words from speech-to-text | `VADUserStartedSpeakingFrame`, `UserStartedSpeakingFrame` |
| **Has the caller finished their turn?** | Smart Turn (by default) | `UserStoppedSpeakingFrame`: now the LLM may reply |
| **Should the bot stop talking?** | if the caller starts a turn while the bot speaks | `InterruptionFrame` (Notebook 2): throws away the rest of the reply |

You saw these frames in Notebook 3's complete voice turn. Now let's see how each decision is made.
""")

    # ------------------------------------------------------------------ 2
    nb.md(r"""
## 2 · VAD: is someone speaking right now?
**VAD** (voice activity detection) listens to tiny slices of audio, a few hundredths of a second each, and gives each one a **confidence**: how sure it is that it's a human voice. Pipecat uses **Silero VAD**, a small free model that runs on your own computer.

Let's run it on the customer's recording from Session 1: *"Hi there! Can I get a turkey sandwich with Swiss cheese, lettuce, and mustard?"*
""")
    nb.code(r'''from pipecat.audio.vad.silero import SileroVADAnalyzer
from pipecat.audio.vad.vad_analyzer import VADParams

pieces, rate = wav_pieces("turn1_greeting.wav")
audio = b"".join(pieces) + bytes(rate * 2)                 # the whole recording, plus 1 s of silence after it
display(play(audio, rate))

vad = SileroVADAnalyzer()                                  # the VAD model
vad.set_sample_rate(rate)                                  # tell it the audio is 16,000 measurements a second
window = vad.num_frames_required() * 2                     # how many BYTES it looks at each time
print(f"VAD looks at {window} bytes at a time = {window / 2 / rate * 1000:.0f} ms of audio")
print("settings:", vad.params)''')
    nb.md(r"""
| Code | What it does |
|---|---|
| `SileroVADAnalyzer()` | Loads the VAD model (it comes with Pipecat; nothing to download). |
| `vad.set_sample_rate(rate)` | Tells it the audio format. **In a real pipeline Pipecat does this for you** when the call starts. |
| `vad.num_frames_required()` | How many measurements it needs per decision: 512 measurements = 1,024 bytes = 32 ms. |
| `vad.params` | Its settings: see the table below. |

| Setting | Default | Meaning |
|---|---|---|
| `confidence` | 0.7 | how sure it must be to call it speech |
| `start_secs` | 0.2 | speech must last this long before "started speaking" (ignores clicks and coughs) |
| `stop_secs` | 0.2 | quiet must last this long before "stopped speaking" |
| `min_volume` | 0.6 | ignore anything quieter than this (background noise) |

Now run it over the whole recording, 32 ms at a time, and draw the result:
""")
    nb.code(r'''import numpy as np
import matplotlib.pyplot as plt

confidences = []
for i in range(0, len(audio) - window, window):                      # walk through the audio, 32 ms at a time
    chunk = audio[i:i + window]
    confidences.append(float(np.ravel(vad.voice_confidence(chunk))[0]))   # how sure is it a voice: 0 to 1

t = np.arange(len(confidences)) * window / 2 / rate                  # time of each slice, in seconds
wave_ = np.frombuffer(audio, dtype=np.int16) / 32768
fig, (a1, a2) = plt.subplots(2, 1, figsize=(12, 4.2), sharex=True, gridspec_kw={"height_ratios": [1, 1]})
a1.plot(np.arange(len(wave_)) / rate, wave_, color="#94A3B8", lw=0.5)
for ti, c in zip(t, confidences):                                      # shade every slice above the threshold
    if c >= vad.params.confidence:
        a1.axvspan(ti, ti + window / 2 / rate, color="#2563EB", alpha=0.25, lw=0)
a1.set_title("The recording; blue = VAD says someone is speaking", loc="left", fontweight="bold"); a1.set_yticks([])
a2.plot(t, confidences, color="#2563EB", lw=1.6); a2.axhline(vad.params.confidence, color="#DC2626", ls="--", lw=1)
a2.text(t[-1], vad.params.confidence + 0.03, "threshold 0.7", color="#DC2626", ha="right", fontsize=9)
a2.set_ylabel("confidence"); a2.set_xlabel("seconds"); a2.set_ylim(0, 1.05)
for a in (a1, a2):
    for s in ("top", "right"): a.spines[s].set_visible(False)
plt.tight_layout(); plt.show()''')
    nb.md(r"""
| Code | What it does |
|---|---|
| `vad.voice_confidence(chunk)` | The model's answer for one 32 ms slice: 0 = no voice, 1 = certainly a voice. |
| `np.ravel(...)[0]`, `float(...)` | The model returns a tiny array; this turns it into a plain number. |
| blue shading | every slice whose confidence is above the 0.7 threshold. |

Inside a pipeline, Pipecat turns these numbers into a **state** using the settings: `QUIET` → `STARTING` (voice, but not for `start_secs` yet) → `SPEAKING` → `STOPPING` (quiet, but not for `stop_secs` yet) → `QUIET`. Those changes are what produce `VADUserStartedSpeakingFrame` and `VADUserStoppedSpeakingFrame`.

Look at the blue areas: VAD notices **every** gap: after "Hi there!", but also the short breaths **inside** the question, at about 4.0 s ("…Swiss cheese,") and 4.5 s ("lettuce,"). That's the problem. **VAD only knows "sound" or "no sound". It can't tell a pause for breath from the end of a sentence.**
""")

    # ------------------------------------------------------------------ 3
    nb.md(r"""
## 3 · Smart Turn: have they finished, or just paused?
**Smart Turn** is a small AI model trained on thousands of real conversations. Instead of only measuring silence, it listens to **how the speech ends**: the tone, the rhythm, whether the sentence sounds complete. It returns a **probability that the turn is complete**.

It runs **on your own computer** in about 50 ms, and since Pipecat 1.12 it's the **default**. Let's ask it at each pause VAD found: *"is the caller done here?"*
""")
    nb.code(r'''from pipecat.audio.turn.smart_turn.local_smart_turn_v3 import LocalSmartTurnAnalyzerV3

smart_turn = LocalSmartTurnAnalyzerV3()                  # the Smart Turn model (v3, runs locally)
smart_turn.set_sample_rate(rate)

async def finished_at(seconds):
    """Give Smart Turn the recording up to this moment, and ask: has the caller finished?"""
    smart_turn.clear()                                    # forget the previous question
    for k in range(int(seconds * rate * 2) // window):    # feed it the audio, 32 ms at a time
        smart_turn.append_audio(audio[k * window:(k + 1) * window], is_speech=confidences[k] > 0.5)
    decision, info = await smart_turn.analyze_end_of_turn()
    return decision.name, info.probability

moments = [(0.75, 'after "Hi there!"'),
           (2.0,  'mid-sentence, still talking'),
           (4.05, 'pause after "…Swiss cheese,"'),
           (4.6,  'pause after "lettuce,"'),
           (5.5,  'just after "…and mustard?" (0.2 s of quiet)'),
           (6.0,  'after "…mustard?" + 0.7 s of quiet'),
           (6.3,  'after "…mustard?" + 1.0 s of quiet')]
results = []
for at, label in moments:
    decision, prob = await finished_at(at)
    results.append((at, label, prob, decision))

import pandas as pd
(pd.DataFrame(results, columns=["at (s)", "moment", "probability finished", "decision"])
   .style.hide(axis="index").format({"at (s)": "{:.2f}", "probability finished": "{:.0%}"})
   .map(lambda d: f"color:{'#16A34A' if d == 'COMPLETE' else '#D97706'};font-weight:700", subset=["decision"]))''')
    nb.md(r"""
| Code | What it does |
|---|---|
| `LocalSmartTurnAnalyzerV3()` | Loads the Smart Turn model (open source; comes with Pipecat). |
| `finished_at(seconds)` | Our small function: asks Smart Turn about one moment of the recording. |
| `smart_turn.clear()` | Forget the previous audio. |
| `append_audio(chunk, is_speech=...)` | Give it the audio so far, and whether VAD thought each slice was speech. |
| `await smart_turn.analyze_end_of_turn()` | Ask: is the turn complete? Returns a decision (`COMPLETE` / `INCOMPLETE`) plus the probability. |
""")
    nb.code(r'''fig, ax = plt.subplots(figsize=(12, 3.4))
ax.plot(np.arange(len(wave_)) / rate, wave_, color="#CBD5E1", lw=0.5)
for n, (at, label, prob, dec) in enumerate(results):
    colour = "#16A34A" if dec == "COMPLETE" else "#D97706"
    ax.axvline(at, ymax=0.78 if n % 2 else 0.98, color=colour, lw=2)
    ax.text(at, 1.0 if n % 2 == 0 else 0.62, f"{prob:.0%}\n{'finished' if dec == 'COMPLETE' else 'not yet'}", color=colour,
            ha="center", va="top", fontsize=9, fontweight="bold",
            bbox=dict(facecolor="white", edgecolor="none", pad=1))
ax.set_ylim(-1, 1.1); ax.set_yticks([]); ax.set_xlabel("seconds")
ax.set_title("Smart Turn at each moment: orange = 'they're not done', green = 'they're done'", loc="left", fontweight="bold")
for s in ("top", "right", "left"): ax.spines[s].set_visible(False)
plt.tight_layout(); plt.show()''')
    nb.md(r"""
Read the table top to bottom:
- **After "Hi there!"**: finished (very likely). Correct: a greeting *is* a complete turn. A real bot would reply "Hi! How can I help?", and the caller would carry on. (That's why `min_words`, in section 4, exists.)
- **Mid-sentence, and the pauses inside the question** ("…Swiss cheese," / "lettuce,"): **not yet**, at about 1%. The voice clearly sounds unfinished.
- **Right after "…mustard?"**: still unsure, only 0.2 s later.
- **After ~0.7 s of quiet**: **finished**. Smart Turn gets surer as the quiet continues.

A silence timer can't do this: every one of those pauses is a silence. Smart Turn listens to **how the voice ends**, so the caller can pause mid-sentence without being cut off. **This is the difference between a bot that interrupts you and one that waits for you.**
""")
    nb.md(callout("idea", "VAD answers <i>\"is there a voice?\"</i>. Smart Turn answers <i>\"is the sentence finished?\"</i>. Pipecat uses both: VAD to notice speech quickly, Smart Turn to decide when to reply."))

    # ------------------------------------------------------------------ 4
    nb.md(r"""
## 4 · Turn strategies: how Pipecat decides
The **user aggregator** (Notebooks 3–4) is where turn-taking lives. It uses **strategies**: rules for when a turn **starts** and when it **stops**.

**The defaults** (you get these without writing anything):

| | Strategy | Rule |
|---|---|---|
| **start** | `VADUserTurnStartStrategy` | VAD hears a voice |
| **start** | `TranscriptionUserTurnStartStrategy` | or speech-to-text produces words |
| **stop** | `TurnAnalyzerUserTurnStopStrategy(LocalSmartTurnAnalyzerV3)` | Smart Turn says the turn is complete |

**Other strategies you can choose:**

| Strategy | Rule | Good for |
|---|---|---|
| `MinWordsUserTurnStartStrategy(min_words=3)` | a turn only starts after N words | ignoring "mm-hm", "yeah", coughs: the bot isn't interrupted by them |
| `WakePhraseUserTurnStartStrategy` | a turn starts only after a phrase ("hey Acme") | always-listening devices |
| `SpeechTimeoutUserTurnStopStrategy` | stop after a fixed silence | the simple Session 1 way |
| `LLMTurnCompletionUserTurnStopStrategy` | an LLM judges if the sentence is complete | very hard cases; slower |

This is how you set them:
""")
    nb.code(r'''from pipecat.processors.aggregators.llm_context import LLMContext
from pipecat.processors.aggregators.llm_response_universal import LLMContextAggregatorPair, LLMUserAggregatorParams
from pipecat.turns.user_turn_strategies import UserTurnStrategies
from pipecat.turns.user_start import MinWordsUserTurnStartStrategy
from pipecat.turns.user_stop import TurnAnalyzerUserTurnStopStrategy

context = LLMContext()
user_agg, assistant_agg = LLMContextAggregatorPair(
    context,
    user_params=LLMUserAggregatorParams(
        vad_analyzer=SileroVADAnalyzer(params=VADParams(stop_secs=0.2)),              # VAD, with its settings
        user_turn_strategies=UserTurnStrategies(
            start=[MinWordsUserTurnStartStrategy(min_words=3)],                       # need 3 words to start a turn
            stop=[TurnAnalyzerUserTurnStopStrategy(turn_analyzer=LocalSmartTurnAnalyzerV3())],   # Smart Turn decides the end
        ),
    ),
)
print("user aggregator ready:", type(user_agg).__name__)''')
    nb.md(r"""
| Code | What it does |
|---|---|
| `LLMUserAggregatorParams(...)` | Settings for the user aggregator: where turn-taking is configured. |
| `vad_analyzer=SileroVADAnalyzer(params=VADParams(...))` | Which VAD, with which settings. |
| `UserTurnStrategies(start=[...], stop=[...])` | The rules. Lists: **any** start strategy can start a turn; **any** stop strategy can end it. |
| `MinWordsUserTurnStartStrategy(min_words=3)` | A turn (and so an interruption) only starts after 3 words. |
| `TurnAnalyzerUserTurnStopStrategy(turn_analyzer=...)` | End the turn when the turn analyzer (Smart Turn) says so. This is the default; we wrote it out to show it. |
""")

    # ------------------------------------------------------------------ 5
    nb.md(r"""
## 5 · Interruptions: when the caller talks over the bot
When a **user turn starts while the bot is speaking**, Pipecat sends an **`InterruptionFrame`**. As you saw in Notebook 2, it throws away everything the bot hadn't said yet, and the bot goes quiet and listens. **This is on by default.**

Three settings decide how easily the bot gets interrupted:

| Setting | Effect |
|---|---|
| `MinWordsUserTurnStartStrategy(min_words=3)` | "mm-hm" or "okay" doesn't stop the bot; a real sentence does |
| `user_mute_strategies=[MuteUntilFirstBotCompleteUserMuteStrategy()]` | the caller **can't** interrupt the greeting; the first sentence is always heard in full |
| `user_mute_strategies=[FunctionCallUserMuteStrategy()]` | the caller is ignored **while a tool runs**, so an interruption can't cancel a half-finished order |
""")
    nb.code(r'''from pipecat.turns.user_mute import MuteUntilFirstBotCompleteUserMuteStrategy, FunctionCallUserMuteStrategy

user_agg, assistant_agg = LLMContextAggregatorPair(
    LLMContext(),
    user_params=LLMUserAggregatorParams(
        vad_analyzer=SileroVADAnalyzer(),
        user_turn_strategies=UserTurnStrategies(start=[MinWordsUserTurnStartStrategy(min_words=3)]),
        user_mute_strategies=[MuteUntilFirstBotCompleteUserMuteStrategy(),    # greeting can't be interrupted
                              FunctionCallUserMuteStrategy()],                # nor a running tool
    ),
)
print("ready: interrupts need 3 words; the greeting and running tools can't be interrupted")''')
    nb.md(callout("warn", "On the phone, <b>echo</b> can look like an interruption: the caller's phone plays the bot's voice, the microphone picks it up, and the bot \"hears\" itself and stops. Real phone networks cancel most echo; in a browser, use headphones. <code>min_words</code> helps too."))

    # ------------------------------------------------------------------ recap
    nb.md(r"""
## ✅ Recap

| Idea | In one sentence |
|---|---|
| **VAD** (`SileroVADAnalyzer`) | is there a voice in this 32 ms slice? Fast, local, but can't tell a pause from the end |
| **VAD settings** | `confidence`, `start_secs`, `stop_secs`, `min_volume` |
| **Smart Turn** (`LocalSmartTurnAnalyzerV3`) | has the caller finished their sentence? A local AI model; the default since Pipecat 1.12 |
| **Turn strategies** | `UserTurnStrategies(start=[...], stop=[...])` in `LLMUserAggregatorParams` |
| **Interruption** | a user turn starting while the bot speaks → `InterruptionFrame` → the rest of the reply is dropped |
| **Tuning interruptions** | `min_words`, and mute strategies for the greeting and running tools |

**Next, Notebook 6 · Transports and a complete agent:** connect a real microphone and speaker (browser) or a phone line (Twilio), and run the whole agent.
""")
    nb.md(callout("try", "In section 2, set <code>VADParams(stop_secs=0.8)</code> (create a new <code>SileroVADAnalyzer(params=...)</code>) and run the drawing again. What happens to the short pauses?"))
    return nb
