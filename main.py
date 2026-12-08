import requests
from playwright.sync_api import sync_playwright
import os

# ⬇️ خپل ټوکن او CHAT_ID دلته ولیکئ ⬇️
BOT_TOKEN = "9181554674:AAE-KS1Abp0FaWJ1Dilpw-cwmvyTEa4MUGA"
CHAT_ID = "8295417969"

# د نوي ډیلي A1 (Start Deutsch 1) ازموینې پاڼې لینک
URL = "https://www.goethe.de/ins/in/en/spr/prf/gzsd1.cfm?examId=0808CED2D18FF28089DF519079C90C0428DF8A7ABE90FAE75FF955A28590CFAADDCABD9D8F14791F88BCFDD457D21F8DBBA889C404D6079BA42BD610C8DF9FE7"

def notify(text):
    try:
        requests.post(
            f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage",
            data={"chat_id": CHAT_ID, "text": text[:4000]},
            timeout=30,
        ).raise_for_status()
    except Exception as e:
        print("Telegram error:", e)

def send_photo(photo_path, caption=""):
    """د ټیلیګرام له لارې عکس لیږل"""
    try:
        with open(photo_path, "rb") as photo:
            requests.post(
                f"https://api.telegram.org/bot{BOT_TOKEN}/sendPhoto",
                data={"chat_id": CHAT_ID, "caption": caption[:1024]},
                files={"photo": photo},
                timeout=60,
            ).raise_for_status()
    except Exception as e:
        print("Telegram photo error:", e)

with sync_playwright() as p:
    browser = p.chromium.launch(
        headless=True,
        args=["--disable-blink-features=AutomationControlled", "--no-sandbox"],
    )
    context = browser.new_context(
        user_agent=("Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/124.0.0.0 Safari/537.36"),
        locale="en-US",
        viewport={"width": 1366, "height": 768},
    )
    context.add_init_script(
        "Object.defineProperty(navigator,'webdriver',{get:()=>undefined})"
    )
    page = context.new_page()

    try:
        # 1. د ازموینې پاڼې خلاصول
        page.goto(URL, wait_until="networkidle", timeout=90000)
        page.wait_for_timeout(3000)

        body_text = page.locator("body").inner_text().lower()

        # د 403 یا د ځای نشتوالي چک
        if "403" in body_text and "forbidden" in body_text:
            notify("Goethe: 403 Forbidden — د anti-bot محافظت.")
            raise SystemExit

        if any(x in body_text for x in
               ["no dates", "fully booked", "not available",
                "keine termine", "no exam dates", "sold out"]):
            notify("ازموینه نشته / ځای نشته (نوی ډیلي A1).")
            raise SystemExit

        # 2. د Book تڼۍ لټول
        candidates = [
            page.locator('.booking-sticky a[onclick*="gotoExamDetail"]'),
            page.get_by_role("link", name="Book", exact=True),
            page.get_by_role("link", name="Book now", exact=True),
            page.get_by_role("button", name="Book", exact=True),
            page.get_by_role("link", name="Buchen", exact=True),
            page.get_by_role("button", name="Buchen", exact=True),
            page.locator('a:has-text("Book")'),
        ]

        book = None
        for loc in candidates:
            try:
                if loc.count() > 0 and loc.first.is_visible():
                    book = loc.first
                    break
            except Exception:
                continue

        if book is None:
            page.screenshot(path="no-book-button.png", full_page=True)
            notify("Book تڼۍ ونه موندل شوه (نوی ډیلي A1). اسکرین‌شاټ خوندي شو.")
            send_photo("no-book-button.png", "Book تڼۍ ونه موندل شوه")
            raise SystemExit

        # 3. کلیک کول او د نوې پاڼې (popup) یا هم‌هغې پاڼې انتظار
        detail_page = page
        try:
            with page.expect_popup(timeout=10000) as popup_info:
                book.click()
            detail_page = popup_info.value
            detail_page.wait_for_load_state("networkidle", timeout=45000)
        except Exception:
            page.wait_for_load_state("networkidle", timeout=45000)

        # 4. د لینک او عکس لیږل
        final_url = detail_page.url
        detail_page.screenshot(path="booking-page.png", full_page=True)
        
        notify(f"✅ د نوي ډیلي A1 ازموینې Book تڼۍ کلیک شوه!\nلینک: {final_url}")
        send_photo("booking-page.png", "د ازموینې د تفصیل پاڼې سکرین شاټ")

    except SystemExit:
        pass
    except Exception as e:
        notify("ستونزه: " + str(e)[:500])
    finally:
        browser.close() 
