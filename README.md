# VoxCart 🛒🎙️

A browser-based AI voice agent for e-commerce customer support. Speak into your browser, Aria listens, reasons, and talks back — handling order lookups, product searches, cancellations, and return policy questions through natural voice conversation.

## What it does

VoxCart is a voice-first customer support agent for a mock e-commerce store. You speak into your browser, and Aria — the AI agent — handles your request in real time.

Aria can:
- Look up order status by order ID
- Search the product catalog by name or category
- Track shipments and estimated delivery dates
- Process order cancellations
- Answer return and refund policy questions
- Escalate to a human agent when needed

---

## Architecture

```
Browser (Web Speech API)
    ↓  speech transcript
FastAPI Backend
    ↓  text + conversation history
Google Gemini 2.0 Flash (LLM + tool calling)
    ↓  tool calls if needed
Tool Functions (order lookup, product search, etc.)
    ↓  tool results back to Gemini
    ↓  final text reply
gTTS (text-to-speech)
    ↓  audio response
Browser (plays audio)
```

The frontend and backend run locally. Gemini handles AI reasoning in the cloud.

---

## Tech stack

| Layer | Technology | Why |
|---|---|---|
| LLM | Google Gemini 2.0 Flash | Free tier, fast, solid function calling support |
| Backend | FastAPI + Python | Async, clean, easy to extend |
| Speech-to-Text | Web Speech API (Chrome) | No API key needed, runs in browser |
| Text-to-Speech | gTTS | Simple, free, no setup |
| Frontend | Vanilla JS + CSS | No build tools, single file |
| Data | Python dicts / JSON | Simple mock backend, no database needed |

---

## Project structure

```
voxcart/
├── .env                  # API keys (never committed)
├── .gitignore
├── store_data.py         # Mock product and order data
├── tools.py              # Tool functions (order lookup, search, etc.)
├── agent.py              # Gemini conversation loop with tool calling
├── tts.py                # Text-to-speech with gTTS
├── stt.py                # Microphone STT (used in local terminal mode)
├── server.py             # FastAPI backend
└── templates/
    └── index.html        # Browser voice UI
```

---

## Getting started

**1. Clone the repo**
```bash
git clone https://github.com/yourusername/voxcart.git
cd voxcart
```

**2. Install dependencies**
```bash
pip install fastapi uvicorn google-generativeai gTTS python-dotenv SpeechRecognition
```

**3. Add your Gemini API key**

Create a `.env` file in the root:
```
GEMINI_API_KEY=your_key_here
```
Get your key free at [aistudio.google.com](https://aistudio.google.com)

**4. Run the server**
```bash
uvicorn server:app --reload
```

**5. Open in Chrome**

Go to `http://localhost:8000` and click the microphone button to start talking to Aria.

> ⚠️ Use Google Chrome — the Web Speech API works best on Chrome.

---

## How the AI reasoning works

Gemini doesn't just reply with text — it decides when to call tools. When you say "where is my order?", Gemini identifies it needs to call `lookup_order()`, your code runs that function against the mock data, and the result is fed back to Gemini before it forms a reply. This is called **function calling** (or tool use).

Conversation history is maintained across turns using a session ID generated on page load, so Aria remembers context within a conversation — if you mention an order ID, you can refer to "that order" in the next message.

---

## What I learned building this

- How LLM tool calling / function calling works in practice
- Managing multi-turn conversation state across HTTP requests
- Wiring STT → LLM → TTS into a real-time pipeline
- Why latency matters differently in voice vs text interfaces
- How to build a production-style project from scratch end to end

---



---

## License

MIT
