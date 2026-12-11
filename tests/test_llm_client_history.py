from app.llm.client import LLMClient
from app.llm.models import LLMRequest


def test_client_sends_conversation_history_before_current_prompt(monkeypatch):
    client = LLMClient()
    captured = {}

    def fake_chat(**kwargs):
        captured.update(kwargs)
        return {
            "message": {
                "content": '{"intent": "open_application", "entities": {}}'
            }
        }

    monkeypatch.setattr(client.client, "chat", fake_chat)

    request = LLMRequest(
        prompt="Open Firefox again",
        system_prompt="Test system prompt",
        conversation_history=[
            {"role": "user", "content": "Open Firefox"},
            {"role": "assistant", "content": "Firefox is open."},
        ],
    )

    response = client.generate(request)

    assert response.success is True
    assert captured["messages"] == [
        {"role": "system", "content": "Test system prompt"},
        {"role": "user", "content": "Open Firefox"},
        {"role": "assistant", "content": "Firefox is open."},
        {"role": "user", "content": "Open Firefox again"},
    ]


def test_client_works_without_conversation_history(monkeypatch):
    client = LLMClient()
    captured = {}

    def fake_chat(**kwargs):
        captured.update(kwargs)
        return {"message": {"content": '{"intent": "unknown"}'}}

    monkeypatch.setattr(client.client, "chat", fake_chat)

    request = LLMRequest(
        prompt="Hello",
        system_prompt="Test system prompt",
    )

    response = client.generate(request)

    assert response.success is True
    assert captured["messages"] == [
        {"role": "system", "content": "Test system prompt"},
        {"role": "user", "content": "Hello"},
    ]
