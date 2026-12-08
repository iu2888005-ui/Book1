const { chromium } = require('playwright');
const https = require('https');
const fs = require('fs');
const FormData = require('form-data');

// ================================
// TELEGRAM CONFIGURATION
// ================================

const TELEGRAM_BOT_TOKEN = '8711596639:AAG-DlcuHqsfkCTTzzNumBqjtTBPWMEbQ1Y';
const TELEGRAM_CHAT_ID = '8295417969';

// ================================
// GOETHE WEBSITE
// ================================

const TARGET_URL =
  'https://www.goethe.de/ins/in/en/spr/prf/gzsd1.cfm';

const SCREENSHOT = 'goethe-page.png';

// ================================
// SEND TELEGRAM TEXT
// ================================

function sendTelegramText(text) {
  return new Promise((resolve, reject) => {
    const data = new URLSearchParams({
      chat_id: TELEGRAM_CHAT_ID,
      text
    }).toString();

    const req = https.request({
      hostname: 'api.telegram.org',
      path: `/bot${TELEGRAM_BOT_TOKEN}/sendMessage`,
      method: 'POST',
      headers: {
        'Content-Type': 'application/x-www-form-urlencoded',
        'Content-Length': Buffer.byteLength(data)
      }
    }, res => {
      let body = '';

      res.on('data', chunk => body += chunk);

      res.on('end', () => {
        if (res.statusCode >= 200 && res.statusCode < 300) {
          resolve(body);
        } else {
          reject(new Error(body));
        }
      });
    });

    req.on('error', reject);
    req.write(data);
    req.end();
  });
}

// ================================
// SEND TELEGRAM PHOTO
// ================================

function sendTelegramPhoto(file, caption) {
  return new Promise((resolve, reject) => {
    const form = new FormData();

    form.append('chat_id', TELEGRAM_CHAT_ID);
    form.append('caption', caption);
    form.append('photo', fs.createReadStream(file));

    const req = https.request({
      hostname: 'api.telegram.org',
      path: `/bot${TELEGRAM_BOT_TOKEN}/sendPhoto`,
      method: 'POST',
      headers: form.getHeaders()
    }, res => {
      let body = '';

      res.on('data', chunk => body += chunk);

      res.on('end', () => {
        if (res.statusCode >= 200 && res.statusCode < 300) {
          resolve(body);
        } else {
          reject(new Error(body));
        }
      });
    });

    req.on('error', reject);
    form.pipe(req);
  });
}

// ================================
// MAIN FUNCTION
// ================================

(async () => {
  let browser;

  try {

    // Check Telegram configuration
    if (
      TELEGRAM_BOT_TOKEN === 'YOUR_BOT_TOKEN_HERE' ||
      TELEGRAM_CHAT_ID === 'YOUR_CHAT_ID_HERE' ||
      !TELEGRAM_BOT_TOKEN ||
      !TELEGRAM_CHAT_ID
    ) {
      throw new Error('Telegram Token او Chat ID داخل کړئ.');
    }

    // Launch browser
    browser = await chromium.launch({
      headless: true
    });

    const context = await browser.newContext({
      viewport: {
        width: 1280,
        height: 900
      }
    });

    const page = await context.newPage();

    console.log('Goethe website opening...');

    // Open Goethe website
    const response = await page.goto(TARGET_URL, {
      waitUntil: 'domcontentloaded',
      timeout: 60000
    });

    const status = response?.status();

    console.log('HTTP Status:', status);

    await page.waitForTimeout(3000);

    // Take screenshot
    await page.screenshot({
      path: SCREENSHOT,
      fullPage: true
    });

    // Check 403 error
    if (status === 403) {

      await sendTelegramText(
        '⛔ Goethe website returned 403 Forbidden.\n' +
        'GitHub Actions access may be blocked.\n' +
        'No booking was made.'
      );

      await sendTelegramPhoto(
        SCREENSHOT,
        'Goethe 403 Forbidden'
      );

      return;
    }

    // Check website response
    if (!response || !response.ok()) {
      throw new Error(`Website returned HTTP ${status}`);
    }

    // Find official booking links
    const links = await page.locator('a').evaluateAll(anchors =>
      anchors.map(a => ({
        text: (a.innerText || '').trim(),
        href: a.href
      })).filter(a =>
        /book|register|buchen|exam|appointment/i.test(a.text) &&
        a.href.startsWith('http')
      )
    );

    console.log('Possible booking links:', links);

    // No booking link found
    if (links.length === 0) {

      await sendTelegramText(
        'ℹ️ No booking link found.\n' +
        'Please check the website manually:\n' +
        page.url()
      );

    } else {

      // Open first booking link
      const bookingLink = links[0].href;

      await page.goto(bookingLink, {
        waitUntil: 'domcontentloaded',
        timeout: 60000
      });

      await page.waitForTimeout(3000);

      // Screenshot booking page
      await page.screenshot({
        path: SCREENSHOT,
        fullPage: true
      });

      // Send booking link to Telegram
      await sendTelegramText(
        '🔔 Goethe booking link found!\n\n' +
        'Booking page:\n' +
        page.url() +
        '\n\nPlease complete and confirm the booking manually.'
      );
    }

    // Send screenshot
    await sendTelegramPhoto(
      SCREENSHOT,
      'Goethe booking page status'
    );

    console.log('Finished.');

  } catch (error) {

    console.error(error);

    try {
      await sendTelegramText(
        '❌ Goethe bot error:\n' +
        error.message
      );
    } catch (telegramError) {
      console.error(
        'Telegram error:',
        telegramError.message
      );
    }

  } finally {

    if (browser) {
      await browser.close();
    }

  }

})(); 
