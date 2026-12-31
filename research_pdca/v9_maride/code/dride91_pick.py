"""別ルートの実験。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮の決め方。
dride90 の間引き後の 955 回から dride90_pick に無い 795 回を時刻順に並べ、5 個おき(1・6・11 番目…)に取る。結果は見ない。
  python -B research_pdca/v9_maride/code/dride91_pick.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pandas as pd  # noqa: E402

import dride60_scenes as sc  # noqa: E402


def main():
    d = pd.read_csv(sc.TAB / "dride90_scenes.csv", comment="#", parse_dates=["in_utc"], dtype={"bars_back": "Int64", "bars5m": "Int64"})
    d = d[d.state == "置ける"].sort_values(["in_utc", "side", "name"]).reset_index(drop=True)
    last, keep = {}, []
    for i, r in d.iterrows():
        if r.side not in last or r.in_utc - last[r.side] > 3 * sc.H:
            last[r.side] = r.in_utc
            keep.append(i)
    old = pd.read_csv(sc.TAB / "dride90_pick.csv", comment="#")
    kept = d.loc[keep]
    rest = kept[~kept["name"].isin(old.v_name)]
    assert (len(kept), len(rest)) == (955, 795), (len(kept), len(rest))
    x = rest.iloc[::5].rename(columns={"name": "v_name"}).reset_index(drop=True)
    x.insert(0, "name", [f"X{i + 1:03d}" for i in range(len(x))])
    key = x[["name", "v_name", "side", "break", "tf", "n_box", "fired", "in_utc", "far_edge_R", "d1_with", "h4_with", "h1_with"]]
    for fname, note, data in (("dride91_pick.csv", "# experiment only / not traded / AI-assumed. From the 955 kept in dride90_pick.py, drop dride90_pick, then every 5th (1st, 6th, ...) in entry-time order. No outcome columns.", x),
                              ("dride91_key.csv", "# experiment only. picture file = name (X). Only columns known before entry.", key)):
        with open(sc.TAB / fname, "w", encoding="utf-8") as fh:
            fh.write(note + "\n")
            data.to_csv(fh, index=False)
    print("rest", len(rest), "| picked", len(x), "| side", x.side.value_counts().to_dict())
    print("tf x N", x.groupby(["tf", "n_box"]).size().to_dict(), "| R median", float(x.R_pips.median()), "| far<2", int((x.far_edge_R < 2).sum()), "| overlap with dride90", int(x.v_name.isin(old.v_name).sum()))


if __name__ == "__main__":
    main()
