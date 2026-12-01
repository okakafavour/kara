
import unittest

from app.execution.models.action_result import ActionResult
from app.skills.research.research_skill import ResearchSkill


class FakeProvider:
    def search(self, query):
        return {
            "query": query,
            "results": [
                {
                    "title": "Example source",
                    "url": "https://example.com",
                    "hostname": "example.com",
                    "snippets": ["Go is a programming language."],
                }
            ],
        }


class FakeAnalyzer:
    def analyze(self, research_data):
        return "fake_research_document"


class FakeSummarizer:
    def summarize(self, document):
        return {
            "answer": "Go is a programming language.",
            "key_points": ["Go is a programming language."],
            "caveats": [],
        }


class FakeValidator:
    def validate(self, document, summary):
        return {
            "valid": True,
            "validated_claims": [
                {
                    "text": "Go is a programming language.",
                    "evidence_ids": [1],
                    "sources": [
                        {
                            "title": "Example source",
                            "url": "https://example.com",
                        }
                    ],
                }
            ],
            "sources": [
                {
                    "title": "Example source",
                    "url": "https://example.com",
                }
            ],
            "conflicts": [],
            "warnings": [],
        }


class ResearchSkillTests(unittest.TestCase):

    def setUp(self):
        self.skill = ResearchSkill(
            provider=FakeProvider(),
            analyzer=FakeAnalyzer(),
            summarizer=FakeSummarizer(),
            validator=FakeValidator(),
        )

    def test_skill_information(self):
        self.assertEqual(self.skill.name, "Research")
        self.assertIn("research_search", self.skill.intents)

    def test_can_handle_research_intent(self):
        self.assertTrue(
            self.skill.can_handle(
                {"intent": "research_search"}
            )
        )

        self.assertFalse(
            self.skill.can_handle(
                {"intent": "browser_search"}
            )
        )

    def test_successful_research(self):
        result = self.skill.execute(
            {
                "intent": "research_search",
                "entities": {
                    "query": "What is Go?"
                },
            }
        )

        self.assertIsInstance(result, ActionResult)
        self.assertTrue(result.success)
        self.assertEqual(result.action, "research_search")
        self.assertEqual(result.payload["query"], "What is Go?")
        self.assertEqual(
            result.payload["answer"],
            "Go is a programming language.",
        )
        self.assertEqual(len(result.payload["claims"]), 1)
        self.assertEqual(len(result.payload["sources"]), 1)

    def test_missing_query(self):
        result = self.skill.execute(
            {
                "intent": "research_search",
                "entities": {},
            }
        )

        self.assertFalse(result.success)
        self.assertEqual(result.error, "missing_query")

    def test_invalid_entities(self):
        result = self.skill.execute(
            {
                "intent": "research_search",
                "entities": "invalid",
            }
        )

        self.assertFalse(result.success)
        self.assertEqual(result.error, "invalid_entities")

    def test_provider_failure(self):
        class FailingProvider:
            def search(self, query):
                raise RuntimeError("Search service unavailable.")

        skill = ResearchSkill(
            provider=FailingProvider(),
            analyzer=FakeAnalyzer(),
            summarizer=FakeSummarizer(),
            validator=FakeValidator(),
        )

        result = skill.execute(
            {
                "intent": "research_search",
                "entities": {"query": "What is Go?"},
            }
        )

        self.assertFalse(result.success)
        self.assertEqual(result.error, "research_failed")
        self.assertIn(
            "Search service unavailable.",
            result.payload["message"],
        )


if __name__ == "__main__":
    unittest.main()
