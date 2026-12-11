
import unittest

from app.brain.rule_parser import RuleParser


class ResearchRuleParserTests(unittest.TestCase):

    def setUp(self):
        self.parser = RuleParser()

    def test_explicit_research_command(self):
        commands = [
            "Research how PostgreSQL handles transactions",
            "Research Go concurrency",
            "Investigate how Java garbage collection works",
        ]

        for command in commands:
            with self.subTest(command=command):
                result = self.parser.parse(command)

                self.assertEqual(
                    result["intent"],
                    "research_search",
                )

    def test_compare_command(self):
        result = self.parser.parse(
            "Compare Java and Go for backend development"
        )

        self.assertEqual(
            result["intent"],
            "research_search",
        )

    def test_find_out_command(self):
        result = self.parser.parse(
            "Find out how PostgreSQL handles transactions"
        )

        self.assertEqual(
            result["intent"],
            "research_search",
        )

    def test_research_query_is_preserved(self):
        command = "Research how PostgreSQL handles transactions"

        result = self.parser.parse(command)

        self.assertEqual(
            result["entities"]["query"],
            command,
        )

    def test_google_search_remains_browser_search(self):
        result = self.parser.parse(
            "Search Google for Python tutorials"
        )

        self.assertEqual(result["intent"], "browser_search")
        self.assertEqual(result["entities"]["engine"], "google")
        self.assertEqual(
            result["entities"]["query"],
            "Python tutorials",
    )

    def test_application_command_is_unchanged(self):
        result = self.parser.parse("Launch Firefox")

        self.assertEqual(
            result["intent"],
            "open_application",
        )

        self.assertEqual(
            result["entities"]["application"],
            "Firefox",
        )


if __name__ == "__main__":
    unittest.main()
