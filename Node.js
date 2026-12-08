const { chromium } = require('playwright');
const https = require('https');
const fs = require('fs');
const FormData = require('form-data');

// ====================== ستاسو معلومات ======================
const TELEGRAM_BOT_TOKEN = '9181554674:AAE-KS1Abp0FaWJ1Dilpw-cwmvyTEa4MUGA';
const TELEGRAM_CHAT_ID = '8295417969';
// ==========================================================

const TARGET_URL = 'https://www.goethe.de/ins/in/en/spr/prf/gzsd1.cfm?examId=0808CED2D18FF28089DF519079C90C0428DF8A7ABE90FAE75FF955A28590CFAADDCABD9D8F14791F88BCFDD457D21F8DBBA889C404D6079BA42BD610C8DF9FE7';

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
    form.append('caption', caption);
    form.append('photo', fs.createReadStream(filePath));

    const headers = form.getHeaders();

    const req = https.request({
      hostname: 'api.telegram.org',
      path: '/bot' + TELEGRAM_BOT_TOKEN + '/sendPhoto',
      method: 'POST',
      headers: headers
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

  const page = await browser.newPage({
    viewport: { width: 1280, height: 900 }
  });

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
      'button:has-text("Register")'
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

    // لومړی متن واستوه
    await sendText(message);

    // بیا عکس هڅه وکړه
    try {
      await sendPhoto(screenshotPath, clicked ? 'وروسته له Book کلیک' : 'اوسنی حالت');
    } catch (photoError) {
      console.log('عکس ونه لیږل شو:', photoError.message);
      await sendText('⚠️ عکس ونه لیږل شو، خو لینک پورته دی.');
    }

    console.log('کار پای ته ورسېد.');

  } catch (error) {
    console.error('اصلي خطا:', error.message);
    await sendText('❌ خطا: ' + error.message);
  } finally {
    await browser.close();
  }
})(); 
