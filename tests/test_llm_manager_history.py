from app.llm.manager import LLMManager
from app.llm.models import LLMResponse


def test_manager_passes_conversation_history_to_client(monkeypatch):
    manager = LLMManager()
    captured = {}

    def fake_generate(request):
        captured["request"] = request
        return LLMResponse(success=True, content='{"intent": "unknown"}')

    monkeypatch.setattr(manager.client, "generate", fake_generate)

    history = [
        {"role": "user", "content": "Open Firefox"},
        {"role": "assistant", "content": "Firefox is open."},
    ]

    manager.ask(
        "Open it again",
        system_prompt="Test prompt",
        conversation_history=history,
    )

    request = captured["request"]

    assert request.prompt == "Open it again"
    assert request.conversation_history == history
    assert request.system_prompt == "Test prompt"


def test_manager_remains_compatible_without_history():
    manager = LLMManager()

    class FakeClient:
        def generate(self, request):
            self.request = request
            return LLMResponse(success=True, content="{}")

    fake_client = FakeClient()
    manager.client = fake_client

    manager.ask("Hello")

    assert fake_client.request.prompt == "Hello"
    assert fake_client.request.conversation_history == []
