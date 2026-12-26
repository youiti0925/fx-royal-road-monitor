"""所有者に ○× を聞く10枚のページを作る(docs/research/round60/)。判断の足より後は描かない。勝ち負けは計算しない。
使い方: python make.py          ページと絵と key.csv を作る
        python make.py small    小さい波(15分足→1分足)の10枚(docs/research/round61/)。check も付けられる
        python make.py check    1枚ずつ、判断の時で1分足を切って作り直し、同じ絵になるかを見る"""
import io
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "code"))
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import data as D
import scan as S
import tables as T

SEED = 60
OUT = D.REPO / "docs/research/round60"
HTF, LTF = "H4", "M15"
SMALL = "small" in sys.argv[1:]
KEY, NAME, OLD = HERE / "key.csv", "大きい波", dict(headmin=0)
if SMALL:  # 頭の直しの後に作ったので、直す前の一覧からは引かない
    HTF, LTF, OUT, KEY, NAME, OLD = "M15", "M1", D.REPO / "docs/research/round61", HERE / "key_small.csv", "小さい波", {}
STRATA = (("A", 3, "三尊・逆三尊: 抜けの終値が2つ目の首の点を越えた"), ("B", 2, "三尊・逆三尊: 越えていない"),
          ("C", 2, "二番底・二番天井"), ("D", 2, "押しの終わりの旗・三角"), ("E", 1, "抜けた線に戻る"))
plt.rcParams["font.family"] = "IPAPGothic"
W, H_UP, H_LOW, DPI = 3.6, 1.9, 3.1, 200  # 画面の幅360px の2倍で描く
BLUE, PURPLE, RED, GREEN, GREY = "#1457c8", "#8e24aa", "#c62828", "#17803a", "#9a9a9a"


def pool(d, key):
    """key の組の行(足の組でしぼって、入らない決まりと利益2倍を通った物)。"""
    one = lambda m: T.once(T.gate(d[d.method == m], **T.BASE))
    if key in ("A", "B"):
        x = one("reversal")
        return x[(x.pattern == "IHS") & (x.break_over_neck2 == (1 if key == "A" else 0))]
    if key == "C":
        x = one("reversal")
        return x[x.pattern == "DB"]
    return one("cont_pull" if key == "D" else "line_htf")


def choose(old, d):
    """乱数60。組ごとに並べ替えて上から取る。同じ押し(向きと底)は1枚だけ。見た目で差し替えない。
    くじは、三尊の頭を直す前の一覧 old で引いたまま。直した後の一覧 d に無い場面だけ、同じくじの次の場面にする。"""
    tag = ["time", "side", "method", "pattern", "etype"]
    rng = np.random.default_rng(SEED)
    used, out = set(), []
    for key, n, _ in STRATA:
        x = pool(old, key).sort_values(["time", "side", "etype"], kind="stable").reset_index(drop=True)
        now = {tuple(r[tag]): r for _, r in pool(d, key).iterrows()}
        got = 0
        for k in rng.permutation(len(x)):
            r = now.get(tuple(x.iloc[int(k)][tag]))
            if r is None or (r.side, r.opp) in used:
                continue
            used.add((r.side, r.opp))
            out.append((key, r))
            got += 1
            if got == n:
                break
        assert got == n, (key, got)
    return [out[int(k)] for k in rng.permutation(len(out))]


def panel(height):
    fig = plt.figure(figsize=(W, height), dpi=DPI)
    ax = fig.add_axes([0.02, 0.03, 0.96, 0.84])
    ax.set_xticks([])
    ax.set_yticks([])
    for s in ax.spines.values():
        s.set_color("#cccccc")
    return fig, ax


def png(fig):
    b = io.BytesIO()
    fig.savefig(b, format="png", metadata={"Software": None})
    plt.close(fig)
    return b.getvalue()


def big_panel(mk, r):
    """大きい流れ: 4時間足の高値と安値(灰)、波の1本線、今の点。波の始まりは、向きが変わる前の動きの端(前の向きの間の一番先の値段)。"""
    s = 1 if r.side == "long" else -1
    B, L = mk.bars(HTF), mk.bars(LTF)
    end = L.end[int(r.i)]
    j = int(np.searchsorted(B.end, end, side="right")) - 1
    st, since = mk.state(HTF, S.P["kd"])
    a = int(since[j])
    far, near = (B.h, B.l) if s > 0 else (B.l, B.h)
    top = a + int(np.argmax(s * far[a:j + 1]))
    before = int(since[a - 1]) if a > 0 else 0
    a = before + int(np.argmin(s * near[before:a + 1]))
    lo = max(0, min(a - (j - a) // 8 - 5, j - 120))
    x = np.arange(lo, j + 1) - lo
    now_x, now = j + 1 - lo, r.entry
    fig, ax = panel(H_UP)
    k = np.arange(np.searchsorted(L.t, B.end[j]), int(r.i) + 1)          # まだ閉じていない4時間足は、判断の足までの15分足から
    ax.vlines(np.r_[x, now_x], np.r_[B.l[lo:j + 1], L.l[k].min() if len(k) else now], np.r_[B.h[lo:j + 1], L.h[k].max() if len(k) else now],
              color=GREY, lw=1.4)
    if top > a:
        ax.plot([a - lo, top - lo], [near[a], far[top]], color=BLUE, lw=4.5, solid_capstyle="round")
    else:
        ax.plot([a - lo, now_x], [near[a], now], color=BLUE, lw=4.5, solid_capstyle="round")
    ax.plot([now_x], [now], "o", color="black", ms=9, zorder=5)
    ylo, yhi = ax.get_ylim()
    ax.set_ylim(ylo - 0.10 * (yhi - ylo), yhi + 0.10 * (yhi - ylo))
    ax.set_xlim(-2, now_x * 1.17 + 2)
    ax.text(now_x + now_x * 0.025 + 1, now, "いま", fontsize=12, va="center", ha="left")
    fig.text(0.02, 0.975, "大きい流れ", fontsize=13, va="top", weight="bold")
    return png(fig)


def shape_points(L, r, s):
    """型を1本の線で結ぶ点(位置, 値段)と、首の線の2点。値段は元の向き。"""
    low, high = (L.l, L.h) if s > 0 else (L.h, L.l)  # 買いの向きの「下の端」「上の端」
    e, t = int(r.i), int(r.break_i)
    at = lambda k: int(r["p_" + k])
    if r.method == "line_htf":
        top, bot = int(r.top_i), int(r.low_i)
        a = int(np.searchsorted(L.t, np.datetime64(pd.Timestamp(r.line_break))))
        a0 = max(0, a - 48)
        before = a0 + int(np.argmin(s * low[a0:a + 1]))
        pts = [(before, low[before]), (top, high[top]), (bot, low[bot]), (e, r.entry)]
        return pts, ((before, r.line), (e, r.line))
    if r.pattern == "IHS":
        pts = [(at("A"), low[at("A")]), (at("N"), high[at("N")]), (at("Hd"), low[at("Hd")]),
               (at("N2"), high[at("N2")]), (at("R"), low[at("R")])]
        x0, x1 = at("N"), at("N2")
        g = (high[x1] - high[x0]) / (x1 - x0)
        line = lambda i: high[x0] + g * (i - x0)
        neck = ((at("A"), line(at("A"))), (e, line(e)))
    elif r.pattern == "DB":
        pts = [(at("A"), low[at("A")]), (at("N"), high[at("N")]), (at("R"), low[at("R")])]
        neck = ((at("A"), high[at("N")]), (e, high[at("N")]))
    else:
        pts = [(at("A"), high[at("A")]), (at("B1"), low[at("B1")]), (at("N"), high[at("N")]), (at("R"), low[at("R")])]
        x0, x1 = at("A"), at("N")
        g = (high[x1] - high[x0]) / (x1 - x0)
        neck = ((x0, high[x0]), (e, high[x0] + g * (e - x0)))
    if r.etype == "return" and e > t + 1:
        far = t + int(np.argmax(s * high[t:e]))
        back = far + int(np.argmin(s * low[far:e + 1]))
        pts += [(t, L.c[t]), (far, high[far]), (back, low[back])]
    pts += [(e, r.entry)]
    out = [pts[0]]
    for p in pts[1:]:
        if p[0] > out[-1][0]:
            out.append(p)
        elif p[0] == e:
            out[-1] = p
    return out, neck


def spread(ys, gap, lo, hi):
    """右の余白の字が重ならないように、上下に離す。"""
    order = sorted(range(len(ys)), key=lambda k: ys[k])
    out = list(ys)
    for n, k in enumerate(order):
        out[k] = max(out[k], lo if n == 0 else out[order[n - 1]] + gap)
    for n in range(len(order) - 1, -1, -1):
        k = order[n]
        out[k] = min(out[k], hi if n == len(order) - 1 else out[order[n + 1]] - gap)
    return out


def low_panel(mk, r):
    """入る所: 15分足の値段(灰)、型の線(紫)、首の線、入る点、損切り、利確。"""
    s = 1 if r.side == "long" else -1
    L = mk.bars(LTF)
    e = int(r.i)
    pts, neck = shape_points(L, r, s)
    first = pts[0][0]
    a = max(0, first - max(16, int((e - first) * 0.35)))
    x = np.arange(a, e + 1)
    fig, ax = panel(H_LOW)
    ax.vlines(x, L.l[a:e + 1], L.h[a:e + 1], color=GREY, lw=float(np.clip(330 / (len(x) * 1.62), 0.7, 3.0)))
    ax.plot([p[0] for p in pts], [p[1] for p in pts], color=PURPLE, lw=2.6, solid_joinstyle="round")
    ax.plot([neck[0][0], neck[1][0]], [neck[0][1], neck[1][1]], color="#222222", lw=0.9)
    seen = [*L.l[a:e + 1], *L.h[a:e + 1], *[p[1] for p in pts], neck[0][1], neck[1][1], r.stop, r.entry]
    lo, hi = min(seen), max(seen)
    rng = hi - lo
    near = (r.target - hi if s > 0 else lo - r.target) <= 0.45 * rng
    if near:
        lo, hi = min(lo, r.target), max(hi, r.target)
    rng = hi - lo
    top_room, bot_room = (0.22, 0.07) if (not near and s > 0) else (0.07, 0.22) if not near else (0.08, 0.08)
    ylo, yhi = lo - bot_room * rng, hi + top_room * rng
    ax.set_ylim(ylo, yhi)
    span = e - a
    x_end = a + span * 1.62
    ax.set_xlim(a - span * 0.02, x_end)
    edge = (e + span * 0.06 - ax.get_xlim()[0]) / (x_end - ax.get_xlim()[0])
    ax.axhline(r.stop, xmax=edge, color=RED, ls=(0, (4, 2)), lw=1.8)
    labels = [(r.entry, "入る(買い)" if s > 0 else "入る(売り)", "black"), (r.stop, "損切り", RED)]
    if near:
        ax.axhline(r.target, xmax=edge, color=GREEN, ls=(0, (4, 2)), lw=1.8)
        labels.append((r.target, "利確", GREEN))
    ax.plot([e], [r.entry], "o", color="black", ms=9, zorder=5)
    unit = yhi - ylo
    ys = spread([v[0] for v in labels], 0.115 * unit, ylo + 0.07 * unit, yhi - 0.07 * unit)
    for (v, text, col), y in zip(labels, ys):
        ax.annotate(text, xy=(e + span * 0.06, v), xytext=(e + span * 0.12, y), fontsize=13, color=col, va="center",
                    arrowprops=dict(arrowstyle="-", color=col, lw=0.8, shrinkA=0, shrinkB=0))
    if not near:
        y0, y1 = (0.86, 0.985) if s > 0 else (0.14, 0.015)
        t = ax.get_yaxis_transform()
        xa = 0.045
        ax.annotate("", xy=(xa, y1), xytext=(xa, y0), xycoords=ax.transAxes, textcoords=ax.transAxes,
                    arrowprops=dict(arrowstyle="-|>", color=GREEN, lw=2.4, mutation_scale=18))
        ax.text(xa + 0.04, (y0 + y1) / 2, "利確はもっと上" if s > 0 else "利確はもっと下", transform=ax.transAxes,
                fontsize=12, color=GREEN, va="center", bbox=dict(fc="white", ec="none", pad=1))
    fig.text(0.02, 0.975, "入る所", fontsize=13, va="top", weight="bold")
    return png(fig)


def pictures(mk, r):
    return big_panel(mk, r), low_panel(mk, r)


def rows(mk, params=None):
    return S.find(mk, HTF, LTF, params or {}, methods=("reversal", "cont", "line_htf"))


PAGE = """<!DOCTYPE html>
<html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>入る所 ○×</title><link rel="icon" href="data:,"><style>
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0;font-family:system-ui,-apple-system,"Hiragino Sans","Noto Sans JP",sans-serif;font-size:18px;line-height:1.6;color:#1c1c1c;background:#f4f2ee}
main{max-width:620px;margin:0 auto;padding:10px}
.lead{font-weight:700;font-size:20px;margin:0 0 14px}
.card{background:#fff;border-radius:10px;padding:6px;margin:0 0 26px;box-shadow:0 1px 3px rgba(0,0,0,.15)}
h2{font-size:24px;margin:0 4px 4px}
.card img{display:block;width:100%;height:auto;margin:0 0 6px}
.btns{display:flex;gap:10px}
.btns button{flex:1 1 0;min-width:0;min-height:72px;font:inherit;font-size:36px;font-weight:700;border-radius:10px;border:3px solid #8a8a8a;background:#fff;color:#1c1c1c;cursor:pointer}
.btns button.yes[aria-pressed=true]{background:#17663a;border-color:#17663a;color:#fff}
.btns button.no[aria-pressed=true]{background:#b3261e;border-color:#b3261e;color:#fff}
#copy{width:100%;min-height:68px;font:inherit;font-size:22px;font-weight:700;border:0;border-radius:10px;background:#1b5ec0;color:#fff;cursor:pointer}
#out{display:block;width:100%;min-height:90px;font:inherit;font-size:16px;padding:10px;border:1px solid #9a9a9a;border-radius:8px;margin-top:10px}
#msg{font-weight:700;color:#17663a;min-height:1.6em;margin:6px 0}
footer{font-size:15px;text-align:center;background:#1c1c1c;color:#fff;font-weight:700;border-radius:8px;padding:10px 6px;margin-top:16px}
</style></head><body><main>
<p class="lead">こういう所で入りますか。○か×を押してください。</p>
@CARDS@
<button type="button" id="copy">答えをコピー</button>
<p id="msg" role="status"></p>
<textarea id="out" readonly aria-label="答え"></textarea>
<footer>観測専用 / READY通知不可 / 売買未使用</footer>
</main>
<script>
(function(){
var N=@N@,a={};
function text(){var t=[];for(var i=1;i<=N;i++)t.push(i+(a[i]==='o'?'\\u25cb':a[i]==='x'?'\\u00d7':'-'));return '@NAME@: '+t.join(' ');}
var out=document.getElementById('out'),msg=document.getElementById('msg');
function paint(){
  document.querySelectorAll('button[data-k]').forEach(function(b){b.setAttribute('aria-pressed',a[b.dataset.k]===b.dataset.v?'true':'false');});
  out.value=text();
}
document.querySelectorAll('button[data-k]').forEach(function(b){b.addEventListener('click',function(){
  var k=b.dataset.k;if(a[k]===b.dataset.v)delete a[k];else a[k]=b.dataset.v;msg.textContent='';paint();});});
document.getElementById('copy').addEventListener('click',function(){
  var t=text();
  function ok(){msg.textContent='コピーしました。チャットに貼ってください。';}
  function manual(){out.focus();out.select();var done=false;try{done=document.execCommand('copy');}catch(e){}
    if(done)ok();else msg.textContent='下の文字を長押ししてコピーしてください。';}
  if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(t).then(ok,manual);}else manual();
});
paint();
})();
</script></body></html>
"""

CARD = """<section class="card"><h2>@N@番</h2>
<img src="card@NN@_a.png" width="720" height="380" alt="@N@番 大きい流れ">
<img src="card@NN@_b.png" width="720" height="620" alt="@N@番 入る所">
<div class="btns"><button type="button" class="yes" data-k="@N@" data-v="o" aria-pressed="false" aria-label="@N@番 まる">○</button><button type="button" class="no" data-k="@N@" data-v="x" aria-pressed="false" aria-label="@N@番 ばつ">×</button></div></section>"""


def main():
    mk = D.Market()
    d = rows(mk)
    OUT.mkdir(parents=True, exist_ok=True)
    cards, key = [], []
    for n, (stratum, r) in enumerate(choose(rows(mk, OLD) if OLD else d, d), 1):
        up, low = pictures(mk, r)
        (OUT / f"card{n:02d}_a.png").write_bytes(up)
        (OUT / f"card{n:02d}_b.png").write_bytes(low)
        cards.append(CARD.replace("@NN@", f"{n:02d}").replace("@N@", str(n)))
        key.append(dict(card=n, time=r.time, side=r.side, kind=dict((k, t) for k, _, t in STRATA)[stratum],
                        method=r.method, pattern=r.pattern, etype=r.etype, entry=r.entry, stop=r.stop, target=r.target,
                        rr=r.rr_top, stop_pips=r.stop_pips, daily_against=r.daily_against, opp=r.opp,
                        pool_size=len(pool(d, stratum))))
    (OUT / "index.html").write_text(PAGE.replace("@CARDS@", "\n".join(cards)).replace("@N@", str(len(cards))).replace("@NAME@", NAME), encoding="utf-8")
    pd.DataFrame(key).to_csv(KEY, index=False, encoding="utf-8-sig")
    print(pd.DataFrame(key).to_string())


def check():
    key = pd.read_csv(KEY, encoding="utf-8-sig")
    ok = []
    for k in key.itertuples():
        mk = D.Market(cut=pd.Timestamp(k.time))
        d = rows(mk)
        x = d[(d.time == k.time) & (d.side == k.side) & (d.method == k.method) & (d.etype == k.etype)]
        same = [False, False]
        if len(x) == 1:
            got = pictures(mk, x.iloc[0])
            same = [got[m] == (OUT / f"card{k.card:02d}_{t}.png").read_bytes() for m, t in enumerate("ab")]
        ok.append(all(same))
        print(k.card, k.time, "1分足の最後", mk.m1.t.iloc[-1], "行", len(x), "絵が同じ", same, flush=True)
    print("全部同じ" if all(ok) else "違いあり", sum(ok), "/", len(ok))


if __name__ == "__main__":
    check() if "check" in sys.argv[1:] else main()
