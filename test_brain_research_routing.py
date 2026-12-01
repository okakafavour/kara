import unittest

from app.brain.brain import Brain
from app.brain.rule_parser import RuleParser


class UnexpectedLLMCall:
    def reason(self, command):
        raise AssertionError(
            "The LLM should not be called for explicit research commands."
        )


class TestBrainResearchRouting(unittest.TestCase):

    def setUp(self):
        # Avoid initializing the real LLM.
        self.brain = Brain.__new__(Brain)

        self.brain.rule_parser = RuleParser()
        self.brain.reasoner = UnexpectedLLMCall()

    def test_research_command_bypasses_llm(self):

        command = "Research how PostgreSQL handles transactions"

        result = self.brain.process(command)

        self.assertEqual(result["intent"], "research_search")

        self.assertEqual(
            result["entities"]["query"],
            command
        )

        self.assertEqual(result["text"], command)

    def test_comparison_command_bypasses_llm(self):

        command = "Compare Java and Go for backend development"

        result = self.brain.process(command)

        self.assertEqual(result["intent"], "research_search")

        self.assertEqual(
            result["entities"]["query"],
            command
        )

        self.assertEqual(result["text"], command)


if __name__ == "__main__":
    unittest.main()
