const { chromium } = require('playwright');
const https = require('https');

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
      waitUntil: 'networkidle',
      timeout: 60000
    });

    await page.waitForTimeout(5000);

    let clicked = false;
    let finalUrl = page.url();

    // د شنه Book بټن کلیک
    try {
      // تر ټولو دقیق selector
      const bookBtn = await page.$('a.bg-green-400:has-text("Book")');
      
      if (bookBtn) {
        console.log('شنه Book بټن وموندل شو');
        await bookBtn.click();
        await page.waitForTimeout(8000);
        finalUrl = page.url();
        clicked = true;
      } else {
        // بدیل لاره
        const bookBtn2 = await page.$('a:has-text("Book")');
        if (bookBtn2) {
          console.log('Book بټن وموندل شو (دویمه لاره)');
          await bookBtn2.click();
          await page.waitForTimeout(8000);
          finalUrl = page.url();
          clicked = true;
        }
      }
    } catch (e) {
      console.log('کلیک کې خطا:', e.message);
    }

    // که لا هم نه وي کلیک شوی، د JavaScript له لارې هڅه
    if (!clicked) {
      try {
        await page.evaluate(() => {
          if (typeof gotoExamDetail === 'function') {
            gotoExamDetail();
          }
        });
        await page.waitForTimeout(8000);
        finalUrl = page.url();
        clicked = true;
        console.log('د JavaScript له لارې کلیک شو');
      } catch (e) {}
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
