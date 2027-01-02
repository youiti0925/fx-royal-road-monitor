"""別ルートの実験。観測専用 / READY通知不可 / 売買未使用。dride108 の足し読み(2022 年だけ。後から決めた組み合わせ。PREREG の結果の後に足した)。
1 列ずつの表で良かった側を 5 つの印にして、印の数ごとに「行ごと」と「1 度に 1 つだけ持つ」の両方を出す。2023 年は開かない。
  python -B research_pdca/v9_maride/code/dride108_read2.py
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dride108_read as R  # noqa: E402


def one_at_a_time(g, s):
    g = g.sort_values("time_utc"); free = pd.Timestamp("2000-01-01"); w = l = n = 0
    for t, x in g.groupby("time_utc"):
        if t < free or len(x) > 1:
            continue
        r = x.iloc[0]; res = r[f"{s}_result"]
        w += res == "win"; l += res == "loss"; n += res == "none"
        free = t + pd.Timedelta(minutes=(r[f"{s}_min"] if res != "none" else 1440))
    S = 10 if s == "s10" else 20
    return f"{w + l + n} 回 {w} 勝 {l} 敗 届かず {n} 勝ち {100 * w / max(w + l, 1):.1f}% {2 * S * w - S * l:+.0f} pips(費用 0.5 で {2 * S * w - S * l - 0.5 * (w + l + n):+.0f})"


def main():
    R.pic_first.require("dride108_blind"); R.pic_first.require("dride108_reveal")
    d = R.load(); r = d[(d.time_utc >= "2022-02-11") & (d.time_utc < "2023-01-01")].copy()
    r["f_ahead"] = r.wall_ahead <= 20.1          # 進む向きの壁(24 時間の高値・安値)まで 20 pips 以内
    r["f_pos"] = r.a_pos3d >= 0.83               # 3 日の幅の、進む向きの端から 17% 以内
    r["f_move"] = r.range30 >= 8.2               # 直前 30 分が静かすぎない
    r["f_hour"] = ~r.hour_utc.between(16, 20)    # NY の午後(UTC 16〜20 時)でない
    r["f_d1"] = r.a_d1_diff >= 188.7             # 日足の平均より、進む向きに 189 pips 以上
    fl = ["f_ahead", "f_pos", "f_move", "f_hour", "f_d1"]
    r["n"] = r[fl].sum(axis=1)
    print("2022 年だけ(読む側)。印は 1 列ずつの表を見た後に決めた(後から)。")
    for k in range(6):
        g = r[r.n == k]
        if len(g) < 200:
            print(f"印 {k} 個: 行 {len(g)}(少ない)"); continue
        print(R.line(f"印 {k} 個", g)); print("     1 度に 1 つ s10:", one_at_a_time(g, "s10")); print("     1 度に 1 つ s20:", one_at_a_time(g, "s20"))
    for k in (3, 4):
        g = r[r.n >= k]; print(R.line(f"印 {k} 個以上", g)); print("     1 度に 1 つ s10:", one_at_a_time(g, "s10")); print("     1 度に 1 つ s20:", one_at_a_time(g, "s20"))
    g = r[(r.wall_behind <= 33.4) & (r.a_h4_diff > 38.2)]
    print(R.line("PREREG の条件に合った 1 組", g)); print("     1 度に 1 つ s10:", one_at_a_time(g, "s10")); print("     1 度に 1 つ s20:", one_at_a_time(g, "s20"))
    print(R.line("全部", r)); print("     1 度に 1 つ s10(買いだけ):", one_at_a_time(r[r.side == "買い"], "s10")); print("     1 度に 1 つ s10(売りだけ):", one_at_a_time(r[r.side == "売り"], "s10"))


if __name__ == "__main__":
    main()
