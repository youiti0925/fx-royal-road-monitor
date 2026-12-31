"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮定。
dride53 の 97 回のうち h4_sma20_slope_pips > 4.5 の回の、入った後の動きを 1 回 1 行の表にする。合計・勝ち数・勝率は出さない。
  python -B research_pdca/v9_maride/code/dride54_after.py [行数]   (行数を付けると試し。scratch に書く)"""
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from dride48_delayed import END, KEY, LIFE, M, PIP, TAB, load, walk  # noqa: E402

WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/d54w")
EPS = 1e-8
FIVE, H = pd.Timedelta("5min"), pd.Timedelta("1h")

NOTE = """# experiment only / not traded / AI-assumed (観測専用). AFTER-ENTRY information. Rows = the entries of dride53_state97.csv with h4_sma20_slope_pips > 4.5, entry_utc order. No totals. FXCM 1m < 2024-02-01; BUY = Bid, SELL = Ask (chart side).
# keys: row,N,scene_side,side,rng_rule,entry_utc. Pips are measured from the chart-side entry_price unless said otherwise. Minutes = end of the 1m bar minus entry_utc. "8 h" = 1m bars from entry_utc to <entry+8h.
# stop_pips, reason, real_pips: copied from dride53_results.csv (original exit; real_pips includes the spread). minutes_to_exit: to the end of the exit bar.
# max_against_pips_8h / minutes_to_max_against: furthest price against the trade in the 8 h, ignoring the stop (0 and blank if it never went against).
# returned_to_entry_after_max: yes if a bar AFTER that furthest bar touched entry_price again within the 8 h. minutes_to_return: minutes from ENTRY to that bar.
# max_favour_pips_8h_after_max_against: best price in the trade direction from entry among the bars after the furthest bar (negative = never got back to entry; blank if no later bar).
# would_reach_target_if_no_stop: yes if any bar in the 8 h reached the original target.
# pre_entry_run_pips / pre_entry_run_minutes: from the last 5m swing on the far side (BUY: swing high, SELL: swing low; 2 bars each side, both later bars closed by entry_utc) to entry_price; minutes from the start of that 5m bar to entry_utc. Positive = price came against the trade into the entry. A small swing near the entry gives a small run.
# pre_entry_run180_pips / pre_entry_run180_minutes (extra): same, but from the furthest far-side price of the 1m bars of the last 180 minutes (from the start of that 1m bar)."""


def chosen():
    s = pd.read_csv(TAB / "dride53_state97.csv", comment="#", usecols=KEY + ["h4_sma20_slope_pips"], dtype=str)
    s = s[s.h4_sma20_slope_pips.astype(float) > 4.5]
    r = pd.read_csv(TAB / "dride53_results.csv", comment="#", dtype=str)
    t = pd.read_csv(TAB / "dride41_entries.csv", comment="#", dtype=str,
                    usecols=KEY + ["entry_price", "stop_price", "target_price", "range_top", "range_bot", "rr"])
    d = s[KEY].merge(r, on=KEY, validate="one_to_one").merge(t, on=KEY, validate="one_to_one")
    d = d.assign(at=pd.to_datetime(d.entry_utc)).sort_values(["at", "row", "N"]).drop(columns="at")
    assert len(d) == len(s) == 40, len(s)
    return d


def after(q, x):
    """x = その売買の向きの値段の 1 分足(Open High Low Close)。表の 1 行と、絵に使う時刻を返す。"""
    sg = 1 if q.side == "BUY" else -1
    at = pd.Timestamp(q.entry_utc)
    e, stop, tgt = float(q.entry_price), float(q.stop_price), float(q.target_price)
    ot, _, why = walk(x, at, sg, stop, tgt)
    assert why == q.reason and ot == pd.Timestamp(q.out_utc), (q.row, q.N, q.entry_utc)
    w = x.iloc[x.index.searchsorted(at):x.index.searchsorted(at + LIFE)]
    fav = sg * ((w.High if sg > 0 else w.Low).to_numpy() - e) / PIP
    adv = -sg * ((w.Low if sg > 0 else w.High).to_numpy() - e) / PIP
    mins = ((w.index + M - at) / M).to_numpy().astype(int)
    worst = float(adv.max())
    j = int(np.argmax(adv)) if worst > EPS else -1
    back = np.flatnonzero(fav[j + 1:] >= -EPS) + j + 1
    later = fav[j + 1:]

    past = x.iloc[x.index.searchsorted(at - 72 * H):x.index.searchsorted(at)]
    f = past.resample("5min").agg(dict(Open="first", High="max", Low="min", Close="last")).dropna()
    f = f[f.index + FIVE <= at]
    v = (f.High if sg > 0 else -f.Low).to_numpy()
    swing = next(i for i in range(len(f) - 3, 1, -1)
                 if v[i] > v[i - 2:i].max() + EPS and v[i] >= v[i + 1:i + 3].max() - EPS)
    swing_price = f.High.iat[swing] if sg > 0 else f.Low.iat[swing]
    p3 = past[past.index >= at - 3 * H]
    far = (p3.High if sg > 0 else p3.Low)
    ext = far.max() if sg > 0 else far.min()
    ext_at = far.index[np.flatnonzero(np.abs(far.to_numpy() - ext) <= EPS)[-1]]

    r = {k: getattr(q, k) for k in KEY}
    r.update(stop_pips=q.stop_pips, reason=q.reason, real_pips=q.real_pips, minutes_to_exit=int((ot + M - at) / M),
             max_against_pips_8h=round(max(worst, 0.0), 1), minutes_to_max_against=int(mins[j]) if j >= 0 else "",
             returned_to_entry_after_max="yes" if len(back) else "no",
             minutes_to_return=int(mins[back[0]]) if len(back) else "",
             max_favour_pips_8h_after_max_against=round(float(later.max()), 1) + 0.0 if len(later) else "",
             would_reach_target_if_no_stop="yes" if (sg * ((w.High if sg > 0 else w.Low) - tgt) >= -EPS).any() else "no",
             pre_entry_run_pips=round(float(sg * (swing_price - e) / PIP), 1) + 0.0,
             pre_entry_run_minutes=int((at - f.index[swing]) / M),
             pre_entry_run180_pips=round(float(sg * (ext - e) / PIP), 1) + 0.0,
             pre_entry_run180_minutes=int((at - ext_at) / M))
    marks = dict(exit=ot, worst=w.index[j] if j >= 0 else None, back=w.index[back[0]] if len(back) else None)
    return r, marks


def sides(m1):
    return {side: m1[[s + k for k in ("Open", "High", "Low", "Close")]].set_axis(["Open", "High", "Low", "Close"], axis=1)
            for side, s in (("BUY", "Bid"), ("SELL", "Ask"))}


def main():
    t0 = time.time()
    n = int(sys.argv[1]) if len(sys.argv) > 1 else None
    WORK.mkdir(parents=True, exist_ok=True)
    log = open(WORK / "progress.log", "a", encoding="utf-8")
    d = chosen().iloc[:n]
    m1 = load()
    assert m1.index.max() < END
    data = sides(m1)
    print(f"after: loaded {time.time() - t0:.1f}s", file=log, flush=True)
    rows = [after(q, data[q.side])[0] for q in d.itertuples(index=False)]
    path = (WORK if n else TAB) / "dride54_after.csv"
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(NOTE + "\n")
        pd.DataFrame(rows).to_csv(fh, index=False)
    print(f"after: {len(rows)} {time.time() - t0:.1f}s", file=log, flush=True)
    print("rows", len(rows), f"{time.time() - t0:.1f}s", path)


if __name__ == "__main__":
    main()
