// ページの確かめ(幅360・390): 横はみ出し、ボタン、コピー、外への通信が無いこと。使い方: NODE_PATH=$(npm root -g) node check_page.js <画面写しの置き場>
const { chromium } = require('playwright');
const path = require('path'), fs = require('fs');
const page_file = path.resolve(__dirname, '../../../docs/research/round43/index.html');
const shots = process.argv[2];
(async () => {
  const html = fs.readFileSync(page_file, 'utf8');
  const out = [['幅', '確かめ', '結果']];
  let bad = 0;
  const say = (w, name, ok, extra = '') => { out.push([w, name, (ok ? 'OK ' : 'NG ') + extra]); if (!ok) bad++; };
  say('-', '4MB未満', Buffer.byteLength(html) < 4e6, (Buffer.byteLength(html) / 1e6).toFixed(2) + 'MB');
  say('-', '外への参照なし', !/(src|href)=["']https?:|url\(\s*["']?https?:|fetch\(|XMLHttpRequest/.test(html));
  say('-', '保存を使わない', !/localStorage|sessionStorage|indexedDB|document\.cookie/.test(html));
  const browser = await chromium.launch({ executablePath: '/opt/pw-browsers/chromium' });
  for (const width of [360, 390]) {
    for (const clip of ['clipboard', 'fallback']) {
      const ctx = await browser.newContext({ viewport: { width, height: 780 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true });
      if (clip === 'clipboard') await ctx.grantPermissions(['clipboard-read', 'clipboard-write']);
      else await ctx.addInitScript(() => Object.defineProperty(navigator, 'clipboard', { value: undefined }));
      const p = await ctx.newPage();
      const outside = [], errors = [];
      p.on('request', r => { if (!/^(file|data):/.test(r.url())) outside.push(r.url()); });
      p.on('pageerror', e => errors.push(String(e)));
      await p.goto('file://' + page_file);
      const n = await p.locator('section.card').count();
      const m = await p.evaluate(() => ({
        over: document.documentElement.scrollWidth - document.documentElement.clientWidth,
        wide: [...document.querySelectorAll('main *')].filter(e => e.getBoundingClientRect().right > innerWidth + 0.5).length,
        imgs: [...document.images].every(i => i.complete && i.naturalWidth === 720),
        imgw: Math.round(document.images[0].getBoundingClientRect().width),
        small: Math.min(...[...document.querySelectorAll('button')].map(b => b.getBoundingClientRect().height)),
      }));
      say(width, '横はみ出しなし', m.over <= 0 && m.wide === 0);
      say(width, '絵が全部出る', m.imgs, n + '枚、表示の幅' + m.imgw + 'px');
      say(width, 'ボタンの高さ44px以上', m.small >= 44, Math.round(m.small) + 'px');
      const want = [];
      for (let k = 1; k <= n; k++) {
        const v = k === n ? null : (k % 3 === 0 ? 'x' : 'o');
        if (v) await p.locator(`button[data-k="${k}"][data-v="${v}"]`).tap();
        want.push(k + (v === 'o' ? '○' : v === 'x' ? '×' : '-'));
      }
      await p.locator('button[data-k="1"][data-v="x"]').tap(); want[0] = '1×';       // 押し直し
      await p.locator('button[data-k="2"][data-v="o"]').tap(); want[1] = '2-';       // もう一度で取り消し
      const line = '大きい波: ' + want.join(' ');
      await p.locator('#copy').tap();
      await p.waitForFunction(() => document.getElementById('msg').textContent !== '');
      const shown = await p.locator('#out').inputValue();
      say(width, `答えの1行(${clip})`, shown === line, shown);
      let got;
      if (clip === 'clipboard') got = await p.evaluate(() => navigator.clipboard.readText());
      else {
        await ctx.grantPermissions([]);
        got = await p.evaluate(() => String(document.getSelection()) || document.getElementById('out').value.slice(document.getElementById('out').selectionStart, document.getElementById('out').selectionEnd));
      }
      say(width, `コピーされる(${clip})`, got === line, await p.locator('#msg').textContent());
      say(width, `外への通信・エラーなし(${clip})`, !outside.length && !errors.length, errors.join(' '));
      if (shots && clip === 'clipboard') {
        await p.evaluate(() => scrollTo(0, 0));
        await p.screenshot({ path: `${shots}/top_${width}.png` });
        await p.locator('section.card').nth(11).screenshot({ path: `${shots}/card12_${width}.png` });
      }
      await ctx.close();
    }
  }
  await browser.close();
  fs.writeFileSync(path.join(__dirname, 'check_page.csv'), '\ufeff' + out.map(r => r.join(',')).join('\n') + '\n');
  console.log(out.map(r => r.join(' | ')).join('\n'));
  process.exit(bad ? 1 : 0);
})();
