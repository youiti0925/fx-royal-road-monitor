"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない(AI の仮定の決まり)。
第 65 回:第 59 回の入り 1 行ずつに、入った後に値段がどう戻ったかを測る表(新しい売買の決まりではない)。合計・平均・勝率は出さない。
  python -B research_pdca/bb_playbook/code/r65_pullback.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
CODE = Path(__file__).resolve().parent
sys.path.insert(0, str(CODE))
from r53_stops import load, TAB, CUT                                         # noqa: E402
from r64_columns import frames, measure                                      # noqa: E402
import numpy as np                                                           # noqa: E402
import pandas as pd                                                          # noqa: E402

MI = pd.Timedelta(minutes=1)
EPS = 1e-9
KEYS = "row,N,side,attempt,entry_utc,entry_price,stop_price,stop_pips,target,out_utc,out_price,reason".split(",")
AFTER = ("fav_after_{L}_60,fav_after_{L}_240,adv_after_{L}_60,adv_after_{L}_240,hit_stop_after_{L}_240,"
         "close_after_{L}_240")
COLS = (["broken_level", "base_mid", "t_back_to_broken_min", "t_back_to_mid_min", "t_back_to_stop_min",
         "max_fav_before_broken_pips", "deepest_240_pips"]
        + AFTER.format(L="broken").split(",") + AFTER.format(L="mid").split(","))
RULE = ("# experiment only / not traded / AI-assumed. Measurement only. One line per line of r61_path.csv. r59 "
        "stop/target/exit are ignored. BUY Bid, SELL Ask; signed pips, favourable = positive. broken_level = high "
        "(sell: low) of the 12 existing 5m bars before the breakout bar (as r64); base_mid = (broken_level + "
        "stop_price)/2. Walk = 1m bars opening in [entry_utc, entry_utc+240 min) (clock time). Touch = bar low<=level "
        "(sell: high>=level); t_* = minutes from entry to the END of the first touching bar, blank if none. "
        "max_fav_before_broken = best from entry in bars before the broken-touch bar (whole window if never), >=0. "
        "deepest_240 = worst from entry, <=0. After the first touch of L: windows end 60/240 min after the END of the "
        "touch bar (may run past entry+240). fav (>=0) = touch bar's close and later bars' favourable extreme; adv "
        "(<=0) = touch bar's and later bars' adverse extreme; hit_stop includes the touch bar; close_after = last 1m "
        "close in the 240 window minus L. Blank if no touch, or (after-L) if the window ends after 2024-02-01. "
        "Data before 2024-02-01. UTC.\n")


def walk(bars, q, sg, ext):
    """bars = (始まりの時刻, high, low, close)。-> 列の dict。"""
    T, H, L, C = bars
    t0 = np.datetime64(q.t)
    mid = (ext + q.stop_price) / 2
    a = int(np.searchsorted(T, t0))
    b = int(np.searchsorted(T, t0 + np.timedelta64(240, "m")))
    good, bad = (H, L) if sg > 0 else (L, H)
    pips = lambda px, ref: sg * (px - ref) * 100
    rnd = lambda v: round(float(v), 2) + 0.0

    def first(level):
        hit = np.flatnonzero(sg * (bad[a:b] - level) <= EPS)
        return a + int(hit[0]) if len(hit) else None

    at = dict(broken=first(ext), mid=first(mid), stop=first(q.stop_price))
    r = dict(broken_level=round(ext, 5), base_mid=round(float(mid), 5))
    for k, i in at.items():
        r[f"t_back_to_{k}_min"] = None if i is None else int((T[i] - t0) // np.timedelta64(1, "m")) + 1
    before = good[a:b if at["broken"] is None else at["broken"]]
    r["max_fav_before_broken_pips"] = rnd(max(0.0, pips(before, q.entry_price).max())) if len(before) else 0.0
    r["deepest_240_pips"] = rnd(min(0.0, pips(bad[a:b], q.entry_price).min()))
    for k, lv in (("broken", ext), ("mid", mid)):
        i = at[k]
        for c in AFTER.format(L=k).split(","):
            r[c] = None
        if i is None:
            continue
        end = T[i] + np.timedelta64(1, "m")
        for n in (60, 240):
            stop_t = end + np.timedelta64(n, "m")
            if stop_t > np.datetime64(CUT):
                continue
            j = int(np.searchsorted(T, stop_t))
            fav = np.r_[pips(C[i], lv), pips(good[i + 1:j], lv)]
            r[f"fav_after_{k}_{n}"] = rnd(max(0.0, fav.max()))
            r[f"adv_after_{k}_{n}"] = rnd(min(0.0, pips(bad[i:j], lv).min()))
            if n == 240:
                r[f"hit_stop_after_{k}_240"] = int((sg * (bad[i:j] - q.stop_price) <= EPS).any())
                r[f"close_after_{k}_240"] = rnd(pips(C[j - 1], lv))
    return r


def table():
    m1 = load()
    assert m1.t.max() < CUT
    fr = frames(m1)
    one = {sg: (fr[sg][0].index.values, *(fr[sg][0][c].values for c in "hlc")) for sg in fr}
    d = pd.read_csv(TAB / "r61_path.csv", comment="#", usecols=KEYS)
    d["t"] = pd.to_datetime(d.entry_utc)
    rows = []
    for q in d.itertuples(index=False):
        sg = 1 if q.side.lower() == "buy" else -1
        ext = measure(fr, q, sg)[1]
        assert sg * (q.entry_price - ext) > 0 and q.t + 240 * MI <= CUT, (q.row, q.N)
        rows.append(dict({k: getattr(q, k) for k in KEYS}, **walk(one[sg], q, sg, ext)))
    return fr, pd.DataFrame(rows, columns=KEYS + COLS)


def main():
    o = table()[1]
    for c in COLS:
        if c.startswith(("t_back", "hit_stop")):
            o[c] = o[c].astype("Int64")
    with open(TAB / "r65_pullback.csv", "w", encoding="utf-8") as fh:
        fh.write(RULE)
        o.to_csv(fh, index=False)
    print("lines", len(o))
    sg = np.where(o.side.str.lower() == "buy", 1, -1)
    print("stop not beyond broken_level:", int((sg * (o.broken_level - o.stop_price) <= 0).sum()))
    print("after-L blanked by cutoff:", int(sum((o[f"t_back_to_{k}_min"].notna() & o[f"fav_after_{k}_240"].isna()).sum()
                                               for k in ("broken", "mid"))))


if __name__ == "__main__":
    main()
