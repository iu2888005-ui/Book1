const { chromium } = require('playwright');
const https = require('https');
const fs = require('fs');

const TELEGRAM_BOT_TOKEN = '9181554674:AAE-KS1Abp0FaWJ1Dilpw-cwmvyTEa4MUGA';
const TELEGRAM_CHAT_ID = '8295417969';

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

    let clicked = false;
    let finalUrl = page.url();

    // د Book بټن لټون
    try {
      // لومړی هڅه
      const bookButton = await page.$('text=Book');
      if (bookButton) {
        console.log('Book بټن وموندل شو');
        await bookButton.click();
        await page.waitForTimeout(6000);
        finalUrl = page.url();
        clicked = true;
      }
    } catch (e) {
      console.log('لومړۍ هڅه ناکامه');
    }

    // دویمه هڅه
    if (!clicked) {
      try {
        const registerButton = await page.$('text=Register');
        if (registerButton) {
          console.log('Register بټن وموندل شو');
          await registerButton.click();
          await page.waitForTimeout(6000);
          finalUrl = page.url();
          clicked = true;
        }
      } catch (e) {
        console.log('دویمه هڅه ناکامه');
      }
    }

    // دریمه هڅه - ټول بټنونه
    if (!clicked) {
      try {
        const buttons = await page. \]('button');
        for (let i = 0; i < buttons.length; i++) {
          const text = await buttons[i].innerText();
          if (text && text.toLowerCase().indexOf('book') !== -1) {
            console.log('بټن وموندل شو: ' + text);
            await buttons[i].click();
            await page.waitForTimeout(6000);
            finalUrl = page.url();
            clicked = true;
            break;
          }
        }
      } catch (e) {
        console.log('دریمه هڅه ناکامه');
      }
    }

    // پایله
    let message;
    if (clicked) {
      message = '✅ Book بټن کلیک شو!\n\nوروستی لینک:\n' + finalUrl;
    } else {
      message = 'ℹ️ Book بټن ونه موندل شو\n\nاوسنی لینک:\n' + finalUrl;
    }

    await sendText(message);

    console.log('کار پای ته ورسېد');
    console.log('کلیک شو: ' + clicked);
    console.log('URL: ' + finalUrl);

  } catch (error) {
    console.error('خطا:', error.message);
    await sendText('❌ خطا: ' + error.message);
  } finally {
    await browser.close();
  }
})();
