import asyncio
import re
import requests

from playwright.async_api import async_playwright, TimeoutError as PlaywrightTimeoutError


# ==================================
# خپل نوي Telegram معلومات دلته ولیکه
# ==================================

BOT_TOKEN = "8711596639:AAG-DlcuHqsfkCTTzzNumBqjtTBPWMEbQ1Y"
CHAT_ID = "8295417969"


# د Goethe رسمي A1 پاڼه
START_URL = "https://www.goethe.de/ins/in/en/spr/prf/gzsd1.cfm"


# ==================================
# Telegram ته د لینک لېږلو برخه
# ==================================

def send_telegram(message, url=None):

    api = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"

    data = {
        "chat_id": CHAT_ID,
        "text": message
    }

    if url:
        data["reply_markup"] = {
            "inline_keyboard": [[
                {
                    "text": "CONTINUE",
                    "url": url
                }
            ]]
        }

    response = requests.post(
        api,
        json=data,
        timeout=30
    )

    print("Telegram response:", response.text)

    response.raise_for_status()


# ==================================
# د Book او Register تڼۍ پیدا کول
# ==================================

async def find_booking_button(page):

    elements = page.locator(
        "a, button, [role='button']"
    )

    count = await elements.count()

    keywords = [
        "book now",
        "book",
        "register",
        "registration",
        "booking",
        "anmelden"
    ]

    for i in range(count):

        element = elements.nth(i)

        try:
            if not await element.is_visible():
                continue

            text = (await element.inner_text()).strip().lower()

            if not text:
                continue

            if any(word in text for word in keywords):
                if await element.is_enabled():
                    print("Button found:", text)
                    return element

        except Exception:
            continue

    return None


# ==================================
# اصلي پروګرام
# ==================================

async def main():

    print("Opening Goethe A1 website...")

    async with async_playwright() as p:

        browser = await p.chromium.launch(
            headless=True
        )

        context = await browser.new_context()

        page = await context.new_page()

        try:

            await page.goto(
                START_URL,
                wait_until="domcontentloaded",
                timeout=60000
            )

            await page.wait_for_timeout(5000)

            print("Goethe website opened.")

            # د Book تڼۍ پیدا کول
            button = await find_booking_button(page)

            if button is None:

                print("Booking button not found.")

                send_telegram(
                    "Goethe A1 پاڼه خلاصه شوه، خو Book/Register تڼۍ پیدا نه شوه.",
                    page.url
                )

                await browser.close()
                return

            print("Clicking booking button...")

            # د نوې پاڼې د خلاصېدو څارنه
            popup_task = asyncio.create_task(
                context.wait_for_event(
                    "page",
                    timeout=12000
                )
            )

            await button.click(timeout=15000)

            try:

                booking_page = await popup_task

                await booking_page.wait_for_load_state(
                    "domcontentloaded",
                    timeout=30000
                )

            except PlaywrightTimeoutError:

                booking_page = page

            await booking_page.wait_for_timeout(5000)

            final_url = booking_page.url

            print("Final booking URL:", final_url)

            # Telegram ته د وروستي لینک لېږل
            if final_url and final_url.startswith("http"):

                send_telegram(
                    "Goethe A1: د Book تڼۍ کېکاږل شوه.\n"
                    "دا د پرانیستل شوې پاڼې لینک دی:",
                    final_url
                )

                print("Link successfully sent to Telegram.")

            else:

                send_telegram(
                    "د بکینګ لینک پیدا نه شو.",
                    START_URL
                )

        except Exception as error:

            print("ERROR:", str(error))

            try:
                send_telegram(
                    "Goethe Bot Error:\n" + str(error),
                    START_URL
                )
            except Exception as telegram_error:
                print("Telegram error:", telegram_error)

        finally:

            await browser.close()


if __name__ == "__main__":

    asyncio.run(main()) 
