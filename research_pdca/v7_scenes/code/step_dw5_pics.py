"""実験。観測専用 / READY通知不可 / 売買未使用。手順DW5 の絵: 利確が変わって ○× も変わった行。種 20270117 で K56 が変わる2枚・K57 が変わる2枚。
入る時刻までに閉じた足だけ。勝ち負けは読まない。同じ名前があれば _v2。 python -B code/step_dw5_pics.py"""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"; ROOT = HERE.parents[1]
OUT = ROOT / "docs/research/v7_scenes/step_dw"


def _load(n, p):
    sp = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


gate = _load("dw4pg", ROOT / "scripts/picture_gate.py")
import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
have = {f.name for f in font_manager.fontManager.ttflist}
plt.rcParams["font.family"] = [f for f in ("Noto Sans CJK JP", "IPAGothic", "IPAexGothic", "WenQuanYi Zen Hei") if f in have] or ["sans-serif"]
Y = _load("dw4p_cy", HERE / "code/step_cy_build.py")


def flips(c, px):
    """step_ba_table.crossings と同じ数え方で、向きが変わった足の番号。"""
    s = np.sign(np.round(c - px, 6)); at = np.flatnonzero(s != 0); s = s[at]
    return [int(at[k]) for k in range(1, len(s)) if s[k] != s[k - 1]]


def main():
    X = pd.read_csv(TAB / "step_dw5_cols.csv.gz", comment="#", dtype=str, keep_default_na=False).set_index("id")
    W = pd.read_csv(TAB / "step_dw4_target3.csv.gz", comment="#").set_index("id")
    ch = X["利確が変わった"] == "○"
    a = X[ch & (X.K56_前 != X.K56)]; b = X[ch & (X.K57_前 != X.K57) & (X.K57_前 != "まだ作っていない") & (X.K56_前 == X.K56)]
    rng = np.random.default_rng(20270117)
    pick = [i for z in (a, b) for i in z.index[np.sort(rng.choice(len(z), 2, replace=False))]]
    print("候補 K56が変わる", len(a), "K57だけ", len(b))
    _m1, _c, d = Y.A.load(); OUT.mkdir(parents=True, exist_ok=True)
    for i in pick:
        r, x_ = W.loc[i], X.loc[i]
        sg = 1 if r.向き == "買い" else -1; T = Y.NS(r.入る時刻_utc); E, st, t0, t1, k = r.入る値段, r.損切り, r.利確_今, r.利確_3回, r.一番手前の節目
        fig, axes = plt.subplots(2, 1, figsize=(17, 11))
        for ax, tf, name in zip(axes, ("M15", "M5"), ("15分足", "5分足")):
            end = d.end[tf]; i0 = int(np.searchsorted(end, T - np.timedelta64(24, "h"), "right")); i1 = d.n_at(tf, T)
            assert end[i1 - 1] <= T
            o, h, l, c = (v[i0:i1] for v in d.arr[tf]); x = np.arange(len(c))
            col = np.where(c >= o, "#d9534f", "#2a6fb0")
            ax.vlines(x, l, h, color=col, lw=0.7); ax.bar(x, np.maximum(np.abs(c - o), 0.002), bottom=np.minimum(o, c), color=col, width=0.7)
            end_x = len(c) + 2
            for px, color, ls, lab in ((E, "black", "-", f"入る {E:.3f}"), (st, "purple", "-", f"損切り {st:.3f}"), (k, "#c98a00", "--", f"1円の節目 {k:.0f}"),
                                       (t0, "gray", ":", f"前の利確 {t0:.3f}"), (t1, "green", "-.", f"新しい利確 {t1:.3f}\n{r.種類_3回}")):
                ax.hlines(px, -1, end_x, color=color, ls=ls, lw=2.2 if color == "gray" else 1.4, label=lab)
            if tf == "M5":
                f = flips(c, k)
                for n, j in enumerate(f, 1):
                    ax.plot(j, k, marker="o", ms=11, mfc="none", mec="black", mew=1.5)
                    ax.annotate(str(n), (j, k), xytext=(0, 12 if n % 2 else -20), textcoords="offset points", ha="center", fontsize=12, fontweight="bold")
            ax.plot(len(c) - 1 + 0.8, E, marker=">", color="black", ms=9)
            ticks = x[:: max(len(x) // 8, 1)]; ax.set_xticks(ticks); ax.set_xticklabels([str(end[i0 + j])[5:16].replace("T", " ") for j in ticks], fontsize=9)
            ax.set_xlim(-1, end_x); ax.ticklabel_format(axis="y", useOffset=False, style="plain"); ax.set_title(f"{name}(入る前の24時間。右端が入る時刻。時刻は UTC)", fontsize=11)
            ax.legend(loc="upper left", bbox_to_anchor=(1.005, 1), fontsize=10)
        head = gate.headline(sg, E, st, t1); ok = gate.check(sg, E, st, t1)[0]
        fig.suptitle(f"{i} {r.向き}  K56(2倍) {x_.K56_前}→{x_.K56}  K57(利確の壁) {x_.K57_前}→{x_.K57}  リスク位置 {x_['K47_損切りの位置_前']}→{x_['K47_損切りの位置']}\n新しい利確で: {head}",
                     fontsize=14, color="black" if ok else "red")
        fig.tight_layout(rect=(0, 0, 1, 0.94))
        p = OUT / f"DW5_{i}.png"; v = 2
        while p.exists(): p = OUT / f"DW5_{i}_v{v}.png"; v += 1
        fig.savefig(p, dpi=90); plt.close(fig); print(p, int(r.越えた回数_24h), t0, t1)


if __name__ == "__main__":
    main()
