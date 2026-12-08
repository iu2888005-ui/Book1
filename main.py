import asyncio
import re
import requests

from playwright.async_api import async_playwright, TimeoutError as PlaywrightTimeoutError


# خپل نوي Telegram معلومات دلته ولیکه
BOT_TOKEN = "8711596639:AAG-DlcuHqsfkCTTzzNumBqjtTBPWMEbQ1Y"
CHAT_ID = "8295417969"

START_URL = "https://www.goethe.de/ins/in/en/spr/prf/gzsd1.cfm"


def send_telegram(message, url=None):
    api = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"

    data = {
        "chat_id": CHAT_ID,
        "text": message
    }

    if url:
        data["reply_markup"] = {
            "inline_keyboard": [[
                {"text": "CONTINUE", "url": url}
            ]]
        }

    response = requests.post(api, json=data, timeout=30)
    print("Telegram:", response.text)
    response.raise_for_status()


async def choose_kolkata(page):
    # لومړی د dropdown انتخابونه ګوري
    selects = page.locator("select")

    for i in range(await selects.count()):
        select = selects.nth(i)

        try:
            options = await select.locator("option").all_text_contents()

            for option in options:
                if "kolkata" in option.lower():
                    await select.select_option(label=option.strip())
                    print("Kolkata selected")
                    await page.wait_for_timeout(3000)
                    return True

        except Exception:
            continue

    # که Kolkata د تڼۍ یا لینک په بڼه وي
    elements = page.get_by_text(
        re.compile("Kolkata", re.I)
    )

    for i in range(await elements.count()):
        item = elements.nth(i)

        try:
            if await item.is_visible():
                await item.click(timeout=5000)
                print("Kolkata clicked")
                await page.wait_for_timeout(3000)
                return True
        except Exception:
            continue

    return False


async def find_book_button(page):
    patterns = [
        r"^book now$",
        r"^book$",
        r"^register$",
        r"^booking$",
        r"^book exam$"
    ]

    for pattern in patterns:
        for role in ["button", "link"]:
            locator = page.get_by_role(
                role,
                name=re.compile(pattern, re.I)
            )

            if await locator.count() > 0:
                item = locator.first

                try:
                    if await item.is_visible() and await item.is_enabled():
                        return item
                except Exception:
                    pass

    return None


async def main():
    async with async_playwright() as p:

        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context()
        page = await context.new_page()

        try:
            print("Opening Goethe A1 Start Deutsch 1...")

            await page.goto(
                START_URL,
                wait_until="domcontentloaded",
                timeout=60000
            )

            await page.wait_for_timeout(5000)

            # A1 Start Deutsch 1 پاڼه
            print("A1 Start Deutsch 1 page opened.")

            # د Kolkata انتخاب
            selected = await choose_kolkata(page)

            if not selected:
                print("Kolkata option not found.")

            # د Book تڼۍ پیدا کول
            book = await find_book_button(page)

            if book is None:
                send_telegram(
                    "Goethe A1 Start Deutsch 1 پاڼه خلاصه شوه، "
                    "خو د Kolkata یا Book انتخاب په پاڼه کې پیدا نه شو. "
                    "اوس مهال د امتحان نېټې هم نه ښکاري.",
                    page.url
                )
                return

            print("Book button found. Clicking...")

            # د نوې پاڼې یا هماغې پاڼې د بدلون څارنه
            try:
                async with page.expect_popup(timeout=10000) as popup:
                    await book.click(timeout=15000)

                booking_page = await popup.value

            except PlaywrightTimeoutError:
                await book.click(timeout=15000)
                booking_page = page

            await booking_page.wait_for_load_state(
                "domcontentloaded",
                timeout=30000
            )

            await booking_page.wait_for_timeout(4000)

            final_url = booking_page.url

            print("Booking page:", final_url)

            send_telegram(
                "Goethe A1 Kolkata: د Book تڼۍ وروسته پرانیستل شوی لینک:",
                final_url
            )

        except Exception as error:
            print("ERROR:", str(error))

            send_telegram(
                "د Goethe Bot ستونزه:\n" + str(error),
                START_URL
            )

        finally:
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main()) 
