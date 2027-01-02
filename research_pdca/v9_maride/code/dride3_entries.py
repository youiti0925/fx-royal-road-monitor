"""別ルートの実験。王道の検証ではない。門は通っていない。観測専用 / READY通知不可 / 売買未使用。
dride2_entries.csv の各回を「最初の合図 S1」とし、戻り(60分足20本平均に届く)のあと最初の押しの端を越えて閉じた足を
「確かめた後の入り」にする。入る足が閉じるまでの足だけを使う。勝ち負け・結果は書かない。決まりは全部 AI の仮定。
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ma_dride as M  # noqa: E402
import ma_ride as R  # noqa: E402
import picture_gate  # noqa: E402

HEADER = (
    "# AI-assumed rules, no outcomes. row = 0-based data row of dride2_entries.csv (S1 = that row, at its 60m bar close). "
    "Sell = mirror of buy (retest = Bid high >= SMA20; retest_low column = highest Ask high; push_high column = lowest Bid low). "
    "Bars examined: 60m bars after the S1 bar closing <= S1 + 72 clock hours. Per bar, in order: flow_flip (daily flow of "
    "ma_dride, closed days only, no longer true at that close); dead_PL (Bid close beyond PL); entered = a retest bar "
    "(low <= own SMA20) exists among earlier bars after S1, and Bid close > push_high = highest Bid high from the S1 bar "
    "through the lowest-low bar of the earlier bars after S1. timeout = none in 72 h; data_end = data stops at 2024-02-01 "
    "first. entry = Ask close (sell Bid close). retest_low = lowest Bid low of all bars after S1 through the entry bar; "
    "retest_bars = number of touching bars before the entry bar. q1 = retest_low - 2 pips; q2 = lowest Bid low of the 3 h "
    "before entry (5m bars) - 2 pips; q3 = PL - 2 pips (sell: + 2 pips on Ask highs). g1 = S1's g1 (blank if S1 had none). "
    "g1_passed = entry at or beyond g1; then g2 = entry + |H0 - L0| (dride2), rr_*_g2; rr_/ok2x_*_g1 by "
    "scripts/picture_gate.py (blank/0 if g1 blank or passed). retest_depth_pct = (push_high - retest_low) / "
    "(push_high - S1 bar Bid close) * 100, blank if the denominator < 5 pips. Columns entry_* at entry bar close. "
    "also_dup = another S1 row maps to the same entry bar and side; unique = 1 for the earliest S1 of that entry.\n")
H1 = pd.Timedelta("60min")
STOPS = ("q1", "q2", "q3")


def load_s1():
    return pd.read_csv(R.OUT / "dride2_entries.csv", comment="#",
                       parse_dates=["time_utc", "time_jst", "pl_time_utc", "ride_off_time", "H0_time_utc"])


def build(m1, df):
    b, d = M.frames(m1)
    o_c = b.BidClose.to_numpy()
    s20, s75 = b.s20.to_numpy(), b.s75.to_numpy()
    bh, bl, ah, ac = (b[x].to_numpy() for x in ("BidHigh", "BidLow", "AskHigh", "AskClose"))
    dc, ds = d.BidClose.to_numpy(), d.s20.to_numpy()
    ct = b.index + H1
    nd = d.index.searchsorted(M.day_of(ct))
    rows = []
    for r in df.itertuples():
        sg = 1 if r.side == "BUY" else -1
        i = b.index.get_loc(r.time_utc - H1)
        # 符号を返して買いの式にそろえる(adv = 損切り側、fav = 利確側)
        adv = bl if sg > 0 else -ah
        near = bl if sg > 0 else -bh
        fav = bh if sg > 0 else -bl
        out = dict(row=r.row, s1_time_utc=r.time_utc, side=r.side, status="data_end", long_pull=r.long_pull)
        j = i + 1
        while j < len(b):
            if ct[j] > r.time_utc + pd.Timedelta("72h"):
                out["status"] = "timeout"
                break
            k = nd[j] - 1
            if not (k >= 24 and sg * (dc[k] - ds[k]) > 0 and sg * (ds[k] - ds[k - 5]) > 0):
                out["status"] = "flow_flip"
                break
            if sg * (o_c[j] - r.pl) < 0:
                out["status"] = "dead_PL"
                break
            touch = int(np.sum(near[i + 1:j] <= sg * s20[i + 1:j]))
            if touch:
                low_at = i + 1 + int(np.argmin(adv[i + 1:j]))
                push = fav[i:low_at + 1].max()
                if sg * o_c[j] > push:
                    out["status"] = "entered"
                    break
            j += 1
        else:
            if r.time_utc + pd.Timedelta("72h") < R.END:
                out["status"] = "timeout"
        if out["status"] == "entered":
            t = ct[j]
            entry = round(float(ac[j] if sg > 0 else o_c[j]), 3)
            ext = float(sg * adv[i + 1:j + 1].min())
            push_px = float(sg * push)
            x = m1[(m1.index >= t - pd.Timedelta("3h")) & (m1.index < t)]
            base = {"q1": ext, "q2": float(x.BidLow.min() if sg > 0 else x.AskHigh.max()), "q3": r.pl}
            move = 100 * sg * (push_px - o_c[i])
            out.update(
                entry_time_utc=t, entry=entry, retest_low=round(ext, 3), retest_bars=touch,
                hours_from_s1=int((t - r.time_utc) / H1), push_high=round(push_px, 3),
                retest_depth_pct=round(100 * (100 * sg * (push_px - ext)) / move, 1) if round(move, 1) >= 5 else np.nan,
                retest_held_above_PL=int(sg * (ext - r.pl) > 0),
                entry_dist_from_sma20_pips=round(100 * sg * (entry - s20[j]), 1),
                entry_beyond_sma75=int(sg * (entry - s75[j]) > 0))
            for q in STOPS:
                out[q] = round(base[q] - sg * 0.02, 3)
                out[q + "_pips"] = round(100 * sg * (entry - out[q]), 1)
            passed = pd.notna(r.g1) and round(100 * sg * (r.g1 - entry), 1) <= 0
            out["g1"], out["g1_passed"] = r.g1, int(passed)
            out["g1_pips"] = round(100 * sg * (r.g1 - entry), 1) if pd.notna(r.g1) else np.nan
            g2 = round(entry + sg * abs(r.H0 - r.L0), 3) if passed else np.nan
            out["g2"] = g2
            for q in STOPS:
                for g, tv in (("g1", np.nan if passed else r.g1), ("g2", g2)):
                    rr, ok = np.nan, 0
                    if pd.notna(tv):
                        ok, _, _, rr = picture_gate.check(sg, entry, out[q], tv)
                        rr = round(rr, 2)
                    out[f"rr_{q}_{g}"], out[f"ok2x_{q}_{g}"] = rr, int(ok)
        rows.append(out)
    df3 = pd.DataFrame(rows)
    ent = df3[df3.status == "entered"].sort_values(["s1_time_utc", "row"])
    key = ["side", "entry_time_utc"]
    df3.loc[ent.index, "also_dup"] = ent.duplicated(key, keep=False).astype(int)
    df3.loc[ent.index, "unique"] = (~ent.duplicated(key)).astype(int)
    for c in df3.columns:
        if c.startswith("ok2x") or c in ("retest_bars", "hours_from_s1", "retest_held_above_PL", "entry_beyond_sma75",
                                          "g1_passed", "also_dup", "unique"):
            df3[c] = df3[c].astype("Int64")
    return df3


def main():
    df = build(R.load_m1(), load_s1())
    with open(R.OUT / "dride3_entries.csv", "w") as f:
        f.write(HEADER)
        df.to_csv(f, index=False)
    u = df[df.unique == 1]
    print("n", len(df), df.status.value_counts().to_dict())
    print("unique entered", len(u), u.side.value_counts().to_dict(), "dup rows", int((df.also_dup == 1).sum()))
    for q in STOPS:
        print(q, "median", u[q + "_pips"].median(), "min", u[q + "_pips"].min(), "max", u[q + "_pips"].max(),
              "ok2x g1", int(u[f"ok2x_{q}_g1"].sum()), "ok2x g2", int(u[f"ok2x_{q}_g2"].sum()))
    print("g1 passed", int(u.g1_passed.sum()), "g1 blank", int(u.g1.isna().sum()),
          "held above PL", int(u.retest_held_above_PL.sum()), "hours med", u.hours_from_s1.median(),
          "depth q", u.retest_depth_pct.quantile([0, .25, .5, .75, 1]).tolist(), "depth blank",
          int(u.retest_depth_pct.isna().sum()), "dist20 med", u.entry_dist_from_sma20_pips.median())


if __name__ == "__main__":
    main()
