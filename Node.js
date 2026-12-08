const https = require('https');

const TELEGRAM_BOT_TOKEN = '8737718436:AAFGotBb9gQEUPSnutWKTKwODA93oLrbvv0';
const TELEGRAM_CHAT_ID = '8295417969';

const url = `https://api.telegram.org/bot\( {TELEGRAM_BOT_TOKEN}/sendMessage?chat_id= \){TELEGRAM_CHAT_ID}&text=ازموینه - سلام`;

https.get(url, (res) => {
  let data = '';
  res.on('data', chunk => data += chunk);
  res.on('end', () => {
    console.log('========== پایله ==========');
    console.log(data);
    console.log('===========================');
  });
}).on('error', (err) => {
  console.log('شبکه ایرر:', err.message);
}); 
