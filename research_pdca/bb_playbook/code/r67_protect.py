"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない(AI の仮定の決まり)。
第 67 回:入って 2 時間後から損切りを動かす 4 通り(A 入値へ / B 5分の押し / C 半分 / D 60分平均)で、
1 回ずつどこで出たかを並べる表。合計・勝率は出さない。
  python -B research_pdca/bb_playbook/code/r67_protect.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
CODE = Path(__file__).resolve().parent
sys.path.insert(0, str(CODE))
from r53_stops import load, TAB                                              # noqa: E402
import numpy as np                                                           # noqa: E402
import pandas as pd                                                          # noqa: E402

MI = pd.Timedelta(minutes=1)
WAIT = 120 * MI
VAR = ("be", "sw", "half", "sma")
RULE = (
    "# experiment only / not traded / AI-assumed. No costs. One line per distinct entry (side+entry_utc+stop_price) of "
    "r61_path.csv with rr>=2 and alive_120=1. BUY uses Bid, SELL Ask. out_utc = open time of the 1m bar of the exit. "
    "All variants walk 1m bars opening at or after entry_utc+120m and before signal_utc+10 days (same life end and target "
    "as base); within a bar the stop is checked first, then the target; fill at the level. reason: stop=original stop, "
    "moved=moved stop, target, life_end=last close, sma. A be: at +120m, if pl_120>0 stop=entry price. B sw: 5m swing low "
    "(sell: high) = bar whose low is <= the 2 existing bars before and after; bar starts at/after entry_utc; known at the "
    "end of the 2nd bar after. At +120m the latest known swing, then each newly known one, sets stop = swing -/+ 1.0 pip "
    "only if tighter than the current stop AND behind the last 1m close (else ignored; counted in sw_ignored). C half: at "
    "+120m, if pl_120>0 stop=entry+pl_120/2; whenever a 1m bar makes a new best excursion since entry, from the next bar "
    "stop=entry+best/2, never loosens, same behind-last-close condition (counted in half_ignored); if pl_120<=0 the "
    "original stop stays for the whole life. D sma: first clock 60m bar ending at/after +120m whose close is below (sell: "
    "above) its own 20-bar SMA of 60m closes (same side, including that bar): exit at that close; original stop and target "
    "stay active.\n")


class Ctx:
    def __init__(self):
        m1 = load()
        self.T = m1.t.values
        self.px, self.m5, self.h1 = {}, {}, {}
        ix = m1.set_index("t")
        for sg, p in ((1, "Bid"), (-1, "Ask")):
            f = ix[[p + c for c in ("Open", "High", "Low", "Close")]].set_axis(list("ohlc"), axis=1)
            self.px[sg] = f
            for store, rule in ((self.m5, "5min"), (self.h1, "60min")):
                store[sg] = f.resample(rule).agg(dict(o="first", h="max", l="min", c="last")).dropna()
            self.h1[sg]["sma"] = self.h1[sg].c.rolling(20).mean()

    def at(self, ts):
        return int(np.searchsorted(self.T, np.datetime64(ts)))


def rows():
    d = pd.read_csv(TAB / "r61_path.csv", comment="#")
    r = pd.read_csv(TAB / "r59_entries.csv", comment="#", usecols=["row", "N", "attempt", "rr", "target_pips"])
    s = pd.read_csv(TAB / "r53_stops.csv", comment="#", usecols=["row", "N", "signal_utc"])
    d = d.merge(r[r.attempt >= 1], on=["row", "N", "attempt"], validate="one_to_one")
    d = d.merge(s, on=["row", "N"], validate="many_to_one")
    d = d[(d.alive_120 == 1) & (d.rr >= 2)].copy()
    d["t"] = pd.to_datetime(d.entry_utc)
    return d.sort_values(["t", "row"], kind="stable").drop_duplicates(["side", "entry_utc", "stop_price"])


def swings(c, sg, entry):
    """-> [(分かる時刻, 損切りの値段)] 入った後の 5 分足の押し安値(売りは戻り高値)。"""
    f = c.m5[sg]
    i = max(int(f.index.searchsorted(entry)), 2)
    v = (f.l if sg > 0 else f.h).values
    out = []
    end = min(len(f) - 2, int(f.index.searchsorted(entry + pd.Timedelta(days=12))))
    for k in range(i, end):
        w = v[k - 2:k + 3]
        if (v[k] <= w.min()) if sg > 0 else (v[k] >= w.max()):
            out.append((f.index[k + 2] + 5 * MI, round(float(v[k] - sg * 0.01), 5)))
    return out


def walk(c, q, name):
    """-> (out_utc, out_price, reason, [(時刻, 損切り)], 無視した回数)。name='base' は入りから。"""
    sg = 1 if q.side.lower() == "buy" else -1
    entry, end = q.t, pd.Timestamp(q.signal_utc) + pd.Timedelta(days=10)
    cp = entry + WAIT
    H, L, C = (c.px[sg][k].values for k in "hlc")
    i0, iend = c.at(entry if name == "base" else cp), c.at(end)
    stop, moved, ignored = float(q.stop_price), False, 0
    steps = [(entry, stop)]

    def move(level, when, i):
        """値段の後ろにあって、今より有利な時だけ動かす。"""
        nonlocal stop, moved, ignored
        if sg * (level - stop) <= 1e-9:
            return
        if sg * (C[i - 1] - level) <= 1e-9:
            ignored += 1
            return
        stop, moved = float(level), True
        steps.append((when, stop))

    if name == "be" and q.pl_120 > 0:
        move(q.entry_price, cp, i0)
    if name == "half" and q.pl_120 > 0:
        move(round(q.entry_price + sg * q.pl_120 / 200, 5), cp, i0)
    if name == "sw":
        sw = swings(c, sg, entry)
        n = sum(1 for when, _ in sw if when <= cp)
        if n:
            move(sw[n - 1][1], cp, i0)
    if name == "sma":
        h = c.h1[sg]
        ends = h.index + pd.Timedelta(hours=1)
        if cp in ends:
            b = h.iloc[ends.get_loc(cp)]
            if sg * (b.c - b.sma) < 0:
                return pd.Timestamp(c.T[i0 - 1]), float(b.c), "sma", steps, 0
        sma = h.sma.to_dict()
    past = c.at(entry)
    best = float(sg * ((H if sg > 0 else L)[past:i0].max() - q.entry_price)) if i0 > past else 0.0
    for i in range(i0, iend):
        t = pd.Timestamp(c.T[i])
        if name == "sw":
            while n < len(sw) and sw[n][0] <= t:
                move(sw[n][1], sw[n][0], i)
                n += 1
        if (L[i] <= stop) if sg > 0 else (H[i] >= stop):
            return t, stop, "moved" if moved else "stop", steps, ignored
        if (H[i] >= q.target) if sg > 0 else (L[i] <= q.target):
            return t, float(q.target), "target", steps, ignored
        if name == "half" and q.pl_120 > 0:
            fav = sg * ((H[i] if sg > 0 else L[i]) - q.entry_price)
            if fav > best + 1e-9:
                best = float(fav)
                if i + 1 < iend:
                    move(round(q.entry_price + sg * best / 2, 5), pd.Timestamp(c.T[i + 1]), i + 1)
        if name == "sma":
            hour = t.floor("60min")
            last = i + 1 >= len(c.T) or pd.Timestamp(c.T[i + 1]) >= hour + pd.Timedelta(hours=1)
            if last and hour + pd.Timedelta(hours=1) <= end and sg * (C[i] - sma[hour]) < 0:
                return t, float(C[i]), "sma", steps, ignored
    return pd.Timestamp(c.T[iend - 1]), float(C[iend - 1]), "life_end", steps, ignored


def main():
    c = Ctx()
    out = []
    for q in rows().itertuples(index=False):
        t, p, why, _, _ = walk(c, q, "base")
        assert t == pd.Timestamp(q.out_utc) and abs(p - q.out_price) < 2e-5 and why == q.reason, (q.row, q.N, t, p, why)
        r = {k: getattr(q, k) for k in ("row", "N", "attempt", "side", "entry_utc", "entry_price", "stop_price",
                                          "stop_pips", "target", "pl_120", "out_utc", "out_price", "reason")}
        for v in VAR:
            t, p, why, _, ig = walk(c, q, v)
            r[f"{v}_out_utc"], r[f"{v}_out_price"], r[f"{v}_reason"] = t, round(p, 5), why
            if v in ("sw", "half"):
                r[f"{v}_ignored"] = ig
        out.append(r)
    with open(TAB / "r67_protect.csv", "w", encoding="utf-8") as fh:
        fh.write(RULE)
        pd.DataFrame(out).to_csv(fh, index=False)
    print("lines", len(out), "pl_120>0", sum(r["pl_120"] > 0 for r in out))


if __name__ == "__main__":
    main()
