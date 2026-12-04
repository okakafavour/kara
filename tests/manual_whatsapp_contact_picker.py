
from app.skills.whatsapp.browser import WhatsAppBrowser

browser = WhatsAppBrowser()

try:
    page = browser.open_whatsapp()

    input("Wait for WhatsApp to load, then press Enter...")

    page.get_by_role("button", name="New chat").click()

    search = page.get_by_role(
        "textbox",
        name="Search name, number or @username",
    )

    search.fill("Flowvia Group")
    page.wait_for_timeout(1500)

    rows = page.locator(
        '[data-testid="new-chat-drawer"] '
        '[data-testid="cell-frame-container"]'
    )

    print("\nCONTACT RESULT DETAILS:\n")
    print("SEARCHED FOR: Flowvia Group")
    print("\nWHATSAPP SEARCH PANEL:\n")
    print(page.locator("body").inner_text()[:2000])
    print("\nRESULT ROW COUNT:", rows.count())

    for index in range(rows.count()):
        row = rows.nth(index)

        details = row.evaluate("""
            element => ({
                text: element.innerText,
                testid: element.getAttribute("data-testid"),
                role: element.getAttribute("role"),
                ariaLabel: element.getAttribute("aria-label"),
                className: element.className,
                attributes: Array.from(element.attributes).map(
                    attr => ({
                        name: attr.name,
                        value: attr.value
                    })
                )
            })
        """)

        print(f"RESULT {index + 1}:")
        print(details)

    input("\nPress Enter to close...")

finally:
    browser.close()
