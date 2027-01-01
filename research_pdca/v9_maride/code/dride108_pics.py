"""別ルートの実験。観測専用 / READY通知不可 / 売買未使用。AI の仮の決め方。王道の検証ではない。
alldata_5m の 2022-02-11〜2022-12-31 から、選ばずに(RandomState(108) でかき混ぜ、24 時間以上離して)24 時刻を取り、
時刻 T より前の足だけの絵を描く。T より後は 1 本も描かない。勝ち負けの列は読まない。線の判定は scripts/picture_gate。
  python -B research_pdca/v9_maride/code/dride108_pics.py pick
  python -B research_pdca/v9_maride/code/dride108_pics.py pics 1 6"""
import io
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import dride105k_pics as k  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
from PIL import Image  # noqa: E402

g, sc, H, M, p93 = k.g, k.sc, k.g.H, k.g.M, k.g.p93
sys.path.insert(0, str(sc.ROOT / "scripts"))
import picture_gate  # noqa: E402

NAME = "dride108_pick.csv"
DOC = sc.ROOT / "docs/research/v9_maride/dride108"
USE = ["time_utc", "side", "price_bid", "entry", "cut24", "move24h", "range24h", "to_high24", "to_low24", "event_min", "event_kind"]  # 結果の列は読まない


def table():
    t = pd.read_csv(sc.TAB / "alldata_5m.csv.gz", usecols=USE, parse_dates=["time_utc"])
    return t[t.side == "買い"].sort_values("time_utc").reset_index(drop=True)


def pick():
    t = table()
    ok = (t.time_utc >= "2022-02-11") & (t.time_utc < "2023-01-01") & (t.cut24 == 0) & t[["move24h", "range24h", "to_high24", "to_low24"]].notna().all(axis=1) & ((t.entry - t.price_bid) * 100 <= 5 + 1e-6)
    t = t[ok].reset_index(drop=True)
    got = []
    for i in np.random.RandomState(108).permutation(len(t)):
        v = t.time_utc.iat[i]
        if all(abs(v - t.time_utc.iat[j]) >= 24 * H for j in got):
            got.append(i)
        if len(got) == 24:
            break
    p = t.iloc[sorted(got)][["time_utc", "price_bid", "entry"]].rename(columns={"entry": "ask"})
    p.insert(0, "name", [f"N{i + 1:03d}" for i in range(len(p))])
    p.to_csv(sc.TAB / NAME, index=False)
    print("pool", len(t), "picked", len(p), p.time_utc.iat[0], "to", p.time_utc.iat[-1], "min gap h", round(p.time_utc.diff().min().total_seconds() / 3600, 1))


def draw(name, T, bid, ask, ev, kind, one):
    past = one[one.index < T]
    h1 = past[past.index >= T - 40 * 24 * H].resample("60min").agg(sc.AGG).dropna()
    h1 = h1[h1.index + H <= T].iloc[-96:]
    f5 = past[past.index >= T - 4 * H].resample("5min").agg(sc.AGG).dropna()
    f1 = past[past.index >= T - 60 * M]
    day = past[past.index >= T - 24 * H]
    hi24, lo24 = float(day.High.max()), float(day.Low.min())
    buy = (1, ask, round(ask - .10, 3), round(ask + .20, 3))
    sell = (-1, bid, round(bid + .10, 3), round(bid - .20, 3))
    red, blue, gray = "#d62020", "#1f5fbf", "#6a3fb5"
    trade = [(ask, red, "-", 1.2, f"買い 入る(Ask){ask:.3f}"), (buy[2], red, (0, (5, 3)), 1.3, f"買い 損切り {buy[2]:.3f}"), (buy[3], red, (0, (1, 3)), 1.6, f"買い 利確 {buy[3]:.3f}"),
             (bid, blue, "-", 1.2, f"売り 入る(Bid){bid:.3f}"), (sell[2], blue, (0, (5, 3)), 1.3, f"売り 損切り {sell[2]:.3f}"), (sell[3], blue, (0, (1, 3)), 1.6, f"売り 利確 {sell[3]:.3f}")]
    ext = [(hi24, gray, "--", 1.1, f"24時間の高値 {hi24:.3f}"), (lo24, gray, "--", 1.1, f"24時間の安値 {lo24:.3f}")]
    fig, axes = plt.subplots(3, 1, figsize=(15, 15), dpi=90)
    fig.subplots_adjust(left=.03, right=.80, top=.885, bottom=.035, hspace=.2)
    p93.candles(axes[0], h1, None, bid, bid, 12, "%m/%d %H:%M")
    p93.candles(axes[1], f5, None, bid, bid, 6, "%H:%M")
    p93.candles(axes[2], f1, None, bid, bid, 10, "%H:%M")
    for i, ax in enumerate(axes):
        lines = trade + (ext if i == 0 else [])
        y0, y1 = ax.get_ylim()
        y0, y1 = min([y0] + [v[0] for v in lines]), max([y1] + [v[0] for v in lines])
        y0, y1 = y0 - (y1 - y0) * .04, y1 + (y1 - y0) * .04
        ax.set_ylim(y0, y1)
        show = sorted(lines, key=lambda v: v[0])
        pos = []
        for v in show:
            pos.append(max((v[0] - y0) / (y1 - y0), (pos[-1] if pos else -1) + .065))
        top = .98
        for n in range(len(pos) - 1, -1, -1):
            pos[n] = min(pos[n], top)
            top = pos[n] - .065
        for (val, color, ls, lw, text), y in zip(show, pos):
            ax.axhline(val, color=color, ls=ls, lw=lw, zorder=2)
            ax.text(1.058, y, text, color=color, fontsize=10, va="center", transform=ax.transAxes)
    for ax, title in zip(axes, (f"1時間足 前{len(h1)}本(T より前に閉じた足まで)", "5分足 前4時間(右端が T)", "1分足 前60分(右端が T)")):
        ax.set_title(title + "  日本時間・Bid", fontsize=11, loc="left")
    J = T + 9 * H
    nxt = "次の発表:表に無い" if pd.isna(ev) else f"次の発表まで {int(ev)} 分({kind})"
    fig.text(.03, .98, f"{name}   T = {J:%Y-%m-%d %H:%M}(日本時間・{'月火水木金土日'[J.weekday()]})   {nxt}", fontsize=14)
    fig.text(.03, .962, "T より前の足だけ(この後の値段は描いていない)。売りの損切り・利確は Ask で判定する。", fontsize=11, color="#a00000")
    fig.text(.03, .944, "買い(赤):" + picture_gate.headline(*buy), fontsize=11.5, color=red)
    fig.text(.03, .926, "売り(青):" + picture_gate.headline(*sell), fontsize=11.5, color=blue)
    buf = io.BytesIO()
    fig.canvas.draw()
    rend = fig.canvas.get_renderer()
    over = [t.get_text() for t in list(fig.texts) + [t for ax in axes for t in ax.texts] if t.get_window_extent(rend).x1 > fig.bbox.x1 - 2]
    assert not over, f"字が右にはみ出る: {name} {over}"
    fig.savefig(buf)
    plt.close(fig)
    for n in (256, 128, 64, 32):
        buf.seek(0)
        small = io.BytesIO()
        Image.open(buf).convert("RGB").quantize(n).save(small, format="PNG", optimize=True)
        if len(small.getvalue()) <= 300_000:
            break
    assert len(small.getvalue()) <= 300_000
    return small.getvalue(), hi24, lo24


def pictures(first, last):
    _m1, one, _hours = g.s104.b.data()
    assert one.index.max() < sc.END
    p = pd.read_csv(sc.TAB / NAME, parse_dates=["time_utc"])
    t = table().set_index("time_utc")
    DOC.mkdir(parents=True, exist_ok=True)
    same = 0
    rows = p.iloc[first - 1:last]
    for r in rows.itertuples():
        x = t.loc[r.time_utc]
        png, hi24, lo24 = draw(r.name, r.time_utc, r.price_bid, r.ask, x.event_min, x.event_kind, one)
        assert abs((hi24 - r.price_bid) * 100 - x.to_high24) < .11 and abs((r.price_bid - lo24) * 100 - x.to_low24) < .11
        same += png == draw(r.name, r.time_utc, r.price_bid, r.ask, x.event_min, x.event_kind, one[one.index < r.time_utc])[0]  # 後の足を消して作り直す
        (DOC / f"{r.name}.png").write_bytes(png)
    files = list(DOC.glob("N*.png"))
    print("cut test same", same, "/", len(rows), "| pictures", len(files), "max KB", max(f.stat().st_size for f in files) // 1000)


if __name__ == "__main__":
    if sys.argv[1] == "pick":
        pick()
    else:
        pictures(int(sys.argv[2]), int(sys.argv[3]))
