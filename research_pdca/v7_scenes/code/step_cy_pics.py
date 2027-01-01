"""実験。観測専用 / 売買未使用。手順CY の絵: 利確が変わった8(主で残った4・落ちた4)・変わらない2・三角2(くじ)。5分足と、壁が見える足(1時間足か日足)。
入る時刻までの足だけ。字は線の上に置かない。python -B step_cy_pics.py [枚数]"""
import importlib.util
import re
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
SEED = 20270101


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


Y = _load("cypb", HERE / "code/step_cy_build.py"); gate = _load("cypg", HERE.parents[1] / "scripts/picture_gate.py")
V = Y.V; np, pd, rd, NS = V.np, V.pd, V.rd, V.NS
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
for f in font_manager.findSystemFonts():
    if "ipag" in f.lower() or "NotoSansCJK" in f: font_manager.fontManager.addfont(f); plt.rcParams["font.family"] = font_manager.FontProperties(fname=f).get_name(); break
OUT = HERE.parents[1] / "docs/research/v7_scenes/step_cy"


def pick():
    t = rd("step_cy_trades.csv.gz")
    ban = set(re.findall(r"\b(?:BL|R|X)\d{4}\b", (HERE / "FINAL32.md").read_text())); rng = np.random.RandomState(SEED)
    ch = (t["利確"].astype(float) - pd.to_numeric(t["利確_old"], errors="coerce")).abs() > 1e-6; e2 = t["形"] == "e2"
    groups = [("利確が近くなって残った(主)", 3, e2 & ch & (t.CY == "前から") & (t["数える組"] == "主")), ("利確が近くなって落ちた", 3, e2 & ch & (t.CY == "落ちた") & (t.CV != "落ちた")),
              ("利確は変わらない", 1, e2 & ~ch & (t.CY == "前から")), ("三角(利確が変わった)", 1, ~e2 & ch), ("三角(変わらない)", 1, ~e2 & ~ch), ("増えた(前の利確を過ぎてから入る)", 3, t.CY == "増えた")]
    out = []
    for name, k, mask in groups:
        pool = sorted(set(t.id[mask]) - ban); out += [(name, pool[j]) for j in rng.permutation(len(pool))[:k]]
    return t.set_index("id"), out


def main(only=None, old_daily_ids=()):
    """old_daily_ids: 昔の日足の壁で利確が変わった行を CY_13 からの番号で描く(下は週足の全部)。"""
    OUT.mkdir(parents=True, exist_ok=True); m1, _c, d = V.A.load(); t, chosen = pick(); _e2, S = V.scenes(); bl = rd("step_bl_tri.csv.gz").set_index("id")
    mt = m1.t.values.astype("datetime64[ns]"); e5 = d.end["M5"]
    if old_daily_ids: chosen, only = chosen + [("昔の日足の高値で利確が変わった", i) for i in old_daily_ids], range(len(chosen) + 1, len(chosen) + 1 + len(old_daily_ids))
    for no, (group, i) in enumerate(chosen, 1):
        if only and no not in only: continue
        r = t.loc[i]; sg = 1 if r["向き"] == "買い" else -1; T = NS(r["入る時刻_utc"]); px, stop, tp = (float(r[k]) for k in ("入る値段", "損切り", "利確"))
        old = None if r["利確_old"] == "" else float(r["利確_old"])
        W = Y.walls(d, T, sg, px)
        if r["形"] == "e2":
            x, G, B3 = S[i]; s = V.J.scene(d, x, G, B3[i]); line = lambda j: float(s["fn"](int(min(j, len(e5) - 1))))
        else:
            q = bl.loc[i]; k = "upper" if sg > 0 else "lower"; end = d.end[q.tf]
            ia, ib = (int(np.searchsorted(end, NS(q[f"{k}_{a}_t"]))) for a in "ab"); va, vb = float(q[f"{k}_a_px"]), float(q[f"{k}_b_px"])
            line = lambda j, ia=ia, ib=ib, va=va, vb=vb, end=end: va + (vb - va) / (ib - ia) * (int(np.searchsorted(end, e5[min(j, len(e5) - 1)])) - ia)
        big = "日足" in r["利確の種類"] or "週足" in r["利確の種類"]; tf = "W" if group.startswith("昔の") else "D" if big else "H1"
        span = [px, stop, tp] + ([old] if old is not None else [])
        fig, axes = plt.subplots(2, 1, figsize=(13, 10.5))
        for ax, f in zip(axes, ("M5", tf)):
            n = d.n_at(f, T); a = 0 if f == "W" else max(0, n - (90 if f == "M5" else 150 if f == "D" else 130))
            o, h, l, c = (v[a:n] for v in d.arr[f]); start = d.end[f][a:n]
            for k in range(len(o)):
                col = "#d62728" if c[k] >= o[k] else "#1f77b4"; ax.plot([k, k], [l[k], h[k]], color=col, lw=.7, zorder=2)
                ax.add_patch(plt.Rectangle((k - .35, min(o[k], c[k])), .7, max(abs(c[k] - o[k]), 2e-4), color=col, zorder=2))
            m = len(o); hs = []
            if f == "M5": hs.append(ax.plot(range(m), [line(j) for j in range(a, n)], color="#ff7f0e", lw=1.3, label=f"見ている線({r['線の種類']})")[0])
            lo, hi = min(span + [l.min()]), max(span + [h.max()]); pad = (hi - lo) * .07; ax.set_ylim(lo - pad, hi + pad)
            shown = sorted({(p, s_) for p, s_ in W if lo - pad <= p <= hi + pad}, key=lambda q_: sg * q_[0])
            if f != "M5":                                    # 下の足は近い6本(値段で数える)だけ
                near = sorted({p for p, _s in W}, key=lambda p: sg * p)[:6]
                lo, hi = min(span + near + [l.min()]), max(span + near + [h.max()]); pad = (hi - lo) * .07; ax.set_ylim(lo - pad, hi + pad)
                shown = sorted({(p, s_) for p, s_ in W if p in near}, key=lambda q_: sg * q_[0])
            for p, _s in shown: ax.axhline(p, color="#aaaaaa", lw=.6, zorder=1)
            hs.append(ax.plot([], [], color="#999999", lw=.9, label="壁(灰色)。近い順:" if f == "M5" else "壁(灰色)。近い6本:")[0])
            for p, s_ in shown[:7 if f == "M5" else 20]: hs.append(ax.plot([], [], " ", label=f"  {p:.3f} {s_}")[0])
            if f == "M5" and len(shown) > 7: hs.append(ax.plot([], [], " ", label=f"  ほか {len(shown) - 7} 本")[0])
            hs.append(ax.axhline(px, color="#000000", lw=1.2, label=f"{gate.entry_label(sg, px, stop, tp)} {px:.3f}"))
            hs.append(ax.axhline(stop, color="#e60000", lw=1.2, label=f"損切り {stop:.3f}"))
            if old is not None: hs.append(ax.axhline(old, color="#2ca02c", lw=2.2, ls=":", label=f"前の利確 {old:.3f}", zorder=3))
            hs.append(ax.axhline(tp, color="#2ca02c", lw=1.4, label=f"新しい利確 {tp:.3f}", zorder=3))
            hs.append(ax.plot([m], [px], "D", color="#000000", ms=6, ls="none", label="入る分の値段")[0])
            step = max(1, m // 7); fmt = (lambda v: str(v)[:10]) if f in "DW" else (lambda v: str(v)[5:16].replace("T", " "))
            ax.set_xticks(range(0, m, step)); ax.set_xticklabels([fmt(start[j]) for j in range(0, m, step)], fontsize=8); ax.set_xlim(-1.5, m + 2)
            ax.legend(handles=hs, loc="center left", bbox_to_anchor=(1.005, .5), fontsize=9, frameon=False)
        axes[0].set_title(f"5分足(UTC・Bid・閉じた足だけ)  新しい利確: {gate.headline(sg, px, stop, tp)}", fontsize=11, loc="left")
        was = "" if old is None else ("前の利確だと: " + (gate.headline(sg, px, stop, old) if sg * (old - px) > 0 else "入る値段の後ろ"))
        if r["CY"] == "増えた": was = f"前の利確 {old:.3f} を {r['前の利確を過ぎた_pips']} pips(5分ATRの {r['前の利確を過ぎた_ATR']} 倍)過ぎてから入る"
        axes[1].set_title(dict(D="日足", H1="1時間足", W="週足")[tf] + "(入る時刻までに閉じた足)  " + was, fontsize=10, loc="left")
        fig.suptitle(f"実験・観測専用・入ってよいではない   CY{no:02d}  {i}  {r['向き']}  {group}  入る {r['入る時刻_utc']}", fontsize=12)
        fig.tight_layout(); p = OUT / f"CY_{no:02d}.png"; fig.savefig(p, dpi=85); plt.close(fig); print(p.name, i, group, p.stat().st_size)


if __name__ == "__main__":
    if sys.argv[1:2] == ["old"]: main(old_daily_ids=sys.argv[2:])
    else: main([int(a) for a in sys.argv[1:]] or None)
