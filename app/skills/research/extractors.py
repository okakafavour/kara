
import re
from decimal import Decimal, InvalidOperation


class PriceExtractor:
    """Extracts explicitly stated prices from text."""

    CURRENCY_PATTERNS = {
        "NGN": r"₦|NGN|naira",
        "USD": r"\$|USD",
        "GBP": r"£|GBP",
        "EUR": r"€|EUR",
    }

    CONDITIONS = [
        "uk used",
        "used",
        "brand new",
        "new",
        "refurbished",
        "old stock",
    ]

    SCALES = {
        "k": Decimal("1000"),
        "thousand": Decimal("1000"),
        "m": Decimal("1000000"),
        "million": Decimal("1000000"),
        "bn": Decimal("1000000000"),
        "billion": Decimal("1000000000"),
    }

    AMOUNT = (
        r"(?<![\d,])"
        r"(?:\d{1,3}(?:,\d{3})+|\d+)"
        r"(?:\.\d+)?"
        r"(?![\d,])"
    )

    SCALE = r"(?:k|thousand|m|million|bn|billion)?"

    @classmethod
    def _parse_amount(cls, value, scale=None):
        """Safely convert a captured amount into a numeric value."""

        try:
            amount = Decimal(value.replace(",", "").strip())
        except (InvalidOperation, AttributeError, TypeError):
            return None

        if not amount.is_finite() or amount < 0:
            return None

        if scale:
            multiplier = cls.SCALES.get(scale.lower())

            if multiplier is None:
                return None

            amount *= multiplier

        if amount == amount.to_integral_value():
            return int(amount)

        return float(amount)

    def extract(self, text: str) -> list[dict]:
        if not isinstance(text, str) or not text.strip():
            return []

        results = []

        for currency, currency_pattern in self.CURRENCY_PATTERNS.items():

            # Amount with currency before it.
            prefix_pattern = re.compile(
                rf"(?:{currency_pattern})\s*"
                rf"(?P<amount>{self.AMOUNT})\s*"
                rf"(?P<scale>{self.SCALE})"
                rf"(?:\s*(?:-|–|—|to)\s*"
                rf"(?:{currency_pattern}\s*)?"
                rf"(?P<amount2>{self.AMOUNT})\s*"
                rf"(?P<scale2>{self.SCALE}))?",
                re.IGNORECASE,
            )

            # Range where currency appears after both amounts.
            suffix_range_pattern = re.compile(
                rf"(?P<amount>{self.AMOUNT})\s*"
                rf"(?P<scale>{self.SCALE})\s*"
                rf"(?:{currency_pattern})\s*"
                rf"(?:-|–|—|to)\s*"
                rf"(?P<amount2>{self.AMOUNT})\s*"
                rf"(?P<scale2>{self.SCALE})\s*"
                rf"(?:{currency_pattern})",
                re.IGNORECASE,
            )

            # Amount with currency after it.
            suffix_pattern = re.compile(
                rf"(?P<amount>{self.AMOUNT})\s*"
                rf"(?P<scale>{self.SCALE})"
                rf"(?:\s*(?:-|–|—|to)\s*"
                rf"(?P<amount2>{self.AMOUNT})\s*"
                rf"(?P<scale2>{self.SCALE}))?"
                rf"\s*(?:{currency_pattern})",
                re.IGNORECASE,
            )

            for pattern in (
                prefix_pattern,
                suffix_range_pattern,
                suffix_pattern,
            ):
                for match in pattern.finditer(text):
                    groups = match.groupdict()

                    minimum = self._parse_amount(
                        groups["amount"],
                        groups["scale"],
                    )

                    if minimum is None:
                        continue

                    maximum = minimum

                    if groups["amount2"]:
                        maximum = self._parse_amount(
                            groups["amount2"],
                            groups["scale2"],
                        )

                        if maximum is None:
                            continue

                    if maximum < minimum:
                        continue

                    context = text[
                        max(0, match.start() - 100):
                        min(len(text), match.end() + 100)
                    ].lower()

                    storage_match = re.search(
                        r"\b(64|128|256|512)\s*gb\b",
                        context,
                    )

                    condition = next(
                        (
                            item for item in self.CONDITIONS
                            if re.search(
                                rf"\b{re.escape(item)}\b",
                                context,
                            )
                        ),
                        None,
                    )

                    results.append({
                        "currency": currency,
                        "minimum": minimum,
                        "maximum": maximum,
                        "storage": (
                            storage_match.group(0).replace(" ", "").upper()
                            if storage_match else None
                        ),
                        "condition": condition,
                    })

                if results:
                    break

            if results:
                break

        return results


class StatisticsExtractor:
    """Extracts explicitly stated numerical statistics from text."""

    SCALES = {
        "k": Decimal("1000"),
        "thousand": Decimal("1000"),
        "m": Decimal("1000000"),
        "million": Decimal("1000000"),
        "bn": Decimal("1000000000"),
        "billion": Decimal("1000000000"),
    }

    UNITS = [
        "percent",
        "%",
        "users",
        "customers",
        "companies",
        "employees",
        "listings",
        "downloads",
        "accounts",
        "transactions",
        "businesses",
        "requests",
        "visits",
        "sales",
        "units",
        "growth",
        "revenue",
        "market share",
        "conversion rate",
        "retention rate",
    ]

    PATTERN = re.compile(
        r"\b(?P<value>\d[\d,]*(?:\.\d+)?)"
        r"\s*(?P<scale>k|thousand|m|million|bn|billion)?"
        r"\s*(?P<qualifier>active|registered|total|monthly|"
        r"daily|annual|yearly)?"
        r"\s*(?P<unit>percent|%|users|customers|companies|"
        r"employees|listings|downloads|accounts|transactions|"
        r"businesses|requests|visits|sales|units|growth|revenue|"
        r"market share|conversion rate|retention rate)(?![A-Za-z])",
        re.IGNORECASE,
    )

    def extract(self, text: str) -> list[dict]:
        if not isinstance(text, str) or not text.strip():
            return []

        results = []

        for match in self.PATTERN.finditer(text):
            groups = match.groupdict()

            try:
                value = Decimal(
                    groups["value"].replace(",", "")
                )
            except (InvalidOperation, AttributeError, TypeError):
                continue

            if not value.is_finite() or value < 0:
                continue

            scale = groups["scale"]

            if scale:
                multiplier = self.SCALES.get(scale.lower())

                if multiplier is None:
                    continue

                value *= multiplier

            if value == value.to_integral_value():
                normalized_value = int(value)
            else:
                normalized_value = float(value)

            results.append({
                "value": normalized_value,
                "unit": groups["unit"].lower(),
                "qualifier": (
                    groups["qualifier"].lower()
                    if groups["qualifier"]
                    else None
                ),
                "original": match.group(0),
            })

        return results


class ComparisonExtractor:
    """Extracts explicit comparisons between two subjects."""

    SUBJECT = (
        r"[A-Za-z][A-Za-z0-9.+#-]*"
        r"(?:\s+(?:[A-Za-z][A-Za-z0-9.+#-]*|\d+)){0,3}"
    )

    RELATIONSHIPS = (
        r"faster than|slower than|better than|worse than|"
        r"cheaper than|more expensive than|"
        r"more efficient than|less efficient than"
    )

    PATTERNS = [
        (
            rf"\b(?P<subject_a>{SUBJECT})"
            rf"\s+(?:is|are|was|were)\s+"
            rf"(?P<relationship>{RELATIONSHIPS})\s+"
            rf"(?P<subject_b>{SUBJECT})"
            rf"(?=[.!?,;]|$)"
        ),
        (
            rf"\b(?P<subject_a>{SUBJECT})"
            rf"\s+(?P<relationship>"
            rf"compared to|compared with|versus|vs\.?"
            rf")\s+"
            rf"(?P<subject_b>{SUBJECT})"
            rf"(?=[.!?,;]|$)"
        ),
    ]

    def extract(self, text: str) -> list[dict]:
        if not isinstance(text, str) or not text.strip():
            return []

        results = []

        for pattern in self.PATTERNS:
            for match in re.finditer(pattern, text, re.IGNORECASE):
                groups = match.groupdict()

                start, end = match.span()

                results.append({
                    "subject_a": groups["subject_a"].strip().rstrip(".,!?;"),
                    "relationship": groups["relationship"].lower(),
                    "subject_b": groups["subject_b"].strip().rstrip(".,!?;"),
                    "original": text[start:end],
                })

        return results


class TechnicalFactExtractor:
    """Extracts explicit technical facts from text."""

    SUBJECT = (
        r"[A-Za-z][A-Za-z0-9.+#/-]*"
        r"(?:\s+(?:[A-Za-z][A-Za-z0-9.+#/-]*|\d+)){0,4}"
    )

    OBJECT = (
        r"[A-Za-z0-9][A-Za-z0-9.+#/-]*"
        r"(?:\s+[A-Za-z0-9][A-Za-z0-9.+#/-]*){0,6}"
    )

    RELATIONSHIPS = (
        r"supports?|provides?|uses?|implements?|"
        r"allows?|enables?|requires?|offers?|"
        r"improves?|includes?|contains?|"
        r"consists of|"
        r"is a type of|is part of|"
        r"is used for|is designed for|"
        r"is based on|is compatible with|"
        r"runs on|works with|depends on|"
        r"is built with|is written in"
    )

    PATTERN = re.compile(
        rf"\b(?P<subject>{SUBJECT})\s+"
        rf"(?P<relationship>{RELATIONSHIPS})\s+"
        rf"(?P<object>{OBJECT})"
        rf"(?=[.!?,;]|$)",
        re.IGNORECASE,
    )

    def extract(self, text: str) -> list[dict]:
        if not isinstance(text, str) or not text.strip():
            return []

        results = []

        for match in self.PATTERN.finditer(text):
            groups = match.groupdict()

            results.append({
                "subject": groups["subject"].strip().rstrip(".,!?;"),
                "relationship": groups["relationship"].lower(),
                "object": groups["object"].strip().rstrip(".,!?;"),
                "original": text[match.start():match.end()],
            })

        return results
