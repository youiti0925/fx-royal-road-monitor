"""round15: 目の判定(まとも/あやしい/おかしい)が付いた入りの、形の測れる特徴。
どの値も判断の足までの足だけで作る(measure には切った表しか渡さない)。勝ち負け・判断の後の値動きは計算しない。
使い方: python features.py   -> round15/features.csv, round15/tables.md, round15/all13.csv
"""
import os
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "code_round14"))
os.environ["TRIPLE2_CACHE"] = "/tmp/claude-0/s/297670254253/scratchpad/round15_cache"

import numpy as np
import pandas as pd
import finder as F
from common import atr, pivot_flags

OUT = ROOT / "round15"
MIDFREQ = {"L0": "1h", "L1": "15min", "L3": "5min"}
MID_K, WEEK_GAP = 3, pd.Timedelta("24h")
ATR = (F.params().atr_n, F.params().atr_simple)


def read(p):
    return pd.read_csv(p, encoding="utf-8-sig")


def measure(T, W, row, ladder):
    """T = 入る足(判断の足まで)、W = 波の足(判断の時までに閉じた物)。"""
    s = 1 if row.side == "long" else -1
    i, lo_i, now = int(row.i), int(row.low_i), pd.Timestamp(row.time)
    assert len(T) == i + 1 and T.end.iloc[-1] == now and W.end.iloc[-1] <= now
    o, c = s * T.o.values, s * T.c.values
    h = T.h.values if s > 0 else -T.l.values
    l = T.l.values if s > 0 else -T.h.values
    a = T.atr.values
    L, neck = l[lo_i], s * row.neck
    assert abs(L - s * row.low) < 2e-3, (ladder, row.time, L, row.low)
    r = {}
    r["hours_ext_to_entry"] = (now - pd.Timestamp(T.end.iloc[lo_i])) / pd.Timedelta("1h")
    r["bars_ext_to_entry"] = i - lo_i

    # 中くらいの足(入る足をまとめる。最後の1本はできかけのことがある)
    freq = MIDFREQ[ladder]
    g = T.groupby(T.t.dt.floor(freq), sort=True)
    M = pd.DataFrame({"o": g.o.first(), "h": g.h.max(), "l": g.l.min(), "c": g.c.last()})
    mt = M.index
    M = M.reset_index(drop=True)
    M["atr"] = atr(M, *ATR)
    mh = M.h.values if s > 0 else -M.l.values
    ml = M.l.values if s > 0 else -M.h.values
    closed = int((mt + pd.Timedelta(freq) <= now).sum())
    mL = mt.searchsorted(T.t.iloc[lo_i], side="right") - 1
    mw = mt.searchsorted(T.t.iloc[int(row.end_i)], side="right") - 1
    hi, low = pivot_flags(mh[:closed], ml[:closed], MID_K)       # 右に3本そろった物だけ
    highs = [j for j in np.nonzero(hi)[0] if mw < j <= mL]
    top_j = highs[-1] if highs else mw                           # 押しの最後の下げの始まり
    top = mh[top_j]
    for n in (3, 6, 12):
        first = max(mL - n + 1, 1)
        r[f"straight_range{n}_atr"] = (mh[first:mL + 1].max() - ml[first:mL + 1].min()) / M.atr.values[first - 1]
    part = np.minimum(mh[top_j:mL + 1], top) - np.maximum(ml[top_j:mL + 1], L)
    r["largest_bar_share"] = float(np.clip(part.max() / (top - L), 0, 1)) if top > L else np.nan
    r["mid_higher_low"] = int(any(low[j] and ml[j] > L for j in range(mL + 1, closed)))

    # 押しの最後の下げの長さ(入る足の本数)
    b = T.t.searchsorted(mt[top_j])
    e = T.t.searchsorted(mt[top_j] + pd.Timedelta(freq))
    top_i = b + int(np.argmax(h[b:e]))
    leg = max(lo_i - top_i, 1)
    r["final_leg_bars"] = leg
    t1 = int(row.test1_i) if "test1_i" in row.index and row.test1_i >= 0 else -1
    r["shape_span_bars"] = i - t1 if t1 >= 0 else np.nan
    r["span_over_leg"] = (i - t1) / leg if t1 >= 0 else np.nan

    r["wick_atr"] = (min(o[lo_i], c[lo_i]) - L) / a[lo_i - 1]
    bi = int(row.brk_i)
    r["break_bar_atr"] = (h[bi] - l[bi]) / a[bi - 1]
    r["entry_from_neck_atr"] = (s * row.entry - neck) / a[i]

    d = float(row.retrace)
    r["depth"] = d
    r["depth_group"] = ("端に触れただけ" if d <= 0.382 + 0.1 * 0.404 else "38.2-50" if d < 0.5
                        else "50-61.8" if d <= 0.618 else "61.8超")
    r["in_382_618"] = int(d <= 0.618)
    r["in_50_618"] = int(0.5 <= d <= 0.618)

    q = int(row.low2_i)
    side_low = lambda x: (l[x] - L) / (neck - L) if x >= 0 and x != lo_i and neck > L else np.nan
    r["right_test_height"] = side_low(q)
    r["left_test_height"] = side_low(t1)
    r["days_since_wave_end"] = (now - pd.Timestamp(T.t.iloc[int(row.end_i)])) / pd.Timedelta("1D")
    r["shape_height_wave_atr"] = (neck - L) / W.atr.iloc[-1]
    starts = np.nonzero(np.r_[True, np.diff(T.t.values) > WEEK_GAP.to_timedelta64()])[0]
    r["hours_since_week_open"] = (now - T.t.iloc[starts[-1]]) / pd.Timedelta("1h")
    return r


def features(bars, row, ladder):
    wave, entry = F.LADDERS[ladder][:2]
    now = pd.Timestamp(row.time)
    T = bars[entry].iloc[:int(row.i) + 1]
    W = bars[wave]
    return measure(T, W[W.end <= now], row, ladder)


def judged():
    """目の判定の行 -> 場面の行。"""
    out = []
    pics = {r: read(ROOT / f"round{r}" / "pictures.csv") for r in (12, 13, 14)}
    files = []
    e12 = read(ROOT / "round12/eye_check.csv")
    e13 = read(ROOT / "round13/eye_check.csv")
    e14 = read(ROOT / "round14/eye_check.csv")
    for src, e in ((12, e12), (13, e13), (14, e14)):
        for x in e.itertuples():
            rnd = int(getattr(x, "round", src))
            noh1 = rnd == 14 and x.version != "全部"
            p = pics[rnd]
            p = p[(p.ladder == x.ladder) & (p.number == x.picture_number)]
            if rnd == 14:
                p = p[(p.version != "all") if noh1 else (p.version == "all")]
            assert len(p) == 1, (src, rnd, x.ladder, x.picture_number, len(p))
            p = p.iloc[0]
            jst = str(pd.Timestamp(p.decision_utc) + pd.Timedelta("9h"))[:16]
            assert src == 12 or jst == x.time_japan, (jst, x.time_japan)
            side = "long" if p.side == "買い" else "short"
            f = f"round{rnd}/scenes_{x.ladder}{'_noH1' if noh1 else ''}.csv"
            sc = read(ROOT / f)
            m = sc[(sc.side == side) & (pd.to_datetime(sc.time) == pd.Timestamp(p.decision_utc))]
            assert len(m) == 1, (f, p.decision_utc, side, len(m))
            out.append((dict(judged_in=src, picture_round=rnd, ladder=x.ladder, picture_number=x.picture_number,
                             time_utc=str(pd.Timestamp(p.decision_utc)), side=side, verdict=x.verdict,
                             reason=x.reason, scene_file=f), m.iloc[0]))
    return out


def main():
    OUT.mkdir(exist_ok=True)
    P = F.params()
    bars = F.all_bars(P)
    rows = []
    for meta, row in judged():
        rows.append({**meta, **features(bars, row, meta["ladder"])})
    d = pd.DataFrame(rows)
    # 同じ入り(組・時刻・向き)は1つにする。後の回の目(きびしい)を使う
    key = ["ladder", "time_utc", "side"]
    d["n_judgements"] = d.groupby(key).verdict.transform("size")
    d["verdicts_differ"] = d.groupby(key).verdict.transform("nunique") > 1
    d["used"] = False
    d.loc[d.sort_values("judged_in", kind="stable").drop_duplicates(key, keep="last").index, "used"] = True
    d.round(4).to_csv(OUT / "features.csv", index=False, encoding="utf-8-sig")
    # 13回目の場面の全部(判定なし)の特徴。しきい値で何場面残るかを数えるだけ
    al = []
    for name in ("L0", "L1", "L3"):
        for _, row in read(ROOT / f"round13/scenes_{name}.csv").iterrows():
            al.append(dict(ladder=name, scene=row.scene, side=row.side, time_utc=row.time, **features(bars, row, name)))
    pd.DataFrame(al).round(4).to_csv(OUT / "all13.csv", index=False, encoding="utf-8-sig")
    u = d[d.used]
    print("rows", len(d), d.verdict.value_counts().to_dict())
    print("unique", len(u), u.verdict.value_counts().to_dict())
    print("duplicated keys with different verdicts", d[d.verdicts_differ].drop_duplicates(key).shape[0])


if __name__ == "__main__":
    main()
