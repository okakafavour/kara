
from dataclasses import dataclass, field
from typing import Any


@dataclass
class ResearchSource:
    """
    Represents an individual source retrieved during research.
    """

    index: int
    title: str
    url: str
    hostname: str
    snippets: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class ResearchEvidence:
    """
    Represents a finding extracted from a research source.
    """

    source_index: int
    content: str
    evidence_type: str = "general"
    attributes: dict[str, Any] = field(default_factory=dict)


@dataclass
class ResearchDocument:
    """
    Represents a complete research operation.
    """

    query: str
    category: str = "general"
    sources: list[ResearchSource] = field(default_factory=list)
    evidence: list[ResearchEvidence] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)
