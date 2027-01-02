"""実験。観測専用 / 売買未使用。手順IT2 の絵 2 枚(入る時刻までの足だけ。結果は描かない)。python -B step_it2_pics.py
IT_01 = K18 が × → ○ の 4 場面(場面の線と、比べていた割れた線)。IT_02 = K45 が ○ → 分からない の 4 場面(20本・75本の平均線と MACD)。"""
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


def load_items():
    sp = importlib.util.spec_from_file_location("v7it", HERE.parent / "v7_items/code/items.py"); m = importlib.util.module_from_spec(sp); sys.modules["v7it"] = m; sp.loader.exec_module(m); return m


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


def pick(R, M, mask):
    q = R[mask].merge(M[["id", "向き", "組_合わせ", "入る時刻_utc"]], on="id")
    q = q[(q["組_合わせ"] == "主") & (q["形"] == "e2")]
    last20 = re.findall(r"(?:BL|R|X)\d{4}", next(l for l in (HERE / "FINAL32.md").read_text().splitlines() if l.startswith("- 最後の 20")))
    assert len(set(last20)) == 20
    q = q[~q.id.isin(last20)]
    got, months = [], set()
    rng = np.random.RandomState(2)
    for side in ("買い", "売り", "買い", "売り"):
        c = q[(q["向き"] == side) & ~q["入る時刻_utc"].str[:7].isin(months)]
        r = c.iloc[rng.randint(len(c))]; got.append(r); months.add(r["入る時刻_utc"][:7])
    return got


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rd = lambda f: pd.read_csv(HERE / "tables" / f, comment="#", dtype=str, keep_default_na=False)
    R, M, L = rd("step_it2_cols.csv.gz"), rd("step_dw7_main.csv.gz"), T2.line_table()
    I = load_items(); m1, _c, d = DB.A.load(); assert str(m1.t.max()) < "2024-02-01"

    fig, axes = plt.subplots(2, 2, figsize=(17, 11))
    rows = pick(R, M, (R.K18_前 == "×") & (R.K18_新 == "○") & (R.K18_割れた線の本数 != "0"))
    for ax, r in zip(axes.flat, rows):
        x = L.loc[r.id]; tf, up, born, N, a, b = x.tf, bool(x.upper), int(x.born), int(x.N), int(x.a), int(x.b)
        T = np.datetime64(pd.Timestamp(r["入る時刻_utc"]), "ns"); n = d.n_at(tf, T); assert born <= n
        sg = 1 if up else -1; o, h, l, c = (z[:n] for z in d.arr[tf]); px = h if up else l
        _s, lines = I.owner_lines(d, tf, up, born, N)
        mine = next(q for q in lines if (q["a"], q["b"]) == (a, b))
        bad = [q for q in lines if (q["a"], q["b"]) != (a, b) and (q["cross"] or q["dead"]) and abs(q["slope"]) >= abs(mine["slope"]) - 1e-9]
        assert bad, r.id
        z = max(0, min([a] + [q["a"] for q in bad]) - 6)
        candles(ax, o[z:], h[z:], l[z:], c[z:])
        val = lambda q, i: px[q["a"]] + sg * q["slope"] * (i - q["a"])
        for q in bad:
            i = np.arange(q["a"], born)
            k = int(i[np.flatnonzero(sg * (c[q["a"]:born] - val(q, i)) > .001)[0]])
            ax.plot([q["a"] - z, k - z], [val(q, q["a"]), val(q, k)], color="#888", lw=1.4, ls="--")
            ax.plot([k - z, born - 1 - z], [val(q, k), val(q, born - 1)], color="#bbb", lw=.8, ls=":")
            ax.plot(k - z, c[k], "x", color="black", ms=11, mew=2.2)
        ax.plot([a - z, n - 1 - z], [val(mine, a), val(mine, n - 1)], color="#e80", lw=2.4)
        ax.plot([a - z, b - z], [px[a], px[b]], "o", color="#e80", ms=5)
        lo, hi = l[z:].min(), h[z:].max(); ax.set_ylim(lo - .06 * (hi - lo), hi + .06 * (hi - lo))
        ticks = np.linspace(0, n - z - 1, 5).astype(int); ax.set_xticks(ticks); ax.set_xticklabels([str(d.end[tf][z + k])[5:16].replace("T", " ") for k in ticks])
        ax.set_title(f"{r.id} {r['向き']}  {dict(M5='5分足', M15='15分足')[tf]}  前 × → 今 ○\n橙=場面の線(1本あたり {abs(mine['slope']) * 100:.2f}pips)。"
                     f"灰の点線=比べていた、より急な線 {len(bad)}本。\n黒い × = 終値がその線を越えた足(ここで割れた線)", loc="left", fontsize=11)
    fig.suptitle("IT_01  K18(一番急な線か): 割れた線は線にしないので比べない。右端は入る時刻まで(その後の足は描かない)。時刻は世界時", fontsize=13)
    fig.tight_layout(); save(fig, "IT_01_K18_v2.png"); plt.close(fig)

    if "--only1" in sys.argv: return
    full = []
    for y in (2022, 2023, 2024):
        q = pd.read_csv(ROOT / f"data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz", usecols=["DateTime", "BidOpen", "BidHigh", "BidLow", "BidClose"])
        q.index = pd.to_datetime(q.pop("DateTime"), format="%m/%d/%Y %H:%M:%S.%f"); full.append(q[(q.index >= "2022-02-11") & (q.index < "2024-02-01")])
    full = pd.concat(full).sort_index()
    bars = {}
    for tf, mins in (("M5", 5), ("M15", 15)):
        g = full.groupby(full.index.floor(f"{mins}min"))
        k = pd.DataFrame(dict(o=g.BidOpen.first(), h=g.BidHigh.max(), l=g.BidLow.min(), c=g.BidClose.last())); k.index = k.index + pd.Timedelta(minutes=mins); bars[tf] = k
    foot = rd("step_fa2_cols.csv.gz").set_index("id")["K14_足"]
    fig = plt.figure(figsize=(17, 12)); gs = fig.add_gridspec(5, 2, height_ratios=[3, 1.15, .35, 3, 1.15], hspace=.12)
    rows = pick(R, M, (R.K45_前 == "○") & (R.K45_新 == "分からない"))
    for k, r in enumerate(rows):
        top = fig.add_subplot(gs[(0 if k < 2 else 3), k % 2]); low = fig.add_subplot(gs[(1 if k < 2 else 4), k % 2], sharex=top)
        tf = foot[r.id]; x = bars[tf]; x = x[x.index <= pd.Timestamp(r["入る時刻_utc"])].iloc[-1000:]
        mac = x.c.ewm(span=12, adjust=False).mean() - x.c.ewm(span=26, adjust=False).mean(); sig = mac.ewm(span=9, adjust=False).mean()
        s20, s75 = x.c.rolling(20).mean(), x.c.rolling(75).mean(); m = 110
        v = x.iloc[-m:]; candles(top, v.o.values, v.h.values, v.l.values, v.c.values)
        top.plot(s20.values[-m:], color="#e80", lw=1.8, label="20本平均"); top.plot(s75.values[-m:], color="#84b", lw=1.8, label="75本平均"); top.legend(loc="upper left", fontsize=9)
        his = (mac - sig).values[-m:]
        low.bar(range(m), his, color=np.where(his >= 0, "#caa", "#acc"), width=.7); low.plot(mac.values[-m:], color="black", lw=1.2, label="MACD"); low.plot(sig.values[-m:], color="#c33", lw=1, label="シグナル")
        low.axhline(0, color="#999", lw=.6); low.legend(loc="upper left", fontsize=8, ncol=2)
        ticks = np.linspace(0, m - 1, 5).astype(int); low.set_xticks(ticks); low.set_xticklabels([f"{v.index[i]:%m-%d %H:%M}" for i in ticks]); top.tick_params(labelbottom=False)
        up = s20.iat[-1] > s75.iat[-1]
        votes = re.search(r"3点のうち(\d)点", r.K45_理由)[1]
        top.set_title(f"{r.id} {r['向き']}  {dict(M5='5分足', M15='15分足')[tf]}  前 ○ → 今 分からない\n平均線は{'上' if up else '下'}向きのトレンドで{r['向き']}はその逆(平均線は味方に数えない)。MACD は3点のうち{votes}点が味方", loc="left", fontsize=11)
    fig.suptitle("IT_02  K45(指標は味方か): トレンドが入る向きと逆なら、平均線(順張り)は味方に数えない。右端は入る時刻まで。時刻は世界時", fontsize=13)
    fig.subplots_adjust(left=.045, right=.99, top=.92, bottom=.04, wspace=.1); save(fig, "IT_02_K45.png")


if __name__ == "__main__":
    main()
