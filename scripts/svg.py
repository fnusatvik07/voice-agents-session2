"""A tiny SVG drawing kit for the notebook diagrams (boxes, arrows, frame chips, text).

Every diagram shares one look: white card, rounded boxes, the same colours as the notebooks'
frame tables (system = purple, data = blue, control = orange).
"""
from html import escape

FONT = "Inter, -apple-system, 'Segoe UI', Helvetica, Arial, sans-serif"
MONO = "'JetBrains Mono', Menlo, Consolas, monospace"

INK, MUTED, FAINT, LINE = "#0F172A", "#475569", "#94A3B8", "#CBD5E1"
SYSTEM, DATA, CONTROL = "#7C3AED", "#2563EB", "#D97706"
GREEN, RED, TEAL, PINK, GREY = "#16A34A", "#DC2626", "#0891B2", "#DB2777", "#64748B"
KIND = {"system": SYSTEM, "data": DATA, "control": CONTROL}


def tint(colour: str, alpha: str = "1A") -> str:
    return colour + alpha


class SVG:
    def __init__(self, w: int, h: int, title: str = "", subtitle: str = ""):
        self.w, self.h, self.parts, self.css, self.defs = w, h, [], [], []
        self.title, self.subtitle = title, subtitle

    # ---------------------------------------------------------------- primitives
    def add(self, s: str):
        self.parts.append(s)
        return self

    def text(self, x, y, s, size=14, colour=INK, weight=400, anchor="start", mono=False, italic=False, cls="", opacity=1):
        fam = MONO if mono else FONT
        style = "font-style:italic;" if italic else ""
        c = f' class="{cls}"' if cls else ""
        lines = str(s).split("\n")
        if len(lines) == 1:
            return self.add(f'<text{c} x="{x}" y="{y}" font-family="{fam}" font-size="{size}" fill="{colour}" '
                            f'font-weight="{weight}" text-anchor="{anchor}" style="{style}" opacity="{opacity}">{escape(s)}</text>')
        spans = "".join(f'<tspan x="{x}" dy="{0 if i == 0 else size * 1.3}">{escape(l)}</tspan>' for i, l in enumerate(lines))
        return self.add(f'<text{c} x="{x}" y="{y}" font-family="{fam}" font-size="{size}" fill="{colour}" '
                        f'font-weight="{weight}" text-anchor="{anchor}" style="{style}" opacity="{opacity}">{spans}</text>')

    def rect(self, x, y, w, h, fill="#FFFFFF", stroke=LINE, sw=2, r=12, dash=None, cls="", opacity=1):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        c = f' class="{cls}"' if cls else ""
        return self.add(f'<rect{c} x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{stroke}" '
                        f'stroke-width="{sw}"{d} opacity="{opacity}"/>')

    def line(self, x1, y1, x2, y2, colour=MUTED, sw=2, dash=None, head=True, cls=""):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        m = f' marker-end="url(#{self._marker(colour)})"' if head else ""
        c = f' class="{cls}"' if cls else ""
        return self.add(f'<line{c} x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{colour}" stroke-width="{sw}"{d}{m}/>')

    def path(self, d, colour=MUTED, sw=2, dash=None, head=True, fill="none"):
        ds = f' stroke-dasharray="{dash}"' if dash else ""
        m = f' marker-end="url(#{self._marker(colour)})"' if head else ""
        return self.add(f'<path d="{d}" fill="{fill}" stroke="{colour}" stroke-width="{sw}"{ds}{m} stroke-linecap="round" stroke-linejoin="round"/>')

    def circle(self, cx, cy, r, fill, stroke="none", sw=0, cls=""):
        c = f' class="{cls}"' if cls else ""
        return self.add(f'<circle{c} cx="{cx}" cy="{cy}" r="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')

    def _marker(self, colour):
        mid = "arrow" + colour.strip("#")
        if not any(mid in d for d in self.defs):
            self.defs.append(f'<marker id="{mid}" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="7" markerHeight="7" '
                             f'orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{colour}"/></marker>')
        return mid

    # ---------------------------------------------------------------- building blocks
    def box(self, x, y, w, h, title, sub="", colour=DATA, mono=True, title_size=15, sub_size=12, fill=None, dash=None, icon=""):
        """A coloured, rounded box with a bold title (and optional second line)."""
        self.rect(x, y, w, h, fill=fill or tint(colour, "14"), stroke=colour, sw=2.2, dash=dash)
        lines = (1 if title else 0) + (len(sub.split("\n")) if sub else 0) + (1 if icon else 0)
        total = (title_size * 1.25 if title else 0) + (sub_size * 1.35 * len(sub.split("\n")) if sub else 0) + (24 if icon else 0)
        yy = y + h / 2 - total / 2
        if icon:
            self.text(x + w / 2, yy + 20, icon, size=20, anchor="middle"); yy += 24
        if title:
            self.text(x + w / 2, yy + title_size, title, size=title_size, colour=colour, weight=700, anchor="middle", mono=mono)
            yy += title_size * 1.25
        if sub:
            self.text(x + w / 2, yy + sub_size + 3, sub, size=sub_size, colour=MUTED, anchor="middle")
        return self

    def chip(self, x, y, label, colour, w=None, h=24, size=11.5, cls="", mono=True, text_colour="#FFFFFF"):
        """A frame drawn as a small coloured pill."""
        w = w or max(34, int(len(label) * size * 0.62) + 18)
        c = f' class="{cls}"' if cls else ""
        self.add(f'<g{c}>')
        self.rect(x, y, w, h, fill=colour, stroke=colour, sw=1, r=h / 2)
        self.text(x + w / 2, y + h / 2 + size * 0.36, label, size=size, colour=text_colour, weight=700, anchor="middle", mono=mono)
        self.add('</g>')
        return w

    def legend_kinds(self, x, y):
        for i, (k, c) in enumerate(KIND.items()):
            self.circle(x + i * 120, y, 7, c)
            self.text(x + i * 120 + 13, y + 5, f"{k} frame", size=12.5, colour=MUTED)
        return self

    def note(self, x, y, s, colour=MUTED, size=12.5, anchor="start", italic=False, weight=400):
        return self.text(x, y, s, size=size, colour=colour, anchor=anchor, italic=italic, weight=weight)

    def style(self, css: str):
        self.css.append(css)
        return self

    # ---------------------------------------------------------------- output
    def render(self) -> str:
        head = []
        top = 0
        if self.title:
            head.append(f'<text x="28" y="40" font-family="{FONT}" font-size="21" font-weight="800" fill="{INK}">{escape(self.title)}</text>')
            top = 40
        if self.subtitle:
            head.append(f'<text x="28" y="{top + 24}" font-family="{FONT}" font-size="14" fill="{MUTED}">{escape(self.subtitle)}</text>')
        css = f"<style>{''.join(self.css)}</style>" if self.css else ""
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" viewBox="0 0 {self.w} {self.h}">'
                f'<defs>{"".join(self.defs)}</defs>{css}'
                f'<rect x="1" y="1" width="{self.w - 2}" height="{self.h - 2}" rx="16" fill="#FFFFFF" stroke="#E2E8F0" stroke-width="2"/>'
                + "".join(head) + "".join(self.parts) + "</svg>")
