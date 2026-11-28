
import os

import requests
from dotenv import load_dotenv


load_dotenv()


class BraveSearchError(Exception):
    """Raised when Brave Search cannot complete a request."""


class BraveSearchProvider:
    """
    Retrieves web research context using Brave's LLM Context API.
    """

    BASE_URL = "https://api.search.brave.com/res/v1/llm/context"

    def __init__(self):
        self.api_key = os.getenv("BRAVE_SEARCH_API_KEY")

        self.country = os.getenv(
            "BRAVE_SEARCH_COUNTRY",
            "NG",
        )

        self.search_language = os.getenv(
            "BRAVE_SEARCH_LANGUAGE",
            "en",
        )

        if not self.api_key:
            raise BraveSearchError(
                "BRAVE_SEARCH_API_KEY is missing from .env"
            )

        self.session = requests.Session()

        self.session.headers.update({
            "Accept": "application/json",
            "Accept-Encoding": "gzip",
            "X-Subscription-Token": self.api_key,
        })

    def search(self, query: str, count: int = 8) -> dict:
        """
        Search the web and retrieve extracted content.

        Returns normalized research results and source metadata.
        """

        if not isinstance(query, str) or not query.strip():
            raise ValueError("Search query cannot be empty.")

        if len(query) > 600:
            raise ValueError("Search query exceeds 600 characters.")

        if not 1 <= count <= 50:
            raise ValueError("Count must be between 1 and 50.")

        params = {
            "q": query.strip(),
        }

        try:
            response = self.session.get(
                self.BASE_URL,
                params=params,
                timeout=30,
            )

            response.raise_for_status()

            data = response.json()

        except requests.Timeout as error:
            raise BraveSearchError(
                "Brave Search request timed out."
            ) from error

        except requests.HTTPError as error:
            status = error.response.status_code

            try:
                error_data = error.response.json()
                api_error = error_data.get("error", {})
                detail = (
                    api_error.get("detail")
                    or api_error.get("code")
                    or "No additional details provided."
                )
            except ValueError:
                detail = error.response.text[:1000]

            raise BraveSearchError(
                f"Brave Search returned HTTP {status}: {detail}"
            ) from error

        except requests.RequestException as error:
            raise BraveSearchError(
                f"Brave Search connection failed: {error}"
            ) from error

        except ValueError as error:
            raise BraveSearchError(
                "Brave returned an invalid JSON response."
            ) from error

        return self._normalize_results(query, data)

    @staticmethod
    def _normalize_results(query: str, data: dict) -> dict:
        """
        Convert Brave's response into a predictable structure.
        """

        grounding = data.get("grounding", {})
        generic_results = grounding.get("generic", [])

        source_metadata = data.get("sources", {})

        results = []

        for item in generic_results:

            url = item.get("url", "")

            if not url:
                continue

            metadata = source_metadata.get(url, {})

            results.append({
                "title": item.get("title", ""),
                "url": url,
                "hostname": metadata.get("hostname", ""),
                "snippets": item.get("snippets", []),
            })

        return {
            "query": query,
            "results": results,
            "sources": source_metadata,
        }
