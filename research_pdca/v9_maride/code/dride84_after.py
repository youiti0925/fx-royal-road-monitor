"""別ルートの実験。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮の決め方。
dride83 の入り直し 91 回の、入った後までの 1 回ずつの値。合計・勝率は出さない。
  python -B research_pdca/v9_maride/code/dride84_after.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import dride60_scenes as sc  # noqa: E402

PIP, M, H, EPS = sc.PIP, sc.M, sc.H, sc.EPS
NOTE = """# experiment only / not traded / AI-assumed. One row per trade, no totals. BUY Bid, SELL Ask. pips are measured from r_in_price. "fwd" = entry direction, "adv" = against (positive number).
# end_*: entry to the exit bar of dride83 (stop bar: fwd not counted, adv = stop width; target bar: fwd = target). minutes = bar end - entry time. d24_*: all 1m bars in 24 clock hours from entry. d24_adv_before_t2: bars before the target bar.
# swing: 5m bars starting within 6h before entry whose low (SELL high) is strictly beyond the 3 bars on each side, all completed before entry; only those on the losing side of the entry price, nearest first, equal prices once. stop_vs_swing1: inside = stop is nearer to the entry than swing1.
# pre60: 1m bars in the 60 minutes before entry: high-low range, and last close - first close in the entry direction."""


def load_trades():
    d = pd.read_csv(sc.TAB / "dride83_trades.csv", comment="#", parse_dates=["a_in_utc", "r_in_utc"])
    a = pd.read_csv(sc.TAB / "dride82_scenes.csv", comment="#")
    d = d.merge(a[["name", "src", "a_in_price"]], on=["name", "src"], how="left", validate="many_to_one")
    assert len(d) == 91 and d.a_in_price.notna().all()
    return d


def pips(v):
    return round(float(v), 1) + 0.0


def swings(f5, t, sg, price):
    done = f5.iloc[:f5.index.searchsorted(t - sc.FIVE, side="right")]
    v = (done.Low if sg > 0 else done.High).to_numpy()
    found = []
    for i in range(max(done.index.searchsorted(t - 6 * H), 3), len(v) - 3):
        around = np.r_[v[i - 3:i], v[i + 1:i + 4]]
        if (sg * (around - v[i]) > EPS).all() and sg * (price - v[i]) > EPS:
            found.append(round(float(v[i]), 3))
    return sorted(set(found), key=lambda x: sg * (price - x))


def measure(q, one, f5):
    sg = 1 if q.side == "BUY" else -1
    t, price = q.r_in_utc, q.r_in_price
    fav_s = sg * ((one.High if sg > 0 else one.Low) - price) / PIP
    adv_s = sg * (price - (one.Low if sg > 0 else one.High)) / PIP
    a = one.index.searchsorted(t)

    def best(s):
        if not len(s) or s.max() <= 0:
            return 0.0, ""
        return pips(s.max()), int((s.idxmax() + M - t) / M)

    z = one.index.searchsorted(t + (int(q.r_minutes) - 1) * M) + 1
    assert one.index[z - 1] == t + (int(q.r_minutes) - 1) * M
    fav, adv = fav_s.iloc[a:z].copy(), adv_s.iloc[a:z].copy()
    if q.r_reason == "stop":
        fav = fav.iloc[:-1]
        adv = adv.clip(upper=sg * (price - q.r_stop) / PIP)
    elif q.r_reason == "target":
        fav = fav.clip(upper=sg * (q.r_t2 - price) / PIP)
    res = dict(no=q.no, name=q["name"], src=q.src, k=q.k, side=q.side)
    res["end_fwd_pips"], res["end_fwd_minutes"] = best(fav)
    res["end_adv_pips"], res["end_adv_minutes"] = best(adv)
    y = one.index.searchsorted(t + 24 * H)
    f24, a24 = fav_s.iloc[a:y], adv_s.iloc[a:y]
    res["d24_fwd_pips"], res["d24_adv_pips"] = best(f24)[0], best(a24)[0]
    level = one.High if sg > 0 else one.Low
    hit = np.flatnonzero(sg * (level.iloc[a:y].to_numpy() - q.r_t2) >= -EPS)
    res["d24_t2_hit"] = "yes" if len(hit) else "no"
    res["d24_t2_minutes"] = int((f24.index[hit[0]] + M - t) / M) if len(hit) else ""
    res["d24_adv_before_t2"] = best(a24.iloc[:hit[0]])[0] if len(hit) else ""
    res["d24_old_stop_hit"], res["d24_old_stop_minutes"] = "", ""
    if pd.notna(q.old_r_stop):
        against = one.Low if sg > 0 else one.High
        o = np.flatnonzero(sg * (against.iloc[a:y].to_numpy() - q.old_r_stop) <= EPS)
        res["d24_old_stop_hit"] = "yes" if len(o) else "no"
        res["d24_old_stop_minutes"] = int((f24.index[o[0]] + M - t) / M) if len(o) else ""
    res["d24_short"] = int(t + 24 * H > sc.END)
    s = swings(f5, t, sg, price)
    for n in (1, 2):
        res[f"swing{n}"] = s[n - 1] if len(s) >= n else ""
        res[f"swing{n}_pips"] = pips(sg * (price - s[n - 1]) / PIP) if len(s) >= n else ""
    res["stop_vs_swing1"] = ""
    if s:
        gap = sg * (s[0] - q.r_stop) / PIP  # + = stop is beyond swing1
        res["stop_vs_swing1"] = "same" if abs(gap) < .05 else ("outside" if gap > 0 else "inside")
    w = one.iloc[one.index.searchsorted(t - 60 * M):a]
    res["pre60_range_pips"] = pips((w.High.max() - w.Low.min()) / PIP)
    res["pre60_fwd_pips"] = pips(sg * (w.Close.iat[-1] - w.Close.iat[0]) / PIP)
    res["pre60_bars"] = len(w)
    return res


def main():
    d = load_trades()
    m1, _ = sc.load()
    assert m1.index.max() < sc.END
    bars = {}
    for side in ("BUY", "SELL"):
        one = sc.side_px(m1, side)
        bars[side] = (one, one.resample("5min").agg(sc.AGG).dropna())
    out = [measure(q, *bars[q.side]) for _, q in d.iterrows()]
    with open(sc.TAB / "dride84_after.csv", "w", encoding="utf-8") as fh:
        fh.write(NOTE + "\n")
        pd.DataFrame(out).to_csv(fh, index=False)
    print("rows", len(out))


if __name__ == "__main__":
    main()
