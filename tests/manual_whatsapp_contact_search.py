from app.skills.whatsapp.browser import WhatsAppBrowser


browser = WhatsAppBrowser()

try:
    page = browser.open_whatsapp()

    input("Wait for WhatsApp to load, then press Enter...")

    contact_name = input("Enter a contact name to search: ").strip()

    search = page.get_by_role(
        "textbox",
        name="Search or start a new chat",
    )

    search.fill(contact_name)
    page.wait_for_timeout(2000)

    rows = page.locator(
        '#pane-side [data-testid="cell-frame-container"]'
    )

    results = rows.evaluate_all("""
        elements => elements.map(element => ({
            text: (element.innerText || "").trim(),
            html: element.innerHTML.slice(0, 2500),
            attributes: Array.from(element.querySelectorAll("*"))
                .map(child => ({
                    tag: child.tagName,
                    testid: child.getAttribute("data-testid"),
                    aria: child.getAttribute("aria-label"),
                    title: child.getAttribute("title")
                }))
                .filter(item => item.testid || item.aria || item.title)
        }))
    """)

    for index, result in enumerate(results, start=1):
        print(f"\\nRESULT {index}")
        print("TEXT:", result["text"])
        print("ATTRIBUTES:", result["attributes"])
        print("HTML:", result["html"])

    input("\\nPress Enter to close...")

finally:
    browser.close()