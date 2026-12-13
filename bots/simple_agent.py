"""A complete Pipecat voice agent: Acme Electronics' order line.

Notebook 6 explains this file block by block.

Run it in the browser (talk with your microphone):
    uv run bots/simple_agent.py
    then open http://localhost:7860/client

Run it on a phone line (needs Twilio and ngrok, see Notebook 6):
    uv run bots/simple_agent.py -t twilio -x <your-ngrok-host>
"""

# ---------------------------------------------------------------- 1. imports and keys
import os

from dotenv import load_dotenv
from loguru import logger

from pipecat.audio.vad.silero import SileroVADAnalyzer
from pipecat.frames.frames import LLMRunFrame, TTSSpeakFrame
from pipecat.pipeline.pipeline import Pipeline
from pipecat.pipeline.worker import PipelineWorker
from pipecat.processors.aggregators.llm_context import LLMContext
from pipecat.processors.aggregators.llm_response_universal import (
    LLMContextAggregatorPair,
    LLMUserAggregatorParams,
)
from pipecat.runner.types import RunnerArguments
from pipecat.runner.utils import create_transport
from pipecat.services.assemblyai.stt import AssemblyAISTTService
from pipecat.services.cartesia.tts import CartesiaTTSService
from pipecat.services.llm_service import FunctionCallParams
from pipecat.services.openai.llm import OpenAILLMService
from pipecat.transports.base_transport import BaseTransport, TransportParams
from pipecat.transports.websocket.fastapi import FastAPIWebsocketParams
from pipecat.workers.runner import WorkerRunner

load_dotenv(override=True)  # read the API keys from .env


# ---------------------------------------------------------------- 2. the data and the tool
ORDERS = {
    "1042": {"item": "X200 headphones", "status": "shipped", "arriving": "Friday"},
    "1043": {"item": "Mini speaker", "status": "being packed", "arriving": "next Tuesday"},
}


async def order_status(params: FunctionCallParams, order_number: str):
    """Look up where a customer's order is.

    Args:
        order_number: the order number the caller gives, e.g. "1042".
    """
    order = ORDERS.get(order_number.strip(), {"error": "no order with that number"})
    logger.info(f"tool order_status({order_number}) -> {order}")
    await params.result_callback(order)


INSTRUCTIONS = (
    "You are the phone assistant for Acme Electronics. You help callers find out where "
    "their order is. Keep every reply to one or two short sentences. Your words will be "
    "spoken aloud, so never use emojis, lists or symbols."
)


# ---------------------------------------------------------------- 3. one call = one pipeline
async def run_bot(transport: BaseTransport, runner_args: RunnerArguments):
    # 3a. the three services: listen, think, speak
    stt = AssemblyAISTTService(api_key=os.environ["ASSEMBLYAI_API_KEY"])
    llm = OpenAILLMService(
        api_key=os.environ["OPENAI_API_KEY"],
        settings=OpenAILLMService.Settings(
            model=os.getenv("LLM_MODEL", "gpt-5.4-mini"),
            system_instruction=INSTRUCTIONS,
        ),
    )
    tts = CartesiaTTSService(
        api_key=os.environ["CARTESIA_API_KEY"],
        settings=CartesiaTTSService.Settings(voice="86e30c1d-714b-4074-a1f2-1cb6b552fb49"),
    )

    # 3b. the filler: speak while a tool runs
    @llm.event_handler("on_function_calls_started")
    async def on_function_calls_started(service, function_calls):
        await tts.queue_frame(TTSSpeakFrame("Let me check that for you."))

    # 3c. memory (with the tool) and turn-taking
    context = LLMContext(tools=[order_status])
    user_aggregator, assistant_aggregator = LLMContextAggregatorPair(
        context,
        user_params=LLMUserAggregatorParams(vad_analyzer=SileroVADAnalyzer()),
    )

    # 3d. the pipeline: voice in -> listen -> think -> speak -> voice out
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

    # 3e. the worker runs this pipeline; the runner runs the worker
    worker = PipelineWorker(pipeline, idle_timeout_secs=runner_args.pipeline_idle_timeout_secs)
    runner = WorkerRunner(handle_sigint=runner_args.handle_sigint)
    await runner.add_workers(worker)

    # 3f. events: when the caller connects, greet them; when they leave, stop
    @transport.event_handler("on_client_connected")
    async def on_client_connected(transport, client):
        logger.info("caller connected")
        context.add_message({"role": "developer", "content": "Greet the caller and ask how you can help."})
        await worker.queue_frames([LLMRunFrame()])

    @transport.event_handler("on_client_disconnected")
    async def on_client_disconnected(transport, client):
        logger.info("caller left")
        await runner.cancel()

    await runner.run()


# ---------------------------------------------------------------- 4. connect a transport, start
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
