"""python -B chart.py : docs/research/broad_outcome/score_bands.png from tables/score_bands.csv (実験)."""
import sys, textwrap
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import conditions_gate                                   # noqa: E402
BANNER = conditions_gate.require(HERE)
import pandas as pd                                      # noqa: E402
import matplotlib; matplotlib.use("Agg")                 # noqa: E402,E702
import matplotlib.pyplot as plt                          # noqa: E402
from matplotlib import font_manager as fm                # noqa: E402
fm.fontManager.addfont("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf")
plt.rcParams.update({"font.family": "IPAGothic", "axes.unicode_minus": False})

d = pd.read_csv(HERE / "tables/score_bands.csv", comment="#", dtype={"year": str})
d = d[d.exit == "X3"]
fig, ax = plt.subplots(2, 2, figsize=(16, 13.5))
fig.subplots_adjust(left=.07, right=.98, top=.825, bottom=.14, hspace=.5, wspace=.2)
fig.suptitle("【実験】○の数が多いと勝てるのか(ドル円 2022年2月〜2024年1月)", fontsize=28, y=.975)
fig.text(.5, .925, "王道の検証ではありません。同じ2年を何十回も使った数字です。出方:半分を利確①、残りは入った値段に損切りを上げて利確②", ha="center", fontsize=15, color="#a00000")
cols = {"all": "#555555", "1": "#7fb2e5", "2": "#1f5f99"}
names = {"all": "2年全部", "1": "1年目", "2": "2年目"}
for row, (size, label) in enumerate((("BIG", "大きい波"), ("SMALL", "小さい波"))):
    q = d[d["size"] == size]
    bands = q[["band", "score_from", "score_to"]].drop_duplicates().sort_values("band")
    ticks = [f"○{a}〜{b}個" if a != b else f"○{a}個" for a, b in zip(bands.score_from, bands.score_to)]
    for col, key, title, unit in ((0, "win_rate", "勝率(%)", "%"), (1, "net_pips", "合計の損益(pips、1pip=100円)", "")):
        a = ax[row, col]
        for k, y in enumerate(("all", "1", "2")):
            g = q[q.year == y].set_index("band").loc[bands.band]
            xs = [i + (k - 1) * .27 for i in range(len(g))]
            a.bar(xs, g[key], width=.26, color=cols[y], label=names[y])
            for x, v, n in zip(xs, g[key], g.trades):
                if key == "win_rate":
                    be = float(g.breakeven.iloc[xs.index(x)])
                    a.text(x, max(v, be) + 1.6 if be - v < 6 else v + 1, f"{v:.0f}", ha="center", va="bottom", fontsize=12)
                else:
                    a.annotate(f"{v:+.0f}", (x, v), xytext=(0, 3 if v >= 0 else -3), textcoords="offset points", ha="center", va="bottom" if v >= 0 else "top", fontsize=11)
            if key == "win_rate":
                a.plot(xs, g.breakeven, "_", color="#d00000", ms=17, mew=3, label="損しないために必要な勝率" if y == "all" else None)
        if key == "win_rate":
            a.set_ylim(0, 85); a.axhline(70, color="#008000", ls="--", lw=1.5); a.text(len(bands) - .55, 71, "目標70%", color="#008000", fontsize=13, ha="right")
        else:
            a.axhline(0, color="black", lw=1); lo, hi = a.get_ylim(); a.set_ylim(lo - .12 * (hi - lo), hi + .12 * (hi - lo))
        n = q[q.year == "all"].set_index("band").loc[bands.band].trades
        a.set_xticks(range(len(bands)))
        a.set_xticklabels([f"{t}\n({int(v)}回)" for t, v in zip(ticks, n)], fontsize=13)
        a.set_title(f"{label}:{title}", fontsize=18)
        a.spines[["top", "right"]].set_visible(False)
h, l = ax[0, 0].get_legend_handles_labels()
fig.legend(h, l, loc="upper center", bbox_to_anchor=(.5, .905), ncol=4, fontsize=15, frameon=False)
fig.text(.5, .065, "○＝資料の良い側に当てはまった条件の数(32項目を数えた)。回数は2年全部の場面の数。", ha="center", fontsize=14)
fig.text(.5, .012, "\n".join(textwrap.wrap(BANNER, 85)) + "\n資料の門(study_gate)は通っていません。観測専用 / READY通知不可 / 売買未使用", ha="center", va="bottom", fontsize=13, color="#333333")
out = ROOT / "docs/research/broad_outcome"; out.mkdir(parents=True, exist_ok=True)
fig.savefig(out / "score_bands.png", dpi=100)
