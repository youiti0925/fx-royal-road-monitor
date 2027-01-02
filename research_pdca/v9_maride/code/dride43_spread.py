"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮定。
dride42 の入りに、売り買いの値段の差(スプレッド)を入り値に足した列を付ける表を作るだけ。合計・勝率は出さない。
  python -B research_pdca/v9_maride/code/dride43_spread.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pandas as pd  # noqa: E402

from dride33_horizon import END, load  # noqa: E402  (>=2024-02-01 は読んですぐ捨てる)

TAB = Path(__file__).resolve().parents[1] / "tables"
PIP = .01
EXITS = dict(orig="orig_out_price", x1="x1_out_price", h1_a="h1_a_price", h1_b="h1_b_price",
             t5="t5_out_price", q30="q30_out_price")
NOTE = ("# experiment only / not traded / AI-assumed (観測専用). Rows and order = dride42_exits.csv (its columns copied unchanged). "
        "FXCM 1m <2024-02-01. Entry bar = the 1m bar whose close is the entry price (label = entry_utc - 1min, since entry_utc is "
        "the bar end). entry_spread_pips = AskClose - BidClose of that bar; pre5_spread_pips = median of the same over the 5 "
        "existing 1m bars before it. real_entry_price: BUY = entry_price(Bid) + entry_spread, SELL = entry_price(Ask) - "
        "entry_spread. Exit judgement, stop/target/exit prices and times are dride42's (not re-run; break-even and 1R levels stay "
        "at the original entry_price). real_*_pips = trade-direction (exit price - real_entry_price). spread_to_stop = "
        "entry_spread_pips / stop_pips (stop_pips measured from the original entry_price). hour_utc = hour of entry_utc. UTC.")


def main():
    d = pd.read_csv(TAB / "dride42_exits.csv", comment="#", dtype=str)
    m1 = load()
    assert m1.index.max() < END
    spread = (m1.AskClose - m1.BidClose) / PIP
    rows = []
    for q in d.itertuples(index=False):
        sg = 1 if q.side == "BUY" else -1
        at = pd.Timestamp(q.entry_utc)
        i = m1.index.get_loc(at - pd.Timedelta("1min"))
        e = float(q.entry_price)
        assert abs(m1[("Bid" if sg > 0 else "Ask") + "Close"].iat[i] - e) < 2e-5, (q.row, q.N, q.entry_utc)
        sp = round(float(spread.iat[i]), 2)
        real = e + sg * sp * PIP
        r = dict(hour_utc=at.hour, entry_spread_pips=sp, pre5_spread_pips=round(float(spread.iloc[i - 5:i].median()), 2) + 0.0,
                 spread_to_stop=round(sp / float(q.stop_pips), 3), real_entry_price=round(real, 5))
        for k, col in EXITS.items():
            r[f"real_{k}_pips"] = round(sg * (float(getattr(q, col)) - real) / PIP, 2) + 0.0
        rows.append(r)
    out = pd.concat([d, pd.DataFrame(rows)], axis=1)
    with open(TAB / "dride43_spread.csv", "w", encoding="utf-8") as fh:
        fh.write(NOTE + "\n")
        out.to_csv(fh, index=False)

    # 確かめ: 元の列は dride42 と全行一致
    back = pd.read_csv(TAB / "dride43_spread.csv", comment="#", dtype=str)
    pd.testing.assert_frame_equal(back[d.columns], d)
    print("rows", len(back), "orig columns identical")
    for k in ("entry_spread_pips", "pre5_spread_pips", "spread_to_stop"):
        v = out[k]
        print(k, "min", v.min(), "median", round(v.median(), 3), "max", v.max())
    print(out.groupby("hour_utc").entry_spread_pips.agg(["size", "median", "min", "max"]).to_string())
    print("ratio>=0.25/0.5/1:", [int((out.spread_to_stop >= x).sum()) for x in (.25, .5, 1)])
    sg = out.side.map(dict(BUY=1, SELL=-1))
    stop, tgt, real = out.stop_price.astype(float), out.target_price.astype(float), out.real_entry_price
    rr = sg * (tgt - real) / (sg * (real - stop))
    print("real rr<2:", int((rr < 2 - 1e-6).sum()), "target not beyond real entry:", int((sg * (tgt - real) <= 1e-9).sum()))
    for k in ("h1_b", "t5"):
        col = "h1_b_reason" if k == "h1_b" else "t5_reason"
        print(k, "be_stop/at-entry rows:", int(out[col].isin(["be_stop"]).sum()))
    near = spread.index.hour.isin([21, 22])
    print("all bars median spread", round(spread.median(), 2), "hour21-22", round(spread[near].median(), 2))


if __name__ == "__main__":
    main()
