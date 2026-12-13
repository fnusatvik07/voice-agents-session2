"""Build notebooks/*.ipynb from scripts/nbsrc/*.py.

    uv run python scripts/build_notebooks.py            # build
    uv run python scripts/build_notebooks.py --execute  # build + run (embeds real outputs)
    uv run python scripts/build_notebooks.py 3 --execute   # only notebook 3

The concept diagrams are embedded from assets/diagrams/*.svg. After changing scripts/diagrams.py, run
    uv run python scripts/diagrams.py
first, then rebuild.
"""
import os, subprocess, sys
from importlib import import_module
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[:0] = [str(HERE), str(HERE / "nbsrc")]

NOTEBOOKS = {
    "1_frames_and_processors": "nb1",
    "2_pipelines_and_workers": "nb2",
    "3_services_listen_think_speak": "nb3",
    "4_memory_tools_and_flows": "nb4",
    "5_turn_taking_and_interruptions": "nb5",
    "6_transports_and_a_complete_agent": "nb6",
}

if __name__ == "__main__":
    only = [a for a in sys.argv[1:] if not a.startswith("--")]
    out = ROOT / "notebooks"
    for name, mod in NOTEBOOKS.items():
        if only and not any(name.startswith(o) for o in only):
            continue
        if not (HERE / "nbsrc" / f"{mod}.py").exists():
            continue
        path = out / f"{name}.ipynb"
        import_module(mod).build().save(path)
        print("built   ", path.name)
        if "--execute" in sys.argv:
            r = subprocess.run([str(ROOT / ".venv/bin/jupyter"), "nbconvert", "--to", "notebook", "--execute", "--inplace",
                                "--ExecutePreprocessor.timeout=600", str(path)], cwd=out, capture_output=True, text=True,
                               env={**{k: v for k, v in os.environ.items() if k != "VIRTUAL_ENV"}, "NB_BUILD": "1"})
            print("executed" if r.returncode == 0 else "FAILED  ", path.name)
            if r.returncode:
                print(r.stderr[-3000:])
