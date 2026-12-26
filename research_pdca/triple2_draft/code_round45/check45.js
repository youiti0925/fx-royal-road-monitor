// ページの点検(360px と 390px、ボタン、コピー、外への通信)。  node check45.js <playwright のある場所>
const path = require('path'), fs = require('fs');
const { chromium, devices } = require(process.argv[2]);
const root = path.resolve(__dirname, '../../..');
const file = path.join(root, 'docs/research/round45/index.html');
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
        minBtn: Math.min(...[...document.querySelectorAll('.btns button')].map(b => b.getBoundingClientRect().height)) }));
      const want = [];
      for (let i = 1; i <= 20; i++) {
        const v = i % 3 === 0 ? 'x' : 'o';
        await page.tap(`button[data-k="${i}"][data-v="${v}"]`);
        want.push(i + (v === 'o' ? '○' : '×'));
      }
      await page.tap('button[data-k="2"][data-v="o"]'); want[1] = '2-';          // もう一度押すと消える
      await page.tap('button[data-k="3"][data-v="o"]'); want[2] = '3○';          // 変えられる
      const pressed = await page.evaluate(() => document.querySelectorAll('button[aria-pressed=true]').length);
      if (how === 'fallback') await page.evaluate(() => { document.addEventListener('copy', () => { window.copied = document.getElementById('out').value; }); });
      await page.tap('#copy');
      await page.waitForTimeout(300);
      const got = how === 'clipboard' ? await page.evaluate(() => navigator.clipboard.readText()) : await page.evaluate(() => window.copied);
      const expect = '小さい波: ' + want.join(' ');
      rows.push({ width, how, noSideScroll: size.sw <= size.cw, ...size, pressed, copyOk: got === expect, msg: await page.textContent('#msg'), outside: outside.length, errors: errors.length, got });
      if (how === 'clipboard') {
        const s = process.env.SHOTS;
        if (s) {
          await page.screenshot({ path: `${s}/top_${width}.png` });
          await page.locator('.card').nth(0).screenshot({ path: `${s}/card_${width}.png` });
          await page.locator('#copy').scrollIntoViewIfNeeded(); await page.screenshot({ path: `${s}/bottom_${width}.png` });
        }
      }
      await ctx.close();
    }
  }
  await browser.close();
  fs.writeFileSync(path.join(__dirname, '../round45/check_page.json'), JSON.stringify(rows, null, 1));
  console.log(rows);
})();
