"""EXPERIMENT (実験; no study_gate). First arrival of the pullback. Rules: ../PREREG.md
python -B zf.py"""
import sys
from collections import Counter
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "research_pdca/zone_shape/code"))
import numpy as np, pandas as pd
from zs import Env, detect, trade, group, JST, ZONE, HALF, KEY, RULES, NDRAW, NPOOL      # noqa: E402

LISTS = ("F", "Fwide", "F1", "Fwide1", "old", "notfirst")
ENT = (("E2a", "E2a"), ("E2", "LS"))
LO = dict(F=50.0, Fwide=38.2, notfirst=50.0)


def flags(m, s, w, pct):
    """uses m[..s.i] only -> (e, ii_ok, iii_ok, no_pre)"""
    sg, t, i1, i2 = s["side"], s["i"], s["i1"], s["i2"]
    ext = m["h" if sg > 0 else "l"]; low = m["l" if sg > 0 else "h"]
    a0 = int(np.searchsorted(m["start"], w["s_time"]))
    e = a0 + int(np.argmax(ext[a0:i2] * sg))
    assert np.isclose(ext[e], w["E"])
    pre = low[e + 1:i1]
    ii = not (len(pre) and float(((w["E"] - pre) * sg).max()) / w["size"] * 100 > 61.8 + 1e-9)
    deep = low[e + 1:t + 1].min() if sg > 0 else low[e + 1:t + 1].max()
    iii = not (sg * (s["p2"] - deep) > 0.5 * m["a"][i2] + 1e-9)
    return e, bool(ii), bool(iii), not len(pre)


def band_name(pct):
    return "38.2-50" if pct < 50 - 1e-9 else ZONE


def candidates(X, rule, sigs):
    """every wave-side signal with pct in 38.2..61.8, with its flags"""
    out = []
    for y, (lo, hi) in enumerate(X.E, 1):
        for s in sigs:
            i = int(np.searchsorted(X.t, X.m["end"][s["i"]]))
            if not lo <= i < hi: continue
            px = X.W.ao[i] if s["side"] > 0 else X.W.bo[i]
            if s["side"] * (px - s["stop"]) <= 0: continue
            band, pct, wid, info = X.state(rule, s)
            if wid is None or not (38.2 - 1e-9 <= pct <= 61.8 + 1e-9): continue
            e, ii, iii, nopre = flags(X.m, s, info, pct)
            out.append(dict(s=s, i=i, year=y, hi=hi, pct=pct, wid=wid, wave=info, e=e, ii=ii, iii=iii, nopre=nopre))
    return out


def qualifies(c, name):
    if c["pct"] < LO[name] - 1e-9: return False
    ok = c["ii"] and c["iii"]
    return ok if name != "notfirst" else not ok


def build(X, C, entry, name, rule):
    out, last = [], {}
    for c in C:
        if not qualifies(c, name): continue
        k = (c["year"], c["wid"])
        if last.get(k, -1) >= c["i"]: continue
        u = trade(X.W, c["s"], entry, "RC+N", X.ev, X.hist, c["hi"])
        last[k] = u["j"]
        out.append(dict(u, year=c["year"], band=band_name(c["pct"]), pct=c["pct"], wave=c["wave"], wid=c["wid"], e=c["e"], nopre=c["nopre"], rule=rule, entry_type=entry))
    return out


def first_only(L):
    seen, out = set(), []
    for u in sorted(L, key=lambda u: u["i"]):
        if u["wid"] not in seen: seen.add(u["wid"]); out.append(u)
    return out


def stats(X, L, D, mask, nd):
    """L trades, D draws x trades"""
    sub = [u for u, k in zip(L, mask) if k]; n = len(sub)
    if not n: return dict(trades=0, wins=0, losses=0, net_pips=0.0)
    P = np.array([u["pips"] for u in sub]); w, l = P[P > 0], P[P <= 0]; tot = D[:, mask].sum(axis=1)
    days = Counter()
    for u in sub: days[(pd.Timestamp(X.t[u["i"]]) + JST).date()] += u["pips"]
    hrs = [(X.t[u["i"]] - X.m["start"][u["e"]]) / np.timedelta64(1, "h") for u in sub]
    r = lambda x, k=1: round(float(x), k)
    return dict(trades=n, wins=len(w), losses=len(l), win_pct=r(100 * len(w) / n), net_pips=r(P.sum()), yen=r(P.sum() * 100, 0),
                avg_win=r(w.mean()) if len(w) else np.nan, avg_loss=r(l.mean()) if len(l) else np.nan, median=r(np.median(P)), largest_loss=r(P.min()),
                per_week=r(5 * n / nd, 2), without_top5=r(P.sum() - np.sort(P)[::-1][:5].sum()), without_best_day=r(P.sum() - max(days.values())),
                hours_median=r(np.median(hrs)), rand_mean=r(tot.mean()), rand_p95=r(np.percentile(tot, 95)), p=r((tot >= P.sum() - 1e-9).mean(), 3))


def vs_shuffle(F, N):
    P = np.array([u["pips"] for u in F + N]); z = np.r_[np.ones(len(F), bool), np.zeros(len(N), bool)]
    yr = np.array([u["year"] for u in F + N])
    rng = np.random.default_rng(123); Z = np.tile(z, (10000, 1))
    for y in (1, 2):
        q = np.flatnonzero(yr == y); Z[:, q] = rng.permuted(Z[:, q], axis=1)
    obs = P[z].mean() - P[~z].mean()
    sim = Z @ P / z.sum() - (P.sum() - Z @ P) / (~z).sum()
    by = [(float(P[z & (yr == y)].mean()) if (z & (yr == y)).any() else np.nan, float(P[~z & (yr == y)].mean()) if (~z & (yr == y)).any() else np.nan) for y in (1, 2)]
    return by, float((sim >= obs - 1e-9).mean())


# ---------- zone holds ----------
class Hold:
    def __init__(self, X, rule):
        m, h4, W = X.m, X.B["H4"], X.WV[rule]
        self.m, self.h4 = m, h4
        k = np.searchsorted(h4["end"], m["end"], side="right") - 1
        self.wid = [(W[x]["side"], W[x]["s"][0]) if x >= 0 and W[x] else None for x in k]
        self.S = [W[x]["s"][1] if x >= 0 and W[x] else np.nan for x in k]
        self.h4_of = np.searchsorted(h4["start"], m["start"], side="right") - 1
        # M5 index of the last bar of each H4 bar (the H4 close is known there)
        self.h4_last = np.searchsorted(self.h4_of, np.arange(len(h4["c"])), side="right") - 1
        entry = np.searchsorted(X.t, m["end"])
        self.year = np.zeros(len(m["c"]), int)
        for y, (lo, hi) in enumerate(X.E, 1): self.year[(entry >= lo) & (entry < hi)] = y

    def arrivals(self, f):
        """-> list of dict(wid, e, n, E, size, year), dropped count"""
        m, out, dropped = self.m, [], 0
        waves = sorted({w for w, y in zip(self.wid, self.year) if w is not None and y})
        for wid in waves:
            sg, q = wid
            a0 = int(np.searchsorted(m["start"], self.h4["start"][q]))
            live = [n for n in range(a0, len(self.wid)) if self.wid[n] == wid]
            S = self.S[live[0]]
            ext = sg * m["h" if sg > 0 else "l"][a0:live[-1] + 1]; low = sg * m["l" if sg > 0 else "h"][a0:live[-1] + 1]
            run = np.maximum.accumulate(ext)
            done = set()                       # ends already used (arrived or touched while not live)
            e = 0
            for j in range(1, len(ext)):
                E = run[j - 1]
                if ext[j - 1] >= E and (j == 1 or ext[j - 1] > run[j - 2]): e = j - 1
                size = E - sg * S
                if e in done or size <= 0 or ext[j] > E: continue
                if (E - low[j]) / size * 100 < f - 1e-9: continue
                done.add(e); n = a0 + j
                if self.wid[n] != wid:
                    dropped += bool(self.year[n]); continue
                if self.year[n]: out.append(dict(wid=wid, e=a0 + e, n=n, E=sg * E, size=size, year=int(self.year[n])))
        return out, dropped

    def outcome(self, sg, e, E, size):
        """-> 'turned' / 'failed' / None, from bar e on"""
        m, h4 = self.m, self.h4
        line = E - sg * 0.786 * size
        x = m["h" if sg > 0 else "l"]
        new = np.flatnonzero(sg * (x[e + 1:] - E) > 0)
        jt = e + 1 + int(new[0]) if len(new) else None
        k0 = self.h4_of[e]
        bad = np.flatnonzero(sg * (h4["c"][k0:] - line) < 0)
        bad = [int(self.h4_last[k0 + b]) for b in bad if self.h4_last[k0 + b] > e]
        jf = bad[0] if bad else None
        if jt is None and jf is None: return None
        if jf is None or (jt is not None and jt <= jf): return "turned"
        return "failed"

    def first_touch(self, sg, e, E, size, f):
        m = self.m
        low = m["l" if sg > 0 else "h"][e + 1:]; x = m["h" if sg > 0 else "l"][e + 1:]
        hit = np.flatnonzero(sg * (E - low) >= f / 100 * size - 1e-9)
        new = np.flatnonzero(sg * (x - E) > 0)
        return len(hit) > 0 and (not len(new) or hit[0] < new[0])


def share(res):
    t, f = sum(r == "turned" for r in res), sum(r == "failed" for r in res)
    return (100 * t / (t + f) if t + f else np.nan), t, f


def holds(X, rule, f, quals, say):
    H = Hold(X, rule)
    A, dropped = H.arrivals(f)
    for a in A: a["out"] = H.outcome(a["wid"][0], a["e"], a["E"], a["size"])
    name = "50-61.8 (arrival at 50)" if f == 50 else "38.2-50 (arrival at 38.2)"
    say(f"HOLD {rule} {name}: arrivals {len(A)}, dropped (level touched before the wave was live) {dropped}, unresolved {sum(a['out'] is None for a in A)}")
    for yn, ys in (("year1", (1,)), ("year2", (2,)), ("both", (1, 2))):
        s, t, fl = share([a["out"] for a in A if a["year"] in ys])
        say(f"HOLD {rule} {name} {yn}: turned {t}, failed {fl}, share turned {s:.1f}%")
    rng = np.random.default_rng(123)
    sizes = np.array([a["size"] for a in A]); cache = {}
    sim = {k: [] for k in ("year1", "year2", "both")}
    for _ in range(200):
        pick = rng.integers(0, len(A), len(A)); res = []
        for a, j in zip(A, pick):
            key = (a["wid"], a["e"], int(j))
            if key not in cache:
                sg, sz = a["wid"][0], sizes[j]
                cache[key] = H.outcome(sg, a["e"], a["E"], sz) if H.first_touch(sg, a["e"], a["E"], sz, f) else None
            res.append((a["year"], cache[key]))
        for k, ys in (("year1", (1,)), ("year2", (2,)), ("both", (1, 2))):
            sim[k].append(share([r for y, r in res if y in ys])[0])
    for k, ys in (("year1", (1,)), ("year2", (2,)), ("both", (1, 2))):
        v = np.array(sim[k]); real = share([a["out"] for a in A if a["year"] in ys])[0]
        say(f"HOLD {rule} {name} {k} shuffled zone: mean {v.mean():.1f}%, 5th {np.percentile(v, 5):.1f}, 95th {np.percentile(v, 95):.1f}, p(shuffled >= real) {np.mean(v >= real - 1e-9):.3f}")
    say(f"HOLD {rule} {name} random-walk reference {100 * (78.6 - f) / 78.6:.1f}%")
    for entry, Q in quals.items():
        have = {(c["wid"], c["e"]) for c in Q}
        for out in ("turned", "failed", None):
            G = [a for a in A if a["out"] == out]
            w = [a for a in G if (a["wid"], a["e"]) in have]
            wo = [a for a in G if (a["wid"], a["e"]) not in have]
            say(f"SHAPE {rule} {entry} {name} {out or 'unresolved'}: arrivals {len(G)} (with shape {len(w)}, without {len(wo)}); waves with shape {len({a['wid'] for a in w})}, waves with an arrival of this outcome and no shape on it {len({a['wid'] for a in wo})}")
    return H, A


def main():
    X = Env(); X.reproduce()
    R, rows, per = [], [], []
    say = lambda x: (R.append(x), print(x, flush=True))
    for rule in RULES:
        pool = X.pool(rule)
        sigs, C = {}, {}
        for e, det in ENT:
            sigs[e] = sorted(detect(X.m, det), key=lambda s: s["end"])
            C[e] = candidates(X, rule, sigs[e])
            zc = [c for c in C[e] if c["pct"] >= 50 - 1e-9]
            say(f"SIGNALS {rule} {e}: zone signals {len(zc)}, fail (ii) {sum(not c['ii'] for c in zc)}, fail (iii) {sum(not c['iii'] for c in zc)}, pass both {sum(c['ii'] and c['iii'] for c in zc)} (of these no bar between wave end and first point {sum(c['ii'] and c['iii'] and c['nopre'] for c in zc)})")
        waves_all = None
        for f, name in ((50, "F"), (38.2, "Fwide")):
            quals = {e: [c for c in C[e] if qualifies(c, name)] for e, _ in ENT}
            H, A = holds(X, rule, f, quals, say)
            waves_all = {w for w, y in zip(H.wid, H.year) if w is not None and y}
            arr = {a["wid"] for a in A}
            for e, _ in ENT:
                q = {c["wid"] for c in quals[e]}; L = build(X, C[e], e, name, rule); tw = {u["wid"] for u in L}
                say(f"FUNNEL {rule} {e} {name}: waves {len(waves_all)} -> reached {len(arr)} -> with qualifying shape {len(arr & q)} -> with a trade {len(arr & tw)} -> trades {len(L)}; qualifying waves with no recorded arrival {len(q - arr)}; waves with 2+ trades {sum(v > 1 for v in Counter(u['wid'] for u in L).values())}")
        for e, _ in ENT:
            lists = {n: build(X, C[e], e, n, rule) for n in ("F", "Fwide", "notfirst")}
            lists["F1"], lists["Fwide1"] = first_only(lists["F"]), first_only(lists["Fwide"])
            old = [u for u in X.take(rule, e, sigs[e], Counter()) if u["band"] == ZONE]
            for u in old:
                s, w = u["sig"], u["wave"]
                u["e"], u["ii"], u["iii"], u["nopre"] = flags(X.m, s, w, u["pct"])
                k = int(np.searchsorted(X.B["H4"]["start"], w["s_time"])); u["wid"] = (w["side"], k)
            lists["old"] = old
            if rule == "R3x":
                got = (len(old), round(sum(u["pips"] for u in old)))
                say(f"reproduce old zone {e}: {got}"); assert got == ((59, 854) if e == "E2a" else (28, 796))
                say(f"old zone {e}: passes first-arrival flags {sum(u['ii'] and u['iii'] for u in old)} of {len(old)}")
            for n in LISTS:
                L = sorted(lists[n], key=lambda u: u["i"])
                M = X.random_matrix(L, pool, np.random.default_rng(123))
                D = M[np.arange(len(L)), np.random.default_rng(124).integers(0, NPOOL, (NDRAW, len(L)))]
                yr = np.array([u["year"] for u in L]); when = pd.DatetimeIndex(X.t[[u["i"] for u in L]])
                periods = [("year1", yr == 1, X.days[0]), ("year2", yr == 2, X.days[1]), ("both", yr > 0, sum(X.days))]
                for q in range(4):
                    periods.append((f"H{q+1}", np.asarray((when >= HALF[q]) & (when < HALF[q + 1])), X.days[q // 2] / 2))
                for pn, mask, nd in periods:
                    rows.append(dict(rule=rule, entry=e, list=n, period=pn, **stats(X, L, D, mask, nd)))
                for u in L:
                    per.append(dict(rule=rule, entry_type=e, list=n, year=u["year"], entry_jst=f"{pd.Timestamp(X.t[u['i']]) + JST:%Y-%m-%d %H:%M}", side=u["side"], pct=round(u["pct"], 1),
                                    pips=round(float(u["pips"]), 1), how=u["how"], hours=round(float((X.t[u["i"]] - X.m["start"][u["e"]]) / np.timedelta64(1, "h")), 1),
                                    i=u["i"], j=u["j"], signal_bar=u["sig"]["i"], i1=u["sig"]["i1"], i2=u["sig"]["i2"]))
            by, p = vs_shuffle(lists["F"], lists["notfirst"])
            say(f"VS {rule} {e} F vs notfirst mean pips: year1 {by[0][0]:+.1f} vs {by[0][1]:+.1f}, year2 {by[1][0]:+.1f} vs {by[1][1]:+.1f}; better both years {all(a > b for a, b in by)}; shuffle p {p:.3f}")
    pd.DataFrame(rows).to_csv(HERE / "tables/rows.csv", index=False)
    pd.DataFrame(per).to_csv(HERE / "tables/trades.csv", index=False)
    for r in rows:
        head = f"{r['rule']} {r['entry']} {r['list']} {r['period']}"
        if not r["trades"]: say(f"{head}: 0 trades"); continue
        say(f"{head}: {r['trades']} trades, {r['wins']}W {r['losses']}L, win {r['win_pct']}%, net {r['net_pips']:+.1f} pips ({r['yen']:+,.0f} yen), avg win {r['avg_win']} / loss {r['avg_loss']}, median {r['median']:+.1f}, "
            f"largest loss {r['largest_loss']}, {r['per_week']}/week, no-top5 {r['without_top5']:+.0f}, no-best-day {r['without_best_day']:+.0f}, hours {r['hours_median']:.0f}, random mean {r['rand_mean']:+.0f} p95 {r['rand_p95']:+.0f} p {r['p']}")
    say(f"weekdays year1 {X.days[0]} year2 {X.days[1]}; rows 24, cells {len(rows)}; targets: big about 1 a week, small several a day")
    (HERE / "tables/report_lines.txt").write_text("\n".join(R) + "\n")


if __name__ == "__main__":
    main()
