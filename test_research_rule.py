import unittest

from app.planner.registry import PlannerRegistry
from app.planner.goal_planner import GoalPlanner


class TestResearchRule(unittest.TestCase):

    def setUp(self):
        self.registry = PlannerRegistry()
        self.planner = GoalPlanner()

    def test_research_rule_is_discovered(self):

        rule = self.registry.get_rule("research_search")

        self.assertIsNotNone(rule)

    def test_research_task_creates_one_step(self):

        query = "Research how PostgreSQL handles transactions"

        plan = self.planner.expand({
            "intent": "research_search",
            "entities": {
                "query": query,
            },
        })

        self.assertEqual(len(plan.steps), 1)
        self.assertEqual(plan.steps[0].intent, "research_search")
        self.assertEqual(plan.steps[0].entities["query"], query)

    def test_missing_query_creates_empty_plan(self):

        plan = self.planner.expand({
            "intent": "research_search",
            "entities": {},
        })

        self.assertEqual(plan.goal, "Research topic")
        self.assertEqual(plan.steps, [])


if __name__ == "__main__":
    unittest.main()
