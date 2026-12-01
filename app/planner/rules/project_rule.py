from app.planner.models.plan import ExecutionPlan
from app.planner.models.step import Step
from app.planner.rules.base import BasePlanningRule


class ProjectRule(BasePlanningRule):
    """
    Planning rule for project-related commands.
    """

    @property
    def intents(self) -> list[str]:

        return [
            "open_project",
            "continue_project",
            "current_project",
            "project_next_task",
            "project_last_task",
            "project_notes",
        ]

    def expand(self, task: dict) -> ExecutionPlan:

        intent = task.get("intent")

        entities = task.get(
            "entities",
            {},
        )

        # -----------------------------------------
        # Open Project in Editor
        # -----------------------------------------

        if intent == "open_project":

            project = entities.get(
                "project",
                "",
            )

            return ExecutionPlan(
                goal=f"Open {project} in editor",
                steps=[
                    Step(
                        intent="open_project",
                        entities=entities,
                    )
                ],
            )

        # -----------------------------------------
        # Continue / Switch Project
        # -----------------------------------------

        if intent == "continue_project":

            project = entities.get(
                "project",
                "",
            )

            return ExecutionPlan(
                goal=f"Continue {project}",
                steps=[
                    Step(
                        intent="continue_project",
                        entities=entities,
                    )
                ],
            )

        # -----------------------------------------
        # Current Project
        # -----------------------------------------

        if intent == "current_project":

            return ExecutionPlan(
                goal="Get current project",
                steps=[
                    Step(
                        intent="current_project",
                        entities={},
                    )
                ],
            )

        # -----------------------------------------
        # Next Task
        # -----------------------------------------

        if intent == "project_next_task":

            return ExecutionPlan(
                goal="Get next project task",
                steps=[
                    Step(
                        intent="project_next_task",
                        entities={},
                    )
                ],
            )

        # -----------------------------------------
        # Last Task
        # -----------------------------------------

        if intent == "project_last_task":

            return ExecutionPlan(
                goal="Get last project task",
                steps=[
                    Step(
                        intent="project_last_task",
                        entities={},
                    )
                ],
            )

        # -----------------------------------------
        # Project Notes
        # -----------------------------------------

        if intent == "project_notes":

            return ExecutionPlan(
                goal="Get project notes",
                steps=[
                    Step(
                        intent="project_notes",
                        entities={},
                    )
                ],
            )

        # -----------------------------------------
        # Unknown
        # -----------------------------------------

        return ExecutionPlan(
            goal="Unknown project command",
            steps=[],
        )