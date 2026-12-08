import requests
from playwright.sync_api import sync_playwright

TELEGRAM_TOKEN = "8711596639:AAG-DlcuHqsfkCTTzzNumBqjtTBPWMEbQ1Y"
CHAT_ID = "8295417969"

PRACTICE_URL = "https://www.goethe.de/ins/in/en/spr/prf/gzsd1.cfm"
BUTTON_TEXT = "Book"


def send_text(text):
    requests.post(
        f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage",
        data={"chat_id": CHAT_ID, "text": text},
        timeout=30,
    )


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()

        page.goto(PRACTICE_URL, wait_until="domcontentloaded", timeout=60000)
        page.wait_for_timeout(3000)

        button = page.get_by_text(BUTTON_TEXT, exact=False).first

        if button.count() == 0:
            send_text("❌ بټن ونه موندل شو.")
            browser.close()
            return

        button.click()
        page.wait_for_timeout(5000)

        final_url = page.url

        send_text(
            "✅ تمریني بټن یو ځل ووهل شو.\n\n"
            f"🔗 وروستی لینک:\n{final_url}"
        )

        browser.close()


if __name__ == "__main__":
    main() 
