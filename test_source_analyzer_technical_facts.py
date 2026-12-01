
from app.skills.research.source_analyzer import SourceAnalyzer


analyzer = SourceAnalyzer()

research_data = {
    "query": "Technical facts about programming languages and frameworks",
    "results": [
        {
            "title": "Technical Documentation",
            "url": "https://example.com/technical-documentation",
            "hostname": "example.com",
            "snippets": [
                # Existing technical relationships
                "Go supports concurrency.",
                "PostgreSQL uses relational databases.",
                "Spring Boot provides dependency injection.",
                "REST APIs use HTTP methods.",
                "Python supports object-oriented programming.",
                "Java implements multithreading.",
                "Node.js runs on the V8 engine.",
                "Django depends on Python.",

                # Additional technical relationships
                "Python is a type of programming language.",
                "Authentication is part of application security.",
                "Redis is used for caching.",
                "Spring Boot is designed for rapid application development.",
                "Django is based on Python.",
                "PostgreSQL is compatible with many programming languages.",
                "This application is built with Spring Boot.",
                "The backend is written in Go.",

                # Negative test
                "This article discusses software development.",
            ],
        }
    ],
}

document = analyzer.analyze(research_data)

print("SOURCES:", len(document.sources))
print("EVIDENCE:", len(document.evidence))

print(
    "TECHNICAL FACT EVIDENCE:",
    document.metadata.get("technical_fact_evidence_count"),
)

print("\nMETADATA:")
print(document.metadata)

technical_fact_count = 0
general_count = 0

for evidence in document.evidence:
    print("\nTYPE:", evidence.evidence_type)
    print("CONTENT:", evidence.content)
    print("ATTRIBUTES:", evidence.attributes)
    print("SOURCE INDEX:", evidence.source_index)

    if evidence.evidence_type == "technical_fact":
        technical_fact_count += 1

        assert evidence.attributes.get("technical_facts"), (
            f"Technical fact was not extracted: {evidence.content}"
        )

    elif evidence.evidence_type == "general":
        general_count += 1

assert len(document.sources) == 1
assert len(document.evidence) == 17

assert technical_fact_count == 16
assert general_count == 1

assert document.metadata["technical_fact_evidence_count"] == 16

assert all(
    evidence.source_index == 1
    for evidence in document.evidence
)

assert document.evidence[-1].evidence_type == "general"

print("\nALL TECHNICAL FACT INTEGRATION TESTS PASSED.")
