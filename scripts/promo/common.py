"""Shared paths and tiny helpers for the Session 2 promo scripts (nothing here needs a call)."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]                       # .../session2
# Work folder for frames, recordings, voice-over and render output. Override with PROMO_DIR.
WORK = Path(os.getenv("PROMO_DIR") or
            "/private/tmp/claude-502/-Users-datasense-Desktop-voice-agents-session2/"
            "9c734d71-5520-4f4c-b36f-0b46c4d09925/scratchpad/promo")
WORK.mkdir(parents=True, exist_ok=True)
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"


def load_env() -> None:
    """Load session2/.env into os.environ (values are never printed)."""
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env")
