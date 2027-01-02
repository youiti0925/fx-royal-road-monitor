"""実験・観測専用 / READY通知不可 / 売買未使用。手順FR8 の絵(決め 87 の直し):K43 の深さを測った 2 つの値段(抜けた後の一番先と、入る直前の戻りで返すまでの一番深い所)を描く。今の版が作るのは FR8_K43_04.png(01〜03_v2 は直す前の測り方の絵)。
勝ち負けは読まない。足は入る時刻までに閉じた 5 分足(Bid)だけ。時刻は日本時間。注文の値段の線は描かない。
主の線の場面で、FINAL32 の最後の 20 と FINAL20B の 20 は除き、sha256 の小さい順(R1579 は最初に必ず入れる)。同じ名前の絵があれば止まる。
python3 -B code/step_fr8_cols_pics.py"""
import hashlib, importlib.util, re, sys
from pathlib import Path
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]
s = importlib.util.spec_from_file_location("fr8c", H / "code/step_fr8_cols.py"); S = importlib.util.module_from_spec(s); s.loader.exec_module(S)
np, rd, F, F7, OK, NG = S.np, S.rd, S.F, S.F7, S.OK, S.NG
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
fam = next(f.name for f in fm.fontManager.ttflist if any(k in f.name for k in ("Noto Sans CJK", "Noto Sans JP", "IPAGothic", "IPAexGothic", "WenQuanYi")))
plt.rcParams["font.family"] = fam; plt.rcParams["axes.unicode_minus"] = False
OUT = H.parents[1] / "docs/research/v7_scenes/step_fr8"


def pick():
    X = rd("step_fr8_cols.csv.gz").fillna("").set_index("id"); M = rd("step_dw7_main.csv.gz").set_index("id")
    ex = set(re.findall(r"(?:BL|R|X)\d{4}", next(l for l in (H / "FINAL32.md").read_text().splitlines() if "最後の 20(直し" in l)))
    ex |= set(re.findall(r"(?:BL|R|X)\d{4}", next(l for l in (H / "FINAL20B.md").read_text().splitlines() if l.startswith("- 20 場面"))))
    assert len(ex) == 40, len(ex)
    q = X[(M["組_合わせ"].reindex(X.index) == "主") & (X.形 == "e2") & (X.K43_回数.replace("", "0").astype(int) > 1) & ~X.index.isin(ex)]
    order = lambda ids: sorted(ids, key=lambda i: hashlib.sha256(("fr8pic|" + i).encode()).hexdigest())
    a = order(q.index[(q["K43_1回目の戻り"] == OK) & (q.K43 == NG)]); assert "R1579" in a
    a = ["R1579"] + [i for i in a if i != "R1579"][:3]
    b = order(q.index[(q["K43_1回目の戻り"] == NG) & (q.K43 == OK)])[:4]
    c = order(q.index[(q["K43_1回目の戻り"] == q.K43) & (q.K43_回数 == "2")])
    c = [i for i in c if q.at[i, "K43"] == OK][:2] + [i for i in c if q.at[i, "K43"] == NG][:2]
    return X, [("○ → ×", a), ("× → ○", b), ("替わらない(戻り 2 回)", c)]


def panel(E, X, ax, i, kind):
    p = F7.core(E, i); m = S.measure(E, p, "main"); old = S.measure(E, p, "first"); b = E["J"].b5; O, Hi, Lo, C = (b[k] for k in "ohlc")
    sg, brk, n, runs = p["sg"], p["brk"], p["n"], p["runs"]; x0 = max(0, brk - max(12, (n - brk) // 6)); xs = range(x0, n); N = n - x0
    for j in xs:
        col = "#2e7d32" if C[j] >= O[j] else "#d32f2f"; x = j - x0
        ax.vlines(x, Lo[j], Hi[j], color=col, lw=.8); ax.add_patch(plt.Rectangle((x - .35, min(O[j], C[j])), .7, max(abs(C[j] - O[j]), 1e-4), color=col, lw=0))
    ax.plot([j - x0 for j in xs], [p["line"](j) for j in xs], color="#6a1b9a", lw=1.8)
    lo, hi = min(Lo[x0:n]), max(Hi[x0:n]); h = hi - lo; ax.set_ylim(lo - .14 * h, hi + .80 * h); ax.set_xlim(-1.5, N + .5)
    marks = [((brk, brk), "#3949ab", "抜けの始まりの足", .98), (tuple(runs[0]), "#757575", "1回目の戻り", .90), (tuple(runs[-1]), "#ef6c00", "入る直前の戻り" + (f"({len(runs)}回目)"), .82)]
    for (u, v), col, word, y in marks:
        ax.axvspan(u - x0 - .5, v - x0 + .5, color=col, alpha=.18, lw=0); mid = (u + v) / 2 - x0
        tx = min(max(mid, .14 * N), .86 * N)
        ax.annotate(f"{word} {F.jt(E, u)[6:]}", xy=(mid, hi + .05 * h), xytext=(tx, ax.get_ylim()[0] + y * (ax.get_ylim()[1] - ax.get_ylim()[0])), ha="center", va="top", fontsize=9.5, color=col,
                    arrowprops=dict(arrowstyle="-", color=col, lw=.8), bbox=dict(fc="white", ec=col, lw=.8))
    up = sg > 0
    for j, v, word, above in ((m["peak"], m["peak_px"], "先", up), (m["deep"], m["deep_px"], "深い所", not up)):
        ax.plot([j - x0], [v], "o", ms=9, mfc="none", mec="black", mew=1.8, zorder=5)
        dx = -45 if j - x0 > .88 * N else 45 if j - x0 < .12 * N else 0
        ax.annotate(f"{word} {v:.3f}", (j - x0, v), xytext=(dx, 13 if above else -13), textcoords="offset points", ha="center", va="bottom" if above else "top", fontsize=10,
                    bbox=dict(fc="white", ec="none", alpha=.85, pad=1), zorder=6)
    step = max(1, N // 6); ax.set_xticks(range(0, N, step)); ax.set_xticklabels([F.jt(E, x0 + k) for k in range(0, N, step)], fontsize=8.5); ax.tick_params(axis="y", labelsize=8.5)
    ax.set_title(f"{i}  {'買い' if up else '売り'}  入る {F.jt(E, n - 1)}(日本時間)より前の 5 分足   {kind}", fontsize=11, loc="left")
    x = X.loc[i]; diff = abs(m["peak_px"] - m["deep_px"]) * 100
    t = (f"K43 今の答え {x.K43}(前 {x['K43_1回目の戻り']})\n\n抜けた後の一番先から\n 入る直前の戻りで返すまで\n 丸の 2 つの差 {diff:.1f} pips\n ÷ 普段の値幅 {100 * m['atr']:.1f} pips({m['tf']})\n = {m['depth']} 本分\n\n"
         f"1回目の戻りだけで測ると\n {old['depth']} 本分\n\n戻りの回数 {len(runs)} 回\n 決まり:1〜2 回・0.3〜1.0 本分")
    ax.text(1.03, .98, t, transform=ax.transAxes, va="top", fontsize=10.5)


def main():
    """絵 04:×→○ の主 3 つ(前の戻りの後からの版の絵に無い物)と ○→× 1 つ。"""
    X, _ = pick(); E = F7.env(); OUT.mkdir(parents=True, exist_ok=True); M = rd("step_dw7_main.csv.gz").set_index("id")
    p = OUT / "FR8_K43_04.png"; assert not p.exists(), p
    ex = set(re.findall(r"(?:BL|R|X)\d{4}", next(l for l in (H / "FINAL32.md").read_text().splitlines() if "最後の 20(直し" in l)))
    ex |= set(re.findall(r"(?:BL|R|X)\d{4}", next(l for l in (H / "FINAL20B.md").read_text().splitlines() if l.startswith("- 20 場面"))))
    assert len(ex) == 40
    ex |= set("R1579 X1481 R1513 X0251 X0487 X5719 R1902 X3124 X5973 X5864 X2238 X2267".split())          # 前の絵の場面
    q = X[(M["組_合わせ"].reindex(X.index) == "主") & (X.形 == "e2") & ~X.index.isin(ex)]
    order = lambda ids: sorted(ids, key=lambda i: hashlib.sha256(("fr8pic4|" + i).encode()).hexdigest())
    ids = order(q.index[(q["K43_1回目の戻り"] == NG) & (q.K43 == OK)])[:3] + order(q.index[(q["K43_1回目の戻り"] == OK) & (q.K43 == NG)])[:1]
    kinds = ["× → ○"] * 3 + ["○ → ×"]
    fig, axes = plt.subplots(4, 1, figsize=(15, 18))
    fig.subplots_adjust(left=.05, right=.76, top=.945, bottom=.03, hspace=.3)
    fig.suptitle("FR8_K43_04  実験・観測専用(入ってよいではない)。K43 の戻りの深さ(決め 87 の直し:抜けた後の一番先から測る)。× → ○ 3 つ、○ → × 1 つ\n緑=上げ・赤=下げ。紫=場面の線。右端が入る時(後の足は描かない)", fontsize=13, x=.05, ha="left")
    for ax, i, kind in zip(axes, ids, kinds): panel(E, X, ax, i, kind)
    fig.savefig(p, dpi=80); plt.close(fig)
    from PIL import Image
    if p.stat().st_size > 300_000: Image.open(p).convert("RGB").quantize(128).save(p, optimize=True)
    print(p.name, ids, p.stat().st_size)


if __name__ == "__main__":
    main()
