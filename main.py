import asyncio
import re
import requests

from playwright.async_api import async_playwright

# =====================================
# TELEGRAM SETTINGS
# =====================================

BOT_TOKEN = "8711596639:AAG-DlcuHqsfkCTTzzNumBqjtTBPWMEbQ1Y"
CHAT_ID = "8295417969"

# =====================================
# GOETHE KOLKATA A1 PAGE
# =====================================

EXAM_URL = (
    "https://www.goethe.de/ins/in/en/spr/prf/gzsd1.cfm"
    "?examId=5E5DCF8E82DAFFD7DCDD02C32A9D0B0E7AD48D7BBF91AFE10AFC0EF8D092C9FCD8C9BBC5D9147D47D4E8FD830ED64E80EFF38F9757D104C8F12CD21398D2CEED"
)


# =====================================
# TELEGRAM FUNCTION
# =====================================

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
                    "text": "OPEN BOOKING PAGE",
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


# =====================================
# MAIN BOT
# =====================================

async def main():

    async with async_playwright() as p:

        browser = await p.chromium.launch(
            headless=True
        )

        context = await browser.new_context(
            viewport={
                "width": 1366,
                "height": 900
            },
            locale="en-IN"
        )

        page = await context.new_page()

        try:

            print("Opening Goethe Kolkata A1 page...")

            await page.goto(
                EXAM_URL,
                wait_until="domcontentloaded",
                timeout=60000
            )

            await page.wait_for_timeout(8000)

            print("Page loaded:", page.url)

            # Accept cookies if a visible consent button exists
            cookie_patterns = [
                "Accept all",
                "Accept",
                "Allow all",
                "Agree"
            ]

            for text in cookie_patterns:

                try:
                    cookie = page.get_by_role(
                        "button",
                        name=re.compile(
                            re.escape(text),
                            re.I
                        )
                    ).first

                    if await cookie.is_visible(timeout=1500):
                        await cookie.click(timeout=3000)
                        await page.wait_for_timeout(1500)
                        break

                except Exception:
                    pass

            print("Searching for BOOK button...")

            # =====================================
            # FIND BOOK BUTTON
            # =====================================

            selectors = [
                "a",
                "button",
                "[role='button']",
                "input[type='button']",
                "input[type='submit']",
                "[onclick]"
            ]

            clicked = False
            booking_page = page

            for selector in selectors:

                elements = page.locator(selector)

                count = await elements.count()

                print(selector, ":", count)

                for i in range(count):

                    element = elements.nth(i)

                    try:

                        if not await element.is_visible():
                            continue

                        text = ""

                        try:
                            text = await element.inner_text()
                        except Exception:
                            pass

                        if not text:
                            text = await element.get_attribute("value") or ""

                        if not text:
                            text = await element.get_attribute("aria-label") or ""

                        if not re.search(
                            r"\bBOOK\b",
                            text,
                            re.I
                        ):
                            continue

                        print("BOOK FOUND:", text)

                        await element.scroll_into_view_if_needed()

                        # Check whether it opens a popup
                        try:

                            async with page.expect_popup(
                                timeout=5000
                            ) as popup_info:

                                await element.click(
                                    timeout=15000
                                )

                            booking_page = await popup_info.value

                        except Exception:

                            # Same-tab navigation or JavaScript action
                            try:
                                await element.click(
                                    timeout=10000
                                )
                            except Exception:
                                await element.evaluate(
                                    "(el) => el.click()"
                                )

                            booking_page = page

                        clicked = True
                        break

                    except Exception as error:

                        print("Element error:", error)

                if clicked:
                    break

            # =====================================
            # BOOK BUTTON NOT FOUND
            # =====================================

            if not clicked:

                print("BOOK button not found.")

                await page.screenshot(
                    path="goethe-debug.png",
                    full_page=True
                )

                send_telegram(
                    "GOETHE KOLKATA A1\n\n"
                    "BOOK button was not identified.\n"
                    "The page screenshot is saved in GitHub Actions."
                    ,
                    EXAM_URL
                )

                return

            # =====================================
            # WAIT FOR BOOKING PAGE
            # =====================================

            print("BOOK clicked successfully.")

            await page.wait_for_timeout(7000)

            try:

                await booking_page.wait_for_load_state(
                    "domcontentloaded",
                    timeout=15000
                )

            except Exception:
                pass

            final_url = booking_page.url

            print("FINAL URL:", final_url)

            # =====================================
            # TELEGRAM NOTIFICATION
            # =====================================

            if final_url.startswith("https://"):

                send_telegram(
                    "GOETHE A1 KOLKATA\n\n"
                    "BOOK BUTTON CLICKED!\n\n"
                    "The next booking page has been detected.\n"
                    "Open the link to continue your registration.",
                    final_url
                )

                print("Telegram message sent.")

            else:

                send_telegram(
                    "BOOK was clicked, but no valid HTTPS "
                    "booking URL was detected.",
                    EXAM_URL
                )

        except Exception as error:

            print("BOT ERROR:", error)

            send_telegram(
                "GOETHE BOT ERROR:\n" + str(error),
                EXAM_URL
            )

            raise

        finally:

            await browser.close()


# =====================================
# START
# =====================================

if __name__ == "__main__":

    asyncio.run(main()) 
