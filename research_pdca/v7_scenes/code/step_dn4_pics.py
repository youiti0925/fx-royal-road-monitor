"""実験・観測専用。DN4 の絵。python3 -B step_dn4_pics.py k27|k25|k42|k40。勝ち負けは読まない。入る時刻より後の足は描かない。同じ名前の絵は上書きしない(_v2)。"""
import sys, pickle, importlib.util
from pathlib import Path
import numpy as np, pandas as pd
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]; T = H / "tables"; ROOT = H.parents[1]; S = Path("/tmp/claude-0/s/297670254253/scratchpad/dn4")
sys.path.insert(0, str(ROOT / "scripts"))
import picture_gate as PG
def L(n, f):
    s = importlib.util.spec_from_file_location(n, H / "code" / f); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
def rd(f): return pd.read_csv(T / f, comment="#", dtype=str, keep_default_na=False)
N = L("dn4n", "step_cz_bn.py"); P = L("dn4p", "step_cz_pics.py"); plt = P.plt
OUT = ROOT / "docs/research/v7_scenes/step_dn4"; OUT.mkdir(parents=True, exist_ok=True)
BAN = N.banned(); JA = dict(M5="5分", M15="15分")
HEAD = "実験・観測専用・入ってよいではない"
d = L("dn4u", "step_du_build.py").load_all()[2]
M = rd("step_dw5_main.csv.gz").set_index("id")

def t(tf, q): return str(d.end[tf][q])[:16].replace("T", " ")
def entry(i):
    y = M.loc[i]; sg = 1 if y.向き == "買い" else -1
    return sg, np.datetime64(y.入る時刻_utc[:16], "ns"), float(y.入る値段), float(y.損切り), float(y.利確), y
def gate(i):
    sg, _, E, st, tp, _ = entry(i); return PG.headline(sg, E, st, tp)
def candles(ax, tf, lo, hi):
    o, h, l, c = d.arr[tf]
    for k, q in enumerate(range(lo, hi)):
        col = "#d84a3a" if c[q] >= o[q] else "#2b6fb3"
        ax.vlines(k, l[q], h[q], color=col, lw=1); ax.add_patch(plt.Rectangle((k - .32, min(o[q], c[q])), .64, max(abs(c[q] - o[q]), .002), color=col))
    tk = list(range(0, hi - lo, max(1, (hi - lo) // 5))); ax.set_xticks(tk); ax.set_xticklabels([t(tf, lo + k)[5:] for k in tk], fontsize=8); ax.grid(alpha=.15)
    ax.set_xlim(-1, hi - lo + 1)
def check(i, tf, last, marks):
    """絵に描いた最後の足と印の足が、題の入る時刻より後でないこと・日付を印字する(F652)。"""
    _, Te, *_ = entry(i); assert d.end[tf][last] <= Te, (i, t(tf, last), str(Te))
    print(f"  {i} 題の入る時刻 {str(Te)[:16]} / 描いた最後の足 {t(tf, last)} / 印の足 " + "・".join(f"{n} {v}" for n, v in marks))
def save(fig, stem):
    p = OUT / f"{stem}.png"; k = 2
    while p.exists(): p = OUT / f"{stem}_v{k}.png"; k += 1
    N.save(plt, fig, p); print(p, p.stat().st_size // 1024, "KB")

def k27():
    X = rd("step_dn4_k27.csv.gz"); X = X[(X.組 == "主") & (X.形 == "e2") & ~X.id.isin(BAN) & (X["a_と_b_が違う"] == "○")]
    R = np.random.RandomState(20270119); ids = []
    for a in ("○", "×"): ids += list(R.choice(X[X.ためる_a_今の内訳 == a].id.values, 2, replace=False))
    fig, axs = plt.subplots(2, 2, figsize=(16, 10))
    for ax, i in zip(axs.flat, ids):
        r = X.set_index("id").loc[i]; tf = r.足; sg, Te, E, st, tp, y = entry(i); _, h, l, _ = d.arr[tf]
        ref = d.n_at(tf, np.datetime64(r.抜けた足, "ns") - np.timedelta64(5, "m")); n = d.n_at(tf, Te); lo = ref - 24; hi = min(n, ref + 6)
        candles(ax, tf, lo, hi); txt = []
        for a, b, col, nm in ((ref - 20, ref - 10, "#999999", "その前の10本"), (ref - 10, ref, "#ffb300", "抜ける前の10本")):
            ax.axvspan(a - lo - .5, b - lo - .5, color=col, alpha=.15)
            ax.hlines([h[a:b].max(), l[a:b].min()], a - lo - .5, b - lo - .5, color=col, ls="--", lw=1.2)
            txt.append(f"{nm}: 値幅 {100 * (h[a:b].max() - l[a:b].min()):.1f}pips・足の幅の平均 {100 * (h[a:b] - l[a:b]).mean():.2f}pips")
        if ref < hi: ax.annotate("抜けた足", (ref - lo, h[ref]), xytext=(0, 22), textcoords="offset points", ha="center", arrowprops=dict(arrowstyle="->"))
        ax.set_ylim(l[lo:hi].min() - .02, h[lo:hi].max() + (h[lo:hi].max() - l[lo:hi].min()) * .45 + .02)
        ax.text(.01, .98, "\n".join(txt) + f"\n(a)値幅の比 {r.比_値幅} → {r.ためる_a_今の内訳}(主)  (b)足の幅の平均の比 {r.比_足の幅の平均} → {r.ためる_b_足の幅}", transform=ax.transAxes, va="top", fontsize=9, bbox=dict(fc="#fff", alpha=.85))
        ax.set_title(f"{i} {y.向き} 入る時刻 {str(Te)[:16].replace('T', ' ')} {JA[tf]}足\n{gate(i)}", fontsize=10)
        check(i, tf, hi - 1, [("抜けた足", t(tf, ref)), ("抜けた時刻(表)", r.抜けた足)])
    fig.suptitle(f"{HEAD}  K27「ためる(幅が縮む)」: (a)値幅の比 と (b)足の幅の平均の比 が違う場面(1 未満で○。主は(a)のまま)", fontsize=12)
    fig.tight_layout(rect=(0, 0, 1, .96)); save(fig, "DN4_K27_01")

def k25():
    K = pickle.loads((S / "k25.pkl").read_bytes()); fig, axs = plt.subplots(2, 1, figsize=(16, 12))
    for ax, i in zip(axs, ["X5335", "R0370"]):
        assert i not in BAN, i
        o = K[i]; tf = o["tf"]; sg, Te, E, st, tp, y = entry(i); _, h, l, _ = d.arr[tf]; ne = d.n_at(tf, Te)
        lns = {k: o["info"][k]["ln"] for k in ("上", "下")}; left = o["left"]; lo = min(lns["上"][0], lns["下"][0]) - 5; hi = ne
        candles(ax, tf, lo, hi); xs = np.arange(lo, hi)
        for tag, col, px in (("上", "#6a1b9a", h), ("下", "#00695c", l)):
            ln = lns[tag]; a = xs[xs >= ln[0]]; ax.plot(a - lo, ln[1] + ln[3] * (a - ln[0]), color=col, lw=1.4, label=f"{tag}の線")
            ks = [ln[0], ln[2]] + ln[4]; cnt = [k for k in ks if left <= k <= o["n"]]; out = [k for k in ks if k not in cnt]
            ax.plot([k - lo for k in cnt], [px[k] for k in cnt], "o", color=col, ms=9, label=f"{tag}の線の触れ(数える){len(cnt)}")
            ax.plot([k - lo for k in out], [px[k] for k in out], "o", mfc="none", color=col, ms=11, mew=1.6, label=f"{tag}の線の触れ(左端より前=数えない){len(out)}")
            for j, k in enumerate(sorted(ks)):
                ax.annotate(f"{t(tf, k)[5:]}\n{px[k]:.3f}", (k - lo, px[k]), xytext=(0, (14 + 20 * (j % 2)) * (1 if tag == "上" else -1)), textcoords="offset points", ha="center", va="center", fontsize=8, color=col)
        ax.axvline(left - lo, color="#000", ls=":", lw=1); ax.text(left - lo, ax.get_ylim()[0], " 左端(2本がそろう所)", fontsize=9, va="bottom")
        bk = o["nb"]
        if bk is not None and bk < hi: ax.axvline(bk - lo, color="#d32f2f", lw=1, ls="--", label=f"抜けた足 {t(tf, bk)[5:]}")
        ax.plot([hi - lo], [E], "<", color="#000", ms=10, label=f"入る値段 {E:.3f}")
        yl = ax.get_ylim(); ax.set_ylim(yl[0] - (yl[1] - yl[0]) * .15, yl[1] + (yl[1] - yl[0]) * .15)
        ax.legend(loc="upper left", fontsize=8, ncol=2)
        why = "左端より後の触れ 上0・下5 → K25_fix は対象外(K25_line は収束なし=○)" if i == "R0370" else "三角を抜けた後に 2 本が交わった。K25_fix ○・K25_line 収束なし=○"
        ax.set_title(f"{i} {y.向き} 入る時刻 {str(Te)[:16].replace('T', ' ')} 15分足(入る時までに閉じた足。時刻は足の終わり UTC) {why}\n{gate(i)}", fontsize=10)
        check(i, tf, hi - 1, [(f"{tg}の触れ", "/".join(t(tf, k)[5:] for k in sorted([lns[tg][0], lns[tg][2]] + lns[tg][4]))) for tg in ("上", "下")])
    fig.suptitle(f"{HEAD}  K25 の 2 場面: 線の触れの足と値段", fontsize=12); fig.tight_layout(rect=(0, 0, 1, .96)); save(fig, "DN4_K25_01")

def k42():
    K = pickle.loads((S / "k42.pkl").read_bytes()); K = [o for o in K if o["足"]]; assert len(K) == 13
    ban = [o["id"] for o in K if o["id"] in BAN]; print("描けない(最後の20・隠した48)", ban); K = [o for o in K if o["id"] not in BAN]
    groups = [K[:5], K[5:9], K[9:]]; no = 1
    for g in groups:
        if not g: continue
        fig, axs = plt.subplots(len(g), 1, figsize=(13, 3.4 * len(g)), squeeze=False)
        for ax, o in zip(axs[:, 0], g):
            i = o["id"]; r = max(o["足"], key=lambda r_: r_["body_atr"]); sg, Te, E, st, tp, y = entry(i)
            q = int(np.searchsorted(d.end["M5"], np.datetime64(r["t"], "ns"))); ib = int(np.searchsorted(d.end["M5"], np.datetime64(o["抜けた足"], "ns")))
            n = d.n_at("M5", Te); lo = min(ib, q) - 12; hi = min(n, q + 13); candles(ax, "M5", lo, hi)
            _, h, l, _ = d.arr["M5"]; tip = h[q] if sg > 0 else l[q]
            ax.annotate("この足", (q - lo, tip), xytext=(45, 12 * sg), textcoords="offset points", fontsize=11, fontweight="bold", arrowprops=dict(arrowstyle="->", lw=1.4))
            if lo <= ib < hi: ax.axvline(ib - lo, color="#6a1b9a", ls=":", lw=1); ax.text(ib - lo, ax.get_ylim()[0], " 抜けた足", fontsize=8, color="#6a1b9a", va="bottom")
            ax.text(.99, .96, f"実体 {r['body_pips']}pips(ATRの{r['body_atr']}本分)\n向きと逆のひげ {r['wick_pips']}pips\nひげ÷実体 = {r['ratio']}(1 より大 → 長いひげ → ×)\n始 {r['o']:.3f} 高 {r['h']:.3f} 安 {r['l']:.3f} 終 {r['c']:.3f}", transform=ax.transAxes, va="top", ha="right", fontsize=9, bbox=dict(fc="#fff", alpha=.9))
            ax.set_title(f"{i} {y.向き}({o['組']}) 入る時刻 {o['入る時刻'].replace('T', ' ')}  印の足 {r['t'].replace('T', ' ')}(5分足・終わり時刻 UTC)  {gate(i)}", fontsize=10)
            check(i, "M5", hi - 1, [("この足", r["t"].replace("T", " ")), ("抜けた足", o["抜けた足"].replace("T", " "))])
        fig.suptitle(f"{HEAD}  K42: 実体が ATR1 本以上でも ×。決まり=向きと逆のひげが実体より長い(比 1 超。数字は AI の決め)\n資料の文「逆方向の長ヒゲは確認足とは扱わない」(CORE K42)", fontsize=11)
        fig.tight_layout(rect=(0, 0, 1, 1 - .6 / (3.4 * len(g)))); save(fig, f"DN4_K42_{no:02d}"); no += 1

def k40():
    X = rd("step_dn4_k40.csv.gz"); X = X[~X.id.isin(BAN)]; K = L("dn4k40", "step_dn4_k40.py"); D = rd("step_dl_detail.csv.gz").set_index("id")
    R = np.random.RandomState(20270120); ids = []
    for main, mine, k in (("○", "○", 2), ("○", "×", 1), ("×", "×", 1), ("×", "○", 2)):
        ids += list(R.choice(X[(X.主 == main) & (X.別の計算 == mine)].id.values, k, replace=False))
    fig, axs = plt.subplots(3, 2, figsize=(16, 15))
    for ax, i in zip(list(axs[:, 0]) + list(axs[:, 1]), ids):
        r = X.set_index("id").loc[i]; sg, Te, E, st, tp, y = entry(i); mine, got = K.answer(d, Te, sg)
        n = d.n_at("M5", Te); lo = n - 30; marks = []; q_main = None
        mt, mtf = D.at[i, "K40_足の時刻"], D.at[i, "K40_足の分足"].replace("足", "").replace("15分", "M15").replace("5分", "M5")
        if mt: lo = min(lo, int(np.searchsorted(d.end["M5"], np.datetime64(mt[:16], "ns"))) - 6)
        lo = max(lo, n - 120); candles(ax, "M5", lo, n); _, h, l, _ = d.arr["M5"]
        ylo, yhi = l[lo:n].min(), h[lo:n].max(); pad = (yhi - ylo) * .45 + .03
        def arrow(end_t, text, col, dy):
            q = int(np.searchsorted(d.end["M5"], np.datetime64(end_t[:16], "ns"))); marks.append((text, end_t.replace("T", " ")))
            if q < lo: return
            ax.annotate(text, (q - lo, l[q] if sg > 0 else h[q]), xytext=(0, -sg * dy), textcoords="offset points", ha="center", va="center", fontsize=9, color=col, arrowprops=dict(arrowstyle="->", color=col, lw=1.3))
        note = []
        if mt:
            zl, zh = float(D.at[i, "K40_帯_下"]), float(D.at[i, "K40_帯_上"]); ax.axhspan(zl, zh, color="#ffb300", alpha=.3); ylo, yhi = min(ylo, zl), max(yhi, zh)
            note.append(f"主の帯(黄) {D.at[i, 'K40_帯の種類']} {zl:.3f}〜{zh:.3f}"); note.append(f"主の足 {mtf} {mt[5:16].replace('T', ' ')} {D.at[i, 'K40_足の種類']}")
            arrow(mt, "主の足", "#e65100", 34)
        else: note.append("主: 当たる足の記録なし(帯の値段の記録もない)")
        if got:
            g = got[0]; Z = [z for z in K.zones(d, Te) if round(z[3], 3) == g[3] and z[2] == g[4]]
            ax.axhspan(Z[0][0], Z[0][1], color="#1e88e5", alpha=.18); ylo, yhi = min(ylo, Z[0][0]), max(yhi, Z[0][1])
            note.append(f"別の計算の帯(青) {g[4]} {Z[0][0]:.3f}〜{Z[0][1]:.3f}"); note.append(f"別の足 {g[0]} {g[1][5:].replace('T', ' ')} {g[2]}")
            arrow(g[1], "別の足", "#0d47a1", 58)
        else: note.append("別の計算: 当たる足なし(直近 5分12本・15分4本 と 1時間・4時間の山谷の帯)")
        pad = (yhi - ylo) * .42 + .02; ax.set_ylim(ylo - pad, yhi + pad)
        ax.text(.01, .99 if sg > 0 else .01, "\n".join(note), transform=ax.transAxes, va="top" if sg > 0 else "bottom", fontsize=8.5, bbox=dict(fc="#fff", alpha=.85))
        ax.set_title(f"{i} {y.向き} 入る時刻 {str(Te)[:16].replace('T', ' ')}  主 {r.主} / 別の計算 {mine}\n{gate(i)}", fontsize=10)
        check(i, "M5", n - 1, marks or [("印なし", "-")])
    fig.suptitle(f"{HEAD}  K40(上の足の根拠の帯の中の反転の足): 左の列=主が○の 3 つ、右の列=主が×の 3 つ。5分足(UTC。15分足の印は終わり時刻の所)", fontsize=12)
    fig.tight_layout(rect=(0, 0, 1, .97)); save(fig, "DN4_K40_01")

if __name__ == "__main__":
    dict(k27=k27, k25=k25, k42=k42, k40=k40)[sys.argv[1]]()
