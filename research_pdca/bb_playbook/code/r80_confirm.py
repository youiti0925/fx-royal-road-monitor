"""ボリンジャー r80 の確かめ(実験)。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない。2023-01-01〜2024-01-31 で 1 回だけ。
  python -B research_pdca/bb_playbook/code/r80_confirm.py"""
import sys
from pathlib import Path
import pandas as pd
ROOT = Path(__file__).resolve().parents[3]; TAB = ROOT / "research_pdca/bb_playbook/tables"
sys.path.insert(0, str(Path(__file__).resolve().parent))
import r80_read as Q  # noqa: E402


def main():
    Q.R.pic_first.require("r80_blind")
    b = pd.read_csv(TAB / "r80_bbcols.csv.gz", parse_dates=["time_utc"])
    d = Q.R.load(); d = d[d.side == "買い"].merge(b[["time_utc", "h1_width_ratio"]], on="time_utc", how="left", validate="m:1")
    a = d[(d.time_utc >= "2022-02-11") & (d.time_utc < "2023-01-01")]
    # 境目は 2022 年の買い・売り全部の 10 等分(買いと売りは同じ値なので、買いだけでも同じ境目)
    cuts = pd.qcut(a.h1_width_ratio, 10, retbins=True, duplicates="drop")[1]
    lo, hi = [(x, y) for x, y in zip(cuts, cuts[1:]) if abs(x - .751) < .002 and abs(y - .871) < .002][0]
    print(f"境目 {lo:.4f}〜{hi:.4f}")
    for n, g in (("2022", a), ("2023-01〜2024-01", d[(d.time_utc >= "2023-01-01") & (d.time_utc < "2024-02-01")])):
        h = g[(g.h1_width_ratio > lo) & (g.h1_width_ratio <= hi)]
        for k, x in (("この組", h), ("買い全部", g)):
            o = Q.one(x, "s20"); print(f"{n} {k}: {o['n']} 回 {o['w']} 勝 {o['l']} 敗 勝率 {o['p']:.1f}% 費用引き {o['net']:+.0f} pips 月 {o['mon']}")


if __name__ == "__main__":
    main()
