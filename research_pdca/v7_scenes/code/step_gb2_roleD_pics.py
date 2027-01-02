"""実験。観測専用 / READY通知不可 / 売買未使用。決め37 を決めるための絵と数。表は替えない。勝ち負けは読まない。入る時刻より後の足は描かない・使わない。
python -B code/step_gb2_roleD_pics.py num|pics"""
import sys, re, importlib.util
from pathlib import Path
sys.dont_write_bytecode = True
s = importlib.util.spec_from_file_location("gb2rp", Path(__file__).resolve().parent / "step_gb2_roleD.py"); m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
B, np, read, EPS = m.B, m.np, m.read, m.EPS
import pandas as pd
d = B.G.data(); M = {r["id"]: r for r in B.main_rows()}; _p, R = B.load_pkl("row.pkl"); _p, RD = B.load_pkl("roled.pkl"); _p, K = B.load_pkl("k36.pkl"); _p, WHY = B.load_pkl("k36why.pkl")
Y = B.rd("step_gb2_cols.csv.gz").set_index("id")
D5 = B._load("gb2rp_d5", "step_dn5_k40.py"); D5.more()
BB = {tf: dict(zip(("o", "h", "l", "c"), d.arr[tf]), end=d.end[tf], atr=np.zeros(len(d.end[tf]))) for tf in ("M5", "M15", "H1", "H4", "D")}
PV = {tf: D5.BY.C.pivots(BB[tf], D5.BY.C.WING[tf]) for tf in ("H4", "D")}


def window(i):
    """K09 の届きを見る 5 分足の範囲(step_gb2.row と同じ)。-> (始まりの番号, 終わりの番号)"""
    r = M[i]; T, sg = B.TS(r), B.SG(r)
    f = D5.facts(d, T, sg, B.NG, None); q = read.pull(d, T, sg); ex, xt, _b, _o = D5.CK.base_point(d, T, sg, q)
    FT = {i: dict(sg=sg, extreme=None if ex is None else float(ex), extreme_t=None if xt is None else str(xt), close=f["close"], atr4=f["atr4"], h4_lines=f["h4_lines"], d_lines=f["d_lines"], dwave=None)}
    cx = D5.BY.context(BB, PV, FT, dict(id=i, time_utc=r["入る時刻_utc"][:16], side=r["向き"], K31=B.NG))
    b_, a_, n_ = cx["winx"]; wl, wh, _ = R[i]["win"]
    assert abs(float(b_["l"][a_:n_].min()) - wl) < 1e-9 and abs(float(b_["h"][a_:n_].max()) - wh) < 1e-9 and n_ == d.n_at("M5", T), i
    return a_, n_


def cases():
    """-> (日足で K09 が ×→○ になる主の行, 4時間足・1時間足の K36 ○ の主の行)。1 行 = (id, 帯の下, 上, 支えた足が閉じた時刻, 帯の中身)"""
    D, H = [], []
    for i, r in M.items():
        if r["組_合わせ"] != "主": continue
        sg = B.SG(r); o = R[i]
        hit = [x for x in RD[i] if m.reach_band(o, sg, x["lo"], x["hi"])]
        if hit and Y.at[i, "K09_新"] == B.NG:
            ext = o["win"][0] if sg > 0 else o["win"][1]
            x = min(hit, key=lambda z: (abs(ext - (z["hi"] if sg > 0 else z["lo"])), z["lo"])); D.append((i, x["lo"], x["hi"], pd.Timestamp(d.end["D"][x["ret"]]), x))
        if Y.at[i, "K36_新"] == B.OK:
            t = re.findall(r"、(\d{4}-\d\d-\d\d \d\d:\d\d) の1時間足で反対側", WHY[i]); assert t, (i, WHY[i])
            H.append((i, float(K[i]["band_lo"]), float(K[i]["band_hi"]), pd.Timestamp(t[0]), K[i]["band_tf"]))
    return D, H


def facts(i, lo, hi, ret):
    r = M[i]; sg = B.SG(r); px = float(r["入る値段"]); a, n = window(i); o5, h5, l5, c5 = (v[a:n] for v in d.arr["M5"])
    near, far = (hi, lo) if sg > 0 else (lo, hi); ext = float(l5.min() if sg > 0 else h5.max())
    inside = lo - EPS <= px <= hi + EPS
    return dict(幅=hi - lo, 中=inside, 端からpips=0.0 if inside else 100 * min(abs(px - lo), abs(px - hi)), 支えた日から=(pd.Timestamp(B.TS(r)) - ret).total_seconds() / 86400,
                届かず=sg * (ext - near) > EPS,                              # 戻りの先が手前の端まで来ていない(許し幅で届いた扱い)
                奥=inside and sg * (px - (lo + hi) / 2) < -EPS,               # 入る値段が帯の真ん中より奥
                ずっと中=bool((sg * (c5 - near) <= EPS).all()),               # 戻りの間の5分足の終値が一度も帯の手前の外に無い
                始め中=bool(sg * (o5[0] - near) <= EPS), n5=n - a)


def num():
    D, H = cases()
    for name, L in (("日足の帯で K09 ×→○(主)", D), ("K36 ○(主)", H)):
        F = pd.DataFrame([facts(i, lo, hi, ret) for i, lo, hi, ret, _x in L])
        q = lambda c: "/".join(f"{v:.2f}" for v in F[c].quantile([0, .25, .5, .75, 1]))
        out = F[~F.中]
        print(f"{name} {len(F)}行 | 幅(円) 最小/25%/中/75%/最大 {q('幅')} | 入る値段が帯の中 {int(F.中.sum())} 外 {len(out)}(端からpips 中{out['端からpips'].median():.1f} 最大{out['端からpips'].max():.1f})")
        print(f"   支えた足から入るまで(日) {q('支えた日から')} | 手前の端に届かず {int(F.届かず.sum())} | 真ん中より奥で入る {int(F.奥.sum())} | 戻りの間ずっと帯の手前に出ない {int(F.ずっと中.sum())} | 戻りの始めから帯の中か奥 {int(F.始め中.sum())}"
              f" | 奥かずっと中 {int((F.奥 | F.ずっと中).sum())} | 手前の端に触れて手前で入る {int((~F.届かず & ~F.中 & ~F.ずっと中).sum())} | 見る範囲の5分足の本数 中{F.n5.median():.0f}")
    print("K36 の帯の足", pd.Series([x[4] for x in H]).value_counts().to_dict())


def pics():
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt; from matplotlib.patches import Rectangle
    plt.rcParams["font.family"] = "IPAGothic"; W = B.W
    final20 = set(re.search(r"最後の 20[^:：]*[:：](.*)", (B.TAB.parent / "FINAL32.md").read_text()).group(1).split()); assert len(final20) == 20, final20
    D, _H = cases(); pool = [x for x in D if x[0] not in final20]; rs = np.random.RandomState(20270108); sel = [pool[k] for k in rs.permutation(len(pool))[:6]]
    print("日足の行", len(D), "最後の20を除いて", len(pool))

    def candles(ax, tf, a, b):
        o, h, l, c = (v[a:b] for v in d.arr[tf])
        for k in range(len(c)):
            col = "#c33" if c[k] >= o[k] else "#36c"; ax.plot([k, k], [l[k], h[k]], color=col, lw=.6); ax.add_patch(Rectangle((k - .35, min(o[k], c[k])), .7, max(abs(c[k] - o[k]), .002), color=col))
        return h, l
    for num_, part in (("08", sel[:3]), ("09", sel[3:])):
        fig, axs = plt.subplots(3, 2, figsize=(15, 13), gridspec_kw=dict(width_ratios=[1.25, 1]))
        for (ax, ax2), (i, lo, hi, ret, x) in zip(axs, part):
            r = M[i]; T, sg, px = B.TS(r), B.SG(r), float(r["入る値段"]); n = d.n_at("D", T); a = max(0, min(n - 250, x["stops"][0] - 8))
            h, l = candles(ax, "D", a, n); span = h.max() - l.min()
            ax.axhspan(lo, hi, color="#f5b040", alpha=.28); ax.plot([n - a + 1], [px], "<", color="black", ms=8)
            for lab, js in (("1", x["stops"]), ("2", [x["brk"]]), ("3", [x["ret"]])):
                for j in js:
                    above = (sg > 0) == (lab == "2"); up = (lab == "1" and sg < 0) or (lab == "3" and sg > 0) or (lab == "2" and sg > 0)
                    y = h[j - a] + .025 * span if up else l[j - a] - .025 * span
                    ax.annotate(lab, (j - a, y), ha="center", va="bottom" if up else "top", fontsize=11, fontweight="bold")
            f0 = int(np.searchsorted(d.end["M5"], d.end["D"][n - 1], "right")); f1 = d.n_at("M5", T)       # 作りかけの日足(入る時刻より前の 5 分足だけ)
            if f1 > f0:
                fo, fh, fl, fc = float(d.arr["M5"][0][f0]), float(d.arr["M5"][1][f0:f1].max()), float(d.arr["M5"][2][f0:f1].min()), float(d.arr["M5"][3][f1 - 1]); col = "#e9a0a0" if fc >= fo else "#9bb5e8"
                ax.plot([n - a, n - a], [fl, fh], color=col, lw=.8); ax.add_patch(Rectangle((n - a - .35, min(fo, fc)), .7, max(abs(fc - fo), .002), color=col))
            ax.set_ylim(l.min() - .09 * span, h.max() + .09 * span); ax.set_xlim(-2, n - a + 4)
            tk = list(range(0, n - a, max(1, (n - a) // 6))); ax.set_xticks(tk, [str(d.end["D"][a + k])[:7] for k in tk], fontsize=8)
            ax.set_title(f"日足  {r['向き']}  入る {str(r['入る時刻_utc'])[:16].replace('T', ' ')} UTC  帯 {lo:.3f}〜{hi:.3f}(幅 {hi - lo:.2f}円)\n1=帯で止まった日  2=抜けた日  3=反対側から支えた日(右端の薄い足は作りかけの日)", fontsize=10, loc="left")
            s5, n5 = window(i); a5 = max(0, min(s5 - 6, n5 - 90)); h2, l2 = candles(ax2, "M5", a5, n5)
            ax2.axhspan(lo, hi, color="#f5b040", alpha=.28); ax2.axhline(px, color="black", lw=.8, ls=":"); ax2.plot([n5 - a5], [px], "<", color="black", ms=8)
            ax2.axvline(s5 - a5 - .5, color="#888", lw=.8, ls="--")
            k = s5 + int(np.argmin(d.arr["M5"][2][s5:n5]) if sg > 0 else np.argmax(d.arr["M5"][1][s5:n5])); tip = d.arr["M5"][2 if sg > 0 else 1][k]
            ax2.plot([k - a5], [tip], "o", mfc="none", color="black", ms=11)
            ymin, ymax = min(l2.min(), px, lo), max(h2.max(), px, hi); pad = .06 * (ymax - ymin)
            ymin, ymax = min(l2.min(), px), max(h2.max(), px); w = ymax - ymin; ax2.set_ylim(ymin - .6 * w, ymax + .6 * w); ax2.set_xlim(-1, n5 - a5 + 4); ax2.set_xticks([])
            ax2.set_title(f"5分足  点線と三角=入る値段 {px:.3f}  丸=戻りの一番先  縦の破線=届きを見る範囲の始まり", fontsize=10, loc="left")
        fig.suptitle("日足の「役割が変わった帯」(黄色)に届いたと数えるか。右端が入る所で、その後は描かない", fontsize=12)
        fig.tight_layout(rect=(0, 0, 1, .975)); p = W / f"GB_{num_}.png"; fig.savefig(p, dpi=72); print(p, [z[0] for z in part], p.stat().st_size // 1024, "KB")


if __name__ == "__main__":
    {"num": num, "pics": pics}[sys.argv[1]]()
