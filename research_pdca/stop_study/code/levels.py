"""Per entry: the signal-time facts and the price of every stop placement (no outcomes)."""
from lib import *


def main():
    w = W(); mk = w.mk
    d = pd.concat([pd.read_pickle(SCR / f"e{k}.pkl") for k in (1, 2)], ignore_index=True)
    rows = []
    cache = {}
    for r in d.itertuples():
        htf, ltf = r.ladder.split(">")
        s = 1 if r.side == "long" else -1
        if (htf, ltf, s) not in cache:
            H, L = D.mirror(mk.bars(htf), s), D.mirror(mk.bars(ltf), s)
            cache[htf, ltf, s] = (H, L, D.pivots(H.h, H.l, S.P["kd"])[1])
        H, L, hpl = cache[htf, ltf, s]
        e, top, low = int(r.i), int(r.top_i), int(r.low_i)
        assert L.end[e] == np.datetime64(r.time, "ns")
        a, ref, neck = L.a[e], L.c[e], s * r.line
        spread = mk.spread_at(L.end[e])
        k = 5
        if r.method == "reversal":
            R = int(r.p_R)
            if r.pattern == "IHS":
                sref, behind, head = L.l[R], "right shoulder", L.l[int(r.p_Hd)]
            else:
                A = int(r.p_A)
                sref = min(L.l[A], L.l[R]); head = sref
                behind = "lower of 2 bottoms: " + ("2nd (last)" if L.l[R] <= L.l[A] else "1st")
            height = s * (r.target_height - r.line)
        else:
            sref = min(L.l[low], neck); head = sref
            behind = "line: pullback low" if L.l[low] < neck else "line: the line itself"
            height = np.nan
        cur = sref - 0.5 * a
        assert abs(cur - s * r.stop) < 2e-5, (cur, s * r.stop)
        j = int(np.searchsorted(H.end, L.end[e], side="right") - 1)
        conf = hpl[hpl + k <= j]
        below = conf[H.l[conf] < ref]
        lv = dict(cur=cur, head=head - 0.5 * a, neck1=neck - a, neck15=neck - 1.5 * a, neck2=neck - 2 * a,
                  buf05=cur - 0.5 * (a + spread), buf1=cur - (a + spread), close=sref,
                  askfix=cur - (spread if s < 0 else 0))
        lv["htf"] = H.l[below[-1]] - 0.5 * a if len(below) else np.nan
        own = int(np.searchsorted(H.t, L.t[top], side="right") - 1)
        x = int(np.searchsorted(L.t, H.end[j]))
        tail = L.l[x:top + 1].min() if own > j and x <= top else np.inf
        before = conf[conf < own]
        peak = L.h[top]
        lv["fib786"] = np.nan
        if len(before):
            base = min(H.l[before[-1]:min(own, j) + 1].min(), tail)
            if peak > base:
                lv["fib786"] = peak - 0.786 * (peak - base) - 0.5 * a
        row = dict(ladder=r.ladder, tf=ltf, side=r.side, s=s, time=r.time, etype=r.etype, pattern=r.pattern, method=r.method,
                   e=e, ref=s * ref, target=r.target, atr=a, spread=spread, height=height, behind=behind,
                   neck=r.line, year=1 if r.time < MID else 2)
        for n in ALTS:
            v = lv[n]
            ok = v == v and v < ref
            row["fb_" + n] = int(not ok)
            row["lv_" + n] = s * (v if ok else (cur))
        rows.append(row)
    out = pd.DataFrame(rows)
    out.to_pickle(SCR / "levels.pkl")
    print(out.groupby(["ladder", "year"]).size())
    print(out[[f"fb_{n}" for n in ALTS]].sum())
    # agreement with the earlier lists
    for f, y in (("experiment_1y/tables/entries_big_window.csv", 1), ("experiment_1y/tables/entries_small_window.csv", 1),
                 ("confirm_2023/tables/entries.csv", 2)):
        o = pd.read_csv(ROOT / "research_pdca" / f, encoding="utf-8-sig", parse_dates=["time"])
        if "source" in o:
            o = o[o.source.str.startswith("元の一覧")]
        o = o.sort_values("time", kind="stable").drop_duplicates(["ladder", "side", "opp"])
        key = lambda x: set(zip(x.ladder, x.side, x.time, x.entry.round(3), x.stop.round(4)))
        n = d[d.ladder.isin(o.ladder.unique()) & ((d.time < MID) == (y == 1))]
        print(f, len(key(o)), "new", len(key(n)), "same", len(key(o) & key(n)))


main()
