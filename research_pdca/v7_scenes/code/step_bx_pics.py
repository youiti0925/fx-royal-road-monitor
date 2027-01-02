"""実験。観測専用 / READY通知不可 / 売買未使用。手順BX: 違いの中から6枚。左=4時間足、右=場面の足、下=今の表と作り直しの答え。場面の時刻より後の足は描かない。"""
import importlib.util
from pathlib import Path
import sys
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"; OUT = HERE.parents[1] / "docs/research/v7_scenes/step_bx"


def _load(n, p):
    sp = importlib.util.spec_from_file_location(n, p); mod = importlib.util.module_from_spec(sp); sp.loader.exec_module(mod); return mod


C = _load("v7bxc", HERE / "code/step_bx_check.py")
F = _load("v7bxf", HERE / "code/step_bf_check.py"); F.setup(); plt = F.plt
R, np, pd, read_csv = C.R, C.np, C.pd, C.read_csv
Z = read_csv(TAB / "step_bx_check.csv.gz"); X = read_csv(TAB / "step_bm_items.csv.gz"); O = read_csv(TAB / "step_bx_fix.csv.gz")
M = Z.merge(X.drop(columns=["time_utc", "side", "tf"]), on="id").merge(O, on="id")
last = "X2378 R2556 X5325 X1152 X1705 X5818 R2221 X0336 X1918 X3914 X1223 X3659 X1563 X4349 X2132 X5674 BL0137 BL0125 BL0184 BL0256".split()
M = M.merge(pd.concat([read_csv(TAB / f"step_ba_{p}.csv.gz")[["id", "line_now"]] for p in ("halfyear", "2y_extra")]), on="id")
M = M[~M.id.isin(last)]
rng = np.random.RandomState(20270120)
pick = []
for label, q, n in (("K48 イ: 今○、K01 は逆が多い", (M.K48 == "○") & (M.K48_class == "イ"), 2),
                    ("K48 ウ: 今○、型(K38)は逆向き", (M.K48 == "○") & (M["bx_8_型"] == "合わない") & (M.K48_class != "イ"), 1),
                    ("K13 イ: 今 分からない(崩れた形)", M.K13_class == "イ", 1),
                    ("K09 未確認: 今○、作り直し×", (M.K09 == "○") & (M.bx_K09 == "×") & (M.bx_K09_tolH4 == "×"), 1),
                    ("K49 ウ: 今○、別の線が同じ帯に無いと×", (M.K49 == "○") & (M.bx_K49_L2 == "×"), 1)):
    got = M[q & ~M.id.isin([p[1]["id"] for p in pick])]
    pick += [(label, got.iloc[i].to_dict()) for i in rng.choice(len(got), n, replace=False)]
m = R.minutes(); B = {tf: R.bars(m, tf) for tf in ("M5", "M15", "H4", "D")}; P = {tf: C.pivots(B[tf], C.WING[tf]) for tf in ("H4", "D")}
k47 = [c for c in X.columns if c.startswith("K47_") and c not in ("K47_raw", "K47_reason") and not c.endswith("_reason")]
k49 = [c for c in X.columns if c.startswith("K49_") and c[4:] in ("ダウ", "線", "平均線", "オシレーター", "値動き")]
k50 = [c for c in X.columns if c.startswith("K50_") and c[4] in "12356" and not c.endswith("_reason")]
mark = {"合う": "○", "合わない": "×", "分からない": "?"}
OUT.mkdir(parents=True, exist_ok=True)
for f in OUT.glob("BX_*.png"): f.unlink()


def candles(ax, b, T, bars, sg, px=None, levels=()):
    n = R.n_at(b, T); a = n - bars; o, h, l, c = (b[k][a:n] for k in "ohlc"); t = np.arange(len(c))
    assert b["end"][n - 1] <= T
    col = np.where(c >= o, "#d62728", "#1f77b4"); ax.vlines(t, l, h, color=col, lw=.7); ax.vlines(t, np.minimum(o, c), np.maximum(o, c) + 1e-4, color=col, lw=2.6)
    lo, hi = l.min(), h.max(); pad = (hi - lo) * .06
    for y, text, color in levels:
        if lo - pad <= y <= hi + pad: ax.axhline(y, color=color, lw=1); ax.text(0, y, text, color=color, fontsize=8, va="bottom")
    if px: ax.axhline(px, color="black", lw=1, ls="--"); ax.text(len(c) - 1, px, "場面の線(行の時刻の値)", fontsize=8, ha="right", va="bottom")
    ax.set_ylim(lo - pad, hi + pad); ticks = list(range(0, len(c), max(1, len(c) // 4))); ax.set_xticks(ticks); ax.set_xticklabels([F.jst(b["end"][a + i]) for i in ticks], fontsize=8)


for no, (label, x) in enumerate(pick, 1):
    T = np.datetime64(x["time_utc"], "ns"); sg = 1 if x["side"] == "買い" else -1; line = float(x["line_now"]) if x["line_now"] else None
    lv = []
    for tf, name, color in (("H4", "4時間の山谷", "#7f7f7f"), ("D", "日足の山谷", "#9467bd")):
        b = B[tf]; n = R.n_at(b, T); H, L = P[tf]
        for idx, col in ((H, "h"), (L, "l")):
            lv += [(float(b[col][i]), name, color) for i in idx[(idx >= n - 200) & (idx + C.WING[tf] <= n - 1)]]
    close = B["M5"]["c"][R.n_at(B["M5"], T) - 1]
    lv = sorted(lv, key=lambda v: abs(v[0] - close))[:6]
    fig = plt.figure(figsize=(15, 10.5), dpi=80)
    ax1 = fig.add_axes([.05, .47, .43, .43]); ax2 = fig.add_axes([.54, .47, .43, .43])
    candles(ax1, B["H4"], T, 90, sg, levels=lv); candles(ax2, B[x["tf"]], T, 90, sg, line, lv)
    ax1.set_title("4時間足(灰=4時間の山谷、紫=日足の山谷。近い6本)", fontsize=10, loc="left"); ax2.set_title("15分足" if x["tf"] == "M15" else "5分足", fontsize=10, loc="left")
    fig.suptitle(f"実験・観測専用・入ってよいではない   BX{no} {x['id']} {x['side']} {F.jst(T, '%Y/%m/%d %H:%M')}(日本時間)\n{label}", fontsize=12)
    rows8 = [f"{k:　<6} 今 {x[c]:　<5} 作り直し {mark[x['bx_8_' + k]]}" for k, c in zip(C.EIGHT, k47)]
    fig.text(.05, .40, "8項目(○合う ×合わない)\n" + "\n".join(rows8) + f"\nK48 今 {x['K48']} / 作り直し {x['bx_K48']}", fontsize=10.5, va="top")
    dows = "\n".join(f"{j} {x['bx_dow_' + tf]}" for j, tf in (("日足", "D"), ("4時間", "H4"), ("1時間", "H1"), ("15分", "M15")))
    fig.text(.34, .40, f"K13 今 {x['K13']}\n今の6足(週|日|4H|1H|15|5):\n{x['K13_raw']}\n作り直し\n{dows}\n\nK09 今 {x['K09']} / 作り直し {x['bx_K09']}\n" + "\n".join(x["bx_K09_reached"].split(" / ")), fontsize=10.5, va="top")
    fig.text(.59, .40, f"K49 今 {x['K49']}\n" + "\n".join(f" {c[4:]} {x[c]}" for c in k49) + f"\n作り直し L1 {x['bx_K49_L1']}({x['bx_K49_L1_n']}軸) L2 {x['bx_K49_L2']}({x['bx_K49_L2_n']}軸)", fontsize=10.5, va="top")
    fig.text(.77, .40, f"K50 今 {x['K50']} / 作り直し {x['bx_K50']}\n" + "\n".join(f" 問{c[4]} 今 {x[c]} / {x['bx_q' + c[4]]}" for c in k50) + f"\n\n利確÷危険の幅 {x['bx_rr'] or '出せない'}", fontsize=10.5, va="top")
    name = OUT / f"BX_{no:02d}_{x['id']}.png"; fig.savefig(name, dpi=80); plt.close(fig)
    if name.stat().st_size > 300_000: F.Image.open(name).convert("RGB").quantize(colors=64).save(name, optimize=True)
    print(name.name, name.stat().st_size, label)
