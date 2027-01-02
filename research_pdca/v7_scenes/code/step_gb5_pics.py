"""実験。観測専用。手順GB5 の絵。入る時刻まで。入る所より先の線は描かない。緑=上げ・赤=下げ、日本時間。
python3 -B code/step_gb5_pics.py 表のあるフォルダ 出すフォルダ [1|2|3]"""
import importlib.util, pickle, random, re, sys
from pathlib import Path
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]
s_ = importlib.util.spec_from_file_location("gb5p", H / "code/step_gb5.py"); G = importlib.util.module_from_spec(s_); s_.loader.exec_module(G)
np, pd = G.np, G.pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams["font.family"] = "IPAGothic"
FINAL = set(re.findall(r"\b(?:R|X|BL)\d{4}\b", (H / "FINAL32.md").read_text(encoding="utf-8"))); assert len(FINAL) == 32
m, D5, I, d = G.env(); rows = {r["id"]: r for r in m.main_rows()}; _p, R = m.load_pkl("row.pkl")
X = pd.read_csv(Path(sys.argv[1]) / "step_gb5_cols.csv.gz", comment="#", dtype=str, keep_default_na=False).set_index("id", drop=False)
G4 = G.rd0("step_gb4_cols.csv.gz").set_index("id")
rng = random.Random(20270102)
pool40 = sorted(i for i in X.id[(X.組 == "主") & (X["K40_決め75なし"] == "×") & (X.K40_新 == "○")] if i.split("_")[0] not in FINAL)
pool31 = sorted(i for i in X.id[(X.組 == "主") & (G4.K31_新.reindex(X.id).values == "○") & (X.K31_新 == "対象外")] if i.split("_")[0] not in FINAL)
print("K40 ×→○ の主(最後の場面を除く)", len(pool40), "| K31 ○→対象外 の主", len(pool31))
sel40, sel31 = rng.sample(pool40, 12), rng.sample(pool31, 6)
JST = pd.Timedelta(hours=9)
jt = lambda t, f="%m-%d %H:%M": (pd.Timestamp(t) + JST).strftime(f)


def candles(ax, tf, a, n):
    o, h, l, c = (d.arr[tf][q][a:n] for q in range(4))
    for x in range(n - a):
        col = "#178a4c" if c[x] >= o[x] else "#d6453d"; ax.plot([x, x], [l[x], h[x]], color=col, lw=1.1, zorder=3)
        ax.add_patch(plt.Rectangle((x - .36, min(o[x], c[x])), .72, max(abs(c[x] - o[x]), .001), color=col, zorder=4))
    return h, l


def ticks(ax, tf, a, n, fmt, k=4):
    pos = [int(v) for v in np.linspace(0, n - a - 1, k)]; ax.set_xticks(pos); ax.set_xticklabels([jt(d.end[tf][a + v], fmt) for v in pos], fontsize=9)
    ax.tick_params(axis="y", labelsize=9); ax.ticklabel_format(axis="y", useOffset=False, style="plain"); ax.grid(alpha=.2)


def zone40(i):
    x = X.loc[i]; r = rows[i]; tol = R[i]["tol"]; lo, hi = float(x.K40_帯_下), float(x.K40_帯_上); name = x.K40_帯の名前; sg = m.SG(r)
    core = (lo, hi); new = (float(x.K40_届く幅_下), float(x.K40_届く幅_上))
    old = core if name == "日足の役割が変わった帯" else (lo - .03, hi + .03)
    return {"日足の山谷": "日足の線", "役割が変わった4時間足の線": "役割が変わった4時間足の帯", "日足の役割が変わった帯": "役割が変わった日足の帯"}.get(name, name), core, old, new, tol, sg


def shade(ax, core, new, old, w):
    ax.axhspan(*new, color="#e3b505", alpha=.20, lw=0, zorder=1)
    if core[0] == core[1]: ax.axhline(core[0], color="#8a6d00", lw=1.4, zorder=2)
    else: ax.axhspan(*core, color="#8a6d00", alpha=.25, lw=0, zorder=1)
    for v in (old if old != core else ()): ax.axhline(v, color="#555", lw=.9, ls=(0, (3, 3)), zorder=2)


def pic40(k, i, top, low):
    r = rows[i]; x = X.loc[i]; T = m.TS(r); name, core, old, new, tol, sg = zone40(i); side = "買い" if sg > 0 else "売り"
    n = d.n_at("H4", T); a = n - 60; h, l = candles(top, "H4", a, n); shade(top, core, new, old, 0)
    lo_, hi_ = min(l.min(), new[0]), max(h.max(), new[1]); top.set_ylim(lo_ - .05 * (hi_ - lo_), hi_ + .05 * (hi_ - lo_)); top.set_xlim(-1, n - a)
    ticks(top, "H4", a, n, "%m-%d"); top.set_title(f"{k}. {side}(入る時 {jt(T, '%Y-%m-%d %H:%M')})  4時間足\n黄=線と今の幅(前後 {100 * tol:.0f} pips) {name}", fontsize=11.5)
    tf = "M5" if x.K40_足の分足 == "5分足" else "M15"; n = d.n_at(tf, T); j = int(np.searchsorted(d.end[tf], np.datetime64(x.K40_足の時刻, "ns"))); assert str(d.end[tf][j])[:16] == x.K40_足の時刻 and j < n
    a = max(min(j - 12, n - 36), j - 40); h, l = candles(low, tf, a, n); shade(low, core, new, old, 0)
    tip = float(d.arr[tf][2 if sg > 0 else 1][j]); gap = max(0.0, (tip - core[1]) if sg > 0 else (core[0] - tip)) * 100
    lo_, hi_ = min(l.min(), new[0]), max(h.max(), new[1]); dd = hi_ - lo_
    low.set_ylim(lo_ - (.42 if sg > 0 else .06) * dd, hi_ + (.06 if sg > 0 else .42) * dd); low.set_xlim(-1, n - a)
    ty = lo_ - .24 * dd if sg > 0 else hi_ + .24 * dd; span = n - a; xx = j - a; tx = min(max(xx - 6, span * .40), span * .60)
    kind = x.K40_足の種類.split("・")[0]
    was = "帯の中だけ" if old == core else "線から 3 pips まで"
    low.annotate(f"{jt(d.end[tf][j])[6:]} の反転の足({kind})\n足の先は線まで {gap:.1f} pips\n前は{was} → 今は {100 * (new[1] - core[1]):.0f} pips まで",
                 xy=(xx, tip - sg * .015 * dd), xytext=(tx, ty), ha="center", va="center", fontsize=10.5, arrowprops=dict(arrowstyle="-|>", color="#7b2cbf", lw=1.3), bbox=dict(boxstyle="round", fc="white", ec="#7b2cbf"), zorder=6)
    ticks(low, tf, a, n, "%H:%M"); low.set_title(f"{x.K40_足の分足}(右の端が入る時)  点線=前の幅" if old != core else f"{x.K40_足の分足}(右の端が入る時)  前は帯の中だけ", fontsize=11.5)


def pic31(k, i, ax):
    r = rows[i]; T = m.TS(r); sg = m.SG(r); g = G4.loc[i]; n = d.n_at("H4", T)
    t0, t1 = (np.datetime64(g[c], "ns") for c in ("K31_波の始まりの時刻", "K31_波の終わりの時刻")); p0, p1 = float(g.K31_波の始まりの値段), float(g.K31_波の終わりの値段)
    j0, j1 = (int(np.searchsorted(d.end["H4"], t, "left")) for t in (t0, t1))
    held = m.read.h4_held(d); org = int(held[1][n - 1]); assert org >= 0
    a = max(0, min(n - 110, j0 - 8, org - 5)); print(k, i, '始まりから', n - org, '本'); h, l = candles(ax, "H4", a, n); lo, hi = float(g.K31_帯の下端), float(g.K31_帯の上端)
    ax.axhspan(lo, hi, color="#999", alpha=.30, lw=0); ax.text(0, hi if sg > 0 else lo, " 前に引いていた戻りの帯(今は使わない)", fontsize=10.5, va="bottom" if sg > 0 else "top", color="#333", zorder=6)
    ax.plot([j0 - a, j1 - a], [p0, p1], color="#666", lw=1.6, ls=(0, (5, 3)), zorder=5)
    P = m.read.pivots(d, "H4"); wing = m.read.WING["H4"]
    for ps, q, off, mk in ((P[0], 1, 1, "v"), (P[1], 2, -1, "^")):
        pts = [j for j in sorted(ps) if a <= j and j + wing <= n - 1]
        ax.plot([j - a for j in pts], [d.arr["H4"][q][j] for j in pts], mk, color="#1f4fd1", ms=6, ls="-", lw=.9, alpha=.85, zorder=5)
    assert int(m.read.view_series(d, "H4", held)[0][n - 1]) == -sg, i
    if True: ax.plot([org - a], [d.arr["H4"][2 if -sg > 0 else 1][org]], "o", ms=13, mfc="none", mec="#7b2cbf", mew=2, zorder=7)
    lo_, hi_ = min(l.min(), lo), max(h.max(), hi); ax.set_ylim(lo_ - .06 * (hi_ - lo_), hi_ + .06 * (hi_ - lo_)); ax.set_xlim(-1, n - a)
    ticks(ax, "H4", a, n, "%m-%d", 6)
    up = lambda s: "上" if s > 0 else "下"
    ax.set_title(f"{k}. 4時間足の向きは「{up(-sg)}」、入るのは「{'買い' if sg > 0 else '売り'}」(入る時 {jt(T, '%Y-%m-%d %H:%M')})\n青=4時間足の山と谷 / 紫の丸=今の向きの始まり / 灰の点線=前に帯を引いた波", fontsize=11.5)


out = Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
for f in ([int(sys.argv[3])] if len(sys.argv) > 3 else [1, 2, 3]):
    p = out / f"GB5_{f:02d}.png"; assert not p.exists(), p
    if f < 3:
        fig, axs = plt.subplots(4, 3, figsize=(18, 19), dpi=72, gridspec_kw=dict(height_ratios=[1, 1.15, 1, 1.15]))
        for q in range(6):
            row, col = (q // 3) * 2, q % 3; k = (f - 1) * 6 + q
            pic40(k + 1, sel40[k], axs[row][col], axs[row + 1][col])
        fig.suptitle("線の前後の幅を広げて、反転の足が線に届いたと数えるようになった場面(上=4時間足、下=反転の足。緑=上げ・赤=下げ、日本時間)", fontsize=15)
    else:
        fig, axs = plt.subplots(3, 2, figsize=(18, 17), dpi=68)
        for q, ax in enumerate(axs.flat): pic31(q + 1, sel31[q], ax)
        fig.suptitle("4時間足の向きが入る向きと逆なので、戻りの帯を使わなくなった場面(4時間足。緑=上げ・赤=下げ、日本時間)", fontsize=15)
    fig.tight_layout(rect=(0, 0, 1, .975)); fig.savefig(p); plt.close(fig); print(p, p.stat().st_size)
