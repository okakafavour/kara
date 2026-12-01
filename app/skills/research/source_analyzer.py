
import re

from app.skills.research.models import (
    ResearchDocument,
    ResearchSource,
    ResearchEvidence,
)

from app.skills.research.extractors import (
    PriceExtractor,
    StatisticsExtractor,
    ComparisonExtractor,
    TechnicalFactExtractor,
)

from app.skills.research.date_extractor import DateExtractor


class SourceAnalyzer:
    """
    Converts raw search results into structured research data.

    Preserves source information and associates extracted
    evidence with the source it came from.
    """

    def __init__(self):
        self.price_extractor = PriceExtractor()
        self.date_extractor = DateExtractor()
        self.statistics_extractor = StatisticsExtractor()
        self.comparison_extractor = ComparisonExtractor()
        self.technical_fact_extractor = TechnicalFactExtractor()

    def analyze(self, research_data: dict) -> ResearchDocument:
        if not isinstance(research_data, dict):
            raise ValueError("Research data must be a dictionary.")

        query = research_data.get("query")

        if not isinstance(query, str) or not query.strip():
            raise ValueError("Research query cannot be empty.")

        results = research_data.get("results")

        if not isinstance(results, list) or not results:
            raise ValueError("No research results were provided.")

        document = ResearchDocument(
            query=query.strip(),
            category="general",
        )

        for result in results:
            if not isinstance(result, dict):
                continue

            url = result.get("url", "")

            if not isinstance(url, str) or not url.startswith(
                ("https://", "http://")
            ):
                continue

            snippets = result.get("snippets", [])

            if not isinstance(snippets, list):
                snippets = []

            clean_snippets = [
                snippet.strip()
                for snippet in snippets
                if isinstance(snippet, str) and snippet.strip()
            ]

            source = ResearchSource(
                index=len(document.sources) + 1,
                title=str(result.get("title") or "Untitled source"),
                url=url,
                hostname=str(result.get("hostname") or ""),
                snippets=clean_snippets,
            )

            document.sources.append(source)

            for snippet in clean_snippets:
                evidence_type = self.classify_evidence(snippet)

                attributes = {}

                if evidence_type == "price":
                    attributes["prices"] = (
                        self.price_extractor.extract(snippet)
                    )

                elif evidence_type == "date":
                    attributes["dates"] = (
                        self.date_extractor.extract(snippet)
                    )

                elif evidence_type == "statistic":
                    attributes["statistics"] = (
                        self.statistics_extractor.extract(snippet)
                    )

                elif evidence_type == "comparison":
                    attributes["comparisons"] = (
                        self.comparison_extractor.extract(snippet)
                    )

                elif evidence_type == "technical_fact":
                    attributes["technical_facts"] = (
                        self.technical_fact_extractor.extract(snippet)
                    )

                evidence = ResearchEvidence(
                    source_index=source.index,
                    content=snippet,
                    evidence_type=evidence_type,
                    attributes=attributes,
                )

                document.evidence.append(evidence)

        if not document.sources:
            raise ValueError("No usable research sources were found.")

        document.metadata["source_count"] = len(document.sources)
        document.metadata["evidence_count"] = len(document.evidence)

        document.metadata["price_evidence_count"] = sum(
            1
            for evidence in document.evidence
            if evidence.evidence_type == "price"
            and evidence.attributes.get("prices")
        )

        document.metadata["date_evidence_count"] = sum(
            1
            for evidence in document.evidence
            if evidence.evidence_type == "date"
            and evidence.attributes.get("dates")
        )

        document.metadata["statistic_evidence_count"] = sum(
            1
            for evidence in document.evidence
            if evidence.evidence_type == "statistic"
            and evidence.attributes.get("statistics")
        )

        document.metadata["comparison_evidence_count"] = sum(
            1
            for evidence in document.evidence
            if evidence.evidence_type == "comparison"
            and evidence.attributes.get("comparisons")
        )

        document.metadata["technical_fact_evidence_count"] = sum(
            1
            for evidence in document.evidence
            if evidence.evidence_type == "technical_fact"
            and evidence.attributes.get("technical_facts")
        )

        return document

    @staticmethod
    def classify_evidence(content: str) -> str:
        text = content.lower()

        # PRICE EVIDENCE
        if re.search(
            r"(₦|naira|ngn|\$|usd|£|€)\s*[\d,]+",
            text,
            re.IGNORECASE,
        ) or re.search(
            r"\b[\d,]+(?:\.\d+)?\s*(?:k|million|thousand)?"
            r"\s*(?:ngn|naira|usd|gbp|eur)\b",
            text,
            re.IGNORECASE,
        ):
            return "price"

        # DATE EVIDENCE
        if re.search(
            r"\b(20\d{2}|jan(?:uary)?|feb(?:ruary)?|"
            r"mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|"
            r"jul(?:y)?|aug(?:ust)?|sep(?:tember)?|"
            r"oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\b",
            text,
            re.IGNORECASE,
        ):
            return "date"

        # STATISTICAL EVIDENCE
        if re.search(
            r"\b\d[\d,]*(?:\.\d+)?"
            r"\s*(?:k|thousand|m|million|bn|billion)?"
            r"\s*(?:active|registered|total|monthly|daily|annual|yearly)?"
            r"\s*(?:%|percent|users|customers|companies|employees|"
            r"listings|downloads|accounts|transactions|businesses|"
            r"requests|visits|sales|units|growth|revenue|"
            r"market share|conversion rate|retention rate)(?![A-Za-z])",
            text,
            re.IGNORECASE,
        ):
            return "statistic"

        # COMPARISON EVIDENCE
        if re.search(
            r"\b(compare|compared to|compared with|versus|vs\.?|"
            r"difference between|better than|worse than|"
            r"faster than|slower than|cheaper than|"
            r"more expensive than|more efficient than|"
            r"less efficient than)\b",
            text,
            re.IGNORECASE,
        ):
            return "comparison"

        # TECHNICAL FACT EVIDENCE
        technical_patterns = [
            # Technical subjects followed by relationships
            r"\b(api|database|framework|algorithm|server|protocol|"
            r"language|runtime|platform|library|application|"
            r"node\.js|postgresql|mysql|mongodb|django|"
            r"spring boot|python|java|go|rest apis?)\b"
            r".{0,80}\b(supports?|provides?|uses?|implements?|"
            r"allows?|enables?|requires?|offers?|improves?|"
            r"includes?|contains?|consists of|runs on|"
            r"works with|depends on)\b",

            # Relationships followed by technical concepts
            r"\b(supports?|provides?|uses?|implements?|"
            r"allows?|enables?|requires?|offers?|improves?|"
            r"includes?|contains?|consists of|runs on|"
            r"works with|depends on)\b"
            r".{0,80}\b(api|database|framework|algorithm|"
            r"server|protocol|concurrency|security|architecture|"
            r"dependency injection|http methods|"
            r"object-oriented programming|relational databases|"
            r"v8 engine|multithreading)\b",

            # Explicit technical construction relationships
            r"\b[A-Za-z][A-Za-z0-9.+#/-]*"
            r"(?:\s+[A-Za-z][A-Za-z0-9.+#/-]*){0,3}\s+"
            r"(?:is built with|is written in)\b",
        ]

                # TECHNICAL FACT EVIDENCE
        if TechnicalFactExtractor.PATTERN.search(content):
            return "technical_fact"

        return "general"
