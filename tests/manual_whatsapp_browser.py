from app.skills.whatsapp.browser import WhatsAppBrowser


browser = WhatsAppBrowser()

try:
    page = browser.open_whatsapp()

    print("\nWhatsApp Web opened successfully.")
    print("Current URL:", page.url)
    print("\nIf this is your first login, scan the QR code.")
    input("\nPress Enter after WhatsApp Web finishes loading...")

    print("\nFinal URL:", page.url)
    print("Browser connection test completed.")

finally:
    browser.close()
