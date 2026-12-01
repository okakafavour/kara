
from app.skills.research.source_analyzer import SourceAnalyzer

analyzer = SourceAnalyzer()

examples = [
    # Prices
    "iPhone 12 costs ₦350k",
    "The price is 450,000 NGN",

    # Dates
    "The product was released in November 2026",

    # Statistics
    "The platform has more than 10,000 users",

    # Comparisons
    "Go is faster than Python in this benchmark",

    # Technical facts
    "The API provides authentication features",
    "The database supports transactions",

    # General information
    "This article discusses software development",
]

for example in examples:
    result = analyzer.classify_evidence(example)

    print("\nTEXT:", example)
    print("CLASSIFICATION:", result)
