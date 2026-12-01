from app.skills.research.extractors import PriceExtractor


extractor = PriceExtractor()

examples = [
    "iPhone 12 64GB UK Used: ₦220,000 – ₦320,000",
    "New iPhone 12 costs ₦450,000",
    "iPhone 12 is available for ₦350,000",
    "The product costs $799",
    "128GB refurbished model: ₦400,000",
    "No price information available",

    # Additional formats
    "The price is 350,000 NGN",
    "The phone costs NGN 450,000",
    "The phone costs ₦350k",
    "iPhone 12 price: ₦1.2 million",
    # Additional range and multiple-price cases
    "iPhone 12 costs ₦350k – ₦450k",
    "The price ranges from 300,000 NGN to 450,000 NGN",
    "iPhone 12 costs ₦350,000 while iPhone 13 costs ₦500,000",
    "The laptop costs $1.5k",
]

for text in examples:
    print("\nTEXT:", text)
    print("EXTRACTED:", extractor.extract(text))