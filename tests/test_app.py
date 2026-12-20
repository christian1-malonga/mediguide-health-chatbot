from types import SimpleNamespace

import pytest

from mediguide import create_app
from mediguide.assistant import Assistant, Conversation
from mediguide import safety


class FakeClient:
    """Stands in for the OpenAI client so tests never call the network."""

    def __init__(self, text="Model answer.\nWhen to see a doctor: if it persists.", fail=False):
        self.calls = []
        self.fail = fail
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))
        self.text = text

    def _create(self, **kwargs):
        self.calls.append(kwargs)
        if self.fail:
            raise RuntimeError("API down")
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=self.text))])


@pytest.fixture
def offline_client():
    app = create_app(Assistant(api_key=""))
    app.testing = True
    return app.test_client()


def test_home_page_renders(offline_client):
    page = offline_client.get("/")
    assert page.status_code == 200
    assert b"MediGuide" in page.data and b"Offline mode" in page.data


def test_offline_answer_matches_topic_and_level(offline_client):
    data = offline_client.post("/api/chat", json={"message": "What are flu symptoms?", "level": "beginner"}).get_json()
    assert data["source"] == "offline" and data["topic"] == "flu"
    assert "When to see a doctor" in data["reply"]
    advanced = offline_client.post("/api/chat", json={"message": "flu treatment", "level": "advanced"}).get_json()
    assert "oseltamivir" in advanced["reply"]


def test_empty_message_is_rejected(offline_client):
    assert offline_client.post("/api/chat", json={"message": "  "}).status_code == 400


@pytest.mark.parametrize("text,level", [
    ("I have crushing chest pain", "emergency"),
    ("my friend can't breathe", "emergency"),
    ("I want to kill myself", "crisis"),
])
def test_red_flags_always_win(text, level):
    client = FakeClient()
    reply = Assistant(client=client).reply(Conversation(), text)
    assert reply.source == "safety" and reply.topic == level
    assert client.calls == []  # the model is never asked


def test_feedback_moves_level(offline_client):
    offline_client.post("/api/chat", json={"message": "hello", "level": "beginner"})
    assert offline_client.post("/api/feedback", json={"feedback": "too_easy"}).get_json()["level"] == "intermediate"
    assert offline_client.post("/api/feedback", json={"feedback": "too_hard"}).get_json()["level"] == "beginner"
    assert offline_client.post("/api/feedback", json={"feedback": "nope"}).status_code == 400


def test_model_gets_level_and_history():
    client = FakeClient()
    assistant = Assistant(client=client)
    conversation = Conversation(level="advanced")
    assert assistant.reply(conversation, "Explain diabetes").source == "model"
    assistant.reply(conversation, "And treatment?")
    last = client.calls[-1]["messages"]
    assert "advanced" in last[0]["content"]
    assert [m["content"] for m in last[1:]] == ["Explain diabetes", client.text, "And treatment?"]


def test_model_failure_falls_back_offline():
    reply = Assistant(client=FakeClient(fail=True)).reply(Conversation(), "How do I treat a cold?")
    assert reply.source == "offline" and reply.topic == "cold"


def test_safety_check_ok_for_normal_question():
    assert safety.check("How much water should I drink?").level == "ok"
