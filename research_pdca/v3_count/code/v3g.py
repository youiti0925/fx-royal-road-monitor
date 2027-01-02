"""v3_count STEP 1 (実験; observation only): v3 entry code + G1 "first break only" (PREREG). NO outcome: nothing after the entry minute is read for the tables.
python -B code/v3g.py   -> tables/{entries,dropped,funnel,frequency}.csv
v3 is imported unchanged; only `flips` is replaced by a copy with G1. AI assumptions: ../README.md."""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import conditions_gate                                    # noqa: E402
BANNER = conditions_gate.require(HERE)
sys.path.append(str(ROOT / "research_pdca/v3/code"))
import v3                                                 # noqa: E402  (read only)
from v3 import np, pd, JST, Z, DTF, LTF, dow, upper, items   # noqa: E402

GROUPS = (("BIG", "flip"), ("BIG", "pattern"), ("SMALL", "flip"), ("SMALL", "pattern"))
TOUCH_DAYS = 10      # AI (K36): look back at most 10 trading days before the break
TOUCH_APART = 3      # AI (K36): two touches need 3 line-timeframe bars between them and a bar that left the zone


def flips(c, size):
    """copy of v3.flips plus G1: no M5 close beyond the line (break direction) between the swing confirmation and the break bar."""
    d = c.d; out = []; fun = dict(swings=0, undecided_retraced=0, broke_with_direction=0, legdir=0, noleg=0, nopull=0, not_in_pullback=0, g1_lines=0)
    cl, op, a = d.c, d.o, d.a
    for tf in LTF[size]:
        x = c.X[tf]; he = x.end.values.astype("datetime64[ns]")
        T, B = dow.pivots(x)
        for sg, S, price in ((1, T, x.h.values), (-1, B, x.l.values)):
            for q in sorted(S):
                if q + 5 >= len(x): continue
                fun["swings"] += 1
                known = int(np.searchsorted(d.end["M5"], he[q + 5], "right")) - 1
                line = float(price[q])
                a0, z = known + 1, min(known + 1 + 2000, d.n - 1)
                if a0 >= z: continue
                thr = sg * line + .3 * a[a0:z]
                hit = (sg * cl[a0:z] >= thr) & (sg * (cl[a0:z] - op[a0:z]) > 0) & (sg * (cl[a0 + 1:z + 1] - cl[a0:z]) > 0) \
                    & (sg * cl[a0 - 1:z - 1] < thr)
                w = np.flatnonzero(hit)
                if not len(w): continue
                i = a0 + int(w[0])
                why = c.side(DTF[size], i + 1)
                if why[0] != sg:
                    fun["undecided_retraced"] += why[0] == 0 and why[2] == sg
                    continue
                fun["broke_with_direction"] += 1
                g = c.flow(size, sg, i)
                if isinstance(g, str): fun[g] += 1; continue
                if not (he[q] > d.end["M5"][g["fbar"]] and sg * (g["F"] - line) > 0 and sg * (line - g["S"]) > 0):
                    fun["not_in_pullback"] += 1; continue
                r = dict(size=size, type="flip", kind="flip", sg=sg, line=round(line, 3), line_tf=tf, q=int(q), brk=i, known=known, F=g["F"], S=g["S"],
                         pb=g["pb"], leg=g["leg"], fbar=g["fbar"], height=None, pts=None)
                early = a0 + np.flatnonzero(sg * cl[a0:i] > sg * line + 1e-9)          # G1
                r["g1_closes"] = int(len(early)); r["g1_first"] = int(early[0]) if len(early) else -1
                v3.follow(c, r)
                if len(early):
                    fun["g1_lines"] += 1
                    r["drop_without_g1"] = r["drop"]
                    r["drop"] = "G1" if r["drop"] == "" else "G1_other"
                out.append(r)
    return out, fun


v3.flips = flips


def run(m1, asof, only=None):
    return v3.run(m1, asof, only)


def load():
    return v3.v2.load()


def touches(c, r):
    """K36: separate times the line held as resistance (buy) / support (sell) before the break, on the line's own bars
    (patterns: neck line, M15 bars). -> list of bar times (JST start) of the touches."""
    d, sg = c.d, r["sg"]; tf = r["line_tf"] if r["line_tf"] != "M5" else "M15"
    x = c.X[tf]; he = x.end.values.astype("datetime64[ns]")
    z = int(np.searchsorted(he, d.end["M5"][r["brk"] - 1], "right"))             # bars closed before the break bar
    per_day = 24 if tf == "H1" else 96
    a = max(0, z - TOUCH_DAYS * per_day)
    ext = sg * (x.h if sg > 0 else x.l).values[a:z]; close = sg * x.c.values[a:z]; L = sg * r["line"]
    beyond = np.flatnonzero(close > L + 1e-9)
    start = int(beyond[-1]) + 1 if len(beyond) else 0                              # only since price last closed beyond it
    out = []; last = None; left = True
    for k in range(start, len(ext)):
        if L - Z - 1e-9 <= ext[k] <= L + Z + 1e-9:
            if last is None or (left and k - last > TOUCH_APART): out.append(k)
            last = k; left = False
        elif ext[k] < L - Z: left = True
    return [x.t.iat[a + k] for k in out]


def session(jst):
    h = jst.hour                                                                   # AI: JST, no summer time
    return "Tokyo" if 7 <= h < 16 else "London" if 16 <= h < 22 else "NY"


def rr_band(rr):
    return "<2" if rr < 2 else "2-3" if rr < 3 else "3-5" if rr < 5 else "5+"


def rel(state, sg):
    return "same" if state == sg else "opposite" if state == -sg else "none"


def fact_row(c, r):
    """one table row: the order (stored entry/stop/targets) and every recorded fact known at the entry."""
    d, sg = c.d, r["sg"]
    x = v3.records(c, r); k = r["sign_bar"]
    jst = r["time_utc"] + JST
    cand = x["cand"]; n47, n49, n50 = x["k47"]["n"], x["k49"]["n"], x["k50"]["n"]
    w = x["walls"]["level_atr_H1"]; tc = touches(c, r); dtf = DTF[r["size"]]
    k13 = {q: x["k13"][q] for q in ("W", "D", "H4", "H1")}
    word = {"上": 1, "下": -1}
    o = dict(size=r["size"], type=r["type"], kind=r["kind"], line_tf=r["line_tf"], side="buy" if sg > 0 else "sell",
             time_utc=str(r["time_utc"])[:19], time_jst=str(jst)[:16], break_jst=str(pd.Timestamp(d.end["M5"][r["brk"]]) + JST)[:16],
             line=r["line"], entry=r["entry"], stop=r["stop"], target1=r["target1"], flow=r["flow"], stop_pips=r["stop_pips"], t1_pips=r["t1_pips"],
             rr=r["rr"], spread_pips=r["spread_pips"], dist_line_pips=r["dist_line_pips"],
             K36_touches=len(tc), K36_held2=int(len(tc) >= 2),
             K28_break_ok=int(sg * (d.c[r["brk"]] - r["line"]) >= .3 * d.a[r["brk"]] - 1e-9 and sg * (d.c[r["brk"] + 1] - d.c[r["brk"]]) > 0),
             K28_break_atr=round(float(sg * (d.c[r["brk"]] - r["line"]) / d.a[r["brk"]]), 2),
             K41_named_reversal=int(items.reversal_candle(cand, sg)), K41_names="/".join(cand["names"]), K41_body_atr=round(cand["body"], 2),
             K42_confirm=int(x["k42"]), K31_depth_pct=x["depth"],
             K31_band="<38.2" if x["depth"] < 38.2 else "38.2-61.8" if x["depth"] <= 61.8 else ">61.8",
             K09_zone=x["k09"]["value"], K10_wall_atr_h1="" if w is None else w, K10_wall_within3=int(w is not None and w <= 3))
    for q in ("W", "D", "H4", "H1"):
        o[f"K13_{q}"] = k13[q]; o[f"K13_{q}_rel"] = rel(word.get(k13[q], 0), sg)
    o.update(K45=x["k45"]["value"], K47_agree=n47["賛成"], K47_against=n47["反対"], K47_unknown=n47["不明"], K49_count=n49["数"],
             K50_count=sum(v == "○" for v in n50["質問"].values()), K50_judge=x["k50"]["value"],
             dir_owner_W=x["dirs"]["W"], dir_owner_D=x["dirs"]["D"], dir_owner_H4=x["dirs"]["H4"], dir_owner_H1=x["dirs"]["H1"],
             dir_owner=rel(x["dirs"][dtf], sg), weekly_warmup=rel(x["dirs"]["W"], sg), session=session(jst), rr_band=rr_band(r["rr"]))
    return o


def pick_dropped(res):
    """entries dropped by K08, RR < 2 (G1-passing lines) and by G1 (lines that would otherwise enter). One per (reason, size, side, minute);
    a minute already entered in the same size is not repeated."""
    kept = {(r["size"], r["sg"], r["km"]) for L, _ in res.values() for r in L if r["drop"] == ""}
    out, dup = {}, dict(K08=0, rr=0, G1=0)
    for why in ("K08", "rr", "G1"):
        P = [r for g in GROUPS for r in res[g][0] if r["drop"] == why]
        P.sort(key=lambda r: (r["km"], r["sg"], r["size"], r["line_tf"] != "H1", r["brk"], r["q"]))
        seen = set(); out[why] = []
        for r in P:
            key = (r["size"], r["sg"], r["km"])
            if key in seen or key in kept: dup[why] += 1; continue
            seen.add(key); out[why].append(r)
    return out, dup


def entries(res):
    """kept entries in the ALL counting order: BIG flip, BIG pattern, SMALL flip, SMALL pattern."""
    return [r for g in GROUPS for r in sorted([r for r in res[g][0] if r["drop"] == ""], key=lambda r: (r["km"], r["sg"]))]


ORDER = [w for w in v3.ORDER] + ["G1", "G1_other"]


def save(name, df):
    with open(HERE / "tables" / name, "w", encoding="utf-8") as f:
        f.write(f"# {BANNER}\n# 実験。結果(勝ち負け)は計算していない。観測専用 / READY通知不可 / 売買未使用。\n")
        df.to_csv(f, index=False)


def main():
    m1 = load()
    c, res = run(m1, m1.t.iloc[-1] + pd.Timedelta("1min"))
    E, seen = [], set()
    for r in entries(res):
        o = fact_row(c, r); o["in_all"] = int((r["km"], r["sg"]) not in seen); seen.add((r["km"], r["sg"])); E.append(o)
    D, dup = pick_dropped(res); R = []
    for why, L in D.items():
        seen = set()
        for r in L:
            o = fact_row(c, r); o["in_all"] = int((r["km"], r["sg"]) not in seen); seen.add((r["km"], r["sg"]))
            why_text = dict(K08="K08 上の足の波が逆", rr="RR 2.0 未満",
                            G1=f"G1 抜ける前に5分足の終値が線の先に{r.get('g1_closes', 0)}本出ていた")[why]
            R.append(dict(drop=why, drop_reason=why_text, **o))
    E, R = pd.DataFrame(E), pd.DataFrame(R)
    save("entries.csv", E); save("dropped.csv", R)
    fun = []
    for (size, typ), (L, f) in res.items():
        r = dict(size=size, type=typ, **f, followed=len(L))
        for w in ORDER: r[f"drop_{w}"] = sum(q["drop"] == w for q in L)
        r["entries"] = sum(q["drop"] == "" for q in L)
        fun.append(r)
    fun = pd.DataFrame(fun); save("funnel.csv", fun)
    freq = []
    span = {"year1": ("2022-02-11", "2023-02-01"), "year2": ("2023-02-01", "2024-02-01"), "both": ("2022-02-11", "2024-02-01")}
    jutc = pd.to_datetime(E.time_utc)
    for g, mask in (("BIG", E["size"] == "BIG"), ("SMALL", E["size"] == "SMALL"), ("ALL", E.in_all == 1),
                    *((f"{s} {t}", (E["size"] == s) & (E.type == t)) for s, t in GROUPS)):
        for y, (a, z) in span.items():
            a, z = pd.Timestamp(a), pd.Timestamp(z)
            n = int((mask & (jutc >= a) & (jutc < z)).sum()); wk = (z - a).days / 7; days = int(np.busday_count(a.date(), z.date()))
            freq.append(dict(group=g, year=y, entries=n, per_week=round(n / wk, 2), per_day=round(n / days, 3),
                             target="週1回" if g.startswith("BIG") else "1日数回" if g.startswith("SMALL") else ""))
    freq = pd.DataFrame(freq); save("frequency.csv", freq)
    print(fun.T.to_string()); print(freq.to_string(index=False))
    print("entries", len(E), "ALL", int(E.in_all.sum()), "dropped", R["drop"].value_counts().to_dict(), "dup removed", dup)
    print("K36 held2", int(E.K36_held2.sum()), E.K36_touches.value_counts().sort_index().to_dict())


if __name__ == "__main__":
    main()
