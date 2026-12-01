
from app.planner.models.plan import ExecutionPlan
from app.planner.models.step import Step
from app.planner.rules.base import BasePlanningRule


class FileNavigationRule(BasePlanningRule):

    @property
    def intents(self):
        return [
            "open_file",
            "open_folder",
            "find_file",
        ]

    def expand(self, task):
        intent = task.get("intent")
        entities = task.get("entities", {})

        descriptions = {
            "open_file": f"Open {entities.get('file', 'file')}",
            "open_folder": f"Open {entities.get('folder', 'folder')}",
            "find_file": f"Find {entities.get('file', 'file')}",
        }

        return ExecutionPlan(
            goal=descriptions.get(
                intent,
                "File navigation",
            ),
            steps=[
                Step(
                    intent=intent,
                    entities=entities,
                )
            ],
        )
