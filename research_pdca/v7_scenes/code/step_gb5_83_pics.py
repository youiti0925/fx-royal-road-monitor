"""実験。観測専用。決め83(案)の絵 GB5_05・06 と、K36 の重なる帯の絵 GB5_07。入る時刻まで。緑=上げ・赤=下げ、日本時間。
python3 -B code/step_gb5_83_pics.py 出すフォルダ 5|6|7"""
import importlib.util, pickle, random, re, sys
from pathlib import Path
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]
s_ = importlib.util.spec_from_file_location("gb583p", H / "code/step_gb5.py"); G = importlib.util.module_from_spec(s_); s_.loader.exec_module(G)
np, pd = G.np, G.pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams["font.family"] = "IPAGothic"
S = G.SP / "bd_gb5/d83"
FINAL = set(re.findall(r"\b(?:R|X|BL)\d{4}\b", (H / "FINAL32.md").read_text(encoding="utf-8"))); assert len(FINAL) == 32
m, _D5, _I, _d = G.env(); d = m.G.data(); rows = {r["id"]: r for r in m.main_rows()}
B = G.rd0("step_gb5_cols_no83.csv.gz").set_index("id", drop=False)
X = pd.read_csv(S / "step_gb5_83_on.csv.gz", comment="#", dtype=str, keep_default_na=False).set_index("id", drop=False)
JST = pd.Timedelta(hours=9)
jt = lambda t, f="%m-%d %H:%M": (pd.Timestamp(t) + JST).strftime(f)
NAME = {"H4": "4時間足", "D": "日足", "H1": "1時間足", "M5": "5分足"}


def candles(ax, tf, a, n):
    o, h, l, c = (d.arr[tf][q][a:n] for q in range(4))
    for x in range(n - a):
        col = "#178a4c" if c[x] >= o[x] else "#d6453d"; ax.plot([x, x], [l[x], h[x]], color=col, lw=1.0, zorder=3)
        ax.add_patch(plt.Rectangle((x - .36, min(o[x], c[x])), .72, max(abs(c[x] - o[x]), .001), color=col, zorder=4))
    return h, l


def ticks(ax, tf, a, n, fmt, k=4):
    pos = [int(v) for v in np.linspace(0, n - a - 1, k)]; ax.set_xticks(pos); ax.set_xticklabels([jt(d.end[tf][a + v], fmt) for v in pos], fontsize=9.5)
    ax.tick_params(axis="y", labelsize=9.5); ax.ticklabel_format(axis="y", useOffset=False, style="plain"); ax.grid(alpha=.2); ax.set_xlim(-1.5, n - a + 1)


def mark(ax, x, y, ytext, text, col, span):
    ax.annotate(text, xy=(x, y), xytext=(min(max(x, span * .14), span * .84), ytext), ha="center", va="center", fontsize=10, color="#111", zorder=8,
                bbox=dict(boxstyle="round", fc="white", ec=col, alpha=.93), arrowprops=dict(arrowstyle="-|>", color=col, lw=1.2))


def pic83(k, i, top, low):
    r = rows[i]; T, sg = m.TS(r), m.SG(r); x = X.loc[i]; win = m.win_maker(d)(r)
    it = [(t, tf, float(v)) for t, tf, v in zip(x.K09_届いた物_種類.split("、"), x.K09_届いた物_足.split("、"), x.K09_届いた物_下端.split("、"))]
    n5 = d.n_at("M5", T); wl, wh = float(d.arr["M5"][2][win[0]:win[1]].min()), float(d.arr["M5"][1][win[0]:win[1]].max()); tip = wl if sg > 0 else wh
    t, tf, v = min(it, key=lambda z: abs(tip - z[2])); assert t in ("4時間足の線", "日足の線"), (i, t)
    ls = m.lines4(d, T) if tf == "H4" else m.linesD(d, T)
    q = max(q for vv, s, q in ls if round(vv, 3) == round(v, 3) and m.once(d, T, sg, vv, s, q, tf))
    n = d.n_at(tf, T); c = d.arr[tf][3]; brk = next(j for j in range(q + 1, n) if sg * (c[j] - v) >= .01 - 1e-3)
    tips = d.arr[tf][2 if sg > 0 else 1]; back = next((j for j in range(brk + 1, n) if sg * (tips[j] - v) <= 1e-9), None)
    peak, up = ("山" if sg > 0 else "谷"), ("上" if sg > 0 else "下")
    a = max(0, q - max(6, (n - q) // 8)); h, l = candles(top, tf, a, n); span = n - a
    now = float(d.arr["M5"][3][n5 - 1]); lo_, hi_ = min(l.min(), v, now), max(h.max(), v, now); dd = hi_ - lo_
    top.set_ylim(lo_ - .24 * dd, hi_ + .24 * dd); top.axhline(v, color="#8a6d00", lw=1.8, zorder=2)
    yo, yu = hi_ + .13 * dd, lo_ - .13 * dd; own = d.arr[tf][1 if sg > 0 else 2]
    mark(top, q - a, float(own[q]), yo if sg > 0 else yu, f"線の元の{peak} {jt(d.end[tf][q], '%m-%d')}", "#8a6d00", span)
    mark(top, brk - a, float(c[brk]), yu if sg > 0 else yo, f"終値で{up}へ越えた {jt(d.end[tf][brk], '%m-%d')}", "#1f4fd1", span)
    if back is not None: mark(top, back - a, float(tips[back]), (lo_ - .02 * dd) if sg > 0 else (hi_ + .02 * dd), f"初めて戻った {jt(d.end[tf][back], '%m-%d')}", "#7b2cbf", span)
    ticks(top, tf, a, n, "%y-%m-%d" if tf == "D" else "%m-%d")
    side = "買い" if sg > 0 else "売り"
    top.set_title(f"{k}. {side}(入る時 {jt(T, '%Y-%m-%d %H:%M')})  {NAME[tf]}  線 {v:.3f}" + ("" if back is not None else f"\n{NAME[tf]}ではまだ線に戻っていない(戻りは今の5分足)"), fontsize=11.5)
    a = max(0, min(win[0] - 8, n5 - 60)); h, l = candles(low, "M5", a, n5); span = n5 - a
    seg = range(win[0], win[1]); arr = d.arr["M5"][2 if sg > 0 else 1]
    j = (min if sg > 0 else max)(seg, key=lambda z: arr[z])
    lo_, hi_ = min(l.min(), v), max(h.max(), v); dd = hi_ - lo_; tol = .25 * float(d.X["atr"]["H4"][d.n_at("H4", T) - 1 - d.off.get("H4", 0)])
    low.set_ylim(lo_ - .22 * dd, hi_ + .22 * dd); low.axhline(v, color="#8a6d00", lw=1.8, zorder=2); low.axhspan(v - tol, v + tol, color="#e3b505", alpha=.16, lw=0)
    dist = 100 * abs(float(arr[j]) - v)
    mark(low, j - a, float(arr[j]), (lo_ - .12 * dd) if sg > 0 else (hi_ + .12 * dd), f"戻りが線に届いた所 {jt(d.end['M5'][j])[6:]}(線まで {dist:.1f} pips)", "#7b2cbf", span)
    mark(low, n5 - 1 - a, now, (hi_ + .12 * dd) if sg > 0 else (lo_ - .12 * dd), f"入る所 {now:.3f}(線の{up} {100 * sg * (now - v):.1f} pips)", "#000", span)
    ticks(low, "M5", a, n5, "%H:%M"); low.set_title("5分足(右の端が入る時。黄=線に届いたと数える幅)", fontsize=11)
    print(k, i, tf, v, "越え", jt(d.end[tf][brk]), "戻り", None if back is None else jt(d.end[tf][back]), f"届いた {dist:.1f} 入る {100 * sg * (now - v):.1f}")


def pic36(k, i, ax, o):
    r = rows[i]; T, sg = m.TS(r), m.SG(r); n = d.n_at("H1", T); a = n - 120; h, l = candles(ax, "H1", a, n)
    _tf, lo, hi = o["top"]; cnt, tf2, a2, b2, ans, frac = o["best"]
    ax.axhspan(lo, hi, color="#1f4fd1", alpha=.22, lw=0, zorder=1); ax.axhspan(a2, b2, color="#f08c00", alpha=.30, lw=0, zorder=1)
    for y in (lo, hi): ax.axhline(y, color="#1f4fd1", lw=1.3, zorder=2)
    for y in (a2, b2): ax.axhline(y, color="#b35c00", lw=1.3, ls=(0, (5, 3)), zorder=2)
    lo_, hi_ = min(l.min(), lo, a2), max(h.max(), hi, b2); lo_, hi_ = max(lo_, min(lo, a2) - 1.5), min(hi_, max(hi, b2) + 1.5); ax.set_ylim(lo_ - .05 * (hi_ - lo_), hi_ + .05 * (hi_ - lo_)); ticks(ax, "H1", a, n, "%m-%d", 5)
    over = f"○の帯の幅の {100 * frac:.0f}% と重なる" if frac > 0 else "重ならない(すぐ隣)"
    ax.set_title(f"{k}. {'買い' if sg > 0 else '売り'}(入る時 {jt(T, '%Y-%m-%d %H:%M')})  1時間足120本\n青=○の帯 {lo:.3f}〜{hi:.3f}(行き来 {o['own']}回)\n橙=×の帯 {a2:.3f}〜{b2:.3f}(行き来 {cnt}回) {over}", fontsize=11)


def near36():
    """○の主の行で、行き来 4回以上の×の帯が一番重なる(重ならなければ近い)順。"""
    K = pickle.loads((S / "k36near.pkl").read_bytes()); got = []
    sp = importlib.util.spec_from_file_location("gb5kn", H / "code/step_gb5_k36near.py"); KN = importlib.util.module_from_spec(sp); sp.loader.exec_module(KN)
    for i, v in K.items():
        if B.at[i, "組"] != "主" or i.split("_")[0] in FINAL: continue
        T = m.TS(rows[i]); atr1 = float(d.X["atr"]["H1"][d.n_at("H1", T) - 1 - d.off.get("H1", 0)]); _tf, lo, hi = v["top"]; best = None
        for tf, a, b, word, ans in v["got"]:
            if word != "×": continue
            cnt = KN.cross(d, T, a, b, atr1)
            if cnt < 4: continue
            ov = min(hi, b) - max(lo, a); frac = max(0.0, min(ov / (hi - lo), 1.0)) if hi > lo else float(a <= lo <= b)
            key = (-frac, max(-ov, 0.0))
            if best is None or key < best[0]: best = (key, (cnt, tf, a, b, ans, frac))
        if best: got.append((best[0], i, dict(top=v["top"], best=best[1], own=KN.cross(d, T, lo, hi, atr1))))
    return sorted(got, key=lambda z: (z[0], z[1]))


which = int(sys.argv[2]); p = Path(sys.argv[1]) / f"GB5_{which:02d}.png"; assert not p.exists(), p
if which in (5, 6):
    pool = sorted(i for i in X.id[(X.組 == "主") & (B.K09_新.reindex(X.id).values == "×") & (X.K09_新 == "○")] if i.split("_")[0] not in FINAL)
    sel = random.Random(20270103).sample(pool, 8); print("主 ×→○(最後の場面を除く)", len(pool))
    fig, axs = plt.subplots(4, 2, figsize=(18, 20), dpi=62)
    for q in range(4):
        k = (which - 5) * 4 + q; row, col = (q // 2) * 2, q % 2
        pic83(k + 1, sel[k], axs[row][col], axs[row + 1][col])
    fig.suptitle("一度だけ越えて、まだ戻って越え返していない線に、戻りが届いた場面(上=線の足、下=5分足。緑=上げ・赤=下げ、日本時間)", fontsize=15)
else:
    got = near36(); print("主の○で、行き来4回以上の×の帯がある行", len(got), "重なりがある", sum(g[2]["best"][5] > 0 for g in got), "半分以上", sum(g[2]["best"][5] >= .5 for g in got))
    seen, show = set(), []
    for g in got:                                       # 同じ帯の組は 1 回だけ描く
        key = (g[2]["top"][1:], g[2]["best"][2:4])
        if key not in seen: seen.add(key); show.append(g)
    fig, axs = plt.subplots(3, 2, figsize=(18, 18), dpi=62)
    for q, (ax, (_key, i, o)) in enumerate(zip(axs.flat, show[:6])):
        pic36(q + 1, i, ax, o); print(q + 1, i, o["best"], o["own"])
    fig.suptitle("○の帯のそばに、何度も行き来した帯がある場面(重なりが大きい順。緑=上げ・赤=下げ、日本時間)", fontsize=15)
fig.tight_layout(rect=(0, 0, 1, .975)); fig.savefig(p); plt.close(fig); print(p, p.stat().st_size)
