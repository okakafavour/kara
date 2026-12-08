
from rich.console import Console

from app.planner.goal_planner import GoalPlanner
from app.planner.models.plan import ExecutionPlan


console = Console()


class Planner:
    def __init__(self):
        console.log("[green]Planner initialized[/green]")
        self.goal_planner = GoalPlanner()

    def create_plan(self, task: dict) -> ExecutionPlan:
        # Handle compound requests.
        if task.get("intent") == "multi_action":
            tasks = task.get("tasks")

            if not isinstance(tasks, list) or len(tasks) < 2:
                raise ValueError("Invalid multi-action task.")

            combined_steps = []
            goals = []

            for item in tasks:
                if not isinstance(item, dict):
                    raise ValueError("Invalid action in multi-action task.")

                plan = self.goal_planner.expand(item)

                if not isinstance(plan, ExecutionPlan):
                    raise ValueError(
                        f"Could not create plan for: {item.get('intent')}"
                    )

                combined_steps.extend(plan.steps)

                if plan.goal:
                    goals.append(plan.goal)

            if not combined_steps:
                raise ValueError("Multi-action plan contains no steps.")

            return ExecutionPlan(
                goal=" then ".join(goals),
                steps=combined_steps,
            )

        # Preserve existing single-action behaviour.
        return self.goal_planner.expand(task)
