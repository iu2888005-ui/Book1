const { chromium } = require('playwright');
const https = require('https');
const fs = require('fs');
const FormData = require('form-data');

// ========== TELEGRAM SETTINGS ==========
const TELEGRAM_BOT_TOKEN = '9181554674:AAE-KS1Abp0FaWJ1Dilpw-cwmvyTEa4MUGA';
const TELEGRAM_CHAT_ID = '8295417969';

// ========== GOETHE WEBSITE ==========
const TARGET_URL =
  'https://www.goethe.de/ins/in/en/spr/prf/gzsd1.cfm';

// ========== SEND TELEGRAM TEXT ==========
function sendText(text) {
  return new Promise((resolve, reject) => {
    const postData = new URLSearchParams({
      chat_id: TELEGRAM_CHAT_ID,
      text: text
    }).toString();

    const req = https.request({
      hostname: 'api.telegram.org',
      path: `/bot${TELEGRAM_BOT_TOKEN}/sendMessage`,
      method: 'POST',
      headers: {
        'Content-Type': 'application/x-www-form-urlencoded',
        'Content-Length': Buffer.byteLength(postData)
      }
    }, (res) => {
      let data = '';

      res.on('data', chunk => data += chunk);

      res.on('end', () => {
        try {
          const result = JSON.parse(data);

          if (!result.ok) {
            reject(new Error(result.description));
          } else {
            console.log('Telegram text sent!');
            resolve(result);
          }
        } catch (err) {
          reject(err);
        }
      });
    });

    req.on('error', reject);
    req.write(postData);
    req.end();
  });
}

// ========== SEND TELEGRAM PHOTO ==========
function sendPhoto(filePath, caption) {
  return new Promise((resolve, reject) => {
    if (!fs.existsSync(filePath)) {
      return reject(new Error('Screenshot not found'));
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
        try {
          const result = JSON.parse(data);

          if (!result.ok) {
            reject(new Error(result.description));
          } else {
            console.log('Telegram photo sent!');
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

// ========== MAIN BOT ==========
(async () => {

  if (!TELEGRAM_BOT_TOKEN) {
    throw new Error('TELEGRAM_BOT_TOKEN is missing');
  }

  const browser = await chromium.launch({
    headless: true
  });

  const page = await browser.newPage({
    viewport: {
      width: 1280,
      height: 900
    }
  });

  const screenshotPath = 'goethe.png';

  try {

    console.log('Goethe website opening...');

    await page.goto(TARGET_URL, {
      waitUntil: 'domcontentloaded',
      timeout: 60000
    });

    await page.waitForTimeout(4000);

    // لومړی Screenshot
    await page.screenshot({
      path: screenshotPath,
      fullPage: false
    });

    // د عکس مطابق اصلي Book بټن
    const bookButton = page.locator(
      '.booking-sticky a[onclick*="gotoExamDetail"]'
    ).first();

    let clicked = false;

    if (
      await bookButton.count() > 0 &&
      await bookButton.isVisible()
    ) {

      console.log('Book button found!');

      await bookButton.scrollIntoViewIfNeeded();

      await bookButton.click({
        timeout: 15000
      });

      clicked = true;

      console.log('Book button clicked!');

      // د پاڼې د بدلون لپاره انتظار
      await page.waitForTimeout(5000);

      await page.screenshot({
        path: screenshotPath,
        fullPage: false
      });

    } else {

      console.log('Book button not found!');

    }

    // وروستی URL
    const finalUrl = page.url();

    // د Telegram پیغام
    const message = clicked
      ? `✅ Goethe Book button clicked!\n\n🌐 Current URL:\n${finalUrl}`
      : `⚠️ Book button not found!\n\n🌐 Current URL:\n${finalUrl}`;

    await sendText(message);

    // Screenshot Telegram ته لېږل
    await sendPhoto(
      screenshotPath,
      clicked
        ? '✅ After clicking Goethe Book button'
        : '⚠️ Goethe current page'
    );

    console.log('All tasks completed!');

  } catch (error) {

    console.error('ERROR:', error);

    try {
      await sendText(
        `❌ Goethe Bot Error:\n${error.message}`
      );
    } catch (telegramError) {
      console.error(telegramError);
    }

  } finally {

    await browser.close();

  }

})(); 
