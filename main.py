import asyncio
import re
import requests

from playwright.async_api import async_playwright

# خپل Telegram معلومات دلته ولیکه
BOT_TOKEN = "8711596639:AAG-DlcuHqsfkCTTzzNumBqjtTBPWMEbQ1Y"
CHAT_ID = "8295417969"

# د کولکته د A1 امتحان مستقیم لینک
START_URL = "https://www.goethe.de/ins/in/en/spr/prf/gzsd1.cfm?examId=5E5DCF8E82DAFFD7DCDD02C32A9D0B0E7AD48D7BBF91AFE10AFC0EF8D092C9FCD8C9BBC5D9147D47D4E8FD830ED64E80EFF38F9757D104C8F12CD21398D2CEED"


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


async def main():

    async with async_playwright() as p:

        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context()
        page = await context.new_page()

        try:
            print("Opening Kolkata A1 exam page...")

            await page.goto(
                START_URL,
                wait_until="domcontentloaded",
                timeout=60000
            )

            await page.wait_for_timeout(5000)

            print("Searching for BOOK button...")

            # د BOOK تڼۍ لټول
            book = page.locator(
                "a, button, [role='button']"
            ).filter(
                has_text=re.compile(r"^\s*BOOK\s*$", re.I)
            )

            if await book.count() == 0:
                book = page.get_by_text(
                    re.compile(r"^\s*BOOK\s*$", re.I)
                )

            if await book.count() == 0:
                print("BOOK button not found.")

                send_telegram(
                    "د Kolkata A1 امتحان پاڼه خلاصه شوه، "
                    "خو BOOK تڼۍ پیدا نه شوه. پاڼه خپله وګوره.",
                    page.url
                )
                return

            button = book.first

            if not await button.is_visible():
                send_telegram(
                    "BOOK تڼۍ ښکاري نه. د امتحان پاڼه وګوره.",
                    page.url
                )
                return

            print("BOOK button found. Clicking...")

            # د نوي ټب د خلاصېدو څارنه
            old_pages = list(context.pages)

            await button.click(timeout=20000)

            # د نوې پاڼې یا نوي URL انتظار
            for _ in range(20):
                await page.wait_for_timeout(1000)

                new_pages = [
                    x for x in context.pages
                    if x not in old_pages
                ]

                if new_pages:
                    page = new_pages[0]
                    break

                if page.url != START_URL:
                    break

            await page.wait_for_timeout(3000)

            final_url = page.url

            print("Booking URL:", final_url)

            if final_url != START_URL:
                send_telegram(
                    "د Goethe A1 Kolkata د BOOK تڼۍ کېکاږل شوه.\n"
                    "دا د ثبت نام نوې پاڼه ده:",
                    final_url
                )
            else:
                send_telegram(
                    "BOOK تڼۍ کېکاږل شوه، خو نوی لینک پیدا نه شو. "
                    "ممکن پاڼه په هماغه ټب کې بدلون ته اړتیا ولري.",
                    final_url
                )

        except Exception as error:

            print("ERROR:", str(error))

            send_telegram(
                "Goethe Bot Error:\n" + str(error),
                START_URL
            )

        finally:
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main()) 
