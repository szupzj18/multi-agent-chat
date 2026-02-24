# Multi-Agent Group Chat CLI

Chat with multiple AI models simultaneously in a unified group-chat interface.
Models share context and can cross-verify each other's responses.

## Setup

```bash
cd multi-agent-chat
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Copy `.env.example` to `.env` and fill in your API keys:

```bash
cp .env.example .env
```

## Usage

```bash
python main.py
```

### Commands

| Command | Description |
|---|---|
| *(just type)* | Broadcast to all models — they all respond concurrently |
| `@claude ...` | Direct a message to a specific model (gpt, claude, gemini) |
| `/verify` | Cross-verify the last response with the other models |
| `/clear` | Clear conversation history |
| `/models` | Show active models |
| `/help` | Show help |
| `/quit` | Exit |

### Example session

```
You > What are the pros and cons of Rust vs Go for CLI tools?
# → GPT-4o, Claude, and Gemini all respond simultaneously

You > @claude Can you elaborate on the memory safety point?
# → Only Claude responds, but sees the full group context

You > /verify
# → GPT-4o and Gemini review Claude's response for accuracy
```
