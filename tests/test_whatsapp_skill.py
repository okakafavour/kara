from unittest.mock import MagicMock

from app.execution.models.action_result import ActionResult
from app.skills.whatsapp.contact_matcher import (
    ContactMatchResult,
    ContactMatchStatus,
)
from app.skills.whatsapp.skill import WhatsAppSkill


def make_skill(status=ContactMatchStatus.FOUND):
    resolver = MagicMock()
    generator = MagicMock()

    if status == ContactMatchStatus.FOUND:
        resolver.resolve.return_value = ContactMatchResult(
            status=ContactMatchStatus.FOUND,
            contact_name="Blonda",
        )

    elif status == ContactMatchStatus.AMBIGUOUS:
        resolver.resolve.return_value = ContactMatchResult(
            status=ContactMatchStatus.AMBIGUOUS,
            candidates=("Blonda", "Blonda Wife"),
        )

    else:
        resolver.resolve.return_value = ContactMatchResult(
            status=ContactMatchStatus.NOT_FOUND,
        )

    generator.generate.return_value = "Hey, have you eaten today?"

    skill = WhatsAppSkill(
        contact_resolver=resolver,
        message_generator=generator,
    )

    return skill, resolver, generator


def test_skill_supports_whatsapp_intent():
    skill, _, _ = make_skill()

    assert skill.can_handle({
        "intent": "send_whatsapp_message"
    })


def test_skill_rejects_unrelated_intent():
    skill, _, _ = make_skill()

    assert not skill.can_handle({
        "intent": "open_application"
    })


def test_skill_rejects_missing_recipient():
    skill, resolver, generator = make_skill()

    result = skill.execute({
        "intent": "send_whatsapp_message",
        "entities": {
            "recipient": None,
            "message_instruction": "Hello",
            "missing_fields": ["recipient"],
        },
    })

    assert isinstance(result, ActionResult)
    assert not result.success
    assert result.error == "missing_recipient"
    resolver.resolve.assert_not_called()
    generator.generate.assert_not_called()


def test_skill_rejects_missing_instruction():
    skill, resolver, generator = make_skill()

    result = skill.execute({
        "intent": "send_whatsapp_message",
        "entities": {
            "recipient": "Mum",
            "message_instruction": None,
            "missing_fields": ["message_instruction"],
        },
    })

    assert not result.success
    assert result.error == "missing_message_instruction"
    resolver.resolve.assert_not_called()
    generator.generate.assert_not_called()


def test_skill_rejects_ambiguous_contact():
    skill, resolver, generator = make_skill(
        ContactMatchStatus.AMBIGUOUS
    )

    result = skill.execute({
        "intent": "send_whatsapp_message",
        "entities": {
            "recipient": "Blond",
            "message_instruction": "Hello",
            "message_mode": "explicit",
        },
    })

    assert not result.success
    assert result.error == "ambiguous_recipient"
    assert result.payload["candidates"] == [
        "Blonda",
        "Blonda Wife",
    ]
    generator.generate.assert_not_called()


def test_skill_rejects_unknown_contact():
    skill, _, generator = make_skill(
        ContactMatchStatus.NOT_FOUND
    )

    result = skill.execute({
        "intent": "send_whatsapp_message",
        "entities": {
            "recipient": "Sarah",
            "message_instruction": "Hello",
            "message_mode": "explicit",
        },
    })

    assert not result.success
    assert result.error == "recipient_not_found"
    generator.generate.assert_not_called()


def test_explicit_message_is_preserved():
    skill, resolver, generator = make_skill()
    generator.generate.return_value = "I'll call you tomorrow."

    result = skill.execute({
        "intent": "send_whatsapp_message",
        "entities": {
            "recipient": "Blonda",
            "message_instruction": "I'll call you tomorrow.",
            "message_mode": "explicit",
        },
    })

    generator.generate.assert_called_once_with(
        instruction="I'll call you tomorrow.",
        original_command=None,
        preserve_explicit_text=True,
    )

    assert result.success
    assert result.payload["recipient"] == "Blonda"
    assert result.payload["message"] == "I'll call you tomorrow."
    assert result.payload["requires_approval"] is True


def test_compose_message_uses_generator():
    skill, _, generator = make_skill()

    result = skill.execute({
        "intent": "send_whatsapp_message",
        "text": "Ask my girlfriend if she has eaten.",
        "entities": {
            "recipient": "my girlfriend",
            "message_instruction": "if she has eaten",
            "message_mode": "compose",
        },
    })

    generator.generate.assert_called_once_with(
        instruction="if she has eaten",
        original_command="Ask my girlfriend if she has eaten.",
        preserve_explicit_text=False,
    )

    assert result.success
    assert result.payload["recipient"] == "Blonda"
    assert result.payload["message"] == "Hey, have you eaten today?"
    assert result.payload["requires_approval"] is True


def test_skill_handles_generation_failure():
    skill, _, generator = make_skill()
    generator.generate.return_value = None

    result = skill.execute({
        "intent": "send_whatsapp_message",
        "entities": {
            "recipient": "Blonda",
            "message_instruction": "Write a greeting.",
            "message_mode": "compose",
        },
    })

    assert not result.success
    assert result.error == "message_generation_failed"


def test_skill_can_be_created_without_arguments():
    skill = WhatsAppSkill()

    assert skill.name == "WhatsApp"
    assert "send_whatsapp_message" in skill.intents

def test_default_skill_creates_whatsapp_browser():
    skill = WhatsAppSkill()

    assert skill.browser is not None
    assert skill.contact_resolver.browser is skill.browser
    assert skill.browser.context is None