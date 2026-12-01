
from app.skills.research.extractors import TechnicalFactExtractor

extractor = TechnicalFactExtractor()

examples = [
    # Existing relationships
    "Go supports concurrency.",
    "PostgreSQL uses relational databases.",
    "Spring Boot provides dependency injection.",
    "REST APIs use HTTP methods.",
    "Python supports object-oriented programming.",
    "Java implements multithreading.",
    "Node.js runs on the V8 engine.",
    "Django depends on Python.",

    # New relationships
    "Python is a type of programming language.",
    "Authentication is part of application security.",
    "Redis is used for caching.",
    "Spring Boot is designed for rapid application development.",
    "Django is based on Python.",
    "PostgreSQL is compatible with many programming languages.",

    # Existing multi-word relationships
    "This application is built with Spring Boot.",
    "The backend is written in Go.",

    # Negative test
    "This article discusses software development.",
]

for example in examples:
    print("\nTEXT:", example)
    print("EXTRACTED:", extractor.extract(example))
