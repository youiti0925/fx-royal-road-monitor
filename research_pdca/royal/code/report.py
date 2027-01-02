"""python report.py -> out/tables_pooled.md, out/tables_per_pair.md, out/trades_royal.csv.gz"""
import json
import pickle

from grounds import *

B = {p: pickle.load(open(OUT / f"build_{p}.pkl", "rb")) for p in PAIRS}
ALL = pd.concat([B[p]["rows"] for p in PAIRS], ignore_index=True)
ALL.to_csv(OUT / "trades_royal.csv.gz", index=False)
LAST = max(B[p]["last"] for p in PAIRS)
MONTHS = {s: pd.period_range(a, min(b, LAST + D) - D, freq="M") for s, (a, b) in SPANS.items()}
NB = 5000
W = {s: np.random.default_rng([20261223, k]).multinomial(len(m), np.ones(len(m)) / len(m), NB).astype(float)
     for k, (s, m) in enumerate(MONTHS.items())}  # the same month draws for every cell of a period
CELLS = {"value": 0, "diff": 0, "dose": 0, "alt": 0}


def md(head, rows):
    return "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
                     + ["| " + " | ".join(map(str, r)) + " |" for r in rows])


def agg(t, period, R="R", pips="pips", tm="entry_time"):
    """month x (n, wins, sum R, sum win R, sum loss R)."""
    a = np.zeros((len(MONTHS[period]), 5))
    if len(t):
        m = MONTHS[period].get_indexer(pd.DatetimeIndex(t[tm]).to_period("M"))
        assert (m >= 0).all()
        r, w = t[R].values.astype(float), t[pips].values.astype(float) > 0
        np.add.at(a, m, np.c_[np.ones(len(t)), w, r, np.where(w, r, 0), np.where(w, 0, -r)])
    return a


def ci(x):
    x = x[np.isfinite(x)]
    return np.percentile(x, [2.5, 97.5]) if len(x) else (np.nan, np.nan)


def stats(t, period, **kw):
    a = agg(t, period, **kw)
    n, w, s, sw, sl = a.sum(0)
    if not n:
        return None
    b = W[period] @ a
    with np.errstate(all="ignore"):
        wr, mr = b[:, 1] / b[:, 0], b[:, 2] / b[:, 0]
        aw, al = sw / w if w else np.nan, sl / (n - w) if n > w else np.nan
    return {"n": int(n), "tm": n / len(MONTHS[period]), "wr": 100 * w / n, "wrci": 100 * np.array(ci(wr)),
            "be": 100 * al / (aw + al), "r": s / n, "rci": ci(mr), "boot": mr}


def diff(a, b, period, col="R"):
    sa, sb = stats(a, period), stats(b, period)
    if sa is None or sb is None:
        return None
    return sa["r"] - sb["r"], ci(sa["boot"] - sb["boot"])


def short(s):
    if s is None:
        return "0"
    return (f"{s['n']} ({s['tm']:.1f}) {s['wr']:.1f}[{s['wrci'][0]:.0f},{s['wrci'][1]:.0f}] / {s['be']:.1f} "
            f"{s['r']:+.3f}[{s['rci'][0]:+.2f},{s['rci'][1]:+.2f}]")


# name, column, "with" value, "against" value
GROUNDS = [("G1 H4 Dow", "G1_h4", "with", "against"), ("G1 D1 Dow", "G1_d1", "with", "against"),
           ("G1 both", "G1_both", "with", "against"), ("G2 composite", "G2", "with", "against"),
           ("G2 vs SMA20", "G2_sma20", "with", "against"), ("G2 vs SMA75", "G2_sma75", "with", "against"),
           ("G2 SMA20 slope", "G2_slope", "with", "against"), ("G3 broke watched level", "G3_broke", "yes", "no"),
           ("G3 room>=1R", "G3_room", "room", "blocked"), ("G3 room (incl PD/PW) [info]", "G3_room_all", "room", "blocked"),
           ("G4 trendline supports", "G4_line", "supports", "opposes"), ("G4 broke opposing line", "G4_broke", "yes", "no"),
           ("G5 pattern with", "G5", "with", "against"), ("G8 round clear", "G8_round", "clear", "blocked"),
           ("G8 no event 4h", "G8_event", "no", "yes"), ("G8 not blocked", "G8", "clear", "blocked")]


def split(t, col, a):
    x = t[t[col] != "unknown"] if col == "G8_event" else t
    return x[x[col] == a], x[x[col] != a]


def diffs(T, col, a, ag):
    """per period: (pooled diff, ci), {pair: diff}, pooled with-minus-against."""
    out = {}
    for per in SPANS:
        t = T[T.period == per]
        A, Bx = split(t, col, a)
        pp = {}
        for p in PAIRS:
            d = diff(A[A.pair == p], Bx[Bx.pair == p], per)
            pp[p] = None if d is None else d[0]
            CELLS["diff"] += 1
        out[per] = (diff(A, Bx, per), pp, diff(A, t[t[col] == ag], per))
        CELLS["diff"] += 2
    return out


def pos(pp):
    v = [x for x in pp.values() if x is not None]
    return f"{sum(x > 0 for x in v)}/{len(v)}"


def cell(d):
    pooled, pp, _ = d
    return "n/a" if pooled is None else f"{pooled[0]:+.3f}[{pooled[1][0]:+.2f},{pooled[1][1]:+.2f}] {pos(pp)}"


def holds(d, k=0):
    tr, te = d["TRAIN"], d["TEST"]
    if tr[0] is None or te[0] is None:
        return "n/a"
    n = lambda pp: sum(x > 0 for x in pp.values() if x is not None)
    return "YES" if n(tr[1]) >= 4 and te[0][0] > 0 and n(te[1]) >= 3 else "no"


pooled, perpair = [], []
for rule in RULES:
    T = ALL[ALL.rule == rule]
    drows, vrows, prow, pdiff = [], [], [], []
    base = [["ALL (no ground)", ""] + [short(stats(T[T.period == p], p)) for p in SPANS]]
    for name, col, a, ag in GROUNDS:
        d = diffs(T, col, a, ag)
        drows.append([name, f"{a} vs not-{a}"] + [cell(d[p]) for p in SPANS] + [holds(d)]
                     + ["n/a" if d[p][2] is None else f"{d[p][2][0]:+.3f}[{d[p][2][1][0]:+.2f},{d[p][2][1][1]:+.2f}]"
                        for p in SPANS])
        for p in PAIRS:
            pdiff.append([name, p] + ["n/a" if d[s][1][p] is None else f"{d[s][1][p]:+.3f}" for s in SPANS])
        vals = [v for v in [a, ag, "mixed", "both", "none", "unknown"] if (T[col] == v).any()]
        for v in dict.fromkeys(vals):
            row = [name, v]
            for per in SPANS:
                t = T[(T.period == per) & (T[col] == v)]
                row.append(short(stats(t, per)))
                CELLS["value"] += 1
                for p in PAIRS:
                    prow.append([name, v, p, per, short(stats(t[t.pair == p], per))])
                    CELLS["value"] += 1
            vrows.append(row)
    # G9
    dose, pdose = [], []
    bins = [("0-1", 0, 1), ("2", 2, 2), ("3", 3, 3), ("4", 4, 4), ("5+", 5, 9)]
    for lab, lo, hi in bins:
        row = [lab]
        for per in SPANS:
            t = T[(T.period == per) & T.G9.between(lo, hi)]
            row.append(short(stats(t, per)))
            CELLS["dose"] += 1
            for p in PAIRS:
                pdose.append([lab, p, per, short(stats(t[t.pair == p], per))])
                CELLS["dose"] += 1
        dose.append(row)

    def slope(t, per):
        m = MONTHS[per].get_indexer(pd.DatetimeIndex(t.entry_time).to_period("M"))
        a = np.zeros((len(MONTHS[per]), 5))
        x, y = t.G9.values.astype(float), t.R.values
        np.add.at(a, m, np.c_[np.ones(len(t)), x, y, x * x, x * y])
        f = lambda s: (s[..., 0] * s[..., 4] - s[..., 1] * s[..., 2]) / (s[..., 0] * s[..., 3] - s[..., 1] ** 2)
        with np.errstate(all="ignore"):
            return f(a.sum(0)), ci(f(W[per] @ a))
    row = ["slope R per +1"]
    for per in SPANS:
        t = T[T.period == per]
        v, c = slope(t, per)
        k = sum(slope(t[t.pair == p], per)[0] > 0 for p in PAIRS)
        row.append(f"{v:+.3f}[{c[0]:+.3f},{c[1]:+.3f}] pairs>0 {k}/5")
        CELLS["dose"] += 6
    dose.append(row)
    high = T.assign(hi=np.where(T.G9 >= 4, "y", "n"))
    hd = diffs(high, "hi", "y", "n")
    dose.append(["(>=4) - (<=3) [info]"] + [cell(hd[p]) for p in SPANS])

    # G6 / G7
    alt, share, matched, palt = [], [], [], []

    def variant(t, key):
        x = t[t[f"{key}_why"] == ""]
        return x.assign(R=x[f"{key}_R"].astype(float), pips=x[f"{key}_pips"].astype(float),
                        entry_time=pd.to_datetime(x[f"{key}_entry_time"]), exit_time=pd.to_datetime(x[f"{key}_exit_time"]))

    def full(x, per):
        s = stats(x, per)
        if s is None:
            return ["0"] + ["-"] * 7
        eq = np.r_[0, x.sort_values(["exit_time", "entry_time"], kind="stable").R.cumsum().values]
        mr = x.groupby(x.entry_time.dt.to_period("M")).R.sum().reindex(MONTHS[per], fill_value=0)
        return [s["n"], f"{s['tm']:.1f}", f"{s['wr']:.1f}[{s['wrci'][0]:.1f},{s['wrci'][1]:.1f}]", f"{s['be']:.1f}",
                f"{s['r']:+.3f}[{s['rci'][0]:+.3f},{s['rci'][1]:+.3f}]", f"{x.R.sum():+.1f}",
                f"{(np.maximum.accumulate(eq) - eq).max():.1f}", f"{mr.min():+.1f} ({mr.idxmin()})"]
    for lab, key in (("immediate 1R", None), ("G6 retest 1R", "g6_1R"), ("G7 M15 1R", "g7_1R"), ("G7 M15 2R", "g7_2R")):
        for per in SPANS:
            t = T[T.period == per]
            x = t if key is None else variant(t, key)
            extra = ["", ""]
            if key:
                d = diff(x, t, per)
                k = [diff(x[x.pair == p], t[t.pair == p], per) for p in PAIRS]
                extra = [f"{d[0]:+.3f}[{d[1][0]:+.2f},{d[1][1]:+.2f}]", f"{sum(z is not None and z[0] > 0 for z in k)}/5"]
            alt.append([lab, per] + full(x, per) + extra)
            CELLS["alt"] += 1
            for p in PAIRS:
                palt.append([lab, per, p] + full(x[x.pair == p], per))
                CELLS["alt"] += 1
    for key, lab in (("g6_1R", "G6"), ("g7_1R", "G7")):
        for per in SPANS:
            t = T[T.period == per]
            no, yes = t[t[f"{key}_why"] == "no_setup"], t[t[f"{key}_why"] == ""]
            late = len(t) - len(no) - len(yes)
            share.append([lab, per, len(t), f"{len(no)} ({100 * len(no) / len(t):.1f}%)", late,
                          short(stats(no, per)), short(stats(yes, per)), short(stats(variant(t, key), per))])
            CELLS["alt"] += 3
    pooled.append(f"## Rule: {rule}\n\n### Baseline (same cell format: n (trades/month) win%[95] / break-even% meanR[95])\n\n"
                  + md(["", ""] + list(SPANS), base)
                  + "\n\n### A. Difference in mean R, WITH minus rest [95] and pairs with positive sign; holds; WITH minus AGAINST only\n\n"
                  + md(["ground", "comparison", "TRAIN", "TEST", "LATE", "holds", "vs against TRAIN", "vs against TEST",
                        "vs against LATE"], drows)
                  + "\n\n### B. Every value: n (trades/month, 5 pairs) win%[95] / break-even% meanR[95]\n\n"
                  + md(["ground", "value"] + list(SPANS), vrows)
                  + "\n\n### C. G9 confluence count\n\n" + md(["count"] + list(SPANS), dose)
                  + "\n\n### D. Alternative entries, five-pair portfolio (equal 1R risk)\n\n"
                  + md(["entry", "period", "n", "tr/mo", "win%[95]", "BE%", "mean R[95]", "total R", "maxDD R",
                        "worst month R", "mean R minus immediate[95]", "pairs>0"], alt)
                  + "\n\n### E. Signals with / without the variant setup (immediate-entry results of each group, then the variant)\n\n"
                  + md(["variant", "period", "signals", "never set up", "set up but skipped (deadline etc.)",
                        "immediate, never set up", "immediate, set up and entered", "variant entry"], share))
    perpair.append(f"## Rule: {rule}\n\n### Difference WITH minus rest in mean R, per pair\n\n"
                   + md(["ground", "pair"] + list(SPANS), pdiff)
                   + "\n\n### Values per pair\n\n" + md(["ground", "value", "pair", "period", "stats"], prow)
                   + "\n\n### G9 per pair\n\n" + md(["count", "pair", "period", "stats"], pdose)
                   + "\n\n### Alternative entries per pair\n\n"
                   + md(["entry", "period", "pair", "n", "tr/mo", "win%[95]", "BE%", "mean R[95]", "total R", "maxDD R",
                         "worst month R"], palt))

pre = {p: json.load(open(OUT / f"prefix_{p}.json")) for p in PAIRS}
keys = list(pre["EURUSD"]["res"])
prows = [[k] + [f"{pre[p]['res'][k][0]}/{pre[p]['res'][k][1]}" for p in PAIRS]
         + [" ".join(f"{v}:{sum(pre[p]['values'].get(k, {}).get(v, 0) for p in PAIRS)}"
                     for v in sorted({v for p in PAIRS for v in pre[p]["values"].get(k, {})}))] for k in keys]
ptab = "### Prefix test (matches / tested; values covered)\n\n" + md(["item"] + PAIRS + ["values tested"], prows)
cells = f"Cells: {CELLS}, total {sum(CELLS.values())}. Months per period: " + str({k: len(v) for k, v in MONTHS.items()})
(OUT / "tables_pooled.md").write_text(ptab + "\n\n" + cells + "\n\n" + "\n\n".join(pooled) + "\n")
(OUT / "tables_per_pair.md").write_text("\n\n".join(perpair) + "\n")
print(cells, LAST)
