// 幅390の Chromium で、ページとコピーのボタンを確かめる。  NODE_PATH=$(npm root -g) node check_page.js <作業用フォルダ>
const { chromium } = require('playwright');
const path = require('path');
(async () => {
  const url = 'file://' + path.resolve(__dirname, '../../../docs/research/round50/index.html');
  const out = process.argv[2];
  const b = await chromium.launch();
  let bad = 0;
  const check = (name, ok) => { console.log(name, ok ? 'OK' : 'NG'); if (!ok) bad++; };
  for (const mode of ['clipboard', 'no-clipboard']) {
    const ctx = await b.newContext({ viewport: { width: 390, height: 780 }, deviceScaleFactor: 3, isMobile: true, hasTouch: true, permissions: ['clipboard-read', 'clipboard-write'] });
    const p = await ctx.newPage();
    const errors = [];
    p.on('pageerror', e => errors.push(String(e)));
    if (mode === 'no-clipboard') await p.addInitScript(() => Object.defineProperty(navigator, 'clipboard', { value: undefined }));
    await p.goto(url);
    check(mode + ' 横にはみ出さない', await p.evaluate(() => document.documentElement.scrollWidth <= 390));
    check(mode + ' 絵が出る', await p.evaluate(() => document.querySelector('img').naturalWidth === 1170));
    if (mode === 'clipboard') {
      await p.screenshot({ path: out + '/page_top.png' });
      await p.screenshot({ path: out + '/page_full.png', fullPage: true });
    }
    for (const [id, text] of [['near', '利確は 近い線'], ['far', '利確は 波の端']]) {
      await p.tap('#' + id);
      await p.waitForFunction(t => document.getElementById('msg').textContent.includes(t), text);
      if (mode === 'clipboard') check(id + ' コピーの中身', (await p.evaluate(() => navigator.clipboard.readText())) === text);
      else check(id + ' 予備のコピー', (await p.inputValue('#answer')) === text);
    }
    await p.screenshot({ path: out + '/page_' + mode + '.png' });
    check(mode + ' エラーなし', errors.length === 0);
    await ctx.close();
  }
  await b.close();
  process.exit(bad ? 1 : 0);
})();
