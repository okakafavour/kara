
from app.skills.whatsapp.browser import WhatsAppBrowser
from app.skills.whatsapp.contact_search import WhatsAppContactSearch


browser = WhatsAppBrowser()

try:
    page = browser.open_whatsapp()

    input("Wait for WhatsApp to load, then press Enter...")

    contact = input("Enter the exact saved contact name: ").strip()

    if not contact:
        print("Contact name cannot be empty.")
        raise SystemExit(1)

    search = WhatsAppContactSearch()
    contacts = search.search(page, contact)

    # Find the exact contact, ignoring letter case.
    exact_contact = next(
        (
            name for name in contacts
            if name.casefold() == contact.casefold()
        ),
        None,
    )

    if exact_contact is None:
        print("Exact contact not found:", contacts)
        raise SystemExit(1)

    # Locate the exact contact row.
    exact_row = None

    results = page.locator(search.RESULTS_SELECTOR)

    for index in range(results.count()):
        candidate = results.nth(index)

        title = candidate.locator(
            search.TITLE_SELECTOR
        ).inner_text().strip()

        if title.casefold() == exact_contact.casefold():
            exact_row = candidate
            break

    if exact_row is None:
        print("Could not locate the exact contact row.")
        raise SystemExit(1)

    # Open the conversation.
    exact_row.click()

    # Verify the conversation composer is visible.
    composer = page.locator(
        '[data-testid="conversation-compose-box-input"]'
    )

    composer.wait_for(state="visible")

    print("\nCOMPOSER ACCESSIBLE NAME:")
    print(composer.get_attribute("aria-label"))

    # Inspect the chat header.
    print("\nCHAT HEADER HTML:")

    header = page.locator(
        '[data-testid="conversation-header"]'
    )

    print("Header count:", header.count())

    if header.count():
        print(
            header.evaluate(
                "(element) => element.outerHTML"
            )[:2500]
        )

    # Inspect an existing message.
    print("\nEXISTING MESSAGE HTML:")

    messages = page.locator(
        '[data-testid="msg-container"]'
    )

    print("Message count:", messages.count())

    if messages.count():
        print(
            messages.last.evaluate(
                "(element) => element.outerHTML"
            )[:5000]
        )

    # Inspect the Send button without clicking it.
    print("\nSEND BUTTON HTML:")

    send_button = page.locator(
        'button[aria-label="Send"]'
    )

    print("Send button count:", send_button.count())

    if send_button.count():
        print(
            send_button.evaluate(
                "(element) => element.outerHTML"
            )
        )
    else:
        print("Send button not found.")

    print("\nNo message was composed or sent.")

    input("\nInspection complete. Press Enter to close...")

finally:
    browser.close()
