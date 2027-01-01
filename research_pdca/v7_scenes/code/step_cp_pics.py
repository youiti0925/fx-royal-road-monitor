"""実験。観測専用 / 売買未使用。手順CP の絵: 違いが出た行から6場面(種は下)。5分足と1分足、入る時刻まで(入る分は始値だけ)。勝ち負けは描かない。
python -B step_cp_pics.py"""
import importlib.util
import re
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
SEED = 20270127


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


C = _load("v7cppc", HERE / "code/step_cp_check.py"); gate = _load("v7cpgate", HERE.parents[1] / "scripts/picture_gate.py")
B, E, np, pd, TAB = C.B, C.E, C.np, C.pd, C.TAB
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
for f in font_manager.findSystemFonts():
    if "ipag" in f.lower() or "NotoSansCJK" in f: font_manager.fontManager.addfont(f); plt.rcParams["font.family"] = font_manager.FontProperties(fname=f).get_name(); break
OUT = HERE.parents[1] / "docs/research/v7_scenes/step_cp"


def pick():
    e = C.rd("step_cp_e2.csv"); tri = C.rd("step_cp_tri.csv"); st = C.rd("step_cp_stop.csv"); a = C.rd("step_cp_all.csv")
    ban = set(re.findall(r"\b(?:BL|R|X)\d{4}\b", (HERE / "FINAL32.md").read_text())); rng = np.random.RandomState(SEED)
    d = (pd.to_numeric(st["同じ値も山谷(入るまで)"], errors="coerce") - pd.to_numeric(st.table_stop)).abs()
    groups = [("押しの足が山を越えた(私が早い)", 2, e.id[e.cause.str.startswith("押しの足")]), ("底の前の足を使う(私は入らない)", 1, e.id[e.cause.str.startswith("山と押しの左側")]),
              ("三角: 0.001 の差", 1, tri.id[tri["見つけた足から"] != "同じ"]), ("待つ間に新しい山谷が決まった", 1, st.id[(st.form == "e2") & (d > .03)]),
              ("入った瞬間に損切りの外", 1, a.id[a.stop_at_open == "True"])]
    out = []
    for name, k, ids in groups:
        pool = sorted(set(ids) - ban - {i for _n, i in out}); out += [(name, pool[j]) for j in rng.permutation(len(pool))[:k]]
    return out


def candles(ax, t, o, h, l, c, fmt):
    for i in range(len(t)):
        col = "#d62728" if c[i] >= o[i] else "#1f77b4"; ax.plot([i, i], [l[i], h[i]], color=col, lw=.7); ax.add_patch(plt.Rectangle((i - .35, min(o[i], c[i])), .7, max(abs(c[i] - o[i]), 2e-4), color=col))
    step = max(1, -(-len(t) // 6)); ax.set_xticks(range(0, len(t), step)); ax.set_xticklabels([str(t[i])[5:16].replace("T", " ") for i in range(0, len(t), step)], fontsize=8)


def main():
    OUT.mkdir(parents=True, exist_ok=True); m1, _c, d = B.A.load(); m = C.M1(m1[m1.t < pd.Timestamp("2024-02-01")]); T = C.rd("step_cd_trades.csv.gz").set_index("id")
    e = C.rd("step_cp_e2.csv").set_index("id"); st = C.rd("step_cp_stop.csv").set_index("id"); tri = C.rd("step_cp_tri.csv").set_index("id"); bl = C.rd("step_bl_tri.csv.gz").set_index("id")
    tabs = {n: B.rows_of(n) for n in B.A.NAMES}
    for no, (group, i) in enumerate(pick(), 1):
        r = T.loc[i]; sg = 1 if r["向き"] == "買い" else -1; entry = np.datetime64(r["入る時刻_utc"], "ns"); px, stop, tp = (float(r[k]) for k in ("入る値段", "損切り", "利確"))
        extra, lines, marks = [], [], []
        if r["形"] == "e2":
            X, G, _a, _b, B3 = tabs["halfyear" if i[0] == "R" else "2y_extra"]; x = next(X[X.id == i].itertuples(index=False)); s = B.scene(d, x, G, B3[i])
            ts = d.end["M5"][s["jt"]] - C.FIVE; start = ts - np.timedelta64(40, "m"); line_at = lambda q: s["fn"](int(np.searchsorted(d.end["M5"], q, "left")))
            marks = [(ts, "線に触れた5分足"), (s["T"], "戻って返した足の終わり")]
            mine = e.at[i, "mine"]
            if e.at[i, "cause"]: extra.append(f"私の道具(追記7の読み): {mine}")
            v = st.at[i, "同じ値も山谷(入るまで)"]
            if v and abs(float(v) - stop) > 5e-4: lines.append((float(v), "入るまでの新しい山谷の損切り(表は使っていない)", "#9467bd", "--"))
        else:
            q = bl.loc[i]; end = d.end[q.tf]; idx = lambda z: int(np.searchsorted(end, np.datetime64(z, "ns"), "left")); start = np.datetime64(q.upper_a_t, "ns") - np.timedelta64(60, "m"); start = min(start, np.datetime64(q.lower_a_t, "ns") - np.timedelta64(60, "m"))
            fns = []
            for k in ("upper", "lower"):
                ia, ib, va, vb = idx(q[f"{k}_a_t"]), idx(q[f"{k}_b_t"]), float(q[f"{k}_a_px"]), float(q[f"{k}_b_px"])
                fns.append(lambda z, ia=ia, ib=ib, va=va, vb=vb, end=end, idx=idx: va + (vb - va) / (ib - ia) * (idx(z) - ia))
            line_at = None
            if tri.at[i, "見つけた足から"] != "同じ": extra.append("線の外へ少しでも出たら(私): " + tri.at[i, "見つけた足から"].replace("違う ", "") + "(UTC)/表は 0.001 より外")
        df = m.cut(start, entry); assert df.t.max() <= pd.Timestamp(entry)
        b = E.Bars(df, entry + C.ONE); F = E.five(b)
        fig, (a5, a1) = plt.subplots(2, 1, figsize=(13, 9.5))
        keep = slice(max(0, len(F["c"]) - 110), len(F["c"]))
        candles(a5, F["end"][keep], F["o"][keep], F["h"][keep], F["l"][keep], F["c"][keep], "5m")
        j0 = max(0, b.n - 110) if r["形"] != "e2" else min(b.first_at(ts - np.timedelta64(8, "m")), max(0, b.n - 60))
        t1 = b.t[j0:]; candles(a1, t1, b.bo[j0:], b.bh[j0:], b.bl[j0:], b.bc[j0:], "1m")
        for ax, tt, five in ((a5, F["end"][keep], True), (a1, t1, False)):
            lows = (F["l"][keep] if five else b.bl[j0:]); highs = (F["h"][keep] if five else b.bh[j0:])
            lo = min(lows.min(), stop, px); hi = max(highs.max(), stop, px)
            for v, *_x in lines: lo, hi = min(lo, v), max(hi, v)
            if abs(tp - px) < 2.5 * (hi - lo): lo, hi = min(lo, tp), max(hi, tp)
            pad = (hi - lo) * .07; ax.set_ylim(lo - pad, hi + pad); n = len(tt)
            for v, name, col, ls in [(px, f"{gate.entry_label(sg, px, stop, tp)}(表) {px:.3f}", "#000000", "-"), (stop, f"損切り {stop:.3f}", "#e377c2", "-"), (tp, f"利確 {tp:.3f}", "#2ca02c", "-")] + lines:
                if lo - pad <= v <= hi + pad: ax.axhline(v, color=col, lw=1.1, ls=ls); ax.text(n + .5, v, name, color=col, fontsize=9, va="center")
                else: ax.text(n + .5, hi if v > hi else lo, name + "(枠の外)", color=col, fontsize=9)
            key = tt - (C.FIVE if five else np.timedelta64(0, "m"))                      # 足の始まり
            if line_at: ax.plot(range(n), [line_at(q + (C.ONE if not five else np.timedelta64(0, "m"))) for q in key], color="#ff7f0e", lw=1.2)
            else:
                for fn, nm in zip(fns, ("上の線", "下の線")):
                    ax.plot(range(n), [fn(q + C.ONE) for q in key], color="#ff7f0e", lw=1.2); ax.text(0, fn(key[0] + C.ONE), nm, color="#ff7f0e", fontsize=9)
            if not five and r["形"] == "e2" and e.at[i, "cause"] and e.at[i, "mine"].startswith("("):
                k = int(np.searchsorted(tt, np.datetime64(e.at[i, "mine"].split("'")[1], "ns")))
                if k < n: ax.axvline(k, color="#d62728", lw=1.4, ls="-."); ax.text(k + .4, hi, "私が入る分", color="#d62728", fontsize=9)
            for q_, (w, name) in enumerate(marks):
                k = int(np.searchsorted(tt, w, "right" if five else "left"))
                if 0 < k < n: ax.axvline(k - .5, color="#888888", lw=.9, ls=":"); ax.text(k - .4, lo - pad * (.75 if q_ == 0 else .2), name, fontsize=8, color="#555555")
            ax.axvline(n - 1, color="#000000", lw=.6, ls="--"); ax.set_xlim(-2, n + max(18, n * .28))
        if group.startswith("入った瞬間"): extra.append(f"入る分の始値 Bid {df.BidOpen.iat[-1]:.3f} / Ask {df.AskOpen.iat[-1]:.3f}。売りは Ask で出るので、始値がもう損切りの外")
        a5.set_title(f"5分足(時刻は足の終わり・UTC・Bid)  {gate.headline(sg, px, stop, tp)}", fontsize=11, loc="left")
        a1.set_title("1分足(時刻は足の始まり)。右端の点線が入る分(始値だけ)  " + " / ".join(extra), fontsize=10, loc="left")
        fig.suptitle(f"実験・観測専用・入ってよいではない   CP{no}  {i}  {r['向き']}  {group}  入る {r['入る時刻_utc']}", fontsize=12)
        fig.tight_layout(); p = OUT / f"CP_{no:02d}.png"; fig.savefig(p, dpi=85); plt.close(fig); print(p.name, i, p.stat().st_size)


if __name__ == "__main__":
    main()
