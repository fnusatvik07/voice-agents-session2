"""Acme Electronics' AI phone support line: the full voice agent.

Where it sits in the system:
    caller -> Twilio -> ngrok -> Pipecat runner -> THIS PIPELINE -> tools (bots/acme_flow.py)
        -> store/db.py -> SQLite (store/acme.db)
    events (words, tools, latency, summary) -> bots/dashboard_events.py -> dashboard/server.py

What it adds to simple_agent.py:
  * a conversation Flow: one "help" node, then wrap up or transfer     bots/acme_flow.py
  * tools on a real SQLite store: orders, stock, returns, hours        store/db.py
  * transfer to a human (Twilio) and a post-call summary
  * a live dashboard of every call                                     dashboard/server.py

Run it in the browser (talk with your microphone):
    uv run python store/seed.py             # once: create the database
    uv run dashboard/server.py              # optional: http://localhost:8091
    uv run bots/acme_agent.py               # then open http://localhost:7860/client

Run it on a phone line (needs Twilio and ngrok, see README):
    uv run bots/acme_agent.py -t twilio -x <your-ngrok-host>
"""

# ---------------------------------------------------------------- 1. imports and keys
import json
import os
import sys
import uuid
from datetime import datetime
from pathlib import Path

import httpx
from dotenv import load_dotenv
from loguru import logger
from openai import AsyncOpenAI

from pipecat.audio.vad.silero import SileroVADAnalyzer
from pipecat.flows import FlowManager
from pipecat.frames.frames import TTSSpeakFrame
from pipecat.observers.user_bot_latency_observer import UserBotLatencyObserver
from pipecat.pipeline.pipeline import Pipeline
from pipecat.pipeline.worker import PipelineWorker
from pipecat.processors.aggregators.llm_context import LLMContext
from pipecat.processors.aggregators.llm_response_universal import (
    LLMContextAggregatorPair,
    LLMUserAggregatorParams,
)
from pipecat.runner.types import RunnerArguments
from pipecat.runner.utils import create_transport
from pipecat.services.cartesia.tts import CartesiaTTSService
from pipecat.services.openai.llm import OpenAILLMService
from pipecat.transports.base_transport import BaseTransport, TransportParams
from pipecat.transports.websocket.fastapi import FastAPIWebsocketParams
from pipecat.turns.user_mute import FunctionCallUserMuteStrategy
from pipecat.turns.user_start import MinWordsUserTurnStartStrategy
from pipecat.turns.user_turn_strategies import UserTurnStrategies
from pipecat.workers.runner import WorkerRunner

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # so `store` can be imported
from store import db  # noqa: E402

import acme_flow  # noqa: E402
import class_log  # noqa: E402
from dashboard_events import FrameTapObserver, InterruptionObserver, publish  # noqa: E402

load_dotenv(override=True)  # read the API keys from .env
if class_log.enabled():
    class_log.install()     # CLASS_LOG=1 (make show): Pipecat's DEBUG flood off, a narrated log instead

VOICE_ID = "86e30c1d-714b-4074-a1f2-1cb6b552fb49"   # the Cartesia voice
FILLERS = ["One moment.", "Sure, let me look.", "Let me pull that up.", "Okay, just a sec."]   # said while a lookup runs
MIN_WORDS_TO_INTERRUPT = 2                          # "uh-huh" must not cut the bot off


def llm_model() -> str:
    return os.getenv("LLM_MODEL", "gpt-5.4-mini")


# ---------------------------------------------------------------- 2. listening: Deepgram if we have a key
def make_stt():
    """Deepgram when DEEPGRAM_API_KEY is set, otherwise AssemblyAI."""
    if os.getenv("DEEPGRAM_API_KEY"):
        from pipecat.services.deepgram.stt import DeepgramSTTService

        logger.info("listening with Deepgram")
        return DeepgramSTTService(api_key=os.environ["DEEPGRAM_API_KEY"])

    from pipecat.services.assemblyai.stt import AssemblyAISTTService

    logger.info("no DEEPGRAM_API_KEY: listening with AssemblyAI")
    return AssemblyAISTTService(api_key=os.environ["ASSEMBLYAI_API_KEY"])


# ---------------------------------------------------------------- 3. the post-call summary
def transcript_text(transcript: list[tuple[str, str]]) -> str:
    return "\n".join(f"{who}: {words}" for who, words in transcript)


async def summarise(transcript: list[tuple[str, str]]) -> tuple[str, str]:
    """Ask the LLM for a 2-3 sentence summary and a one-word outcome."""
    client = AsyncOpenAI(api_key=os.environ["OPENAI_API_KEY"])
    response = await client.chat.completions.create(
        model=llm_model(),
        response_format={"type": "json_object"},
        messages=[{"role": "user", "content":
            "Here is a phone call to Acme Electronics' support line.\n\n" + transcript_text(transcript) + "\n\n"
            'Reply with JSON: {"summary": "2-3 sentences on what the caller wanted and what happened", '
            '"outcome": "one of: resolved, return_created, transferred, unresolved, abandoned"}'}],
    )
    data = json.loads(response.choices[0].message.content)
    return data.get("summary", ""), data.get("outcome", "unresolved")


async def summary_and_outcome(transcript: list[tuple[str, str]]) -> tuple[str, str]:
    """Summarise, but never lose the call record because the summary failed."""
    if not transcript:
        return "(no conversation)", "abandoned"
    try:
        return await summarise(transcript)
    except Exception as error:
        logger.warning(f"summary failed: {type(error).__name__}")
        return "(summary unavailable)", "unresolved"


# ---------------------------------------------------------------- 3b. optional: record the phone call (RECORD_CALLS=1)
async def start_call_recording(call_sid: str) -> None:
    """Ask Twilio to record this call as two channels (caller / agent), e.g. for a demo video.

    Off unless RECORD_CALLS=1. Twilio records on its side; we only start it with one REST call:
    POST /Accounts/{sid}/Calls/{call_sid}/Recordings.json   (RecordingChannels=dual)
    Whatever goes wrong here is logged and ignored: a recording must never break a call.
    """
    if os.getenv("RECORD_CALLS") != "1":
        return
    try:
        account, token = os.environ["TWILIO_ACCOUNT_SID"], os.environ["TWILIO_AUTH_TOKEN"]
        url = f"https://api.twilio.com/2010-04-01/Accounts/{account}/Calls/{call_sid}/Recordings.json"
        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.post(url, auth=(account, token), data={"RecordingChannels": "dual"})
        response.raise_for_status()
        logger.info(f"recording started: {response.json().get('sid')}")
    except Exception as error:
        logger.warning(f"could not start the recording: {type(error).__name__}")


# ---------------------------------------------------------------- 4. one call = one pipeline
async def run_bot(transport: BaseTransport, runner_args: RunnerArguments):
    # 4a. who is calling: a Twilio call has a call sid, a browser test gets a random id
    call_data = getattr(runner_args, "call_data", None)
    is_phone = call_data is not None and getattr(runner_args, "transport_type", None) == "twilio"
    twilio_sid = call_data.call_id if is_phone else None
    call_id = twilio_sid or f"web-{uuid.uuid4().hex[:8]}"
    started = datetime.now()

    # 4b. the three services: listen, think, speak
    stt = make_stt()
    llm = OpenAILLMService(
        api_key=os.environ["OPENAI_API_KEY"],
        settings=OpenAILLMService.Settings(model=llm_model()),
    )
    tts = CartesiaTTSService(
        api_key=os.environ["CARTESIA_API_KEY"],
        settings=CartesiaTTSService.Settings(voice=VOICE_ID),
    )

    # 4c. the filler: a short line while a lookup runs, so the line is never silent.
    #     Only for real lookups (acme_flow.LOOKUP_TOOLS), and a different phrase each time:
    #     the same "let me check that for you" four times in a minute sounds like a robot.
    filler_turn = 0
    narrator = class_log.for_call(call_id, is_phone, stt, llm, tts)   # None unless CLASS_LOG=1

    @llm.event_handler("on_function_calls_started")
    async def on_function_calls_started(service, function_calls):
        nonlocal filler_turn
        if any(call.function_name in acme_flow.LOOKUP_TOOLS for call in function_calls):
            filler = FILLERS[filler_turn % len(FILLERS)]
            if narrator:
                narrator.filler(filler)
            await tts.queue_frame(TTSSpeakFrame(filler))
            filler_turn += 1

    # 4d. memory and turn-taking. Smart Turn is the default end-of-turn detector.
    #     A turn (and so an interruption) needs 2 words; the caller is muted while a tool runs.
    context = LLMContext()
    pair = LLMContextAggregatorPair(
        context,
        user_params=LLMUserAggregatorParams(
            vad_analyzer=SileroVADAnalyzer(),
            user_turn_strategies=UserTurnStrategies(start=[MinWordsUserTurnStartStrategy(min_words=MIN_WORDS_TO_INTERRUPT)]),
            user_mute_strategies=[FunctionCallUserMuteStrategy()],
        ),
    )
    user_aggregator, assistant_aggregator = pair.user(), pair.assistant()

    # 4e. the pipeline: voice in -> listen -> think -> speak -> voice out
    pipeline = Pipeline(
        [
            transport.input(),      # the caller's voice comes in
            stt,                    # LISTEN: voice -> words
            user_aggregator,        # add the words to the conversation, decide when the turn ends
            llm,                    # THINK: conversation -> reply (and tool calls)
            tts,                    # SPEAK: reply -> voice
            transport.output(),     # the bot's voice goes out
            assistant_aggregator,   # remember what the bot actually said
        ]
    )

    # 4f. observers feed the dashboard: latency (caller stopped -> bot speaks), interruptions, and every frame hop (Conveyor tab)
    latency = UserBotLatencyObserver()

    @latency.event_handler("on_latency_measured")
    async def on_latency(observer, seconds):
        publish(call_id, "latency", seconds=round(seconds, 2))

    worker = PipelineWorker(
        pipeline,
        idle_timeout_secs=runner_args.pipeline_idle_timeout_secs,
        observers=[latency, InterruptionObserver(call_id), FrameTapObserver(call_id, narrator)],
    )
    runner = WorkerRunner(handle_sigint=runner_args.handle_sigint)
    await runner.add_workers(worker)

    # 4g. the transcript, for the dashboard and the summary
    transcript: list[tuple[str, str]] = []

    @user_aggregator.event_handler("on_user_turn_stopped")
    async def on_user_turn_stopped(aggregator, strategy, message):
        if message.content:
            transcript.append(("Caller", message.content))
            publish(call_id, "user_text", text=message.content)

    @assistant_aggregator.event_handler("on_assistant_turn_stopped")
    async def on_assistant_turn_stopped(aggregator, message):
        if message.content:
            transcript.append(("Agent", message.content))
            publish(call_id, "bot_text", text=message.content)

    # 4h. the Flow: help (greets first) -> wrap up, or transfer
    flow = FlowManager(worker=worker, llm=llm, context_aggregator=pair, transport=transport)
    flow.state.update(call_id=call_id, twilio_call_sid=twilio_sid)

    # 4i. caller connects -> start the Flow (the bot speaks first)
    @transport.event_handler("on_client_connected")
    async def on_client_connected(transport, client):
        logger.info(f"caller connected ({call_id})")
        db.start_call(call_id, started.isoformat(timespec="seconds"))
        publish(call_id, "call_started", channel="phone" if twilio_sid else "browser",
                caller=getattr(call_data, "from_number", None) if twilio_sid else None)
        publish(call_id, "node", name="help")
        if twilio_sid:
            await start_call_recording(twilio_sid)   # only does anything when RECORD_CALLS=1
        await flow.initialize(acme_flow.first_node())

    # 4j. the call is over -> summarise, save the call, tell the dashboard.
    #     A call ends in one of two ways, and both must run this (once):
    #       - the caller hangs up: on_client_disconnected fires, and we stop the pipeline;
    #       - the bot says goodbye and ends it (wrap_up's end_conversation): the pipeline finishes
    #         by itself, on_client_disconnected never fires, and runner.run() simply returns.
    finished = False

    async def finish_call():
        nonlocal finished
        if finished:
            return
        finished = True
        summary, outcome = await summary_and_outcome(transcript)
        if flow.state.get("transferred"):
            outcome = "transferred"
        ended = datetime.now().isoformat(timespec="seconds")
        db.finish_call(call_id, ended, transcript_text(transcript), summary, outcome)
        publish(call_id, "summary", summary=summary, outcome=outcome)
        if narrator:
            narrator.ended(summary, outcome)
        publish(call_id, "call_ended")

    @transport.event_handler("on_client_disconnected")
    async def on_client_disconnected(transport, client):
        logger.info("caller left")
        await finish_call()
        await runner.cancel()

    await runner.run()
    await finish_call()         # the bot ended the call itself: no disconnect event came
    logger.info("call finished")


# ---------------------------------------------------------------- 5. connect a transport, start
transport_params = {
    "webrtc": lambda: TransportParams(audio_in_enabled=True, audio_out_enabled=True),           # browser
    "twilio": lambda: FastAPIWebsocketParams(audio_in_enabled=True, audio_out_enabled=True),    # phone
}


async def bot(runner_args: RunnerArguments):
    """Pipecat's runner calls this once for every new call."""
    transport = await create_transport(runner_args, transport_params)
    await run_bot(transport, runner_args)


if __name__ == "__main__":
    from pipecat.runner.run import main

    main()
