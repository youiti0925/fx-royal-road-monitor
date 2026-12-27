"""python -B tally.py : bins, pass/fail, shuffles, picture. Rules: ../PREREG.md"""
from pathlib import Path
import sys
sys.dont_write_bytecode = True
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parents[1]
ENTRIES = [("E1", "MM"), ("E2a", "MM"), ("E2", "MM"), ("E3", "MM"), ("E1", "N")]
EN = [f"{e}-{t}" for e, t in ENTRIES]
SIZES = ("small", "tiny")
READS = {"1a": ("with", "against"), "1b": ("with", "against"), "2a": ("with", "against"), "2b": ("with", "against"),
         "3a": ("with", "against"), "3b": ("no", "yes"), "4a": ("with", "against"), "4b": ("with", "against"),
         "5a": ("with", "against"), "5b": ("notfast", "fast"), "6": ("yes", "no"), "7a": ("original", "flipped"),
         "7b": ("1", "3+"), "8": ("no", "yes")}
NAME = {"1a": "Dow one above", "1b": "Dow two above", "2a": "SMA75 slope 12x shape", "2b": "SMA75 slope line TF",
        "3a": "SMA20 vs 75 order", "3b": "SMA tangled (no/yes)", "4a": "MACD hist sign", "4b": "MACD hist change",
        "5a": "approach sign", "5b": "approach speed", "6": "inside range box", "7a": "line role", "7b": "touches",
        "8": "day already above average range"}


def load():
    D = {}
    for z in SIZES:
        d = pd.read_csv(HERE / f"tables/readings_{z}.csv", dtype=str)
        d["pips"] = d.pips.astype(float); d["year"] = d.year.astype(int); d["ent"] = d.entry + "-" + d.tgt
        D[z] = d
    return D


def groups(d):
    return [(y, e, np.flatnonzero((d.year.values == y) & (d.ent.values == e))) for y in (1, 2) for e in EN]


def means(D, lab):
    """diff[size, year, entry, reading] = mean(first) - mean(second); nan if a bin is empty."""
    out = np.full((2, 2, 5, len(READS)), np.nan)
    for si, z in enumerate(SIZES):
        d = D[z]; P = d.pips.values
        for y, e, ix in G[z]:
            L = lab[z][ix]; p = P[ix][:, None]
            for bit in (0,):
                a, b = L == CODE1, L == CODE2
                na, nb = a.sum(0), b.sum(0)
                with np.errstate(invalid="ignore", divide="ignore"):
                    out[si, y - 1, EN.index(e)] = (p * a).sum(0) / na - (p * b).sum(0) / nb
    return out


def passing(diff):
    return np.all(diff > 0, axis=(0, 1)) | np.all(diff < 0, axis=(0, 1))      # [entry, reading]


D = load()
G = {z: groups(D[z]) for z in SIZES}
CODE1 = np.array([1] * len(READS)); CODE2 = np.array([2] * len(READS))
LAB = {z: np.stack([np.where(D[z][r] == a, 1, np.where(D[z][r] == b, 2, 0)) for r, (a, b) in READS.items()], axis=1) for z in SIZES}
diff = means(D, LAB); ok = passing(diff)

# shuffle: rows of labels permuted within size x year; one random key per signal
rng = np.random.default_rng(123); counts = []
prep = {}
for z in SIZES:
    d = D[z]
    base = (d.entry + "|" + d.side + "|" + d.first_low_bar + "|" + d.signal_bar)
    code = pd.factorize(base)[0]
    prep[z] = (code, code.max() + 1)
for it in range(1000):
    sh = {}
    for z in SIZES:
        code, n = prep[z]; key = rng.random(n)[code]
        new = LAB[z].copy()
        for y, e, ix in G[z]:
            new[ix] = LAB[z][ix[np.argsort(key[ix], kind="stable")]]
        sh[z] = new
    counts.append(int(passing(means(D, sh)).sum()))
counts = np.array(counts)

# per-bin table
rows = []
for z in SIZES:
    d = D[z]
    for r in READS:
        for e in EN:
            for y in (1, 2):
                q = d[(d.ent == e) & (d.year == y)]
                order = ["with", "against", "neutral", "no", "yes", "notfast", "fast", "original", "flipped", "1", "2", "3+", "unknown"]
                if r in ("6",): order = ["yes", "no", "unknown"]
                for b in order:
                    p = q.pips[q[r] == b]
                    if not len(p): continue
                    rows.append(dict(reading=r, name=NAME[r], entry=e, size=z, year=y, bin=b, trades=len(p), wins=int((p > 0).sum()),
                                     losses=int((p <= 0).sum()), win_pct=round(100 * (p > 0).mean(), 1), net_pips=round(p.sum(), 1), per_trade=round(p.mean(), 2)))
T = pd.DataFrame(rows); T.to_csv(HERE / "tables/bins.csv", index=False)
lines = []
for r in READS:
    for e in EN:
        lines.append(f"[{r} {NAME[r]} | {e}]")
        for z in SIZES:
            for y in (1, 2):
                q = T[(T.reading == r) & (T.entry == e) & (T["size"] == z) & (T.year == y)]
                lines.append(f"  {z} year{y}: " + " / ".join(f"{x.bin}: {x.trades} trades {x.wins}W {x.losses}L {x.win_pct}% {x.net_pips:+.0f}p ({x.per_trade:+.2f}/trade)" for x in q.itertuples()))
(HERE / "tables/report_lines.txt").write_text("\n".join(lines) + "\n")

# pass / fail list
out = []; combos = []
for ei, e in enumerate(EN):
    for ri, (r, (a, b)) in enumerate(READS.items()):
        v = diff[:, :, ei, ri].ravel()
        na, nb = int((v > 0).sum()), int((v < 0).sum())
        small_n = min(int(((D[z].ent == e) & (D[z].year == y) & (D[z][r] == x)).sum()) for z in SIZES for y in (1, 2) for x in (a, b))
        combos.append(dict(reading=r, name=NAME[r], entry=e, better=a if na >= nb else b, cells_won=max(na, nb), passes=bool(ok[ei, ri]),
                           small_y1=v[0], small_y2=v[1], tiny_y1=v[2], tiny_y2=v[3], smallest_bin=small_n, sum_abs=float(np.nansum(v if na >= nb else -v))))
C = pd.DataFrame(combos).round(2); C.to_csv(HERE / "tables/passfail.csv", index=False)
summary = (f"combinations 70, passes {int(ok.sum())}, shuffled mean {counts.mean():.2f}, 95th percentile {np.percentile(counts, 95):.0f}, "
           f"max {counts.max()}, share of shuffles >= observed {(counts >= ok.sum()).mean():.3f}; cells with an empty bin in any of 4: {int(np.isnan(diff).any(axis=(0, 1)).sum())}")
(HERE / "tables/shuffle.txt").write_text(summary + "\n")
print(summary)
print(C[C.passes].drop(columns="sum_abs").to_string(index=False))
print("3/4:"); print(C[C.cells_won == 3].sort_values("sum_abs", ascending=False).head(10).to_string(index=False))

# picture
fm.fontManager.addfont("/usr/share/fonts/truetype/fonts-japanese-gothic.ttf"); plt.rcParams["font.family"] = "IPAGothic"
plt.rcParams["axes.unicode_minus"] = False
JA = {"1a": "1つ上の足の流れ（ダウ）", "1b": "2つ上の足の流れ（ダウ：小さい版は日足、もっと小さい版は4時間足）", "2a": "75本平均の傾き（12倍の足）", "2b": "75本平均の傾き（線の足）",
      "3a": "20本と75本の平均の上下", "3b": "2本の平均の絡み", "4a": "MACDの棒の向き（プラスかマイナスか）", "4b": "MACDの棒の増減",
      "5a": "1つ目の底・天井まで12本の値動きの向き", "5b": "その値動きの速さ", "6": "もみ合いの箱の中", "7a": "線の役目", "7b": "線に触れた回数", "8": "その日の値幅が普段超え"}
BIN = {"with": "追い風（売買と同じ向き）", "against": "向かい風（逆向き）", "no": "いいえ", "yes": "はい", "notfast": "速くない", "fast": "速い", "original": "元の役目", "flipped": "役目が入れ替わった", "1": "1回", "3+": "3回以上"}
EJA = {"E1-MM": "2つ目の底で入る（利確＝値幅分）", "E1-N": "2つ目の底で入る（利確＝首の線）", "E2a-MM": "首の線を最初に越えた足", "E2-MM": "首の線を抜けて確認", "E3-MM": "抜けて戻って反発"}
show = C[C.passes] if C.passes.any() else C.sort_values(["cells_won", "sum_abs"], ascending=False).head(3)
show = show.head(11)
n = len(show) + 1; nrow = (n + 1) // 2
fig, axes = plt.subplots(nrow, 2, figsize=(24, 4 + 7.6 * nrow), dpi=100, squeeze=False)
H = 4 + 7.6 * nrow
fig.subplots_adjust(left=0.06, right=0.98, top=1 - 3.6 / H, bottom=0.7 / H, hspace=0.45, wspace=0.16)
fig.text(0.5, 1 - 0.25 / H, "観測専用 / READY通知不可 / 売買未使用", ha="center", va="top", fontsize=36, color="#b00000", bbox=dict(fc="#fff0f0", ec="#b00000"))
fig.text(0.5, 1 - 1.15 / H, ("状況で勝ち負けが分かれるか（実験）：決めた条件を通った物" if C.passes.any() else "状況で分かれるか（実験）：合格なし。近い3つ"), ha="center", va="top", fontsize=38)
fig.text(0.5, 1 - 1.9 / H, "棒＝1回あたりの損益（pips、費用こみ）。0より上が得。棒の横の数字＝回数。小さい版＝5分足、もっと小さい版＝1分足。\n1年目＝2022/2〜2023/1、2年目＝2023/2〜2024/1", ha="center", va="top", fontsize=24)
for ax, x in zip(axes.ravel(), show.itertuples()):
    a, b = READS[x.reading]
    for off, v, col in ((-0.2, a, "#2a78d6"), (0.2, b, "#eb6834")):
        vals, ns = [], []
        for z in SIZES:
            for y in (1, 2):
                p = D[z].pips[(D[z].ent == x.entry) & (D[z].year == y) & (D[z][x.reading] == v)]
                vals.append(p.mean() if len(p) else 0); ns.append(len(p))
        bars = ax.bar(np.arange(4) + off, vals, 0.38, color=col, label=BIN[v])
        ax.bar_label(bars, labels=[f"{q:+.1f}\n{k}回" for q, k in zip(vals, ns)], fontsize=19, padding=3)
    ax.axhline(0, color="black", lw=1.5)
    ax.set_xticks(range(4), ["小さい版\n1年目", "小さい版\n2年目", "もっと小さい版\n1年目", "もっと小さい版\n2年目"], fontsize=21)
    ax.tick_params(axis="y", labelsize=19); ax.margins(y=0.5); ax.grid(axis="y", alpha=0.25)
    ax.set_title(f"{JA[x.reading]}\n入り方：{EJA[x.entry]}", fontsize=24)
    ax.legend(fontsize=20, loc="upper left", ncol=2)
for ax in axes.ravel()[len(show):]: ax.axis("off")
ax = axes.ravel()[len(show)]
ax.text(0.02, 0.95, f"調べた組み合わせ：70\n通った数：{int(ok.sum())}\nでたらめに状況を貼り替えても\n平均 {counts.mean():.1f} 通る（1000回）\n\n通った数は、まぐれで出る数より少ない。\nこれは使い回したデータで見つけた\n「仮の考え」で、決まりではない。",
        fontsize=30, va="top", transform=ax.transAxes)
fig.savefig(ROOT / "docs/research/round130/situation_passes.png"); plt.close(fig)
