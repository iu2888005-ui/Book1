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

    await page.waitForTimeout(6000);

    let clicked = false;
    let finalUrl = page.url();
    let foundButtons = [];

    // ټول ممکنه بټنونه راټول کړه
    const allElements = await page.locator('button, a, input[type="submit"], input[type="button"], .btn, [role="button"]').all();

    console.log('ټول عناصر: ' + allElements.length);

    for (let i = 0; i < allElements.length; i++) {
      try {
        const el = allElements[i];
        const text = (await el.innerText().catch(() => '')) || '';
        const value = (await el.getAttribute('value').catch(() => '')) || '';
        const fullText = (text + ' ' + value).toLowerCase().trim();

        if (fullText) {
          foundButtons.push(fullText);
        }

        if (fullText.includes('book') || fullText.includes('register') || fullText.includes('buchen') || fullText.includes('anmelden')) {
          console.log('مناسب بټن وموندل شو: ' + fullText);
          
          await el.scrollIntoViewIfNeeded();
          await page.waitForTimeout(1000);
          await el.click({ timeout: 5000 });
          
          await page.waitForTimeout(7000);
          finalUrl = page.url();
          clicked = true;
          break;
        }
      } catch (e) {
        // ادامه ورکړه
      }
    }

    // که ونه موندل شو نو د متن له مخې هڅه وکړه
    if (!clicked) {
      try {
        await page.getByText('Book', { exact: false }).first().click({ timeout: 5000 });
        await page.waitForTimeout(7000);
        finalUrl = page.url();
        clicked = true;
        console.log('د getByText له لارې کلیک شو');
      } catch (e) {}
    }

    // پایله
    let message = '';
    if (clicked) {
      message = '✅ Book بټن کلیک شو!\n\nوروستی لینک:\n' + finalUrl;
    } else {
      message = 'ℹ️ Book بټن ونه موندل شو\n\nاوسنی لینک:\n' + finalUrl + '\n\nموندل شوي متنونه:\n' + foundButtons.slice(0, 15).join('\n');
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
