# 🇦🇲 Armenian Bank Voice AI Support Agent

A voice-based AI customer support agent for Armenian banks, built with the open-source LiveKit Agents framework. The agent understands spoken Armenian, answers questions about bank credits, deposits, and branch locations, and responds back in spoken Armenian — fully end-to-end voice conversation.

**Supported banks:** Mellat Bank, Ameriabank, Inecobank

**Supported topics:** Credits & Loans | Deposits & Savings | Branch Locations

---

## Table of Contents

1. [Architecture & Design Decisions](#architecture--design-decisions)
2. [Project Structure](#project-structure)
3. [Prerequisites](#prerequisites)
4. [Setup Instructions](#setup-instructions)
5. [Running the Agent](#running-the-agent)
6. [Testing the Agent](#testing-the-agent)
7. [Adding a New Bank](#adding-a-new-bank)
8. [Guardrails & Safety](#guardrails--safety)
9. [Known Limitations](#known-limitations)

---

## Architecture & Design Decisions

### High-Level Architecture

```
User speaks (Armenian)
        │
        ▼
┌───────────────────┐
│   LiveKit Server  │  ← Self-hosted via Docker (open source, not cloud)
│   (WebRTC layer)  │
└───────────────────┘
        │
        ▼
┌───────────────────────────────────────────────────────┐
│                  LiveKit Agent (Python)               │
│                                                       │
│  ┌──────────┐   ┌──────────────┐   ┌──────────────┐  │
│  │   VAD    │──▶│     STT      │──▶│     LLM      │  │
│  │ (Silero) │   │ Groq Whisper │   │ Groq Llama   │  │
│  └──────────┘   └──────────────┘   └──────────────┘  │
│                                           │           │
│                                           ▼           │
│                                   ┌──────────────┐    │
│                                   │     TTS      │    │
│                                   │  Meta MMS    │    │
│                                   │  (local srv) │    │
│                                   └──────────────┘    │
└───────────────────────────────────────────────────────┘
        │
        ▼
User hears Armenian response
```

### Pipeline Explanation

The agent follows the standard **STT → LLM → TTS** voice pipeline:

1. **VAD (Voice Activity Detection)** — Silero VAD detects when the user starts and stops speaking, triggering the STT pipeline only when speech is detected. This prevents unnecessary API calls during silence.

2. **STT (Speech-to-Text)** — Groq Whisper large-v3 transcribes the user's spoken Armenian into text. The `language="hy"` parameter forces Armenian transcription mode.

3. **LLM (Large Language Model)** — Groq Llama 3.1 8B reads the transcribed question along with all bank data injected in the system prompt and generates an Armenian answer.

4. **TTS (Text-to-Speech)** — A local FastAPI server runs Meta's MMS-TTS Western Armenian model (`facebook/mms-tts-hyw`), which converts the text response back into Armenian audio. The LiveKit `openai.TTS` plugin calls this server via an OpenAI-compatible API endpoint.

### Why LiveKit Open Source (Not Cloud)?

The project specification requires the open-source LiveKit framework, not LiveKit Cloud. LiveKit server is self-hosted locally via Docker. ngrok is used to create a secure tunnel so the browser can connect to the local server over WebRTC (browsers require HTTPS/WSS for microphone access).

### Why Groq for STT?

**Groq Whisper large-v3** was chosen for STT because:
- It is the same model as OpenAI Whisper large-v3 but runs on Groq's LPU hardware, making it significantly faster
- It officially supports Armenian (`language="hy"`)
- It is available on Groq's free tier
- It integrates natively with `livekit-plugins-groq`

### Why Groq Llama 3.1 8B for LLM?

**Llama 3.1 8B via Groq** was chosen because:
- It is free on Groq's free tier
- It has strong multilingual capabilities including Armenian
- It is fast enough for real-time voice conversations (low latency is critical)
- The 8B model is sufficient for the constrained task of answering questions from a provided context
- `temperature=0.2` is used to keep answers factual and reduce hallucination

**Note on model choice:** The system prompt explicitly instructs the model to use ONLY the provided bank data and refuse all outside knowledge. This is enforced at the prompt level, not the model level — any capable LLM would work here.

### Why Meta MMS-TTS for Armenian Voice?

**facebook/mms-tts-hyw** (Massively Multilingual Speech — Western Armenian) was chosen because:
- It is the only free, open-source, production-quality TTS model trained specifically on Armenian
- It runs fully locally — no API key or internet connection required for TTS
- It is based on the VITS architecture, which produces natural-sounding speech
- It integrates easily via a local FastAPI server that exposes an OpenAI-compatible `/v1/audio/speech` endpoint

**Note:** This model covers Western Armenian dialect. Eastern Armenian dialect TTS models do not currently exist as free open-source releases.

### Why Inject Bank Data into System Prompt (Not RAG)?

The project specification explicitly requires loading bank data as a single string into the LLM system prompt on every request, rather than using a vector database or RAG (Retrieval-Augmented Generation).

This approach was chosen because:
- The data is small (3 banks × 3 topics = 9 files, ~8,000 characters total)
- It guarantees the LLM always has access to all information
- It makes evaluation and quality iteration simple — just edit a text file
- It eliminates the complexity of a vector database and embedding pipeline
- It is easier to debug when the model gives a wrong answer

RAG would only be necessary if the bank data grew to hundreds of thousands of tokens — far beyond what this project requires.

### Scalability Design

The system is designed to scale to any number of banks with zero code changes:

- Each bank has 3 text files in `bank_data/` following the naming convention `bankname_topic.txt`
- `scraper.py` automatically discovers and loads all files in `bank_data/`
- Adding a new bank requires only: adding 3 text files + one line in `BANK_NAMES` dict in `scraper.py`
- The system prompt is dynamically generated from the loaded data

---

## Project Structure

```
armenian-bank-agent/
├── agent.py              # Main LiveKit voice agent
├── tts_server.py         # Local Meta MMS-TTS server (OpenAI-compatible API)
├── scraper.py            # Bank data loader (scalable)
├── bank_data/            # Bank knowledge base (plain text files)
│   ├── mellat_credits.txt
│   ├── mellat_deposits.txt
│   ├── mellat_branches.txt
│   ├── ameriabank_credits.txt
│   ├── ameriabank_deposits.txt
│   ├── ameriabank_branches.txt
│   ├── inecobank_credits.txt
│   ├── inecobank_deposits.txt
│   └── inecobank_branches.txt
├── .env                  # API keys (not committed to git)
├── .env.example          # Template for API keys
├── requirements.txt      # Python dependencies
└── README.md
```

---

## Prerequisites

Before starting, make sure you have the following installed:

| Tool | Version | Download |
|---|---|---|
| Python | 3.11 (not 3.12 or 3.13) | https://www.python.org |
| Docker Desktop | Latest | https://www.docker.com/products/docker-desktop |
| Git | Any | https://git-scm.com |
| ngrok | Latest | https://ngrok.com |

You will also need:
- A free **Groq API key** → https://console.groq.com (no credit card required)
- A free **ngrok account** → https://ngrok.com (no credit card required)

---

## Getting Your Free API Keys

### Get a free Groq API key

Groq is used for both Speech-to-Text (Whisper) and the LLM (Llama). It is completely free with no credit card required.

1. Go to **https://console.groq.com**
2. Click **Sign Up** (top right)
3. Sign up with Google or email
4. Once logged in, click **API Keys** in the left sidebar
5. Click **Create API Key**
6. Give it a name (e.g. "armenian-bank-agent")
7. Copy the key — it starts with `gsk_...`
8. Paste it into your `.env` file as `GROQ_API_KEY=gsk_...`

**Free tier limits:**
- Whisper STT: 28,800 seconds of audio per day
- Llama 3.1 8B: 500,000 tokens per day
- Llama 3.3 70B: 100,000 tokens per day

**Tip:** Use `llama-3.1-8b-instant` during development to save tokens. Switch to `llama-3.3-70b-versatile` for final demo.

---

### Get a free ngrok account and authtoken

ngrok creates a secure tunnel from the internet to your local LiveKit server. This is required because browsers need HTTPS/WSS to access the microphone.

1. Go to **https://ngrok.com**
2. Click **Sign Up** (top right)
3. Sign up with Google or email — completely free
4. Once logged in, go to **Your Authtoken** in the left sidebar (or go to https://dashboard.ngrok.com/get-started/your-authtoken)
5. Copy your authtoken
6. Run this command in your terminal:

```bash
ngrok config add-authtoken YOUR_AUTHTOKEN_HERE
```

7. You only need to do this once — the token is saved permanently on your machine.

**Starting ngrok:**
```bash
ngrok http 7880
```

You will see a forwarding URL like:
```
Forwarding  https://phantomlike-xxxx.ngrok-free.app -> http://localhost:7880
```

Copy this URL, replace `https://` with `wss://`, and set it as `LIVEKIT_URL` in your `.env` file:
```
LIVEKIT_URL=wss://phantomlike-xxxx.ngrok-free.app
```

**Important:** Your ngrok URL changes every time you restart ngrok (on the free plan). You need to update `.env` and restart the agent each time.

---

## Setup Instructions

### Step 1 — Clone the repository

```bash
git clone https://github.com/YOUR_USERNAME/armenian-bank-agent.git
cd armenian-bank-agent
```

### Step 2 — Create Python virtual environment

**Important:** Use Python 3.11 specifically. Python 3.12+ has compatibility issues with some dependencies.

```bash
python3.11 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### Step 3 — Install dependencies

```bash
pip install -r requirements.txt
```

This will take 2-3 minutes. The Meta MMS-TTS model (~500MB) will be downloaded automatically on first run.

### Step 4 — Configure API keys

Copy the example env file and fill in your keys:

```bash
cp .env.example .env
```

Edit `.env`:

```
LIVEKIT_URL=wss://your-ngrok-url.ngrok-free.app
LIVEKIT_API_KEY=devkey
LIVEKIT_API_SECRET=secret
GROQ_API_KEY=gsk_your_groq_key_here
```

See the **Getting Your Free API Keys** section above for detailed instructions on getting your Groq API key and ngrok authtoken.

### Step 5 — Verify bank data is present

```bash
python3 scraper.py
```

You should see:
```
Loaded banks: Ameriabank, Inecobank, Mellat Bank
Total context: ~8,000 characters
```

---

## Running the Agent

You need **4 terminal tabs** running simultaneously. Start them in this exact order:

### Tab 1 — Start Docker LiveKit Server

Make sure Docker Desktop is running first, then:

```bash
docker run --rm \
  -p 7880:7880 \
  -p 7881:7881/udp \
  -e LIVEKIT_KEYS="devkey: secret" \
  livekit/livekit-server \
  --dev
```

Wait until you see:
```
INFO  starting LiveKit server
INFO  bound to port 7880
```

### Tab 2 — Start ngrok tunnel

```bash
ngrok http 7880
```

Copy the forwarding URL that looks like:
```
https://phantomlike-xxxx.ngrok-free.app
```

Update your `.env` file — set `LIVEKIT_URL` to that URL but with `wss://` instead of `https://`:
```
LIVEKIT_URL=wss://phantomlike-xxxx.ngrok-free.app
```

### Tab 3 — Start the TTS server

```bash
source venv/bin/activate
python3 tts_server.py
```

Wait until you see:
```
Loading Meta MMS Armenian model...
Model loaded!
INFO: Uvicorn running on http://0.0.0.0:8880
```

The first run downloads the model (~500MB). Subsequent runs are instant.

### Tab 4 — Start the agent

```bash
source venv/bin/activate
python3 agent.py dev
```

The agent will print a token at startup:
```
============================================================
PLAYGROUND TOKEN (paste this into room token field):
============================================================
eyJhbGc...  ← copy this entire token
============================================================
```

---

## Testing the Agent

### Option A — LiveKit Agents Playground (recommended)

1. Open https://agents-playground.livekit.io in **Google Chrome**
2. Select the **Manual** tab
3. Enter:
   - URL: your ngrok URL (e.g. `wss://phantomlike-xxxx.ngrok-free.app`)
   - Token: paste the token printed by the agent in Tab 4
4. Click **Connect**
5. Allow microphone access when prompted
6. Speak in Armenian — try these test questions:

```
Մելլաթ բանկի վարկերի տոկոսադրույքը որքա՞ն է
What deposits does Ameriabank offer?
Inecobank-ի մասնաճյուղերի հասցեները տվեք
Ո՞ր բանկն ունի ամենաբարձր ավանդի տոկոսը
```

### Option B — Console mode (no browser, text only)

```bash
source venv/bin/activate
python3 agent.py console
```

Type your question and press Enter. Useful for quick testing without the full voice setup.

### Generating a new token manually

If your token expires (tokens expire after 6 hours), generate a new one:

```bash
source venv/bin/activate
python3 -c "
from livekit.api import AccessToken, VideoGrants, RoomConfiguration, RoomAgentDispatch
import os
from dotenv import load_dotenv
load_dotenv()

token = (
    AccessToken(api_key=os.getenv('LIVEKIT_API_KEY', 'devkey'),
               api_secret=os.getenv('LIVEKIT_API_SECRET', 'secret'))
    .with_identity('user')
    .with_grants(VideoGrants(room_join=True, room='my-room'))
    .with_room_config(
        RoomConfiguration(
            agents=[RoomAgentDispatch(agent_name='armenian-bank-agent')]
        )
    )
    .to_jwt()
)
print(token)
"
```

---

## Adding a New Bank

The system is designed to scale. To add a new bank (e.g. ACBA Bank):

**Step 1** — Create 3 text files in `bank_data/`:
```
bank_data/acba_credits.txt
bank_data/acba_deposits.txt
bank_data/acba_branches.txt
```

Fill each file with the bank's information for that topic (copy the format from existing files).

**Step 2** — Add one line to `scraper.py` in the `BANK_NAMES` dictionary:
```python
BANK_NAMES = {
    "mellat": "Mellat Bank",
    "ameriabank": "Ameriabank",
    "inecobank": "Inecobank",
    "acba": "ACBA Bank",  # ← add this line
}
```

**Step 3** — Restart the agent. That's it — no other code changes needed.

---

## Guardrails & Safety

The agent enforces strict topic guardrails at the prompt level:

- **Allowed topics:** Credits/Loans, Deposits/Savings, Branch Locations
- **Blocked topics:** Everything else (weather, general knowledge, transfers, card services, etc.)
- **Out-of-scope response:** The agent politely redirects in Armenian and suggests contacting the bank directly
- **Unknown information:** If a question is within the allowed topics but the answer is not in the data, the agent says it doesn't have that information rather than guessing
- **Language:** The agent always responds in Armenian regardless of what language the user speaks

---

## Known Limitations

| Limitation | Explanation |
|---|---|
| Western Armenian TTS accent | Meta MMS-TTS uses Western Armenian dialect. No free Eastern Armenian TTS model currently exists. |
| Groq free tier token limit | 100,000 tokens/day on free tier. Each conversation uses ~5,000 tokens due to bank data in system prompt. Upgrade to Groq Dev tier or use a smaller model for more capacity. |
| ngrok tunnel required | Browsers require WSS (secure WebSocket) for microphone access. ngrok provides this for the local LiveKit server. A production deployment would use a proper domain with SSL. |
| Bank data is static | Data is manually maintained in text files. A production system would scrape bank websites automatically on a schedule. |
| No conversation memory | Each turn is independent. The agent does not remember previous turns in the conversation. |
