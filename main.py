import asyncio
import re
import requests

from playwright.async_api import (
    async_playwright,
    TimeoutError as PlaywrightTimeoutError
)

# =================================
# TELEGRAM SETTINGS
# =================================

BOT_TOKEN = "8711596639:AAG-DlcuHqsfkCTTzzNumBqjtTBPWMEbQ1Y"
CHAT_ID = "8295417969"

# =================================
# GOETHE KOLKATA A1 EXAM PAGE
# =================================

EXAM_URL = (
    "https://www.goethe.de/ins/in/en/spr/prf/gzsd1.cfm"
    "?examId=5E5DCF8E82DAFFD7DCDD02C32A9D0B0E7AD48D7BBF91AFE10AFC0EF8D092C9FCD8C9BBC5D9147D47D4E8FD830ED64E80EFF38F9757D104C8F12CD21398D2CEED"
)

# =================================
# TELEGRAM MESSAGE
# =================================

def send_telegram(message, url=None):

    api = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"

    data = {
        "chat_id": CHAT_ID,
        "text": message
    }

    if url and url.startswith("https://"):
        data["reply_markup"] = {
            "inline_keyboard": [[
                {
                    "text": "OPEN GOETHE BOOKING",
                    "url": url
                }
            ]]
        }

    response = requests.post(
        api,
        json=data,
        timeout=30
    )

    response.raise_for_status()


# =================================
# MAIN BOT
# =================================

async def main():

    async with async_playwright() as p:

        browser = await p.chromium.launch(
            headless=True
        )

        context = await browser.new_context()

        page = await context.new_page()

        try:

            print("Opening Goethe India A1 Kolkata...")

            await page.goto(
                EXAM_URL,
                wait_until="domcontentloaded",
                timeout=60000
            )

            await page.wait_for_timeout(7000)

            print("Searching for BOOK button...")

            # Find exact BOOK text on clickable elements
            buttons = page.locator(
                "a, button, [role='button']"
            ).filter(
                has_text=re.compile(r"^\s*BOOK\s*$", re.I)
            )

            clicked = False
            booking_url = None

            for i in range(await buttons.count()):

                button = buttons.nth(i)

                if not await button.is_visible():
                    continue

                # Save direct link if available
                booking_url = await button.get_attribute("href")

                print("BOOK button found.")

                try:

                    async with page.expect_popup(
                        timeout=10000
                    ) as popup_info:

                        await button.click(timeout=20000)

                    booking_page = await popup_info.value

                except PlaywrightTimeoutError:

                    # Same-tab navigation or no popup
                    booking_page = page

                clicked = True

                try:
                    await booking_page.wait_for_load_state(
                        "domcontentloaded",
                        timeout=15000
                    )
                except PlaywrightTimeoutError:
                    pass

                await booking_page.wait_for_timeout(5000)

                # Final URL after clicking
                final_url = booking_page.url

                if final_url.startswith("https://"):
                    booking_url = final_url

                break

            # =================================
            # NO BOOK BUTTON
            # =================================

            if not clicked:

                print("BOOK button not found.")

                send_telegram(
                    "GOETHE A1 KOLKATA\n\n"
                    "BOOK button was not found.\n"
                    "Please check the exam page.",
                    page.url
                )

                return

            # =================================
            # SEND BOOKING LINK
            # =================================

            if booking_url and booking_url.startswith("https://"):

                print("Booking link:", booking_url)

                send_telegram(
                    "GOETHE A1 KOLKATA\n\n"
                    "BOOK button clicked successfully!\n\n"
                    "Here is the next booking page.\n"
                    "Open it and complete your login and registration.",
                    booking_url
                )

                print("Telegram notification sent.")

            else:

                send_telegram(
                    "BOOK was clicked, but the final URL "
                    "could not be identified.",
                    EXAM_URL
                )

        except Exception as error:

            print("ERROR:", error)

            send_telegram(
                "GOETHE BOT ERROR:\n" + str(error),
                EXAM_URL
            )

            raise

        finally:

            await browser.close()


if __name__ == "__main__":
    asyncio.run(main()) 
