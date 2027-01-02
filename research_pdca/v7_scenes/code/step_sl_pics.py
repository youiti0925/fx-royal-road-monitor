"""実験。観測専用 / 売買未使用。手順SL の絵: K23 の前の線(点線)と入る根拠の線(実線)。丸 = 数えるのを止めた時刻。入る時刻より後の足は描かない。勝ち負けは無い。
python3 -B step_sl_pics.py"""
import gzip, sys, types
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"; OUT = HERE.parents[1] / "docs/research/v7_scenes/step_sl"
import importlib.util
def _load(n, f):
    s = importlib.util.spec_from_file_location(n, HERE / "code" / f); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
R = _load("slp_br", "step_br_check.py"); S = _load("slp_sl", "step_sl_k23.py"); EE = _load("slp_ee", "step_ee_line.py")
np, pd = R.np, R.pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
font_manager.fontManager.addfont("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc")
plt.rcParams["font.family"] = "WenQuanYi Zen Hei"; plt.rcParams["axes.unicode_minus"] = False
PICKS = {"SL_01": ("首の線の場面: 線の値段が替わった 4 場面", ["X0300", "R2686", "X2603", "X0705"]),
         "SL_02": ("斜めの線の場面: 対象外になった 2 場面と、前は ○ だった 2 場面", ["R0072", "R0096", "X1212", "X5324"])}
NAMES = ["①上の足で引ける", "②止め3回以上", "③キリ番に近い", "④抜け3回未満"]
JT = lambda t: (pd.Timestamp(t) + pd.Timedelta(hours=9)).strftime("%m/%d %H:%M")


def main():
    m = R.minutes(); m = m[m.t < pd.Timestamp("2024-02-01")]; B = {tf: R.bars(m, tf) for tf in ("M5", "M15", "H1", "H4")}
    d = types.SimpleNamespace(end={k: v["end"] for k, v in B.items()})
    X = S.rd("step_sl_k23.csv.gz").set_index("id"); O = S.old(); L = S.entry_lines(); ee = S.rd("step_ee_line.csv.gz").set_index("id")
    import pickle
    recs = pickle.loads((S.W / "trk/recs3.pkl").read_bytes())
    for name, (title, ids) in PICKS.items():
        fig = plt.figure(figsize=(16, 13), dpi=90); gs = fig.add_gridspec(4, 2, width_ratios=[2.6, 1], hspace=.42, wspace=.03, left=.05, right=.99, top=.94, bottom=.03)
        fig.suptitle(f"{title}(点線=前に K23 が数えた線 / 実線=入る根拠の線 / 丸=数えるのを止めた時刻 / 時刻は日本時間の足の終わり)", fontsize=13)
        for row, i in enumerate(ids):
            r = S.M.loc[i]; T = np.datetime64(r["入る時刻_utc"][:16], "ns"); g = L[i]; old = recs[i]; ax = fig.add_subplot(gs[row, 0]); tx = fig.add_subplot(gs[row, 1]); tx.axis("off")
            z = B["M15"]; n = int((z["end"] <= T).sum()); oi = int(np.searchsorted(z["end"], np.datetime64(old["k23_line_t"], "ns"))); ni = int(np.searchsorted(z["end"], np.datetime64(g["lt"], "ns")))
            first = min(oi, ni) - 60
            if g["kind"] == "斜め": first = min(first, int(np.searchsorted(z["end"], np.datetime64(ee.at[i, "時刻1"], "ns"))) - 10)
            first = max(0, first, n - 400); xs = np.arange(n - first)
            o, h, l, c = (z[k][first:n] for k in "ohlc")
            up = c >= o; col = np.where(up, "#15803d", "#dc2626")
            ax.vlines(xs, l, h, colors=col, linewidth=.8); ax.bar(xs, np.maximum(np.abs(c - o), .002), bottom=np.minimum(o, c), color=col, width=.7)
            pos = lambda t: min(max(0, int(np.searchsorted(z["end"], np.datetime64(t, "ns"))) - first), n - first - 1)
            op, ot = float(old["k23_px"]), pos(old["k23_line_t"])
            ax.plot([0, ot], [op, op], ls=":", color="#1d4ed8", lw=2.4); ax.plot(ot, op, "o", mfc="none", mec="#1d4ed8", ms=11, mew=2)
            nt = pos(g["lt"])
            if g["kind"] == "斜め":
                e = ee.loc[i].to_dict(); tf = e["tf"]; a = int(np.searchsorted(d.end[tf], np.datetime64(e["時刻1"], "ns"))); b = int(np.searchsorted(d.end[tf], np.datetime64(e["時刻2"], "ns")))
                p1, p2 = float(e["値段1"]), float(e["値段2"]); xx, yy = [], []
                for x in range(0, nt + 1):
                    k = int(np.searchsorted(d.end[tf], z["end"][first + x], "right")) - 1
                    if k >= a: xx.append(x); yy.append(p1 + (p2 - p1) / (b - a) * (k - a))
                ax.plot(xx, yy, color="#7c3aed", lw=1.8); ax.plot(xx[-1], yy[-1], "s", color="#7c3aed", ms=6)
            else:
                ax.plot([0, nt], [g["px"], g["px"]], color="#b45309", lw=1.6); ax.plot(nt, g["px"], "o", color="#b45309", ms=6)
            ax.axvline(n - first - 1, color="#6b7280", lw=.8, ls="--")
            ticks = list(range(0, n - first, max(1, (n - first) // 6))); ax.set_xticks(ticks); ax.set_xticklabels([JT(z["end"][first + t]) for t in ticks], fontsize=8); ax.tick_params(axis="y", labelsize=8)
            ax.set_xlim(-1, n - first + 2); ax.set_title(f"{i}  {r['向き']}  15分足  入る時刻 {JT(T)}(右の縦の破線)", fontsize=10, loc="left")
            p, q = O.loc[i], X.loc[i]
            y = .99
            def put(s, color="black", size=10.5, x=0):
                tx.text(x, y, s, fontsize=size, color=color, va="top", transform=tx.transAxes)
            put(f"K23  前 {p['K23']}  →  後 {q['K23']}", size=13); y -= .13
            put(f"前の線(点線){op:.3f}  {JT(old['k23_line_t'])} まで", "#1d4ed8"); y -= .10
            if g["kind"] == "斜め": put(f"入る根拠の線(紫の実線)= 斜め  {JT(g['lt'])} まで", "#7c3aed")
            else: put(f"入る根拠の線(茶の実線){g['px']:.3f}  {JT(g['lt'])} まで", "#b45309")
            y -= .13
            put("場面の線の 4 条件"); put("前", x=.52); put("後", x=.72); y -= .095
            for k in range(4):
                put(NAMES[k]); put(p[f"場面の線_条件{k + 1}"], x=.52); put(q[f"場面の線_条件{k + 1}"] or "数えない", x=.72); y -= .09
            put("そろった数"); put(p["場面の線_条件数"] + "/4", x=.52); put(q["場面の線_条件数"] + "/4" if q["場面の線_条件数"] else "―", x=.72); y -= .11
            put("役割が変わった帯: " + ("無し" if not q["役割の帯_条件数"] else f"{q['役割の帯_条件数']}/4・{'近い' if q['役割の帯_近い'] == '○' else '遠いので数えない'}"), size=10)
        path = OUT / f"{name}.png"; assert not path.exists(), path
        fig.savefig(path); plt.close(fig)
        from PIL import Image
        Image.open(path).convert("RGB").quantize(64).save(path, optimize=True)
        print(path, path.stat().st_size)


if __name__ == "__main__": main()
