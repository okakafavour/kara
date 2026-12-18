from app.brain.brain import Brain
from app.brain.llm_reasoner import LLMReasoner
from app.skills.manager import SkillManager
from app.skills.research.research_skill import ResearchSkill
from app.skills.whatsapp.skill import WhatsAppSkill


class FakeLLMManager:
    def ask(self, *args, **kwargs):
        pass


def test_research_skill_uses_injected_manager():
    manager = FakeLLMManager()
    skill = ResearchSkill(llm_manager=manager)

    assert skill.summarizer.manager is manager
    assert skill.validator.claim_evidence_validator.manager is manager


def test_whatsapp_skill_uses_injected_manager():
    manager = FakeLLMManager()
    skill = WhatsAppSkill(llm_manager=manager)

    assert skill.message_generator.manager is manager


def test_skill_manager_passes_shared_manager_to_llm_skills():
    manager = FakeLLMManager()
    skill_manager = SkillManager(llm_manager=manager)

    research = skill_manager.find_skill("research_search")
    whatsapp = skill_manager.find_skill("send_whatsapp_message")

    assert research.summarizer.manager is manager
    assert research.validator.claim_evidence_validator.manager is manager
    assert whatsapp.message_generator.manager is manager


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