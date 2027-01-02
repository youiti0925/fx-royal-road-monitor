"""別ルートの実験。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮の決め方。
dride90 の間引き後の 955 回から dride90_pick・dride91_pick を除き、exc_pips<6 かつ R_pips<25 を時刻順に。160 個より多ければ 1 つおき。結果は見ない。
  python -B research_pdca/v9_maride/code/dride92_pick.py"""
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
    used = set()
    for f in ("dride90_pick.csv", "dride91_pick.csv"):
        used |= set(pd.read_csv(sc.TAB / f, comment="#").v_name)
    kept = d.loc[keep]
    rest = kept[~kept["name"].isin(used)]
    assert (len(kept), len(used), len(rest)) == (955, 319, 636), (len(kept), len(used), len(rest))
    fit = rest[(rest.exc_pips < 6) & (rest.R_pips < 25)]
    y = fit.iloc[::2] if len(fit) > 160 else fit
    y = y.rename(columns={"name": "v_name"}).reset_index(drop=True)
    y.insert(0, "name", [f"Y{i + 1:03d}" for i in range(len(y))])
    with open(sc.TAB / "dride92_pick.csv", "w", encoding="utf-8") as fh:
        fh.write("# experiment only / not traded / AI-assumed. 955 kept minus dride90/91 picks, exc_pips<6 and R_pips<25, entry-time order, every 2nd if more than 160. No outcome columns.\n")
        y.to_csv(fh, index=False)
    print("rest", len(rest), "| fit", len(fit), "| picked", len(y), "| side", y.side.value_counts().to_dict())
    print("tf x N", y.groupby(["tf", "n_box"]).size().to_dict(), "| R median", float(y.R_pips.median()), "| R<5", int((y.R_pips < 5).sum()), "| far<2", int((y.far_edge_R < 2).sum()), "| overlap", int(y.v_name.isin(used).sum()))


if __name__ == "__main__":
    main()
