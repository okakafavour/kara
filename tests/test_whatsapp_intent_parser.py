import pytest

from app.brain.rule_parser import RuleParser


@pytest.fixture
def parser():
    return RuleParser()


@pytest.mark.parametrize(
    "command, recipient, instruction, mode",
    [
        (
            "send my girlfriend a sweet good morning message",
            "my girlfriend",
            "a sweet good morning message",
            "compose",
        ),
        (
            "message Mum that I'll call her later",
            "Mum",
            "I'll call her later",
            "explicit",
        ),
        (
            "tell John I'm on my way",
            "John",
            "I'm on my way",
            "explicit",
        ),
        (
            "send a WhatsApp message to Sarah saying hello",
            "Sarah",
            "hello",
            "explicit",
        ),
        (
            "ask my girlfriend if she has eaten",
            "my girlfriend",
            "if she has eaten",
            "compose",
        ),
        (
            "ask John whether he received the payment",
            "John",
            "whether he received the payment",
            "compose",
        ),
        (
            "Send My New MTN Line a WhatsApp message saying Hi, this is a test message sent by Kara.",
            "My New MTN Line",
            "Hi, this is a test message sent by Kara.",
            "explicit",
        ),
    ],
)
def test_send_whatsapp_message(
    parser, command, recipient, instruction, mode
):
    result = parser.parse(command)

    assert result["intent"] == "send_whatsapp_message"
    assert result["entities"]["recipient"] == recipient
    assert result["entities"]["message_instruction"] == instruction
    assert result["entities"]["message_mode"] == mode
    assert result["entities"]["missing_fields"] == []


def test_incomplete_whatsapp_command(parser):
    result = parser.parse("send a WhatsApp message")

    assert result["intent"] == "send_whatsapp_message"
    assert result["entities"]["recipient"] is None
    assert result["entities"]["message_instruction"] is None
    assert set(result["entities"]["missing_fields"]) == {
        "recipient",
        "message_instruction",
    }


def test_missing_message_instruction(parser):
    result = parser.parse("send Mum a message")

    assert result["intent"] == "send_whatsapp_message"
    assert result["entities"]["recipient"] == "Mum"
    assert result["entities"]["message_instruction"] is None
    assert result["entities"]["missing_fields"] == [
        "message_instruction"
    ]


def test_unrelated_command_is_not_whatsapp(parser):
    result = parser.parse("launch Firefox")

    assert result["intent"] == "open_application"