import re
import requests
from playwright.sync_api import sync_playwright

# ================== خپل معلومات دلته ولیکئ ==================
BOT_TOKEN = "8711596639:AAG-DlcuHqsfkCTTzzNumBqjtTBPWMEbQ1Y"
CHAT_ID = "8295417969"
EXAM_PAGE_URL = "https://www.goethe.de/ins/in/en/spr/prf/gzsd1.cfm?examId=5E5DCF8E82DAFFD7DCDD02C32A9D0B0E7AD48D7BBF91AFE10AFC0EF8D092C9FCD8C9BBC5D9147D47D4E8FD830ED64E80EFF38F9757D104C8F12CD21398D2CEED"
EXAM_CITY = "Kolkata"  # یوازې د دې ښار د کتار Book بټن کلیک کیږي

# د فورمې معلومات: کیلي = د ساحې نوم (label) په سایټ کې، قیمت = ستاسو معلومات
PROFILE = {
    "first name|given name": "khan",
    "last name|surname|family name": "jan",
    "e-?mail": "kkotwal961@gmail.com",
    "phone|mobile": "+92123456789",
    "date of birth|birth": "01.01.2000",
    "passport": "AB1234567",
    "nationality": "Pakistani",
}

# False = د وروستي Submit/Confirm بټن مخکې درېږي او لینک درکوي
# True  = د وروستي Submit/Confirm بټن هم کلیک کوي (پیسې بیا هم پخپله ورکوئ)
AUTO_SUBMIT = True
# True = هر ځل چې چلیږي ټلګرام ته پیغام + عکس لیږي (د ازمایښت لپاره)
# کله چې کار وکړ، دا False کړئ چې هر ساعت پیغام نه راځي
DEBUG = True
MAX_STEPS = 12
# ============================================================

BOOK_RE = re.compile(r"book now|Book|book|register|anmeldung|registration open", re.I)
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


def find_city_book_button(page, city):
    """Book بټن چې د ټاکل شوي ښار په کتار/کارډ کې وي."""
    selector = "a, button, [role=button], input[type=button], input[type=submit], [class*=btn], [class*=button]"
    fallback = None
    for frame in page.frames:  # د iframe په ګډون ټول
        for el in frame.locator(selector).all():
            try:
                txt = (el.inner_text() or el.get_attribute("value") or "").strip()
                if not (el.is_visible() and el.is_enabled() and BOOK_RE.search(txt)):
                    continue
                if fallback is None:
                    fallback = (el, txt)
                for n in range(1, 7):
                    block = el.locator(f"xpath=ancestor::*[{n}]").inner_text()
                    if len(block) > 2500:
                        break
                    if re.search(city, block, re.I):
                        return el, txt
            except Exception:
                continue
    if fallback:
        print("City text not found near button; using first Book button as fallback.")
    return fallback if fallback else (None, "")


EXACT_BOOK_RE = re.compile(r"^\s*book(\s*now)?\s*$", re.I)

JS_CLICK_BOOK = """() => {
  const re = /^\\s*book(\\s*now)?\\s*$/i;
  const walk = (root) => {
    for (const el of root.querySelectorAll('*')) {
      if (el.shadowRoot && walk(el.shadowRoot)) return true;
      const ok = ['A', 'BUTTON'].includes(el.tagName) || el.getAttribute('role') === 'button';
      if (ok && re.test((el.innerText || el.textContent || '').trim())) {
        el.scrollIntoView(); el.click(); return true;
      }
    }
    return false;
  };
  return walk(document);
}"""


def find_exact_book(page):
    """بټن چې متن یې دقیقاً BOOK وي (لکه ستاسو په عکس کې)."""
    for fr in page.frames:
        for loc in (fr.get_by_role("link", name=EXACT_BOOK_RE),
                    fr.get_by_role("button", name=EXACT_BOOK_RE),
                    fr.get_by_text(EXACT_BOOK_RE)):
            try:
                for el in loc.all():
                    if el.is_visible():
                        return el, "BOOK"
            except Exception:
                pass
    return None, ""


def safe_click(el):
    try:
        el.scroll_into_view_if_needed(timeout=5000)
        el.click(timeout=10000)
    except Exception:
        try:
            el.click(force=True, timeout=5000)
        except Exception:
            el.evaluate("e => e.click()")


def js_click_book(page):
    for fr in page.frames:
        try:
            if fr.evaluate(JS_CLICK_BOOK):
                return True
        except Exception:
            pass
    return False


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            locale="en-IN",
            timezone_id="Asia/Kolkata",
            viewport={"width": 1280, "height": 900},
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36",
        )
        page = context.new_page()
        try:
            page.goto(EXAM_PAGE_URL, wait_until="domcontentloaded", timeout=60000)
            page.wait_for_timeout(3000)
            # د cookie بینر قبول کړه چې بټنونه بند نه کړي
            try:
                page.get_by_role("button", name=re.compile(r"accept all|accept|agree|allow all", re.I)).first.click(timeout=6000)
            except Exception:
                pass
            # نیټې په JavaScript سره وروسته لوډیږي - انتظار وکړه
            page.wait_for_timeout(10000)
        except Exception as e:
            print("Website error:", e)
            browser.close()
            return

        btn, txt = find_exact_book(page)
        if not btn:
            btn, txt = find_city_book_button(page, EXAM_CITY)
        clicked = False
        if not btn:
            clicked = js_click_book(page)  # وروستی لاره: مستقیم JavaScript کلیک
        if not btn and not clicked:
            print(f"No active Book button for {EXAM_CITY} right now.")
            if DEBUG:
                names = []
                for fr in page.frames:
                    for el in fr.locator("a, button, [role=button], input[type=button], input[type=submit]").all():
                        try:
                            t = (el.inner_text() or el.get_attribute("value") or "").strip()
                            if t and el.is_visible():
                                names.append(t[:25])
                        except Exception:
                            pass
                names.append(f"[frames:{len(page.frames)}]")
                snap(page, f"ℹ️ No active Book button for {EXAM_CITY}.\nButtons seen: " + " | ".join(names[:30]))
            browser.close()
            return

        snap(page, f"🟢 Book button found ({EXAM_CITY}). Clicking now...")

        tg_text("🚨 Goethe A1 Kolkata: Book button found, starting booking steps...")

        for step in range(1, MAX_STEPS + 1):
            before = len(context.pages)
            if step == 1 and not clicked:
                safe_click(btn)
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
    try:
        if DEBUG:
            tg_text("✅ Goethe monitor started (test message)")
        main()
    except Exception as e:
        tg_text(f"❌ Script error: {e}")
        raise 
