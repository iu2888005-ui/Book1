import requests
from playwright.sync_api import sync_playwright

# ⬇️ دلته خپل ټوکن او چاټ آی‌ډ ولیکئ (د Secret ته اړتیا نشته) ⬇️
BOT_TOKEN = "9181554674:AAE-KS1Abp0FaWJ1Dilpw-cwmvyTEa4MUGA"  # خپل ټوکن دلته ولیکئ
CHAT_ID = "8295417969"            # خپل چاټ آی‌ډ دلته ولیکئ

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
        page.goto(URL, wait_until="networkidle", timeout=90000)
        page.wait_for_timeout(3000)

        body_text = page.locator("body").inner_text().lower()

        if "403" in body_text and "forbidden" in body_text:
            notify("Goethe: 403 Forbidden — د anti-bot محافظت.")
            raise SystemExit

        if any(x in body_text for x in
               ["no dates", "fully booked", "not available",
                "keine termine", "no exam dates"]):
            notify("ازموینه نشته / ځای نشته.")
            raise SystemExit

        candidates = [
            page.locator('.booking-sticky a[onclick*="gotoExamDetail"]'),
            page.get_by_role("link", name="Book", exact=True),
            page.get_by_role("link", name="Book now", exact=False),
            page.get_by_role("button", name="Book", exact=False),
            page.get_by_role("link", name="Buchen", exact=False),
            page.get_by_role("button", name="Buchen", exact=False),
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
            notify("Book تڼۍ ونه موندل شوه. اسکرین‌شاټ خوندي شو.")
            raise SystemExit

        detail_page = page
        try:
            with page.expect_popup(timeout=10000) as popup_info:
                book.click()
            detail_page = popup_info.value
            detail_page.wait_for_load_state("networkidle", timeout=45000)
        except Exception:
            page.wait_for_load_state("networkidle", timeout=45000)

        notify("Book تڼۍ کلیک شوه!\nURL: " + detail_page.url)
        detail_page.screenshot(path="booking-page.png", full_page=True)

    except SystemExit:
        pass
    except Exception as e:
        notify("ستونزه: " + str(e)[:500])
    finally:
        browser.close() 
