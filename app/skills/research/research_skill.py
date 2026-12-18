
from app.execution.models.action_result import ActionResult
from app.skills.base import BaseSkill

from app.skills.research.brave_provider import BraveSearchProvider
from app.skills.research.source_analyzer import SourceAnalyzer
from app.skills.research.summarizer import ResearchSummarizer
from app.skills.research.validator import ResearchValidator
from app.skills.research.claim_evidence_validator import ClaimEvidenceValidator


class ResearchSkill(BaseSkill):
    """
    Performs web research using a structured pipeline.

    Pipeline:
        Brave Search
            -> Source Analysis
            -> LLM Summarization
            -> Semantic Claim Assessment
            -> Python Validation
            -> Structured ActionResult
    """

    def __init__(
        self,
        provider=None,
        analyzer=None,
        summarizer=None,
        validator=None,
        claim_evidence_validator=None,
        llm_manager=None,
    ):
        self.provider = provider or BraveSearchProvider()
        self.analyzer = analyzer or SourceAnalyzer()

        self.summarizer = summarizer or ResearchSummarizer(
            manager=llm_manager
        )

        self.validator = validator or ResearchValidator(
            claim_evidence_validator=(
                claim_evidence_validator
                or ClaimEvidenceValidator(manager=llm_manager)
            )
        )

    # =============================================
    # Skill Information
    # =============================================

    @property
    def name(self) -> str:
        return "Research"

    @property
    def description(self) -> str:
        return (
            "Researches general topics using web sources, "
            "extracts relevant evidence, summarizes findings, "
            "and validates claims against collected evidence."
        )

    @property
    def intents(self) -> list[str]:
        return ["research_search"]

    # =============================================
    # Can Handle
    # =============================================

    def can_handle(self, task: dict) -> bool:
        return task.get("intent") in self.intents

    # =============================================
    # Execute
    # =============================================

    def execute(self, task: dict) -> ActionResult:
        intent = task.get("intent", "research_search")
        entities = task.get("entities", {})

        if not isinstance(entities, dict):
            return self._failure(
                intent,
                "invalid_entities",
                "The research request contains invalid entities.",
            )

        query = (
            entities.get("query")
            or entities.get("search_query")
            or entities.get("topic")
        )

        if not isinstance(query, str) or not query.strip():
            return self._failure(
                intent,
                "missing_query",
                "Please specify what you want Kara to research.",
            )

        query = query.strip()

        try:
            # 1. Retrieve web research
            research_data = self.provider.search(query)

            # 2. Analyze sources and extract evidence
            document = self.analyzer.analyze(research_data)

            # 3. Summarize the collected evidence
            summary = self.summarizer.summarize(document)

            # 4. Validate claims and source references
            validation = self.validator.validate(
                document,
                summary,
            )

            if not validation.get("valid", False):
                return ActionResult(
                    action=intent,
                    success=False,
                    payload={
                        "query": query,
                        "validation": validation,
                        "message": (
                            "The research results failed validation."
                        ),
                    },
                    error="research_validation_failed",
                )

            return ActionResult(
                action=intent,
                success=True,
                payload={
                    "query": query,
                    "answer": summary.get("answer", ""),
                    "claims": validation.get(
                        "validated_claims", []
                    ),
                    "claim_assessments": validation.get(
                        "claim_assessments", []
                    ),
                    "key_points": summary.get("key_points", []),
                    "caveats": summary.get("caveats", []),
                    "sources": validation.get("sources", []),
                    "conflicts": validation.get("conflicts", []),
                    "warnings": validation.get("warnings", []),
                    "validation": validation,
                },
            )

        except Exception as error:
            return self._failure(
                intent,
                "research_failed",
                str(error),
                query=query,
            )

    # =============================================
    # Failure Result
    # =============================================

    @staticmethod
    def _failure(
        action: str,
        error_code: str,
        message: str,
        query: str | None = None,
    ) -> ActionResult:

        payload = {"message": message}

        if query is not None:
            payload["query"] = query

        return ActionResult(
            action=action,
            success=False,
            payload=payload,
            error=error_code,
        )
