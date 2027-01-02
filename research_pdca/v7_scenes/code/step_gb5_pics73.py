"""実験。観測専用。決め73 の絵(GB5_04)。入る時刻まで。入る所より先の線は描かない。緑=上げ・赤=下げ、日本時間。
python3 -B code/step_gb5_pics73.py 表のあるフォルダ 出すファイル"""
import importlib.util, re, sys
from pathlib import Path
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]
s_ = importlib.util.spec_from_file_location("gb5p73", H / "code/step_gb5.py"); G = importlib.util.module_from_spec(s_); s_.loader.exec_module(G)
np, pd = G.np, G.pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams["font.family"] = "IPAGothic"
FINAL = set(re.findall(r"\b(?:R|X|BL)\d{4}\b", (H / "FINAL32.md").read_text(encoding="utf-8"))); assert len(FINAL) == 32
m, D5, I, d = G.env(); rows = {r["id"]: r for r in m.main_rows()}; _p, R = m.load_pkl("row.pkl")
X = pd.read_csv(Path(sys.argv[1]) / "step_gb5_cols.csv.gz", comment="#", dtype=str, keep_default_na=False).set_index("id", drop=False)
old = G.rd0("step_ck_facts_all.csv.gz").set_index("id")["線を終値で抜けた"]
JST = pd.Timedelta(hours=9)
jt = lambda t, f="%m-%d %H:%M": (pd.Timestamp(t) + JST).strftime(f)


def base(i):
    r = rows[i]; T, sg = m.TS(r), m.SG(r); ex, exT = D5.CK.base_point(d, T, sg, m.read.pull(d, T, sg))[:2]
    return r, T, sg, ex, np.datetime64(exT, "ns"), np.datetime64(G.peak73(m, d, r, exT), "ns"), R[i]["tol"]


def why_not(i):
    """古い列だけ ○: 入る時に届いて向こう側にある線が、新しい決まりで数えない理由。-> (種類, 線の値段, 足) / None"""
    r, T, sg, ex, exT, S, tol = base(i); c = float(d.arr["M5"][3][d.n_at("M5", T) - 1]); at = float(d.arr["M5"][3][d.n_at("M5", S) - 1]); got = []
    for tf, name, lines in (("H4", "4時間足の線", m.lines4(d, T)), ("D", "日足の線", m.linesD(d, T))):
        for v0, s, q in lines:
            v = round(v0, 3)
            if not (abs(ex - v) <= tol + 1e-6 and sg * (c - v) < -1e-6): continue
            atS = [x for x in (m.lines4(d, S) if tf == "H4" else m.linesD(d, S)) if round(x[0], 3) == v]
            k = "late" if not atS else "gone" if all(m.broken(d, S, tf, *x) for x in atS) else "side" if sg * (at - v) < -1e-6 else "other"
            got.append((k, v, name, abs(ex - v)))
    if not got: return None
    order = dict(side=0, gone=1, late=2, other=3); k = min(got, key=lambda x: (order[x[0]], x[3]))
    return k[:3]


new = sorted(i for i in X.id[(X.組 == "主") & (X.K09_新 != "○") & (X["線を終値で抜けた_新"] == "○")] if i.split("_")[0] not in FINAL)
cand = sorted(i for i in X.id[(X.組 == "主") & (X.K09_新 != "○") & (X["線を終値で抜けた_新"] == "×") & (X.id.map(old) == "○")] if i.split("_")[0] not in FINAL)
W = {i: why_not(i) for i in cand}
print("新○", len(new), new, "| 古い列だけ○", len(cand), pd.Series([w[0] if w else "線なし" for w in W.values()]).value_counts().to_dict())
pick = []
for k in ("side", "gone", "late", "other", None):
    for i in cand:
        if len(pick) < 3 and (W[i][0] if W[i] else None) == k and i not in pick: pick.append(i); break
for i in cand:
    if len(pick) < 3 and i not in pick: pick.append(i)
assert len(new) == 5


def candles(ax, tf, a, n):
    o, h, l, c = (d.arr[tf][q][a:n] for q in range(4))
    for x in range(n - a):
        col = "#178a4c" if c[x] >= o[x] else "#d6453d"; ax.plot([x, x], [l[x], h[x]], color=col, lw=1.0, zorder=3)
        ax.add_patch(plt.Rectangle((x - .36, min(o[x], c[x])), .72, max(abs(c[x] - o[x]), .001), color=col, zorder=4))
    return h, l


def ticks(ax, tf, a, n, fmt):
    pos = [int(v) for v in np.linspace(0, n - a - 1, 4)]; ax.set_xticks(pos); ax.set_xticklabels([jt(d.end[tf][a + v], fmt) for v in pos], fontsize=10)
    ax.tick_params(axis="y", labelsize=10); ax.ticklabel_format(axis="y", useOffset=False, style="plain"); ax.grid(alpha=.2); ax.set_xlim(-1, n - a + 1)


def pic(k, i, top, low):
    r, T, sg, ex, exT, S, tol = base(i); yes = i in new; up, dn = ("下", "上") if sg > 0 else ("上", "下"); peak = "山" if sg > 0 else "谷"
    if yes:
        txt = X.at[i, "線を終値で抜けた_新_その線"].split("、")[0]; g = re.match(r"(\S+の線) ([\d.]+)\((.*)\)$", txt); name, v = g[1], float(g[2]); a_ = "(a)" in g[3]
        why = f"{name[:-2]}の終値で線の{up}へ抜けた" if a_ else f"入る時の値段が線の{up}にある"
        head = f"{k}. {'買い' if sg > 0 else '売り'} → ○ 線に届いて抜けた\n{why}"
    else:
        kind, v, name = W[i] if W[i] else (None, None, None)
        why = {"side": f"戻りが始まった時、値段はもう線の{up}にあった", "gone": "戻りが始まる前に、この線は終値で抜けていた",
               "late": "戻りが始まった時、この線はまだ無かった", "other": "条件に合わない", None: "古い列が見た線が、今の線の一覧に無い"}[kind]
        head = f"{k}. {'買い' if sg > 0 else '売り'} → ×(古い列は○)\n{why}"; a_ = False
    c = float(d.arr["M5"][3][d.n_at("M5", T) - 1])
    n = d.n_at("H4", T); a = n - 60; h, l = candles(top, "H4", a, n)
    lo_, hi_ = min(l.min(), c, v or c), max(h.max(), c, v or c); pad = .06 * (hi_ - lo_)
    if v: top.axhline(v, color="#8a6d00", lw=1.8, zorder=2); top.text(0, v, f" {name} {v:.3f}", fontsize=11, va="bottom", zorder=6, bbox=dict(fc="white", ec="none", alpha=.8, pad=1))
    top.plot([n - a], [c], "<", color="#000", ms=8, zorder=7); top.set_ylim(lo_ - pad, hi_ + pad); ticks(top, "H4", a, n, "%m-%d")
    top.set_title(head + f"\n4時間足(黒い三角=入る時 {jt(T, '%Y-%m-%d %H:%M')} の値段)", fontsize=11.5)
    n = d.n_at("M5", T); jS = d.n_at("M5", S) - 1; jx = d.n_at("M5", exT) - 1
    a = max(0, min(jS - 8, n - 48)); h, l = candles(low, "M5", a, n)
    lo_, hi_ = min(l.min(), v or c), max(h.max(), v or c); dd = hi_ - lo_; low.set_ylim(lo_ - .30 * dd, hi_ + .30 * dd)
    if v: low.axhspan(v - tol, v + tol, color="#e3b505", alpha=.18, lw=0); low.axhline(v, color="#8a6d00", lw=1.8, zorder=2)
    low.axvline(jS - a, color="#555", lw=1.2, ls=":", zorder=2)
    tipS = float(d.arr["M5"][1 if sg > 0 else 2][jS]); span = n - a
    box = lambda col: dict(boxstyle="round", fc="white", ec=col, alpha=.92)
    ys = (hi_ + .18 * dd) if sg > 0 else (lo_ - .18 * dd); ye = (lo_ - .18 * dd) if sg > 0 else (hi_ + .18 * dd)
    low.annotate(f"戻りが始まった{peak} {jt(d.end['M5'][jS])[6:]}", xy=(jS - a, tipS), xytext=(min(max(jS - a, span * .22), span * .70), ys), ha="center", va="center", fontsize=10.5, bbox=box("#555"), arrowprops=dict(arrowstyle="-|>", color="#555"), zorder=6)
    low.plot([jx - a], [ex], "o", ms=12, mfc="none", mec="#7b2cbf", mew=2, zorder=7)
    low.annotate(f"戻りの先 {ex:.3f}" + (f"(線まで {100 * abs(ex - v):.1f} pips)" if v else ""), xy=(jx - a, ex), xytext=(min(max(jx - a, span * .25), span * .55), ye), ha="center", va="center", fontsize=10.5, bbox=box("#7b2cbf"), arrowprops=dict(arrowstyle="-|>", color="#7b2cbf"), zorder=6)
    if yes and a_:
        t = np.datetime64(re.search(r"\(a\) (\S+)", X.at[i, "線を終値で抜けた_新_その線"])[1], "ns"); jb = d.n_at("M5", t) - 1
        low.axvline(jb - a, color="#1f4fd1", lw=1.4, zorder=2); low.text(jb - a, v, f"{jt(t)[6:]} に\n{name[:-2]}が閉じて{up}", fontsize=10.5, color="#1f4fd1", ha="center", va="top" if sg > 0 else "bottom", bbox=box("#1f4fd1"), zorder=6)
    low.plot([n - a - 1], [c], "<", color="#000", ms=10, zorder=8)
    low.text(span * .99, (lo_ - .27 * dd) if sg > 0 else (hi_ + .27 * dd), f"入る時の値段 {c:.3f}" + (f"(線の{up if sg * (c - v) < 0 else dn} {100 * abs(c - v):.1f} pips)" if v else ""), ha="right", va="center", fontsize=10.5, bbox=box("#000"), zorder=6)
    ticks(low, "M5", a, n, "%H:%M"); low.set_title("5分足(右の端が入る時。黄=線の近くと数える幅)", fontsize=11)
    print(k, i, head.replace("\n", " "), v)


p = Path(sys.argv[2]); assert not p.exists(), p
fig, axs = plt.subplots(4, 4, figsize=(25, 20), dpi=51, gridspec_kw=dict(height_ratios=[1, 1.15, 1, 1.15]))
for q, i in enumerate(new + pick):
    pic(q + 1, i, axs[(q // 4) * 2][q % 4], axs[(q // 4) * 2 + 1][q % 4])
fig.suptitle("戻りで線に届いて抜けたか。1〜5=○になった場面、6〜8=古い列だけ○で今は×の場面(緑=上げ・赤=下げ、日本時間)", fontsize=16)
fig.tight_layout(rect=(0, 0, 1, .975)); fig.savefig(p); plt.close(fig); print(p, p.stat().st_size)
