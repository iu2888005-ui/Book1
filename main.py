import asyncio
import os
import re
import requests

from playwright.async_api import async_playwright, TimeoutError

# =====================================
# TELEGRAM SETTINGS
# =====================================

BOT_TOKEN = "8711596639:AAG-DlcuHqsfkCTTzzNumBqjtTBPWMEbQ1Y"
CHAT_ID = "8295417969"

# =====================================
# GOETHE KOLKATA A1 EXAM
# =====================================

EXAM_URL = (
    "https://www.goethe.de/ins/in/en/spr/prf/gzsd1.cfm"
    "?examId=5E5DCF8E82DAFFD7DCDD02C32A9D0B0E7AD48D7BBF91AFE10AFC0EF8D092C9FCD8C9BBC5D9147D47D4E8FD830ED64E80EFF38F9757D104C8F12CD21398D2CEED"
)


def telegram(message, url=None):

    if "YOUR_NEW_BOT_TOKEN" in BOT_TOKEN:
        print("Telegram token not configured.")
        return

    api = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"

    data = {
        "chat_id": CHAT_ID,
        "text": message
    }

    if url:
        data["reply_markup"] = {
            "inline_keyboard": [[
                {
                    "text": "OPEN BOOKING PAGE",
                    "url": url
                }
            ]]
        }

    try:
        r = requests.post(api, json=data, timeout=30)
        r.raise_for_status()
        print("Telegram notification sent.")

    except Exception as e:
        print("Telegram error:", e)


async def click_book(page):

    buttons = page.get_by_text(
        re.compile(r"^\s*BOOK\s*$", re.I)
    )

    count = await buttons.count()

    for i in range(count):

        item = buttons.nth(i)

        try:
            if await item.is_visible():
                await item.click(timeout=15000)
                print("BOOK clicked.")
                return True

        except Exception:
            continue

    return False


async def main():

    async with async_playwright() as p:

        # Microsoft Edge paths
        edge_paths = [
            os.path.expandvars(
                r"%PROGRAMFILES(X86)%\Microsoft\Edge\Application\msedge.exe"
            ),
            os.path.expandvars(
                r"%PROGRAMFILES%\Microsoft\Edge\Application\msedge.exe"
            ),
            os.path.expandvars(
                r"%LOCALAPPDATA%\Microsoft\Edge\Application\msedge.exe"
            )
        ]

        edge = next(
            (path for path in edge_paths if os.path.exists(path)),
            None
        )

        if not edge:
            print("Microsoft Edge not found.")
            return

        # Persistent browser profile
        context = await p.chromium.launch_persistent_context(
            user_data_dir="./goethe_browser_profile",
            executable_path=edge,
            headless=False,
            viewport={"width": 1280, "height": 900}
        )

        page = context.pages[0] if context.pages else await context.new_page()

        try:

            print("Opening Goethe Kolkata A1...")

            await page.goto(
                EXAM_URL,
                wait_until="domcontentloaded",
                timeout=60000
            )

            await page.wait_for_timeout(4000)

            print("Exam page:", page.url)

            # Click BOOK
            clicked = await click_book(page)

            if not clicked:
                print("BOOK button not found.")
                telegram(
                    "Goethe A1 Kolkata page opened. "
                    "BOOK button was not found.",
                    page.url
                )

            else:
                print("Booking page opened.")
                await page.wait_for_timeout(5000)

            # Allow manual login
            telegram(
                "Goethe booking page opened. "
                "Login to your My Goethe account in Edge.",
                page.url
            )

            print("\n================================")
            print("LOGIN TO YOUR MY GOETHE ACCOUNT")
            print("Fill in your details yourself.")
            print("Do not share your password.")
            print("================================\n")

            input(
                "After login and opening the registration form, "
                "press ENTER here..."
            )

            print("Current booking page:", page.url)

            telegram(
                "My Goethe login / booking page is open.",
                page.url
            )

            print("\nComplete your registration form in Edge.")
            input(
                "After reviewing your details, "
                "press ENTER to send the current page link to Telegram..."
            )

            telegram(
                "Your current Goethe booking page:",
                page.url
            )

            print("Browser will remain open.")
            input("Press ENTER when you want to close the browser...")

        except Exception as e:

            print("ERROR:", str(e))
            telegram("Goethe bot error: " + str(e))

        finally:
            await context.close()


if __name__ == "__main__":
    asyncio.run(main()) 
