import re
import requests
from playwright.sync_api import sync_playwright

# ================== خپل معلومات دلته ولیکئ ==================
BOT_TOKEN = "8711596639:AAG-DlcuHqsfkCTTzzNumBqjtTBPWMEbQ1Y "
CHAT_ID = "8295417969 "
EXAM_PAGE_URL = "https://www.goethe.de/ins/in/en/spr/prf/gzsd1.cmf"

# د فورمې معلومات: کیلي = د ساحې نوم (label) په سایټ کې، قیمت = ستاسو معلومات
PROFILE = {
    "first name|given name": "khan",
    "last name|surname|family name": "jan",
    "e-?mail": "kkotwal961@email.com",
    "phone|mobile": "+92123456789",
    "date of birth|birth": "01.01.2000",
    "passport": "AB1234567",
    "nationality": "Pakistani",
}

# False = د وروستي Submit/Confirm بټن مخکې درېږي او لینک درکوي
# True  = د وروستي Submit/Confirm بټن هم کلیک کوي (پیسې بیا هم پخپله ورکوئ)
AUTO_SUBMIT = False
MAX_STEPS = 12
# ============================================================

BOOK_RE = re.compile(r"book now|Book|register|anmeldung|registration open", re.I)
NEXT_RE = re.compile(r"^\s*(next|continue|proceed|weiter|select|book now|book|register)\s*$", re.I)
FINAL_RE = re.compile(r"submit|confirm|complete|place order|finish|bindend", re.I)
PAYMENT_RE = re.compile(r"pay now|make payment|upi|neft|net banking|credit card|debit card", re.I)
CAPTCHA_RE = re.compile(r"captcha|i'?m not a robot|verify you are human", re.I)


def tg_text(text):
    r = requests.post(f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage",
                      data={"chat_id": CHAT_ID, "text": text}, timeout=30)
    print("TG text:", r.status_code)


def tg_photo(png, caption):
    r = requests.post(f"https://api.telegram.org/bot{BOT_TOKEN}/sendPhoto",
                      data={"chat_id": CHAT_ID, "caption": caption[:1000]},
                      files={"photo": ("page.png", png)}, timeout=60)
    print("TG photo:", r.status_code)


def snap(page, note):
    try:
        tg_photo(page.screenshot(full_page=True), f"{note}\n{page.url}")
    except Exception as e:
        tg_text(f"{note}\n{page.url}\n(screenshot failed: {e})")


def fill_profile(page):
    for label, value in PROFILE.items():
        try:
            loc = page.get_by_label(re.compile(label, re.I)).first
            if loc.is_visible() and not loc.input_value():
                loc.fill(value)
        except Exception:
            pass
    try:  # شرایط/privacy checkbox
        for cb in page.get_by_label(re.compile(r"terms|agree|accept|privacy|conditions", re.I)).all():
            if cb.is_visible() and not cb.is_checked():
                cb.check()
    except Exception:
        pass


def find_button(page, regex):
    for el in page.locator("a, button, input[type=submit]").all():
        try:
            txt = (el.inner_text() or el.get_attribute("value") or "").strip()
            if el.is_visible() and el.is_enabled() and regex.search(txt):
                return el, txt
        except Exception:
            continue
    return None, ""


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context()
        page = context.new_page()
        try:
            page.goto(EXAM_PAGE_URL, wait_until="domcontentloaded", timeout=60000)
            page.wait_for_timeout(4000)
        except Exception as e:
            print("Website error:", e)
            browser.close()
            return

        btn, txt = find_button(page, BOOK_RE)
        if not btn:
            print("No booking button yet.")
            browser.close()
            return

        tg_text("🚨 Goethe A1 Kolkata: Book button found, starting booking steps...")

        for step in range(1, MAX_STEPS + 1):
            before = len(context.pages)
            if step == 1:
                btn.click()
            page.wait_for_timeout(5000)
            if len(context.pages) > before:
                page = context.pages[-1]
                page.wait_for_load_state("domcontentloaded")

            body = page.inner_text("body")

            if CAPTCHA_RE.search(body) or page.locator("iframe[src*='captcha'], iframe[src*='recaptcha'], iframe[src*='hcaptcha']").count():
                snap(page, f"⚠️ Step {step}: CAPTCHA found. Open this link NOW and solve it yourself.")
                break

            fill_profile(page)

            if PAYMENT_RE.search(body):
                snap(page, f"💳 Step {step}: Payment page reached. Open this link and pay yourself.")
                break

            final_btn, final_txt = find_button(page, FINAL_RE)
            if final_btn:
                if not AUTO_SUBMIT:
                    snap(page, f"✅ Step {step}: Ready to submit ('{final_txt}'). Open this link and confirm.")
                    break
                final_btn.click()
                page.wait_for_timeout(6000)
                snap(page, f"📨 Step {step}: Clicked '{final_txt}'. Check status / pay now.")
                break

            if step > 1 or True:
                nxt, nxt_txt = find_button(page, NEXT_RE)
                if not nxt:
                    snap(page, f"ℹ️ Step {step}: No next button found. Continue manually from this link.")
                    break
                if step > 1:
                    nxt.click()
                snap(page, f"Step {step}: moved forward ('{nxt_txt}')")
        else:
            snap(page, "ℹ️ Max steps reached. Continue manually from this link.")

        browser.close()


if __name__ == "__main__":
    main() 
