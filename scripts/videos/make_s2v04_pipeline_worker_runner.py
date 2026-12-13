"""s2v04 · Pipeline = recipe, PipelineWorker = cook (one order), WorkerRunner = kitchen manager."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parent)); from s2a_common import *  # noqa: E401,E702,F403

NAME, DUR = "s2v04_pipeline_worker_runner", 56.0
ST = [0, 11, 24, 36, 47]
CAPS = [(0, "A Pipeline is a plan: a recipe card"),
        (ST[1], "PipelineWorker: the cook making one order"),
        (ST[2], "WorkerRunner: the kitchen manager"),
        (ST[3], "One phone call = one pipeline + one worker"),
        (ST[4], "In code: three short lines")]
PIPE, WORK, RUN = INK, PINK, AMBER


def s0(ax, lt):
    a = fade(lt, 0.2, 0.5)
    box(ax, 3.5, 1.3, 9.0, 4.6, "", fc=CARD, ec=PIPE, lw=2.6, alpha=a)
    T(ax, 8, 5.2, "Pipeline  =  the recipe", 24, PIPE, bold=True, alpha=a)
    for k, (n, c, bg) in enumerate([("STT", TEAL, TEAL_BG), ("LLM", VIOLET, VIOLET_BG), ("TTS", AMBER, AMBER_BG)]):
        b = fade(lt, 1.5 + 1.0 * k, 0.4)
        chip(ax, 5.2 + 2.8 * k, 3.7, n, c, bg, 18, w=1.8, h=0.8, alpha=b)
        if k:
            arrow(ax, 5.2 + 2.8 * (k - 1) + 0.95, 3.7, 5.2 + 2.8 * k - 0.95, 3.7, color=MUTED, alpha=b)
    T(ax, 8, 2.65, "an ordered list of processors", 16, MUTED, alpha=fade(lt, 4.5, 0.5))
    T(ax, 8, 1.8, "nothing runs yet", 19, RED, bold=True, alpha=fade(lt, 6.0, 0.5))


def s1(ax, lt):
    a = fade(lt, 0.0, 0.4)
    box(ax, 0.5, 3.0, 4.2, 2.0, "", fc=CARD, ec=PIPE, lw=2.0, alpha=a)
    T(ax, 2.6, 4.5, "the recipe", 16, PIPE, bold=True, alpha=a)
    for k, (n, c, bg) in enumerate([("STT", TEAL, TEAL_BG), ("LLM", VIOLET, VIOLET_BG), ("TTS", AMBER, AMBER_BG)]):
        chip(ax, 1.3 + 1.2 * k, 3.6, n, c, bg, 13, w=1.0, h=0.45, alpha=a)
    arrow(ax, 4.8, 4.0, 5.7, 4.0, color=WORK, alpha=fade(lt, 0.8, 0.4))
    b = fade(lt, 0.8, 0.5)
    box(ax, 5.8, 1.0, 9.7, 5.0, "", fc=PAPER, ec=WORK, lw=2.6, alpha=b)
    T(ax, 10.65, 5.3, "PipelineWorker  =  the cook", 22, WORK, bold=True, alpha=b)
    T(ax, 10.65, 4.7, "makes one order from the recipe", 15, MUTED, alpha=b)
    for k, s in enumerate(["sends the StartFrame", "keeps the queues", "handles interruptions",
                           "stops when the EndFrame arrives"]):
        c = fade(lt, 3.0 + 2.2 * k, 0.5)
        ax.plot([6.5], [3.8 - 0.75 * k], "o", color=WORK, ms=8, alpha=c)
        T(ax, 6.9, 3.8 - 0.75 * k, s, 19, INK, "left", alpha=c)


def s2(ax, lt):
    a = fade(lt, 0.0, 0.5)
    box(ax, 0.5, 3.5, 15.0, 2.5, "", fc=PAPER, ec=RUN, lw=2.6, alpha=a)
    T(ax, 8, 5.4, "WorkerRunner  =  the kitchen manager", 24, RUN, bold=True, alpha=a)
    T(ax, 8, 4.6, "runs one worker, or many, until they are all finished", 18, INK, alpha=fade(lt, 1.5, 0.5))
    T(ax, 8, 3.95, "Ctrl+C: stops every worker cleanly", 18, INK, alpha=fade(lt, 4.5, 0.5))
    for k, x in enumerate([3.2, 8.0, 12.8]):
        b = fade(lt, 2.5 + 0.6 * k, 0.4)
        chip(ax, x, 1.7, "PipelineWorker", WORK, PINK_BG, 17, w=3.6, h=0.9, alpha=b)
        arrow(ax, x, 2.3, x, 3.4, color=RUN, alpha=b)


def s3(ax, lt):
    a = fade(lt, 0.0, 0.4)
    ax.add_patch(FancyBboxPatch((0.4, 0.4), 15.2, 5.9, boxstyle="round,pad=0,rounding_size=0.2", fc=PAPER, ec=RUN,
                                lw=2.2, ls=(0, (5, 3)), alpha=a))
    T(ax, 8, 5.85, "one WorkerRunner", 19, RUN, bold=True, alpha=a)
    for k, x in enumerate([0.9, 5.8, 10.7]):
        b = fade(lt, 1.2 + 2.4 * k, 0.5)
        box(ax, x, 0.9, 4.4, 4.4, "", fc=SLATE_BG, ec=GRID, lw=1.6, alpha=b)
        T(ax, x + 2.2, 4.8, f"phone call {k + 1}", 18, INK, bold=True, alpha=b)
        chip(ax, x + 2.2, 3.7, "Pipeline", PIPE, CARD, 17, w=3.4, h=0.8, alpha=b)
        chip(ax, x + 2.2, 2.4, "PipelineWorker", WORK, PINK_BG, 17, w=3.4, h=0.8, alpha=b)
        T(ax, x + 2.2, 1.4, "own queues, own memory", 14, MUTED, alpha=b)


def s4(ax, lt):
    lines = [("pipeline = Pipeline([stt, llm, tts])", PIPE, "the recipe"),
             ("worker   = PipelineWorker(pipeline)", WORK, "the cook"),
             ("await WorkerRunner().run(worker)", RUN, "the manager")]
    for k, (code, c, tag) in enumerate(lines):
        a = fade(lt, 0.5 + 3.0 * k, 0.5)
        y = 4.8 - 1.4 * k
        box(ax, 0.8, y - 0.5, 9.2, 1.0, "", fc=SLATE_BG, ec=c, lw=2.0, alpha=a)
        T(ax, 1.2, y, code, 17, INK, "left", True, a, family=MONO)
        T(ax, 10.6, y, "<- " + tag, 20, c, "left", True, a)


def draw(fig, t):
    ax = stage(fig, "Pipeline, worker and runner")
    i, lt = scene_of(t, ST)
    [s0, s1, s2, s3, s4][i](ax, lt)
    captions(fig, t, CAPS)


if __name__ == "__main__":
    render(NAME, DUR, draw, title="Pipeline, worker, runner", subtitle="A plan, a cook and a kitchen manager", accent=AMBER)
