
from app.skills.research.extractors import StatisticsExtractor

extractor = StatisticsExtractor()

examples = [
    "The platform has 10,000 users.",
    "The company serves 25 million customers.",
    "The market experienced 75% growth.",
    "The application recorded 3.5 million downloads.",
    "There are 500 employees.",
    "The system processed 1.2 billion transactions.",
    "The platform has 250k active accounts.",
    "This article discusses software development.",
]

for example in examples:
    print("\nTEXT:", example)
    print("EXTRACTED:", extractor.extract(example))
