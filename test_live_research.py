
from app.assistant.assistant import KaraAssistant
from app.execution.models.action_result import ActionResult


def main():
    print("\nStarting live Kara research test...\n")

    assistant = KaraAssistant()

    query = "Research how PostgreSQL handles transactions and concurrency"

    print(f"QUERY: {query}\n")

    # Understand the command.
    task = assistant.brain.process(query)
    task = assistant.context_resolver.resolve(task)

    # Create and evaluate the execution plan.
    plan = assistant.planner.create_plan(task)

    decision = assistant.decision_engine.evaluate(
        plan,
        assistant.session,
    )

    if not decision.proceed:
        print("Research was not executed:", decision.question)
        return

    # Execute the research.
    results = assistant.execution_engine.execute(plan)

    # ---------------------------------------------
    # Raw Research Diagnostics
    # ---------------------------------------------

    print("\n" + "=" * 65)
    print("RAW RESEARCH DIAGNOSTICS")
    print("=" * 65)

    for index, result in enumerate(results, start=1):

        print(f"\nExecution result: {index}")
        print(f"Execution success: {result.success}")

        action_result = result.message

        if not isinstance(action_result, ActionResult):
            print("No structured ActionResult found.")
            print(f"Execution message: {action_result}")
            continue

        print(f"Action: {action_result.action}")
        print(f"Action success: {action_result.success}")

        payload = action_result.payload or {}

        print(f"Query: {payload.get('query', 'Not provided')}")

        claims = payload.get("claims", [])
        assessments = payload.get("claim_assessments", [])

        print(f"\nClaims generated: {len(claims)}")
        print(f"Semantic assessments: {len(assessments)}")

        if claims:
            print("\nVALIDATED CLAIMS:")

            for claim in claims:
                print(f"- {claim.get('text', 'Unknown claim')}")
                print(f"  Assessment: {claim.get('assessment', 'Not provided')}")
                print(f"  Evidence IDs: {claim.get('evidence_ids', [])}")

        if assessments:
            print("\nALL CLAIM ASSESSMENTS:")

            for item in assessments:
                print(f"\nClaim: {item.get('text', 'Unknown claim')}")
                print(f"Status: {item.get('status', 'Unknown')}")
                print(f"Reason: {item.get('reason', 'No reason provided')}")
                print(f"Evidence IDs: {item.get('evidence_ids', [])}")

        warnings = payload.get("warnings", [])

        print("\nWARNINGS:")

        if warnings:
            for warning in warnings:
                print(f"- {warning}")
        else:
            print("None")

        print(f"\nSources returned: {len(payload.get('sources', []))}")
        print(f"Conflicts detected: {len(payload.get('conflicts', []))}")

    # ---------------------------------------------
    # Formatted Research Response
    # ---------------------------------------------

    print("\n" + "=" * 65)
    print("KARA'S FORMATTED RESPONSE")
    print("=" * 65)

    print(assistant.formatter.format(results))

    print("\n" + "=" * 65)
    print("LIVE RESEARCH DIAGNOSTIC COMPLETED")
    print("=" * 65)


if __name__ == "__main__":
    main()
