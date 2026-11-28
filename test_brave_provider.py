
from app.skills.research.brave_provider import (
    BraveSearchProvider,
    BraveSearchError,
)

provider = BraveSearchProvider()

query = "iPhone 12 price in Nigeria"

print("\nSearching Brave...")
print("Query:", query)

try:
    response = provider.search(query)

    print("\nSEARCH RESULTS")
    print("=" * 60)

    for index, result in enumerate(
        response["results"],
        start=1,
    ):
        print(f"\n{index}. {result['title']}")
        print("URL:", result["url"])
        print("Domain:", result["hostname"])

        for snippet in result["snippets"]:
            print("Content:", snippet)

    print("\nTotal results:", len(response["results"]))

except BraveSearchError as error:
    print("\nSEARCH ERROR:", error)
