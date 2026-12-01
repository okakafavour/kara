
from app.skills.research.models import (
    ResearchDocument,
    ResearchSource,
    ResearchEvidence,
)
from app.skills.research.summarizer import ResearchSummarizer


def main():

    document = ResearchDocument(
        query="How does Go handle concurrency?",
        sources=[
            ResearchSource(
                index=1,
                title="Go Documentation",
                url="https://go.dev/doc/",
                hostname="go.dev",
                snippets=[
                    "Go uses goroutines for concurrent execution."
                ],
            ),
        ],
        evidence=[
            ResearchEvidence(
                source_index=1,
                content="Go uses goroutines for concurrent execution.",
                evidence_type="technical_fact",
            ),
            ResearchEvidence(
                source_index=1,
                content="Goroutines are lightweight functions managed by the Go runtime.",
                evidence_type="technical_fact",
            ),
        ],
    )

    summarizer = ResearchSummarizer()

    print("\nSending small research document to Qwen...\n")

    try:
        result = summarizer.summarize(document)

        print("ANSWER:")
        print(result["answer"])

        print("\nCLAIMS:")
        for claim in result["claims"]:
            print(claim["text"])

        print("\nKEY POINTS:")
        for point in result["key_points"]:
            print(point)

        print("\nSOURCES:")
        for source in result["sources"]:
            print(source)

        print("\nSUMMARIZATION TEST PASSED")

    except Exception as error:
        print("\nSUMMARIZATION TEST FAILED")
        print(type(error).__name__, str(error))


if __name__ == "__main__":
    main()
