const { chromium } = require('playwright');
const https = require('https');
const fs = require('fs');
const FormData = require('form-data');

// ====================== ستاسو معلومات ======================
const TELEGRAM_BOT_TOKEN = '9181554674:AAE-KS1Abp0FaWJ1Dilpw-cwmvyTEa4MUGA';
const TELEGRAM_CHAT_ID = '8295417969';
// ==========================================================

// ستاسو نوی لینک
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

    await page.waitForTimeout(5000);

    // سکرین شاټ (اختیاري)
    const screenshotPath = 'goethe.png';
    await page.screenshot({ path: screenshotPath, fullPage: false });

    // د Book بټن قوي لټون
    let clicked = false;
    let finalUrl = page.url();

    // مختلف ممکنه بټنونه
    const selectors = [
      'button:has-text("Book")',
      'a:has-text("Book")',
      'button:has-text("Register")',
      'a:has-text("Register")',
      'button:has-text("Buchen")',
      'a:has-text("Buchen")',
      'text=Book',
      'text=Register',
      'text=Buchen',
      '[class*="btn"]',
      '[class*="button"]',
      'button.green',
      'a.green',
      'button[style*="green"]',
      'input[type="submit"]',
      'button[type="submit"]'
    ];

    for (const selector of selectors) {
      try {
        const elements = await page.\[ (selector);
        for (const element of elements) {
          const text = await element.innerText().catch(() => '');
          const isVisible = await element.isVisible().catch(() => false);
          
          if (isVisible && (text.toLowerCase().includes('book') || text.toLowerCase().includes('register') || text.toLowerCase().includes('buchen'))) {
            console.log('بټن وموندل شو: ' + text);
            await element.click({ timeout: 5000 });
            await page.waitForTimeout(6000);
            finalUrl = page.url();
            clicked = true;
            break;
          }
        }
        if (clicked) break;
      } catch (e) {}
    }

    // که پورته ونه موندل شو، نو ټول بټنونه وګوره
    if (!clicked) {
      try {
        const allButtons = await page. \]('button, a, input[type="submit"]');
        for (const btn of allButtons) {
          const text = await btn.innerText().catch(() => '');
          if (text && (text.toLowerCase().includes('book') || text.toLowerCase().includes('register'))) {
            console.log('بټن وموندل شو (عمومي): ' + text);
            await btn.click({ timeout: 5000 });
            await page.waitForTimeout(6000);
            finalUrl = page.url();
            clicked = true;
            break;
          }
        }
      } catch (e) {}
    }

    // پایله واستوه
    let message;
    if (clicked) {
      message = '✅ Book بټن کلیک شو!\n\nوروستی لینک:\n' + finalUrl;
    } else {
      message = 'ℹ️ Book بټن ونه موندل شو\n\nاوسنی لینک:\n' + finalUrl;
    }

    await sendText(message);

    console.log('کار پای ته ورسېد. کلیک شو؟ ' + clicked);
    console.log('وروستی URL: ' + finalUrl);

  } catch (error) {
    console.error('اصلي خطا:', error.message);
    await sendText('❌ خطا: ' + error.message);
  } finally {
    await browser.close();
  }
})(); 
