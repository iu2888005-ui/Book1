const { chromium } = require('playwright');
const https = require('https');
const fs = require('fs');
const FormData = require('form-data');

// ========== TELEGRAM SETTINGS ==========
const TELEGRAM_BOT_TOKEN = '9181554674:AAE-KS1Abp0FaWJ1Dilpw-cwmvyTEa4MUGA';
const TELEGRAM_CHAT_ID = '8295417969';

// ========== GOETHE TARGET URL ==========
const TARGET_URL =
  'https://www.goethe.de/ins/in/en/spr/prf/gzsd1.cfm?examId=0808CED2D18FF28089DF519079C90C0428DF8A7ABE90FAE75FF955A28590CFAADDCABD9D8F14791F88BCFDD457D21F8DBBA889C404D6079BA42BD610C8DF9FE7';

// ========== SEND TELEGRAM TEXT ==========
function sendText(text) {
  return new Promise(function(resolve, reject) {

    const url =
      'https://api.telegram.org/bot' +
      TELEGRAM_BOT_TOKEN +
      '/sendMessage?chat_id=' +
      TELEGRAM_CHAT_ID +
      '&text=' +
      encodeURIComponent(text);

    https.get(url, function(res) {

      let data = '';

      res.on('data', function(chunk) {
        data += chunk;
      });

      res.on('end', function() {
        console.log('Telegram Text:', data);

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

    }).on('error', function(err) {
      reject(err);
    });

  });
}

// ========== SEND TELEGRAM PHOTO ==========
function sendPhoto(filePath, caption) {
  return new Promise(function(resolve, reject) {

    if (!fs.existsSync(filePath)) {
      return reject(new Error('Screenshot not found'));
    }

    const form = new FormData();

    form.append('chat_id', TELEGRAM_CHAT_ID);
    form.append('caption', caption.substring(0, 1024));
    form.append('photo', fs.createReadStream(filePath));

    const req = https.request({

      hostname: 'api.telegram.org',

      path:
        '/bot' +
        TELEGRAM_BOT_TOKEN +
        '/sendPhoto',

      method: 'POST',

      headers: form.getHeaders()

    }, function(res) {

      let data = '';

      res.on('data', function(chunk) {
        data += chunk;
      });

      res.on('end', function() {

        console.log('Telegram Photo:', data);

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

// ========== MAIN BOT ==========
(async function() {

  if (!TELEGRAM_BOT_TOKEN ||
      TELEGRAM_BOT_TOKEN === 'YOUR_NEW_BOT_TOKEN') {
    throw new Error('Telegram Bot Token is missing');
  }

  console.log('Bot Starting...');

  const browser = await chromium.launch({

    headless: true,

    args: [
      '--no-sandbox',
      '--disable-setuid-sandbox'
    ]

  });

  const context = await browser.newContext({

    viewport: {
      width: 1280,
      height: 900
    }

  });

  const page = await context.newPage();

  const screenshotPath = 'goethe.png';

  try {

    console.log('Goethe Website Opening...');

    // ========== OPEN WEBSITE ==========

    const response = await page.goto(TARGET_URL, {

      waitUntil: 'domcontentloaded',

      timeout: 60000

    });

    await page.waitForTimeout(5000);

    const status = response ? response.status() : 0;

    console.log('HTTP Status:', status);

    // ========== CHECK FORBIDDEN ==========

    if (status === 403) {

      await page.screenshot({

        path: screenshotPath,

        fullPage: false

      });

      await sendText(
        '⚠️ Goethe returned HTTP 403 Forbidden.\n\n' +
        'The website refused the request.\n\n' +
        'URL:\n' + page.url()
      );

      await sendPhoto(
        screenshotPath,
        '⚠️ Goethe Forbidden Error'
      );

      return;
    }

    // ========== FIRST SCREENSHOT ==========

    await page.screenshot({

      path: screenshotPath,

      fullPage: false

    });

    // ========== FIND BOOK BUTTON ==========

    let clicked = false;

    const bookButton = page.locator(
      '.booking-sticky a[onclick*="gotoExamDetail"]'
    ).first();

    if (
      await bookButton.count() > 0 &&
      await bookButton.isVisible()
    ) {

      console.log('Book Button Found!');

      await bookButton.scrollIntoViewIfNeeded();

      await bookButton.click({

        timeout: 15000

      });

      clicked = true;

      console.log('Book Button Clicked!');

      // Wait for navigation or page update
      await page.waitForTimeout(8000);

      await page.screenshot({

        path: screenshotPath,

        fullPage: false

      });

    } else {

      console.log('Book Button Not Found!');

    }

    // ========== GET FINAL URL ==========

    const finalUrl = page.url();

    // ========== CREATE MESSAGE ==========

    let message;

    if (clicked) {

      message =
        '✅ Goethe Book Button Clicked!\n\n' +
        '🌐 Final URL:\n' +
        finalUrl;

    } else {

      message =
        'ℹ️ Book Button Not Found!\n\n' +
        '🌐 Current URL:\n' +
        finalUrl;

    }

    // ========== SEND TELEGRAM MESSAGE ==========

    await sendText(message);

    // ========== SEND SCREENSHOT ==========

    await sendPhoto(

      screenshotPath,

      clicked
        ? '✅ After Goethe Book Click'
        : 'ℹ️ Goethe Current Page'

    );

    console.log('==========================');

    console.log('BOT COMPLETED');

    console.log('Clicked:', clicked);

    console.log('Final URL:', finalUrl);

    console.log('==========================');

  } catch (error) {

    console.error('ERROR:', error.message);

    try {

      await sendText(

        '❌ Goethe Bot Error:\n' +
        error.message

      );

    } catch (telegramError) {

      console.error(
        'Telegram Error:',
        telegramError.message
      );

    }

  } finally {

    await browser.close();

    console.log('Browser Closed');

  }

})(); 
