"""python -B extra.py : NOT in PREREG, added after results. (1) chance with a time-shift shuffle (keeps runs of neighbouring trades together). (2) picture."""
import contextlib, io, sys
sys.dont_write_bytecode = True
with contextlib.redirect_stdout(io.StringIO()):
    import tally2 as t
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm

for z in t.SIZES:
    for y in (1, 2):
        for e in t.EN:
            assert pd.to_datetime(t.D[z].entry_time_jst.values[t.IX[z, y, e]]).is_monotonic_increasing
rng = np.random.default_rng(123); sims = []
for it in range(1000):
    sh = {z: t.LAB[z].copy() for z in t.SIZES}
    for z, y in t.CELLS:
        u = rng.random()
        for e in t.EN:
            ix = t.IX[z, y, e]; sh[z][ix] = np.roll(t.LAB[z][ix], int(u * len(ix)), axis=0)
    sims.append(t.passing(t.diffs(sh)))
sims = np.array(sims)
out = []
for name, m in [("all", np.ones(len(t.CMP), bool))] + [(f, t.fam == f) for f in "ABCD"]:
    s = sims[:, :, m].sum(axis=(1, 2)); o = int(t.ok[:, m].sum())
    out.append(f"time-shift {name}: passes {o}, shuffled mean {s.mean():.2f}, 95th pct {np.percentile(s, 95):.0f}, share >= observed {(s >= o).mean():.3f}")
(t.HERE / "tables/shift_check.txt").write_text("\n".join(out) + "\n"); print("\n".join(out))

fm.fontManager.addfont("/usr/share/fonts/truetype/fonts-japanese-gothic.ttf"); plt.rcParams["font.family"] = "IPAGothic"
plt.rcParams["axes.unicode_minus"] = False
EJA = {"E1-MM": "2つ目の底で入る", "E2a-MM": "首の線を最初に越えた足で入る", "E2-MM": "首の線を抜けて確認して入る", "E3-MM": "抜けて戻って反発で入る"}
HARD = ("直前に大きく逆向きに動いた", "それ以外")
SHOW = [("A3hard", "E1-MM", "直前3時間", HARD), ("A6hard", "E1-MM", "直前6時間", HARD), ("A24hard", "E1-MM", "直前24時間", HARD),
        ("A3hard", "E2-MM", "直前3時間", HARD), ("Bday", "E1-MM", "その日の値幅の中の位置", ("下の3分の1（売りは上）", "上の3分の1（売りは下）")),
        ("C1:London", "E1-MM", "時間帯", ("15〜21時（ロンドン）", "それ以外の時間")), ("C2:Fri", "E3-MM", "曜日（4回とも得の唯一）", ("金曜", "金曜以外"))]
keys = [c[0] for c in t.CMP]
fig, axes = plt.subplots(4, 2, figsize=(24, 34), dpi=100)
fig.subplots_adjust(left=0.05, right=0.98, top=0.895, bottom=0.025, hspace=0.45, wspace=0.14)
fig.text(0.5, 0.994, "観測専用 / READY通知不可 / 売買未使用", ha="center", va="top", fontsize=36, color="#b00000", bbox=dict(fc="#fff0f0", ec="#b00000"))
fig.text(0.5, 0.970, "入る前の状況で勝ち負けが分かれるか（実験）：通った物の一部", ha="center", va="top", fontsize=38)
fig.text(0.5, 0.950, "棒＝1回あたりの損益（pips、費用こみ）。0より上が得。棒の横の数字＝回数。小さい版＝5分足で入る、もっと小さい版＝1分足で入る。\n1年目＝2022/2〜2023/1、2年目＝2023/2〜2024/1。買いの言い方で書き、売りは上下を逆にした。\n「直前に大きく逆向き」＝買いなら、底の前に大きく下げていた（大きさが1年目の上位3分の1）。", ha="center", va="top", fontsize=25)
for ax, (k, e, title, names) in zip(axes.ravel(), SHOW):
    ri = keys.index(k); ei = t.EN.index(e); assert t.ok[ei, ri]
    for code, off, col, nm in ((1, -0.2, "#2a78d6", names[0]), (2, 0.2, "#eb6834", names[1])):
        vals, ns = [], []
        for z, y in t.CELLS:
            ix = t.IX[z, y, e]; p = t.D[z].pips.values[ix][t.LAB[z][ix, ri] == code]
            vals.append(p.mean()); ns.append(len(p))
        bars = ax.bar(np.arange(4) + off, vals, 0.38, color=col, label=nm)
        ax.bar_label(bars, labels=[f"{v:+.1f}\n{n}回" for v, n in zip(vals, ns)], fontsize=20, padding=3)
    ax.axhline(0, color="black", lw=1.5)
    ax.set_xticks(range(4), ["小さい版\n1年目", "小さい版\n2年目", "もっと小さい版\n1年目", "もっと小さい版\n2年目"], fontsize=21)
    ax.tick_params(axis="y", labelsize=19); ax.margins(y=0.45); ax.grid(axis="y", alpha=0.25)
    ax.set_title(f"{title}\n入り方：{EJA[e]}", fontsize=27)
    lo, hi = ax.get_ylim(); ax.set_ylim(lo, hi + 0.4 * (hi - lo)); ax.legend(fontsize=20, loc="upper left", ncol=2)
ax = axes.ravel()[7]; ax.axis("off")
n = int(t.ok.sum()); base = pd.Series(t.sims.sum(axis=(1, 2))); shift = sims.sum(axis=(1, 2))
ax.text(0.0, 0.97, f"調べた組み合わせ：110\n通った数（4回とも同じ側が上）：{n}\nでたらめに貼り替えた時：平均 {base.mean():.0f}\n時間をずらして貼った時：平均 {shift.mean():.0f}\n4回とも得（プラス）：1つだけ\n（金曜。回数が 1・3・11・9 と少ない）\n\n使い回したデータの「仮の考え」で、\n決まりではない。", fontsize=29, va="top", transform=ax.transAxes)
fig.savefig(t.ROOT / "docs/research/round131/situation2_passes.png"); plt.close(fig)
