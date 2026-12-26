// スマホの幅でページを開いて確かめる。  NODE_PATH=$(npm root -g) node shot34.js
const { chromium } = require('playwright');
const path = require('path');
(async () => {
  const page = 'file://' + path.resolve(__dirname, '../../../docs/research/round34/index.html');
  const out = '/tmp/claude-0/s/297670254253/scratchpad/r34';
  const b = await chromium.launch();
  for (const w of [360, 390]) {
    const g = await b.newPage({ viewport: { width: w, height: 800 } });
    const req = [];
    g.on('request', r => { if (!/^(file|data):/.test(r.url())) req.push(r.url()); });
    await g.goto(page);
    await g.evaluate(() => document.querySelectorAll('img').forEach(i => i.loading = 'eager'));
    await g.waitForFunction(() => [...document.images].every(i => i.complete));
    console.log(w, await g.evaluate(() => ({ scrollWidth: document.documentElement.scrollWidth, images: document.images.length,
      broken: [...document.images].filter(i => !i.naturalWidth).length })), 'outside', req.length);
    await g.screenshot({ path: `${out}/page${w}.png` });
  }
  await b.close();
})();
