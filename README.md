<div align="center">

# ✚ MediGuide

**A health-information assistant that explains things at *your* level — beginner, intermediate or advanced.**

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-3-000000?logo=flask&logoColor=white)
![OpenAI](https://img.shields.io/badge/OpenAI-optional-412991?logo=openai&logoColor=white)
![Tests](https://img.shields.io/badge/tests-10%20passing-brightgreen)
![License](https://img.shields.io/badge/license-MIT-blue)

<img src="docs/screenshot.jpg" alt="MediGuide answering a flu question and flagging a chest-pain emergency" width="720">

</div>

---

## Why

The same medical answer does not suit everyone: a first-year student, a caregiver and a nurse need different words.
MediGuide lets the reader pick a level, and adjusts automatically when they press **Too hard** or **Too easy**.
It is built to be safe first: emergencies and crisis messages are detected before anything else and answered with
clear instructions to get help.

## Features

| | |
|---|---|
| 🎚️ **Three reading levels** | Beginner (plain words), intermediate (terms explained), advanced (clinical detail). |
| 🔁 **Feedback loop** | “Too hard / Too easy” moves the conversation one level down or up. |
| 🚨 **Safety first** | Red-flag phrases (chest pain, can't breathe, stroke signs, overdose, suicidal thoughts…) bypass the AI and return emergency or crisis guidance. |
| 🤖 **AI or offline** | With an `OPENAI_API_KEY` answers come from the model; without one — or if the API fails — a curated offline knowledge base of 14 topics answers instead. |
| 💬 **Conversation memory** | Each visitor gets a private conversation (signed cookie, kept in memory for 2 hours). |
| 🎙️ **Voice mode** | Optional `voice.py`: speak your question, hear the answer. |
| ✅ **Tested** | 10 pytest tests, the model is mocked — no network needed. |

## Quick start

```bash
git clone https://github.com/christian1-malonga/HealthCareChatbotOfficial.git
cd HealthCareChatbotOfficial
python -m venv .venv
.venv\Scripts\activate          # macOS / Linux: source .venv/bin/activate
pip install -r requirements.txt
python run.py                   # → http://127.0.0.1:5001
```

It works immediately in **offline mode**. To use the language model, copy `.env.example` to `.env` and set `OPENAI_API_KEY`.

```bash
# voice mode (needs a microphone)
pip install -r requirements-voice.txt
python voice.py

# tests
pip install -r requirements-dev.txt
pytest
```

## How it works

```
message ──► safety.check() ──► emergency / crisis? ──► fixed guidance (never sent to the model)
                 │
                 └─ ok ──► OpenAI (system prompt tuned to the level, last 12 messages)
                                 │
                                 └─ no key / API error ──► offline knowledge base (keyword matching)
```

## Project structure

```
mediguide/
├── app.py           Flask app factory and JSON API
├── assistant.py     levels, conversation memory, model + offline fallback
├── safety.py        emergency and crisis detection
├── knowledge.py     offline topic matching
├── data/topics.json 14 topics × 3 levels, each with “when to see a doctor”
├── templates/       chat page
└── static/          styles and front-end logic
tests/               pytest suite
run.py               local server
voice.py             optional speech interface
```

## API

| Method | Route | Body | Returns |
|---|---|---|---|
| `POST` | `/api/chat` | `{ "message": "...", "level": "beginner" }` | `{ reply, source, level, topic }` |
| `POST` | `/api/feedback` | `{ "feedback": "too_easy" \| "too_hard" }` | `{ level }` |
| `POST` | `/api/reset` | — | `{ ok }` |
| `GET` | `/api/health` | — | `{ status, mode }` |

## Deployment

A `Procfile` is included for Heroku-style hosts (`gunicorn "mediguide:create_app()"`). Set `SECRET_KEY` and, optionally,
`OPENAI_API_KEY` as environment variables — never commit them.

## Disclaimer

MediGuide provides general health information for education only. It is **not** a substitute for professional medical
advice, diagnosis or treatment. In an emergency, call your local emergency number.

## Author

**Christian Malonga** — [@christian1-malonga](https://github.com/christian1-malonga)

Released under the [MIT License](LICENSE).
