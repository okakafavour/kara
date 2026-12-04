
from app.skills.whatsapp.browser import WhatsAppBrowser
from app.skills.whatsapp.contact_search import WhatsAppContactSearch


RECIPIENT = "My New MTN Line"
TARGET_MESSAGE = "Hi, this is a test message sent by Kara."


def main():
    browser = WhatsAppBrowser()
    contact_search = WhatsAppContactSearch()

    try:
        page = browser.open_whatsapp()
        page.wait_for_timeout(3000)

        contacts = contact_search.search(page, RECIPIENT)

        print("\nSEARCH RESULTS:")
        print(contacts)

        exact_contact = next(
            (
                name for name in contacts
                if name.casefold() == RECIPIENT.casefold()
            ),
            None,
        )

        if exact_contact is None:
            print("Exact contact not found.")
            return

        rows = page.locator(contact_search.RESULTS_SELECTOR)

        for index in range(rows.count()):
            row = rows.nth(index)

            title = row.locator(
                contact_search.TITLE_SELECTOR
            ).inner_text().strip()

            if title.casefold() == exact_contact.casefold():
                row.click()
                break
        else:
            print("Contact row not found.")
            return

        page.locator(
            '[data-testid="conversation-header"]'
        ).wait_for(state="visible")

        page.wait_for_timeout(3000)

        print("\nPAGE URL:")
        print(page.url)

        print("\nCONVERSATION HEADER:")
        print(
            page.locator(
                '[data-testid="conversation-header"]'
            ).inner_text()
        )

        containers = page.locator(
            '[data-testid="msg-container"]'
        )

        print("\nMESSAGE CONTAINER COUNT:")
        print(containers.count())

        print("\nOUTGOING MARKER COUNT:")
        print(page.locator('[aria-label="You:"]').count())

        print("\nTAIL-OUT MARKER COUNT:")
        print(page.locator('[data-icon="tail-out"]').count())

        found = False

        for index in range(containers.count()):
            container = containers.nth(index)
            text = container.inner_text()

            if TARGET_MESSAGE in text:
                found = True

                print("\nTARGET MESSAGE FOUND")
                print("Container index:", index)
                print("Message text:", repr(text))

                print("\nCONTAINER HTML:")
                print(
                    container.evaluate(
                        "(element) => element.outerHTML"
                    )[:6000]
                )

        if not found:
            print("\nTarget message not found in this conversation.")

            print("\nEXACT SENDER VERIFICATION TEST:")

        outgoing = page.locator(
            '[data-testid="msg-container"]'
        ).filter(
            has=page.locator('[aria-label="You:"]')
        )

        print("Outgoing containers:", outgoing.count())

        matches = []

        for index in range(outgoing.count()):
            container = outgoing.nth(index)

            text_elements = container.locator(
                '[data-testid="selectable-text"]'
            )

            for text_index in range(text_elements.count()):
                text = text_elements.nth(text_index).inner_text()

                if text == TARGET_MESSAGE:
                    matches.append(text)

        print("Exact outgoing message matches:", len(matches))
        print("Matches:", matches)
    finally:
        browser.close()


if __name__ == "__main__":
    main()
