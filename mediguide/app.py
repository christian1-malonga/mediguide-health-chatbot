"""Flask web app: a chat page and a small JSON API."""

from __future__ import annotations

import os
import secrets
import time
from collections import OrderedDict

from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request, session

from .assistant import LEVELS, Assistant, Conversation

MAX_CONVERSATIONS = 500
CONVERSATION_TTL = 60 * 60 * 2  # forget a conversation after 2 hours without activity


class ConversationStore:
    """Conversations kept in memory, keyed by a random id stored in the visitor's signed cookie."""

    def __init__(self):
        self._items: OrderedDict[str, tuple[float, Conversation]] = OrderedDict()

    def get(self, key: str) -> Conversation:
        now = time.time()
        for old_key in [k for k, (seen, _) in self._items.items() if now - seen > CONVERSATION_TTL]:
            del self._items[old_key]
        _, conversation = self._items.pop(key, (now, Conversation()))
        self._items[key] = (now, conversation)
        while len(self._items) > MAX_CONVERSATIONS:
            self._items.popitem(last=False)
        return conversation

    def reset(self, key: str) -> None:
        self._items.pop(key, None)


def create_app(assistant: Assistant | None = None) -> Flask:
    load_dotenv()
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=os.getenv("SECRET_KEY") or secrets.token_hex(32),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        MAX_CONTENT_LENGTH=16 * 1024,
    )
    app.extensions["assistant"] = assistant or Assistant()
    store = ConversationStore()

    def conversation() -> Conversation:
        if "cid" not in session:
            session["cid"] = secrets.token_urlsafe(16)
        return store.get(session["cid"])

    @app.get("/")
    def home():
        return render_template("index.html", levels=LEVELS, online=app.extensions["assistant"].online)

    @app.get("/api/health")
    def health():
        return jsonify(status="ok", mode="model" if app.extensions["assistant"].online else "offline")

    @app.post("/api/chat")
    def chat():
        data = request.get_json(silent=True) or {}
        message = str(data.get("message", "")).strip()
        if not message:
            return jsonify(error="Please type a question."), 400
        current = conversation()
        level = data.get("level")
        if level in LEVELS:
            current.level = level
        reply = app.extensions["assistant"].reply(current, message)
        return jsonify(reply=reply.text, source=reply.source, level=reply.level, topic=reply.topic)

    @app.post("/api/feedback")
    def feedback():
        data = request.get_json(silent=True) or {}
        value = data.get("feedback")
        if value not in ("too_easy", "too_hard", "just_right"):
            return jsonify(error="feedback must be too_easy, too_hard or just_right"), 400
        return jsonify(level=conversation().adjust(value))

    @app.post("/api/reset")
    def reset():
        if "cid" in session:
            store.reset(session["cid"])
        return jsonify(ok=True)

    return app
