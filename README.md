<div align="center">

# MediGuide

**Adaptive health-information assistant that explains medicine at the reader's level, with a safety layer that runs before any language model.**

Three reading levels · Feedback-driven adaptation · Deterministic red-flag triage · LLM with offline fallback

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![Flask](https://img.shields.io/badge/Flask-3-000000?style=flat-square&logo=flask&logoColor=white)](https://flask.palletsprojects.com/)
[![LLM](https://img.shields.io/badge/LLM-OpenAI%20(optional)-412991?style=flat-square&logo=openai&logoColor=white)](#configuration)
[![Offline mode](https://img.shields.io/badge/offline%20mode-built%20in-6E7781?style=flat-square)](#answer-generation)
[![Tests](https://img.shields.io/badge/tests-10%20passing-2EA44F?style=flat-square)](#testing)
[![License](https://img.shields.io/badge/license-MIT-0A66C2?style=flat-square)](LICENSE)

[Overview](#overview) · [Architecture](#architecture) · [Safety](#safety-layer) · [Quick start](#quick-start) · [API](#api-reference) · [Testing](#testing) · [Deployment](#deployment)

<img src="docs/screenshot.jpg" alt="MediGuide answering a flu question and flagging a chest-pain emergency" width="720">

</div>

---

## Overview

A first-year student, a family caregiver and a nurse asking the same health question need three different answers.
MediGuide lets the reader choose a reading level and adapts the conversation when they signal that an explanation was
too hard or too easy.

The system is designed **safety-first**: messages that indicate a medical emergency or a mental-health crisis are
detected deterministically and answered with fixed guidance. They are never forwarded to the language model, so the
most critical responses do not depend on model behaviour.

> [!IMPORTANT]
> MediGuide provides general health information for education only. It is not a substitute for professional medical
> advice, diagnosis or treatment. In an emergency, call your local emergency number.

## Key capabilities

| Capability | Description |
|---|---|
| Reading levels | Beginner (plain language), intermediate (terms explained), advanced (clinical detail) |
| Adaptive difficulty | "Too hard" and "Too easy" feedback moves the conversation one level down or up |
| Red-flag triage | Chest pain, breathing difficulty, stroke signs, severe bleeding, overdose and suicidal ideation bypass the model entirely |
| Graceful degradation | Without an API key, or if the provider fails, a curated offline knowledge base answers instead |
| Conversation memory | Per-visitor history behind a signed session cookie; the last 12 messages are sent to the model |
| Voice interface | Optional speech-to-text and text-to-speech client (`voice.py`) |

## Architecture

```mermaid
flowchart TB
    U[User message and reading level] --> S{Safety layer<br/>red-flag patterns}
    S -- emergency or crisis --> G[Fixed guidance<br/>never sent to the model]
    S -- safe --> K{API key configured?}
    K -- yes --> M[Language model<br/>level-specific system prompt,<br/>last 12 messages]
    K -- no --> O[Offline knowledge base<br/>14 topics x 3 levels]
    M -- provider error --> O
    M --> R[Reply with source label]
    O --> R
    G --> R
    F[Too hard / Too easy] --> L[Level adjustment] --> U
```

| Component | Responsibility |
|---|---|
| `mediguide/safety.py` | Deterministic detection of emergencies and crisis language |
| `mediguide/assistant.py` | Level management, conversation memory, model call and offline fallback |
| `mediguide/knowledge.py` | Keyword-based topic matching for offline answers |
| `mediguide/data/topics.json` | 14 health topics written at three levels, each with "when to see a doctor" guidance |
| `mediguide/app.py` | Flask application factory and JSON API |
| `voice.py` | Optional voice client |

## Safety layer

Every message passes through `safety.check()` before any other processing.

| Category | Examples of detected signals | Response |
|---|---|---|
| Mental-health crisis | Suicidal thoughts, self-harm | Crisis guidance and encouragement to contact a helpline or a trusted person |
| Medical emergency | Chest pain, cannot breathe, stroke signs, severe bleeding, overdose | Call emergency services now |

Design choices:

- **Deterministic, not generative.** Emergency responses are fixed text, reviewed once and identical every time.
- **Precedence.** Red flags win at every reading level and regardless of conversation history.
- **Isolation.** Flagged messages are not sent to the external provider.

## Answer generation

| Source | When it is used | Behaviour |
|---|---|---|
| `safety` | A red flag is detected | Fixed guidance |
| `model` | An API key is configured and the provider responds | Level-specific system prompt, temperature 0.3, maximum 400 tokens |
| `offline` | No API key, or any provider error | Best-matching topic from the knowledge base at the requested level |

Each reply carries its `source`, so the interface and the logs always show where an answer came from.

## Quick start

```bash
git clone https://github.com/christian1-malonga/HealthCareChatbotOfficial.git
cd HealthCareChatbotOfficial
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python run.py                      # http://127.0.0.1:5001
```

The application works immediately in offline mode.

### Configuration

Copy `.env.example` to `.env` and set the variables you need.

| Variable | Required | Default | Description |
|---|---|---|---|
| `SECRET_KEY` | In production | Random key generated at start-up | Signs session cookies; set a fixed value so sessions survive restarts |
| `OPENAI_API_KEY` | No | none | Enables model-generated answers |
| `OPENAI_MODEL` | No | `gpt-4o-mini` | Model used when a key is present |
| `PORT` | No | `5001` | Development server port |

### Voice mode

```bash
pip install -r requirements-voice.txt
python voice.py
```

## API reference

| Method | Endpoint | Request body | Response |
|---|---|---|---|
| `POST` | `/api/chat` | `{ "message": "...", "level": "beginner" }` | `{ reply, source, level, topic }` |
| `POST` | `/api/feedback` | `{ "feedback": "too_easy" }` or `"too_hard"` | `{ level }` |
| `POST` | `/api/reset` | none | `{ ok }` |
| `GET` | `/api/health` | none | `{ status, mode }` |

## Testing

```bash
pip install -r requirements-dev.txt
pytest
```

The language model is mocked, so the suite runs without network access or API keys.

| Area | Verified behaviour |
|---|---|
| Interface | The chat page renders |
| Offline answers | Topic matching returns the text written for the requested level |
| Validation | Empty messages are rejected |
| Safety | Red flags take precedence at every level (parametrised cases) |
| Adaptation | Feedback moves the level up and down within bounds |
| Model integration | The model receives the level-specific prompt and the conversation history |
| Resilience | A provider failure falls back to the offline knowledge base |

## Project structure

```
HealthCareChatbotOfficial/
├── mediguide/
│   ├── app.py              Flask application factory and API
│   ├── assistant.py        Levels, memory, model call and fallback
│   ├── safety.py           Emergency and crisis detection
│   ├── knowledge.py        Offline topic matching
│   ├── data/topics.json    Knowledge base (14 topics x 3 levels)
│   ├── templates/          Chat page
│   └── static/             Styles and client logic
├── tests/                  Test suite
├── run.py                  Development server
├── voice.py                Optional voice client
└── Procfile                Production entry point
```

## Deployment

A `Procfile` is provided for platforms such as Heroku or Render:

```
web: gunicorn "mediguide:create_app()"
```

Set `SECRET_KEY`, and optionally `OPENAI_API_KEY`, as environment variables on the host. Secrets are never committed.

## Roadmap

- [ ] Retrieval over vetted sources (for example NHS or WHO pages) with citations in every answer
- [ ] Locale-aware emergency numbers
- [ ] Multilingual support, starting with French
- [ ] Clinician review workflow for the offline knowledge base

## License

Released under the [MIT License](LICENSE).

## Author

**Christian Malonga** — AI Engineer · [GitHub](https://github.com/christian1-malonga)
