
from app.skills.research.date_extractor import DateExtractor

extractor = DateExtractor()

examples = [
    "November 29, 2026",
    "29 November 2026",
    "29/11/2026",
    "2026-11-29",
    "11/29/2026",
    "February 30, 2026",
    "The product was released in November 2026",
    "No date information available",
]

for example in examples:
    print("\nTEXT:", example)
    print("EXTRACTED:", extractor.extract(example))
