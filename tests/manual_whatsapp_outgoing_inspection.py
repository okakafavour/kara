
from app.skills.whatsapp.browser import WhatsAppBrowser

MESSAGE_SELECTOR = '[data-testid="msg-container"]'

browser = WhatsAppBrowser()

try:
    page = browser.open_whatsapp()

    input(
        "\nOpen a WhatsApp conversation containing a message "
        "you have already sent manually.\n"
        "Press Enter when ready..."
    )

    containers = page.locator(MESSAGE_SELECTOR)
    total = containers.count()

    print(f"\nMESSAGE CONTAINERS FOUND: {total}")

    for index in range(max(0, total - 10), total):
        container = containers.nth(index)

        details = container.evaluate("""
            element => ({
                text: element.innerText,
                tailOut: element.querySelectorAll(
                    '[data-icon="tail-out"]'
                ).length,
                tailIn: element.querySelectorAll(
                    '[data-icon="tail-in"]'
                ).length,
                selectableText: Array.from(
                    element.querySelectorAll(
                        '[data-testid="selectable-text"]'
                    )
                ).map(item => item.innerText),
                html: element.outerHTML.slice(0, 1200)
            })
        """)

        print(f"\n--- MESSAGE {index + 1} ---")
        print("TEXT:", details["text"])
        print("TAIL-OUT:", details["tailOut"])
        print("TAIL-IN:", details["tailIn"])
        print("SELECTABLE TEXT:", details["selectableText"])
        print("HTML:", details["html"])

finally:
    browser.close()
