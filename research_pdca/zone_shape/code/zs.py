"""EXPERIMENT (実験; no study_gate). Every M5 double bottom/top labelled by its place in the R2x/R3x wave. Rules: ../PREREG.md
python -B zs.py"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]
for d in ("wave_pick2", "run_cut2"):
    sys.path.insert(0, str(ROOT / f"research_pdca/{d}/code"))
import numpy as np, pandas as pd
from rc2 import load, ends, events, hist_of, trade, run, m1_bars, M, PIP, HALF     # noqa: E402
from e3 import TOL, STOPB, BRK, K, signals                                        # noqa: E402
from part3 import group, compute, bars                                            # noqa: E402

JST = pd.Timedelta("9h")
RULES = ("R3x", "R2x")
ENTRIES = ("E2a", "E2", "E1")
BANDS = ("0-38.2", "38.2-50", "50-61.8", "61.8-78.6")
ZONE = "50-61.8"
KIND = {"E2a": "E2a", "E2": "LS", "E1": "E1"}
NDRAW, NPOOL = 1000, 200


def detect(b, kind):
    """entry3 e3.signals() with the band test removed."""
    o, h, l, c, a = (b[q] for q in "ohlca")
    sigs, done = [], set()

    def add(sg, t, i1, p1, iN, neck, i2, p2):
        low = min(p1, p2) if sg > 0 else max(p1, p2)
        sigs.append(dict(side=sg, i=t, t=t, stop=low - sg * STOPB * a[i2], i1=i1, p1=p1, iN=iN, neck=neck, i2=i2, p2=p2, end=b["end"][t]))

    for t, P in enumerate(M["reversal"](b, K)):
        if t < 2: continue
        if kind == "E1":
            pairs = []
            if len(P) >= 2: pairs.append((P[-2], P[-1]))
            if len(P) >= 3 and P[-1][0] == P[-3][0]: pairs.append((P[-3], P[-2]))
            for (typ1, i1, p1, _), (_, iN, neck, kH) in pairs:
                sg = 1 if typ1 == "L" else -1
                if (sg, i1) in done or t <= iN + 1: continue
                if not (c[t] > h[t - 1] if sg > 0 else c[t] < l[t - 1]): continue
                seg = l[iN + 1:t + 1] if sg > 0 else h[iN + 1:t + 1]
                i2 = iN + 1 + int(np.argmin(seg) if sg > 0 else np.argmax(seg))
                if i2 >= t or not np.isfinite(a[i2]): continue
                p2 = l[i2] if sg > 0 else h[i2]
                if abs(p1 - p2) > TOL * a[i2]: continue
                if ((c[i2 + 1:t] > h[i2:t - 1]) if sg > 0 else (c[i2 + 1:t] < l[i2:t - 1])).any(): continue
                done.add((sg, i1)); add(sg, t, i1, p1, iN, neck, i2, p2)
            continue
        if len(P) < 3: continue
        typ2, i2, p2, known = P[-1]
        sg = 1 if typ2 == "L" else -1
        (_, i1, p1, _), (_, iN, neck, _) = P[-3], P[-2]
        br = t - 1 if kind == "LS" else t
        if br <= i2 or not np.isfinite(a[i2]) or abs(p1 - p2) > TOL * a[i2]: continue
        m = BRK if kind == "LS" else 0.0
        u = np.arange(i2 + 1, br + 1)
        over = np.flatnonzero(sg * (c[u] - neck) > m * a[u])
        if not len(over) or u[over[0]] != br: continue
        if kind == "LS" and not sg * (c[t] - c[br]) > 0: continue
        low = min(p1, p2) if sg > 0 else max(p1, p2)
        stop = low - sg * STOPB * a[i2]
        ext = l[i2 + 1:t + 1].min() if sg > 0 else h[i2 + 1:t + 1].max()
        if sg * (ext - stop) <= 0: continue
        add(sg, t, i1, p1, iN, neck, i2, p2)
    return sigs


def doubles(b):
    out = set()
    for P in M["reversal"](b, K):
        if len(P) < 3: continue
        typ, i2, p2, _ = P[-1]; i1, p1 = P[-3][1], P[-3][2]
        if abs(p1 - p2) <= TOL * b["a"][i2]: out.add((typ, i1, i2))
    return out


KEY = lambda s: (s["side"], s["t"], s["i1"], s["i2"])


def band_of(pct):
    if not (-1e-9 <= pct <= 78.6 + 1e-9): return None
    return BANDS[0] if pct < 38.2 else BANDS[1] if pct < 50 - 1e-9 else BANDS[2] if pct <= 61.8 + 1e-9 else BANDS[3]


class Env:
    def __init__(self):
        m1 = m1_bars()                                   # first (it points watch_lines at tiny)
        self.m1 = m1
        W, S = load("small"); self.W, self.S = W, S
        self.m, self.t = W.B["M15"], W.t                 # slot names of the imported code: "M15" = M5 shape bars
        assert self.t[-1] < np.datetime64("2024-02-01", "ns") and self.m["end"][-1] <= np.datetime64("2024-02-01T00:00", "ns")
        self.ev, self.hist = events(self.m, 2.0), hist_of(self.m)
        self.B = bars(); self.WV = compute(self.B)
        self.E = ends(self.t)
        first = W.B["H4"]["end"][14]
        ny = pd.DatetimeIndex(self.t).tz_localize("UTC").tz_convert("America/New_York").tz_localize(None) + pd.Timedelta("7h")
        self.days = []
        for lo, hi in self.E:
            d = pd.DatetimeIndex(np.unique(ny[max(lo, np.searchsorted(self.t, first)):hi].normalize()))
            self.days.append(int((d.dayofweek < 5).sum()))
        self.old = dict(E2a=S["E2a"], E2=W.ls["M15"], E1=S["E1"])

    def reproduce(self):
        want = pd.read_csv(ROOT / "research_pdca/run_cut2/tables/trades_small.csv")
        for e in ENTRIES:
            src = self.W.ls["M15"] if e == "E2" else self.S[e]
            got = [u for lo, hi in self.E for u in run(self.W, src, e, "RC+N", self.ev, self.hist, lo, hi, self.m1)]
            o = want[(want.entry_type == e) & (want.row == "RC+N")]
            assert len(got) == len(o) and all(u["i"] == a and u["j"] == b and abs(u["pips"] - p) < 2e-3 for u, a, b, p in zip(got, o.i, o.j, o.pips)), (e, len(got), len(o))
            print("reproduced run_cut2 small RC+N", e, len(got), round(sum(u["pips"] for u in got)), flush=True)

    def state(self, rule, s):
        """-> (band or 'against'/'no wave'/'outside', pct, wave id, wave info)"""
        h4 = self.B["H4"]
        g, pct, info = group(h4, self.WV[rule], self.m, s, s["side"])
        if g == "no wave": return "no wave", np.nan, None, None
        if g == "against the wave": return "against", np.nan, None, info
        k = int(np.searchsorted(h4["end"], self.m["end"][s["i"]], side="right")) - 1
        w = self.WV[rule][k]
        return band_of(pct) or "outside", pct, (w["side"], w["s"][0]), info

    def take(self, rule, entry, sigs, funnel):
        out = []
        banded = {KEY(s) for s in self.old[entry]}
        for y, (lo, hi) in enumerate(self.E, 1):
            last = {}
            for s in sigs:
                i = int(np.searchsorted(self.t, self.m["end"][s["i"]]))
                if not lo <= i < hi: continue
                entry_px = self.W.ao[i] if s["side"] > 0 else self.W.bo[i]
                if s["side"] * (entry_px - s["stop"]) <= 0: funnel["beyond stop at entry"] += 1; continue
                band, pct, wid, info = self.state(rule, s)
                funnel[band] += 1
                if band not in BANDS: continue
                if last.get(wid, -1) >= i: funnel["blocked " + band] += 1; continue
                u = trade(self.W, s, entry, "RC+N", self.ev, self.hist, hi)
                last[wid] = u["j"]
                out.append(dict(u, year=y, band=band, pct=pct, wave=info, withband=KEY(s) in banded, rule=rule, entry_type=entry))
        return out

    def pool(self, rule):
        """per (year, side, band): M5 bar indices whose own low/high sits in the band of the wave."""
        h4, m, W = self.B["H4"], self.m, self.WV[rule]
        n = len(m["c"])
        k = np.searchsorted(h4["end"], m["end"], side="right") - 1
        side = np.array([W[x]["side"] if x >= 0 and W[x] else 0 for x in k])
        q = np.array([W[x]["s"][0] if x >= 0 and W[x] else 0 for x in k])
        S = np.array([W[x]["s"][1] if x >= 0 and W[x] else np.nan for x in k])
        a = np.searchsorted(m["start"], h4["start"][q])
        ext = np.full(n, np.nan)
        for sd, name, f in ((1, "h", np.maximum), (-1, "l", np.minimum)):
            for a0 in np.unique(a[side == sd]):
                idx = np.flatnonzero((side == sd) & (a == a0) & (np.arange(n) > a0))
                if not len(idx): continue
                acc = f.accumulate(m[name][a0:idx[-1]])          # acc[j] = extreme of a0..a0+j
                ext[idx] = acc[idx - 1 - a0]
        p = np.where(side > 0, m["l"], m["h"])
        with np.errstate(invalid="ignore", divide="ignore"):
            size = (ext - S) * side
            pct = np.where(size > 0, (ext - p) * side / size * 100, np.nan)
        lab = np.full(n, -1)
        lab[(pct >= -1e-9) & (pct < 38.2)] = 0
        lab[(pct >= 38.2) & (pct < 50 - 1e-9)] = 1
        lab[(pct >= 50 - 1e-9) & (pct <= 61.8 + 1e-9)] = 2
        lab[(pct > 61.8 + 1e-9) & (pct <= 78.6 + 1e-9)] = 3
        entry_i = np.searchsorted(self.t, m["end"])
        P = {}
        for y, (lo, hi) in enumerate(self.E, 1):
            inyr = (entry_i >= lo) & (entry_i < hi)
            for sd in (1, -1):
                for j, b in enumerate(BANDS):
                    P[y, sd, b] = np.flatnonzero(inyr & (side == sd) & (lab == j))
        return P

    def random_matrix(self, trades, P, rng):
        R = np.zeros((len(trades), NPOOL))
        for r, u in enumerate(trades):
            sg, y = u["side"], u["year"]
            pool = P[y, sg, u["band"]]; hi = self.E[y - 1][1]
            dstop, dneck = sg * (u["entry"] - u["stop"]), sg * (u["entry"] - u["neck"])
            for q, j in enumerate(pool[rng.integers(0, len(pool), NPOOL)]):
                i = int(np.searchsorted(self.t, self.m["end"][j]))
                e = self.W.ao[i] if sg > 0 else self.W.bo[i]
                s = dict(side=sg, i=int(j), i1=int(j), stop=e - sg * dstop, neck=e - sg * dneck)
                R[r, q] = trade(self.W, s, u["entry_type"], "RC+N", self.ev, self.hist, hi)["pips"]
        return R


def stats(P, nd, tot):
    n = len(P)
    if not n: return dict(trades=0, wins=0, losses=0, net_pips=0.0)
    w, l = P[P > 0], P[P <= 0]
    r = lambda x, k=1: round(float(x), k)
    return dict(trades=n, wins=len(w), losses=len(l), win_pct=r(100 * len(w) / n), net_pips=r(P.sum()), yen=r(P.sum() * 100, 0),
                avg_win=r(w.mean()) if len(w) else np.nan, avg_loss=r(l.mean()) if len(l) else np.nan, largest_loss=r(P.min()),
                per_day=r(n / nd, 3), per_week=r(5 * n / nd, 2), without_top5=r(P.sum() - np.sort(P)[::-1][:5].sum()),
                rand_mean=r(tot.mean()), rand_p95=r(np.percentile(tot, 95)), p=r((tot >= P.sum() - 1e-9).mean(), 3))


def shuffle_p(z, P, yr, draws=1000):
    rng = np.random.default_rng(123)
    ms = (yr == 1, yr == 2, yr > 0)

    def stat(z_, m):
        return P[m & z_].mean() - P[m & ~z_].mean() if (m & z_).any() and (m & ~z_).any() else np.nan
    obs = [stat(z, m) for m in ms]; hit = np.zeros(3)
    idx = [np.flatnonzero(yr == y) for y in (1, 2)]
    for _ in range(draws):
        s = z.copy()
        for q in idx: s[q] = z[rng.permutation(q)]
        for k, m in enumerate(ms): hit[k] += stat(s, m) >= obs[k] - 1e-9
    return obs, [np.nan if np.isnan(o) else h / draws for o, h in zip(obs, hit)]


def main():
    from collections import Counter
    X = Env(); X.reproduce()
    D = doubles(X.m)
    funnel = dict(all_doubles=len(D))
    print("all M5 doubles", len(D), "weekdays", X.days, flush=True)
    sigs = {}
    for e in ENTRIES:
        sigs[e] = sorted(detect(X.m, KIND[e]), key=lambda s: s["end"])
        have = {KEY(s) for s in sigs[e]}
        missing = sum(KEY(s) not in have for s in X.old[e])
        funnel[f"{e} signals"] = len(sigs[e]); funnel[f"{e} old banded signals"] = len(X.old[e]); funnel[f"{e} old not in new"] = missing
        print(e, "signals", len(sigs[e]), "old banded", len(X.old[e]), "missing", missing, flush=True)
    rows, per, fun, zlines = [], [], [], []
    for rule in RULES:
        P = X.pool(rule)
        for e in ENTRIES:
            F = Counter()
            tr = X.take(rule, e, sigs[e], F)
            R = X.random_matrix(tr, P, np.random.default_rng(123))
            pick = np.random.default_rng(124).integers(0, NPOOL, (NDRAW, len(tr)))
            draws = R[np.arange(len(tr)), pick]                                  # draws x trades
            pips = np.array([u["pips"] for u in tr]); yr = np.array([u["year"] for u in tr])
            band = np.array([u["band"] for u in tr]); wb = np.array([u["withband"] for u in tr])
            when = pd.DatetimeIndex(X.t[[u["i"] for u in tr]])
            for b in BANDS + ("all",):
                for fl, fm in (("all", np.ones(len(tr), bool)), ("with band", wb), ("without band", ~wb)):
                    base = fm & ((band == b) if b != "all" else True)
                    periods = [("1", yr == 1, X.days[0]), ("2", yr == 2, X.days[1]), ("1+2", yr > 0, sum(X.days))]
                    for q in range(4):
                        hm = np.asarray((when >= HALF[q]) & (when < HALF[q + 1]))
                        nd = X.days[q // 2] / 2
                        periods.append((f"H{q+1}", hm, nd))
                    for name, pm, nd in periods:
                        mm = base & pm
                        rows.append(dict(rule=rule, entry=e, band=b, filter=fl, period=name, **stats(pips[mm], nd, draws[:, mm].sum(axis=1))))
            for fl, fm in (("all", np.ones(len(tr), bool)), ("with band", wb), ("without band", ~wb)):
                z, p_, y_ = band[fm] == ZONE, pips[fm], yr[fm]
                obs, pv = shuffle_p(z, p_, y_)
                better = []
                for y in (1, 2):
                    zz = p_[z & (y_ == y)]
                    better.append(bool(len(zz)) and all(zz.mean() > p_[(band[fm] == o) & (y_ == y)].mean() for o in BANDS if o != ZONE and ((band[fm] == o) & (y_ == y)).any()))
                pos = all(p_[z & (y_ == y)].sum() > 0 for y in (1, 2))
                zlines.append(dict(rule=rule, entry=e, filter=fl, positive_both=pos, better_both=all(better), better_y1=better[0], better_y2=better[1],
                                   diff_y1=obs[0], diff_y2=obs[1], diff=obs[2], p_y1=pv[0], p_y2=pv[1], p=pv[2]))
            fun.append(dict(rule=rule, entry=e, signals=len(sigs[e]), **{k: F[k] for k in ("beyond stop at entry", "no wave", "against", "outside") + BANDS},
                            **{"blocked " + b: F["blocked " + b] for b in BANDS}, trades=len(tr)))
            for u in tr:
                per.append(dict(rule=rule, entry_type=e, year=u["year"], entry_jst=str(pd.Timestamp(X.t[u["i"]]) + JST), side=u["side"], band=u["band"], pct=round(u["pct"], 2),
                                withband=u["withband"], pips=round(float(u["pips"]), 3), how=u["how"], i=u["i"], j=u["j"], signal_bar=u["sig"]["i"], i1=u["sig"]["i1"], i2=u["sig"]["i2"], nd=round(float(u["nd"]), 2)))
            print(rule, e, "trades", len(tr), "net", round(pips.sum()), flush=True)
    T = HERE / "tables"
    pd.DataFrame(rows).to_csv(T / "rows.csv", index=False)
    pd.DataFrame(per).to_csv(T / "trades.csv", index=False)
    pd.DataFrame(fun).to_csv(T / "funnel.csv", index=False)
    pd.DataFrame(zlines).round(3).to_csv(T / "zone_tests.csv", index=False)
    pd.Series(funnel).to_csv(T / "signals.csv", header=False)
    lines = [f"weekdays year1 {X.days[0]}, year2 {X.days[1]}; " + "; ".join(f"{k} {v}" for k, v in funnel.items())]
    for r in rows:
        if not r["trades"]: lines.append(f"{r['rule']} {r['entry']} {r['band']} {r['filter']} {r['period']}: 0 trades"); continue
        lines.append(f"{r['rule']} {r['entry']}{' (AI assumption)' if r['entry']=='E1' else ''} {r['band']} {r['filter']} {r['period']}: {r['trades']} trades, {r['wins']}W {r['losses']}L, win {r['win_pct']}%, "
                     f"net {r['net_pips']:+.0f} pips ({r['yen']:+,.0f} yen), avg win {r['avg_win']} / avg loss {r['avg_loss']}, largest loss {r['largest_loss']}, "
                     f"{r['per_day']}/day {r['per_week']}/week, without top5 {r['without_top5']:+.0f}, random mean {r['rand_mean']:+.0f} p95 {r['rand_p95']:+.0f} p {r['p']}")
    (T / "report_lines.txt").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
