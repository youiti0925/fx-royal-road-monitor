"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮定。
dride51_timeexit.csv の 224 回に「入る前の状況」の列を足した表を作る(dride46_state.row を使い、入る前の列だけ残す)。
結果の列は出さない。合計・勝ち数・勝率は出さない。
  python -B research_pdca/v9_maride/code/dride52_state224.py [行数]   (行数を付けると試し。scratch に書く)"""
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import dride46_state as st  # noqa: E402
from dride48_delayed import END, KEY, TAB, entries, load  # noqa: E402

WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/d52w")
PIP, EPS = .01, 1e-8
FIVE, DAY = pd.Timedelta("5min"), pd.Timedelta("24h")
OLD = ["h1_sma20_slope_pips", "h1_close_vs_sma20_pips", "h4_sma20_slope_pips", "d3_pos", "pre30_move_pips",
       "pre120_move_pips", "m5_atr14_pips", "stop_over_atr", "m1_last5_range_pips", "hour_utc", "weekday"]
ALIAS = {"h1_sma20_slope_signed_pips": "h1_sma20_slope_pips", "h4_sma20_slope_signed_pips": "h4_sma20_slope_pips",
         "pre30_move_signed_pips": "pre30_move_pips", "pre120_move_signed_pips": "pre120_move_pips",
         "stop_over_m5_atr": "stop_over_atr"}

NOTE = """# experiment only / not traded / AI-assumed (観測専用). Rows = the 224 distinct keys of dride51_timeexit.csv. No result columns, no totals. FXCM 1m < 2024-02-01; BUY = Bid, SELL = Ask.
# Every column uses only bars closed at or before entry_utc; bars are clock-aligned UTC. "signed" = + is in the trade direction.
# keys: row,N,scene_side,side,rng_rule,entry_utc (UTC). group: used128 (dride44_exits.csv) / pictured96 (dride41_key + dride42_key).
# h1_sma20_slope_pips: 60m SMA20 now minus 5 bars ago, signed. h1_close_vs_sma20_pips: last closed 60m close minus its SMA20, signed.
# h4_sma20_slope_pips: 4h SMA20 now minus 3 bars ago, signed. d3_pos: entry_price inside high-low of the last 72 trading hours, 0 = adverse extreme (BUY: low, SELL: high), 1 = other side.
# pre30_move_pips / pre120_move_pips: last 1m close minus last 1m close known 30 / 120 clock minutes earlier, signed. m5_atr14_pips: mean true range of last 14 closed 5m bars. stop_over_atr: stop_pips / m5_atr14_pips.
# m1_last5_range_pips: high-low of last 5 existing 1m bars. hour_utc, weekday: of entry_utc.
# h1_sma20_slope_signed_pips, h4_sma20_slope_signed_pips, pre30_move_signed_pips, pre120_move_signed_pips, stop_over_m5_atr: exact copies (the requested names) of h1_sma20_slope_pips, h4_sma20_slope_pips, pre30_move_pips, pre120_move_pips, stop_over_atr, which were already signed.
# dist_to_range_edge_pips: entry_price minus the entry-side range edge (BUY: range_bot, SELL: range_top of dride41_entries.csv), signed: + = entry is away from the edge in the trade direction.
# touches_of_level_last_24h: number of 5m swings within 3 pips of that edge (BUY: swing lows, SELL: swing highs) among bars starting in the 24 hours before entry_utc. Swing = strictly beyond the 2 bars before and not exceeded by the 2 bars after (the entry rule's 2-bar swing; ties count once); both later bars closed by entry_utc. Includes the turn that led to this entry if it is within 3 pips."""


def touches(x, at, sg, edge):
    past = x.iloc[x.index.searchsorted(at - DAY - pd.Timedelta("1h")):x.index.searchsorted(at)]
    f = past.resample("5min").agg(st.AGG).dropna()
    f = f[f.index + FIVE <= at]
    v = (f.Low if sg > 0 else -f.High).to_numpy()  # 小さいほど端の向こう
    lv = edge if sg > 0 else -edge
    return sum(1 for i in range(2, len(f) - 2)
               if f.index[i] >= at - DAY and v[i] < v[i - 2:i].min() - EPS and v[i] <= v[i + 1:i + 3].min() + EPS
               and abs(v[i] - lv) <= 3 * PIP + EPS)


def main():
    t0 = time.time()
    n = int(sys.argv[1]) if len(sys.argv) > 1 else None
    WORK.mkdir(parents=True, exist_ok=True)
    log = open(WORK / "progress.log", "a", encoding="utf-8")
    d = entries()
    keys = pd.read_csv(TAB / "dride51_timeexit.csv", comment="#", usecols=KEY, dtype=str).drop_duplicates()
    assert len(keys) == len(d) == 224 and len(keys.merge(d[KEY], on=KEY)) == 224
    rng = pd.read_csv(TAB / "dride41_entries.csv", comment="#", usecols=KEY + ["range_top", "range_bot"], dtype=str)
    d = d.merge(rng, on=KEY, how="left", validate="one_to_one")
    assert d.range_top.notna().all()
    d = d.iloc[:n]
    m1 = load()
    assert m1.index.max() < END
    data = {side: m1[[s + k for k in st.AGG]].set_axis(list(st.AGG), axis=1) for side, s in (("BUY", "Bid"), ("SELL", "Ask"))}
    print(f"state224: loaded {time.time() - t0:.1f}s", file=log, flush=True)
    rows = []
    for i, q in enumerate(d.itertuples(index=False)):
        full = st.row(q, data)
        sg = 1 if q.side == "BUY" else -1
        edge = float(q.range_bot if sg > 0 else q.range_top)
        r = {k: getattr(q, k) for k in KEY}
        r["group"] = q.group
        r.update({k: full[k] for k in OLD})
        r.update({new: full[old] for new, old in ALIAS.items()})
        r.update(dist_to_range_edge_pips=round(sg * (float(q.entry_price) - edge) / PIP, 1) + 0.0,
                 touches_of_level_last_24h=touches(data[q.side], pd.Timestamp(q.entry_utc), sg, edge))
        rows.append(r)
        if (i + 1) % 32 == 0 or i + 1 == len(d):
            print(f"state224: {i + 1}/{len(d)} {time.time() - t0:.1f}s", file=log, flush=True)
    path = (WORK if n else TAB) / "dride52_state224.csv"
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(NOTE + "\n")
        pd.DataFrame(rows).to_csv(fh, index=False)

    # 確かめ: dride46_state.csv の 128 回と同じ列は同じ値
    a = pd.read_csv(path, comment="#", dtype=str).set_index(KEY)
    b = pd.read_csv(TAB / "dride46_state.csv", comment="#", dtype=str).set_index(KEY)
    common = a.index.intersection(b.index)
    pd.testing.assert_frame_equal(a.loc[common, OLD], b.loc[common, OLD])
    if not n:
        assert len(common) == len(b) == 128
    print("rows", len(rows), "columns", len(rows[0]), "equal to dride46_state:", len(common), "rows x", len(OLD),
          "columns", f"{time.time() - t0:.1f}s", path)


if __name__ == "__main__":
    main()
