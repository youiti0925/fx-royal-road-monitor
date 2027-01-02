"""ボリンジャー第 80 回(実験)。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。
条件(h1_width_ratio が 0.751 超 0.871 以下・買い・2022 年)の時刻の、入る前だけの絵 24 枚。T より後の足は読んだ後すぐ切り、描かない。
勝ち負けの列は読まない。損切り 20 / 利確 40 pips は AI の仮の決め方。
  python3 -B research_pdca/bb_playbook/code/r80_pics.py [枚数(先の確かめ用。既定 24)]"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
import picture_gate                                                          # noqa: E402
import matplotlib                                                            # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt                                              # noqa: E402
from matplotlib import font_manager                                          # noqa: E402
import numpy as np                                                           # noqa: E402
import pandas as pd                                                          # noqa: E402

TAB = ROOT / "research_pdca/bb_playbook/tables"
DOC = ROOT / "docs/research/bb_playbook/r80"
START, END = pd.Timestamp("2022-02-11"), pd.Timestamp("2023-01-01")
JP = "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"


def pick():
    d = pd.read_csv(TAB / "r80_bbcols.csv.gz", usecols=["time_utc", "h1_width_ratio"], parse_dates=["time_utc"])
    d = d[(d.time_utc >= START) & (d.time_utc < END) & (d.h1_width_ratio > 0.751) & (d.h1_width_ratio <= 0.871)].sort_values("time_utc")
    kept, last = [], None
    for r in d.itertuples(index=False):
        if last is None or r.time_utc - last >= pd.Timedelta(hours=24):
            kept.append((r.time_utc, r.h1_width_ratio))
            last = r.time_utc
    idx = sorted(np.random.RandomState(80).choice(len(kept), 24, replace=False))
    print("candidates after 24h spacing", len(kept))
    return [kept[i] for i in idx]


def bars():
    d = pd.read_csv(ROOT / "data/ohlc/fxcm_m1/USDJPY_m1_2022.csv.gz")
    d["DateTime"] = pd.to_datetime(d.DateTime, format="%m/%d/%Y %H:%M:%S.%f")
    return d.drop_duplicates("DateTime").sort_values("DateTime").set_index("DateTime")


def frame(m1, T, minutes):
    w = m1[m1.index < T]
    f = w.resample(f"{minutes}min").agg({"BidOpen": "first", "BidHigh": "max", "BidLow": "min", "BidClose": "last"}).dropna()
    f = f[f.index + pd.Timedelta(minutes=minutes) <= T].copy()
    f.columns = ["o", "h", "l", "c"]
    mean, sd = f.c.rolling(20).mean(), f.c.rolling(20).std(ddof=0)
    f["mid"], f["up"], f["dn"] = mean, mean + 2 * sd, mean - 2 * sd
    return f.iloc[-120:]


def draw(ax, f, title, entry):
    x = np.arange(len(f))
    col = np.where(f.c >= f.o, "#d03030", "#2060c0")
    ax.vlines(x, f.l, f.h, color=col, lw=.8)
    ax.bar(x, np.maximum(np.abs(f.c - f.o), .002), bottom=np.minimum(f.o, f.c), color=col, width=.65)
    ax.plot(x, f.up, color="#888888", lw=.9)
    ax.plot(x, f.dn, color="#888888", lw=.9)
    ax.plot(x, f.mid, color="#e08000", lw=.9)
    for y, c, n in ((entry, "black", picture_gate.entry_label(1, entry, entry - .20, entry + .40)),
                    (entry - .20, "red", "損切り 20 pips"), (entry + .40, "green", "利確 40 pips")):
        ax.hlines(y, -1, len(f), color=c, lw=1, ls="--")
        ax.text(len(f) + 1, y, f"{n} {y:.3f}", color=c, va="center", fontsize=9)
    ax.set_xlim(-1, len(f) + 20)
    ax.set_title(title, fontsize=10, loc="left")
    ticks = list(range(0, len(f), 20))
    jst = f.index + pd.Timedelta(hours=9)
    ax.set_xticks(ticks, [jst[i].strftime("%m/%d %H:%M") for i in ticks], fontsize=8)
    ax.grid(alpha=.25)


def main():
    font_manager.fontManager.addfont(JP)
    plt.rcParams["font.family"] = font_manager.FontProperties(fname=JP).get_name()
    m1 = bars()
    picks = pick()
    DOC.mkdir(parents=True, exist_ok=True)
    rows = []
    for n, (T, ratio) in enumerate(picks, 1):
        last = m1.iloc[m1.index.searchsorted(T) - 1]
        entry = round(float(last.BidClose + (last.AskClose - last.BidClose)), 5)
        rows.append(dict(name=f"U{n:02d}", time_utc=T, entry_price=entry, h1_width_ratio=ratio))
    pd.DataFrame(rows).to_csv(TAB / "r80_pick.csv", index=False)
    for r in rows[:int(sys.argv[1]) if len(sys.argv) > 1 else 24]:
        T, e = r["time_utc"], r["entry_price"]
        fig, (a, b) = plt.subplots(2, 1, figsize=(13, 9), dpi=90)
        jst = (T + pd.Timedelta(hours=9)).strftime("%Y-%m-%d %H:%M")
        fig.suptitle(f"{r['name']}  買い  日本時間 {jst}  1時間足のバンドの幅の比 {r['h1_width_ratio']:.3f}\n"
                     + picture_gate.headline(1, e, e - .20, e + .40), fontsize=12)
        for ax, m, t in ((a, 60, "1時間足 120 本 + バンド(20本・2σ)"), (b, 5, "5分足 120 本 + バンド(20本・2σ)")):
            f = frame(m1, T, m)
            assert f.index[-1] + pd.Timedelta(minutes=m) <= T
            draw(ax, f, t + "  ※足は Bid、入る値段は Ask", e)
        fig.tight_layout()
        p = DOC / f"{r['name']}.png"
        fig.savefig(p)
        plt.close(fig)
        assert p.stat().st_size <= 300_000, (p, p.stat().st_size)
        print(r["name"], p.stat().st_size)


if __name__ == "__main__":
    main()
