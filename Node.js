const { chromium } = require('playwright');
const https = require('https');
const fs = require('fs');
const FormData = require('form-data');

// ====================== ستاسو معلومات ======================
const TELEGRAM_BOT_TOKEN = '9181554674:AAE-KS1Abp0FaWJ1Dilpw-cwmvyTEa4MUGA';
const TELEGRAM_CHAT_ID = '8295417969';
// ==========================================================

const TARGET_URL = 'https://www.goethe.de/ins/in/en/spr/prf/gzsd1.cfm';

function sendText(text) {
  return new Promise(function(resolve, reject) {
    const url = 'https://api.telegram.org/bot' + TELEGRAM_BOT_TOKEN + '/sendMessage?chat_id=' + TELEGRAM_CHAT_ID + '&text=' + encodeURIComponent(text);
    
    https.get(url, function(res) {
      let data = '';
      res.on('data', function(chunk) { data += chunk; });
      res.on('end', function() {
        console.log('Text Response:', data);
        resolve(data);
      });
    }).on('error', function(err) {
      console.error('Text Error:', err.message);
      reject(err);
    });
  });
}

function sendPhoto(filePath, caption) {
  return new Promise(function(resolve, reject) {
    if (!fs.existsSync(filePath)) {
      return reject(new Error('Screenshot file does not exist'));
    }

    const form = new FormData();
    form.append('chat_id', TELEGRAM_CHAT_ID);
    form.append('caption', caption.substring(0, 1000));
    form.append('photo', fs.createReadStream(filePath), {
      filename: 'goethe.png',
      contentType: 'image/png'
    });

    const req = https.request({
      hostname: 'api.telegram.org',
      path: '/bot' + TELEGRAM_BOT_TOKEN + '/sendPhoto',
      method: 'POST',
      headers: form.getHeaders()
    }, function(res) {
      let data = '';
      res.on('data', function(chunk) { data += chunk; });
      res.on('end', function() {
        console.log('Photo Response:', data);
        resolve(data);
      });
    });

    form.pipe(req);
    req.on('error', function(err) {
      console.error('Photo Error:', err.message);
      reject(err);
    });
  });
}

(async () => {
  console.log('شروع کیږي...');
  
  const browser = await chromium.launch({
    headless: true,
    args: ['--no-sandbox', '--disable-setuid-sandbox']
  });

  const context = await browser.newContext({
    viewport: { width: 1280, height: 900 },
    userAgent: 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
  });

  const page = await context.newPage();

  try {
    console.log('پاڼه خلاصوم...');
    await page.goto(TARGET_URL, {
      waitUntil: 'domcontentloaded',
      timeout: 60000
    });

    await page.waitForTimeout(4000);

    // سکرین شاټ
    const screenshotPath = 'goethe.png';
    await page.screenshot({ path: screenshotPath, fullPage: false });

    // د Book بټن لټون
    let clicked = false;
    let finalUrl = page.url();

    const selectors = [
      'text=Book',
      'text=Register',
      'text=Buchen',
      'text=Book now',
      'text=Register now',
      'a:has-text("Book")',
      'button:has-text("Book")',
      'a:has-text("Register")',
      'button:has-text("Register")',
      'a:has-text("Buchen")',
      'button:has-text("Buchen")'
    ];

    for (const selector of selectors) {
      try {
        const element = await page.$(selector);
        if (element) {
          console.log('بټن وموندل شو: ' + selector);
          await element.click({ timeout: 5000 });
          await page.waitForTimeout(5000);
          finalUrl = page.url();
          clicked = true;
          await page.screenshot({ path: screenshotPath, fullPage: false });
          break;
        }
      } catch (e) {}
    }

    // پیغام
    let message;
    if (clicked) {
      message = '✅ Book بټن کلیک شو!\n\nلینک:\n' + finalUrl;
    } else {
      message = 'ℹ️ Book بټن ونه موندل شو\n\nاوسنی لینک:\n' + finalUrl;
    }

    // لومړی متن
    await sendText(message);

    // بیا عکس
    await sendPhoto(screenshotPath, clicked ? 'وروسته له Book کلیک' : 'اوسنی حالت');

    console.log('بریا! پیغام او عکس واستول شول.');

  } catch (error) {
    console.error('اصلي خطا:', error.message);
    try {
      await sendText('❌ خطا راغله:\n' + error.message);
    } catch (e) {
      console.error('د خطا پیغام هم ونه لیږل شو');
    }
  } finally {
    await browser.close();
  }
})(); 
