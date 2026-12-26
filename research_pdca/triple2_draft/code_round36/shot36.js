// スマホの幅で開いて確かめる: 横はみ出し、壊れた絵、外への通信、最初の行。  NODE_PATH=$(npm root -g) node shot36.js
const { chromium } = require('playwright');
const path = require('path'), fs = require('fs');
const page_ = path.resolve(__dirname, '../../../docs/research/round36/index.html');
const out = process.env.R36_SCR || '/tmp/claude-0/s/297670254253/scratchpad/r36';
(async () => {
  const b = await chromium.launch();
  const rows = ['width,scroll_width,images,broken,external_requests,first_line'];
  for (const w of [360, 390]) {
    const p = await b.newPage({ viewport: { width: w, height: 800 } });
    const ext = [];
    p.on('request', r => { if (!/^(file|data):/.test(r.url())) ext.push(r.url()); });
    await p.goto('file://' + page_);
    await p.screenshot({ path: `${out}/page_${w}.png` });
    await p.evaluate(() => { document.querySelectorAll('details').forEach(d => d.open = true); document.querySelectorAll('img').forEach(i => i.loading = 'eager'); });
    await p.waitForFunction(() => [...document.images].every(i => i.complete), null, { timeout: 60000 });
    const r = await p.evaluate(() => ({ s: document.documentElement.scrollWidth, n: document.images.length,
      bad: [...document.images].filter(i => !i.naturalWidth).length, first: document.querySelector('.top').innerText }));
    rows.push([w, r.s, r.n, r.bad, ext.length, r.first].join(','));
    await p.evaluate(() => document.querySelector('table').scrollIntoView());
    await p.screenshot({ path: `${out}/page_${w}_table.png` });
    await p.close();
  }
  await b.close();
  fs.writeFileSync(path.resolve(__dirname, '../round36/check_page.csv'), '\ufeff' + rows.join('\n') + '\n');
  console.log(rows.join('\n'));
})();
