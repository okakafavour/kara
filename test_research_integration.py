
import unittest
from unittest.mock import patch

from app.assistant.assistant import KaraAssistant


class FakeProvider:

    def __init__(self):
        self.queries = []

    def search(self, query):
        self.queries.append(query)

        return {
            "query": query,
            "results": [],
        }


class FakeAnalyzer:

    def analyze(self, research_data):
        return {
            "analyzed": True,
            "query": research_data["query"],
        }


class FakeSummarizer:

    def summarize(self, document):
        return {
            "answer": (
                "PostgreSQL uses MVCC "
                "to manage concurrent transactions."
            ),
            "key_points": [
                "Transactions provide isolation.",
                "MVCC helps readers and writers work concurrently.",
            ],
            "caveats": [
                "Behavior depends on the transaction isolation level."
            ],
        }


class FakeValidator:

    def validate(self, document, summary):
        return {
            "valid": True,
            "errors": [],
            "warnings": [],
            "conflicts": [],
            "validated_claims": [
                {
                    "text": summary["answer"],
                    "evidence_ids": [1],
                    "sources": [
                        {
                            "title": "PostgreSQL Documentation",
                            "url": "https://www.postgresql.org/docs/",
                        }
                    ],
                }
            ],
            "sources": [
                {
                    "title": "PostgreSQL Documentation",
                    "url": "https://www.postgresql.org/docs/",
                }
            ],
        }


class TestResearchIntegration(unittest.TestCase):

    def test_complete_research_pipeline(self):

        provider = FakeProvider()

        with (
            patch(
                "app.skills.research.research_skill.BraveSearchProvider",
                return_value=provider,
            ),
            patch(
                "app.skills.research.research_skill.SourceAnalyzer",
                return_value=FakeAnalyzer(),
            ),
            patch(
                "app.skills.research.research_skill.ResearchSummarizer",
                return_value=FakeSummarizer(),
            ),
            patch(
                "app.skills.research.research_skill.ResearchValidator",
                return_value=FakeValidator(),
            ),
        ):

            assistant = KaraAssistant()

            # Confirm automatic skill discovery.
            research_skill = assistant.skill_manager.find_skill(
                "research_search"
            )

            self.assertIsNotNone(research_skill)

            command = (
                "Research how PostgreSQL handles transactions"
            )

            response = assistant.process(command)

            # Confirm the provider received the research query.
            self.assertEqual(provider.queries, [command])

            # Confirm the final formatted response.
            self.assertIn("PostgreSQL uses MVCC", response)
            self.assertIn("Key points:", response)
            self.assertIn("Caveats:", response)
            self.assertIn("Sources:", response)
            self.assertIn(
                "https://www.postgresql.org/docs/",
                response,
            )


if __name__ == "__main__":
    unittest.main()
