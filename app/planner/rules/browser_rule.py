
from app.planner.models.plan import ExecutionPlan
from app.planner.models.step import Step
from app.planner.rules.base import BasePlanningRule


class BrowserRule(BasePlanningRule):

    @property
    def intents(self):
        return [
            "browser_open",
            "browser_search",
            "browser_close",
        ]

    def expand(self, task):

        entities = task.get("entities", {})
        intent = task["intent"]

        if intent == "browser_open":

            url = entities.get("url")

            if not url:
                return ExecutionPlan(
                    goal="Open website",
                    steps=[],
                )

            return ExecutionPlan(
                goal=f"Open {url}",
                steps=[
                    Step(
                        intent="browser_open",
                        entities={
                            "url": url,
                        },
                    )
                ],
            )

        return ExecutionPlan(
            goal=intent,
            steps=[
                Step(
                    intent=intent,
                    entities=entities,
                )
            ],
        )
