"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない(AI の仮定の決まり)。
第 69 回:入る時刻に分かる値だけの列(全 152 行)と、伏せた絵の番号表。結果は読まない・出さない。
  python -B research_pdca/bb_playbook/code/r69_cols.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
CODE = Path(__file__).resolve().parent
sys.path.insert(0, str(CODE))
import r67_protect as R                                                      # noqa: E402
import numpy as np                                                           # noqa: E402
import pandas as pd                                                          # noqa: E402

TAB, MI = R.TAB, R.MI
KEYS = ["row", "N", "attempt", "side", "entry_utc"]
USE = KEYS + ["entry_price", "stop_price", "stop_pips", "target"]      # 結果の列は読み込まない
H1 = pd.Timedelta(hours=1)
NOTE = (
    "# experiment only / not traded / AI-assumed. Known at entry only. All rows of r68_all.csv. BUY uses Bid, SELL Ask. "
    "sma_side: 1 if entry_price is above (sell: below) SMA20 of 60m closes on the last 60m bar ending at/before "
    "entry_utc, else 0. sma_slope: 1 if that SMA20 minus the SMA20 5 closed 60m bars earlier is >0 in the trade's "
    "direction, else 0. ext_pips: buy entry_price - lowest low, sell highest high - entry_price, over 1m bars opening in "
    "[entry_utc-30m, entry_utc). ext_ratio: ext_pips/stop_pips. range_3h: high-low in pips of 1m bars opening in "
    "[entry_utc-3h, entry_utc).\n")


def table():
    d = pd.read_csv(TAB / "r68_all.csv", comment="#", usecols=USE)[USE]
    d["t"] = pd.to_datetime(d.entry_utc)
    return d


def before(c, sg, t, span):
    return c.px[sg].iloc[c.at(t - span):c.at(t)]


def main():
    c = R.Ctx()
    d = table()
    out = []
    for q in d.itertuples(index=False):
        sg = 1 if q.side.lower() == "buy" else -1
        h = c.h1[sg]
        h = h[h.index + H1 <= q.t]
        now, old = h.sma.iloc[-1], h.sma.iloc[-6]
        m30, h3 = before(c, sg, q.t, 30 * MI), before(c, sg, q.t, 3 * H1)
        assert len(m30) and len(h3) and h3.index[-1] < q.t
        ext = ((q.entry_price - m30.l.min()) if sg > 0 else (m30.h.max() - q.entry_price)) * 100
        r = {k: getattr(q, k) for k in KEYS}
        r.update(sma_side=int(sg * (q.entry_price - now) > 0), sma_slope=int(sg * (now - old) > 0),
                 ext_pips=round(ext, 1), ext_ratio=round(ext / q.stop_pips, 2),
                 range_3h=round((h3.h.max() - h3.l.min()) * 100, 1))
        out.append(r)
    with open(TAB / "r69_cols.csv", "w", encoding="utf-8") as fh:
        fh.write(NOTE)
        pd.DataFrame(out).to_csv(fh, index=False)

    shown = pd.read_csv(TAB / "r68_key.csv", comment="#", usecols=["row", "N", "attempt"])
    seen = set(map(tuple, shown.values.tolist()))
    rest = d[[(q.row, q.N, q.attempt) not in seen for q in d.itertuples()]]
    rest = rest.sort_values(["t", "row"], kind="stable")
    sel = rest.iloc[0::2].iloc[:48]
    sel = sel.iloc[np.random.RandomState(69).permutation(len(sel))]
    key = sel[KEYS].copy()
    key.insert(0, "name", [f"X{i:02d}" for i in range(1, len(sel) + 1)])
    with open(TAB / "r69_key.csv", "w", encoding="utf-8") as fh:
        fh.write("# experiment only / not traded / AI-assumed. Blind set: r68_all rows not in r68_key, entry_utc order, "
                 "every 2nd (offset 0), up to 48, shuffled by numpy RandomState(69).\n")
        key.to_csv(fh, index=False)

    # 伏せ方の穴:ある絵の 3 日の窓の中に、別の絵の入りがある(後の絵に前の入りの後の足が映る)
    ts = sel.t.sort_values().tolist()
    leak = sum(any(a < b <= a + pd.Timedelta(days=3) for b in ts) for a in ts)
    print("rows", len(out), "not_in_r68", len(rest), "selected", len(sel), "later_picture_within_3d", leak)


if __name__ == "__main__":
    main()
