"""別ルートの実験。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮の決め方。
dride90 の置ける回から、数える組を決まりで選ぶ(結果は見ない)。(a) 同じ向きで前に残した回から 3 時間以内は外す (b) 残りを時刻順に 6 回に 1 回。
  python -B research_pdca/v9_maride/code/dride90_pick.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pandas as pd  # noqa: E402

import dride60_scenes as sc  # noqa: E402


def main():
    d = pd.read_csv(sc.TAB / "dride90_scenes.csv", comment="#", parse_dates=["in_utc"], dtype={"bars_back": "Int64", "bars5m": "Int64"})
    d = d[d.state == "置ける"].sort_values(["in_utc", "side", "name"]).reset_index(drop=True)
    assert len(d) == 1145
    last, keep = {}, []
    for i, r in d.iterrows():
        if r.side not in last or r.in_utc - last[r.side] > 3 * sc.H:
            last[r.side] = r.in_utc
            keep.append(i)
    w = d.loc[keep].iloc[::6].rename(columns={"name": "v_name"}).reset_index(drop=True)
    w.insert(0, "name", [f"W{i + 1:03d}" for i in range(len(w))])
    key = w[["name", "v_name", "side", "break", "tf", "n_box", "fired", "in_utc", "far_edge_R", "d1_with", "h4_with", "h1_with"]]
    for fname, note, data in (("dride90_pick.csv", "# experiment only / not traded / AI-assumed. Picked without outcomes: 置ける in entry-time order, drop same side within 3h of the last kept one, then every 6th (1st, 7th, ...). No outcome columns.", w),
                              ("dride90_key.csv", "# experiment only. picture file = name (W = picked). Only columns known before entry.", key)):
        with open(sc.TAB / fname, "w", encoding="utf-8") as fh:
            fh.write(note + "\n")
            data.to_csv(fh, index=False)
    print("置ける", len(d), "| removed (a)", len(d) - len(keep), "| after (a)", len(keep), "| picked", len(w), "| side", w.side.value_counts().to_dict())
    print("tf x N", w.groupby(["tf", "n_box"]).size().to_dict(), "| R median", float(w.R_pips.median()))


if __name__ == "__main__":
    main()
