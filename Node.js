
const { chromium } = require('playwright');
const https = require('https');
const fs = require('fs');
const FormData = require('form-data');

// ===== Telegram Settings =====
const TELEGRAM_BOT_TOKEN = '8711596639:AAEaP81jlm-ZUWgfU38bSof5vmw6D0WgZlc ';
const TELEGRAM_CHAT_ID = '8295417969';

// ===== Goethe Website =====
const TARGET_URL =
  'https://www.goethe.de/ins/in/en/spr/prf/gzsd1.cfm';

// Send Telegram Text
function sendText(text) {
  return new Promise((resolve, reject) => {
    const url =
      `https://api.telegram.org/bot${TELEGRAM_BOT_TOKEN}/sendMessage` +
      `?chat_id=${TELEGRAM_CHAT_ID}&text=${encodeURIComponent(text)}`;

    https.get(url, (res) => {
      let data = '';

      res.on('data', chunk => data += chunk);

      res.on('end', () => {
        console.log('Text response:', data);

        try {
          const result = JSON.parse(data);

          if (!result.ok) {
            reject(new Error(result.description));
          } else {
            resolve(result);
          }
        } catch (err) {
          reject(err);
        }
      });
    }).on('error', reject);
  });
}

// Send Telegram Screenshot
function sendPhoto(filePath, caption) {
  return new Promise((resolve, reject) => {
    if (!fs.existsSync(filePath)) {
      return reject(new Error('Screenshot file not found'));
    }

    const form = new FormData();

    form.append('chat_id', TELEGRAM_CHAT_ID);
    form.append('caption', caption.substring(0, 1024));
    form.append('photo', fs.createReadStream(filePath));

    const req = https.request({
      hostname: 'api.telegram.org',
      path: `/bot${TELEGRAM_BOT_TOKEN}/sendPhoto`,
      method: 'POST',
      headers: form.getHeaders()
    }, (res) => {
      let data = '';

      res.on('data', chunk => data += chunk);

      res.on('end', () => {
        console.log('Photo response:', data);

        try {
          const result = JSON.parse(data);

          if (!result.ok) {
            reject(new Error(result.description));
          } else {
            resolve(result);
          }
        } catch (err) {
          reject(err);
        }
      });
    });

    req.on('error', reject);
    form.pipe(req);
  });
}

// Main Function
(async () => {
  const browser = await chromium.launch({
    headless: true
  });

  const page = await browser.newPage({
    viewport: {
      width: 1280,
      height: 900
    }
  });

  try {
    console.log('پاڼه خلاصوم...');

    await page.goto(TARGET_URL, {
      waitUntil: 'domcontentloaded',
      timeout: 60000
    });

    await page.waitForTimeout(4000);

    const screenshotPath = 'goethe.png';

    // لومړنی Screenshot
    await page.screenshot({
      path: screenshotPath,
      fullPage: false
    });

    let clicked = false;
    let finalUrl = page.url();

    const possibleButtons = [
      'text=Book',
      'text=Register',
      'text=Buchen',
      'text=Book now',
      'text=Register now',
      'a:has-text("Book")',
      'button:has-text("Book")',
      'a:has-text("Register")',
      'button:has-text("Register")'
    ];

    for (const selector of possibleButtons) {
      try {
        const el = page.locator(selector).first();

        if (await el.count() > 0 && await el.isVisible()) {
          await el.click({ timeout: 3000 });

          await page.waitForTimeout(5000);

          finalUrl = page.url();
          clicked = true;

          await page.screenshot({
            path: screenshotPath,
            fullPage: false
          });

          break;
        }
      } catch (err) {
        console.log('Selector skipped:', selector);
      }
    }

    // Telegram Message
    const msg = clicked
      ? `✅ Book کلیک شو!\n\nلینک:\n${finalUrl}`
      : `ℹ️ Book بټن ونه موندل شو\n\nاوسنی لینک:\n${finalUrl}`;

    await sendText(msg);

    // Telegram Screenshot
    await sendPhoto(
      screenshotPath,
      clicked ? 'وروسته له Book کلیک' : 'اوسنی حالت'
    );

    console.log('بریا! پیغام او عکس واستول شول.');

  } catch (err) {
    console.error(err);

    try {
      await sendText(`❌ خطا: ${err.message}`);
    } catch (telegramError) {
      console.error('Telegram error:', telegramError);
    }

  } finally {
    await browser.close();
  }
})();
