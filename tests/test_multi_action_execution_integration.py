
from unittest.mock import Mock

from app.execution.engine import ExecutionEngine
from app.execution.models.action_result import ActionResult
from app.planner.planner import Planner
from app.response.formatter import ResponseFormatter



class FakeSkill:

    def __init__(self, intent, result, execution_order):
        self.intent = intent
        self.result = result
        self.execution_order = execution_order

    def execute(self, task):
        self.execution_order.append(self.intent)
        return self.result


class FakeSkillManager:

    def __init__(self):
        self.execution_order = []

        self.skills = {
            "open_application": FakeSkill(
                "open_application",
                ActionResult(
                    action="open_application",
                    success=True,
                    payload={"application": "Firefox"},
                ),
                self.execution_order,
            ),

            "temperature_status": FakeSkill(
                "temperature_status",
                ActionResult(
                    action="temperature_status",
                    success=True,
                    payload={
                        "sensors": [
                            {
                                "label": "CPU",
                                "temperature": 55.0,
                            }
                        ]
                    },
                ),
                self.execution_order,
            ),
        }

    def find_skill(self, intent):
        return self.skills.get(intent)



def test_multi_action_execution_pipeline():
    tasks = [
        {
            "intent": "open_application",
            "entities": {"application": "Firefox"},
        },
        {
            "intent": "temperature_status",
            "entities": {},
        },
    ]

    # 1. Real planner
    planner = Planner()

    plan = planner.create_plan({
        "intent": "multi_action",
        "tasks": tasks,
        "text": "Open Firefox and check my laptop temperature",
    })

    assert [step.intent for step in plan.steps] == [
        "open_application",
        "temperature_status",
    ]

    # 2. Real execution engine with controlled fake skills
    session = Mock()
    skill_manager = FakeSkillManager()

    engine = ExecutionEngine(
        skill_manager=skill_manager,
        context=None,
        session=session,
    )

    results = engine.execute(plan)

    assert skill_manager.execution_order == [
        "open_application",
        "temperature_status",
    ]

    assert len(results) == 2
    assert all(result.success for result in results)
    assert plan.completed is True

    # 3. Real response formatter
    formatter = ResponseFormatter()
    response = formatter.format(results)

    assert "Opened Firefox." in response
    assert "CPU: 55.0°C" in response
    assert "2 completed" in response

    session.application_started.assert_called_once_with("Firefox")

    print("\nIntegration response:")
    print(response)
