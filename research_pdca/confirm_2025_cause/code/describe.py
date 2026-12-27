"""python -B describe.py  (rules: ../PLAN.md). Experiment, descriptive only. Original fxcm_m1 files only."""
import sys, types
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
RP = HERE.parent
sys.path.insert(0, str(RP / "confirm_2025/code"))
sys.argv = ["confirm.py", "confirm"]
import confirm as C          # same wrapper as the registered run (main() is not called)
import numpy as np, pandas as pd
import own, v2
from own import PIP

START, END = pd.Timestamp("2022-02-11"), pd.Timestamp("2026-12-19")
PER = {"dev 2022-02..2024-01": (START, pd.Timestamp("2024-02-01")),
       "pass 2024-02..2025-06": (pd.Timestamp("2024-02-01"), pd.Timestamp("2025-07-01")),
       "fail 2025-07..2026-12": (pd.Timestamp("2025-07-01"), END)}
HOLES = [(pd.Timestamp("2025-07-12"), pd.Timestamp("2025-07-27 21:00")), (pd.Timestamp("2026-05-02"), pd.Timestamp("2026-08-09 21:00"))]

# ---- v2 visits, plus a record of every wave when first seen
WAVES = []
det = C.patched(v2.World.detect, [("if key_now != cur:\n", "if key_now != cur and key_now is not None: WAVES.append((htf, s, int(key_now[1]), u))\n        if key_now != cur:\n")],
                dict(v2.__dict__, WAVES=WAVES))
W = v2.World(); W.detect = types.MethodType(det, W)
VIS = W.visits(v2.V2)
M15 = W.D.B["M15"]
mt = pd.DatetimeIndex(M15["end"])

wv = pd.DataFrame(WAVES, columns=["htf", "s", "q", "u"]).sort_values("u").drop_duplicates(["htf", "s", "q"])
wv["time"] = mt[wv.u.values]
rows = []
for v in VIS:
    x = v["bars"][0]; L = own.mirror(M15, v["s"]); u = v["u"]
    a, z, c = x["a"], x["z"], x["c"]
    up, dn = L["h"][u+1:] >= z, L["l"][u+1:] <= a
    iu = int(up.argmax()) if up.any() else 10**9
    idn = int(dn.argmax()) if dn.any() else 10**9
    res = "open" if iu == idn == 10**9 else ("reach" if iu < idn else "start")
    rows.append(dict(time=mt[u], s=v["s"], htf=v["htf"], res=res, noskill=float(np.clip((c - a) / (z - a), 0, 1))))
vs = pd.DataFrame(rows)

# ---- daily bars
D = W.B[True]["D"]
d = pd.DataFrame({k: D[k] for k in "ohlc"})
d["t"] = pd.DatetimeIndex(D["end"]).normalize()
d["sma"] = d.c.rolling(20).mean()
d["st"] = np.sign(d.c - d.sma)
d["agree"] = np.where(d.st.shift(1).notna() & (d.st.shift(1) != 0), (np.sign(d.c.diff()) == d.st.shift(1)).astype(float), np.nan)
d["cross"] = ((d.st != d.st.shift(1)) & d.st.shift(1).notna()).astype(int)
M1 = C.M1
have = set(M1.t.dt.date)
wd = pd.bdate_range(START, M1.t.iloc[-1].normalize())
missing = pd.Series([x for x in wd if x.date() not in have])


def measure(a, b):
    g = d[(d.t >= a) & (d.t < b)]
    w = wv[(wv.time >= a) & (wv.time < b)]
    v = vs[(vs.time >= a) & (vs.time < b)]
    done = v[v.res != "open"]
    net = (g.c.iloc[-1] - g.o.iloc[0]) / PIP
    tot = ((g.h - g.l) / PIP).sum()
    r = dict(days=len(g), net_pips=round(net), sum_range_pips=round(tot), efficiency=round(abs(net) / tot, 3),
             sma20_crossings=int(g.cross.sum()), crossings_per_20d=round(20 * g.cross.sum() / len(g), 2),
             avg_range_pips=round(tot / len(g)), rule_day_agree_pct=round(100 * g.agree.mean(), 1),
             waves_H4=int((w.htf == "H4").sum()), waves_H1=int((w.htf == "H1").sum()))
    for f in ("H4", "H1", "all"):
        q = done if f == "all" else done[done.htf == f]
        r[f"visits_{f}"] = len(q)
        r[f"reach_{f}_pct"] = round(100 * (q.res == "reach").mean(), 1) if len(q) else np.nan
    r["noskill_pct"] = round(100 * done.noskill.mean(), 1)
    for s, n in ((1, "buy"), (-1, "sell")):
        q = done[done.s == s]
        r[f"visits_{n}"] = len(q)
        r[f"reach_{n}_pct"] = round(100 * (q.res == "reach").mean(), 1) if len(q) else np.nan
        r[f"noskill_{n}_pct"] = round(100 * q.noskill.mean(), 1) if len(q) else np.nan
    r["visits_open"] = int((v.res == "open").sum())
    r["missing_weekdays"] = int(((missing >= a) & (missing < b)).sum())
    return r


def periods_of(q):
    x, y = max(q.start_time, START), min((q + 1).start_time, END)
    return "+".join(n.split()[0] for n, (a, b) in PER.items() if x < b and y > a)


quart = pd.DataFrame([dict(quarter=str(q), period=periods_of(q), **measure(max(q.start_time, START), min((q + 1).start_time, END)))
                      for q in pd.period_range("2022Q1", "2026Q4", freq="Q")])
quart.to_csv(HERE / "tables/quarters_market.csv", index=False)
per = pd.DataFrame([dict(period=n, **measure(a, b)) for n, (a, b) in PER.items()])
per.to_csv(HERE / "tables/periods_market.csv", index=False)
pd.set_option("display.width", 250)
print(quart.T.to_string()); print(per.T.to_string())

# ---- registered trades: rebuild exit times by the registered code, unchanged, and check against the lists
A = v2.World(); B = C.C_.World("F1")
trades = {}
for lab, Wf in (("A", A), ("B", B)):
    Wf.want = ("X2",); Wf.exits = types.MethodType(C.exits, Wf); Wf.cache_exit = {}
    if lab == "A":
        E, Tr = Wf.trades(v2.V2)
    csv = pd.read_csv(HERE.parent / f"confirm_2025/tables/trades_{lab}_X2.csv", parse_dates=["time"])
    if lab == "A":
        Tr = Tr[Tr.exit == "X2"].sort_values(["time", "s"]).reset_index(drop=True)
        csv = csv.sort_values(["time", "s"]).reset_index(drop=True)
        assert len(Tr) == len(csv) and np.abs(Tr.pips.values - csv.pips.values).max() < 0.01
        csv["exit_time"] = pd.DatetimeIndex(W.D.t[Tr.k.values])
        x = [W.D.B["M15"]["end"][i] for i in Tr.ti.values]
        csv["wave_top_time"] = pd.DatetimeIndex(x)
    trades[lab] = csv
t = trades["A"]


def hole_flags(t):
    days = d.t.values
    out = []
    for r in t.itertuples():
        openx = any(r.time < a and r.exit_time >= b for a, b in HOLES)
        inx = any(a <= r.exit_time <= b + pd.Timedelta("1D") for a, b in HOLES)
        wave = any(r.wave_top_time < a and r.time >= b for a, b in HOLES)
        j = int(np.searchsorted(days, np.datetime64(r.time.normalize())))
        first = d.t.iloc[j - 20]
        sma = any(first < a and r.time >= b for a, b in HOLES)
        out.append(dict(open_across=openx, exit_at_hole_edge=inx, wave_across=wave, hole_in_last20d=sma))
    return pd.DataFrame(out, index=t.index)


t = pd.concat([t, hole_flags(t)], axis=1)
# daily chart at entry
DB = W.B[True]["D"]
info = []
for r in t.itertuples():
    st, flip, lows, snap, ext, anc = W.legs("D", r.s, True)
    j = int(np.searchsorted(DB["end"], np.datetime64(r.time), side="right") - 1)
    m = own.mirror(DB, r.s)                 # trade direction = up
    start = m["l"][anc[j]]                  # where the daily leg began (the old extreme)
    best = m["h"][anc[j]:j+1].max()
    px = r.s * r.fill
    k = d.t.values.searchsorted(np.datetime64(pd.Timestamp(DB["end"][j]).normalize()))
    info.append(dict(daily_state=("up" if r.s > 0 else "down") if st[j] == 1 else "other",
                     extreme_date=str(pd.Timestamp(DB["end"][anc[j]]).date()), turn_seen_date=str(pd.Timestamp(DB["end"][flip[j]]).date()),
                     days_since_turn_seen=j - int(flip[j]),
                     gone_when_seen=round((m["c"][flip[j]] - start) / PIP), gone_at_entry=round((px - start) / PIP),
                     furthest_before_entry=round((best - start) / PIP),
                     side_20d=int(d.st.iloc[k]) , sma_agrees=bool(d.st.iloc[k] == r.s)))
t = pd.concat([t, pd.DataFrame(info, index=t.index)], axis=1)
t["result"] = np.where(t.pips > 0, "target", "stop")
t.to_csv(HERE / "tables/trades_A_X2_context.csv", index=False)
t[(t.s < 0) & (t.pips < 0)][["time", "htf", "pips", "daily_state", "extreme_date", "turn_seen_date", "days_since_turn_seen",
    "gone_when_seen", "gone_at_entry", "sma_agrees", "open_across", "wave_across", "hole_in_last20d"]].to_csv(HERE / "tables/losing_shorts.csv", index=False)


def agg(g):
    return dict(n=len(g), wins=int((g.pips > 0).sum()), stops=int((g.pips <= 0).sum()), win_pct=round(100 * (g.pips > 0).mean(), 1),
                pips=round(g.pips.sum()))


br = []
for lab, x in (("A X2", t), ("B X2", trades["B"])):
    x = x.assign(month=x.time.dt.strftime("%Y-%m"))
    br.append(dict(shape=lab, by="all", key="all", **agg(x)))
    for by in ("s", "htf", "month"):
        for k, g in x.groupby(by):
            br.append(dict(shape=lab, by=by, key=k, **agg(g)))
    for k, g in x.groupby(["s", "htf"]):
        br.append(dict(shape=lab, by="s+htf", key=f"{k[0]} {k[1]}", **agg(g)))
br = pd.DataFrame(br); br.to_csv(HERE / "tables/breakdown.csv", index=False)
print(br[br.by != "month"].to_string(index=False)); print(br[br.by == "month"].to_string(index=False))
print(t[t.s < 0][["time", "htf", "pips", "daily_state", "extreme_date", "turn_seen_date", "days_since_turn_seen", "gone_when_seen", "gone_at_entry", "furthest_before_entry", "sma_agrees"]].to_string(index=False))
w10 = t.nsmallest(10, "pips")
w10.to_csv(HERE / "tables/worst10.csv", index=False)
print(w10[["time", "s", "htf", "pips", "R", "exit_time", "open_across", "wave_across", "hole_in_last20d"]].to_string(index=False))
print("gross win", round(t.pips[t.pips > 0].sum()), "gross loss", round(t.pips[t.pips < 0].sum()), "worst10", round(w10.pips.sum()))
for f in ("open_across", "exit_at_hole_edge", "wave_across", "hole_in_last20d"):
    print(f, agg(t[t[f]]) if t[f].any() else 0)
anyh = t.open_across | t.wave_across | t.hole_in_last20d | t.exit_at_hole_edge
print("any", agg(t[anyh]), "none", agg(t[~anyh]))
for n, g in (("win", t[t.pips > 0]), ("loss", t[t.pips <= 0])): print("avg", n, round(g.pips.mean(), 1))
print("shorts sma_agrees", t[t.s < 0].groupby("sma_agrees").pips.agg(["size", "sum"]).round())
print("longs sma_agrees", t[t.s > 0].groupby("sma_agrees").pips.agg(["size", "sum"]).round())
# daily turns seen by the swing rule in the failed period
st, flip, lows, snap, ext, anc = W.legs("D", 1, True)
for i in sorted(set(flip)):
    if pd.Timestamp(DB["end"][i]) >= pd.Timestamp("2025-03-01"):
        print("daily turn", pd.Timestamp(DB["end"][i]).date(), "up" if st[i] == 1 else "down", "extreme", pd.Timestamp(DB["end"][anc[i]]).date(), "close", DB["c"][i])
d.to_csv(HERE / "tables/daily.csv", index=False)
