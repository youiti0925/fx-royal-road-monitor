"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮の決め方。
dride62b_scenes.csv の state=入る の全部の結果の表を書く。画面には行数だけを出す。絵の答えが書かれるまで表は開かない。
  python -B research_pdca/v9_maride/code/dride62c_result.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pandas as pd  # noqa: E402

import dride60_scenes as sc  # noqa: E402
import dride62b_table as tb  # noqa: E402

NOTE = """# experiment only / not traded / AI-assumed. RESULTS: do not open before the pictures are judged. No totals.
# Rows = all state=入る rows of dride62b_scenes.csv. Same rules as dride60_result.csv (dride60_scenes.outcome):
# from the 1m bar starting at in_utc_new: BUY on Bid, SELL on Ask; stop (stop_new) first then target (dride60 target), fill at level; else after 10 days the last close (life_end), or data_end if the data stops first. no_target: target not beyond the entry price.
# pips: trade-direction (exit price - in_price_new). minutes: end of exit bar - in_utc_new. mfe_over_R: furthest favourable move from in_price_new before the exit / R (the stop bar not counted; a target exit counts up to the target). Rows at or after 2024-02-01 are dropped on read."""


def main():
    d = pd.read_csv(sc.TAB / "dride62b_scenes.csv", comment="#", parse_dates=["signal_utc", "in_utc_new"])
    d = d[d.state == "入る"].sort_values(["in_utc_new", "side"])
    s = tb.scenes()[["side", "signal_utc", "target"]]
    d = d.merge(s, on=["side", "signal_utc"], how="left", validate="one_to_one")
    m1, old = sc.load()
    assert m1.index.max() < sc.END
    one = {side: sc.side_px(m1, side) for side in ("BUY", "SELL")}
    rows = []
    for q in d.itertuples(index=False):
        res = sc.outcome(dict(side=q.side, in_utc=q.in_utc_new, status="ok", in_price=q.in_price_new,
                              stop=q.stop_new, target=q.target), one[q.side])
        res["in_utc_new"] = res.pop("in_utc")
        rows.append(res)
    cols = ["side", "in_utc_new", "reason", "out_utc", "pips", "minutes", "mfe_over_R"]
    with open(sc.TAB / "dride62c_result.csv", "w", encoding="utf-8") as fh:
        fh.write(NOTE + "\n")
        pd.DataFrame(rows)[cols].to_csv(fh, index=False)
    print("result rows", len(rows))


if __name__ == "__main__":
    main()
