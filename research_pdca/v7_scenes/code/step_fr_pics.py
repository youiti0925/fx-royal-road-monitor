"""実験・観測専用。手順FR の絵(K57 が × → ○ の 3 場面と × のまま 1 場面)。足は入る時刻までに閉じた1時間足。勝ち負けは描かない。
python3 -B code/step_fr_pics.py"""
import importlib.util, sys
from pathlib import Path
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]; ROOT = H.parents[1]; OUT = ROOT / "docs/research/v7_scenes/step_fr/FR_K57_03.png"
sys.path.insert(0, str(ROOT / "scripts"))
import picture_gate as PG  # noqa: E402
def L(n, f):
    s = importlib.util.spec_from_file_location(n, H / "code" / f); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
F = L("frp_f", "step_fr_cols.py"); P = L("frp_p", "step_fa_pics.py")
np, rd, plt, jst = F.np, F.rd, P.plt, P.jst

X = rd("step_fr_cols.csv.gz"); M = rd("step_dw7_main.csv.gz").set_index("id"); d = F.CY.A.load()[2]
m = X[(X.組 == "主") & (X.形 == "e2")]; f = m[(m.K57_前 != "○") & (m.K57_main == "○")]
pick = lambda q: q.iloc[0].id
ids = ["R1279", "R0208", pick(f[f.K57_近い線の種類 == "日足の山谷"]), pick(m[(m.K57_main == "×") & (m.id != "R0208")])]
fig, axes = plt.subplots(4, 1, figsize=(13, 17))
for ax, i in zip(axes, ids):
    r = X[X.id == i].iloc[0]; T = np.datetime64(r.入る時刻_utc[:16], "ns"); sg = 1 if r.向き == "買い" else -1
    E, S, tp = float(r.入る値段), float(M.at[i, "損切り"]), float(r.利確)
    n = d.n_at("H1", T); a = n - 72; o, h, l, c = (v[a:n] for v in d.arr["H1"]); e = d.end["H1"][a:n]
    for k in range(len(c)):
        col = "#d62728" if c[k] >= o[k] else "#1f77b4"
        ax.vlines(k, l[k], h[k], color=col, lw=.8); ax.add_patch(plt.Rectangle((k - .35, min(o[k], c[k])), .7, max(abs(c[k] - o[k]), .004), color=col))
    w = len(c)
    ax.axhspan(tp - .03, tp + .03, color="#ffbf00", alpha=.25, label="利確の前後3pips")
    for v, col, ls, word in ((E, "black", "-", f"{PG.entry_label(sg, E, S, tp)} {E:.3f}"), (S, "#9467bd", "--", f"損切り {S:.3f}"), (tp, "#2ca02c", "-", f"利確 {tp:.3f}")):
        ax.axhline(v, color=col, ls=ls, lw=1.3, label=word)
    if r.K57_近い線の値段: ax.axhline(float(r.K57_近い線の値段), color="#ff7f0e", lw=2, ls=":", label=f"{r.K57_近い線の種類} {float(r.K57_近い線の値段):.3f}(差 {r.K57_差pips}pips)")
    ax.plot([w], [E], marker="^" if sg > 0 else "v", color="black", ms=9)
    step = 12; ax.set_xticks(range(0, w, step)); ax.set_xticklabels([jst(e[k])[5:] for k in range(0, w, step)], fontsize=8); ax.set_xlim(-1, w + 2)
    note = f" / 近い線: {r.K57_近い線の抜け}・{r.K57_線の側}" if r.K57_近い線の値段 else " / 帯の中に数える線が無い(日足・週足の山谷、抜かれていない4時間足の山谷、1円の節目)"
    ax.set_title(f"{i} {r.向き} {jst(T)}  K57 前={r.K57_前} → {r.K57_main}{note}\n{PG.headline(sg, E, S, tp)}  利確の壁: {r.利確の種類}", loc="left", fontsize=10)
    ax.legend(loc="upper left", bbox_to_anchor=(1.005, 1), fontsize=9, frameon=False)
fig.suptitle("K57 の見直し。1時間足の直近72本(入る時刻までに閉じた足だけ)。日本時間。勝ち負けは描いていない", fontsize=12, x=.01, ha="left")
fig.tight_layout(rect=(0, 0, 1, .98)); OUT.parent.mkdir(parents=True, exist_ok=True); fig.savefig(OUT, dpi=80); print(ids, OUT.stat().st_size)
