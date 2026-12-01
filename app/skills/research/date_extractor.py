
import re
from datetime import datetime


class DateExtractor:
    """Extracts explicitly stated dates from text."""

    MONTHS = (
        r"January|February|March|April|May|June|"
        r"July|August|September|October|November|December"
    )

    PATTERNS = [
        # November 29, 2026
        rf"\b(?:{MONTHS})\s+\d{{1,2}},?\s+\d{{4}}\b",

        # 29 November 2026
        rf"\b\d{{1,2}}\s+(?:{MONTHS})\s+\d{{4}}\b",

        # 2026-11-29
        r"\b\d{4}-\d{2}-\d{2}\b",

        # 29/11/2026 or 11/29/2026
        r"\b\d{1,2}/\d{1,2}/\d{4}\b",
    ]

    FORMATS = [
        "%B %d, %Y",
        "%B %d %Y",
        "%d %B %Y",
        "%Y-%m-%d",
        "%d/%m/%Y",
        "%m/%d/%Y",
    ]

    def extract(self, text: str) -> list[dict]:
        if not isinstance(text, str) or not text.strip():
            return []

        results = []
        seen = set()

        for pattern in self.PATTERNS:
            for match in re.finditer(
                pattern,
                text,
                re.IGNORECASE,
            ):
                original = match.group(0)

                parsed_date = self._parse_date(original)

                if parsed_date is None:
                    continue

                normalized = parsed_date.strftime("%Y-%m-%d")

                if normalized in seen:
                    continue

                seen.add(normalized)

                results.append({
                    "original": original,
                    "normalized": normalized,
                })

        return results

    @classmethod
    def _parse_date(cls, value: str):
        for date_format in cls.FORMATS:
            try:
                return datetime.strptime(
                    value.strip(),
                    date_format,
                ).date()
            except ValueError:
                continue

        return None
