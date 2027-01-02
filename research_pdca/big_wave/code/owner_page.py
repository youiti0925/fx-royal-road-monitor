"""所有者が ○× を付けるページ(docs/research/round43/index.html)。大きい波の版の、別々の機会ごとに最初の入り1回。
抜かさない・選ばない。時間の順。絵は判断の足までの足だけで描く(charts.finish が1分足と突き合わせて確かめる)。
絵は1枚に2段: 上 = 大きい波(4時間足。長い波は日足)と利確、下 = 丸の所を5分足で大きくした形・首の線・入る・損切り。
使い方: python owner_page.py     (絵は ../charts/owner/、点検の表は triple2_draft/round43/)
成績は計算しない。"""
import base64
import sys
from pathlib import Path

sys.dont_write_bytecode = True
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import charts as C
import record as Rc
import rules as Q

REPO = Path(__file__).resolve().parents[3]
PICS = C.CHARTS / "owner"
PAGE = REPO / "docs/research/round43/index.html"
CHECK = REPO / "research_pdca/triple2_draft/round43"
BLUE, RED, GREEN, BLACK, PURPLE = "#1457c8", "#d40000", "#0a7a26", "#111111", "#8e24aa"
SIZE = 27                                            # 絵の字(横 720 の絵をスマホの幅にすると約 17px)
OWNER_WRONG = 160.209                                # 所有者が M169 で「違う」とした波(2024-04-29 の始まり)


def cards(d):
    """別々の機会ごとに、最初の入り1回。時間の順。"""
    d = d.sort_values(["i", "side"]).reset_index(drop=True)
    return d.assign(機会=Q.opportunities(d)).drop_duplicates("機会").reset_index(drop=True)


def wave_panel(ax, view, book, r):
    """上の段: 大きい波(始まり→端の太い線)と利確の線。"""
    t, up = int(r.i), r.side == "long"
    h4 = view.upto(t, "H4")
    i0, i1 = int(r.wave_start_h4), int(r.wave_end_h4)
    tf = "H4" if len(h4) - i0 <= 200 else "D"
    d = h4 if tf == "H4" else view.upto(t, "D")

    def place(i, column, price):
        x = i if tf == "H4" else int(np.searchsorted(d.t.values, h4.t.values[i], side="right")) - 1
        near = [k for k in (x, x - 1, x + 1) if 0 <= k < len(d) and abs(d[column].iat[k] - price) < 0.002]
        assert near, ("波の端の足が無い", r.time, tf, price)
        return near[0]

    x0 = place(i0, "l" if up else "h", r.wave_start)
    x1 = place(i1, "h" if up else "l", r.wave_end)
    first = max(0, x0 - max(6, (len(d) - x0) // 10))
    d = d.iloc[first:].reset_index(drop=True)
    x0, x1, last = x0 - first, x1 - first, len(d) - 1
    assert abs(r.g1 - r.wave_end) < 0.002, "利確が波の端でない"
    C.candles(ax, d)
    lo, hi = min(d.l.min(), r.wave_start, r.g1), max(d.h.max(), r.wave_start, r.g1)
    ax.set_ylim(lo - (hi - lo) * 0.09, hi + (hi - lo) * 0.09)
    ax.set_xlim(-len(d) * 0.04, last + len(d) * 0.34)
    ax.plot([x0, x1], [r.wave_start, r.wave_end], color=BLUE, lw=7, zorder=5, solid_capstyle="round", alpha=0.9)
    ax.plot([x0, x1], [r.wave_start, r.wave_end], "o", color=BLUE, ms=14, mec="white", mew=2, zorder=6)
    x_text = last + len(d) * 0.09
    ax.plot([x1, x_text], [r.g1, r.g1], color=GREEN, lw=4, zorder=4, solid_capstyle="butt")
    ax.plot([last], [r.entry], "o", ms=30, mfc="none", mec=BLACK, mew=2.5, zorder=8)          # 下の段で大きくする所
    ax.text(x_text, r.g1, "利確", fontsize=SIZE, color="white", ha="left", va="center", zorder=12, bbox=dict(fc=GREEN, ec=GREEN, pad=0.18, boxstyle="square"))
    return d, C.points_on(ax, [x0, x1], [r.wave_start, r.wave_end]), [r.g1], tf


def shape_panel(ax, view, r):
    """下の段: 入る前にできた形と首の線、入る値段、損切り。"""
    t, brk = int(r.i), int(r.brk_i)
    m5 = view.upto(t, "E")
    ohlc = ["t", "o", "h", "l", "c"]
    if r.kind not in Rc.SHAPES:
        pts = C.turns(r, m5)
        first = max(0, min(pts[0][0] - 8, t - 45))
        stop_at = int(r.low2_i) if r.form == "hs" else int(r.anchor_i)
    else:
        first = max(0, min(int(r.s) - 8, t - 45))
        stop_at = int(r.low_i)
    d = m5.iloc[first:][ohlc].reset_index(drop=True)
    last, b = len(d) - 1, brk - first
    assert abs(d.c.iat[last] - r.entry) < 0.002
    C.candles(ax, d)
    if r.kind not in Rc.SHAPES:
        xs = [i - first for i, _, _ in pts] + ([b] if b < last else []) + [last]
        ys = [v for _, v, _ in pts] + ([d.c.iat[b]] if b < last else []) + [r.entry]
        ax.plot(xs, ys, color=PURPLE, lw=4.5, zorder=5, solid_capstyle="round", solid_joinstyle="round")
        ax.plot([i - first for i, _, k in pts if k == "test"], [v for _, v, k in pts if k == "test"], "o", color=PURPLE, ms=13, mec="white", mew=2, zorder=8)   # 山(谷)
        xa = max(0, xs[0] - 3)
        neck = [C.neck_at(r, m5, xa + first), C.neck_at(r, m5, t)]
        ax.plot([xa, last], neck, color=BLACK, lw=3.5, zorder=7)
        lines = [(xs, ys), ([xa, last], neck)]
    else:
        s, c1 = int(r.s) - first, int(r.c1) - first
        broken = ([s, b], [r.up0, r.up1]) if r.kind == "S" else ([s, b, last], [r.up0, r.up1, r.neck])
        other = ([c1, b], [r.lo0, r.lo1])
        ax.plot(*other, color=PURPLE, lw=4.5, zorder=5)
        ax.plot(*broken, color=BLACK, lw=4, zorder=6)
        lines = [broken, other]
    ys_all = [v for _, yy in lines for v in yy] + [r.stop, r.entry]
    lo, hi = min(d.l.min(), *ys_all), max(d.h.max(), *ys_all)
    ax.set_ylim(lo - (hi - lo) * 0.12, hi + (hi - lo) * 0.12)
    n = len(d)
    ax.set_xlim(-n * 0.03, last + n * 0.44)
    x_line, x_text, unit = last + n * 0.07, last + n * 0.14, np.ptp(ax.get_ylim())
    ax.plot([stop_at - first, x_line], [r.stop, r.stop], color=RED, lw=3.5, zorder=5, solid_capstyle="butt")
    ax.plot([last - n * 0.04, x_line], [r.entry, r.entry], color=BLACK, lw=3.5, zorder=6, solid_capstyle="butt")
    ax.plot([last], [r.entry], "o", color=BLACK, ms=15, mec="white", mew=2, zorder=9)
    ylim = ax.get_ylim()
    ys = C.spread([r.entry, r.stop], unit * 0.15, ylim[0] + unit * 0.08, ylim[1] - unit * 0.08)
    for v, y, word, col in zip((r.entry, r.stop), ys, ("入る", "損切り"), (BLACK, RED)):
        ax.plot([x_line, x_text], [v, y], color=col, lw=2.5, zorder=6, gid="label")
        ax.text(x_text, y, word, fontsize=SIZE, color="white", ha="left", va="center", zorder=12, bbox=dict(fc=col, ec=col, pad=0.18, boxstyle="square"))
    keep = np.vstack([C.points_on(ax, *ln) for ln in lines])
    return d, keep, [r.entry, r.stop]


def picture(view, book, r, path, log):
    fig = plt.figure(figsize=(7.2, 10.0), dpi=C.DPI)
    top, low = fig.add_axes([0.015, 0.565, 0.97, 0.425]), fig.add_axes([0.015, 0.008, 0.97, 0.54])
    d1, keep1, levels1, tf = wave_panel(top, view, book, r)
    d2, keep2, levels2 = shape_panel(low, view, r)
    C.finish(fig, [(top, d1, keep1, levels1), (low, d2, keep2, levels2)], path, pd.Timestamp(r.time), book.bars["M1"], log)
    log[-1].update(上の足=tf, 形="旗など" if r.kind in Rc.SHAPES else r.form)


HEAD = """<!DOCTYPE html>
<html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>大きい波 ○×で確かめる</title><style>
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0;font-family:system-ui,-apple-system,"Hiragino Sans","Noto Sans JP",sans-serif;font-size:18px;line-height:1.6;color:#1c1c1c;background:#f4f2ee}
main{max-width:620px;margin:0 auto;padding:10px}
.top{background:#1c1c1c;color:#fff;font-weight:700;font-size:15px;padding:10px 6px;border-radius:8px;margin:0 0 12px;text-align:center}
p{margin:0 0 10px}
.key{list-style:none;margin:0 0 16px;padding:10px 12px;background:#fff;border-radius:10px;font-size:16px}
.key b{display:inline-block;width:26px;height:8px;margin-right:8px;vertical-align:middle;border-radius:4px}
.card{background:#fff;border-radius:10px;padding:8px;margin:0 0 22px;box-shadow:0 1px 3px rgba(0,0,0,.15)}
h2{font-size:21px;margin:0 0 6px}
.warn{background:#ffe08a;border:3px solid #b3261e;border-radius:8px;font-weight:700;padding:8px 10px;margin:0 0 8px}
.card img{display:block;width:100%;height:auto;border:1px solid #ddd}
.note{font-size:16px;margin:6px 0 0}
.btns{display:flex;gap:10px;margin-top:8px}
.btns button{flex:1 1 0;min-width:0;min-height:76px;font:inherit;font-size:16px;font-weight:700;border-radius:10px;border:3px solid #8a8a8a;background:#fff;color:#1c1c1c;padding:4px;cursor:pointer;line-height:1.3}
.btns span{display:block;font-size:30px}
.btns button.yes[aria-pressed=true]{background:#17663a;border-color:#17663a;color:#fff}
.btns button.no[aria-pressed=true]{background:#b3261e;border-color:#b3261e;color:#fff}
#copy{width:100%;min-height:68px;font:inherit;font-size:22px;font-weight:700;border:0;border-radius:10px;background:#1b5ec0;color:#fff;cursor:pointer}
#out{display:block;width:100%;min-height:110px;font:inherit;font-size:16px;padding:10px;border:1px solid #9a9a9a;border-radius:8px;margin-top:10px}
#msg{font-weight:700;color:#17663a;min-height:1.6em}
</style></head><body><main>
<p class="top">観測専用 / READY通知不可 / 売買未使用</p>
<p>成績(勝ったか負けたか)は、まだ計算していません。</p>
<p><strong>絵を見て、ここで入ってよければ ○、違えば × を押し、一番下のボタンでコピーして、チャットに貼ってください。</strong></p>
<ul class="key">
<li>ドル円。絵は、入ると決めた時までしか描いていません。</li>
<li><b style="background:#1457c8"></b>青い太い線 = 大きい波(丸が始まりと終わり)</li>
<li><b style="background:#8e24aa"></b>紫の線 = 入る前にできた形</li>
<li><b style="background:#111"></b>黒い線 = その形の首の線(ここを抜けたら形ができた)</li>
<li>下の絵は、上の絵の黒い丸の所を大きくしたものです。</li>
</ul>
"""

TAIL = """<button type="button" id="copy">答えをコピー</button>
<p id="msg" role="status"></p>
<textarea id="out" readonly aria-label="答え"></textarea>
</main>
<script>
(function(){
var N=%d,a={};
function text(){var t=[];for(var i=1;i<=N;i++)t.push(i+(a[i]==='o'?'\\u25cb':a[i]==='x'?'\\u00d7':'-'));return '\\u5927\\u304d\\u3044\\u6ce2: '+t.join(' ');}
var out=document.getElementById('out'),msg=document.getElementById('msg');
function paint(){
  document.querySelectorAll('button[data-k]').forEach(function(b){b.setAttribute('aria-pressed',a[b.dataset.k]===b.dataset.v?'true':'false');});
  out.value=text();
}
document.querySelectorAll('button[data-k]').forEach(function(b){b.addEventListener('click',function(){
  var k=b.dataset.k;if(a[k]===b.dataset.v)delete a[k];else a[k]=b.dataset.v;msg.textContent='';paint();});});
document.getElementById('copy').addEventListener('click',function(){
  var t=text();
  function ok(){msg.textContent='\\u30b3\\u30d4\\u30fc\\u3057\\u307e\\u3057\\u305f\\u3002\\u30c1\\u30e3\\u30c3\\u30c8\\u306b\\u8cbc\\u3063\\u3066\\u304f\\u3060\\u3055\\u3044\\u3002';}
  function manual(){out.focus();out.select();var done=false;try{done=document.execCommand('copy');}catch(e){}
    if(done)ok();else msg.textContent='\\u4e0b\\u306e\\u6587\\u5b57\\u3092\\u9577\\u62bc\\u3057\\u3057\\u3066\\u30b3\\u30d4\\u30fc\\u3057\\u3066\\u304f\\u3060\\u3055\\u3044\\u3002';}
  if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(t).then(ok,manual);}else manual();
});
paint();
})();
</script></body></html>
"""


def card(n, r, png):
    jst = pd.Timestamp(r.time) + pd.Timedelta(hours=9)
    side = "買い" if r.side == "long" else "売り"
    warn = '<p class="warn">⚠ 前にあなたが「この波は違う」と答えた波です</p>' if abs(r.wave_start - OWNER_WRONG) < 0.01 else ""
    note = '<p class="note">利確は大きい波の端に引いています。近い波の端は別の値段です。</p>' if abs(r.fig_wave_end - r.g1) > 0.005 else ""
    src = "data:image/png;base64," + base64.b64encode(png.read_bytes()).decode()
    return (f'<section class="card"><h2>{n}番　{side}　{jst.year}年{jst.month}月{jst.day}日</h2>{warn}'
            f'<img src="{src}" width="720" height="1000" alt="{n}番の絵">{note}<div class="btns">'
            f'<button type="button" class="yes" data-k="{n}" data-v="o"><span>○</span>ここで入ってよい</button>'
            f'<button type="button" class="no" data-k="{n}" data-v="x"><span>×</span>ここは違う</button></div></section>\n')


def main():
    judge = Q.load()
    d = cards(judge.choose(False))
    view, log, body = C.Bars(judge.book), [], []
    PICS.mkdir(parents=True, exist_ok=True)
    for old in PICS.glob("*.png"):
        old.unlink()
    for n, r in enumerate(d.itertuples(), 1):
        path = PICS / f"{n:02d}.png"
        picture(view, judge.book, r, path, log)
        log[-1].update(番号=n, side=r.side, kind=r.kind, 近い端が別=bool(abs(r.fig_wave_end - r.g1) > 0.005), 前に違うと言われた波=bool(abs(r.wave_start - OWNER_WRONG) < 0.01))
        body.append(card(n, r, path))
    PAGE.parent.mkdir(parents=True, exist_ok=True)
    PAGE.write_text(HEAD + "".join(body) + TAIL % len(d), encoding="utf-8")
    CHECK.mkdir(parents=True, exist_ok=True)
    out = pd.DataFrame(log)
    out.to_csv(CHECK / "check_pictures.csv", index=False, encoding="utf-8-sig")
    print(f"{len(d)}枚 判断より後の足がある絵 {int(out.later_bar.sum())} 字の重なり {int(out.label_overlaps.sum())} ページ {PAGE.stat().st_size / 1e6:.2f}MB")


if __name__ == "__main__":
    main()
