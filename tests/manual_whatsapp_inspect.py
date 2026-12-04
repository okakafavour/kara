from app.skills.whatsapp.browser import WhatsAppBrowser


browser = WhatsAppBrowser()

try:
    page = browser.open_whatsapp()

    input("Wait until WhatsApp chats finish loading, then press Enter...")

    elements = page.locator(
        "button, [role='button'], input, [role='textbox']"
    ).evaluate_all("""
        elements => elements.map(element => ({
            tag: element.tagName,
            role: element.getAttribute("role"),
            aria_label: element.getAttribute("aria-label"),
            title: element.getAttribute("title"),
            placeholder: element.getAttribute("placeholder"),
            data_testid: element.getAttribute("data-testid")
        })).filter(item =>
            item.aria_label ||
            item.title ||
            item.placeholder ||
            item.data_testid
        )
    """)

    print("\\nVISIBLE INTERFACE CONTROL METADATA:\\n")

    for element in elements:
        print(element)

finally:
    browser.close()
