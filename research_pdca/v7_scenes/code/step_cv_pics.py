"""実験。観測専用 / 売買未使用。手順CV の絵: 近く6・遠く2・増えた3・落ちた1(くじ。種は下)。5分足と1分足、入る時刻まで。文字は線の上に置かず、下の説明にまとめる。勝ち負けは描かない。
python -B step_cv_pics.py [枚数]"""
import importlib.util
import re
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
SEED = 20270101


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


V = _load("cvpb", HERE / "code/step_cv_build.py"); gate = _load("cvpg", HERE.parents[1] / "scripts/picture_gate.py")
np, pd, rd, NS = V.np, V.pd, V.rd, V.NS
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Patch
for f in font_manager.findSystemFonts():
    if "ipag" in f.lower() or "NotoSansCJK" in f: font_manager.fontManager.addfont(f); plt.rcParams["font.family"] = font_manager.FontProperties(fname=f).get_name(); break
OUT = HERE.parents[1] / "docs/research/v7_scenes/step_cv"
M = lambda n: np.timedelta64(n, "m")


def pick():
    t = rd("step_cv_trades.csv.gz"); t = t[t["形"] == "e2"]
    ban = set(re.findall(r"\b(?:BL|R|X)\d{4}\b", (HERE / "FINAL32.md").read_text())); rng = np.random.RandomState(SEED)
    sg = t["向き"].map({"買い": 1, "売り": -1}); d = sg * (pd.to_numeric(t["損切り"], errors="coerce") - pd.to_numeric(t["損切り_old"], errors="coerce"))
    out = []
    for name, k, mask in (("近くなった", 6, (t.CV == "前から") & (d > 1e-6)), ("遠くなった", 2, (t.CV == "前から") & (d < -1e-6)),
                          ("増えた", 3, t.CV == "増えた"), ("落ちた", 1, t.CV == "落ちた")):
        pool = sorted(set(t.id[mask]) - ban); out += [(name, pool[j]) for j in rng.permutation(len(pool))[:k]]
    return t.set_index("id"), out


def candles(ax, o, h, l, c):
    for i in range(len(o)):
        col = "#d62728" if c[i] >= o[i] else "#1f77b4"; ax.plot([i, i], [l[i], h[i]], color=col, lw=.7, zorder=2)
        ax.add_patch(plt.Rectangle((i - .35, min(o[i], c[i])), .7, max(abs(c[i] - o[i]), 2e-4), color=col, zorder=2))


def main(limit=12):
    OUT.mkdir(parents=True, exist_ok=True); m1, _c, d = V.A.load(); _e2, S = V.scenes(); t, chosen = pick()
    e5, (o5, h5, l5, c5) = d.end["M5"], d.arr["M5"]; mt = m1.t.values.astype("datetime64[ns]")
    for no, (group, i) in enumerate(chosen[:limit], 1):
        r = t.loc[i]; sg = 1 if r["向き"] == "買い" else -1; entry = NS(r["入る時刻_utc"]); px, new, tp = float(r["入る値段"]), float(r["損切り"]), float(r["利確"])
        old = None if r["損切り_old"] == "" else float(r["損切り_old"])
        x, G, B3 = S[i]; s = V.J.scene(d, x, G, B3[i]); jt = s["jt"]
        q_new = V.A3.swing_stop(d, entry, sg, s["fn"], 2); q_old = V.A3.swing_stop(d, s["T"], sg, s["fn"], 2) if old is not None else None
        assert abs(round(q_new[1] - sg * .01, 3) - new) < 1e-6
        n5 = int(np.searchsorted(e5, entry, "right")); k1 = int(np.searchsorted(mt, entry, "left"))
        a5 = min([jt, q_new[0]] + ([q_old[0]] if q_old else [])) - 12; a5 = max(min(a5, n5 - 60), n5 - 150)
        first = int(np.searchsorted(mt, e5[min(q_new[0], jt)] - M(20))); a1 = max(min(first, k1 - 60), k1 - 150)
        fig, axes = plt.subplots(2, 1, figsize=(13, 10))
        for ax, five in zip(axes, (True, False)):
            if five:
                o, h, l, c = (v[a5:n5] for v in (o5, h5, l5, c5)); start = e5[a5:n5] - M(5); idx = np.arange(a5, n5)
            else:
                o, h, l, c = (m1[k].values[a1:k1] for k in ("BidOpen", "BidHigh", "BidLow", "BidClose")); start = mt[a1:k1]
                idx = np.searchsorted(e5, start, "right")                                    # その1分が入る5分足
            n = len(o); candles(ax, o, h, l, c); hs = []
            ln = [float(s["fn"](int(min(j, len(e5) - 1)))) for j in idx]
            hs.append(ax.plot(range(n), ln, color="#ff7f0e", lw=1.3, label=f"見ている線({r['線の種類']})")[0])
            want = [px, new] + ([old] if old is not None else [])
            lo, hi = min([l.min()] + want), max([h.max()] + want)
            if abs(tp - px) < (2.5 if five else .6) * (hi - lo): lo, hi = min(lo, tp), max(hi, tp)
            pad = (hi - lo) * .08; ax.set_ylim(lo - pad, hi + pad)
            hs.append(ax.axhline(px, color="#000000", lw=1.1, label=f"{gate.entry_label(sg, px, new, tp)} {px:.3f}"))
            if old is not None: hs.append(ax.axhline(old, color="#888888", lw=2.0, ls=":", label=f"前の損切り {old:.3f}"))
            hs.append(ax.axhline(new, color="#e60000", lw=1.2, label=f"新しい損切り {new:.3f}"))
            inside = lo - pad <= tp <= hi + pad
            hs.append(ax.axhline(tp if inside else np.nan, color="#2ca02c", lw=1.1, label=f"利確 {tp:.3f}" + ("" if inside else "(枠の外)")))
            # 線に触れた5分足(黄)
            ts = e5[jt] - M(5); k0, k9 = int(np.searchsorted(start, ts, "left")), int(np.searchsorted(start, e5[jt], "left"))
            if k9 > k0: ax.axvspan(k0 - .5, k9 - .5, color="#ffe066", alpha=.55, zorder=0); hs.append(Patch(color="#ffe066", label="線に触れた5分足"))
            # 使った山谷
            for q, col, mk, name in ((q_old, "#888888", "s", "前の損切りに使った山谷"), (q_new, "#e60000", "^" if sg > 0 else "v", "新しい損切りに使った山谷")):
                if q is None: continue
                k0, k9 = int(np.searchsorted(start, e5[q[0]] - M(5), "left")), int(np.searchsorted(start, e5[q[0]], "left"))
                if k9 <= k0: continue
                seg = (l if sg > 0 else h)[k0:k9]; k = k0 + int(np.argmin(seg) if sg > 0 else np.argmax(seg))
                hs.append(ax.plot([k], [q[1] - sg * pad * .45], mk, color=col, ms=10 if mk != "s" else 7, ls="none", label=name)[0])
            # 戻って返した足の終わり(場面の時刻)
            k = int(np.searchsorted(start, s["T"], "left"))
            if 0 < k < n: hs.append(ax.axvline(k - .5, color="#9467bd", lw=1.0, ls="--", label="場面の時刻(前の損切りはここまで)"))
            hs.append(ax.plot([n], [px], "D", color="#000000", ms=6, ls="none", label="入る分の値段")[0])
            step = max(1, n // 7); ax.set_xticks(range(0, n, step)); ax.set_xticklabels([str(start[j])[5:16].replace("T", " ") for j in range(0, n, step)], fontsize=8); ax.set_xlim(-1.5, n + 2)
            ax.legend(handles=hs, loc="center left", bbox_to_anchor=(1.005, .5), fontsize=9, frameon=False)
        axes[0].set_title(f"5分足(UTC・Bid)  新しい損切り: {gate.headline(sg, px, new, tp)}", fontsize=11, loc="left")
        axes[1].set_title("1分足(入る時刻の前の分まで)" + ("" if old is None else f"  前の損切りだと: {V_old(sg, px, old, tp)}"), fontsize=10, loc="left")
        fig.suptitle(f"実験・観測専用・入ってよいではない   CV{no:02d}  {i}  {r['向き']}  {group}  入る {r['入る時刻_utc']}", fontsize=12)
        fig.tight_layout(); p = OUT / f"CV_{no:02d}.png"; fig.savefig(p, dpi=85); plt.close(fig); print(p.name, i, group, p.stat().st_size)


def V_old(sg, px, old, tp):
    try: return gate.headline(sg, px, old, tp)
    except ValueError: return "置けない(入る値段の反対側)"


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 12)
