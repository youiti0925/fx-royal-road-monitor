"""実験。観測専用 / 売買未使用。手順IT3 の絵 IT_03_MA.png(平均線の軸が ○ → × の 4 場面を乱数で。入る時刻までの足だけ。結果は描かない)。python -B step_it3_pics.py"""
import importlib.util, re, sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]; OUT = ROOT / "docs/research/v7_scenes/step_it"
sys.path[:0] = [str(HERE / "code"), str(HERE.parent / "v7_reading/code")]
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
font_manager.fontManager.addfont("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf")
plt.rcParams.update({"font.family": "IPAGothic", "axes.unicode_minus": False, "font.size": 10})
import numpy as np, pandas as pd
import step_db_tri as DB, step_it2 as T2


def candles(ax, o, h, l, c):
    for k in range(len(c)):
        col = "#c33" if c[k] >= o[k] else "#27a"
        ax.plot([k, k], [l[k], h[k]], color=col, lw=.8)
        ax.add_patch(plt.Rectangle((k - .32, min(o[k], c[k])), .64, max(abs(c[k] - o[k]), .001), color=col, lw=0))


def save(fig, name):
    p = OUT / name; assert not p.exists(), f"同じ名前の絵は描き直さない: {p}"
    fig.savefig(p, dpi=80)
    from PIL import Image
    Image.open(p).convert("RGB").quantize(128).save(p, optimize=True)
    assert p.stat().st_size <= 300_000, (p, p.stat().st_size)
    print(p, p.stat().st_size)


def main():
    rd = lambda f: pd.read_csv(HERE / "tables" / f, comment="#", dtype=str, keep_default_na=False)
    R, M = rd("step_it3_cols.csv.gz"), rd("step_dw7_main.csv.gz"); foot = rd("step_fa2_cols.csv.gz").set_index("id")["K14_足"]
    last20 = re.findall(r"(?:BL|R|X)\d{4}", next(l for l in (HERE / "FINAL32.md").read_text().splitlines() if l.startswith("- 最後の 20")))
    assert len(set(last20)) == 20
    q = R[(R.平均線_前 == "○") & (R.平均線_新 == "×")].merge(M[["id", "向き", "入る時刻_utc"]], on="id")
    q = q[~q.id.str.replace("_cf", "").isin(last20)]
    rows = q.iloc[np.random.RandomState(44).choice(len(q), 4, replace=False)].to_dict("records")
    full = []
    for y in (2022, 2023, 2024):
        x = pd.read_csv(ROOT / f"data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz", usecols=["DateTime", "BidOpen", "BidHigh", "BidLow", "BidClose"])
        x.index = pd.to_datetime(x.pop("DateTime"), format="%m/%d/%Y %H:%M:%S.%f"); full.append(x[(x.index >= "2022-02-11") & (x.index < "2024-02-01")])
    full = pd.concat(full).sort_index(); bars = {}
    for tf, mins in (("M5", 5), ("M15", 15)):
        g = full.groupby(full.index.floor(f"{mins}min"))
        k = pd.DataFrame(dict(o=g.BidOpen.first(), h=g.BidHigh.max(), l=g.BidLow.min(), c=g.BidClose.last())); k.index = k.index + pd.Timedelta(minutes=mins); bars[tf] = k
    fig = plt.figure(figsize=(17, 13)); gs = fig.add_gridspec(5, 2, height_ratios=[3, 1.15, .6, 3, 1.15], hspace=.12)
    for k, r in enumerate(rows):
        top = fig.add_subplot(gs[(0 if k < 2 else 3), k % 2]); low = fig.add_subplot(gs[(1 if k < 2 else 4), k % 2], sharex=top)
        tf = foot[r["id"]]; x = bars[tf]; x = x[x.index <= pd.Timestamp(r["入る時刻_utc"])].iloc[-1000:]
        mac = x.c.ewm(span=12, adjust=False).mean() - x.c.ewm(span=26, adjust=False).mean(); sig = mac.ewm(span=9, adjust=False).mean()
        s20, s75, s200 = (x.c.rolling(w).mean() for w in (20, 75, 200)); n = 110
        v = x.iloc[-n:]; candles(top, v.o.values, v.h.values, v.l.values, v.c.values)
        for s, col, name in ((s20, "#e80", "20本平均"), (s75, "#84b", "75本平均"), (s200, "#444", "200本平均")): top.plot(s.values[-n:], color=col, lw=1.7, label=name)
        top.legend(loc="upper left", fontsize=9)
        his = (mac - sig).values[-n:]
        low.bar(range(n), his, color=np.where(his >= 0, "#caa", "#acc"), width=.7); low.plot(mac.values[-n:], color="black", lw=1.2, label="MACD"); low.plot(sig.values[-n:], color="#c33", lw=1, label="シグナル")
        low.axhline(0, color="#999", lw=.6); low.legend(loc="upper left", fontsize=8, ncol=2)
        ticks = np.linspace(0, n - 1, 5).astype(int); low.set_xticks(ticks); low.set_xticklabels([f"{v.index[i]:%m-%d %H:%M}" for i in ticks]); top.tick_params(labelbottom=False)
        up = s20.iat[-1] > s75.iat[-1]
        top.set_title(f"{r['id']} {r['向き']}  {dict(M5='5分足', M15='15分足')[tf]}  平均線の軸 前 ○ → 今 ×\n平均線(20本と75本)は{'上' if up else '下'}向きの並びで、{r['向き']}はその逆。\nなので平均線は味方に数えない", loc="left", fontsize=11)
    fig.suptitle("IT_03  K49 の平均線の軸・K50 の問4: 平均線の並びが入る向きと逆なら ○ にしない。右端は入る時刻まで。時刻は世界時", fontsize=13)
    fig.subplots_adjust(left=.045, right=.99, top=.91, bottom=.04, wspace=.1); OUT.mkdir(parents=True, exist_ok=True); save(fig, "IT_03_MA.png")


if __name__ == "__main__":
    main()
