import re
import requests
from playwright.sync_api import sync_playwright

# ====== دلته خپل معلومات ولیکئ ======
BOT_TOKEN = "8711596639:AAG-DlcuHqsfkCTTzzNumBqjtTBPWMEbQ1Y"
CHAT_ID = "8295417969"
# د کلکتې د A1 امتحان رسمي پاڼه (Goethe-Institut Kolkata) دلته پیسټ کړئ
EXAM_PAGE_URL = "https://www.goethe.de/ins/in/en/spr/prf/gzsd1.cfm?examId=5E5DCF8E82DAFFD7DCDD02C32A9D0B0E7AD48D7BBF91AFE10AFC0EF8D092C9FCD8C9BBC5D9147D47D4E8FD830ED64E80EFF38F9757D104C8F12CD21398D2CEED"
# ====================================

BUTTON_REGEX = re.compile(r"book now|book|register|anmeldung|registration open", re.I)


def send_telegram(text):
    r = requests.post(
        f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage",
        data={"chat_id": CHAT_ID, "text": text, "disable_web_page_preview": False},
        timeout=30,
    )
    print("Telegram:", r.status_code, r.text[:200])


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context()
        page = context.new_page()

        try:
            page.goto(EXAM_PAGE_URL, wait_until="domcontentloaded", timeout=60000)
            page.wait_for_timeout(4000)
        except Exception as e:
            print("Website error, will retry next run:", e)
            browser.close()
            return

        # لومړی د A1 برخه/کرښه پیدا کړه، بیا د هغې د بوک بټن
        candidates = page.locator("a, button").filter(has_text=BUTTON_REGEX)
        count = candidates.count()
        print("Found possible booking buttons:", count)

        target = None
        for i in range(count):
            el = candidates.nth(i)
            try:
                if not el.is_visible():
                    continue
                # بټن باید فعال وي (disabled نه وي)
                if el.get_attribute("disabled") is not None:
                    continue
                # د A1 سره تړاو: په نژدې کانتینر کې A1 شتون ولري
                container_text = el.locator(
                    "xpath=ancestor::*[self::tr or self::li or self::article or self::section or self::div][1]"
                ).inner_text()
                if re.search(r"\bA\s?1\b", container_text, re.I):
                    target = el
                    break
            except Exception:
                continue

        if target is None:
            print("No available A1 booking button right now.")
            browser.close()
            return

        pages_before = len(context.pages)
        target.click()  # یوازې کلیک - هیڅ فورمه نه ډکوي او نه سبمیټ کوي
        page.wait_for_timeout(6000)

        # که نوې ټب خلاص شو، هغه واخله
        final_page = context.pages[-1] if len(context.pages) > pages_before else page
        final_url = final_page.url

        msg = (
            "🚨 GOETHE A1 KOLKATA - BOOK BUTTON CLICKED!\n\n"
            f"Final link after clicking Book:\n{final_url}\n\n"
            "ژر دا لینک خلاص کړئ او ثبت نام پوره کړئ."
        )
        send_telegram(msg)
        browser.close()


if __name__ == "__main__":
    main() 
