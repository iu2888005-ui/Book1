import os
import requests
from playwright.sync_api import sync_playwright

TOKEN = os.environ["8688494134:AAEFObEX1p4syZwUBPVe-iG5GXkWDj311CA"]
CHAT_ID = os.environ["8295417969"]

URL = "https://www.goethe.de/ins/in/en/spr/prf/gzsd1.cfm"

def telegram(message):
    requests.post(
        f"https://api.telegram.org/bot{TOKEN}/sendMessage",
        data={"chat_id": CHAT_ID, "text": message},
        timeout=30
    ).raise_for_status()

def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()

        page.goto(URL, wait_until="domcontentloaded",
                   timeout=60000)
        page.wait_for_timeout(8000)

        results = []

        elements = page.locator(
            "a, button, [role='button']"
        )

        for i in range(elements.count()):
            item = elements.nth(i)

            try:
                if not item.is_visible():
                    continue

                name = (
                    item.inner_text()
                    or item.get_attribute("aria-label")
                    or item.get_attribute("title")
                    or ""
                ).strip()

                href = item.get_attribute("href") or ""

                if name or href:
                    results.append(
                        f"Name: {name}\nLink: {href}"
                    )

            except Exception:
                pass

        page.screenshot(path="goethe_page.png",
                        full_page=True)

        report = "\n\n".join(results)

        if report:
            for start in range(0, len(report), 3500):
                telegram(
                    "Goethe A1 Page Buttons:\n\n" +
                    report[start:start + 3500]
                )
        else:
            telegram("No visible buttons or links found.")

        telegram(
            "Page screenshot saved as goethe_page.png"
        )

        browser.close()

if __name__ == "__main__":
    main() 
