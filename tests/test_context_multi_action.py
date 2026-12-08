
from app.context.resolver import ContextResolver


class FakeSession:
    def current_workspace(self):
        return "OrderDesk"


def test_resolves_each_action_independently():
    resolver = ContextResolver(session=FakeSession())

    tasks = [
        {
            "intent": "open_application",
            "entities": {"application": "firefox"},
        },
        {
            "intent": "unknown",
            "entities": {},
            "text": "go to github",
        },
    ]

    resolved = [
        resolver.resolve(task)
        for task in tasks
    ]

    assert resolved[0]["intent"] == "open_application"

    assert resolved[1]["intent"] == "browser_open"
    assert resolved[1]["entities"]["url"] == "https://github.com"


def test_resolves_context_dependent_workspace_action():
    resolver = ContextResolver(session=FakeSession())

    tasks = [
        {
            "intent": "unknown",
            "entities": {},
            "text": "continue working",
        },
    ]

    resolved = [
        resolver.resolve(task)
        for task in tasks
    ]

    assert resolved[0]["intent"] == "start_workspace"
    assert resolved[0]["entities"]["workspace"] == "OrderDesk"

