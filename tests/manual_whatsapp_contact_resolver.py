from app.skills.whatsapp.browser import WhatsAppBrowser
from app.skills.whatsapp.contact_resolver import WhatsAppContactResolver
from app.skills.whatsapp.contact_matcher import ContactMatchStatus


browser = WhatsAppBrowser()

try:
    resolver = WhatsAppContactResolver(browser=browser)

    recipient = input("Enter a saved WhatsApp contact name: ").strip()

    result = resolver.resolve(recipient)

    print("\nCONTACT RESOLUTION RESULT")

    if result.status == ContactMatchStatus.FOUND:
        print("Status: FOUND")
        print("Contact:", result.contact_name)

    elif result.status == ContactMatchStatus.AMBIGUOUS:
        print("Status: AMBIGUOUS")
        print("Possible contacts:")

        for candidate in result.candidates:
            print("-", candidate)

    else:
        print("Status: NOT FOUND")

finally:
    browser.close()
