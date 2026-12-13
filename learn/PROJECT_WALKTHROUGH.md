# Teacher's walkthrough: the Acme phone agent

The order to present the code in class: **database -> tools -> flow -> pipeline -> phone path -> dashboard**.
Each file starts with a docstring that says where it sits and how to run it, and has numbered blocks
(`# ---- 1. ...`) so you can say "now block 4" and everyone finds it.

## The whole system on one slide

```
 caller's phone
      |
   Twilio  (turns the call into a WebSocket of audio)
      |
    ngrok  (a public address that reaches your laptop)
      |
 Pipecat runner  (port 7860, starts bots/acme_agent.py once per call)
      |
 PIPELINE:  input -> STT -> user aggregator -> LLM -> TTS -> output -> assistant aggregator
                                                |
                                         tools (bots/acme_flow.py)
                                                |
                                       store/db.py -> SQLite (store/acme.db)

 events (words, tools, latency, summary) -> bots/dashboard_events.py
      -> POST /event -> dashboard/server.py -> WebSocket -> dashboard/index.html  (port 8091)
```

---

## 1. The database: `store/seed.py` and `store/db.py`

**What they do.** `seed.py` builds `store/acme.db` (products, customers, orders, returns, store info, calls). `db.py` is
a handful of small functions, each one query, each returning plain dicts the LLM can read.

**Show these**

- `seed.py` block 4: dates are relative to today, so "order 1042 arrives Friday" is always true.
  ```python
  def next_friday(today): ...
  def make_orders(today): ... d(-1) ... d(6)   # yesterday, in six days
  ```
- `db.py` `get_order`: the JOIN that adds the customer's name and a weekday ("Friday") the bot can say aloud.
- `db.py` `_return_problem`: every rule for a return (order exists, contains the item, delivered, within 30 days) in plain English.
- `db.py` `create_return`: the only function that writes (`INSERT INTO returns`).
- `db.py` `TOPIC_WORDS`: "what time do you close" -> `hours`.

**Why it is built this way.** The tools never touch SQL. If we swapped SQLite for Postgres, only `db.py` changes.
Error strings are written for the LLM to say ("delivered 45 days ago; the window is 30 days").

Reset the data any time: `uv run python store/seed.py` (it deletes past calls too).

---

## 2. The tools: `bots/acme_flow.py` blocks 2 to 5

**What it does.** Each tool is an async function. Pipecat turns its **docstring and type hints** into the tool
description the LLM sees, so the docstring is the prompt for that tool.

**Show these**

- `order_status`: smallest complete tool. Docstring with `Args:`, call `db.get_order`, return `(result, None)`.
- `list_products`: the `how_to_answer` field. After a real phone call the bot read out the whole catalogue, so the
  tool result itself now tells the LLM: "name three or four kinds in one short sentence".
- `check_return`: asked BEFORE the caller is asked to confirm, so the bot never promises a return that is not allowed.
- `create_return`: its docstring says "only call this after you asked 'Shall I start the return?' and the caller said yes".
- `@tracked` (block 2): one decorator times every tool and publishes a `tool_call` event.
  ```python
  outcome = await tool(flow_manager, *args, **kwargs)
  result, next_node = outcome
  publish(call_id, "tool_call", name=tool.__name__, args=kwargs, result=result, duration_ms=duration_ms)
  ```

**Why it is built this way.** Every tool returns `(result, next_node)`. `None` means "stay where you are". Most tools
return `None` on purpose: see the next section.

---

## 3. The flow: `bots/acme_flow.py` blocks 5 to 7

```
help (greets on the first turn, then answers with tools)
  |-> wrap_up    (caller_is_done)
  |-> transfer   (transfer_to_human, real phone calls only)
```

**Show these**

- `help_node(first_turn=...)`: one node, eight functions, one instruction string (`HELP_INSTRUCTIONS`).
- `first_node()`: the same node with a greeting prepended, so the bot speaks first.
- `transfer_to_human`: no Twilio keys (browser test) -> returns a `note` telling the LLM to apologise and carry on.
  Real call -> returns `transfer_node()`.
- `redirect_call_to_human`: one POST to Twilio's REST API with `<Dial>` TwiML. Our audio stream ends, the human rings.
- `LOOKUP_TOOLS`: the set of tools that earn the "Let me check that for you." filler.

**Why one node.** Every node change costs an extra LLM round trip, about 2 seconds of silence on the phone. The first
design had greet -> identify -> help -> wrap up. Callers heard long gaps. Now identification is a *tool* inside
`help`, and the bot changes node only when the conversation truly changes (done, or handing over to a human).
This is the best "engineering for the real world" story in the project: it came from a real phone call.

`acme_flow.py` has no audio, so `tests/test_acme_text.py` drives it with typed messages.

---

## 4. The pipeline: `bots/acme_agent.py` block 4

**Show these, in this order**

- 4b, the three services: `make_stt()` (Deepgram if there is a key, else AssemblyAI), `OpenAILLMService`, `CartesiaTTSService`.
- 4c, the filler:
  ```python
  if any(call.function_name in acme_flow.LOOKUP_TOOLS for call in function_calls):
      await tts.queue_frame(TTSSpeakFrame(FILLER))
  ```
  `on_function_calls_started` fires **once per batch** of tool calls, so the caller hears it once, and only for
  lookups, never for "caller is done" or "transfer".
- 4d, turn-taking: `MinWordsUserTurnStartStrategy(min_words=2)` (a cough or "uh-huh" does not interrupt) and
  `FunctionCallUserMuteStrategy()` (the caller is muted while a tool runs, so half a sentence cannot cancel it).
- 4e, **the pipeline list, top to bottom, in one place**:
  ```python
  Pipeline([transport.input(), stt, user_aggregator, llm, tts, transport.output(), assistant_aggregator])
  ```
- 4i and 4j, the call lifecycle: connect -> `flow.initialize(first_node())`; disconnect -> summary, save, tell the dashboard.

**Why it is built this way.** `assistant_aggregator` sits **after** `transport.output()`, so memory records what the bot
*actually said*. If the caller interrupts mid-sentence, the unspoken half never enters the conversation.
The summary (block 3) is wrapped in `try/except`: a failed summary must never lose the call record.

---

## 5. The phone path: `-t twilio` and ngrok

**What to say.** Twilio answers the phone call and opens a WebSocket to our server carrying 8 kHz audio. ngrok gives
that WebSocket a public address. The runner reads the call's id (`call_sid`) and the caller's number, and the
`transport_params` dict in block 5 picks the right transport:

```python
"twilio": lambda: FastAPIWebsocketParams(audio_in_enabled=True, audio_out_enabled=True)   # phone
"webrtc": lambda: TransportParams(...)                                                    # browser
```

Everything below the transport (pipeline, flow, tools) is **identical** for browser and phone. That is the point of
the transport block. The call sid is saved in `flow.state["twilio_call_sid"]` (block 4h), which is how
`redirect_call_to_human` knows which call to move.

Commands: `ngrok http 7860`, then `uv run bots/acme_agent.py -t twilio -x <host>`, and point the Twilio number's
"A call comes in" webhook at `https://<host>`.

---

## 6. The dashboard: `bots/dashboard_events.py`, `dashboard/server.py`, `dashboard/index.html`

**`dashboard_events.py`, fire-and-forget.**
```python
task = asyncio.get_running_loop().create_task(_post(event))   # do not wait
...
except Exception:
    _down_until = time.time() + RETRY_AFTER_SECS              # dashboard is off: stay quiet
```
Why: the dashboard is a nice-to-have. A slow or dead dashboard must never add a millisecond of silence to a phone call.
Timeout 0.5 s, errors swallowed.

**`server.py`.** `apply(event)` is a small if/elif that updates the in-memory call, `receive()` forwards each event to every
open page, `/api/info` returns the phone number from `TWILIO_PHONE_NUMBER`.

**`index.html`.** Plain HTML, CSS and JS, no libraries. Show: `handlers` (one function per event type: "what does this
event change?"), `latencyClass` (green under 1.5 s, amber under 3 s, red above), `toolHtml` (a tool card:
name, arguments, result, duration), and `loadDatabase` (a new return row flashes green).

**Why it is built this way.** The agent knows nothing about the page: it only sends events. Add a second dashboard, or a
log file, and the agent does not change.

---

## How we made the conversation good

**The idea: measure, do not guess.** `tests/conversation_eval.py` plays 17 scripted callers (Indian English, rude caller,
sold-out product, return refused, unknown order, a laptop we do not sell...) through the real Flow, tools and database.
A stronger LLM (the judge, `gpt-5.5`) reads each finished conversation and scores 8 criteria from 1 to 5 against the real
database: facts, handled fully, graceful "no", natural spoken style, understands the caller, one question at a time,
confirms before acting, invents nothing. Each run is about two minutes and prints a table (saved in `tests/eval_results.md`).
Loop: run, read the low scores and their one-line reasons, fix the smallest thing, run again.

| | before | after 4 rounds |
|---|---|---|
| overall average | 4.2 | 4.8 |
| graceful no / handled fully / confirms | 3.1 / 3.9 / 3.3 | 4.9 / 4.6 / 5.0 |
| lowest single score in the table | 1 | 4 |

**Where the fixes went, in order of how well they worked**

1. **Tool results that say what to do next.** Cheapest and strongest. A tool result may carry a `what_to_say` hint and the
   alternative: `check_stock` for a sold-out colour returns the other colours in stock; a backordered `order_status`
   returns the in-stock alternative; `check_return` returns the reason in plain words. The LLM just reads it out.
2. **A new small tool only when the flow needed it.** The bot used to ask "shall I start the return?" before knowing the
   order was 41 days old. `check_return` runs first. `identify_caller` now returns the caller's orders, so
   "I'm Aisha Khan, where are my earbuds?" works from a name alone.
3. **Short prompt wording.** `ROLE` got the spoken style, Indian English hints and one example of a graceful refusal;
   `HELP_INSTRUCTIONS` got "a reason is not a yes". Still two short paragraphs: long prompts slow every turn.

**Before and after (real runs)**

*Return refused (order 1047, delivered 41 days ago)*
- Before: "Please confirm you want me to start the return for the webcam from order one zero four seven..." (it would have promised
  a return it could not make; judge: 1 out of 5 for graceful no)
- After: "Sorry, the webcam is past our thirty day return window, so we can't take it back. If you want, I can help you find
  a new one instead." (apologises, plain reason, offers a way forward; 5 out of 5)

*Sold out (Pulse smartwatch in black)*
- Before: "The black Pulse smartwatch is out of stock right now. It's priced at one hundred ninety nine dollars when available."
- After: the tool result carries the silver one, so the bot says it is sold out in black and offers silver in stock at the
  same price.

*Name only ("I'm Aisha Khan, where are my earbuds?")*
- Before: it typed her name into the order lookup, got an error, and answered "I need your order number."
- After: `identify_caller` returns her orders, and the bot answers about the earbuds order directly.

**A finding worth telling the class.** The first fix for confirmations (a sentence in the prompt) did not work: the bot still
treated "it is too quiet for me" (a reason) as a yes. What worked was changing the order of questions in the instructions
("if the reason is missing, ask ONLY for the reason") and tightening the `create_return` docstring. The eval caught it
because that scenario scored 1 on "confirms" three runs in a row; a human trying the call twice might never have noticed.

**What is still imperfect.** The judge is an LLM, so scores move by about 0.1 between runs: look at the low rows, not the
decimals. The scripted callers cannot react to the bot, so the eval does not test "the caller answers a different question
than the one asked". Spoken style is the softest score (4.5): the bot is correct and polite but a little plain.

---

## Live demo script

Before class: seed the database, start the dashboard (`uv run dashboard/server.py`), start ngrok and the agent,
open `http://localhost:8091` on the projector. The header shows the number to call.

| You say on the call | Point at on the dashboard |
|---|---|
| (wait) | Status turns **LIVE CALL**. The `help` pill lights up. The bot's greeting arrives as a bubble. |
| "Hi, what can I buy?" | A `list_products` tool card slides in with its duration (a few ms). You heard the filler, then one short sentence. |
| "Where is my order 1042?" | `order_status` card: argument `order number 1042`, result status shipped, arrival day Friday. |
| "Do you have X200 headphones in black? How much?" | `check_stock` card with the price. Look at the **big latency number**: green, amber or red? |
| Talk over the bot on purpose | The amber "caller interrupted" line, and the interruptions counter goes up. |
| "I want to return my Mini speaker from order 1050. It's too quiet." then "Yes, go ahead." | The bot reads the policy first, then `create_return`. A **NEW** row flashes in the Database panel. |
| "That's all, thanks." | Pill moves to `wrap_up`, the bot says goodbye. |
| (hang up) | A summary card appears with an outcome badge (resolved, return created...). The call stays in the list. |

If the transfer is configured, say "Can I talk to a person?": the pill goes to `transfer` and the call rings the human.
In the browser test the bot instead explains it cannot transfer and carries on.

Teaching questions to ask the class: *Which number is the delay, and what makes it grow?* (STT end-of-turn wait, LLM
round trips, TTS start.) *Why did we cut the nodes?* (each node change is another LLM trip.)
