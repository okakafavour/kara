import pytest

from app.skills.research.extractors import PriceExtractor


@pytest.mark.parametrize(
    "text",
    [
        "Price: ₦,",
        "Price: ₦1,,500",
        "Price: ₦12,34",
        "Price: $abc",
    ],
)
def test_malformed_prices_are_ignored(text):
    assert PriceExtractor().extract(text) == []


@pytest.mark.parametrize(
    "text, expected",
    [
        ("Price: ₦50,000", 50000),
        ("Price: $1,200", 1200),
        ("Price: ₦1.5m", 1500000),
        ("Price: £250", 250),
    ],
)
def test_valid_prices_are_extracted(text, expected):
    results = PriceExtractor().extract(text)

    assert results
    assert results[0]["minimum"] == expected
    assert results[0]["maximum"] == expected
