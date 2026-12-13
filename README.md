<div align="center">

# Voice Agents · Session 2

### Build a real phone agent: call it, and it helps you

**Pipecat** · **Deepgram** · **Twilio** · a real store database · compared with **LiveKit** and **Vapi**

![Python](https://img.shields.io/badge/python-3.11%2B-3776AB?logo=python&logoColor=white)
![Pipecat](https://img.shields.io/badge/Pipecat-1.18-6B4CE6)
![Twilio](https://img.shields.io/badge/Twilio-phone%20number-F22F46?logo=twilio&logoColor=white)
![Level](https://img.shields.io/badge/level-after%20session%201-2ea44f)

</div>

---

## 🎯 What we build

**Acme Electronics** (a made-up store) gets an AI phone line. You dial a real number and the agent:

| You say | The agent |
|---|---|
| “Where is my order 1042?” | looks it up in the database: “Shipped yesterday, arriving Friday.” |
| “Do you have the X200 headphones in black?” | checks stock and price |
| “I want to return my speaker.” | explains the policy and creates a return |
| “What time do you close?” | answers from the store's information |
| “Can I talk to a person?” | transfers the call to a human |

## 🧠 What this session teaches

Session 1 built the pipeline by hand. Session 2 adds the engineering that makes a voice agent real:

| Layer | What we add |
|---|---|
| **Framework** | the same `LISTEN → THINK → SPEAK` pipeline, in **Pipecat** |
| **Conversation** | interruptions (talk over the agent and it stops), knowing when you've finished (Smart Turn), “let me check that…” while a tool runs |
| **Connection** | a **real phone number** (Twilio): the call's audio arrives over a WebSocket, just like Session 1's browser |
| **Brain** | a conversation flow (greet → identify → help → wrap up), tools on a real database, transfer to a human, a summary after the call |
| **Choices** | swap any part in one line: Deepgram ↔ AssemblyAI, Cartesia ↔ ElevenLabs, Sandwich ↔ Speech-to-Speech |

## ⚖️ One agent, three ways

We **build** it with Pipecat, then **compare** the same agent with the two other popular choices:

| | **Pipecat** (we build with this) | **LiveKit Agents** | **Vapi** |
|---|---|---|---|
| What it is | open-source Python framework | open-source framework + cloud | hosted platform |
| Code | a pipeline you can see: `stt → llm → tts` | an `AgentSession` that runs the pipeline for you | none: a dashboard |
| Phone calls | Twilio streams the call over a WebSocket | native SIP; buy numbers directly | built in |
| Best for | learning, flexibility, any provider | phone at scale, multi-party, video | launching fast |

## 🗂️ Plan

| Step | Status |
|---|---|
| Store database (products, customers, orders, returns) | to build |
| The agent in Pipecat, talking in the browser | to build |
| Interruptions, Smart Turn, fillers | to build |
| Twilio phone number + transfer to a human | to build (needs a Twilio account) |
| Conversation flow + post-call summary | to build |
| Live dashboard of every call (like Session 1's Agent Studio) | to build |
| The same agent in LiveKit (comparison) | to build |
| The same agent in Vapi (comparison) | to build |
| Slides, videos, class guide | to build |

## 🔑 You will need

| Key | For |
|---|---|
| `OPENAI_API_KEY` | the LLM |
| `DEEPGRAM_API_KEY` | listening (free credit on sign-up) |
| `CARTESIA_API_KEY` | speaking |
| `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN` + one phone number | the phone line |
| `LIVEKIT_*` (free cloud project) · `VAPI_API_KEY` | the two comparisons |

**Previous session:** [voice-agents-session1](https://github.com/fnusatvik07/voice-agents-session1): how a voice agent works, built by hand.
