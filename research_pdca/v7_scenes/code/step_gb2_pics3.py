"""実験。観測専用 / READY通知不可 / 売買未使用。決め47・37 で ○ になった場面を目で確かめる絵。勝ち負けは読まない。入る時刻より後の足は描かない。
python -B code/step_gb2_pics3.py"""
import re, sys, importlib.util, random
from pathlib import Path
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]; sys.path.insert(0, str(ROOT / "scripts"))
import picture_gate
s = importlib.util.spec_from_file_location("gb2p3", Path(__file__).resolve().parent / "step_gb2.py"); B = importlib.util.module_from_spec(s); s.loader.exec_module(B)
np, pd = B.np, B.pd
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt; from matplotlib.patches import Rectangle
plt.rcParams["font.family"] = "IPAGothic"
SEED = 20270151; OUT = ROOT / "docs/research/v7_scenes/step_gb2"
d = B.G.data(); M = {r["id"]: r for r in B.main_rows()}; _p, K = B.load_pkl("k36b.pkl"); _p, WIN = B.load_pkl("win.pkl")
Y = B.rd("step_gb2_cols.csv.gz").set_index("id"); V3 = B.rd("step_gb2_cols_v3.csv.gz").set_index("id")

# 除く番号: FINAL32 の最後の 20 と、これまでに描いた場面
final20 = set(re.search(r"最後の 20[^:：]*[:：](.*)", (B.TAB.parent / "FINAL32.md").read_text()).group(1).split()); assert len(final20) == 20
drawn = set()
for f in [*B.TAB.glob("step_gb2_pic_scenes_*.csv"), *B.TAB.glob("LOOK_STEP_GB*.csv")]:
    drawn |= set(re.findall(r"(?<![A-Za-z0-9_])(?:R\d{4}|X\d{4}|BL\d{4}(?:_cf)?)(?![0-9])", f.read_text()))
drawn |= set("X5238 R0351 X3141 X1297 R2003 X2370 X0522 X2048 X1724 R0955 X0159 X3116 X6224 X4778 X6265 X6231 R1296 X6457 X6763 X3460 X5007 R1448 X5998 R1435 X3717 R2356 X6845 R2562 X1208 X6145 X6147 X3713".split())
skip = final20 | drawn


def TF(t): return np.datetime64(t, "ns")


def candles(ax, tf, a, T):
    """tf の a 本目から、入る時刻までに閉じた足。右端に作りかけの足(5 分足から)を薄く足す。-> (高値, 安値, 本数)"""
    n = d.n_at(tf, T); o, h, l, c = (v[a:n] for v in d.arr[tf]); o, h, l, c = map(list, (o, h, l, c))
    part = False
    if tf != "M5":
        f0 = int(np.searchsorted(d.end["M5"], d.end[tf][n - 1], "right")); f1 = d.n_at("M5", T)
        if f1 > f0: o.append(d.arr["M5"][0][f0]); h.append(d.arr["M5"][1][f0:f1].max()); l.append(d.arr["M5"][2][f0:f1].min()); c.append(d.arr["M5"][3][f1 - 1]); part = True
    for k in range(len(c)):
        col = "#c33" if c[k] >= o[k] else "#36c"
        if part and k == len(c) - 1: col = "#e9a0a0" if c[k] >= o[k] else "#9bb5e8"
        ax.plot([k, k], [l[k], h[k]], color=col, lw=.6); ax.add_patch(Rectangle((k - .35, min(o[k], c[k])), .7, max(abs(c[k] - o[k]), .002), color=col))
    return np.array(h), np.array(l), len(c)


def ticks(ax, tf, a, n, k=5):
    t = list(range(0, n, max(1, n // k))); ax.set_xticks(t, [str(d.end[tf][min(a + j, len(d.end[tf]) - 1)])[5:10] for j in t], fontsize=8)


def verdict(ax, r):
    sg = B.SG(r); e, st, tg = (float(r[q]) for q in ("入る値段", "損切り", "利確")); ok = picture_gate.check(sg, e, st, tg)[0]
    ax.text(0, 1.005, picture_gate.headline(sg, e, st, tg), transform=ax.transAxes, fontsize=9, va="bottom", color="black" if ok else "#c00")


def head(r): return f"{r['向き']}  {r['入る時刻_utc'][:16].replace('T', ' ')} UTC  入る {float(r['入る値段']):.3f}"


def k36_panel(ax, i):
    r = M[i]; T, sg, px = B.TS(r), B.SG(r), float(r["入る値段"]); k = K[i]; w = k["draw"]; lo, hi = float(k["band_lo"]), float(k["band_hi"])
    t0 = min([TF(w["first"])] + [TF(x) for x in w["stop_t"]])
    tf = "H1"; a = max(0, int(np.searchsorted(d.end[tf], t0, "left")) - 24)
    if d.n_at(tf, T) - a > 800: tf = "H4"; a = max(0, int(np.searchsorted(d.end[tf], t0, "left")) - 8)
    h, l, n = candles(ax, tf, a, T); span = h.max() - l.min()
    ax.axhspan(lo, hi, color="#f5b040", alpha=.3); ax.plot([n], [px], "<", color="black", ms=8)
    at = lambda t: int(np.searchsorted(d.end[tf], TF(t), "left")) - a
    marked = []
    for num, t in enumerate(w["stop_t"], 1):
        j = at(t); y = (l[j] - .02 * span) if sg > 0 else (h[j] + .02 * span)       # 買い=止まりは上から…ではなく下へ抜ける前
        y = (h[j] + .02 * span) if sg > 0 else (l[j] - .02 * span)
        y += (.055 if sg > 0 else -.055) * span * (sum(abs(j - jj) < n / 35 for jj in marked) % 4)          # 近い番号は段をずらす
        marked.append(j); ax.text(j, y, str(num), ha="center", va="bottom" if sg > 0 else "top", fontsize=11, color="black")
    for t, lab, col in ((w["brk_t"], "抜け", "#b000b0"), (w["ret_t"], "支え", "#007a00")):
        if not t: continue
        j = at(t); ax.axvline(j, color=col, lw=1, alpha=.55); ax.text(j, l.min() - .04 * span if lab == "抜け" else h.max() + .04 * span, lab, color=col, fontsize=10, ha="center", va="center")
    ax.set_ylim(l.min() - (.1 if sg > 0 else .24) * span, h.max() + (.24 if sg > 0 else .1) * span); ax.set_xlim(-2, n + 2); ticks(ax, tf, a, n)
    atr4 = d.X["atr"]["H4"][d.n_at("H4", T) - 1 - d.off["H4"]]; dist = 100 * max(lo - px, px - hi, 0.0)
    extra = f"出入り {k['bounce']} 回  " if k["K36_turn"] == B.OK else ""
    ax.set_title(f"{head(r)}  帯({'4時間' if k['band_tf'] == 'H4' else '1時間'}足) {lo:.3f}〜{hi:.3f}  絵は{'1時間' if tf == 'H1' else '4時間'}足\n"
                 f"帯の幅 4時間足の普段の値幅の {(hi - lo) / atr4:.2f} 本分  入る値段から帯まで {dist:.1f} pips  {extra}止まり {len(w['stop_t'])} 回" + ("  → まだ(支えの足が無い)" if k["K36_turn"] == B.WAIT else "  → ○"), fontsize=9, loc="left", pad=16)
    verdict(ax, r)


def zone(ax, lo, hi, col="#f5b040"):
    if hi - lo < .02: ax.axhline((lo + hi) / 2, color="#e07000", ls="--", lw=1)
    else: ax.axhspan(lo, hi, color=col, alpha=.3)


def k40_panels(ax, ax2, i):
    r = M[i]; T, px = B.TS(r), float(r["入る値段"]); y = Y.loc[i]; lo, hi = float(y["K40_帯_下"]), float(y["K40_帯_上"]); ft = TF(y["K40_足の時刻"]); tf = "M5" if y["K40_足の分足"] == "5分足" else "M15"
    n4 = d.n_at("H4", T); a = n4 - 160; h, l, n = candles(ax, "H4", a, T); zone(ax, lo, hi); ax.plot([n], [px], "<", color="black", ms=8); ticks(ax, "H4", a, n)
    ax.set_ylim(min(l.min(), lo) - .2, max(h.max(), hi) + .2); ax.set_xlim(-2, n + 3)
    ax.set_title(f"{head(r)}\n4時間足。黄=反転の足が触れた{y['K40_帯の名前'].replace('変わった4時間足の線', '変わった4時間足の帯')} {lo:.3f}〜{hi:.3f}", fontsize=9, loc="left", pad=16); verdict(ax, r)
    n_ = d.n_at(tf, T); j = int(np.searchsorted(d.end[tf], ft, "left")); st = int(np.searchsorted(d.end[tf], TF(y["K40_戻りの始まり"]), "left")); a2 = max(0, min(st - 12, n_ - 60))
    h2, l2, n2 = candles(ax2, tf, a2, T); zone(ax2, lo, hi); ax2.axhline(px, color="black", lw=.8, ls=":"); ax2.plot([n2], [px], "<", color="black", ms=8)
    ax2.axvline(st - a2 - .5, color="#888", ls="--", lw=.8); ax2.add_patch(Rectangle((j - a2 - .6, l2[j - a2]), 1.2, h2[j - a2] - l2[j - a2], fill=False, ec="black", lw=1.4))
    w = max(h2.max(), px) - min(l2.min(), px); ax2.set_ylim(min(l2.min(), px) - .15 * w, max(h2.max(), px) + .15 * w); ax2.set_xlim(-1, n2 + 2); ax2.set_xticks([])
    ax2.set_title(f"何があれば○か: 戻りの中で、帯に触れた反転の足が出る\n{y['K40_足の分足']}。黒枠={y['K40_足の時刻'][5:].replace('T', ' ')} の足({y['K40_足の種類']})  破線=戻りの始まり  点線=入る値段", fontsize=9, loc="left")


def k09_panels(ax, ax2, i):
    r = M[i]; T, px = B.TS(r), float(r["入る値段"]); y = Y.loc[i]; sp = lambda c: y[c].split("、")
    its = list(zip(sp("K09_届いた物_種類"), sp("K09_届いた物_足"), map(float, sp("K09_届いた物_下端")), map(float, sp("K09_届いた物_上端")), map(float, sp("K09_届いた物_値段")), sp("K09_届いた物_時刻")))
    old = [x for x in V3.at[i, "K09_届いた物_新"].split("、") if x]; assert not old, (i, old)
    big = "D" if all(x[1] == "D" for x in its) else "H4"; n = d.n_at(big, T); a = n - (180 if big == "D" else 180); h, l, m = candles(ax, big, a, T)
    for x in its: zone(ax, x[2], x[3])
    ax.plot([m], [px], "<", color="black", ms=8); ticks(ax, big, a, m); ax.set_xlim(-2, m + 3)
    ax.set_ylim(min(l.min(), min(x[2] for x in its)) - .3, max(h.max(), max(x[3] for x in its)) + .3)
    names = "、".join(dict.fromkeys(f"{x[0]} {x[2]:.3f}" + (f"〜{x[3]:.3f}" if x[3] - x[2] > .001 else "") for x in its))
    names = names if len(names) < 75 else names[:72] + "…"
    ax.set_title(f"{head(r)}\n{'日足' if big == 'D' else '4時間足'}。黄・破線=届いた物: {names}", fontsize=9, loc="left", pad=16); verdict(ax, r)
    s5, n5 = WIN[i]; a5 = max(0, min(s5 - 20, n5 - 90)); h2, l2, m2 = candles(ax2, "M5", a5, T)
    for x in its: zone(ax2, x[2], x[3])
    ax2.axhline(px, color="black", lw=.8, ls=":"); ax2.plot([m2], [px], "<", color="black", ms=8); ax2.axvline(s5 - a5 - .5, color="#888", ls="--", lw=.8)
    for x in its:
        j = int(np.searchsorted(d.end["M5"], TF(x[5]), "left")) - a5
        if 0 <= j < m2: ax2.plot([j], [x[4]], "o", mfc="none", color="black", ms=10)
    w = max(h2.max(), px) - min(l2.min(), px); ax2.set_ylim(min(l2.min(), px) - .3 * w, max(h2.max(), px) + .3 * w); ax2.set_xlim(-1, m2 + 2); ax2.set_xticks([])
    ax2.set_title("何があれば○か: 戻りが、上の足の線か帯まで届いている(4時間足の値幅の4分の1以内も届いた扱い)\n5分足。丸=届いた所  破線=届きを見る範囲の始まり  点線=入る値段", fontsize=9, loc="left")


def pick(ids, n):
    pool = sorted(i for i in ids if i not in skip); return random.Random(SEED).sample(pool, n), len(ids), len(pool)


def main():
    main_ = [i for i in Y.index if Y.at[i, "組"] == "主"]; ch = lambda c, to: [i for i in main_ if V3.at[i, c] == B.NG and Y.at[i, c] == to]
    b = lambda i: int(Y.at[i, "K36_抜け前の出入り回数"]); ok36 = ch("K36_新", B.OK)
    groups = [("K36_kaeri0", [i for i in ok36 if b(i) == 0]), ("K36_kaeri1-2", [i for i in ok36 if 1 <= b(i) <= 2]), ("K36_kaeri3", [i for i in ok36 if b(i) >= 3]), ("K36_mada", ch("K36_新", B.WAIT)), ("K40_ok", ch("K40_新", B.OK)), ("K09_ok", ch("K09_新", B.OK))]
    OUT.mkdir(parents=True, exist_ok=True); W = B.W / "pics3"; W.mkdir(exist_ok=True); rows = []
    ttl = {"K36_kaeri0": "抜け前の出入り 0 回", "K36_kaeri1-2": "抜け前の出入り 1〜2 回", "K36_kaeri3": "抜け前の出入り 3 回以上", "K36_mada": "まだ", "K40_ok": "帯の中の反転の足 ×→○", "K09_ok": "上の足の線・帯に届いた ×→○"}
    for name, ids in groups:
        sel, n_all, n_pool = pick(ids, 4); rows += [dict(絵=name + ".png", 順=j + 1, id=i, 母数=n_all, 番号を除いた後=n_pool, 種=SEED) for j, i in enumerate(sel)]
        if name.startswith("K36"):
            fig, axs = plt.subplots(2, 2, figsize=(17, 10.5))
            for ax, i in zip(axs.flat, sel): k36_panel(ax, i)
            fig.suptitle(f"役割が変わった帯({ttl[name]})  何があれば○か: 同じ帯で2回止まる → 力強く抜ける → 抜けた側から戻って、その帯で支えられる(数字=止まった順)", fontsize=12)
        else:
            fig, axs = plt.subplots(4, 2, figsize=(15, 17), gridspec_kw=dict(width_ratios=[1.2, 1]))
            for (ax, ax2), i in zip(axs, sel): (k40_panels if name == "K40_ok" else k09_panels)(ax, ax2, i)
            fig.suptitle(f"{ttl[name]}  右端が入る所。その後は描かない", fontsize=12)
        fig.tight_layout(rect=(0, 0, 1, .97 if name.startswith("K36") else .98)); p = W / f"{name}.png"; fig.savefig(p, dpi=70); plt.close(fig); print(name, sel, n_all, n_pool, p.stat().st_size // 1024, "KB")
    pd.DataFrame(rows).to_csv(W / "step_gb2_pics3_scenes.csv", index=False)


if __name__ == "__main__":
    main()
