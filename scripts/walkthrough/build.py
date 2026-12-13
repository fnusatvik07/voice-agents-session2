#!/usr/bin/env python3
"""Build scripts/walkthrough/call_journey.html: the "Call Journey" teaching page.

Every code snippet and every line number on the page is EXTRACTED from the real files
at build time (found by marker, never hard-coded), so the page stays right when the
files change.   Run:  python3 scripts/walkthrough/build.py
The output has no <html>/<head>/<body>: it is a page fragment for publishing.
"""
import html
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import svg_parts as SP  # noqa: E402
import cost_tab as CT  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).with_name("call_journey.html")
RUN = ".venv/lib/python3.13/site-packages/pipecat/runner/run.py"
UTL = ".venv/lib/python3.13/site-packages/pipecat/runner/utils.py"
AGENT, FLOW, DB, EVT = "bots/acme_agent.py", "bots/acme_flow.py", "store/db.py", "bots/dashboard_events.py"

_cache: dict[str, list[str]] = {}
TABLE: list[tuple] = []  # (snippet id, file, lines, first code line) for the verification report


def src(rel):
    if rel not in _cache:
        _cache[rel] = (ROOT / rel).read_text().split("\n")
    return _cache[rel]


def find(rel, pat, after=None, nth=0):
    """0-based index of the nth line matching pat, searching from the line matching `after`."""
    lines, start = src(rel), 0
    if after:
        start = next(i for i, t in enumerate(lines) if re.search(after, t))
    hits = [i for i in range(start, len(lines)) if re.search(pat, lines[i])]
    if len(hits) <= nth:
        sys.exit(f"MARKER NOT FOUND in {rel}: {pat!r}")
    return hits[nth]


def L(rel, pat, after=None, nth=0):
    return find(rel, pat, after, nth) + 1


def seg(rel, pat, count=1, before=0, after=None, nth=0):
    i = find(rel, pat, after, nth) - before
    return rel, [(i + k + 1, src(rel)[i + k]) for k in range(count)]


# ------------------------------------------------------------------ highlighting
PY_KW = set("async await def class return if else elif for in not and or is None True False import from as with try "
            "except raise lambda pass while yield global".split())
TOK = re.compile(r'(?P<c>#.*)|(?P<s>[fbr]?(?:"""[^\n]*?(?:"""|$)|"[^"\n]*"|\'[^\'\n]*\'))|(?P<d>@\w+)|(?P<n>\b\d+(?:\.\d+)?\b)|(?P<w>[A-Za-z_]\w*)')


def hl_py(text):
    out, pos, prev = [], 0, ""
    for m in TOK.finditer(text):
        out.append(html.escape(text[pos:m.start()]))
        raw, kind = m.group(0), m.lastgroup
        esc = html.escape(raw)
        if kind in ("c", "s", "d", "n"):
            out.append(f'<span class="t{kind}">{esc}</span>')
            prev = ""
        else:
            if raw in PY_KW:
                out.append(f'<span class="tk">{esc}</span>')
            elif prev in ("def", "class"):
                out.append(f'<span class="tf">{esc}</span>')
            else:
                out.append(esc)
            prev = raw
        pos = m.end()
    out.append(html.escape(text[pos:]))
    return "".join(out)


def hl_xml(text):
    out = []
    for p in re.split(r"(<[^>]*>)", text):
        if p.startswith("<"):
            t = re.sub(r'(&quot;.*?&quot;)', r'<span class="ts">\1</span>', html.escape(p))
            out.append(f'<span class="tk">{t}</span>')
        else:
            out.append(html.escape(p))
    return "".join(out)


def snippet(sid, *segs, block="", who="ours", lang="py", mark=None, note=None):
    """Render a code figure from segments [(file, [(lineno, text)...])...]. Same file only."""
    rel = segs[0][0]
    rows, last = [], None
    for _, ls in segs:
        for no, text in ls:
            if last is not None and no != last + 1:
                rows.append((None, "…"))
            rows.append((no, text))
            last = no
    if lang == "xml":  # the first line sits deeper in the file than the rest: flatten it
        rows[0] = (rows[0][0], rows[0][1].lstrip())
    real = [t for n, t in rows if n]
    indent = min((len(t) - len(t.lstrip()) for t in real if t.strip()), default=0)
    nums = [n for n, _ in rows if n]
    span = f"lines {nums[0]}–{nums[-1]}" if nums[0] != nums[-1] else f"line {nums[0]}"
    label = " · ".join(x for x in (rel.replace(".venv/lib/python3.13/site-packages/", ""), f"block {block}" if block else "", span) if x)
    body = []
    for n, t in rows:
        if n is None:
            body.append('<span class="l gap"><i></i><b>…</b></span>')
            continue
        t = t[indent:]
        h = hl_xml(t) if lang == "xml" else hl_py(t)
        cls = "l hot" if mark and re.search(mark, t.strip()) else "l"
        body.append(f'<span class="{cls}"><i>{n}</i><b>{h or " "}</b></span>')
    TABLE.append((sid, rel, f"{nums[0]}-{nums[-1]}", real[0].strip()[:60]))
    badge = '<span class="who ours">our code</span>' if who == "ours" else '<span class="who pc">Pipecat\'s code</span>'
    cap = f'<figcaption><span class="path">{html.escape(label)}</span>{badge}</figcaption>'
    nt = f'<p class="cnote">{note}</p>' if note else ""
    return f'<figure class="code">{cap}<pre><code>{"".join(body)}</code></pre>{nt}</figure>'


# ------------------------------------------------------------------ snippets (all extracted)
def S():
    s = {}
    s["start"] = snippet("start", seg(AGENT, r"^if __name__", 4),
                         block="main", note="Only main() runs now. Nothing is built yet.")
    s["xml"] = snippet("xml", seg(RUN, r'"twilio": f"""<\?xml', 6), who="pc", lang="xml",
                       note="The XML Twilio receives. {args.proxy} is our ngrok host.")
    s["route"] = snippet("route", seg(RUN, r'@app\.post\("/"\)', 2, after=r'"twilio": f"""<\?xml'),
                         seg(RUN, r"xml_content = XML_TEMPLATES", 2), who="pc")
    s["ws"] = snippet("ws", seg(RUN, r"await websocket\.accept\(\)", after=r"async def _handle_telephony_ws"),
                      seg(RUN, r"await _run_telephony_bot\(websocket, args\)", after=r"async def _handle_telephony_ws"),
                      seg(RUN, r'@app\.websocket\("/ws"\)', 3, after=r"async def _handle_telephony_ws"), who="pc")
    s["callbot"] = snippet("callbot", seg(RUN, r"async def _run_telephony_bot"),
                           seg(RUN, r"await bot_module\.bot\(runner_args\)", after=r"async def _run_telephony_bot"), who="pc",
                           note="Pipecat calls OUR bot(), once, for this call.")
    s["bot"] = snippet("bot", seg(AGENT, r'"twilio": lambda'), seg(AGENT, r"^async def bot\(", 4), block="5",
                       note="Four lines. This is the whole door between Pipecat and our agent.")
    s["ser"] = snippet("ser", seg(UTL, r"from pipecat\.serializers\.twilio import", before=1),
                       seg(UTL, r"params\.serializer = TwilioFrameSerializer\(", 3), who="pc",
                       note="The serializer converts Twilio's phone audio to frames and back (Notebook 6).")
    s["pipe"] = snippet("pipe", seg(AGENT, r"# 4e\.", 12), block="4e", mark=r"^(transport|stt|llm|tts|user_agg|assistant_agg)")
    s["in"] = snippet("in", seg(AGENT, r"^\s+transport\.input\(\),"), block="4e")
    s["out"] = snippet("out", seg(AGENT, r"^\s+transport\.output\(\),"), block="4e")
    s["vad"] = snippet("vad", seg(AGENT, r"vad_analyzer=SileroVADAnalyzer", 2, before=1), block="4d")
    s["stt"] = snippet("stt", seg(AGENT, r"^def make_stt"), seg(AGENT, r"return DeepgramSTTService"), block="2")
    s["smart"] = snippet("smart", seg(AGENT, r"# 4d\.", 2), seg(AGENT, r"context = LLMContext\(\)"), block="4d")
    s["g_user"] = snippet("g_user", seg(AGENT, r"# 4g\.", 1), seg(AGENT, r'@user_aggregator\.event_handler', 5), block="4g")
    s["g_asst"] = snippet("g_asst", seg(AGENT, r'@assistant_aggregator\.event_handler', 5), block="4g")
    s["latency"] = snippet("latency", seg(AGENT, r"# 4f\.", 6), block="4f")
    s["tool_def"] = snippet("tool_def", seg(FLOW, r"async def order_status", 2, before=1),
                            seg(FLOW, r"Args:", 2, after=r"async def order_status"), block="3",
                            note="The LLM reads this docstring to decide when to call the tool.")
    s["order"] = snippet("order", seg(FLOW, r"async def order_status", 2, before=1), seg(FLOW, r"order = db\.get_order"),
                         seg(FLOW, r"result = \{field: order\[field\]", after=r"async def order_status"),
                         seg(FLOW, r"return result, None", after=r"async def order_status"), block="3", mark=r"db\.get_order")
    s["getorder"] = snippet("getorder", seg(DB, r"^def get_order", 12), block="3", mark=r"SELECT|WHERE")
    s["filler"] = snippet("filler", seg(AGENT, r"# 4c\.", 6), block="4c", mark=r"TTSSpeakFrame")
    s["orders_rule"] = snippet("orders_rule", seg(FLOW, r"- Orders: call order_status", 2), block="help text")
    s["tts"] = snippet("tts", seg(AGENT, r"tts = CartesiaTTSService\(", 4), block="4b")
    s["connected"] = snippet("connected", seg(AGENT, r"# 4i\.", 11), block="4i", mark=r"db\.start_call|publish|flow\.initialize")
    s["first"] = snippet("first", seg(FLOW, r"^def help_node", 2), seg(FLOW, r"role_message=ROLE"),
                         seg(FLOW, r"functions=\[list_products", 2), seg(FLOW, r"^def first_node", 3), block="7",
                         mark=r"first_turn=True")
    s["strategy"] = snippet("strategy", seg(AGENT, r"# 4d\.", 2), seg(AGENT, r"user_turn_strategies=UserTurnStrategies"),
                            seg(AGENT, r"user_mute_strategies="), block="4d", mark=r"min_words=")
    s["observer"] = snippet("observer", seg(EVT, r"isinstance\(frame, InterruptionFrame\)", 3), block="3",
                            note="This only REPORTS the interruption to the dashboard. It does not cause it.")
    s["disc"] = snippet("disc", seg(AGENT, r"# 4j\.", 12), block="4j", mark=r"summary_and_outcome|finish_call|publish|runner\.cancel")
    s["finish"] = snippet("finish", seg(DB, r"^def finish_call", 5), block="8")
    return s


# ------------------------------------------------------------------ small html helpers
NB = {
    1: ("Frames and processors", "1_frames_and_processors.ipynb"),
    2: ("Pipelines and workers", "2_pipelines_and_workers.ipynb"),
    3: ("Services: listen, think, speak", "3_services_listen_think_speak.ipynb"),
    4: ("Memory, tools and flows", "4_memory_tools_and_flows.ipynb"),
    5: ("Turn-taking and interruptions", "5_turn_taking_and_interruptions.ipynb"),
    6: ("Transports and a complete agent", "6_transports_and_a_complete_agent.ipynb"),
}


def nbchip(n, sec=""):
    t, f = NB[n]
    sec = f" · {sec}" if sec else ""
    return f'<span class="nbchip" title="notebooks/{f}"><b>Notebook {n}</b>{html.escape(sec)} <em>{html.escape(t)}</em></span>'


def chip(name, kind):
    return f'<span class="chip {kind}">{name}</span>'


def say(text):
    return f'<div class="say"><span class="lbl">What&#39;s happening</span><p>{text}</p></div>'


def head(kicker, title, nbs):
    return (f'<header class="ph"><div><p class="kick">{kicker}</p><h2>{title}</h2></div>'
            f'<div class="ph-r"><div class="nbs">{nbs}</div><button class="replay" type="button" data-replay>Replay</button></div></header>')


def panel(pid, inner):
    return f'<section class="panel" id="p-{pid}" data-name="{pid}" hidden>{inner}</section>'


STAGES = [("in", "transport.input()", "voice in", "x"), ("stt", "stt", "LISTEN", "listen"),
          ("uagg", "user_aggregator", "turn + memory", "x"), ("llm", "llm", "THINK", "think"),
          ("tts", "tts", "SPEAK", "speak"), ("out", "transport.output()", "voice out", "x"),
          ("aagg", "assistant_aggregator", "remembers", "x")]


def pipe(big=False, ident=""):
    cells = ['<div class="cloudlab">AI services (cloud)</div>']
    for sid, name, sub in (("stt", "Deepgram", "speech to text"), ("llm", "OpenAI", "language model"), ("tts", "Cartesia", "text to speech")):
        cells.append(f'<div class="cloud c-{sid}" style="--i:{len(cells) + 6}"><b>{name}</b><small>{sub}</small></div><div class="cx c-{sid}"></div>')
    for i, (sid, name, role, kind) in enumerate(STAGES):
        nxt = " nx" if i < 6 else ""
        cells.append(f'<div class="st k-{kind}{nxt}" data-s="{sid}" style="--i:{i}">{SP.icon_svg(sid)}'
                     f'<code>{name}</code><small>{role}</small></div>')
    lines = ""
    if big:
        lines = ('<ol class="tls"><li class="tl" style="--t:0">order_status("1042")</li>'
                 '<li class="tl" style="--t:1">db.get_order(…)</li>'
                 '<li class="tl" style="--t:2">SELECT … orders</li>'
                 '<li class="tl res" style="--t:3">→ shipped · Friday</li></ol>')
    cells.append(f'<div class="st tool k-our nx" data-s="tool" style="--i:8"><code>Tools</code><small>acme_flow.py</small>{lines}</div>')
    cells.append('<div class="st db k-our" data-s="db" style="--i:9"><code>SQLite</code><small>store/acme.db</small></div>')
    if big:
        cells.append('<div class="bubble" id="bubble"><span class="who2">bot says</span><p id="bubtext"></p>'
                     '<span class="bars" aria-hidden="true"><i></i><i></i><i></i><i></i></span></div>'
                     '<div class="fly" id="fly" aria-hidden="true"></div>')
    idattr = f' id="{ident}"' if ident else ""
    return f'<div class="pipe{" big" if big else ""}"{idattr}>{"".join(cells)}</div>'


def cn(i):
    return f'<span class="cn rv" style="--i:{i}"><i class="dot" style="--i:{i}"></i></span>'


def node(i, title, sub, kind):
    return f'<div class="nd {kind} rv" style="--i:{i}"><b>{title}</b><small>{sub}</small></div>'


# ------------------------------------------------------------------ the panels
def build_panels(s):
    P = []
    # --- 0 overview
    chain1 = (node(0, "Caller", "dials the phone number", "out") + cn(1) + node(2, "Twilio", "phone company", "out") + cn(3) +
              node(4, "ngrok", "public address to our laptop", "out"))
    chain2 = (node(6, "Front door", "Pipecat runner · port 7860", "door") + cn(7) + node(8, "bot()", "our function", "ours") + cn(9) +
              node(10, "Pipeline", "listen → think → speak", "ours") + cn(11) + node(12, "Tools", "bots/acme_flow.py", "ours") + cn(13) +
              node(14, "SQLite", "store/acme.db", "ours"))
    side = ('<div class="side"><span class="sl rv" style="--i:15">events: words, tools, latency, summary</span>'
            '<span class="dash-line rv" style="--i:15"><i></i></span>'
            '<div class="nd ours rv" style="--i:16"><b>Dashboard</b><small>live page · port 8091</small></div></div>')
    files = ('<div class="files">'
             '<div class="fc ours rv" style="--i:17"><b>bots/acme_agent.py</b><span>the voice pipeline for one call</span></div>'
             '<div class="fc ours rv" style="--i:18"><b>bots/acme_flow.py</b><span>the conversation plan and the tools</span></div>'
             '<div class="fc ours rv" style="--i:19"><b>store/db.py</b><span>the SQLite questions: orders, stock, calls</span></div>'
             '<div class="fc door rv" style="--i:20"><b>Pipecat runner</b><span>the front door: answers Twilio, hands us the call</span></div></div>')
    P.append(panel("overview", head("Start here", "One phone call, from the caller's ear to our database", nbchip(6, "§3")) +
        say("We wrote the agent. Pipecat gives us the front door. A phone call passes through several pieces before the AI ever hears a word: the phone network, the internet, the Pipecat runner, then our agent, which talks to AI services in the cloud. Blue is our code, amber is Pipecat's, purple is outside services. Use the tabs above to follow one call from ringing to hanging up.") +
        '<div class="card svwrap ov-svg">' + SP.overview() + '</div>' +
        '<div class="card ov-html"><div class="chain row-a">' + chain1 + '</div><div class="laptop"><span class="ltag">Our laptop</span><div class="chain row-b">' + chain2 + '</div>' + side + '</div></div>' +
        f'<div class="card pad"><h3 class="h3">Four files. Three are ours.</h3>{files}</div>' +
        '<a class="teaser" href="#cost"><b>What does one call cost?</b><span>About 3 cents a minute</span><i aria-hidden="true">→</i></a>'))
    # --- 1 start
    P.append(panel("start", head("Moment 1 of 9", "We start the program. The door opens. Nobody is inside.", nbchip(6, "§5 run it on a phone")) +
        say("You start the program with one command. Only main() runs: Pipecat's web server begins listening on port 7860 and waits. No agent exists yet. The door is open, but nobody is inside.") +
        '<div class="card pad"><div class="cmd rv" style="--i:0"><span class="prompt">$</span> uv run bots/acme_agent.py -t twilio -x <em>your-ngrok-host</em></div>'
        '<div class="room"><div class="doorbox rv" style="--i:1"><b>:7860</b><small>web server is listening</small><span class="lamp"></span></div>'
        '<div class="empty rv" style="--i:3"><b>Inside</b><small>no transport, no pipeline, no LLM, no database row</small></div></div>'
        '<p class="tiny">-t twilio: the call arrives from a phone.  -x: the public address that ngrok gave us.</p></div>' +
        '<div class="two">' + s["start"] + '</div>'))

    # --- 2 ring
    P.append(panel("ring", head("Moment 2 of 9", "The phone rings. Twilio asks: what now?", nbchip(6, "§2 phone audio")) +
        say("When someone dials the number, Twilio doesn't know anything about AI. It asks our server what to do with the call by sending a web request, POST /. The server replies with a small XML note that says: stream this call's audio to this address. That reply is written by Pipecat, not by our code.") +
        '<div class="card svwrap">' + SP.seq_ring() + ''
        '</div><div class="flag pc"><b>Not our code.</b> This is Pipecat\'s runner. We never wrote the part that answers Twilio.</div>' +
        '<div class="two">' + s["xml"] + s["route"] + '</div>'))

    # --- 3 connect
    P.append(panel("connect", head("Moment 3 of 9", "The audio connects. Every call gets its own brand-new agent.", nbchip(6, "§1 transport")) +
        say("Twilio reads the XML and opens a live two-way line, a WebSocket, to /ws. The moment it connects, Pipecat calls our bot() function. One call means one bot() call and one brand-new agent. The next caller gets a fresh one.") +
        '<div class="card svwrap">' + SP.seq_connect() + '</div>' +
        '<div class="two">' + s["ws"] + s["callbot"] + s["bot"] + s["ser"] + '</div>'))

    # --- 4 build
    blocks = [("4a", "who is calling", "a call_id: Twilio's call sid, or a random web id", 6),
              ("4b", "the three services", "stt, llm, tts: the ears, the brain, the voice", 3),
              ("4c", "the filler", "a handler: a short line like “One moment.” during a lookup", 4),
              ("4d", "memory and turn-taking", "the context, the two aggregators, VAD, the 2-word rule", 5),
              ("4e", "the pipeline", "the 7-stage line the audio will travel", 2),
              ("4f", "observers + worker", "latency and interruption watchers; the worker and runner", 2),
              ("4g", "the transcript", "a list that fills as each turn ends", 4),
              ("4h", "the Flow", "the conversation plan, starting at the “help” node", 4)]
    rows = ""
    for i, (b, t, w, n) in enumerate(blocks):
        ln = L(AGENT, rf"# {b}\.")
        rows += (f'<tr class="rv" style="--i:{i}"><td><b class="blk">{b}</b></td><td>{t}</td><td>{w}</td>'
                 f'<td class="num">line {ln}</td><td><span class="nbtiny">Notebook {n}</span></td></tr>')
    runrun = L(AGENT, r"await runner\.run\(\)")
    P.append(panel("build", head("Moment 4 of 9", "The agent is built: seven stages, plugged together", nbchip(2, "§1 pipeline") + nbchip(6, "§3 block by block")) +
        say("Inside bot(), one function builds everything this call needs: seven stages connected in a line. The listen, think and speak stages each plug into an outside AI service. The agent is now built, but it is not running yet.") +
        '<div class="card pad">' + pipe() + '<p class="tiny">voice in → LISTEN → turn + memory → THINK → SPEAK → voice out → remember. Dashed lines: calls out to the AI services.</p></div>' +
        '<div class="two">' + s["pipe"] +
        f'<div class="card pad tb"><table class="blocks"><thead><tr><th>Block</th><th>What it is</th><th>What it builds</th><th>Where</th><th>Learn it</th></tr></thead><tbody>{rows}</tbody></table>'
        f'<p class="tiny">run_bot lives in <code>{AGENT}</code>. 4i and 4j are registered here too, but they only fire later. The pipeline starts running at <b>line {runrun}</b> (<code>await runner.run()</code>).</p></div></div>'))

    # --- 5 greet
    ev = [("call_started", "dashboard shows a new call"), ("db.start_call", "a row in SQLite: the call is recorded"),
          ("node: help", "dashboard shows the current step"), ("flow.initialize(first_node())", "the Flow starts; the LLM is asked to greet")]
    evh = "".join(f'<li class="rv" style="--i:{i}"><b>{a}</b><span>{c}</span></li>' for i, (a, c) in enumerate(ev))
    P.append(panel("greet", head("Moment 5 of 9", "The caller connects. The bot speaks first.", nbchip(4, "§4 Flows")) +
        say("As soon as the caller is connected, the code does four small things: it writes a row in the database, tells the dashboard, and starts the conversation plan. The first step of that plan tells the LLM to greet the caller, so the bot says hello before the caller says a word.") +
        f'<div class="card pad"><ol class="evs">{evh}</ol>'
        '<div class="hello rv" style="--i:5"><span class="who2">bot says</span><p>Thanks for calling Acme Electronics. How can I help you today?</p></div></div>'
        '<div class="two">' + s["connected"] + s["first"] + '</div>'))

    # --- 6 turn
    steps = [
        dict(t="Voice arrives in small pieces", a="in", path="in>stt", chips=[("InputAudioRawFrame", "data")],
             txt="The caller's voice comes from Twilio as tiny 20 ms audio pieces. The transport turns each piece into a frame and pushes it into the line.",
             code=s["in"]),
        dict(t="A speech detector says: someone is talking", a="uagg", path="uagg>llm", chips=[("VADUserStartedSpeakingFrame", "sys"), ("UserStartedSpeakingFrame", "sys")],
             txt="A small model called VAD, inside the user aggregator, hears speech. System frames rush ahead, so everyone knows right away.",
             code=s["vad"]),
        dict(t="Speech becomes words", a="stt", path="stt>uagg", chips=[("InterimTranscriptionFrame", "data"), ("TranscriptionFrame", "data")], fx="type",
             txt="Speech-to-text (Deepgram; AssemblyAI if there is no Deepgram key) turns the audio into text. First a rough guess that keeps changing, then the final sentence.",
             code=s["stt"]),
        dict(t="Has the caller finished?", a="uagg", path="uagg>llm", chips=[("VADUserStoppedSpeakingFrame", "sys"), ("UserStoppedSpeakingFrame", "sys")],
             txt="Silence comes back. VAD says quiet; then Smart Turn, a small AI model, judges: really finished, or just a pause? It says finished.",
             code=s["smart"]),
        dict(t="The words join the conversation", a="uagg", path="uagg>llm", chips=[("LLMContextFrame", "data")],
             txt="The user aggregator adds the sentence to the context, the conversation memory, and sends it to the LLM.",
             code=s["g_user"], dash="a caller bubble appears: “Where is my order 1042?”"),
        dict(t="The LLM chooses a tool", a="llm", path="llm>tool", chips=[("LLMFullResponseStartFrame", "ctl"), ("FunctionCallsStartedFrame", "sys"), ("FunctionCallInProgressFrame", "ctl")],
             txt="The LLM reads the tool descriptions. Instead of words it answers with a tool call: order_status(&quot;1042&quot;).",
             code=s["tool_def"]),
        dict(t="Filler: speak while we wait", a="llm tts", path="llm>tts", chips=[("TTSSpeakFrame", "data")], say="filler",
             txt="A handler fires the moment the tool call starts. order_status is a real lookup, so a short line like “One moment.” goes straight to tts. The phrase changes each time, so it never sounds like a robot. No dead air.",
             code=s["filler"]),
        dict(t="Our Python runs: one SQLite question", a="tool db", path="tool>llm", chips=[("FunctionCallResultFrame", "data")],
             txt="Pipecat calls our order_status. It asks db.get_order, which runs one SQL query. The answer goes back to the LLM. The caller is muted while this runs.",
             code=s["order"] + s["getorder"], dash="a tool card: order_status(1042) → shipped, arrives Friday, with its time in ms"),
        dict(t="The LLM writes the answer", a="llm", path="llm>tts", chips=[("LLMFullResponseStartFrame", "ctl"), ("LLMTextFrame", "data"), ("LLMFullResponseEndFrame", "ctl")], say="reply-stream",
             txt="With the result in hand, the LLM streams words one by one. Our help text tells it to give the status and the arrival day.",
             code=s["orders_rule"]),
        dict(t="Speak from the first sentence", a="tts", path="tts>out", chips=[("TTSStartedFrame", "ctl"), ("TTSAudioRawFrame", "data"), ("TTSTextFrame", "data")], say="reply-talk",
             txt="Cartesia starts making voice as soon as the first sentence is ready. It does not wait for the whole answer. That is why the bot feels fast.",
             code=s["tts"]),
        dict(t="Voice goes out to the phone", a="out", path="out>aagg", chips=[("TTSAudioRawFrame", "data"), ("BotStartedSpeakingFrame", "sys")], say="reply-talk",
             txt="transport.output() converts the audio to the phone format and sends it down the WebSocket. The caller hears the answer.",
             code=s["out"] + s["latency"], dash="a latency chip: how long from “caller stopped” to “bot speaks”"),
        dict(t="The assistant aggregator remembers", a="aagg", path="out>aagg", chips=[("TTSTextFrame", "data"), ("BotStoppedSpeakingFrame", "sys")], say="reply-full",
             txt="It sits after the output, so it only remembers words that were really spoken. Then the turn is complete and the bot waits for the next one.",
             code=s["g_asst"], dash="a bot bubble appears with the words that were spoken"),
    ]
    sh = ""
    for i, st in enumerate(steps):
        chips = "".join(chip(n, k) for n, k in st["chips"])
        fx = ""
        if st.get("fx") == "type":
            fx = '<div class="ty"><span class="tylab">what speech-to-text hears</span><p><span class="tyt final" id="tyt">Where is my order 1042?</span></p></div>'
        fxa = ' data-fx="type"' if st.get("fx") else ""
        dtxt = ("On the dashboard: " + st["dash"]) if st.get("dash") else "Dashboard: nothing new yet."
        sh += (f'<article class="step" data-i="{i}" data-active="{st["a"]}" data-path="{st["path"]}" data-say="{st.get("say", "")}"{fxa} hidden>'
               f'<div class="sh"><span class="sn">{i + 1}<small>/12</small></span><h3>{st["t"]}</h3></div>'
               f'<p class="stxt">{st["txt"]}</p><div class="chips">{chips}</div>{fx}'
               f'<div class="scode">{st["code"]}</div><p class="sdash">{dtxt}</p></article>')
    dots_ = "".join(f'<button type="button" class="sdot" data-go="{i}" aria-label="Step {i + 1}"></button>' for i in range(12))
    dash = ('<aside class="dash" aria-label="Dashboard preview"><h4>Dashboard <small>:8091</small></h4><div class="dbody">'
            '<p class="empty-d">nothing yet</p>'
            '<div class="it you" data-from="5"><span>Caller</span>Where is my order 1042?</div>'
            '<div class="it toolc" data-from="8"><span>tool · order_status</span><code>order_status(1042) → shipped, arrives Friday</code><em>quick lookup</em></div>'
            '<div class="it lat" data-from="11"><span>latency</span>caller stopped → bot speaks</div>'
            '<div class="it bot" data-from="12"><span>Bot</span>Your X200 headphones have shipped and arrive on Friday.</div></div></aside>')
    legend = f'<div class="legend">{chip("system frame", "sys")}{chip("data frame", "data")}{chip("control frame", "ctl")}<small>same colours as the notebooks</small></div>'
    P.append(panel("turn", head("Moment 6 of 9 · the centrepiece", "One turn: “Where is my order 1042?”",
                                nbchip(1, "§2 frames") + nbchip(3) + nbchip(4, "§2 tools") + nbchip(5)) +
        say("Now the caller asks a question. Press Next to step through what happens. Each small coloured tag is a frame: a packet of data moving through the seven stages. The glowing box is where the work happens in that step.") +
        '<div class="card pad turncard">' + legend + pipe(big=True, ident="bigpipe") + '</div>'
        '<div class="ctrl"><button type="button" class="btn" id="tback">Back</button><div class="sdots">' + dots_ + '</div>'
        '<button type="button" class="btn pri" id="tnext">Next</button><span class="hint">Keys: ↓ next · ↑ back</span></div>'
        '<div class="turngrid"><div class="stepwrap">' + sh + '</div>' + dash + '</div>'))

    # --- 7 interrupt
    qc = "".join('<span class="qc chip data">TTSAudioRawFrame</span>' for _ in range(8))
    P.append(panel("interrupt", head("Moment 7 of 9", "The caller interrupts. The bot stops.", nbchip(5, "§5 interruptions")) +
        say("While the bot talks, its voice waits in a queue to be played. If the caller speaks over it with two or more words, Pipecat sends one rush frame that throws the whole queue away. A short “uh-huh” does not count.") +
        '<div class="card pad scene" id="intr"><div class="qhead">the bot is speaking: its audio waits here to be played</div>'
        '<div class="queue" id="queue"><span class="irq chip sys" id="irq">InterruptionFrame</span>' + qc + '</div>'
        '<div class="mic"><span class="micdot" id="micdot"></span><b id="mictext">caller is quiet</b><span id="micwords" class="mw"></span></div>'
        '<p class="status" id="istatus">The bot is talking. Its voice waits in the queue.</p>'
        '<div class="ibtns"><button type="button" class="btn" id="b1">Caller says: “uh-huh” (1 word)</button>'
        '<button type="button" class="btn pri" id="b2">Caller says: “wait, one more thing” (4 words)</button></div></div>'
        '<div class="flag"><b>No interruption code in our file</b> except the 2-word rule (block 4d). Pipecat does the rest.</div>'
        '<div class="two">' + s["strategy"] + s["observer"] + '</div>'))

    # --- 8 hangup
    hs = [("Caller hangs up", "Twilio closes the WebSocket: on_client_disconnected fires"),
          ("summary_and_outcome(transcript)", "one LLM call writes a short summary and a one-word outcome"),
          ("db.finish_call(…)", "the call row gets its end time, transcript, summary, outcome"),
          ("publish(…, “summary”) + “call_ended”", "the dashboard shows the summary and marks the call ended"),
          ("runner.cancel()", "this call's agent is stopped and thrown away")]
    hsh = "".join(f'<li class="rv" style="--i:{i}"><b>{a}</b><span>{b}</span></li>' for i, (a, b) in enumerate(hs))
    P.append(panel("hangup", head("Moment 8 of 9", "The caller hangs up. We save, tell, and stop.", nbchip(2, "§3 ways to stop") + nbchip(4)) +
        say("When the line drops, a handler runs. It writes a summary of the call, saves it in the database, tells the dashboard, and shuts this agent down. The next caller gets a brand-new agent.") +
        '<div class="card svwrap">' + SP.hangup() + '</div>' +
        f'<div class="card pad hang"><ol class="evs">{hsh}</ol><div class="rcol">'
        '<div class="sumcard"><span class="who2">call summary</span><p>Caller asked about order 1042. Agent looked it up: shipped, arriving Friday.</p><b class="outc">outcome: resolved</b><small>example text</small></div>'
        '<div class="drow"><span class="pid">call row on the dashboard</span><span class="pill live">live</span><span class="pill ended">ended</span></div></div></div>'
        '<div class="two">' + s["disc"] + s["finish"] + '</div>'))

    # --- 9 cost
    P.append(panel("cost", CT.panel_body(
        head("Extra", "What a call costs", nbchip(6, "§6 series recap")),
        say("Every call uses four paid services, one for each station on the line: the phone line, listening, thinking and speaking. Each charges in a different way. Move the sliders and pick different services to see what one call costs, and which choice changes the bill the most."))))

    # --- 9 cheat
    items = [
        ("Start the program", f"{AGENT}:{L(AGENT, r'^if __name__')}", "main() starts Pipecat's web server."),
        ("Twilio asks: POST /", f"pipecat runner/run.py:{L(RUN, r'@app\.post\(\"/\"\)', after=r'XML_TEMPLATES = ')}", "Front door answers with XML (Pipecat's)."),
        ("Audio connects: /ws", f"pipecat runner/run.py:{L(RUN, r'@app\.websocket\(\"/ws\"\)')}", "WebSocket opens, then our bot() is called."),
        ("bot() creates the transport", f"{AGENT}:{L(AGENT, r'^async def bot')}", "Twilio transport + serializer."),
        ("The agent is built", f"{AGENT}:{L(AGENT, r'# 4a\.')}", f"Blocks 4a to 4h. Pipeline is block 4e, line {L(AGENT, r'# 4e\.')}."),
        ("The bot speaks first", f"{AGENT}:{L(AGENT, r'# 4i\.')}", "db.start_call, publish, flow.initialize."),
        ("Caller question becomes words", f"{AGENT}:{L(AGENT, r'# 4d\.')}", "VAD, Smart Turn, user aggregator."),
        ("LLM calls our tool", f"{FLOW}:{L(FLOW, r'async def order_status')}", f"Filler comes from block 4c, line {L(AGENT, r'# 4c\.')}."),
        ("Tool asks SQLite", f"{DB}:{L(DB, r'^def get_order')}", "One SELECT; the answer goes back to the LLM."),
        ("Voice goes out, memory updated", f"{AGENT}:{L(AGENT, r'transport\.output\(\),')}", "Output comes before the assistant aggregator."),
        ("Interruption", f"{AGENT}:{L(AGENT, r'user_turn_strategies=UserTurnStrategies')}", "Only our 2-word rule lives here."),
        ("Hang up", f"{AGENT}:{L(AGENT, r'# 4j\.')}", "Summary, finish_call, publish, runner.cancel()."),
    ]
    il = "".join(f'<li class="rv" style="--i:{i}"><b>{a}</b><code>{f}</code><span>{n}</span></li>' for i, (a, f, n) in enumerate(items))
    qa = [("Who answers Twilio?", "Pipecat's runner, not us. Its POST / route returns the XML, and its /ws route accepts the audio (pipecat runner/run.py). Our code starts when it calls bot()."),
          ("Why only one node?", "Every move between nodes costs one extra LLM round trip, about 2 seconds of silence on a phone call. So we change node only when the conversation really changes."),
          ("Why filler only on lookups?", "The short “One moment.” line is for real lookups: an order, stock, a customer. A person would not say it before reciting the return policy or confirming a return, so only the LOOKUP_TOOLS set triggers it, with a different phrase each time (block 4c)."),
          ("Why output before assistant_agg?", "So the memory records only what was actually sent to the caller. If the caller interrupts, the unspoken words never reach the assistant aggregator."),
          ("Where is the interruption code?", "Almost nowhere in our file. Pipecat's user aggregator and InterruptionFrame do it. We only set the 2-word rule (block 4d); our observer just reports it to the dashboard.")]
    qh = "".join(f'<details class="rv" style="--i:{i}"><summary>{q}</summary><p>{a}</p></details>' for i, (q, a) in enumerate(qa))
    P.append(panel("cheat", head("Cheat sheet", "The whole call on one screen", nbchip(6, "§6 series recap")) +
        say("The whole call on one page: twelve moments, each with its place in the code. Every line number here is read from the real files.") +
        f'<div class="cheatgrid"><div class="card pad"><ol class="cheat">{il}</ol></div><div class="card pad"><h3 class="h3">Common questions</h3>{qh}</div></div>'))
    return "".join(P)


CSS = r"""
@@COSTCSS@@
@@SVGCSS@@
:root{--bg:#F4F5F8;--panel:#FFFFFF;--panel2:#F9FAFC;--ink:#14161C;--mute:#566074;--line:#DCE0E8;--listen:#1F7AE0;--think:#3F8C0B;--speak:#E2570E;--tool:#7C3AED;--red:#E11D48;
--sys:#7C3AED;--data:#1F7AE0;--ctl:#B45309;--code-bg:#FBFBFD;--hot:#FFF4D6;--shadow:0 1px 2px rgba(20,22,28,.06),0 6px 22px rgba(20,22,28,.06);
--tk:#B4237A;--ts:#2A7A2E;--tc:#7B8494;--tf:#1F5FBF;--tn:#B45309;--focus:#1F7AE0;color-scheme:light}
@media (prefers-color-scheme: dark){:root:not([data-theme="light"]){--bg:#0F1218;--panel:#181C25;--panel2:#1D222D;--ink:#EEF1F6;--mute:#9AA5B8;--line:#2B3240;--listen:#5AA2FF;--think:#7BC93A;--speak:#FF8A4C;--tool:#A98BFF;--red:#FF5C7E;
--sys:#A98BFF;--data:#6AAEFF;--ctl:#F5A524;--code-bg:#12151C;--hot:#3A3115;--shadow:0 1px 2px rgba(0,0,0,.4),0 8px 26px rgba(0,0,0,.35);
--tk:#F08BC8;--ts:#8FD28F;--tc:#7C879B;--tf:#7DB5FF;--tn:#F5A524;--focus:#7DB5FF;color-scheme:dark}}
:root[data-theme="dark"]{--bg:#0F1218;--panel:#181C25;--panel2:#1D222D;--ink:#EEF1F6;--mute:#9AA5B8;--line:#2B3240;--listen:#5AA2FF;--think:#7BC93A;--speak:#FF8A4C;--tool:#A98BFF;--red:#FF5C7E;
--sys:#A98BFF;--data:#6AAEFF;--ctl:#F5A524;--code-bg:#12151C;--hot:#3A3115;--shadow:0 1px 2px rgba(0,0,0,.4),0 8px 26px rgba(0,0,0,.35);
--tk:#F08BC8;--ts:#8FD28F;--tc:#7C879B;--tf:#7DB5FF;--tn:#F5A524;--focus:#7DB5FF;color-scheme:dark}
*{box-sizing:border-box}
html{font-size:18px}
@media (min-width:1200px){html{font-size:19.5px}}
body{margin:0;background:var(--bg);color:var(--ink);font-family:"Atkinson Hyperlegible","Segoe UI",system-ui,sans-serif;line-height:1.5;
padding-block:14px 40px;padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px));overflow-x:hidden}
.wrap{max-width:1360px;margin:0 auto}
h1,h2,h3,h4,.kick,.sn,.blk{font-family:"Bricolage Grotesque","Trebuchet MS",system-ui,sans-serif}
code,pre,.path,.chip,.st code,.cmd,.cheat code{font-family:"JetBrains Mono",ui-monospace,Menlo,Consolas,monospace}
button{font:inherit;color:inherit}
:focus-visible{outline:3px solid var(--focus);outline-offset:2px;border-radius:6px}
.top{display:flex;align-items:center;justify-content:space-between;gap:12px;padding:4px 0 10px}
.top h1{margin:0;font-size:1.5rem;letter-spacing:-.01em}
.top h1 span{color:var(--speak)}
.top p{margin:0;color:var(--mute);font-size:.8rem}
.theme{border:1px solid var(--line);background:var(--panel);border-radius:999px;padding:4px 12px;cursor:pointer;font-size:.78rem;white-space:nowrap}
nav.tabs{position:sticky;top:0;z-index:20;background:var(--bg);padding:6px 0 10px;margin:0 0 10px}
.tabrow{display:flex;gap:6px;overflow-x:auto;padding-bottom:4px;scrollbar-width:thin}
.tabrow a{flex:0 0 auto;display:flex;align-items:center;gap:7px;text-decoration:none;color:var(--ink);background:var(--panel);border:1px solid var(--line);
border-radius:12px;padding:7px 12px;font-size:.82rem;white-space:nowrap;transition:background .2s,border-color .2s}
.tabrow a b{display:inline-grid;place-items:center;width:1.5em;height:1.5em;border-radius:50%;background:var(--bg);font-size:.78rem;font-family:"Bricolage Grotesque",sans-serif}
.tabrow a:hover{border-color:var(--listen)}
.tabrow a[aria-current="page"]{background:var(--ink);color:var(--bg);border-color:var(--ink)}
.tabrow a[aria-current="page"] b{background:var(--speak);color:#fff}
.panel[hidden]{display:none}
.card{background:var(--panel);border:1px solid var(--line);border-radius:16px;box-shadow:var(--shadow);margin:14px 0}
.pad{padding:18px 20px}
.ph{display:flex;justify-content:space-between;align-items:flex-start;gap:14px;flex-wrap:wrap;margin:6px 0 10px}
.kick{margin:0;color:var(--speak);font-weight:700;font-size:.82rem;letter-spacing:.06em;text-transform:uppercase}
h2{margin:2px 0 0;font-size:clamp(1.45rem,3.2vw,2.2rem);line-height:1.15;letter-spacing:-.02em;max-width:26em}
.ph-r{display:flex;gap:10px;align-items:center;flex-wrap:wrap}
.nbs{display:flex;gap:6px;flex-wrap:wrap}
.nbchip{display:inline-flex;gap:6px;align-items:baseline;border:1px dashed var(--listen);color:var(--listen);border-radius:999px;padding:3px 11px;font-size:.74rem;background:color-mix(in srgb,var(--listen) 7%,transparent)}
.nbchip em{font-style:normal;color:var(--mute)}
.replay{border:1px solid var(--line);background:var(--panel);border-radius:999px;padding:5px 14px;font-size:.78rem;cursor:pointer}
.replay:hover{border-color:var(--speak);color:var(--speak)}
.say{display:flex;gap:14px;align-items:flex-start;background:var(--panel);border:1px solid var(--line);border-left:6px solid var(--speak);border-radius:14px;padding:12px 18px;margin:10px 0;box-shadow:var(--shadow)}
.say .lbl{flex:0 0 auto;font-family:"Bricolage Grotesque",sans-serif;font-weight:700;font-size:.72rem;letter-spacing:.07em;text-transform:uppercase;color:#fff;background:var(--speak);border-radius:6px;padding:2px 8px;margin-top:3px}
.say p{margin:0;font-size:1.05rem}
.h3{margin:0 0 10px;font-size:1.1rem}
.tiny{font-size:.74rem;color:var(--mute);margin:10px 0 0}
.two{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,480px),1fr));gap:0 14px;align-items:start}
.code{margin:14px 0;background:var(--code-bg);border:1px solid var(--line);border-radius:12px;overflow:hidden;min-width:0}
.code figcaption{display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;padding:6px 12px;border-bottom:1px solid var(--line);background:var(--panel2)}
.path{font-size:.7rem;color:var(--mute);overflow-wrap:anywhere}
.who{font-size:.64rem;font-weight:700;letter-spacing:.05em;text-transform:uppercase;border-radius:6px;padding:1px 8px;white-space:nowrap}
.who.ours{background:color-mix(in srgb,var(--think) 16%,transparent);color:var(--think)}
.who.pc{background:color-mix(in srgb,var(--ctl) 16%,transparent);color:var(--ctl)}
pre{margin:0;overflow-x:auto;padding:8px 0}
pre code{display:block;font-size:.72rem;line-height:1.55;width:max-content;min-width:100%}
.l{display:block;white-space:pre;padding-right:14px}
.l i{display:inline-block;width:3.4em;text-align:right;padding-right:1.1em;color:var(--tc);font-style:normal;user-select:none}
.l b{font-weight:400}
.l.hot{background:var(--hot)}
.l.gap b{color:var(--tc)}
.tk{color:var(--tk)}.ts{color:var(--ts)}.tc{color:var(--tc);font-style:italic}.tf{color:var(--tf);font-weight:600}.td{color:var(--tool)}.tn{color:var(--tn)}
.cnote{margin:0;padding:6px 12px 9px;font-size:.74rem;color:var(--mute);border-top:1px dashed var(--line)}
.flag{border-radius:12px;padding:10px 16px;margin:14px 0;font-size:.9rem;border:1px solid var(--line);background:var(--panel)}
.flag.pc{border-left:6px solid var(--ctl)}
.flag:not(.pc){border-left:6px solid var(--think)}
.chip{display:inline-block;font-size:.68rem;font-weight:600;padding:3px 10px;border-radius:8px;border:1.5px solid currentColor;white-space:nowrap;background:color-mix(in srgb,currentColor 11%,var(--panel))}
.chip.sys{color:var(--sys)}.chip.data{color:var(--data)}.chip.ctl{color:var(--ctl)}
.chips{display:flex;flex-wrap:wrap;gap:6px;margin:8px 0}
.chain{display:flex;flex-wrap:wrap;align-items:stretch;gap:0;row-gap:12px;padding:14px 16px}
.nd{background:var(--panel2);border:1.5px solid var(--line);border-radius:12px;padding:8px 12px;min-width:0;flex:1 1 120px;max-width:210px}
.nd b{display:block;font-family:"Bricolage Grotesque",sans-serif;font-size:1rem}
.nd small{display:block;color:var(--mute);font-size:.7rem;line-height:1.3}
.nd.door{border:2px solid var(--ctl);background:color-mix(in srgb,var(--ctl) 9%,var(--panel))}
.nd.ours{border:2px solid var(--listen);background:color-mix(in srgb,var(--listen) 7%,var(--panel))}
.cn{flex:0 0 40px;align-self:center;height:10px;position:relative;overflow:hidden}
.cn::before{content:"";position:absolute;left:0;right:0;top:4px;border-top:2px solid var(--line)}
.cn .dot{position:absolute;inset:0}
.cn .dot::after{content:"";position:absolute;right:0;top:1px;width:8px;height:8px;border-radius:50%;background:var(--speak)}
.laptop{position:relative;border:2px dashed var(--line);border-radius:16px;margin:10px 16px 16px;padding:10px 0 4px}
.laptop .chain{padding-top:10px}
.ltag{position:absolute;top:-.75em;left:16px;background:var(--panel);padding:0 8px;font-size:.74rem;font-weight:700;color:var(--mute)}
.side{display:flex;align-items:center;gap:12px;padding:6px 16px 14px;flex-wrap:wrap}
.sl{font-size:.74rem;color:var(--mute)}
.dash-line{flex:1 1 90px;height:10px;position:relative;overflow:hidden}
.dash-line i{position:absolute;left:0;top:4px;height:2px;width:calc(100% + 24px);background:repeating-linear-gradient(90deg,var(--speak) 0 8px,transparent 8px 16px)}
.files{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:10px}
.fc{border:2px solid var(--listen);border-radius:12px;padding:8px 12px;background:color-mix(in srgb,var(--listen) 6%,var(--panel))}
.fc.door{border-color:var(--ctl);background:color-mix(in srgb,var(--ctl) 9%,var(--panel))}
.fc b{display:block;font-family:"JetBrains Mono",monospace;font-size:.78rem}
.fc span{font-size:.78rem;color:var(--mute)}
.cmd{background:#14161C;color:#EEF1F6;border-radius:12px;padding:14px 18px;font-size:.85rem;overflow-x:auto;white-space:nowrap}
.cmd .prompt{color:#7BC93A;margin-right:8px}.cmd em{color:#FFB37A;font-style:normal}
.room{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.6fr);gap:14px;margin-top:14px}
.doorbox,.empty{border:2px dashed var(--line);border-radius:14px;padding:16px;min-height:100px;position:relative}
.doorbox{border-style:solid;border-color:var(--ctl)}
.doorbox b{font-family:"Bricolage Grotesque",sans-serif;font-size:1.7rem;display:block}
.doorbox small,.empty small{color:var(--mute)}
.empty b{display:block;color:var(--mute)}
.lamp{position:absolute;top:14px;right:14px;width:12px;height:12px;border-radius:50%;background:var(--think);box-shadow:0 0 0 4px color-mix(in srgb,var(--think) 25%,transparent)}
.ep{background:var(--panel2);border:1.5px solid var(--line);border-radius:12px;padding:8px 12px;font-weight:700;font-family:"Bricolage Grotesque",sans-serif;text-align:center;min-width:0}
.ep small{display:block;font-weight:400;color:var(--mute);font-size:.7rem;font-family:"Atkinson Hyperlegible",sans-serif}
.ep.door{border:2px solid var(--ctl);background:color-mix(in srgb,var(--ctl) 9%,var(--panel))}
.lane{display:grid;grid-template-columns:130px minmax(0,1fr) 190px;gap:14px;align-items:center;margin:6px 0 18px}
.lsub{grid-column:1/-1;margin:0;font-size:.85rem;color:var(--mute)}
.track{position:relative;height:46px;container-type:inline-size}
.wire{position:absolute;left:0;right:0;top:50%;border-top:2px dashed var(--line)}
.env{position:absolute;top:5px;max-width:100%;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-family:"JetBrains Mono",monospace;font-size:.72rem;font-weight:700;padding:7px 12px;border-radius:8px;color:#fff;z-index:1}
.env.fwd{right:0;background:var(--listen)}
.env.back{left:0;background:#B45309}
.duplex{display:grid;grid-template-columns:110px minmax(0,1fr) 130px;gap:14px;align-items:center}
.tracks{display:grid;gap:14px}
.tracks .track{height:42px;transform-origin:left}
.tlabel{position:absolute;left:8px;top:-2px;font-size:.7rem;color:var(--mute);background:var(--panel);padding:0 6px;z-index:2}
.pd{position:absolute;top:calc(50% - 6px);width:12px;height:12px;border-radius:50%;left:calc(var(--k)*20cqw);z-index:1}
.pd.in{background:var(--listen)}.pd.outd{background:var(--speak)}
.chain3{display:flex;flex-wrap:wrap;align-items:stretch;row-gap:12px;margin-top:20px}
.pipe{position:relative;display:grid;grid-template-columns:repeat(7,minmax(0,1fr));grid-template-rows:auto var(--lane,44px) auto auto;column-gap:26px;padding:6px 0}
.pipe.big{--lane:112px}
.st{position:relative;border:2px solid var(--line);background:var(--panel);border-radius:12px;padding:8px 6px 7px;text-align:center;min-width:0;grid-row:3;
transition:box-shadow .35s,transform .35s,border-color .35s,background .35s}
.st[data-s=in]{grid-column:1}.st[data-s=stt]{grid-column:2}.st[data-s=uagg]{grid-column:3}.st[data-s=llm]{grid-column:4}
.st[data-s=tts]{grid-column:5}.st[data-s=out]{grid-column:6}.st[data-s=aagg]{grid-column:7}
.st code{display:block;font-size:.62rem;font-weight:700;overflow-wrap:anywhere;line-height:1.25}
.st small{display:block;margin-top:3px;font-size:.66rem;color:var(--mute);letter-spacing:.04em}
.ic{display:block;width:22px;height:22px;margin:0 auto 3px;fill:none;stroke:currentColor;stroke-width:1.4;stroke-linecap:round;stroke-linejoin:round;color:var(--mute)}
.st.k-listen{border-color:var(--listen)}.st.k-think{border-color:var(--think)}.st.k-speak{border-color:var(--speak)}.st.k-our{border-color:var(--listen)}
.st.k-listen .ic,.st.k-listen small{color:var(--listen)}.st.k-think .ic,.st.k-think small{color:var(--think)}.st.k-speak .ic,.st.k-speak small{color:var(--speak)}
.st.nx::after{content:"";position:absolute;right:-17px;top:50%;margin-top:-6px;border:6px solid transparent;border-left:9px solid var(--mute);border-right:0}
.cloudlab{grid-row:1;grid-column:1;align-self:center;font-size:.68rem;font-weight:700;color:var(--tool);line-height:1.2}
.cloud{grid-row:1;border:2px solid var(--tool);border-radius:12px;background:color-mix(in srgb,var(--tool) 8%,var(--panel));padding:5px 6px;text-align:center;min-width:0}
.cloud b{display:block;font-size:.76rem}.cloud small{display:block;font-size:.62rem;color:var(--mute)}
.cx{grid-row:2;justify-self:center;width:0;border-left:2px dashed var(--tool)}
.c-stt{grid-column:2}.c-llm{grid-column:4}.c-tts{grid-column:5}
.st.tool{grid-row:4;grid-column:4;margin-top:30px;border-color:var(--listen)}
.st.tool::before{content:"";position:absolute;left:50%;top:-32px;height:30px;border-left:2px solid var(--listen)}
.st.db{align-self:start;grid-row:4;grid-column:5;margin-top:30px;border-radius:12px 12px 20px 20px}
.st.db::before{content:"";position:absolute;left:0;right:0;top:9px;border-top:2px solid var(--listen);border-radius:50%}
.st.db code{margin-top:8px}
.st.on{transform:translateY(-3px) scale(1.05);background:var(--panel);z-index:2}
.st.k-x.on{border-color:var(--ink);box-shadow:0 0 0 4px color-mix(in srgb,var(--ink) 14%,transparent)}
.st.k-listen.on{box-shadow:0 0 0 5px color-mix(in srgb,var(--listen) 28%,transparent),0 0 24px color-mix(in srgb,var(--listen) 45%,transparent)}
.st.k-think.on{box-shadow:0 0 0 5px color-mix(in srgb,var(--think) 28%,transparent),0 0 24px color-mix(in srgb,var(--think) 45%,transparent)}
.st.k-speak.on{box-shadow:0 0 0 5px color-mix(in srgb,var(--speak) 28%,transparent),0 0 24px color-mix(in srgb,var(--speak) 45%,transparent)}
.st.k-our.on{box-shadow:0 0 0 5px color-mix(in srgb,var(--listen) 28%,transparent),0 0 24px color-mix(in srgb,var(--listen) 45%,transparent)}
.tls{list-style:none;margin:6px 0 0;padding:0;font-family:"JetBrains Mono",monospace;font-size:.58rem;color:var(--mute);display:none;text-align:left;overflow-wrap:anywhere}
.pipe.s8 .tls{display:block}
.tl{padding:1px 0}.tl.res{color:var(--listen);font-weight:700}
.bubble{grid-row:4;grid-column:6/8;margin-top:30px;align-self:center;position:relative;background:var(--panel);border:2px solid var(--speak);border-radius:16px 16px 16px 4px;padding:8px 12px;opacity:0;transform:translateY(8px) scale(.96);transition:opacity .35s,transform .35s;min-height:56px}
.bubble.show{opacity:1;transform:none}
.bubble .who2{display:block;font-size:.6rem;font-weight:700;text-transform:uppercase;letter-spacing:.07em;color:var(--speak)}
.bubble p{margin:0;font-size:.8rem;line-height:1.35}
.bubble .w{display:inline-block;margin-right:.28em}
.bars{display:none;position:absolute;right:10px;top:10px;gap:2px;height:14px;align-items:flex-end}
.bubble.talk .bars{display:flex}
.bars i{width:3px;background:var(--speak);border-radius:2px;height:100%;transform-origin:bottom;transform:scaleY(.5)}
.fly{position:absolute;inset:0;pointer-events:none;z-index:5}
.fly .chip{position:absolute;left:0;top:0;will-change:transform}
.turncard{padding-bottom:10px}
.legend{display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin-bottom:6px}.legend small{color:var(--mute);font-size:.72rem}
.ctrl{display:flex;align-items:center;gap:12px;flex-wrap:wrap;margin:12px 0}
.btn{border:1.5px solid var(--line);background:var(--panel);border-radius:12px;padding:8px 22px;cursor:pointer;font-weight:700;transition:transform .15s,border-color .2s}
.btn:hover:not(:disabled){border-color:var(--speak)}.btn:active:not(:disabled){transform:scale(.97)}
.btn:disabled{opacity:.35;cursor:default}
.btn.pri{background:var(--speak);color:#fff;border-color:var(--speak)}
.sdots{display:flex;gap:6px;flex:1 1 200px;justify-content:center;flex-wrap:wrap}
.sdot{width:14px;height:14px;border-radius:50%;border:2px solid var(--line);background:var(--panel);cursor:pointer;padding:0;transition:background .3s,transform .3s}
.sdot.done{background:var(--mute);border-color:var(--mute)}
.sdot.cur{background:var(--speak);border-color:var(--speak);transform:scale(1.35)}
.hint{font-size:.72rem;color:var(--mute)}
.turngrid{display:grid;grid-template-columns:minmax(0,1.6fr) minmax(0,1fr);gap:14px;align-items:start}
.step{background:var(--panel);border:1px solid var(--line);border-radius:16px;padding:16px 18px;box-shadow:var(--shadow);min-width:0}
.step[hidden]{display:none}
.sh{display:flex;gap:12px;align-items:center}
.sh h3{margin:0;font-size:1.3rem;line-height:1.2}
.sn{font-size:2rem;font-weight:800;color:var(--speak);line-height:1}.sn small{font-size:.8rem;color:var(--mute);font-weight:500}
.stxt{margin:8px 0 2px;font-size:1rem}
.scode .code{margin:10px 0 0}
.sdash{margin:10px 0 0;font-size:.82rem;color:var(--mute);border-top:1px dashed var(--line);padding-top:8px}
.ty{margin:8px 0;border:1px dashed var(--line);border-radius:10px;padding:8px 12px;background:var(--panel2)}
.tylab{font-size:.64rem;text-transform:uppercase;letter-spacing:.07em;color:var(--mute)}
.ty p{margin:2px 0 0;font-size:1.05rem}
.tyt.interim{color:var(--mute);font-style:italic}
.tyt.final{color:var(--data);font-weight:700}
.dash{background:var(--panel);border:1px solid var(--line);border-radius:16px;padding:12px 14px;box-shadow:var(--shadow);position:sticky;top:70px}
.dash h4{margin:0 0 8px;font-size:1rem}.dash h4 small{color:var(--mute);font-weight:400}
.dbody{display:grid;gap:8px}
.empty-d{margin:0;color:var(--mute);font-size:.8rem;font-style:italic}
.it{border-radius:12px;padding:8px 12px;font-size:.84rem;border:1px solid var(--line);display:none}
.it span{display:block;font-size:.62rem;font-weight:700;text-transform:uppercase;letter-spacing:.07em;color:var(--mute)}
.it.show{display:block}
.it.you{background:color-mix(in srgb,var(--listen) 10%,var(--panel));border-color:var(--listen);margin-right:24px}
.it.bot{background:color-mix(in srgb,var(--speak) 10%,var(--panel));border-color:var(--speak);margin-left:24px}
.it.toolc{background:color-mix(in srgb,var(--tool) 10%,var(--panel));border-color:var(--tool)}
.it.toolc code{font-size:.7rem;display:block;overflow-wrap:anywhere}.it.toolc em{font-size:.7rem;color:var(--tool);font-style:normal}
.it.lat{font-size:.76rem;color:var(--mute)}
.blocks{width:100%;border-collapse:collapse;font-size:.78rem}
.blocks th{text-align:left;font-size:.64rem;text-transform:uppercase;letter-spacing:.06em;color:var(--mute);padding:4px 8px;border-bottom:2px solid var(--line)}
.blocks td{padding:6px 8px;border-bottom:1px solid var(--line);vertical-align:top}
.blk{display:inline-block;background:var(--ink);color:var(--bg);border-radius:6px;padding:0 7px;font-size:.78rem}
.num{font-family:"JetBrains Mono",monospace;font-size:.68rem;color:var(--mute);white-space:nowrap}
.nbtiny{font-size:.68rem;color:var(--listen);white-space:nowrap}
.tb{overflow-x:auto;margin-top:14px}
.evs{list-style:none;margin:0;padding:0;display:grid;gap:8px;counter-reset:n}
.evs li{counter-increment:n;display:grid;grid-template-columns:2em minmax(0,1fr);column-gap:10px;align-items:baseline;padding:8px 12px;border:1px solid var(--line);border-radius:12px;background:var(--panel2)}
.evs li::before{content:counter(n);font-family:"Bricolage Grotesque",sans-serif;font-weight:800;color:var(--speak);font-size:1.2rem;grid-row:1/3}
.evs li b{font-family:"JetBrains Mono",monospace;font-size:.82rem;overflow-wrap:anywhere}
.evs li span{font-size:.84rem;color:var(--mute);grid-column:2}
.hello,.sumcard{margin-top:14px;border:2px solid var(--speak);border-radius:16px 16px 16px 4px;padding:10px 16px;background:color-mix(in srgb,var(--speak) 8%,var(--panel))}
.who2{font-size:.62rem;font-weight:700;text-transform:uppercase;letter-spacing:.07em;color:var(--speak)}
.hello p,.sumcard p{margin:2px 0 0}
.hang{display:grid;grid-template-columns:minmax(0,1.3fr) minmax(0,1fr);gap:20px;align-items:start}
.sumcard{margin:0;border-radius:14px;border-color:var(--think);background:color-mix(in srgb,var(--think) 8%,var(--panel))}
.sumcard .who2{color:var(--think)}.outc{display:block;margin-top:6px;color:var(--think)}.sumcard small{color:var(--mute)}
.drow{margin-top:12px;display:flex;align-items:center;gap:10px;border:1px solid var(--line);border-radius:12px;padding:8px 12px;position:relative;min-height:46px;padding-right:90px}
.pid{font-family:"JetBrains Mono",monospace;font-size:.72rem;color:var(--mute)}
.pill{font-size:.76rem;font-weight:700;border-radius:999px;padding:2px 12px;position:absolute;right:12px;top:9px}
.pill.live{background:color-mix(in srgb,var(--red) 14%,transparent);color:var(--red);opacity:0}
.pill.ended{background:color-mix(in srgb,var(--think) 16%,transparent);color:var(--think)}
.queue{position:relative;display:flex;gap:8px;flex-wrap:wrap;padding:34px 12px 14px;border:2px solid var(--line);border-radius:14px;background:var(--panel2);container-type:inline-size;overflow:hidden;min-height:120px;align-content:center}
.qhead{font-size:.8rem;color:var(--mute);margin-bottom:8px}
.qc{transition:transform .8s cubic-bezier(.5,0,1,.6),opacity .8s}
.qc.gone{transform:translateY(90px) rotate(var(--rot,12deg));opacity:0}
.irq{position:absolute;left:0;top:6px;z-index:3;opacity:0;font-weight:800}
.irq.done{opacity:1}
.mic{display:flex;align-items:center;gap:10px;margin:12px 0 0;font-size:.92rem;flex-wrap:wrap}
.micdot{width:14px;height:14px;border-radius:50%;background:var(--mute);transition:background .3s,transform .3s}
.micdot.on{background:var(--red);transform:scale(1.3)}
.mw{font-family:"JetBrains Mono",monospace;font-size:.78rem;color:var(--mute)}
.status{margin:10px 0;font-weight:700;min-height:2.6em}
.ibtns{display:flex;gap:10px;flex-wrap:wrap}
.cheatgrid{display:grid;grid-template-columns:minmax(0,1.25fr) minmax(0,1fr);gap:14px;align-items:start}
.cheat{margin:0;padding:0;list-style:none;counter-reset:c;display:grid;gap:7px}
.cheat li{counter-increment:c;display:grid;grid-template-columns:2em minmax(0,1fr);column-gap:8px;padding:6px 0;border-bottom:1px solid var(--line)}
.cheat li::before{content:counter(c);font-family:"Bricolage Grotesque",sans-serif;font-weight:800;color:var(--speak);grid-row:1/4}
.cheat li b{font-size:.95rem}
.cheat li code{font-size:.7rem;color:var(--listen);overflow-wrap:anywhere}
.cheat li span{font-size:.78rem;color:var(--mute)}
details{border:1px solid var(--line);border-radius:12px;padding:8px 14px;margin:8px 0;background:var(--panel2)}
summary{cursor:pointer;font-weight:700}
details p{margin:6px 0 2px;font-size:.92rem}
.teaser{display:flex;align-items:center;gap:14px;flex-wrap:wrap;margin:14px 0;padding:14px 20px;border-radius:14px;border:2px solid var(--speak);background:color-mix(in srgb,var(--speak) 8%,var(--panel));color:var(--ink);text-decoration:none}
.teaser b{font-family:"Bricolage Grotesque",sans-serif;font-size:1.15rem}.teaser span{color:var(--mute)}.teaser i{margin-left:auto;font-style:normal;font-weight:800;color:var(--speak);font-size:1.3rem}
.foot{display:flex;justify-content:space-between;align-items:center;gap:10px;margin-top:22px;flex-wrap:wrap}
.foot span{font-size:.78rem;color:var(--mute);flex:1 1 200px;text-align:center}
@media (prefers-reduced-motion: no-preference){
.panel.active{animation:panelin .45s cubic-bezier(.2,.7,.2,1) both}
.play .rv{animation:rise .7s cubic-bezier(.2,.7,.2,1) both;animation-delay:calc(var(--i,0)*.38s)}
.play .cn .dot{animation:travel 1.5s linear infinite;animation-delay:calc(var(--i,0)*.38s + .5s)}
.play .dash-line i{animation:march 1s linear infinite}
.play .lamp{animation:blink 1.6s ease-in-out infinite}
.play .env.fwd{animation:goR 1.5s cubic-bezier(.5,0,.2,1) both;animation-delay:var(--dl)}
.play .env.back{animation:goL 1.5s cubic-bezier(.5,0,.2,1) both;animation-delay:var(--dl)}
.play .track.open{animation:open .7s ease-out both}
.play .pd.in{animation:flowR 2.6s linear infinite;animation-delay:var(--dl)}
.play .pd.outd{animation:flowL 2.6s linear infinite;animation-delay:var(--dl)}
.play .pipe:not(.big) .st{animation:drop .7s cubic-bezier(.2,.8,.3,1.2) both;animation-delay:calc(var(--i)*.5s)}
.play .pipe:not(.big) .cloud{animation:plug .7s cubic-bezier(.3,1.3,.5,1) both;animation-delay:calc(var(--i)*.5s + 3.2s)}
.play .pipe:not(.big) .cx{animation:fadein .6s both;animation-delay:4.2s}
.play .pipe:not(.big) .st.nx::after{animation:fadein .4s both;animation-delay:calc(var(--i)*.5s + .5s)}
.step:not([hidden]){animation:stepin .45s cubic-bezier(.2,.7,.2,1) both}
.pipe.s8:not(.inst) .tl{animation:rise .5s both;animation-delay:calc(var(--t)*.55s)}
.bubble.talk .bars i{animation:bar .7s ease-in-out infinite}
.bars i:nth-child(2){animation-delay:.12s!important}.bars i:nth-child(3){animation-delay:.24s!important}.bars i:nth-child(4){animation-delay:.36s!important}
.it.show{animation:stepin .5s cubic-bezier(.2,.7,.2,1) both}
.play .sumcard{animation:slideL .8s cubic-bezier(.2,.7,.2,1) both;animation-delay:2.2s}
.play .pill.live{animation:livefade 3s both;animation-delay:.2s}
.play .pill.ended{animation:endin .6s both;animation-delay:3.2s}
.irq.run{animation:race 1.1s cubic-bezier(.4,0,.2,1) forwards}
.qc.keep{animation:keep .7s}
.pipe.inst *{animation:none!important}
}
@keyframes panelin{from{opacity:0;transform:translateX(26px)}to{opacity:1;transform:none}}
@keyframes rise{from{opacity:0;transform:translateY(14px) scale(.97)}to{opacity:1;transform:none}}
@keyframes stepin{from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:none}}
@keyframes fadein{from{opacity:0}to{opacity:1}}
@keyframes travel{from{transform:translateX(-100%)}to{transform:translateX(0)}}
@keyframes march{to{transform:translateX(-16px)}}
@keyframes blink{50%{opacity:.35}}
@keyframes goR{from{transform:translateX(calc(-100cqw + 100%))}to{transform:none}}
@keyframes goL{from{transform:translateX(calc(100cqw - 100%))}to{transform:none}}
@keyframes open{from{transform:scaleX(0);opacity:0}to{transform:none;opacity:1}}
@keyframes flowR{from{transform:translateX(calc(-1*var(--k)*20cqw))}to{transform:translateX(calc(100cqw - var(--k)*20cqw))}}
@keyframes flowL{from{transform:translateX(calc(var(--k)*20cqw))}to{transform:translateX(calc(-100cqw + var(--k)*20cqw))}}
@keyframes drop{from{opacity:0;transform:translateY(-34px)}to{opacity:1;transform:none}}
@keyframes plug{from{transform:translateY(-22px);opacity:0}to{transform:none;opacity:1}}
@keyframes race{from{opacity:1;transform:translateX(-110%)}to{opacity:1;transform:translateX(100cqw)}}
@keyframes keep{50%{transform:scale(1.12)}}
@keyframes bar{50%{transform:scaleY(1.7)}}
@keyframes slideL{from{opacity:0;transform:translateX(60px)}to{opacity:1;transform:none}}
@keyframes livefade{0%,60%{opacity:1}100%{opacity:0}}
@keyframes endin{from{opacity:0;transform:scale(.7)}to{opacity:1;transform:none}}
@media (max-width:980px){
.pipe{grid-template-columns:minmax(0,1fr);grid-template-rows:none;row-gap:20px}
.st,.st[data-s]{grid-column:1!important;grid-row:auto!important;margin-top:0!important}
.cloud,.cx,.cloudlab{display:none}
.st.tool::before{display:none}
.st.nx::after{right:auto;left:50%;top:auto;bottom:-15px;margin:0 0 0 -6px;border:6px solid transparent;border-top:9px solid var(--mute);border-bottom:0}
.fly{display:none}
.bubble{grid-column:1!important;grid-row:auto!important}
.lane,.duplex{grid-template-columns:minmax(0,1fr)}
.turngrid,.cheatgrid,.hang,.room{grid-template-columns:minmax(0,1fr)}
.dash{position:static}
.nd{max-width:none}
.say{flex-direction:column;gap:6px}
}
@media (max-width:520px){html{font-size:16px}.top p{display:none}.pad{padding:14px}.cn{flex-basis:26px}.btn{padding:8px 14px}}
"""

JS = r"""
(function(){
var $=function(s,r){return (r||document).querySelector(s)},$$=function(s,r){return Array.prototype.slice.call((r||document).querySelectorAll(s))};
var reduce=window.matchMedia&&matchMedia('(prefers-reduced-motion: reduce)').matches;
var tabs=$$('.tabrow a'),panels=$$('.panel'),names=panels.map(function(p){return p.dataset.name});
var hooks={},cur='overview';
function restart(el){el.classList.remove('play');void el.offsetWidth;el.classList.add('play')}
function route(){
  var h=(location.hash||'').replace('#','');if(names.indexOf(h)<0)h='overview';
  panels.forEach(function(p){var on=p.dataset.name===h;p.hidden=!on;p.classList.toggle('active',on);if(on){restart(p)}});
  tabs.forEach(function(a){if(a.dataset.name===h)a.setAttribute('aria-current','page');else a.removeAttribute('aria-current')});
  var t=$('.tabrow a[aria-current]');if(t&&t.scrollIntoView)try{t.scrollIntoView({block:'nearest',inline:'center'})}catch(e){}
  cur=h;window.scrollTo(0,0);
  if(hooks[h]&&hooks[h].enter)hooks[h].enter();
  var i=names.indexOf(h);$('#fprev').disabled=i<=0;$('#fnext').disabled=i>=names.length-1;
}
function move(d){var i=names.indexOf(cur)+d;if(i>=0&&i<names.length)location.hash=names[i]}
$('#fprev').onclick=function(){move(-1)};$('#fnext').onclick=function(){move(1)};
$$('[data-replay]').forEach(function(b){b.onclick=function(){var p=b.closest('.panel');restart(p);if(hooks[p.dataset.name]&&hooks[p.dataset.name].replay)hooks[p.dataset.name].replay()}});
window.addEventListener('hashchange',route);
document.addEventListener('keydown',function(e){
  if(e.metaKey||e.ctrlKey||e.altKey)return;
  var tag=(e.target.tagName||'').toLowerCase();
  if(e.key==='ArrowRight'){move(1);e.preventDefault()}
  else if(e.key==='ArrowLeft'){move(-1);e.preventDefault()}
  else if(/^[0-9]$/.test(e.key)){location.hash=names[+e.key]}
  else if(cur==='turn'&&(e.key==='ArrowDown'||(e.key===' '&&tag!=='button'&&tag!=='a'&&tag!=='summary'))){hooks.turn.step(1);e.preventDefault()}
  else if(cur==='turn'&&e.key==='ArrowUp'){hooks.turn.step(-1);e.preventDefault()}
});
$('#themebtn').onclick=function(){var r=document.documentElement,d=r.dataset.theme==='dark'||(r.dataset.theme!=='light'&&matchMedia('(prefers-color-scheme: dark)').matches);r.dataset.theme=d?'light':'dark'};

/* ---------- tab 6: one turn ---------- */
(function(){
  var panel=$('#p-turn'),steps=$$('.step',panel),pipe=$('#bigpipe'),fly=$('#fly'),bub=$('#bubble'),bt=$('#bubtext'),
      dots=$$('.sdot',panel),items=$$('.it',panel),emptyD=$('.empty-d',panel),back=$('#tback'),next=$('#tnext');
  var n=0,timers=[],flyers=[],REPLY='Your X200 headphones have shipped and arrive on Friday.',FILLER='One moment.';
  function later(f,ms){timers.push(setTimeout(f,ms))}
  function geo(){return pipe.getBoundingClientRect()}
  function center(id){var el=$('[data-s='+id+']',pipe),r=el.getBoundingClientRect(),p=geo();return {x:r.left-p.left+r.width/2,y:r.top-p.top+r.height/2,top:r.top-p.top}}
  function place(f,i,which){
    var a=f.path,id=which==='start'?a[0]:a[a.length-1],c=center(id),w=f.el.offsetWidth,h=f.el.offsetHeight,p=geo();
    var x=Math.max(0,Math.min(p.width-w,c.x-w/2)),y=(id==='tool')?c.top-h-6-(f.count-1-i)*30:c.top-10-(f.count-i)*32;
    return 'translate('+Math.round(x)+'px,'+Math.round(y)+'px)';
  }
  function removeFlyers(mode){
    var old=flyers;flyers=[];
    old.forEach(function(f,i){
      if(mode==='reverse'&&!reduce&&f.el.animate){
        var a=f.el.animate([{transform:place(f,i,'end'),opacity:1},{transform:place(f,i,'start'),opacity:0}],{duration:520,delay:i*90,easing:'ease-in',fill:'forwards'});
        a.onfinish=function(){f.el.remove()};
      }else if(!reduce&&f.el.animate){
        var b=f.el.animate([{opacity:1},{opacity:0}],{duration:220,fill:'forwards'});b.onfinish=function(){f.el.remove()};
      }else f.el.remove();
    });
  }
  function spawn(st,animate){
    var path=st.dataset.path.split('>'),chips=$$('.chips .chip',st);
    chips.forEach(function(c,i){
      var el=c.cloneNode(true);el.style.animation='none';fly.appendChild(el);
      var f={el:el,path:path,count:chips.length};flyers.push(f);
      var s=place(f,i,'start'),e=place(f,i,'end');
      if(animate&&!reduce&&el.animate){
        el.style.transform=s;el.style.opacity=0;
        var a=el.animate([{transform:s,opacity:0,offset:0},{transform:s,opacity:1,offset:.14},{transform:e,opacity:1,offset:1}],
          {duration:1300,delay:i*260,easing:'cubic-bezier(.45,0,.2,1)',fill:'forwards'});
        a.onfinish=function(){el.style.transform=e;el.style.opacity=1};
      }else{el.style.transform=e;el.style.opacity=1}
    });
  }
  function typeFx(st,instant){
    var el=$('#tyt');if(!el)return;
    var interim='where is my',final_='Where is my order 1042?';
    if(!st.dataset.fx||instant||reduce){el.className='tyt final';el.textContent=final_;return}
    el.className='tyt interim';el.textContent='';var i=0;
    (function tick(){if(i<=interim.length){el.textContent=interim.slice(0,i++);later(tick,75)}else{later(function(){el.textContent='where is my order ten';later(function(){el.className='tyt final';el.textContent=final_},650)},500)}})();
  }
  function sayFx(st,instant){
    var m=st.dataset.say;bub.classList.remove('show','talk');bt.textContent='';
    if(!m)return;
    var text=m==='filler'?FILLER:REPLY,words=text.split(' ');
    bub.classList.add('show');if(m==='reply-talk')bub.classList.add('talk');
    if(m==='filler'||m==='reply-full'||m==='reply-talk'||instant||reduce){bt.textContent=text;return}
    words.forEach(function(w,i){var s=document.createElement('span');s.className='w';s.textContent=w;s.style.opacity=0;s.style.transition='opacity .25s';bt.appendChild(s);later(function(){s.style.opacity=1},500+i*330)});
  }
  function go(i,mode){
    i=Math.max(0,Math.min(11,i));var dir=mode||(i>=n?'fwd':'back');
    timers.forEach(clearTimeout);timers=[];removeFlyers(dir==='back'?'reverse':'fade');
    n=i;
    steps.forEach(function(s,k){s.hidden=k!==i});
    dots.forEach(function(d,k){d.classList.toggle('cur',k===i);d.classList.toggle('done',k<i)});
    back.disabled=i===0;next.disabled=i===11;
    var st=steps[i],act=st.dataset.active.split(' ');
    $$('.st',pipe).forEach(function(s){s.classList.toggle('on',act.indexOf(s.dataset.s)>=0)});
    pipe.className='pipe big s'+(i+1)+(dir==='back'||dir==='init'?' inst':'');
    if(dir==='replay'){pipe.classList.remove('s'+(i+1));void pipe.offsetWidth;pipe.classList.add('s'+(i+1))}
    items.forEach(function(it){it.classList.toggle('show',+it.dataset.from<=i+1)});
    emptyD.style.display=i+1>=5?'none':'';
    var animate=dir==='fwd'||dir==='replay';
    later(function(){spawn(st,animate)},dir==='back'?480:30);
    typeFx(st,!animate);sayFx(st,!animate);
    $$('.chips .chip',st).forEach(function(c,k){if(animate&&!reduce){c.style.animation='rise .5s both';c.style.animationDelay=(k*0.25)+'s'}else c.style.animation=''});
  }
  back.onclick=function(){go(n-1)};next.onclick=function(){go(n+1)};
  dots.forEach(function(d){d.onclick=function(){go(+d.dataset.go)}});
  window.addEventListener('resize',function(){if(cur==='turn'){removeFlyers('fade');spawn(steps[n],false)}});
  hooks.turn={step:function(d){go(n+d)},enter:function(){go(0,'init');later(function(){go(0,'replay')},60)},replay:function(){go(n,'replay')}};
  steps[0].hidden=false;
})();

/* ---------- tab 7: interruption ---------- */
(function(){
  var chips=$$('#queue .qc'),irq=$('#irq'),st=$('#istatus'),mt=$('#mictext'),mw=$('#micwords'),md=$('#micdot'),T=[];
  function later(f,ms){T.push(setTimeout(f,ms))}
  var DONE='Queue dropped: the bot goes quiet. The caller\'s words go to the LLM.';
  function reset(){T.forEach(clearTimeout);T=[];chips.forEach(function(c,i){c.classList.remove('gone','keep');c.style.transition='';c.style.transitionDelay='';c.style.setProperty('--rot',((i%2?1:-1)*(8+i*3))+'deg')});
    irq.className='irq chip sys';md.classList.remove('on');mt.textContent='caller is quiet';mw.textContent='';st.textContent='The bot is talking. Its voice waits in the queue.'}
  function oneWord(){reset();md.classList.add('on');mt.textContent='caller says: uh-huh';mw.textContent='1 word < 2 needed';
    later(function(){chips.forEach(function(c){c.classList.add('keep')});st.textContent='Not enough words: ignored. The bot keeps talking.'},600);
    later(function(){md.classList.remove('on')},1400)}
  function finish(){chips.forEach(function(c){c.style.transition='none';c.classList.add('gone')});irq.classList.add('done');md.classList.remove('on');st.textContent=DONE}
  function twoWords(){reset();md.classList.add('on');mt.textContent='caller says: wait, one more thing';mw.textContent='4 words >= 2 needed';
    if(reduce){finish();return}
    later(function(){st.textContent='Enough words: Pipecat sends InterruptionFrame through the pipeline.';irq.classList.add('run')},1000);
    chips.forEach(function(c,i){later(function(){c.classList.add('gone')},1250+i*110)});
    later(function(){irq.classList.remove('run');irq.classList.add('done');st.textContent=DONE;md.classList.remove('on')},2700)}
  $('#b1').onclick=oneWord;$('#b2').onclick=twoWords;
  hooks.interrupt={enter:function(){reset();later(twoWords,900)},replay:function(){reset();later(twoWords,300)}};
})();
@@COSTJS@@
route();
})();
"""


def build():
    s = S()
    panels = build_panels(s)
    names = [("overview", "Overview"), ("start", "Start"), ("ring", "Ring"), ("connect", "Connect"), ("build", "Build"),
             ("greet", "Greet"), ("turn", "One turn"), ("interrupt", "Interrupt"), ("hangup", "Hang up"), ("cost", "Cost"), ("cheat", "Cheat sheet")]
    tabs = "".join(f'<a href="#{n}" data-name="{n}"><b>{i}</b>{lab}</a>' for i, (n, lab) in enumerate(names))
    top = ('<div class="wrap"><div class="top"><div><h1>Call <span>Journey</span></h1>'
           '<p>What happens in the code when someone phones the Acme Electronics AI agent · Pipecat 1.18</p></div>'
           '<button class="theme" id="themebtn" type="button">Light / dark</button></div>'
           f'<nav class="tabs" aria-label="Moments of the call"><div class="tabrow">{tabs}</div></nav>')
    foot = ('<div class="foot"><button class="btn" id="fprev" type="button">Previous moment</button>'
            '<span>← → move between moments · 0–9 jump (→ for the last tab) · every line number is read from the real files</span>'
            '<button class="btn pri" id="fnext" type="button">Next moment</button></div></div>')
    fonts = ('<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
             '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Atkinson+Hyperlegible:wght@400;700&family=Bricolage+Grotesque:opsz,wght@12..96,500;700;800&family=JetBrains+Mono:wght@400;600;700&display=swap">')
    page = ('<title>Call Journey</title>\n<meta name="claude:viewport-fit-sides" content="cover">\n' + fonts +
            f'\n<style>{CSS.replace("@@SVGCSS@@", SP.CSS).replace("@@COSTCSS@@", CT.CSS)}</style>\n{top}{panels}{foot}\n<script>{JS.replace('@@COSTJS@@', CT.JS)}</script>\n')
    OUT.write_text(page)
    print(f"wrote {OUT}  ({len(page) / 1024:.0f} KB)")
    print("\nsnippet | file | lines | first line")
    for r in TABLE:
        print(" | ".join(map(str, r)))


if __name__ == "__main__":
    build()
