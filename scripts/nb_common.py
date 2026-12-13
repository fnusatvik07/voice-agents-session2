"""Shared helpers for building the Session 2 Pipecat notebooks (nbformat)."""
import base64
from pathlib import Path

import nbformat as nbf

DIAGRAMS = Path(__file__).resolve().parent.parent / "assets" / "diagrams"

COLOURS = ["#2563EB", "#16A34A", "#D97706", "#7C3AED", "#DB2777", "#0891B2"]


def banner(n: int, title: str, subtitle: str) -> str:
    accent = COLOURS[(n - 1) % len(COLOURS)]
    return (
        f"<div style='background-color:#0F172A;color:#F8FAFC;padding:26px 30px;border-radius:14px;border-left:10px solid {accent}'>"
        f"<div style='font-size:12px;letter-spacing:.18em;color:#CBD5E1'>VOICE AGENTS · SESSION 2 · LEARN PIPECAT · NOTEBOOK {n} OF 6</div>"
        f"<div style='font-size:30px;font-weight:800;margin-top:8px;color:#FFFFFF'>{title}</div>"
        f"<div style='font-size:15px;margin-top:8px;color:#E2E8F0'>{subtitle}</div></div>"
    )


def callout(kind: str, text: str) -> str:
    """A coloured note box: kind = idea | warn | try | analogy."""
    colour, icon, label = {"idea": ("#2563EB", "💡", "KEY IDEA"), "warn": ("#D97706", "⚠️", "WATCH OUT"),
                           "try": ("#16A34A", "🧪", "TRY IT"),
                           "analogy": ("#0891B2", "🧭", "THINK OF IT LIKE")}[kind]
    return (f"<div style='border-left:6px solid {colour};background-color:{colour}14;padding:12px 16px;border-radius:8px'>"
            f"<b style='color:{colour}'>{icon} {label}</b><br>{text}</div>")


SETUP = r'''# ⚙️ Setup: run this cell first
import sys, os, asyncio, time, warnings, pathlib
warnings.filterwarnings("ignore")                         # hide "deprecated" notices from libraries
ROOT = pathlib.Path.cwd().resolve().parent                # the session2 folder
from dotenv import load_dotenv; load_dotenv(ROOT / ".env", override=True)   # your API keys
from loguru import logger; logger.remove()                # Pipecat logs a lot; keep the notebook quiet
from IPython.display import display, Markdown
from pipecat_helpers import *                             # watch, show_frames, draw_pipeline, run, play…
print("Ready. Pipecat", __import__("pipecat").__version__)'''


class NB:
    def __init__(self):
        self.nb = nbf.v4.new_notebook()
        self.nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3 (session2)", "language": "python"}
        self.nb.metadata["language_info"] = {"name": "python"}

    def md(self, s: str):
        self.nb.cells.append(nbf.v4.new_markdown_cell(s.strip("\n")))
        return self

    def code(self, s: str):
        self.nb.cells.append(nbf.v4.new_code_cell(s.strip("\n")))
        return self

    def diagram(self, name: str, caption: str = ""):
        """Embed assets/diagrams/<name>.svg (made by scripts/diagrams.py) as a cell attachment,
        so the picture travels with the notebook. Animated diagrams play in Jupyter, VS Code and browsers."""
        svg = (DIAGRAMS / f"{name}.svg").read_bytes()
        cell = nbf.v4.new_markdown_cell(f"![{name}](attachment:{name}.svg)" + (f"\n\n<sub>{caption}</sub>" if caption else ""))
        cell["attachments"] = {f"{name}.svg": {"image/svg+xml": base64.b64encode(svg).decode()}}
        self.nb.cells.append(cell)
        return self

    def video(self, name: str, title: str):
        """A concept video (scripts/videos/make_<name>.py): a heading, then a cell that opens it
        in the computer's video player (see show_video in pipecat_helpers.py)."""
        self.nb.cells.append(nbf.v4.new_markdown_cell(f"#### 🎬 Watch first: {title}\n"
                                                      "Run the next cell: the video opens in your video player, with sound."))
        self.nb.cells.append(nbf.v4.new_code_cell(f'from pipecat_helpers import show_video\nshow_video("{name}")'))
        return self

    def save(self, path):
        nbf.write(self.nb, str(path))
