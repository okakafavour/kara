from app.brain.brain import Brain
from app.brain.llm_reasoner import LLMReasoner


class FakeLLMManager:
    def ask(self, *args, **kwargs):
        pass


def test_brain_passes_injected_manager_to_reasoner():
    manager = FakeLLMManager()

    brain = Brain(llm_manager=manager)

    assert brain.reasoner.manager is manager


def test_reasoner_accepts_injected_manager():
    manager = FakeLLMManager()

    reasoner = LLMReasoner(manager=manager)

    assert reasoner.manager is manager


def test_brain_creates_default_manager_when_none_is_injected():
    brain = Brain()

    assert brain.reasoner.manager is not None


def test_reasoner_creates_default_manager_when_none_is_injected():
    reasoner = LLMReasoner()

    assert reasoner.manager is not None
