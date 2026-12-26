// 幅390の Chromium で、ページとコピーのボタンを確かめる。  NODE_PATH=$(npm root -g) node check_page.js <作業用フォルダ>
const { chromium } = require('playwright');
const path = require('path');
(async () => {
  const url = 'file://' + path.resolve(__dirname, '../../../../docs/research/round57/index.html');
  const out = process.argv[2];
  const b = await chromium.launch();
  let bad = 0;
  const check = (name, ok) => { console.log(name, ok ? 'OK' : 'NG'); if (!ok) bad++; };
  for (const mode of ['clipboard', 'no-clipboard']) {
    const ctx = await b.newContext({ viewport: { width: 390, height: 780 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true, permissions: ['clipboard-read', 'clipboard-write'] });
    const p = await ctx.newPage();
    const errors = [];
    p.on('pageerror', e => errors.push(String(e)));
    if (mode === 'no-clipboard') await p.addInitScript(() => Object.defineProperty(navigator, 'clipboard', { value: undefined }));
    await p.goto(url);
    check(mode + ' 横にはみ出さない', await p.evaluate(() => document.documentElement.scrollWidth <= 390));
    check(mode + ' 絵が出る', await p.evaluate(() => [...document.querySelectorAll('img')].every(i => i.naturalWidth === 1170)));
    if (mode === 'clipboard') await p.screenshot({ path: out + '/page_full.png', fullPage: true });
    const buttons = await p.$$('button');
    check(mode + ' ボタン4つ', buttons.length === 4);
    for (const bt of buttons) {
      const text = await bt.getAttribute('data-a');
      await bt.tap();
      await p.waitForFunction(t => [...document.querySelectorAll('.msg')].some(m => m.textContent.includes(t)), text);
      if (mode === 'clipboard') check(text + ' コピー', (await p.evaluate(() => navigator.clipboard.readText())) === text);
      else check(text + ' 予備', await p.evaluate(t => [...document.querySelectorAll('.answer')].some(i => i.value === t), text));
    }
    check(mode + ' エラーなし', errors.length === 0);
    await ctx.close();
  }
  await b.close();
  process.exit(bad ? 1 : 0);
})();
