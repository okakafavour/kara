import unittest

from app.execution.models.action_result import ActionResult
from app.execution.models.result import ExecutionResult
from app.response.formatter import ResponseFormatter


class TestResearchFormatter(unittest.TestCase):

    def setUp(self):
        self.formatter = ResponseFormatter()

    def test_successful_research_formatting(self):

        action = ActionResult(
            action="research_search",
            success=True,
            payload={
                "answer": "PostgreSQL uses MVCC.",
                "key_points": [
                    "Transactions provide isolation.",
                    "Readers do not normally block writers.",
                ],
                "caveats": [
                    "Behavior depends on isolation level."
                ],
                "sources": [
                    {
                        "title": "PostgreSQL Documentation",
                        "url": "https://www.postgresql.org/docs/",
                    }
                ],
            },
        )

        result = ExecutionResult(
            step=None,
            success=True,
            message=action,
        )

        response = self.formatter.format([result])

        self.assertIn("PostgreSQL uses MVCC.", response)
        self.assertIn("Key points:", response)
        self.assertIn("Caveats:", response)
        self.assertIn("Sources:", response)
        self.assertIn("https://www.postgresql.org/docs/", response)

    def test_failed_research_formatting(self):

        action = ActionResult(
            action="research_search",
            success=False,
            payload={
                "message": "Research validation failed."
            },
            error="research_validation_failed",
        )

        result = ExecutionResult(
            step=None,
            success=False,
            message=action,
        )

        response = self.formatter.format([result])

        self.assertIn("Research validation failed.", response)
        self.assertIn("✗", response)

    def test_empty_successful_research(self):

        action = ActionResult(
            action="research_search",
            success=True,
            payload={},
        )

        result = ExecutionResult(
            step=None,
            success=True,
            message=action,
        )

        response = self.formatter.format([result])

        self.assertEqual(response, "Research completed.")


if __name__ == "__main__":
    unittest.main()
