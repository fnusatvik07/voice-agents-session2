"""Generate every slide of the Session 2 deck, in the same look and markup as Session 1.

Pictures are written as @img/<name>, @dia/<name>, videos as @vid/<name>, posters as @post/<name>.
  python3 slides.py            -> writes deck.json, deck.css and slides/<id>.html with /_blob/ urls (blobs.json)
  python3 slides.py preview    -> writes one local HTML file per slide into the scratchpad (for screenshots)
"""
import json, html, pathlib, sys, re

HERE = pathlib.Path(__file__).parent
DECK = HERE / "project"
S2 = HERE.parent.parent                      # .../session2
S1 = pathlib.Path("/Users/datasense/Desktop/voice-agents")
PREVIEW = pathlib.Path("/private/tmp/claude-502/-Users-datasense-Desktop-voice-agents-session2/"
                       "9c734d71-5520-4f4c-b36f-0b46c4d09925/scratchpad/deck")
BRAND = "Voice Agents Cohort · Session 2"
PHONE = "+1 (229) 568-2932"

def img(n):  return f"@img/{n}"
def vid(n):  return f"@vid/{n}"
def post(n): return f"@post/{n}"
def dia(n):  return f"@dia/{n}"
def esc(t):  return html.escape(t)

S = []   # (id, cls, inner, notes)
def add(id, cls, inner, notes): S.append((id, cls, inner, notes))
def kicker(t, c=""): return f'<p class="kicker {c}">{t}</p>'

def card(image, tag, title, body, c=""):
    return (f'<div class="card {c}"><img src="{img(image)}" alt=""><div class="in"><p class="tag">{tag}</p>'
            f'<h3 class="{c}">{title}</h3><p class="body">{body}</p></div></div>')

def split(id, kick, title, content, image, alt, notes, kc=""):
    add(id, "split", f'''<div class="txt">{kicker(kick, kc)}
<h2>{title}</h2>
{content}
</div>
<img class="pic" src="{img(image)}" alt="{esc(alt)}">''', notes)

def video_slide(id, part, title, vname, alt, steps, takeaway, notes, kc=""):
    st = "\n".join(f'<div class="step"><p class="n">{i+1}</p><p>{s}</p></div>' for i, s in enumerate(steps))
    add(id, "", f'''{kicker(part + " · Video", kc)}
<h2>{title}</h2>
<div class="vrow">
<img class="vid" src="{post(vname)}" data-video="{vid(vname)}" data-video-sound="on" data-video-loop="off" data-video-start="click" alt="{esc(alt)}">
<div class="side">
<p class="label">What to notice</p>
{st}
<p class="takeaway">{takeaway}</p>
</div>
</div>''', notes)

def divider(id, n, title, line, image, alt, notes):
    add(id, "bleed", f'''<img class="bg" src="{img(image)}" alt="{esc(alt)}">
<div class="txt">
<p class="bignum">{n:02d}</p>
<h1>{title}</h1>
<p class="lede">{line}</p>
</div>''', notes)

def dia_slide(id, part, title, name, alt, takeaway, notes, kc=""):
    """A concept diagram (white SVG) on a light card, with one line under it."""
    add(id, "", f'''{kicker(part, kc)}
<h2>{title}</h2>
<div class="dcard"><img src="{dia(name)}" alt="{esc(alt)}"></div>
<p class="dcap">{takeaway}</p>''', notes)

# ---- code painting (same as Session 1)
KW = r"\b(async def|def|async for|await|yield|return|if|elif|for|in|try|finally|while|import|from|with|not|any)\b"
def _paint(text):
    t = esc(text)
    if t.lstrip().startswith("#"):
        return f'<span class="cm">{t}</span>'
    t = re.sub(r"(&quot;[^&]*?&quot;|&#x27;[^&]*?&#x27;)", r'<span class="st">\1</span>', t)
    return re.sub(KW, r'<span class="kw">\1</span>', t)

def code_lines(path, picks, lines=None, bare=False):
    """picks: substrings (or (substring, marker)) found in order in the file -> numbered lines, gaps shown as a dotted line."""
    lines = lines or (S2 / path).read_text().splitlines()
    out, i, last = [], 0, None
    for p in picks:
        mark = None
        if isinstance(p, tuple):
            p, mark = p
        j = next(k for k in range(i, len(lines)) if p in lines[k])
        if last is not None and j != last + 1:
            out.append('<div class="gap">⋮</div>')
        m = f'<span class="mk">{mark}</span>' if mark else ""
        shown = re.sub(r"\s+#.*$", "", lines[j]) if bare and not lines[j].lstrip().startswith("#") else lines[j]
        out.append(f'<div class="ln{" on" if mark else ""}"><span class="no">{j + 1}</span><span class="tx">{_paint(shown)}</span>{m}</div>')
        i, last = j + 1, j
    return "\n".join(out)

def code_slide(id, cls, kick, title, path, picks, callouts, cmd, cmd_note, notes, lines=None, bare=False):
    cl = "\n".join(f'<div class="callout"><span class="mk">{i + 1}</span><p>{c}</p></div>' for i, c in enumerate(callouts))
    run = f'<div class="runit"><p><span>$</span> {cmd}</p><small>{cmd_note}</small></div>' if cmd else ""
    add(id, cls, f'''{kicker(kick, cls)}
<h2>{title}</h2>
<p class="file">📄 <b>{path}</b></p>
<div class="codewrap">
<div class="codebox">
{code_lines(path, picks, lines, bare)}
</div>
<div class="callouts">
{cl}
{run}
</div>
</div>''', notes)

def nb(id, kick, title, path, rows, head, notes):
    tr = "".join(f'<tr><td class="k">{a}</td><td>{b}</td></tr>' for a, b in rows)
    split(id, kick, title, f'''<p class="body" style="margin-top:22px">Open <code>{path}</code></p>
<table class="tbl tight"><tr>{"".join(f"<th>{h}</th>" for h in head)}</tr>{tr}</table>''',
          "notebook", "A laptop glowing with a notebook open on the screen.", notes)
    i = [s[0] for s in S].index(id)
    s = S[i]
    S[i] = (s[0], s[1], s[2].replace(f'<p class="kicker ">{kick}</p>', f'<p class="badge">{kick}</p>'), s[3])

P1 = "1 · Why frames and pipelines"
P2 = "2 · Frames and processors"
P3 = "3 · Pipelines and workers"
P4 = "4 · Services"
P5 = "5 · Memory, tools and Flows"
P6 = "6 · Turn-taking"
P7 = "7 · Phone calls"
P8 = "8 · The Acme project"
P9 = "9 · One agent, three ways"

# ================================================================ 0 welcome
add("cover", "bleed", f'''<img class="bg" src="{img("cover")}" alt="A glowing studio microphone with a ribbon of blue, green and orange light flowing away from it.">
<div class="txt">
<p class="kicker">Voice Agents Cohort</p>
<h1>A voice agent you can phone</h1>
<p class="lede">Frames, pipelines and turn-taking, then a real agent that answers a real phone number.</p>
<div class="chips"><p class="chip on">Session 2</p><p class="chip">Pipecat</p><p class="chip">90 minutes</p></div>
</div>''',
"Welcome back. Today you will build up, idea by idea, what a real voice agent needs: small pieces of data called frames, a pipeline they flow through, and a way to know when a caller has finished talking. At the end of the session you will phone a real agent from your own mobile. The colours are the same as before: blue means listening, green means thinking, orange means speaking.")

video_slide("v-intro", "Watch first", "This call is answered by an AI", "session2_intro",
  "A real phone call to the Acme Electronics agent, with the live dashboard and captions: an order lookup, an interruption, and a return created in the database.",
  ["A real phone call to a real number: nobody on our side picks up.", "Watch the dashboard: the words, the tool calls, the interruption.", "A return is created live in the store's database."],
  "By the end of today, you will have built this agent.",
  "Two minutes. Play it with sound. This is a real call to the class number, recorded from the dashboard. Do not explain anything yet: just let them see what we are going to build. Then go to the agenda.", "speak")

add("agenda", "", f'''{kicker("Today · 90 minutes")}
<h2>Four blocks. One agent you can call.</h2>
<div class="cards four">
{card("headset", "0 to 40 min", "The ideas", "Frames, pipelines, services, memory, tools, turn-taking and phones. Six notebooks.", "listen")}
{card("think", "40 to 55 min", "The agent, block by block", "One complete agent file, read top to bottom. Then we talk to it in the browser.", "think")}
{card("phone", "55 to 80 min", "The Acme project", "A store database, a live dashboard, and a live phone call to the agent.", "speak")}
{card("next", "80 to 90 min", "Compare and ask", "The same agent in Pipecat, LiveKit and Vapi. Then your questions.", "s2s")}
</div>''',
"Here is the plan for the ninety minutes. The first forty minutes are concepts, each one with a short video, a diagram, and a notebook cell you run yourself. From minute forty to fifty-five we read one complete agent file, block by block, and talk to it in the browser. From fifty-five to eighty we look at the Acme project and make a live phone call. The last ten minutes compare the same agent in three tools, then questions.")

split("build", "What we build", "Acme Electronics gets a phone line", '''<table class="tbl tight">
<tr><th>The caller says</th><th>The agent does</th></tr>
<tr><td class="k">Where is my order 1042?</td><td>looks it up in the database</td></tr>
<tr><td class="k">Do you have X200 headphones?</td><td>checks stock and price</td></tr>
<tr><td class="k">I want to return my speaker</td><td>checks the policy, creates a return</td></tr>
<tr><td class="k">What time do you close?</td><td>answers from store information</td></tr>
<tr><td class="k">Can I talk to a person?</td><td>transfers the call to a human</td></tr>
</table>''', "phone", "A glowing old telephone handset with a ribbon of light.",
"Acme Electronics is a made-up store, but the database is real: products, customers, orders and returns. These five rows are the five things callers ask for. Notice that each one is a different tool the agent can use. By the end of today the agent does every row, on a real phone number.", "speak")

add("how", "", f'''{kicker("How we learn each idea")}
<h2>Watch it. See it. Run it.</h2>
<div class="cards">
{card("headset", "Step 1", "Watch a short video", "A narrated animation explains one idea. No code at all.", "listen")}
{card("think", "Step 2", "See the diagram", "The idea as one picture you can keep in your head.", "think")}
{card("notebook", "Step 3", "Run the notebook cell", "The same idea in real Pipecat code. Change a value and listen.", "speak")}
</div>''',
"Every idea comes in three passes. First a short video, so you get the picture without code. Then a diagram, so you have one image to remember. Then you run the notebook cell yourself. If you get lost in code later, go back to the video in your head: the code always does what the video showed.")

# ================================================================ 1 why frames
divider("why-div", 1, "Why frames and pipelines", "A phone call is a stream, not a question and an answer.", "headset",
        "A glowing headset floating in dark space.",
        "We start with a problem, not a library. Why is Pipecat built the way it is? Because of what goes wrong when you build a voice agent the simplest way.")

video_slide("v-belt", P1, "How a voice agent works: the conveyor belt", "session2_conveyor_belt",
  "A five-minute animated explainer: a voice agent as a conveyor belt with stations (Ear, Listener, Turn judge, Thinker, Speaker, Mouth, Notebook), small pieces of voice riding the belt, an interruption sweeping the belt clear, turn-taking, wake words and tools.",
  ["The slow way: one big box carried room to room, so silence.", "The belt: tiny pieces, every station works at once.", "Alarms (interruptions) skip the queue and clear the belt."],
  "Frames ride a pipeline through processors. Today we build the belt with Pipecat.",
  "Five and a half minutes: the whole session in one story. Play it before any code. Afterwards, ask: what is a frame? (a small piece on the belt) what is a processor? (a station) why can the bot be interrupted? (small pieces always leave a place to cut). Then go through the notebooks.", "listen")

dia_slide("jobs", P1, "A voice agent does three jobs", "voice_agent_jobs",
          "Diagram: audio in, listen turns it into words, think writes a reply, speak turns it into audio out.",
          "Listen, think, speak. Everything else is plumbing.",
          "Same three jobs as before. Listen turns the caller's voice into words. Think decides what to say and which tools to use. Speak turns the reply into voice. The question for today: how do we join them so the caller never waits in silence?")

video_slide("v-why", P1, "Why one step at a time fails", "s2v01_why_frames",
  "Animation: three steps run one after another, with over two seconds of silence; then the same work cut into small pieces runs at once and the silence drops to half a second.",
  ["Each step waits for the one before it to finish.", "A finished reply cannot be cut off, and nobody listens while the bot speaks.", "Small pieces, all stages at once: about half a second."],
  "Cut the audio into small pieces and let every stage work at the same time.",
  "Play the video. The times on screen are illustrative, but the pattern is real. Three problems: long silence, no way to interrupt, and the listening step sits idle while the bot talks. The fix is small pieces. That is why Pipecat is built on frames. Next: the diagram on the following slide, then the names.", "listen")

dia_slide("flow", P1, "Frames flow through a pipeline", "pipeline_flow",
          "Diagram: small frames travelling left to right through a chain of processors.",
          "Frames are the small pieces. A pipeline is the stages they flow through.",
          "This is the one picture for the whole session. Little parcels, called frames, move left to right through stages, called processors. Every stage starts work on the first parcel while later parcels are still arriving.")

add("names", "", f'''{kicker(P1)}
<h2>The idea, then the Pipecat name</h2>
<table class="tbl tight">
<tr><th>The idea</th><th>The Pipecat name</th></tr>
<tr><td>A small piece of audio, text or a signal</td><td class="k listen">Frame</td></tr>
<tr><td>One stage that handles frames</td><td class="k think">FrameProcessor</td></tr>
<tr><td>The stages in order, the plan</td><td class="k speak">Pipeline</td></tr>
<tr><td>The cook that runs one call</td><td class="k">PipelineWorker</td></tr>
<tr><td>The manager of all the cooks</td><td class="k">WorkerRunner</td></tr>
<tr><td>The ears and mouth of the pipeline</td><td class="k s2s">Transport</td></tr>
<tr><td>A connection to an AI company</td><td class="k">Service</td></tr>
<tr><td>The conversation so far, the memory</td><td class="k">LLMContext</td></tr>
</table>''',
"Leave this slide up. It is the glossary for the whole session. The pattern is always the same: we meet the problem first, then the idea, and only then the Pipecat name. If anyone forgets a name later, come back to this table. Do not ask people to memorise it now.")

# ================================================================ 2 frames and processors
divider("frames-div", 2, "Frames and processors", "What moves through a pipeline, and what handles it.", "listen",
        "A glowing blue ear-shaped shell.",
        "Notebook 1. Two ideas: what a frame is, and what a processor does with it.")

video_slide("v-frames", P2, "What actually moves: frames", "s2v02_frames_and_kinds",
  "Animation: a labelled parcel is a TranscriptionFrame; reply words wait in a queue while the caller's voice, a system frame, jumps to the front; an interruption drops the waiting words.",
  ["A frame has a type, some data and an id.", "Audio, transcripts and EndFrame are all frames.", "Urgent frames jump the queue and are never dropped."],
  "Three kinds: system, data and control.",
  "A frame is a labelled parcel. The label is the type, inside is the data. An EndFrame carries nothing: its type is the whole message. The surprise is the queue. When a caller interrupts, the reply words still waiting must be dropped, but the caller's own voice must never be dropped. That is the whole reason there are three kinds. Next slide shows them.", "listen")

dia_slide("kinds", P2, "Three kinds of frame", "three_kinds",
          "Diagram: system frames like an ambulance jump the queue; data frames and control frames keep their order.",
          "System frames jump the queue. Data and control frames keep their order.",
          "Use the ambulance picture. System frames are urgent: they jump the queue and are never dropped. Data frames are the content: audio, text, transcripts. They keep their order and are dropped on an interruption. Control frames are signs on the road, like start and end. Also in order, also dropped, except a few like EndFrame.")

video_slide("v-processor", P2, "Inside a processor", "s2v03_inside_a_processor",
  "Animation: a sentence passes through SplitWords, NoCheese and Shout; a watch placed only at the end hides where changes happened, a watch after each stage shows them.",
  ["process_frame decides: pass on, change, add or drop.", "A watch only sees frames at its own position.", "Watch both sides of a processor to see what it did."],
  "A watch shows one point in the pipeline, not the whole pipeline.",
  "This is the trap that confuses almost everyone. A watch at the end only shows the finished result, like a camera at the end of an assembly line. Put one after each processor and read left to right: one frame in, seven after SplitWords, six after NoCheese, six capitals after Shout. Added, dropped, changed. Then go to the notebook.", "listen")

nb("nb1", "Switch to your laptop", "Notebook 1 · Frames and processors", "notebooks/1_frames_and_processors.ipynb",
   [("1 · 2", "What is a frame? The three kinds"), ("4 · 5", "What is a processor? Your first pipeline"),
    ("6", "SplitWords, NoCheese, Shout: add, drop, change"), ("7 · 8", "Frames travelling upstream; the flow as a picture")],
   ["Section", "What we do"],
   "No keys needed. Run section 6 slowly: it is the live version of the video you just watched. Ask the room to predict how many frames come out of NoCheese before you run it. Then add a Watch before and after each processor and read the columns. Sections 7 and 8 are optional if time is short: upstream frames are the same idea in reverse.")

# ================================================================ 3 pipelines, workers
divider("workers-div", 3, "Pipelines, workers, interruptions", "A pipeline is a plan. Something has to run it.", "server",
        "Two tin-can telephones joined by a line of light.",
        "Notebook 2. A pipeline on its own does nothing. This part is about who runs it, how to stop it, and what an interruption looks like from the inside.")

video_slide("v-worker", P3, "A pipeline is a recipe card", "s2v04_pipeline_worker_runner",
  "Animation: a kitchen; the Pipeline is a recipe card, the PipelineWorker is the cook for one order, the WorkerRunner is the kitchen manager.",
  ["Pipeline: the recipe card. It cooks nothing.", "PipelineWorker: the cook for one call.", "WorkerRunner: the manager. Control C stops all."],
  "One phone call means one pipeline and one worker.",
  "The kitchen picture is easy to remember. The recipe card lists the stages in order but cooks nothing. The worker follows it for one order: it sends the StartFrame, keeps the queues, and stops on the EndFrame. The runner manages one cook or many and shuts them down cleanly. In code it is three short lines. Next: notebook 2, section 1.", "think")

video_slide("v-endcancel", P3, "Two ways to stop a pipeline", "s2v05_end_vs_cancel",
  "Animation: eight words queued; EndFrame waits in line and all eight are processed; CancelFrame jumps to the front and only three get through.",
  ["Queue eight words, then stop the pipeline two ways.", "EndFrame waits its turn: all eight words are processed.", "CancelFrame jumps the queue: only three words."],
  "End when the bot should finish its goodbye. Cancel when the caller hung up.",
  "EndFrame is a control frame, so it waits at the back of the queue: a polite goodbye. CancelFrame is a system frame, so it jumps to the front and everything waiting is dropped. When to use which: end when the conversation is over, cancel when the caller hung up, because nobody is listening. Run section 3 of notebook 2 after this.", "think")

video_slide("v-interrupt", P3, "An interruption, step by step", "s2v06_interruption",
  "Animation: a bot reads a twelve word reply one word every quarter second; a voice detector hears the caller, an InterruptionFrame races through, and nine words are thrown away.",
  ["A twelve word reply, one word every quarter second.", "VAD hears any voice while the bot speaks.", "InterruptionFrame: word 4 cancelled, words 5 to 12 dropped."],
  "Three of twelve words said. The bot goes quiet and the caller is heard.",
  "Any voice counts: stop, wait or um. The decision never looks at the words. The InterruptionFrame is a system frame so it races straight through and every queued data frame is dropped. In the notebook there is no caller: a timer fakes the moment, and the Speaker has no interruption code of its own. The FrameProcessor it is built on does it. Run section 5 next.", "think")

nb("nb2", "Switch to your laptop", "Notebook 2 · Pipelines and workers", "notebooks/2_pipelines_and_workers.ipynb",
   [("1", "Pipeline, PipelineWorker, WorkerRunner"), ("2", "Putting frames in while it runs"),
    ("3", "EndFrame against CancelFrame, side by side"), ("4", "Observers: watching every hop"),
    ("5", "An interruption, seen happening")],
   ["Section", "What we do"],
   "No keys needed. In section 3, run both stops and count the words that got through: eight against three. In section 5, change the moment of the interruption and see how many words are said before the bot goes quiet. Section 4 introduces observers: they watch every hop without sitting inside the pipeline.")

# ================================================================ 4 services
divider("services-div", 4, "Services: listen, think, speak", "AI companies plug into the pipeline as processors.", "speak",
        "An orange megaphone with sound rings.",
        "Notebook 3. Until now the pipeline only moved fake data. Now we plug in real AI: AssemblyAI to listen, OpenAI to think and Cartesia to speak.")

video_slide("v-service", P4, "What a service is", "s2v07_what_is_a_service",
  "Animation: speech to text, the language model and text to speech run at other companies; each is a processor that keeps one WebSocket open; audio goes out and transcript frames stream back.",
  ["A service keeps one open connection to a company.", "Audio goes out as it arrives; guesses stream back.", "First a guess, then a better one, then the final words."],
  "Frames in, frames out. Switching company means changing one line.",
  "AssemblyAI, OpenAI and Cartesia each have their own API and message format. You do not want that mess inside your agent. A service hides it: to the rest of the pipeline it is just a processor. Listen to the example: the guess goes from I scream to ice cream before the final TranscriptionFrame. Notebook 3, section 1.", "speak")

video_slide("v-turn", P4, "One complete voice turn", "s2v08_one_voice_turn",
  "Animation: voice flows through speech to text, the user aggregator, the LLM, text to speech and the output; both aggregators share one LLMContext.",
  ["Voice, speech to text, aggregator, LLM, TTS, output.", "Both aggregators share one LLMContext: the memory.", "TTS speaks the first sentence while the LLM writes more."],
  "That overlap is what makes a voice agent feel quick.",
  "Follow one turn from left to right. The user aggregator collects the caller's words, adds them to the context and tells the LLM to reply. The assistant aggregator sits at the very end and saves what the bot actually said. The speed comes from overlap: the TTS starts on the first sentence while the LLM is still writing the second. Next: notebook 3, section 6 runs this on a real recording.", "speak")

code_slide("swap", "speak", P4, "Swap a provider in one line", "notebooks/3_services_listen_think_speak.ipynb",
  [("from pipecat.services.openai.tts import OpenAITTSService", 1), ("tts_openai = OpenAITTSService(", 2),
   "api_key=", ("settings=OpenAITTSService.Settings(voice=\"cedar\"),", 3), ")", "pipeline = Pipeline([stt, user_agg, llm, tts, out])"],
  ["Import the new company's service.", "Build it. The only line that changes.",
   "Pick its voice. Cartesia becomes OpenAI.", "The pipeline list stays exactly the same."],
  "", "",
  "Section 7 of notebook 3. The same sentence spoken by Cartesia, then by OpenAI's cedar voice. Only the service line changed. The table of other swaps: Deepgram for AssemblyAI, ElevenLabs for Cartesia, Claude or Gemini for OpenAI. This works because every service obeys the same rule: frames in, frames out. The last line is a sketch of the pipeline list; the real one comes later.",
  lines=["from pipecat.services.openai.tts import OpenAITTSService",
         "",
         "tts_openai = OpenAITTSService(",
         "    api_key=os.environ[\"OPENAI_API_KEY\"],",
         "    settings=OpenAITTSService.Settings(voice=\"cedar\"),",
         ")",
         "",
         "pipeline = Pipeline([stt, user_agg, llm, tts, out])   # never changes"])

nb("nb3", "Switch to your laptop", "Notebook 3 · Services", "notebooks/3_services_listen_think_speak.ipynb",
   [("2", "SPEAK: text to voice with Cartesia"), ("3 · 4", "THINK: ask OpenAI, then speak the reply"),
    ("5", "LISTEN: a recording to words with AssemblyAI"), ("6", "All three: one voice turn on a real recording"),
    ("7", "Swap one service in one line")],
   ["Section", "What we do"],
   "This notebook needs three keys: OpenAI, AssemblyAI and Cartesia, in your .env file. If someone has no keys, they can follow along on the projector. In section 6, play the output and listen. In section 7 swap the voice and listen again. Remember the keys stay in .env and never in a slide or a screenshot.")

# ================================================================ 5 memory, tools, flows
divider("memory-div", 5, "Memory, tools and Flows", "The think stage needs more than a model.", "think",
        "A glowing green crystal.",
        "Notebook 4. A language model alone is not enough for a phone agent. It needs memory, tools, a way to cover the wait, and steps.")

video_slide("v-memory", P5, "The AI remembers nothing", "s2v09_llm_has_no_memory",
  "Animation: the AI forgets a name told one request earlier; a list of messages is sent again every turn and grows from two to four to six messages.",
  ["On its own, the model starts from a blank page.", "Memory is a list we keep and send again each turn.", "The list only grows: slower and costlier."],
  "Memory is the LLM context, sent again every turn.",
  "This surprises most people. Say your name is Sam, and on the next request the model has no idea. The memory is not inside the model. It is a list that we keep, and in Pipecat it is called the LLM context. Two messages, then four, then six, and the answer is Sam. The catch: a longer call means more to read, so replies get slower and cost more. Notebook 4, section 1.", "think")

video_slide("v-tools", P5, "Tools, and the filler", "s2v10_tool_calls_and_filler",
  "Animation: the AI asks to run order_status with 1042; our function looks in the database and returns the result; the bot says Let me check that for you while it waits.",
  ["The AI asks us to run a function.", "Our Python looks in our data. Pipecat adds the result.", "A filler covers the wait: Let me check that for you."],
  "The AI never looks anything up. It asks, we run, it answers.",
  "The model has never seen your data, so it cannot look up an order. The trick: it does not run anything itself. It says please run order status with 1042. Your own function runs, and the result goes back as a tool message. The problem is the wait: on the phone, silence means are you still there. The fix is the filler: the moment a tool is chosen, the on function calls started event fires and the bot says Let me check that for you. Notebook 4, sections 2 and 3.", "think")

video_slide("v-flows", P5, "Flows: a call in steps", "s2v11_flows",
  "Animation: one giant prompt with every tool confuses the AI; the call is split into greet, order help and goodbye nodes, each with its own tools; a function returns a result and the next node.",
  ["One giant prompt mixes things up.", "Nodes: each has its own task and its own tools.", "A function returns a result and the next node."],
  "Fewer choices at each step means fewer mistakes.",
  "Flows split the call into nodes. Each node has one task and only its own tools, so greeting cannot call the refund tool. A function returns two things: a result for the AI and the next node. The flow manager also keeps a state dictionary that survives node changes. The last node has a post action that ends the call. Then the very next slide shows what a real phone call taught us.", "think")

add("lesson", "", f'''{kicker("Lesson from our first real phone call", "think")}
<h2>Fewer steps, less silence</h2>
<table class="tbl big">
<tr><th>What went wrong</th><th>The fix</th></tr>
<tr><td>Three empty steps: greet, identify, help. Each change cost about 2 s of silence.</td><td class="k think">One working "help" node that greets, then answers with tools</td></tr>
<tr><td>The filler played on every internal call: "Let me check that for you" three times.</td><td class="k think">The filler only on lookup tools</td></tr>
<tr><td>The bot read out the whole catalogue.</td><td class="k think">A list_products tool that tells the AI to name three or four kinds</td></tr>
</table>''',
"This is the best engineering story in the project, and it came from a real call. The first design had greet, then identify, then help. Every node change is another trip to the language model, about two seconds of silence on the phone, and the steps were empty. Second, the filler played on internal calls like move to the next step, so the caller heard Let me check that for you three times in a row. Third, asked what do you sell, the bot read out the entire catalogue. Fixes: one help node, the filler only for lookups, and a list_products tool whose result tells the AI how to answer aloud.")

nb("nb4", "Switch to your laptop", "Notebook 4 · Memory, tools and Flows", "notebooks/4_memory_tools_and_flows.ipynb",
   [("1", "The LLMContext: memory grows each turn"), ("2", "A tool the AI can call"),
    ("3", "The filler: Let me check that"), ("4", "A Flow: a call in nodes")],
   ["Section", "What we do"],
   "Keys needed: OpenAI and Cartesia. Run section 2 and ask the AI about an order. Then run section 3 and listen to the filler appear while the tool works. In section 4 follow how the flow moves between nodes: print the node name after each turn.")

# ================================================================ 6 turn-taking
divider("turn-div", 6, "Turn-taking and interruptions", "On the phone there is no Enter key.", "interrupt",
        "A glowing speech bubble cutting across another speech bubble.",
        "Notebook 5. The hardest question in a voice agent: has the caller finished, or only paused for breath?")

dia_slide("turn-problem", P6, "A silence timer cannot decide", "turn_taking_problem",
          "Diagram: a caller's sentence with pauses after each item; a short timer cuts in at the first pause, a long timer waits but every reply is slow, Smart Turn waits only at the true end.",
          "Three questions: is someone speaking, have they finished, should the bot stop?",
          "Look at one real sentence: a turkey sandwich with Swiss cheese, lettuce, and mustard. There are pauses after Swiss cheese and after lettuce. A short timer cuts in at the first pause. A long timer is polite, but every reply has dead air. The problem is not how long the silence is, it is what kind of silence it is.")

video_slide("v-vad", P6, "VAD: is someone speaking?", "s2v12_vad",
  "Animation: a real sandwich order is cut into thirty-two millisecond slices; each slice gets a confidence from zero to one; above 0.7 someone is speaking; four states keep a cough from flipping it.",
  ["A score from 0 to 1 for every 32 ms slice.", "Above 0.7 means someone is speaking.", "Four states: quiet, starting, speaking, stopping."],
  "VAD knows sound from silence. It cannot tell a breath from the end.",
  "VAD stands for voice activity detection. Pipecat uses Silero VAD with a threshold of 0.7. The four states, each lasting at least 0.2 seconds, mean a cough cannot flip it. But look at the pauses after Swiss cheese and lettuce: the confidence dips there too. That is the limit of VAD, and why we need something smarter. Notebook 5, section 2, runs it on a real recording.", "listen")

video_slide("v-smart", P6, "Smart Turn: done, or pausing?", "s2v13_smart_turn",
  "Animation: Smart Turn scores each pause in the sandwich order; inside the order it says about one percent, and after about seven tenths of a second of quiet at the end it says finished.",
  ["A silence timer cannot tell a breath from the end.", "Smart Turn listens to how the voice ends.", "Mid-order pauses: about 1 percent. The end: finished."],
  "It runs on your own machine in about 50 ms, the default since Pipecat 1.12.",
  "A short timer talks over the caller. A long timer makes every reply slow. Smart Turn is a small model that listens to the tone, the rhythm and whether the sentence sounds complete. At the pauses inside the order it says about one percent. After about seven tenths of a second at the end it says finished. Nobody got cut off. Notebook 5, section 3.", "listen")

video_slide("v-barge", P6, "Barge-in: talking over the bot", "s2v14_barge_in",
  "Animation: the caller says wait while the bot reads an order update; an InterruptionFrame drops what was not said; min words three ignores mm-hm; the caller is muted during the greeting or a running tool.",
  ["A turn starts while the bot is speaking: a barge-in.", "min words 3 ignores mm-hm, a sentence still stops it.", "Mute the caller during the greeting or a tool."],
  "Test with headphones, or the bot will interrupt itself.",
  "A bot that keeps talking sounds like a recording. Pipecat sends an InterruptionFrame, everything unsaid is dropped. Any voice counts, and that is a problem because mm-hm only means I am listening. So we set a minimum word count. In our project it is two words. Two mute settings protect the greeting and a running tool, so an interruption cannot cancel a half-finished return. Last warning: use headphones. Notebook 5, sections 4 and 5.", "listen")

nb("nb5", "Switch to your laptop", "Notebook 5 · Turn-taking", "notebooks/5_turn_taking_and_interruptions.ipynb",
   [("1", "The three questions"), ("2", "VAD on a real recording"), ("3", "Smart Turn on the same recording"),
    ("4", "Turn strategies: how Pipecat decides"), ("5", "Tune interruptions: min words")],
   ["Section", "What we do"],
   "No keys needed: the recording is included. In section 3 find the number after the last word and compare it with the numbers after the pauses. In section 5 change the minimum words and see which of the caller's short words still stop the bot. This notebook is the one that explains most of the agent's behaviour on the phone.")

# ================================================================ 7 phone calls
divider("phone-div", 7, "Phone calls", "The pipeline does not care where the caller is.", "phone",
        "A glowing old telephone with a ribbon of light.",
        "Notebook 6. So far frames were fed in by hand. A real agent needs real ears and a real mouth: that is the transport.")

video_slide("v-transport", P7, "Transports: ears and mouth", "s2v15_transports",
  "Animation: one transport component sits at each end of the pipeline; input turns sound into frames, output plays audio frames at the right speed; browser, phone, app and laptop each use a different transport.",
  ["One component at each end: the transport.", "Input: sound into frames. Output: frames into sound.", "Browser, phone, app: swap the transport only."],
  "Output sits before the assistant aggregator, so only what was heard is remembered.",
  "The caller might use a browser tab, a phone line or a mobile app, and each speaks its own language. The pipeline should not care. So there is a transport at each end. A browser uses Small WebRTC, a phone uses a Twilio WebSocket with a serializer, an app can use Daily or LiveKit. One detail: the output sits before the assistant aggregator. If the caller interrupts, only the half they heard is remembered.", "s2s")

video_slide("v-call", P7, "What happens when someone dials", "s2v16_phone_call_path",
  "Animation: a call reaches Twilio; ngrok gives the laptop a public address; Twilio asks over HTTP, then opens a WebSocket; a serializer converts eight kilohertz audio to sixteen kilohertz and back.",
  ["Twilio gets the call. ngrok reaches your laptop.", "An HTTP question first, then one WebSocket for the call.", "A serializer converts 8 kHz to 16 kHz and back."],
  "Hang up and the WebSocket closes. The next caller gets a new pipeline.",
  "Follow one call. The caller dials a Twilio number. Your laptop has no public address, so ngrok gives it one and tunnels to port 7860. Step one is a quick HTTP question: a call came in, what do I do? The Pipecat runner answers with a WebSocket address. Step two: Twilio opens the WebSocket and audio flows both ways, twenty milliseconds at a time. When the caller hangs up the socket closes and the pipeline is cancelled.", "s2v")

dia_slide("phone-audio", P7, "Phone audio is different", "phone_audio",
          "Diagram: Twilio sends 8,000 one-byte samples a second, 160 bytes every 20 ms; the pipeline works at 16,000 samples, 640 bytes, and speaks at 24,000.",
          "Twilio: 8,000 per second, 160 bytes per 20 ms. The pipeline: 16,000 per second, 640 bytes.",
          "This is what the serializer fixes. A phone line is lower quality than a browser: eight thousand measurements a second with one byte each, so a twenty millisecond message is one hundred sixty bytes. The pipeline hears sixteen thousand and 640 bytes, and speaks at twenty-four thousand. The serializer converts both ways, so nothing else in the pipeline changes.")

add("need", "", f'''{kicker(P7)}
<h2>What you need for a real phone call</h2>
<div class="cards">
{card("phone", "Twilio", "A number and two keys", "A phone number, an Account SID and an Auth Token from your Twilio account.", "speak")}
{card("server", "ngrok", "A public address", "A static domain that tunnels to port 7860 on your laptop.", "listen")}
{card("notebook", "Your .env file", "The API keys", "OpenAI, Cartesia and Deepgram or AssemblyAI. Keys stay in .env, never on a slide.", "think")}
</div>''',
"For a real phone call you need three things. A Twilio account with a phone number, the account SID and the auth token. An ngrok account with a static domain, so the address does not change. And the same API keys as before in your .env file. Never paste a key on a slide or in a chat. Notebook 6 has the exact commands, and section 5 runs the agent on a real number.")

nb("nb6", "Switch to your laptop", "Notebook 6 · Transports and a complete agent", "notebooks/6_transports_and_a_complete_agent.ipynb",
   [("1", "What a transport is"), ("2", "Phone audio: what Twilio sends"),
    ("3", "The complete agent, block by block"), ("4 · 5", "Run it in the browser, then on a number")],
   ["Section", "What we do"],
   "Section 3 reads bots/simple_agent.py block by block. It is the same shape as the project agent we look at next, so it is the best reading exercise. Section 4 runs it in the browser at localhost 7860. Section 5 is the phone version and needs Twilio and ngrok.")

# ================================================================ 8 the Acme project
divider("acme-div", 8, "The Acme project", "Everything so far, in one real phone agent.", "think",
        "A glowing green crystal in dark space.",
        "Now we put it all together. The agent, a store database and a live dashboard, and then we call it.")

def node(t, sub="", c=""):
    s = f'<small>{sub}</small>' if sub else ""
    return f'<div class="nd {c}"><b>{t}</b>{s}</div>'
ARR = '<p class="ar">→</p>'
add("arch", "", f'''{kicker(P8, "think")}
<h2>How a call travels</h2>
<div class="arch">
<div class="row">{node("Caller", "a phone", "listen")}{ARR}{node("Twilio", "call to WebSocket")}{ARR}{node("ngrok", "public address")}{ARR}{node("Runner", "port 7860, one per call")}{ARR}{node("Pipeline", "ears, brain, mouth", "think")}</div>
<div class="row2">
<div class="grp"><p class="gl">Doing the work</p><div class="row">{node("Tools", "bots/acme_flow.py", "think")}{ARR}{node("SQLite", "store/acme.db")}</div></div>
<div class="grp"><p class="gl">Watching it</p><div class="row">{node("Events", "words, tools, latency", "speak")}{ARR}{node("Dashboard", "port 8091", "speak")}</div></div>
</div>
</div>''',
"Walk it left to right. The caller dials. Twilio turns the call into a WebSocket of audio. ngrok gives that WebSocket a public address that reaches your laptop. The Pipecat runner on port 7860 starts one pipeline per call. Inside the pipeline, the tools read the SQLite store database. Separately, every event, the words, the tool calls and the delay, is sent to the dashboard. The agent knows nothing about the dashboard page: it only sends events.")

add("files", "", f'''{kicker(P8, "think")}
<h2>The files, in the order we read them</h2>
<table class="tbl tight">
<tr><th>File</th><th>What it does</th></tr>
<tr><td class="k"><code>store/</code></td><td>the database and the query functions the tools use</td></tr>
<tr><td class="k"><code>bots/acme_flow.py</code></td><td>the tools and the conversation steps. No audio.</td></tr>
<tr><td class="k"><code>bots/acme_agent.py</code></td><td>the voice pipeline, turn-taking, the filler, the summary</td></tr>
<tr><td class="k"><code>bots/dashboard_events.py</code></td><td>sends live events. Fire and forget.</td></tr>
<tr><td class="k"><code>dashboard/</code></td><td>the live call dashboard: one server, one page</td></tr>
</table>''',
"The reading order is: database, then tools, then flow, then pipeline, then the phone path, then the dashboard. Each file starts with a docstring that says where it sits and how to run it, and has numbered blocks, so you can say now block four and everyone finds it. The tools never touch SQL: if we swapped SQLite for Postgres, only store/db.py would change.")

code_slide("code-tool", "think", P8 + " · Tools", "A tool: <code>order_status</code>", "bots/acme_flow.py",
  [("async def order_status(", 1), "\"\"\"Look up where an order is", ("order = db.get_order(order_number)", 2), "if not order:",
   ("return {\"error\": \"No order with that number.\",", 3), "fields = (", ("return result, None", 4)],
  ["The <b>docstring is the prompt</b> for this tool.", "One small query. No SQL in the tool.",
   "A bad number gets a helpful reason, not silence.", "<b>Result, next node.</b> None means stay put."],
  "", "",
  "The docstring and the type hints become the tool description the AI reads, so the docstring really is the prompt. The tool calls one function in db.py. If the order does not exist, it returns an error plus a what to say hint, so the bot sounds helpful and not stuck. The decorator @tracked above the function times every tool and sends it to the dashboard. Every tool returns a result and the next node, and None means stay where you are.")

code_slide("code-filler", "speak", P8 + " · Filler", "The filler, only for lookups", "bots/acme_agent.py",
  [("FILLERS = [", 1), ("@llm.event_handler(\"on_function_calls_started\")", 2),
   "async def on_function_calls_started(service, function_calls):",
   ("if any(call.function_name in acme_flow.LOOKUP_TOOLS", 3), ("filler = FILLERS[filler_turn % len(FILLERS)]", 4),
   "await tts.queue_frame(TTSSpeakFrame(filler))"],
  ["Short, natural phrases: a different one each time.", "Fires <b>once</b> when the AI picks its tools.",
   "Only real <b>lookups</b>: orders, stock, customers.", "Speak it now, while the tool runs."],
  "", "",
  "This is the fix from the real phone calls. The same Let me check that for you four times a minute sounded like a robot, so now it rotates short phrases like One moment, and it only plays for real lookups: an order, stock, a customer. A person would not say it before reciting the return policy or confirming a return. The event fires once per batch of tool calls. queue frame sends a TTSSpeakFrame straight to the speaking stage. On screen the trailing comment of the first line is left out to fit.", bare=True)

code_slide("code-pipe", "", P8 + " · Pipeline", "The whole agent in one list", "bots/acme_agent.py",
  ["pipeline = Pipeline(", ("transport.input(),", 1), "stt,", "user_aggregator,", ("llm,", 2), "tts,",
   "transport.output(),", ("assistant_aggregator,", 3), "]", ")"],
  ["The caller's voice comes in.", "Listen, then <b>think</b>, then speak.",
   "After the output, so it remembers only what was <b>heard</b>."],
  "", "",
  "This is the line everything leads to. Top to bottom: transport in, speech to text, user aggregator, LLM, text to speech, transport out, assistant aggregator. It is the same pipeline as the diagram at the start of the session. The only important detail is the last item: because it sits after the output, memory records what the bot actually said. If the caller interrupts mid-sentence, the unspoken half never enters the conversation. On screen the trailing comments of the file are left out to fit; the file has them.", bare=True)

add("dashboard", "", f'''{kicker(P8 + " · Dashboard", "speak")}
<h2>The live call dashboard</h2>
<img class="shot" src="{img("dashboard")}" alt="Screenshot of the live call dashboard with EXAMPLE data showing the current call, flow step, conversation, tool cards, latency number and the database panel.">
<p class="small" style="margin-top:20px">A screenshot with <b>example data</b>. Your own calls fill it live: <code>uv run dashboard/server.py</code> → <code>localhost:8091</code></p>''',
"This screenshot uses example data, not a real caller. On the day your calls fill it live. It is the same idea as the studio from before: you see every step of the call as it happens. Conversation, tool cards with arguments and results, the big latency number, and the database panel. The agent only sends events; the page decides how to show them.")

add("call-us", "bleed statement", f'''<img class="bg" src="{img("phone")}" alt="A glowing old telephone with a ribbon of light.">
<div class="txt" style="width:1100px">
<p class="kicker">Live demo</p>
<h2>Call us now</h2>
<p class="callnum">{PHONE}</p>
<p class="lede">Ask about an order, a product or a return. Watch the dashboard while you talk.</p>
</div>''',
"This is the class number. Put it on the projector and ask everyone to call at once, or one at a time if the line is busy. Only one call at a time is shown on the dashboard, so take turns. Tell people what to try: ask what we sell, ask about an order, interrupt the bot.")

add("demo", "", f'''{kicker(P8 + " · Demo script", "speak")}
<h2>What we try, in order</h2>
<table class="tbl tight big">
<tr><th>Say</th><th>Expect</th></tr>
<tr><td class="k">"What can I buy?"</td><td>the filler, then three or four kinds of product</td></tr>
<tr><td class="k">"Where is order 1042?"</td><td>shipped, arriving Friday</td></tr>
<tr><td class="k">"X200 headphones in white?"</td><td>sold out; offers the black one</td></tr>
<tr><td class="k">talk over the bot</td><td>it stops; the interruption counter goes up</td></tr>
<tr><td class="k">"Return my speaker, order 1050"</td><td>the policy, a yes from you, a new return</td></tr>
<tr><td class="k">"Return something from 1047"</td><td>refused, with the reason and an alternative</td></tr>
<tr><td class="k">"Can I talk to a person?"</td><td>the call is transferred to a human</td></tr>
</table>''',
"Run these in order. Before class: seed the database, start the dashboard, start ngrok and the agent. The first one shows the filler and the list_products tool. The order lookup shows a tool card with its arguments and result. The X200 white is sold out, so the bot should offer black. Interrupt on purpose and watch the counter. Return for order 1050 is allowed and asks for your yes before creating it. The return for 1047 is refused. Last, the transfer. In the browser test the bot explains it cannot transfer and carries on.")

add("watch", "", f'''{kicker(P8 + " · Dashboard", "speak")}
<h2>What to watch while we call</h2>
<div class="choose">
<div class="pick" style="--lc:var(--lime)"><h3>The step pill</h3><p>Starts at <b>help</b>, then moves to <b>wrap up</b> or <b>transfer</b>.</p></div>
<div class="pick" style="--lc:var(--blue)"><h3>Tool cards</h3><p>Name, arguments, result and how many milliseconds it took.</p></div>
<div class="pick" style="--lc:var(--red)"><h3>The delay number</h3><p>Green under 1.5 s, amber under 3 s, red above. What makes it grow?</p></div>
<div class="pick" style="--lc:var(--orange)"><h3>Interruptions and the database</h3><p>A counter that goes up, and a <b>new return row</b> that flashes green.</p></div>
</div>''',
"Four things to point at. The step pill shows which node of the flow we are in. Tool cards show every function the AI called. The big delay number is the time from the caller stopping to the bot speaking: ask the class what makes it grow. The answers are the end-of-turn wait, the language model round trips and the voice starting up. Last, the interruption counter and the database panel.")

# ================================================================ 9 compare
add("compare", "", f'''{kicker(P9, "s2s")}
<h2>The same agent, three ways</h2>
<table class="tbl tight cmp big">
<tr><th></th><th class="think">Pipecat</th><th class="listen">LiveKit Agents</th><th class="speak">Vapi</th></tr>
<tr><td class="k">What it is</td><td>open-source Python framework</td><td>open-source framework and cloud</td><td>hosted platform</td></tr>
<tr><td class="k">Code</td><td>a pipeline you can see: <code>stt → llm → tts</code></td><td>an <code>AgentSession</code> runs the pipeline for you</td><td>none: a dashboard</td></tr>
<tr><td class="k">Phone calls</td><td>Twilio streams over a WebSocket</td><td>native SIP; buy numbers directly</td><td>built in</td></tr>
<tr><td class="k">Best for</td><td>learning, flexibility, any provider</td><td>phone at scale, many people, video</td><td>launching fast</td></tr>
</table>''',
"We build with Pipecat, because you can see every part. LiveKit Agents hides the pipeline inside an AgentSession and is strong when you need phone at scale or video and many people in one room. Vapi has no code at all: you pick the parts in a dashboard and pay per minute. The rule of thumb: Pipecat to learn and to own it, LiveKit when scale and video matter, Vapi when you need to launch this week.")

# ================================================================ 10 recap
RC = [("s2v02_frames_and_kinds", "1 · Frames", "small labelled pieces: system, data, control"),
      ("s2v04_pipeline_worker_runner", "2 · Pipelines", "a plan, a worker per call, one runner"),
      ("s2v07_what_is_a_service", "3 · Services", "frames in, frames out: swap one line"),
      ("s2v10_tool_calls_and_filler", "4 · Memory and tools", "a list we resend; the AI asks, we run"),
      ("s2v13_smart_turn", "5 · Turn-taking", "VAD hears; Smart Turn decides; barge-in stops"),
      ("s2v16_phone_call_path", "6 · Phone calls", "transport, Twilio, ngrok, a serializer")]
add("recap", "", f'''{kicker("Recap")}
<h2>What you can now explain</h2>
<div class="thumbs">
{"".join(f'<div class="th"><img src="{post(v)}" alt=""><div class="in"><h3>{t}</h3><p class="small">{d}</p></div></div>' for v, t, d in RC)}
</div>''',
"Ask students to explain one card each in their own words with the slide hidden. If someone gets stuck, play that video again. One line per notebook: frames, pipelines, services, memory and tools, turn-taking, phone calls. Together they are the agent we just called.")

split("next", "Next", "Keep going", '''<div style="display:flex;flex-direction:column;gap:26px;margin-top:40px">
<div><h3 class="listen">Run it yourself</h3><p class="body">Notebooks 1 to 6, then <code>bots/acme_agent.py</code> in your browser.</p></div>
<div><h3 class="think">Change one tool</h3><p class="body">Add a product or a store topic, and see if the agent uses it.</p></div>
<div><h3 class="speak">Call it again</h3><p class="body">Watch the dashboard. Which number is the delay, and what makes it grow?</p></div>
</div>''', "next", "A glowing path of light leading to a distant doorway.",
"Close with homework. Run the notebooks you did not finish. Run the agent in the browser. Then change one small thing, like a new product in the seed file, and see whether the agent uses it. Then call it again and look at the delay number on the dashboard. Questions now.", "speak")

# ================================================================ write
def resolve(text, mode):
    if mode == "publish":
        B = json.loads((HERE / "blobs.json").read_text())
        def pick(m):
            kind, name = m.group(1), m.group(2)
            return B[{"img": "img", "vid": "vid", "post": "post", "dia": "dia"}[kind]][name]
        return re.sub(r"@(img|vid|post|dia)/([A-Za-z0-9_]+)", pick, text)
    def local(m):
        kind, n = m.group(1), m.group(2)
        if kind == "img":
            p = S1 / "assets/images" / f"{n}.png"
            return f"file://{p if p.exists() else PREVIEW / 'placeholder.png'}"
        if kind == "post": return f"file://{S2}/assets/videos/posters/{n}.png"
        if kind == "vid":  return f"file://{S2}/assets/videos/{n}.mp4"
        return f"file://{S2}/assets/diagrams/{n}.svg"
    return re.sub(r"@(img|vid|post|dia)/([A-Za-z0-9_]+)", local, text)

def build(mode):
    out = []
    for n, (id, cls, inner, notes) in enumerate(S, 1):
        foot = "" if id == "cover" else f'<div class="foot"><p>{BRAND}</p><p>{n:02d}</p></div>'
        c = f' class="{cls}"' if cls else ""
        out.append((id, resolve(f'<section id="{id}"{c}>\n{inner}\n{foot}\n<aside>{html.escape(notes, quote=False)}</aside>\n</section>\n', mode)))
    return out

# ---- the stylesheet: Session 1's deck.css, every size raised to 24px or more, plus the Session 2 additions
EXTRA = """
/* ---------- Session 2 additions ---------- */
.kicker{letter-spacing:.1em}
code{font-size:max(24px,.86em)}
.foot{font-size:24px}
.mk{width:38px;height:38px;flex:0 0 38px;font-size:24px}
.callout .mk{width:42px;height:42px;flex:0 0 42px;font-size:24px}
.step .n{font-size:24px}
.tbl th{font-size:24px;letter-spacing:.08em}
/* code slides: bigger type, so the box is wider and the callouts narrower */
.codewrap{gap:36px}
.codebox{flex:0 0 1130px;font-size:24px;line-height:1.55;padding:20px 0}
.codebox .ln{align-items:flex-start;padding:0 18px 0 14px}
.codebox .no{flex:0 0 52px;margin-right:18px}
.codebox .tx{white-space:pre-wrap;overflow-wrap:anywhere;flex:1;min-width:0}
.codebox .gap{padding-left:84px;font-size:24px}
.codebox .mk{margin-left:10px;align-self:center}
.callouts{flex:1;min-width:0;gap:20px}
.callout p{font-size:26px;line-height:1.35}
.runit p{font-size:26px}
.file{font-size:24px}
/* diagrams on a light card */
.dcard{background:#fff;border-radius:22px;margin-top:26px;height:600px;padding:20px 30px;display:flex;align-items:center;justify-content:center;
  box-shadow:0 30px 80px rgba(0,0,0,.5);animation:rise .6s ease-out both}
.dcard img{width:100%;height:100%;object-fit:contain;display:block}
.dcap{font-size:30px;line-height:1.35;font-weight:500;color:var(--ink);margin:22px 0 0}
.shot{height:620px}
/* the call path */
.arch{display:flex;flex-direction:column;gap:46px;margin-top:50px;animation:rise .6s ease-out both}
.arch .row{display:flex;align-items:center;gap:10px}
.arch .row2{display:flex;gap:60px}
.arch .grp{flex:1;display:flex;flex-direction:column;gap:14px}
.arch .gl{font-size:24px;font-weight:600;letter-spacing:.1em;text-transform:uppercase;color:var(--muted);margin:0}
.nd{flex:1;min-width:0;background:var(--card);border:1px solid var(--line);border-top:4px solid #5A5A68;border-radius:16px;
  padding:22px 18px;text-align:center;display:flex;flex-direction:column;gap:6px;min-height:150px;justify-content:center}
.nd b{font-size:32px;font-weight:600}
.nd small{font-size:24px;line-height:1.3;color:var(--muted)}
.nd.listen{border-top-color:var(--blue)} .nd.think{border-top-color:var(--lime)} .nd.speak{border-top-color:var(--orange)}
.arch .ar{font-size:44px;color:#4A4A55;margin:0;flex:0 0 auto}
/* the call-us statement */
.callnum{font-size:112px;font-weight:700;letter-spacing:-.03em;line-height:1;color:var(--orange);margin:0}
.tbl.big td{font-size:32px;padding:30px 30px 30px 0}
.cmp td,.cmp th{padding-right:22px}
.cmp td.k{white-space:nowrap}
.tbl.tight th{padding-bottom:12px}
.tbl.tight td{font-size:26px}
.tbl.tight td.k{font-size:26px;white-space:normal}
.split .txt .tbl.tight td.k{white-space:normal}
.tbl.tight.big td,.tbl.tight.big td.k{font-size:32px;padding:24px 28px 24px 0}
.tbl.cmp.big td,.tbl.cmp.big td.k{font-size:30px}
.thumbs .small{font-size:24px}
.cards.four .card .body{font-size:24px}
"""

def css():
    base = (S1 / "scripts/deck/project/deck.css").read_text()
    base = re.sub(r"font-size:(\d+)px", lambda m: f"font-size:{max(24, int(m.group(1)))}px", base)
    base = base.replace("code{font-family:var(--mono);font-size:.86em;", "code{font-family:var(--mono);font-size:.86em;")
    return base + EXTRA

def deck_json(slides):
    ids = [i for i, _ in slides]
    sections = {
        "s0": ("Welcome: today, what we build, how we learn", "cover"),
        "s1": ("Why frames and pipelines", "why-div"),
        "s2": ("Frames and processors (Notebook 1)", "frames-div"),
        "s3": ("Pipelines, workers, interruptions (Notebook 2)", "workers-div"),
        "s4": ("Services: listen, think, speak (Notebook 3)", "services-div"),
        "s5": ("Memory, tools and Flows (Notebook 4)", "memory-div"),
        "s6": ("Turn-taking and interruptions (Notebook 5)", "turn-div"),
        "s7": ("Phone calls (Notebook 6)", "phone-div"),
        "s8": ("The Acme project, dashboard and live call", "acme-div"),
        "s9": ("One agent, three ways", "compare"),
        "s10": ("Recap and next steps", "recap"),
    }
    faces = json.loads((S1 / "scripts/deck/project/deck.json").read_text())["faces"]
    return {"v": 5, "createdOnFiles": {"v": 1, "at": "2026-12-13T10:59:16Z"}, "lists": "css",
            "format": {"v": 1, "shared": ["project/deck.css"]}, "title": "Voice Agents Cohort · Session 2",
            "order": ids, "sections": {k: {"description": d, "start": s} for k, (d, s) in sections.items()},
            "faces": faces, "designSystems": []}

if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "publish"
    slides = build(mode)
    if mode == "publish":
        (DECK / "slides").mkdir(parents=True, exist_ok=True)
        for old in (DECK / "slides").glob("*.html"):
            old.unlink()
        for id, h in slides:
            (DECK / "slides" / f"{id}.html").write_text(h)
        (DECK / "deck.css").write_text(css())
        (DECK / "deck.json").write_text(json.dumps(deck_json(slides), indent=1, ensure_ascii=False))
    else:
        PREVIEW.mkdir(parents=True, exist_ok=True)
        from PIL import Image
        Image.new("RGB", (1680, 640), (30, 34, 44)).save(PREVIEW / "placeholder.png")
        fonts = '<link href="https://fonts.googleapis.com/css2?family=Poppins:wght@300;400;500;600;700&family=JetBrains+Mono:wght@400;600&display=swap" rel="stylesheet">'
        for id, h in slides:
            h = h.replace("<section", '<section style="position:relative;width:1920px;height:1080px;box-sizing:border-box"', 1)
            (PREVIEW / f"{id}.html").write_text(
                f"<!doctype html><html><head><meta charset=utf-8>{fonts}<style>body{{margin:0;background:#000}} aside{{display:none}} *{{animation:none!important}} {css()}</style></head><body>{h}</body></html>")
    print(len(slides), "slides", mode)
