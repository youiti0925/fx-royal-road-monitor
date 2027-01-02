"""別ルートの実験。観測専用 / READY通知不可 / 売買未使用。AI の仮の決め方。王道の検証ではない。
dride108 の確かめ(2023-01-01〜2024-01-31、1 回だけ)。決まりは PREREG_dride108.md の「足した決まり」。数字は 2022 年の物のまま。
  python -B research_pdca/v9_maride/code/dride108_confirm.py
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dride108_read as R  # noqa: E402

OUT = Path(__file__).resolve().parents[1] / "tables"


def trades(g, s):
    g = g.sort_values("time_utc"); free = pd.Timestamp("2000-01-01"); T = []
    for t, x in g.groupby("time_utc"):
        if t < free or len(x) > 1:
            continue
        r = x.iloc[0]; res = r[f"{s}_result"]; T.append(r)
        free = t + pd.Timedelta(minutes=(r[f"{s}_min"] if res != "none" else 1440))
    return pd.DataFrame(T)


def say(name, T, s):
    S = 10 if s == "s10" else 20
    if not len(T):
        print(f"  {name}: 0 回"); return
    res = T[f"{s}_result"]; w = int((res == "win").sum()); l = int((res == "loss").sum()); n = int((res == "none").sum())
    pips = 2 * S * w - S * l
    ms = [(int((x[f"{s}_result"] == "win").sum()), int((x[f"{s}_result"] == "loss").sum())) for _, x in T.groupby("month")]
    ok = sum(1 for a, b in ms if a + b and a / (a + b) > 1 / 3)
    print(f"  {name}: {w + l + n} 回 {w} 勝 {l} 敗 届かず {n} 勝ち {100 * w / max(w + l, 1):.1f}% {pips:+.0f} pips(費用 0.5 で {pips - 0.5 * (w + l + n):+.0f}) 33.3% 超の月 {ok}/{len(ms)}")
    for side in ("買い", "売り"):
        x = T[T.side == side]; r2 = x[f"{s}_result"]
        print(f"      {side} {len(x)} 回 {int((r2 == 'win').sum())} 勝 {int((r2 == 'loss').sum())} 敗")


def main():
    for nm in ("dride108_blind", "dride108_reveal", "dride108_tend"):
        R.pic_first.require(nm)
    d = R.load(); c = d[(d.time_utc >= "2023-01-01") & (d.time_utc < "2024-02-01")].copy()
    print(f"確かめる期間 2023-01-01〜2024-01-31。行 {len(c)}(時刻 {c.time_utc.nunique()})")
    print(R.line("全部", c))
    a = c[(c.wall_behind <= 33.4) & (c.a_h4_diff > 38.2)]
    print("A(決まりどおりの 1 組、s10)"); print(R.line("A 行ごと", a)); say("A 1 度に 1 つ", trades(a, "s10"), "s10")
    fl = [c.wall_ahead <= 20.1, c.a_pos3d >= 0.83, c.range30 >= 8.2, ~c.hour_utc.between(16, 20), c.a_d1_diff >= 188.7]
    c["n"] = sum(f.astype(int) for f in fl)
    print("B(5 つの印、s20)")
    for k in range(6):
        g = c[c.n == k]
        if len(g):
            print(R.line(f"印 {k} 個 行ごと", g)); say(f"印 {k} 個 1 度に 1 つ", trades(g, "s20"), "s20")
    b = trades(c[c.n == 5], "s20")
    b[["time_utc", "side", "price_bid", "entry", "s20_result", "s20_min", "s20_best", "s20_worst", "month"]].to_csv(OUT / "dride108_confirm_trades.csv", index=False)
    say("印 4 個以上 1 度に 1 つ", trades(c[c.n >= 4], "s20"), "s20"); say("印 3 個以上 1 度に 1 つ", trades(c[c.n >= 3], "s20"), "s20")
    print("判定は「印 5 個 1 度に 1 つ」だけ:勝ち 37% 以上・費用を引いてプラス・月の 6 割以上で 33.3% 超")


if __name__ == "__main__":
    main()
