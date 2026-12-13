"""Inline-SVG diagrams for the Call Journey page (imported by build.py).

Pure functions that return SVG strings. Colours come from CSS classes (theme tokens),
so light and dark both work. Everything is visible at rest; animation lives in CSS.
"""
import html

ICON = {  # 16x16 line icons, drawn with stroke=currentColor (shared by the SVG and the HTML pipeline)
    "in": "M2 8h8M7 4l4 4-4 4M13 3v10",
    "stt": "M3 6v4M6 3v10M9 5v6M12 7v2",
    "uagg": "M2 4h12M2 8h12M2 12h8",
    "llm": "M8 2l5 3v6l-5 3-5-3V5zM8 6v4",
    "tts": "M2 6h3l4-3v10l-4-3H2zM12 5c1.6 1.6 1.6 4.4 0 6",
    "out": "M2 8h8M7 4l4 4-4 4M13 3v10",
    "aagg": "M3 3h10v10H3zM5.5 8l2 2 3-4",
}


def icon_svg(key, cls="ic"):
    return f'<svg class="{cls}" viewBox="0 0 16 16" aria-hidden="true"><path d="{ICON[key]}"/></svg>'


def e(t):
    return html.escape(t, quote=False)


class Svg:
    """Tiny builder: collects elements; every helper takes an animation index i (staged arrival)."""

    def __init__(self, w, h, ident, label, cls=""):
        self.w, self.h, self.id, self.label, self.cls, self.parts = w, h, ident, label, cls, []

    def add(self, s):
        self.parts.append(s)

    def grp(self, i, inner, extra=""):
        self.add(f'<g class="sv-in {extra}" style="--i:{i}">{inner}</g>')

    def zone(self, x, y, w, h, label, kind, i, lab2=None):
        t = f'<text class="zl" x="{x + 16}" y="{y + 25}">{e(label)}</text>'
        if lab2:
            t += f'<text class="zl" x="{x + 16}" y="{y + 45}">{e(lab2)}</text>'
        self.grp(i, f'<rect class="z z-{kind}" x="{x}" y="{y}" width="{w}" height="{h}" rx="16"/>{t}')

    def block(self, x, y, w, h, lines, kind, i, mono=False, extra=""):
        n, lh = len(lines), 19
        out = f'<rect class="b b-{kind}" x="{x}" y="{y}" width="{w}" height="{h}" rx="11"/>'
        for k, (txt, sub) in enumerate(lines):
            ty = y + h / 2 + (k - (n - 1) / 2) * lh + 5
            cls = "bs" if sub else ("bn m" if mono else "bn")
            out += f'<text class="{cls}" x="{x + w / 2}" y="{ty:.0f}" text-anchor="middle">{e(txt)}</text>'
        self.grp(i, out, extra)

    def stage(self, x, y, key, lines, kind, i, w=108, h=72):
        out = f'<rect class="b b-{kind}" x="{x}" y="{y}" width="{w}" height="{h}" rx="12"/>'
        out += f'<g class="ico ico-{kind}" transform="translate({x + w / 2 - 11},{y + 9}) scale(1.4)"><path d="{ICON[key]}"/></g>'
        n = len(lines)
        for k, t in enumerate(lines):
            ty = y + 50 + k * 17 - (0 if n == 1 else 5)
            out += f'<text class="bn m" x="{x + w / 2}" y="{ty}" text-anchor="middle">{e(t)}</text>'
        self.grp(i, out)

    def line(self, d, kind, i, a="end", dash=None):
        """kind: e (solid), d (dashed, internet), dot (side channel). a: end | both | none."""
        m = ""
        if a in ("end", "both"):
            m += f' marker-end="url(#ah-{self.id})"'
        if a == "both":
            m += f' marker-start="url(#ah-{self.id})"'
        self.grp(i, f'<path class="e e-{kind}" d="{d}"{m}/>')

    def badge(self, x, y, n, i):
        self.grp(i, f'<circle class="bd" cx="{x}" cy="{y}" r="9.5"/><text class="bdt" x="{x}" y="{y + 5}" text-anchor="middle">{n}</text>')

    def text(self, x, y, t, cls="tl", anchor="start", i=0):
        self.grp(i, f'<text class="{cls}" x="{x}" y="{y}" text-anchor="{anchor}">{e(t)}</text>')

    def render(self):
        defs = (f'<defs><marker id="ah-{self.id}" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="5.5" markerHeight="5.5" '
                f'orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="context-stroke"/></marker></defs>')
        return (f'<svg class="sv {self.cls}" viewBox="0 0 {self.w} {self.h}" role="img" aria-label="{html.escape(self.label)}" '
                f'xmlns="http://www.w3.org/2000/svg">{defs}{"".join(self.parts)}</svg>')


# ---------------------------------------------------------------- overview
def overview():
    s = Svg(1600, 860, "ov", "Architecture of the Acme phone agent: caller, Twilio, ngrok, our laptop with the Pipecat runner and one agent per call, cloud AI services, tools, SQLite and the dashboard.", "ov")
    # --- left: phone network and internet
    s.zone(16, 190, 236, 190, "Phone network", "gray", 0)
    s.block(34, 222, 200, 50, [("Caller's phone", 0)], "x", 1)
    s.block(34, 305, 200, 52, [("Twilio", 0)], "x", 2)
    s.line("M134 272V305", "e", 2)
    s.zone(276, 236, 230, 190, "Internet", "gray", 3)
    s.block(294, 296, 194, 70, [("ngrok", 0), ("public address", 1)], "x", 4)
    for k, (y, a, n) in enumerate([(310, "end", 1), (331, "end", 2), (352, "both", 3)]):
        d = f"M234 {y}H294" if n != 2 else f"M294 {y}H234"
        s.line(d, "e", 5, a)
        s.badge(264, y, n, 5)
    # --- laptop
    s.zone(556, 160, 1028, 700, "Our laptop", "gray", 6)
    s.zone(576, 196, 196, 300, "Pipecat runner", "pc", 7, "(port 7860)")
    s.block(594, 280, 170, 44, [("POST /", 0)], "pc", 8, mono=True)
    s.block(594, 350, 170, 44, [("/ws", 0)], "pc", 8, mono=True)
    s.block(594, 430, 170, 52, [("bot()", 0), ("our function", 1)], "our", 9, mono=True)
    s.line("M488 302H594", "e", 8, "both")
    s.badge(515, 302, 1, 8)
    s.badge(543, 302, 2, 8)
    s.line("M488 356H594", "e", 8, "both")
    s.badge(530, 356, 3, 8)
    s.line("M679 394V430", "e", 9)
    s.badge(679, 412, 4, 9)
    # --- agent zone and the seven stages
    s.zone(576, 540, 994, 300, "", "our", 10)
    s.text(830, 566, "Our agent (one per call)", "zl", "start", 10)
    s.line("M679 482V590", "e", 10)
    s.text(692, 524, "builds", "tl", "start", 10)
    stages = [("in", ["input"], "x"), ("stt", ["STT"], "listen"), ("uagg", ["user_agg"], "x"), ("llm", ["LLM"], "think"),
              ("tts", ["TTS"], "speak"), ("out", ["output"], "x"), ("aagg", ["assistant", "_agg"], "x")]
    for k, (key, lines, kind) in enumerate(stages):
        x = 625 + 130 * k
        s.stage(x, 590, key, lines, kind, 11 + k)
        if k < 6:
            s.line(f"M{x + 108} 626H{x + 130}", "e", 11 + k)
    s.text(625, 700, "frames flow from left to right", "tl mute", "start", 17)
    s.block(994, 730, 150, 64, [("Tools", 0), ("acme_flow.py", 1)], "our", 18)
    s.line("M1069 662V730", "e", 18, "both")
    s.text(1081, 702, "tool call / result", "tl", "start", 18)
    s.block(1230, 730, 170, 64, [("SQLite", 0), ("store/acme.db", 1)], "our", 19, extra="db")
    s.line("M1144 762H1230", "e", 19, "both")
    s.text(1187, 752, "SQL", "tl", "middle", 19)
    # --- dashboard side channel
    s.block(1290, 250, 250, 64, [("Dashboard", 0), ("port 8091", 1)], "our", 20)
    s.line("M1459 540V314", "dot", 20)
    s.text(1471, 430, "events", "tl", "start", 20)
    # --- cloud services
    s.zone(840, 14, 740, 104, "AI services (cloud)", "ext", 21)
    for k, (n, sub) in enumerate([("AssemblyAI", "speech to text"), ("OpenAI", "language model"), ("Cartesia", "text to speech")]):
        s.block(860 + 235 * k, 50, 220, 56, [(n, 0), (sub, 1)], "ext", 22 + k)
    s.line("M809 590V130H970V106", "d", 23, "both")
    s.line("M1069 590V142H1205V106", "d", 24, "both")
    s.line("M1199 590V154H1440V106", "d", 25, "both")
    # --- key
    s.text(16, 530, "Key", "zl", "start", 26)
    for k, (kind, t) in enumerate([("our", "Our code"), ("pc", "Pipecat's code"), ("ext", "External services")]):
        y = 548 + 30 * k
        s.grp(26, f'<rect class="z z-{kind}" x="16" y="{y}" width="30" height="20" rx="5"/><text class="tl" x="58" y="{y + 16}">{t}</text>')
    s.grp(26, '<path class="e e-d" d="M16 650H46"/><text class="tl" x="58" y="655">dashed: calls over the internet</text>'
              '<path class="e e-dot" d="M16 680H46"/><text class="tl" x="58" y="685">dotted: events to the dashboard</text>')
    for k, t in enumerate(["HTTP POST: a call came in", "XML: stream to /ws", "WebSocket: audio both ways (8 kHz μ-law)", "Pipecat calls bot() once per call"]):
        y = 724 + 30 * k
        s.grp(26, f'<circle class="bd" cx="28" cy="{y}" r="9.5"/><text class="bdt" x="28" y="{y + 5}" text-anchor="middle">{k + 1}</text>'
                  f'<text class="tl" x="48" y="{y + 5}">{e(t)}</text>')
    # --- travelling pulses along the main path
    path = "M134 247V331H500V372H679V626H1459"
    s.add(f'<circle class="pulse" r="8" style="offset-path:path(\'{path}\')"/>'
          f'<circle class="pulse p2" r="8" style="offset-path:path(\'{path}\')"/>')
    return s.render()


# ---------------------------------------------------------------- sequence diagrams
XS = (100, 350, 600)


def _head(s, x, name, sub, kind, i, dim=False):
    s.grp(i, f'<rect class="b b-{kind}" x="{x - 88}" y="10" width="176" height="52" rx="11"/>'
             f'<text class="bn m" x="{x}" y="34" text-anchor="middle">{e(name)}</text>'
             f'<text class="bs" x="{x}" y="53" text-anchor="middle">{e(sub)}</text>', "dim" if dim else "")
    s.add(f'<line class="life{" dim" if dim else ""}" x1="{x}" y1="62" x2="{x}" y2="{s.h - 14}"/>')


def _msg(s, a, b, y, l1, l2, n, i, mono2=False, both=False):
    xa, xb = XS[a], XS[b]
    mid = (xa + xb) / 2
    d = f"M{xa} {y}H{xb}"
    s.line(d, "e", i, "both" if both else "end")
    t = f'<text class="ml halo" x="{mid}" y="{y - 30}" text-anchor="middle">{e(l1)}</text>'
    t += f'<text class="ml2 halo{" m" if mono2 else ""}" x="{mid}" y="{y - 10}" text-anchor="middle">{e(l2)}</text>'
    s.grp(i, t + f'<circle class="bd" cx="{xa + (28 if xb > xa else -28)}" cy="{y}" r="9.5"/>'
                 f'<text class="bdt" x="{xa + (28 if xb > xa else -28)}" y="{y + 5}" text-anchor="middle">{n}</text>')


def _self(s, a, y, l1, l2, n, i, left=False):
    x = XS[a]
    if left:
        s.line(f"M{x} {y}H{x - 46}V{y + 30}H{x - 2}", "e", i)
        tx, anc, bx = x - 60, "end", x + 24
    else:
        s.line(f"M{x} {y}H{x + 46}V{y + 30}H{x + 2}", "e", i)
        tx, anc, bx = x + 60, "start", x - 24
    s.grp(i, f'<text class="ml halo" x="{tx}" y="{y + 8}" text-anchor="{anc}">{e(l1)}</text>'
             f'<text class="ml2 halo m" x="{tx}" y="{y + 28}" text-anchor="{anc}">{e(l2)}</text>'
             f'<circle class="bd" cx="{bx}" cy="{y}" r="9.5"/><text class="bdt" x="{bx}" y="{y + 5}" text-anchor="middle">{n}</text>')


def seq_ring():
    s = Svg(700, 400, "ring", "Sequence: Twilio sends POST / to the Pipecat runner, which replies with XML telling Twilio to stream audio to /ws. Our bot() is not called yet.", "seq")
    _head(s, XS[0], "Twilio", "phone company", "x", 0)
    _head(s, XS[1], "Pipecat runner", "Pipecat's code", "pc", 0)
    _head(s, XS[2], "our bot()", "our code", "our", 0, dim=True)
    _msg(s, 0, 1, 140, "POST /", "HTTP: a call just came in", 1, 1)
    _msg(s, 1, 0, 250, "XML reply", '<Stream url="wss://…/ws">', 2, 2, mono2=True)
    s.grp(3, '<rect class="note" x="22" y="290" width="236" height="62" rx="10"/>'
             '<text class="ml" x="140" y="316" text-anchor="middle">Twilio reads the XML</text>'
             '<text class="ml2" x="140" y="338" text-anchor="middle">and opens /ws next</text>')
    s.grp(3, '<rect class="note dim" x="500" y="290" width="200" height="62" rx="10"/>'
             '<text class="ml" x="600" y="316" text-anchor="middle">not called yet</text>'
             '<text class="ml2" x="600" y="338" text-anchor="middle">nobody is home</text>')
    return s.render()


def seq_connect():
    s = Svg(700, 600, "conn", "Sequence: Twilio opens a WebSocket to /ws, the runner accepts it and calls our bot(runner_args), bot creates the transport, then audio flows both ways.", "seq")
    _head(s, XS[0], "Twilio", "phone company", "x", 0)
    _head(s, XS[1], "Pipecat runner", "Pipecat's code", "pc", 0)
    _head(s, XS[2], "our bot()", "our code", "our", 0)
    _msg(s, 0, 1, 130, "WebSocket opens", "wss://…/ws", 1, 1, mono2=True)
    _self(s, 1, 190, "accepts it, then runs", "_run_telephony_bot", 2, 2)
    _msg(s, 1, 2, 310, "calls bot(runner_args)", "once, for this call", 3, 3, mono2=False)
    _self(s, 2, 370, "create_transport(…)", "phone transport", 4, 4, left=True)
    _msg(s, 0, 1, 520, "audio, both ways", "8 kHz μ-law, small pieces", 5, 5, both=True)
    s.add('<circle class="pulse2" r="7" style="offset-path:path(\'M100 520H350\')"/>'
          '<circle class="pulse2 p2" r="7" style="offset-path:path(\'M350 520H100\')"/>')
    return s.render()


# ---------------------------------------------------------------- hang up
def hangup():
    s = Svg(700, 300, "hang", "Flow: the WebSocket closes, on_client_disconnected runs, the LLM writes a summary, SQLite saves the call, the dashboard is told, runner.cancel() stops the agent.", "flow")
    W, H = 200, 88
    xs = [10, 250, 490]
    row1 = [("Twilio", "closes the WebSocket", "x", False), ("on_client_", "disconnected()", "our", True), ("summary", "asks the LLM (OpenAI)", "ext", False)]
    row2 = [("SQLite", "db.finish_call(…)", "our", False), ("Dashboard", "summary + call_ended", "our", False), ("runner.cancel()", "the agent stops", "pc", True)]
    for k, (a, b, kind, mono) in enumerate(row1):
        s.block(xs[k], 20, W, H, [(a, 0), (b, 1)], kind, k, mono=mono)
        s.badge(xs[k] + 4, 24, k + 1, k)
        if k < 2:
            s.line(f"M{xs[k] + W} 64H{xs[k + 1]}", "e", k + 1)
    s.line(f"M{xs[2] + W / 2} 108V142H{xs[0] + W / 2}V176", "e", 3)
    for k, (a, b, kind, mono) in enumerate(row2):
        s.block(xs[k], 176, W, H, [(a, 0), (b, 1)], kind, 3 + k, mono=mono)
        s.badge(xs[k] + 4, 180, k + 4, 3 + k)
        if k < 2:
            s.line(f"M{xs[k] + W} 220H{xs[k + 1]}", "e", 4 + k)
    return s.render()


CSS = r"""
svg.sv{display:block;width:100%;height:auto;overflow:visible;font-family:"Atkinson Hyperlegible","Segoe UI",system-ui,sans-serif}
svg.sv text{fill:var(--ink)}
svg.sv .m{font-family:"JetBrains Mono",ui-monospace,Menlo,monospace}
svg.seq,svg.flow{max-width:880px;margin:0 auto}
.sv .z{stroke-width:1.5}
.sv .z-gray{fill:color-mix(in srgb,var(--mute) 8%,var(--panel));stroke:var(--mute)}
.sv .z-pc{fill:color-mix(in srgb,var(--ctl) 10%,var(--panel));stroke:var(--ctl)}
.sv .z-our{fill:color-mix(in srgb,var(--listen) 8%,var(--panel));stroke:var(--listen)}
.sv .z-ext{fill:color-mix(in srgb,var(--tool) 9%,var(--panel));stroke:var(--tool)}
.sv .zl{font-size:17px;font-weight:700;fill:var(--mute)!important}
.sv .b{fill:var(--panel);stroke-width:2}
.sv .b-x{stroke:var(--mute)}.sv .b-pc{stroke:var(--ctl)}.sv .b-our{stroke:var(--listen)}.sv .b-ext{stroke:var(--tool)}
.sv .b-listen{stroke:var(--listen)}.sv .b-think{stroke:var(--think)}.sv .b-speak{stroke:var(--speak)}
.sv .bn{font-size:16px;font-weight:700}
.sv .bn.m{font-size:15px}
.sv .bs{font-size:15px;fill:var(--mute)!important}
.sv .tl{font-size:16px}.sv .tl.mute{fill:var(--mute)!important}
.sv .ico{fill:none;stroke-width:1.6;stroke-linecap:round;stroke-linejoin:round;stroke:var(--mute)}
.sv .ico-listen{stroke:var(--listen)}.sv .ico-think{stroke:var(--think)}.sv .ico-speak{stroke:var(--speak)}
.sv .e{fill:none;stroke:var(--ink);stroke-width:2}
.sv .e-d{stroke:var(--tool);stroke-dasharray:8 6}
.sv .e-dot{stroke:var(--mute);stroke-width:3;stroke-dasharray:1 7;stroke-linecap:round}
.sv .bd{fill:var(--ink)}
.sv .bdt{font-size:12.5px;font-weight:700;fill:var(--bg)!important}
.sv .db rect{stroke-dasharray:none}
.sv .pulse,.sv .pulse2{fill:var(--speak);opacity:0}
.sv .life{stroke:var(--line);stroke-width:2;stroke-dasharray:6 6}
.sv .ml{font-size:16px;font-weight:700}
.sv .ml2{font-size:15px;fill:var(--mute)!important}
.sv .halo{paint-order:stroke;stroke:var(--panel);stroke-width:6px;stroke-linejoin:round}
.sv .note{fill:var(--panel2);stroke:var(--line);stroke-width:1.5;stroke-dasharray:5 4}
.sv .dim{opacity:.55}
.svwrap{padding:12px 14px}
.ov-html{display:none}
@media (max-width:760px){.ov-svg{display:none}.ov-html{display:block}.svwrap{overflow-x:auto}svg.seq{min-width:600px}svg.flow{min-width:560px}}
@media (prefers-reduced-motion: no-preference){
.play .sv-in{animation:svin .6s cubic-bezier(.2,.7,.2,1) both;animation-delay:calc(var(--i,0)*.3s)}
.play svg.seq .sv-in,.play svg.flow .sv-in{animation-delay:calc(var(--i,0)*.9s)}
.play .sv .e-d{animation:svdash 1.4s linear infinite}
.play .sv .e-dot{animation:svdash 1.4s linear infinite}
.play .sv .pulse{animation:svpulse 7s linear 7.5s infinite}
.play .sv .pulse.p2{animation-delay:11s}
.play .sv .pulse2{animation:svpulse2 2.4s linear 5s infinite}
.play .sv .pulse2.p2{animation-delay:6.2s}
}
@keyframes svin{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:none}}
@keyframes svdash{to{stroke-dashoffset:-28}}
@keyframes svpulse{0%{offset-distance:0%;opacity:1}96%{opacity:1}100%{offset-distance:100%;opacity:0}}
@keyframes svpulse2{0%{offset-distance:0%;opacity:1}100%{offset-distance:100%;opacity:1}}
"""
