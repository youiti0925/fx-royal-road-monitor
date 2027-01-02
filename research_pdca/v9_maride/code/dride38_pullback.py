"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮定。
dride37_path.csv の 1 行ずつ、入った後に値段がどう戻るかを測るだけの表。合計・勝率は出さない。
  python -B research_pdca/v9_maride/code/dride38_pullback.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pandas as pd  # noqa: E402

from dride35_entries import TAB, M, FIVE, EPS, END, sides  # noqa: E402

LIM = 240 * M
KEYS = ["row", "N", "side", "attempt", "entry_utc", "entry_price", "stop_price", "stop_pips"]
NOTE = ("# experiment only / AI-assumed (観測専用). One line per line of dride37_path.csv. FXCM 1m, data <2024-02-01, BUY Bid / "
        "SELL Ask, pips in trade direction (favourable +), no cost. dride35 stop/exit is IGNORED. broken_level = the 12x5m "
        "high(BUY)/low(SELL) the signal bar closed beyond; base_mid = (broken_level+stop_price)/2. Walk = 1m bars labelled "
        "[entry_utc, entry_utc+240m) (clock minutes). t_back_to_*_min = minutes to the END of the first bar touching the level "
        "(blank = not within 240m). max_fav_before_broken = best vs entry in bars BEFORE the broken-touch bar (all 240m bars if "
        "never), floor 0. deepest_240 = worst vs entry, <=0. After first touch of L: windows = 60/240 clock minutes after the "
        "touch bar. fav_after = best vs L in bars after the touch bar (signed, can be negative); adv_after and hit_stop_after "
        "include the touch bar; close_after_240 = last 1m close in the window minus L. Blank if L not touched, or the window "
        "runs past 2024-02-01.")


def measure(q, m1, five):
    sg = 1 if q.side == "BUY" else -1
    s = "Bid" if sg > 0 else "Ask"
    fav, adv = s + ("High" if sg > 0 else "Low"), s + ("Low" if sg > 0 else "High")
    sig = five[s].loc[q.entry_utc - FIVE]                       # 合図の 5 分足
    broken = sig.top if sg > 0 else sig.bot
    i = five[s].index.get_loc(q.entry_utc - FIVE)
    box = five[s].iloc[i - 12:i + 1]
    stop = box.Low.min() - .01 if sg > 0 else box.High.max() + .01
    assert abs(stop - q.stop_price) < 1e-4, ("stop mismatch", q.row, q.N, q.attempt)
    assert abs(sig.Close - q.entry_price) < 1e-4 and sg * (sig.Close - broken) > EPS, ("signal mismatch", q.row, q.N)
    mid = (broken + q.stop_price) / 2
    pips = lambda v: round(100 * float(v), 1) + 0.0
    b = m1.loc[q.entry_utc:q.entry_utc + LIM - M]
    r = {k: getattr(q, k) for k in KEYS}
    r.update(broken_level=round(broken, 5), base_mid=round(mid, 5))
    touch = {}
    for name, level in (("broken", broken), ("mid", mid), ("stop", q.stop_price)):
        hit = b.index[sg * (b[adv] - level) <= EPS]
        touch[name] = hit[0] if len(hit) else None
        r[f"t_back_to_{name}_min"] = int((hit[0] - q.entry_utc) / M) + 1 if len(hit) else None
    before = b if touch["broken"] is None else b[b.index < touch["broken"]]
    r["max_fav_before_broken_pips"] = pips(max((sg * (before[fav] - q.entry_price)).max(), 0)) if len(before) else 0.0
    r["deepest_240_pips"] = pips(min((sg * (b[adv] - q.entry_price)).min(), 0))
    for name, level in (("broken", broken), ("mid", mid)):
        t = touch[name]
        for mins in (60, 240):
            w = None
            if t is not None and t + (mins + 1) * M <= END:
                w = m1.loc[t:t + mins * M]                      # 先頭 = 触った足
            after = None if w is None else w[w.index > t]
            r[f"fav_after_{name}_{mins}"] = pips((sg * (after[fav] - level)).max()) if w is not None and len(after) else None
            r[f"adv_after_{name}_{mins}"] = pips((sg * (w[adv] - level)).min()) if w is not None else None
        # w は 240 分の窓
        r[f"hit_stop_after_{name}_240"] = None if w is None else int((sg * (w[adv] - q.stop_price) <= EPS).any())
        r[f"close_after_{name}_240"] = None if w is None else pips(sg * (w[s + "Close"].iloc[-1] - level))
    return r


def main():
    p = pd.read_csv(TAB / "dride37_path.csv", comment="#", usecols=KEYS, parse_dates=["entry_utc"])
    m1, five = sides()
    assert m1.index.max() < END
    d = pd.DataFrame([measure(q, m1, five) for q in p.itertuples(index=False)])
    cols = KEYS + ["broken_level", "base_mid", "t_back_to_broken_min", "t_back_to_mid_min", "t_back_to_stop_min",
                   "max_fav_before_broken_pips", "deepest_240_pips"]
    for name in ("broken", "mid"):
        cols += [f"{k}_after_{name}_{n}" for k in ("fav", "adv") for n in (60, 240)]
        cols += [f"hit_stop_after_{name}_240", f"close_after_{name}_240"]
    d = d[cols]
    for c in cols:
        if c.startswith(("t_back", "hit_stop")):
            d[c] = d[c].astype("Int64")
    with open(TAB / "dride38_pullback.csv", "w", encoding="utf-8") as f:
        f.write(NOTE + "\n")
        d.to_csv(f, index=False)
    print("lines", len(d), "of", len(p))


if __name__ == "__main__":
    main()
