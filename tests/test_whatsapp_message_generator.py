from unittest.mock import MagicMock

from app.skills.whatsapp.message_generator import (
    WhatsAppMessageGenerator,
)


def test_generator_returns_message_from_llm():
    manager = MagicMock()
    manager.ask.return_value.success = True
    manager.ask.return_value.content = "Hey, have you eaten today?"

    generator = WhatsAppMessageGenerator(manager=manager)

    result = generator.generate(
        instruction="Ask her if she has eaten.",
        original_command="Ask my girlfriend if she has eaten.",
    )

    assert result == "Hey, have you eaten today?"
    manager.ask.assert_called_once()


def test_generator_returns_none_when_llm_fails():
    manager = MagicMock()
    manager.ask.return_value.success = False

    generator = WhatsAppMessageGenerator(manager=manager)

    result = generator.generate(
        instruction="Ask her if she has eaten.",
        original_command="Ask my girlfriend if she has eaten.",
    )

    assert result is None


def test_generator_rejects_empty_llm_response():
    manager = MagicMock()
    manager.ask.return_value.success = True
    manager.ask.return_value.content = "   "

    generator = WhatsAppMessageGenerator(manager=manager)

    result = generator.generate(
        instruction="Write a greeting.",
        original_command="Send my girlfriend a greeting.",
    )

    assert result is None
