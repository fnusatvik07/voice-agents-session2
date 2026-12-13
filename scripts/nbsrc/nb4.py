from nb_common import NB, SETUP, banner, callout


def build():
    nb = NB()
    nb.md(banner(4, "Memory, tools and flows", "The bot remembers the conversation, uses tools on real data, says \"let me check that…\", and follows a conversation plan."))
    nb.md(r"""
## What you'll learn
1. **Memory**: how the bot remembers earlier turns (the `LLMContext`).
2. **Tools**: Python functions the AI can call to look things up or change things.
3. **The filler**: saying *"let me check that…"* while a tool runs, so the caller isn't left in silence.
4. **Flows**: a conversation in steps (greet → help → wrap up), each step with its own instructions and tools.

## The big picture: the "think" stage needs more than a model
An LLM on its own is a clever text predictor with three big gaps. Each part of this notebook fills one:

| Gap | Why it hurts on a call | The fix |
|---|---|---|
| it **forgets** everything between requests | "yes, the large one": large *what*? | **memory**: the `LLMContext` |
| it **can't see your data** or do anything | it can't know where order 1042 is, so it guesses | **tools**: functions it can ask you to run |
| one long prompt for the **whole call** | the more instructions and tools it juggles at once, the more mistakes it makes | **Flows**: the call as a series of focused steps |

Plus one voice-only detail: while a tool runs, the line goes silent, so we add a **filler**.

To keep things quick, we **type** to the bot instead of speaking. A small helper, `chat()`, sends each typed message the same way a finished spoken sentence would arrive, and prints the reply. Everything works the same with voice.
""")
    nb.code(SETUP)
    nb.code(r'''from pipecat.frames.frames import *
from pipecat.processors.aggregators.llm_context import LLMContext
from pipecat.processors.aggregators.llm_response_universal import LLMContextAggregatorPair
from pipecat.services.openai.llm import OpenAILLMService

def new_llm(instructions="You are Acme Electronics' phone assistant. Reply in one or two short sentences, "
                         "no emojis or lists: your words will be spoken."):
    """A fresh OpenAI LLM service (each pipeline gets its own)."""
    return OpenAILLMService(api_key=os.environ["OPENAI_API_KEY"],
                            settings=OpenAILLMService.Settings(model=os.getenv("LLM_MODEL", "gpt-5.4-mini"),
                                                               system_instruction=instructions))''')

    # ------------------------------------------------------------------ 1
    nb.md(r"""
## 1 · Memory: the `LLMContext`
**The problem.** An LLM has **no memory** of its own. Each request is answered as if it were the first time it ever heard from you.

**The idea.** Every time it replies, send it the **whole conversation so far**, from the start. The "memory" isn't inside the model at all: it's a list that *you* keep and resend. Pipecat keeps that list in an **`LLMContext`**: an ordered list of messages.
""")
    nb.video("s2v09_llm_has_no_memory", "an LLM has no memory")
    nb.diagram("llm_memory")
    nb.md(r"""
| Role | Who wrote it | Example |
|---|---|---|
| `developer` / `system` | you: instructions | "You are Acme's phone assistant…" |
| `user` | the caller | "Hi, my name is Sam." |
| `assistant` | the bot | "Hi Sam! How can I help?" |
| `tool` | a tool's result | `{"status": "shipped"}` |

The two **context aggregators** keep it up to date:
- **`user_agg`** (before the LLM): when the caller finishes a sentence, adds it as a `user` message and asks the LLM to reply.
- **`assistant_agg`** (after the TTS and the speaker): adds what the bot **actually said** as an `assistant` message. If the caller interrupts half-way, only the half they heard is saved.
""")
    nb.code(r'''context = LLMContext()
user_agg, assistant_agg = LLMContextAggregatorPair(context)

await chat([user_agg, new_llm(), assistant_agg], context,
           ["Hi, my name is Sam and I'm looking for headphones.",
            "What's my name, and what am I looking for?"])
show_context(context)''')
    nb.md(r"""
The second answer is right because the LLM saw **both** messages. The table is exactly what the LLM reads every turn.

| Code | What it does |
|---|---|
| `LLMContext()` | An empty conversation. |
| `LLMContextAggregatorPair(context)` | The two processors that write into it. |
| `chat(stages, context, messages)` | Our helper: sends each message like a finished spoken sentence and prints the reply. Inside, it puts an `LLMMessagesAppendFrame(messages=[...], run_llm=True)` into the pipeline: "add this message to the conversation, then let the LLM reply". |
""")
    nb.md(callout("warn", "The context <b>grows every turn</b>, and the LLM is paid per word it reads. A long phone call can mean thousands of words re-read each turn. Pipecat has a context summarizer for long calls; Session 3 covers cost."))

    # ------------------------------------------------------------------ 2
    nb.md(r"""
## 2 · Tools: letting the AI look things up
**The problem.** The LLM only knows what it learned in training and what's in the context. It has never seen *your* order database, so if you ask "where is order 1042?" it can only guess, and a confident guess on a support line is worse than no answer.

**The idea.** Describe some of your functions to the LLM. When it needs one, it doesn't run it (it can't run code); it **asks you to run it**, with arguments it filled in from the conversation. You run it, hand back the result, and the LLM writes its answer from that real data.
""")
    nb.video("s2v10_tool_calls_and_filler", "tool calls and the filler")
    nb.diagram("tool_call_loop")
    nb.md(r"""
A **tool** is a normal Python function that the AI may decide to call. In Pipecat it is an `async` function whose **first argument is `params`**. Its name, arguments and docstring are turned into a description the LLM reads, so **the docstring is an instruction to the AI**: write it carefully.

We'll make a tiny "database" of orders and two tools for Acme Electronics.
""")
    nb.code(r'''from pipecat.services.llm_service import FunctionCallParams

ORDERS = {"1042": {"item": "X200 headphones", "status": "shipped", "arriving": "Friday"},
          "1043": {"item": "Mini speaker", "status": "being packed", "arriving": "next Tuesday"}}
STOCK = {"x200 headphones": {"in_stock": 12, "price": 79.99}, "mini speaker": {"in_stock": 0, "price": 39.99}}

async def order_status(params: FunctionCallParams, order_number: str):
    """Look up where a customer's order is.

    Args:
        order_number: the order number the caller gives, e.g. "1042".
    """
    order = ORDERS.get(order_number.strip())
    print(f"   🔧 order_status({order_number!r}) → {order}")              # so we can SEE the tool run
    await params.result_callback(order or {"error": "no order with that number"})

async def check_stock(params: FunctionCallParams, product: str):
    """Check whether a product is in stock, and its price.

    Args:
        product: the product name, e.g. "X200 headphones".
    """
    info = STOCK.get(product.lower().strip(), {"error": "not a product we sell"})
    print(f"   🔧 check_stock({product!r}) → {info}")
    await params.result_callback(info)''')
    nb.md(r"""
| Code | What it does |
|---|---|
| `async def order_status(params: FunctionCallParams, order_number: str)` | A tool. `params` is always first; Pipecat fills it in. The other arguments (`order_number`) are filled in **by the AI**, from what the caller said. |
| The docstring | Becomes the tool's description. `Args:` tells the AI what each argument means. |
| `await params.result_callback({...})` | **Hands the result back.** Pipecat adds it to the context as a `tool` message, then lets the LLM continue so it can tell the caller. |

Now give the tools to the context and ask:
""")
    nb.code(r'''context = LLMContext(tools=[order_status, check_stock])              # ← the tools go into the context
user_agg, assistant_agg = LLMContextAggregatorPair(context)
w = watch()

await chat([user_agg, new_llm(), w, assistant_agg], context,
           ["Where is my order 1042?",
            "And do you have the mini speaker?"])
show_context(context)''')
    nb.md(r"""
In the context you can see the full tool cycle, twice:
1. **user**: the question;
2. **assistant 🔧 calls** `order_status({"order_number": "1042"})`: the AI decided to use a tool, with the right argument;
3. **tool ↳** the result from our Python function;
4. **assistant**: the answer, written using that result.

And these are the frames that went past during it:
""")
    nb.code(r'''show_frames(w)''')
    nb.md(r"""
| Frame | Means |
|---|---|
| `FunctionCallsStartedFrame` | the AI has decided to call one or more tools |
| `FunctionCallInProgressFrame` | a tool is running |
| `FunctionCallResultFrame` | the tool finished; carries the result |
| then `LLMFullResponseStartFrame` … `LLMTextFrame` … | the AI writes the answer using the result |
""")

    # ------------------------------------------------------------------ 3
    nb.md(r"""
## 3 · The filler: "let me check that…"
**The problem.** A tool can take a second or two (a real database, a real shipping API). In a chat window the user sees a spinner. On the phone there's nothing to see, and **silence feels broken**: callers say "hello? are you there?"

**The idea.** Do what a human support agent does. As soon as the AI decides to use a tool, say something short ("let me check that for you") while the tool runs. That's the cyan arrow in the tool-call picture above.

Pipecat services have **events**. `on_function_calls_started` fires the moment the AI decides to call a tool, so we use it to make the TTS say a filler line. This time we **listen** to the result.
""")
    nb.code(r'''from pipecat.services.cartesia.tts import CartesiaTTSService

class CollectAudio(FrameProcessor):
    """Keeps every piece of the bot's voice (from Notebook 3)."""
    def __init__(self):
        super().__init__(); self.audio, self.sample_rate = bytearray(), 24000
    async def process_frame(self, frame, direction):
        await super().process_frame(frame, direction)
        if isinstance(frame, TTSAudioRawFrame):
            self.audio.extend(frame.audio); self.sample_rate = frame.sample_rate
        await self.push_frame(frame, direction)

async def slow_order_status(params: FunctionCallParams, order_number: str):
    """Look up where a customer's order is.

    Args:
        order_number: the order number the caller gives, e.g. "1042".
    """
    await asyncio.sleep(1.5)                                               # pretend the database is slow
    await params.result_callback(ORDERS.get(order_number.strip(), {"error": "not found"}))

llm = new_llm()
tts = CartesiaTTSService(api_key=os.environ["CARTESIA_API_KEY"],
                         settings=CartesiaTTSService.Settings(voice="86e30c1d-714b-4074-a1f2-1cb6b552fb49"))

@llm.event_handler("on_function_calls_started")                            # ← runs when the AI picks a tool
async def say_filler(service, function_calls):
    await tts.queue_frame(TTSSpeakFrame("Let me check that for you."))     # ← speak this right away

context = LLMContext(tools=[slow_order_status])
user_agg, assistant_agg = LLMContextAggregatorPair(context)
voice = CollectAudio()
spoken = []                                                                # count finished speeches
def two_speeches_done(frame):
    if isinstance(frame, TTSStoppedFrame):
        spoken.append(frame)
    return len(spoken) >= 2                                                # the filler, then the answer

await run([user_agg, llm, tts, voice, assistant_agg],
          frames=[LLMMessagesAppendFrame(messages=[{"role": "user", "content": "Hi, where is my order 1042?"}], run_llm=True)],
          until=two_speeches_done)
play(voice.audio, voice.sample_rate)''')
    nb.md(r"""
You hear **"Let me check that for you."** first, then the real answer.

| Code | What it does |
|---|---|
| `@llm.event_handler("on_function_calls_started")` | Registers a function to run when this event happens. Services, transports and workers all have events. |
| `say_filler(service, function_calls)` | Our handler. `function_calls` lists the tools the AI chose, if you want a different filler per tool. |
| `tts.queue_frame(TTSSpeakFrame(...))` | Puts a "say this" frame directly into the TTS service, so it's spoken at once, before the tool finishes. |
| `LLMMessagesAppendFrame(messages=[...], run_llm=True)` | Adds the caller's message to the conversation and lets the LLM reply. This is what `chat()` does for you. |
| `until=two_speeches_done` | Stop after the second `TTSStoppedFrame`: the filler, then the answer. |
""")
    nb.md(callout("idea", "The filler is a tiny detail that makes a huge difference to how a voice agent <i>feels</i>. Real support agents do it all the time: <i>\"one moment…\", \"let me pull that up…\"</i>."))

    # ------------------------------------------------------------------ 4
    nb.md(r"""
## 4 · Flows: a conversation in steps
**The problem.** So far the bot has **one** set of instructions and **all** its tools for the whole call. That's fine for short chats. But a real support line has many tasks (orders, returns, stock, store hours, transfers), each with its own rules. Put all of that in one prompt and the LLM starts mixing them up: it skips the identity check, or calls the refund tool while still greeting.

**The idea.** Real support calls follow a plan:

**greet → find out what they need → help with it → wrap up**

So split the call into **steps**, and give each step **only** the instructions and tools it needs. Moving to the next step is itself a tool call, so the LLM decides *when* to move on, but you decide *where* it can go. This is a **state machine**, and in Pipecat it's called a **Flow**.

**Pipecat Flows** (built into Pipecat since 1.5) lets you write that plan as **nodes**. Each node has:

| Part of a node | What it is |
|---|---|
| `name` | a label, e.g. `"greet"` |
| `role_message` | who the bot is (usually set once, on the first node) |
| `task_messages` | what to do **in this step** |
| `functions` | the tools allowed **in this step**; each one can **move the call to the next node** |
| `pre_actions` / `post_actions` | things to do on entering / leaving, e.g. `{"type": "end_conversation"}` to hang up |

A Flow function is like a tool, with two differences: its first argument is the **`flow_manager`** (not `params`), and it **returns** two things: a result for the AI, and **the next node** (or `None` to stay).
""")
    nb.video("s2v11_flows", "Flows: the call as a map of steps")
    nb.diagram("flow_nodes")
    nb.code(r'''from pipecat.flows import FlowManager, NodeConfig

async def caller_has_order(flow_manager: FlowManager, order_number: str):
    """The caller wants to know about an order. Call this once you know the order number.

    Args:
        order_number: the order number the caller gives, e.g. "1042".
    """
    flow_manager.state["order"] = ORDERS.get(order_number.strip())       # remember it for later steps
    print(f"   ➡️  moving to node 'order_help' (order {order_number})")
    return {"order": flow_manager.state["order"]}, order_help_node()      # (result for the AI, next node)

async def caller_is_done(flow_manager: FlowManager):
    """The caller has no more questions."""
    print("   ➡️  moving to node 'goodbye'")
    return None, goodbye_node()

def greet_node() -> NodeConfig:
    return NodeConfig(
        name="greet",
        role_message="You are Acme Electronics' phone assistant. One or two short sentences per reply. "
                     "No emojis or lists: your words will be spoken.",
        task_messages=[{"role": "developer", "content": "Greet the caller and ask how you can help. "
                        "If they ask about an order, get the order number, then call caller_has_order."}],
        functions=[caller_has_order],
    )

def order_help_node() -> NodeConfig:
    return NodeConfig(
        name="order_help",
        task_messages=[{"role": "developer", "content": "Tell the caller where their order is, using the order "
                        "details you were given, then ask if they need anything else. If not, call caller_is_done."}],
        functions=[caller_is_done],
    )

def goodbye_node() -> NodeConfig:
    return NodeConfig(
        name="goodbye",
        task_messages=[{"role": "developer", "content": "Thank the caller and say goodbye in one sentence."}],
        post_actions=[{"type": "end_conversation"}],                     # hang up after this
    )''')
    nb.md(r"""
| Code | What it does |
|---|---|
| `NodeConfig(name=..., task_messages=[...], functions=[...])` | One step of the conversation. |
| `role_message` | Set on the first node; it stays for the whole call. |
| `functions=[caller_has_order]` | The **only** tools the AI can use in this step. Fewer choices, fewer mistakes. |
| `return {...}, order_help_node()` | Gives the AI a result **and moves the call to the next node**, which brings new instructions and new tools. |
| `flow_manager.state[...]` | A dictionary that lasts for the whole call: remember things across nodes. |
| `post_actions=[{"type": "end_conversation"}]` | After the goodbye is spoken, end the call. |

Now run it. The `FlowManager` connects the flow to the pipeline; `initialize(greet_node())` starts the first node, so **the bot speaks first**.
""")
    nb.code(r'''llm = new_llm()
context = LLMContext()
pair = LLMContextAggregatorPair(context)                                  # Flows wants the pair itself
holder = {}

async def start_flow(worker):
    holder["flow"] = FlowManager(worker=worker, llm=llm, context_aggregator=pair)   # connect flow ↔ pipeline
    await holder["flow"].initialize(greet_node())                                   # start at 'greet'

await chat([pair.user(), llm, pair.assistant()], context,
           ["Hi, I'm calling about my order.", "It's 1042.", "No, that's all, thanks!"],
           on_start=start_flow)

print("final node:", holder["flow"].current_node, "| remembered:", holder["flow"].state)''')
    nb.md(r"""
| Code | What it does |
|---|---|
| `pair = LLMContextAggregatorPair(context)` | Keep the pair object; `pair.user()` and `pair.assistant()` are the two processors. |
| `FlowManager(worker=..., llm=..., context_aggregator=pair)` | Connects the flow to the running pipeline. In a real agent you also pass `transport=transport`. |
| `await flow.initialize(greet_node())` | Enters the first node: sets the instructions and tools, and lets the bot speak first. |
| `flow.current_node`, `flow.state` | Where the call is now, and what it has remembered. |

You can see the call move **greet → order_help → goodbye**, each step with its own instructions and tools. In the Session 2 project, the Acme Electronics support line is built exactly like this.
""")

    # ------------------------------------------------------------------ recap
    nb.md(r"""
## ✅ Recap

| Idea | In one sentence |
|---|---|
| **Why** | the LLM forgets, can't see your data, and gets confused by too much at once: memory, tools and Flows fix each one |
| **`LLMContext`** | the whole conversation, re-read by the LLM every turn; that's its memory |
| **Context aggregators** | `user_agg` adds what the caller said and triggers the LLM; `assistant_agg` saves what the bot actually said |
| **Tool** | `async def tool(params, ...)` with a good docstring; give it via `LLMContext(tools=[...])`; reply with `params.result_callback(...)` |
| **Tool frames** | `FunctionCallsStartedFrame` → `FunctionCallInProgressFrame` → `FunctionCallResultFrame` → the answer |
| **Filler** | `@llm.event_handler("on_function_calls_started")` → `tts.queue_frame(TTSSpeakFrame("Let me check…"))` |
| **Flows** | the call as nodes; each node has its own instructions and tools; functions return `(result, next_node)` |

**Next, Notebook 5 · Turn-taking and interruptions:** how Pipecat knows the caller has *finished* speaking, and how it lets them interrupt.
""")
    nb.md(callout("try", "Add a third tool, <code>store_hours()</code>, that returns <code>\"8 am to 8 pm, every day\"</code>, give it to the context in section 2, and ask <i>\"When do you close?\"</i>."))
    return nb
