const { chromium } = require('playwright');
const https = require('https');
const fs = require('fs');
const FormData = require('form-data'); // که نه وي نو: npm install form-data

// ====== دلته خپل ټوکن او چت آی ډي ولیکئ ======
const TELEGRAM_BOT_TOKEN = '8711596639:AAG-DlcuHqsfkCTTzzNumBqjtTBPWMEbQ1Y';
const TELEGRAM_CHAT_ID = '8295417969';
// ==============================================

const TARGET_URL = 'https://www.goethe.de/ins/in/en/spr/prf/gzsd1.cfm';

async function sendTelegramText(text) {
  const url = `https://api.telegram.org/bot\( {TELEGRAM_BOT_TOKEN}/sendMessage?chat_id= \){TELEGRAM_CHAT_ID}&text=${encodeURIComponent(text)}`;
  return new Promise((resolve, reject) => {
    https.get(url, res => {
      let data = '';
      res.on('data', c => data += c);
      res.on('end', () => resolve(data));
    }).on('error', reject);
  });
}

async function sendTelegramPhoto(filePath, caption) {
  return new Promise((resolve, reject) => {
    const form = new FormData();
    form.append('chat_id', TELEGRAM_CHAT_ID);
    form.append('caption', caption);
    form.append('photo', fs.createReadStream(filePath));

    const req = https.request({
      hostname: 'api.telegram.org',
      path: `/bot${TELEGRAM_BOT_TOKEN}/sendPhoto`,
      method: 'POST',
      headers: form.getHeaders()
    }, res => {
      let data = '';
      res.on('data', c => data += c);
      res.on('end', () => resolve(data));
    });

    form.pipe(req);
    req.on('error', reject);
  });
}

(async () => {
  const browser = await chromium.launch({ headless: true });
  const context = await browser.newContext({
    viewport: { width: 1280, height: 900 },
    userAgent: 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
  });
  const page = await context.newPage();

  try {
    console.log('پاڼه خلاصوم...');
    await page.goto(TARGET_URL, { waitUntil: 'domcontentloaded', timeout: 60000 });
    await page.waitForTimeout(3000);

    // سکرین شاټ واخله
    const screenshotPath = 'goethe-page.png';
    await page.screenshot({ path: screenshotPath, fullPage: true });

    // د Book بټن لټون (د مختلفو ممکنه متنونو سره)
    const bookSelectors = [
      'button:has-text("Book")',
      'a:has-text("Book")',
      'button:has-text("Register")',
      'a:has-text("Register")',
      'button:has-text("Buchen")',
      'a:has-text("Buchen")',
      '[class*="book"]',
      '[class*="register"]',
      'text=Book now',
      'text=Register now'
    ];

    let clicked = false;
    let finalUrl = page.url();

    for (const selector of bookSelectors) {
      try {
        const btn = await page.$(selector);
        if (btn) {
          console.log(`بټن وموندل شو: ${selector}`);
          await btn.click({ timeout: 5000 });
          await page.waitForTimeout(4000); // انتظار وکړئ چې پاڼه بدل شي
          finalUrl = page.url();
          clicked = true;
          break;
        }
      } catch (e) {}
    }

    // وروستی سکرین شاټ (که کلیک شوی وي)
    if (clicked) {
      await page.screenshot({ path: screenshotPath, fullPage: true });
    }

    // ټلګرام ته واستوه
    const message = clicked
      ? `✅ Book بټن کلیک شو!\n\nوروستی لینک:\n${finalUrl}`
      : `ℹ️ Book بټن ونه موندل شو (ممکن سلاټونه نه وي).\n\nاوسنی لینک:\n${finalUrl}`;

    await sendTelegramText(message);
    await sendTelegramPhoto(screenshotPath, clicked ? 'وروسته له Book کلیک' : 'اوسنی حالت');

    console.log('پیغام او عکس واستول شول.');
    console.log('وروستی URL:', finalUrl);

  } catch (err) {
    console.error(err);
    await sendTelegramText(`❌ خطا: ${err.message}`);
  } finally {
    await browser.close();
  }
})(); 
