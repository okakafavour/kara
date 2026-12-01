from app.planner.models.plan import ExecutionPlan
from app.planner.models.step import Step
from app.planner.rules.base import BasePlanningRule


class ResearchRule(BasePlanningRule):

    @property
    def intents(self):
        return ["research_search"]

    def expand(self, task):

        entities = task.get("entities", {})
        query = (
            entities.get("query")
            or entities.get("search_query")
            or entities.get("topic")
        )

        if not query:
            return ExecutionPlan(
                goal="Research topic",
                steps=[],
            )

        return ExecutionPlan(
            goal=f"Research: {query}",
            steps=[
                Step(
                    intent="research_search",
                    entities={
                        "query": query,
                    },
                )
            ],
        )
