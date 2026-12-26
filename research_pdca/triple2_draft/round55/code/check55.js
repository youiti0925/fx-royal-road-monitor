// ページの点検(360px と 390px、ボタン、コピー、外への通信)と、カードの写し。  node check55.js <playwright のある場所> <写しのフォルダ>
const path = require('path'), fs = require('fs');
const { chromium } = require(process.argv[2]);
const shots = process.argv[3];
const root = path.resolve(__dirname, '../../../..');
const file = path.join(root, 'docs/research/round55/index.html');
(async () => {
  const browser = await chromium.launch();
  const rows = [];
  for (const width of [360, 390]) {
    for (const how of ['clipboard', 'fallback']) {
      const ctx = await browser.newContext({ viewport: { width, height: 780 }, deviceScaleFactor: 2, hasTouch: true, isMobile: true });
      await ctx.grantPermissions(['clipboard-read', 'clipboard-write']);
      if (how === 'fallback') await ctx.addInitScript(() => Object.defineProperty(navigator, 'clipboard', { value: undefined }));
      const page = await ctx.newPage();
      const outside = [], errors = [];
      page.on('request', r => { if (!/^(file|data):/.test(r.url())) outside.push(r.url()); });
      page.on('pageerror', e => errors.push(String(e)));
      await page.goto('file://' + file);
      const size = await page.evaluate(() => ({ sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth,
        cards: document.querySelectorAll('.card').length, imgs: [...document.images].filter(i => i.complete && i.naturalWidth === 720).length,
        keys: [...document.querySelectorAll('button[data-v=o]')].map(b => b.dataset.k) }));
      const want = { s: [], b: [] };
      for (const [n, k] of size.keys.entries()) {
        const v = n % 3 === 0 ? 'x' : 'o';
        await page.tap(`button[data-k="${k}"][data-v="${v}"]`);
        want[k[0]].push(k.slice(1) + (v === 'o' ? '○' : '×'));
      }
      if (how === 'fallback') await page.evaluate(() => { document.addEventListener('copy', () => { window.copied = document.getElementById('out').value; }); });
      await page.tap('#copy');
      await page.waitForTimeout(300);
      const got = how === 'clipboard' ? await page.evaluate(() => navigator.clipboard.readText()) : await page.evaluate(() => window.copied);
      const expect = '小さい波: ' + want.s.join(' ') + ' / 大きい波: ' + want.b.join(' ');
      delete size.keys;
      rows.push({ width, how, noSideScroll: size.sw <= size.cw, ...size, copyOk: got === expect, outside: outside.length, errors: errors.length, got });
      if (width === 390 && how === 'clipboard') {
        await page.reload();
        await page.screenshot({ path: `${shots}/top.png` });
        const n = await page.locator('.card').count();
        for (let i = 0; i < n; i++) await page.locator('.card').nth(i).screenshot({ path: `${shots}/card${String(i + 1).padStart(2, '0')}.png` });
      }
      await ctx.close();
    }
  }
  await browser.close();
  fs.writeFileSync(path.join(__dirname, '../check_page.json'), JSON.stringify(rows, null, 1));
  console.log(rows);
})();
