
from app.brain.brain import Brain


def make_brain():
    brain = Brain()
    return brain


def test_single_action_keeps_existing_format(monkeypatch):
    brain = make_brain()

    monkeypatch.setattr(
        brain.rule_parser,
        "parse",
        lambda command: {
            "intent": "open_application",
            "entities": {"application": "firefox"},
        },
    )

    result = brain.process("open firefox")

    assert result == {
        "intent": "open_application",
        "entities": {"application": "firefox"},
        "text": "open firefox",
    }


def test_multiple_actions_preserve_order(monkeypatch):
    brain = make_brain()

    command = "Open Firefox and check my laptop temperature"

    monkeypatch.setattr(
        brain.rule_parser,
        "parse",
        lambda command: {
            "intent": "unknown",
            "entities": {},
        },
    )

    monkeypatch.setattr(
        brain.reasoner,
        "reason",
        lambda command: {
            "tasks": [
                {
                    "intent": "open_application",
                    "entities": {"application": "firefox"},
                },
                {
                    "intent": "temperature_status",
                    "entities": {},
                },
            ]
        },
    )

    result = brain.process(command)

    assert result["intent"] == "multi_action"
    assert len(result["tasks"]) == 2

    assert result["tasks"][0]["intent"] == "open_application"
    assert result["tasks"][1]["intent"] == "temperature_status"

    assert result["text"] == command


def test_unknown_command_keeps_existing_format(monkeypatch):
    brain = make_brain()

    monkeypatch.setattr(
        brain.rule_parser,
        "parse",
        lambda command: {
            "intent": "unknown",
            "entities": {},
        },
    )

    monkeypatch.setattr(
        brain.reasoner,
        "reason",
        lambda command: {
            "intent": "unknown",
            "entities": {},
        },
    )

    result = brain.process("do something unsupported")

    assert result == {
        "intent": "unknown",
        "entities": {},
        "text": "do something unsupported",
    }

def test_compound_command_is_sent_to_reasoner(monkeypatch):
    brain = make_brain()

    command = "Kara abeg, open Firefox and check my laptop temperature"

    # RuleParser recognises only the temperature action.
    monkeypatch.setattr(
        brain.rule_parser,
        "parse",
        lambda command: {
            "intent": "temperature_status",
            "entities": {},
        },
    )

    reasoner_calls = []

    def fake_reasoner(command):
        reasoner_calls.append(command)

        return {
            "tasks": [
                {
                    "intent": "open_application",
                    "entities": {"application": "Firefox"},
                },
                {
                    "intent": "temperature_status",
                    "entities": {},
                },
            ]
        }

    monkeypatch.setattr(
        brain.reasoner,
        "reason",
        fake_reasoner,
    )

    result = brain.process(command)

    assert reasoner_calls == [command]
    assert result["intent"] == "multi_action"
    assert len(result["tasks"]) == 2


def test_single_action_with_and_can_remain_single(monkeypatch):
    brain = make_brain()

    command = "Compare iPhone 12 and iPhone 13"

    monkeypatch.setattr(
        brain.rule_parser,
        "parse",
        lambda command: {
            "intent": "browser_search",
            "entities": {"query": command},
        },
    )

    monkeypatch.setattr(
        brain.reasoner,
        "reason",
        lambda command: {
            "intent": "browser_search",
            "entities": {"query": command},
        },
    )

    result = brain.process(command)

    assert result["intent"] == "browser_search"
    assert result["entities"]["query"] == command

def test_shared_action_verb_with_multiple_targets_uses_reasoner(monkeypatch):
    brain = make_brain()

    command = "cara, please check my battery and memory"

    reasoner_calls = []

    def fake_reasoner(received_command):
        reasoner_calls.append(received_command)

        return {
            "tasks": [
                {
                    "intent": "battery_status",
                    "entities": {},
                },
                {
                    "intent": "memory_status",
                    "entities": {},
                },
            ]
        }

    monkeypatch.setattr(
        brain.reasoner,
        "reason",
        fake_reasoner,
    )

    result = brain.process(command)

    assert reasoner_calls == [command]
    assert result["intent"] == "multi_action"
    assert [
        task["intent"] for task in result["tasks"]
    ] == [
        "battery_status",
        "memory_status",
    ]


def test_shared_action_targets_route_to_reasoner():
    brain = make_brain()

    commands = [
        "check my battery and memory",
        "check my cpu and memory usage",
        "check my cpu and temperature",
    ]

    for command in commands:
        assert brain._might_be_compound(command) is True


def test_comparison_does_not_require_compound_routing():
    brain = make_brain()

    assert brain._might_be_compound(
        "compare iPhone 12 and iPhone 13"
    ) is False


def test_independent_actions_still_route_to_reasoner():
    brain = make_brain()

    assert brain._might_be_compound(
        "open Firefox and check my laptop temperature"
    ) is True


def test_shared_action_routing_does_not_depend_on_repeated_verb():
    brain = make_brain()

    assert brain._might_be_compound(
        "check my battery and memory"
    ) is True
