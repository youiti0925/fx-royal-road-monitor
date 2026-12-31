"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない(AI の仮定の決まり)。
第 71 回:r68_all の 152 回に、入る前に終わった 5 分足だけで「反転の形」を判定する列を付ける。
結果の列は読まない。行は減らさない。止める条件ではない。
  python -B research_pdca/bb_playbook/code/r71_turn.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
CODE = Path(__file__).resolve().parent
sys.path.insert(0, str(CODE))
import r69_cols as K                                                         # noqa: E402
import numpy as np                                                           # noqa: E402
import pandas as pd                                                          # noqa: E402

TAB, MI = K.TAB, K.MI
SPAN = pd.Timedelta(hours=6)
TOL_ATR, ATR_N, HALF = 0.5, 14, 0.5
NOTE = (
    "# experiment only / not traded / AI-assumed. Information only (not a filter). All rows of r68_all.csv; result columns "
    "are not read. Only 5m bars that are closed at or before entry_utc. BUY = Bid lows; SELL = Ask highs (mirrored; "
    "'trough' means swing high for SELL). window = 5m bars starting in [entry_utc-6h, entry_utc). trough(n) = bar in the "
    "window with low < the n bars before and <= the n bars after (all n after bars closed before entry). lowest = first "
    "bar with the lowest low of the window.\n"
    "# turn_a: the last trough(2) after the lowest bar exists and its low is above the lowest. turn_b: same with trough(3). "
    "turn_c: turn_a, or the last trough(2) P2 and the lowest earlier trough(2) P1 differ by <= 0.5*ATR and no low in the "
    "window is below min(P1,P2)-0.5*ATR (ATR = mean true range of the last 14 closed 5m bars). turn_d: turn_a and "
    "(entry_price - last trough) >= 0.5*(entry_price - lowest) (mirrored for SELL).\n"
    "# x_first_* = the lowest bar (turn_c by double: P1), x_last_* = the last trough (empty if none); prices are real "
    "prices; times are bar start UTC.\n")


def troughs(lo, start, n):
    """lo[start:] の中の谷。後ろ n 本まで配列の中(=入る前に終わった足)にある物だけ。"""
    return [k for k in range(max(start, n), len(lo) - n)
            if lo[k] < lo[k - n:k].min() and lo[k] <= lo[k + 1:k + n + 1].min()]


def higher(lo, start, n):
    """-> (yes, 一番低い足, その後の最後の谷 or None)。"""
    low = start + int(np.argmin(lo[start:]))
    after = [k for k in troughs(lo, start, n) if k > low]
    last = after[-1] if after else None
    return last is not None and lo[last] > lo[low] + 1e-9, low, last


def judge(f, t, sg, entry):
    """f: その側の 5 分足(全体)。t より前に終わった足だけを切り出して判定。"""
    f = f.iloc[:int(f.index.searchsorted(t - 5 * MI, side="right"))]
    assert f.index[-1] + 5 * MI <= t
    f = f.iloc[-200:]
    start = int(f.index.searchsorted(t - SPAN))
    assert start >= ATR_N and start < len(f)
    lo = f.l.values if sg > 0 else -f.h.values
    hi = f.h.values if sg > 0 else -f.l.values
    c = sg * f.c.values
    tr = np.maximum(hi[1:], c[:-1]) - np.minimum(lo[1:], c[:-1])
    atr = tr[-ATR_N:].mean()
    res = {}
    for name, n in (("a", 2), ("b", 3)):
        res[name] = higher(lo, start, n)
    ya, low, last = res["a"]
    yes_c, first_c, last_c = res["a"]
    p = troughs(lo, start, 2)
    if not ya and len(p) >= 2:
        p2 = p[-1]
        p1 = min(p[:-1], key=lambda k: lo[k])
        tol = TOL_ATR * atr
        if abs(lo[p2] - lo[p1]) <= tol + 1e-9 and lo[start:].min() >= min(lo[p1], lo[p2]) - tol - 1e-9:
            yes_c, first_c, last_c = True, p1, p2
    res["c"] = (yes_c, first_c, last_c)
    e = sg * entry
    res["d"] = (ya and e - lo[last] >= HALF * (e - lo[low]) - 1e-9, low, last)

    out = dict(bars=len(f) - start, atr5_pips=round(atr * 100, 1))
    for name in "abcd":
        yes, first, lst = res[name]
        out[f"turn_{name}"] = "yes" if yes else "no"
        for tag, k in (("first", first), ("last", lst)):
            out[f"{name}_{tag}_utc"] = "" if k is None else str(f.index[k])
            out[f"{name}_{tag}_price"] = "" if k is None else round(float(sg * lo[k]), 3)
    return out


def eye():
    """設計者の目の答え(伏せた絵 96 枚)。turn の列だけ読む。"""
    out = []
    for n in (69, 70):
        look = pd.read_csv(TAB / f"LOOK_R{n}_BLIND_BY_DESIGNER.csv", comment="#", usecols=["name", "turn"])
        key = pd.read_csv(TAB / f"r{n}_key.csv", comment="#")
        out.append(key.merge(look, on="name", validate="one_to_one"))
    return pd.concat(out, ignore_index=True)


def main():
    c = K.R.Ctx()
    d = K.table()
    rows = []
    for q in d.itertuples(index=False):
        sg = 1 if q.side.lower() == "buy" else -1
        r = {k: getattr(q, k) for k in K.KEYS}
        r.update(judge(c.m5[sg], q.t, sg, q.entry_price))
        rows.append(r)
    res = pd.DataFrame(rows)
    assert len(res) == len(d) == 152
    with open(TAB / "r71_turn.csv", "w", encoding="utf-8") as fh:
        fh.write(NOTE)
        res.to_csv(fh, index=False)
    m = eye().merge(res, on=K.KEYS, validate="one_to_one")
    assert len(m) == 96
    print("rows", len(res), "eye", len(m), m.turn.value_counts().to_dict(), "bars min", res.bars.min())
    for x in "abcd":
        v = [int(((m.turn == a) & (m[f"turn_{x}"] == b)).sum()) for a in ("yes", "no") for b in ("yes", "no")]
        print(f"turn_{x}", "yy/yn/ny/nn", v, "match", v[0] + v[3], "all152_yes", int((res[f"turn_{x}"] == "yes").sum()))
    print("minute%5 != 0:", int(((d.t.dt.minute % 5 != 0) | (d.t.dt.second != 0)).sum()))


if __name__ == "__main__":
    main()
