
from app.skills.research.extractors import ComparisonExtractor

extractor = ComparisonExtractor()

examples = [
    "Go is faster than Python.",
    "Python is slower than Go.",
    "PostgreSQL is better than MongoDB.",
    "Product A is cheaper than Product B.",
    "Java compared to Go.",
    "PostgreSQL versus MySQL.",
    "iPhone 12 vs iPhone 13.",
    "This article discusses software development.",
]

for example in examples:
    print("\nTEXT:", example)
    print("EXTRACTED:", extractor.extract(example))
