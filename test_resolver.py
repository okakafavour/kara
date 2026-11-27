from app.skills.applications.resolver import ApplicationResolver


resolver = ApplicationResolver()

requests = [
    "Firefox",
    "IntelliJ",
    "code",
    "browser",
    "code editor",
    "database manager",
    "terminal",
    "something that does not exist",
]

for request in requests:
    result = resolver.resolve(request)

    print(f"\nRequest: {request}")
    print(f"Status: {result.status}")

    if result.application:
        print(f"Application: {result.application.name}")
        print(f"Desktop ID: {result.application.app_id}")

    for candidate in result.candidates:
        print(f"Candidate: {candidate.name}")
