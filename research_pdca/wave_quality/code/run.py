"""python -B run.py  (rules: ../PLAN.md). Detector = zone_year2/check/own.py, unchanged. Data < 2024-02-01."""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE.parent / "zone_year2/check"))
import numpy as np, pandas as pd
import own
from own import PIP

EXITS = ("frozen", "extreme", "sym")
D = own.Data(own.load())
assert D.m.t.max() < pd.Timestamp("2024-02-01")
W = own.Walk(D)
N = len(D.t)
M15 = D.B["M15"]
T = HERE / "tables"


def lows_k(H, k):
    l = H["l"]
    return [p for p in range(k, len(l) - k) if l[p] < l[p-k:p].min() and l[p] <= l[p+1:p+k+1].min()]


def first(i, fn):
    a, step = i, 3000
    while a < N:
        b = min(N, a + step); m = fn(a, b)
        if m.any(): return a + int(np.argmax(m))
        a, step = b, step * 4
    return None


def trade(s, i, stop, target):
    """buy form levels (price * s). (pips, R, open_at_end) or None if the stop is already gone."""
    inn, out = (W.ask, W.bid) if s > 0 else (W.bid, W.ask)
    o, h, l, c = out
    px = s * inn[0][i]
    if s * o[i] <= stop: return None
    lo, hi = (l, h) if s > 0 else (h, l)
    k = first(i, lambda a, b: (s * lo[a:b] <= stop + 1e-9) | (s * hi[a:b] >= target - 1e-9))
    end = 0
    if k is None: ex, end = s * c[N-1], 1
    elif s * lo[k] <= stop + 1e-9: ex = min(s * o[k], stop)
    else: ex = max(s * o[k], target) if k == i else target
    pips = (ex - px) / PIP - 0.5
    return pips, pips / ((px - stop) / PIP), end


def wave_info(v, b):
    """Geometry of the wave as known at the close of the signal bar (buy form)."""
    s, u, htf = v["s"], b["u"], v["htf"]
    H, L = own.mirror(D.B[htf], s), own.mirror(M15, s)
    a, z = b["a"], b["z"]
    j = int(np.searchsorted(H["end"], L["end"][u], side="right")) - 1
    h, l, start = list(H["h"][:j+1]), list(H["l"][:j+1]), list(H["start"][:j+1])
    x0 = int(np.searchsorted(L["start"], H["end"][j]))
    if x0 <= u:
        h.append(L["h"][x0:u+1].max()); l.append(L["l"][x0:u+1].min()); start.append(L["start"][x0])
    h, l = np.array(h), np.array(l)
    iz = int(np.flatnonzero(np.isclose(h, z, atol=1e-7, rtol=0))[-1])
    ia = int(np.flatnonzero(np.isclose(l[:iz+1], a, atol=1e-7, rtol=0))[-1])
    # M15 bar that made the end
    ti = int(np.flatnonzero(np.isclose(L["h"][:u+1], z, atol=1e-7, rtol=0))[-1])
    return j, ia, iz, ti, H["a"][j]


LOW10 = {}
def low10(htf, s):
    if (htf, s) not in LOW10: LOW10[htf, s] = lows_k(own.mirror(D.B[htf], s), 10)
    return LOW10[htf, s]


def entry_minute(b):
    i = int(np.searchsorted(D.t, np.datetime64(pd.Timestamp(b["time"]) + pd.Timedelta(minutes=1), "ns")))
    return i if i < N else None


CACHE = {}
def outcomes(v, b):
    key = (v["htf"], v["s"], b["u"], b["a"], b["z"])
    if key in CACHE: return CACHE[key]
    q, i, s = own.entry_row(v, b), entry_minute(b), v["s"]
    C, z, stop = s * q["close"], s * q["wtop"], s * q["stop"]
    atr = wave_info(v, b)[4]
    px = s * (W.ask if s > 0 else W.bid)[0][i]
    res = dict(frozen=trade(s, i, stop, C + 0.2 * (z - C)), extreme=trade(s, i, stop, z),
               sym=trade(s, i, px - atr, px + atr))
    CACHE[key] = res
    return res


def properties(v, b):
    q = own.entry_row(v, b); s, u = v["s"], b["u"]
    j, ia, iz, ti, atr = wave_info(v, b)
    a, z, C = b["a"], b["z"], b["c"]
    L = own.mirror(M15, s); H = own.mirror(D.B[v["htf"]], s)
    i = entry_minute(b)
    spread = (W.ask[0][i] - W.bid[0][i]) / PIP
    before = [p for p in low10(v["htf"], s) if p + 10 <= j and p < iz]
    a10 = H["l"][before[-1]] if before else np.nan
    bigger = bool(before) and a10 < a - 1e-7
    tp = 0.2 * (z - C) / PIP
    sp = 1.5 * (C - b["stop"]) / PIP
    return dict(htf=v["htf"], s=s, time=pd.Timestamp(b["time"]), u=u,
                wave_bars=iz - ia, height_pips=(z - a) / PIP, height_atr=(z - a) / atr, depth=(z - C) / (z - a),
                hours_since_end=float((L["end"][u] - L["end"][ti]) / np.timedelta64(1, "h")),
                target_pips=tp, spread_pips=spread, target_spread=tp / spread, stop_pips=sp, stop_target=sp / tp,
                signal_range_atr=(L["h"][u] - L["l"][u]) / L["a"][u-1], bigger_low=int(bigger),
                move50_pips=(a - a10) * 0.5 / PIP if bigger else 0.0, no_low10=int(not before))


def detect_obvious(htf, s):
    """own.detect with the wave start = latest confirmed 10/10 low, and the length/height filter at the touch."""
    L, H = own.mirror(M15, s), own.mirror(D.B[htf], s)
    S = own.states_by_frame(D, s)
    st, flip, _, _ = S[htf]
    lows = low10(htf, s)
    nclosed = {tf: np.searchsorted(D.B[tf]["end"], L["end"], side="right") - 1 for tf in ("H1", "H4", "D")}
    ok = np.ones(len(L["c"]), bool)
    for tf in {htf, "H4", "D"}:
        j = nclosed[tf]
        ok &= (j >= 0) & (S[tf][0][np.clip(j, 0, None)] == 1)
    J = nclosed[htf]
    a15, h, l, c, o = L["a"], L["h"], L["l"], L["c"], L["o"]
    lo_i = np.searchsorted(L["start"], H["start"]); hi_i = np.searchsorted(L["start"], H["end"])
    first_after = hi_i
    visits = []; cur_top = None; vis = None; state_j = -2; top_h = None; form_i = -1; done = False
    nk = 0
    for u in range(len(c)):
        j = J[u]
        if j != state_j:
            if j >= 0 and st[j] == 1:
                f = flip[j]; top_h = f + int(np.argmax(H["h"][f:j+1]))
            else:
                top_h = None
            state_j = j; form_i = -1
            if j >= 0:
                s0 = first_after[j]
                if s0 < u: form_i = s0 + int(np.argmax(h[s0:u]))
            while nk < len(lows) and lows[nk] + 10 <= j: nk += 1
        if j >= 0 and u >= first_after[j] and (form_i < 0 or h[u] > h[form_i]):
            form_i = u
        lev = None
        if top_h is not None:
            known = lows[:nk]
            formh = h[form_i] if form_i >= 0 else -np.inf
            if formh > H["h"][top_h]:
                if known:
                    q = known[-1]; lev = (H["l"][q], formh, form_i, q, j + 1)
            else:
                before = [q for q in known if q < top_h]
                if before:
                    q = before[-1]
                    kk = q + int(np.argmax(H["h"][q:j+1]))
                    x, y = lo_i[kk], hi_i[kk]
                    lev = (H["l"][q], H["h"][kk], x + int(np.argmax(h[x:y])), q, kk)
        if lev is None or not lev[1] > lev[0]:
            cur_top = None; vis = None; continue
        a, z, ti, q, kk = lev
        if ti != cur_top:
            cur_top = ti; vis = None; done = False
        if done or u <= ti:
            continue
        wbar_of_top = np.searchsorted(H["start"], L["start"][ti], side="right") - 1
        dead = j > wbar_of_top and H["c"][j] < z - 0.786 * (z - a)
        if vis is None:
            if dead: done = True; continue
            if l[u] <= z - 0.5 * (z - a):
                if ok[u] and kk - q >= 10 and (z - a) >= 3 * H["a"][j]:
                    vis = dict(htf=htf, s=s, u=u, start=L["end"][u], end=L["end"][u], bars=[])
                    visits.append(vis)
                else:
                    done = True; continue
            else:
                continue
        elif dead:
            done = True; continue
        vis["end"] = L["end"][u]
        stop = z - 0.786 * (z - a) - 0.5 * a15[u]
        vis["bars"].append(dict(u=u, ok=bool(ok[u]), up=bool(u > 0 and c[u] > c[u-1] and c[u] > o[u]),
                                a=a, z=z, c=c[u], stop=stop, sstart=a - 0.5 * a15[u], time=L["end"][u]))
    return visits


def evaluate(vis):
    """Entries of a visit list: properties, R/pips per exit, mean of the eligible in-visit bars (random baseline)."""
    byid = {id(v): v for v in vis}
    rows = own.rows_for(vis, "E2")
    out, pools = [], []
    for r in rows.itertuples():
        v = byid[r.visit]; b = next(x for x in v["bars"] if x["u"] == r.u)
        end = np.datetime64(own.YEARS[r.year][1])
        bars = [x for x in v["bars"][1:] if x["ok"] and x["time"] < end and own.entry_row(v, x) and entry_minute(x) is not None]
        res = outcomes(v, b)
        row = dict(year=r.year, **properties(v, b))
        pool = {}
        for e in EXITS:
            pool[e] = np.array([(outcomes(v, x)[e] or (0, 0, 0))[1] for x in bars])
            pips, R, op = res[e] or (np.nan, np.nan, 0)
            row.update({f"pips_{e}": pips, f"R_{e}": R, f"open_{e}": op, f"rand_{e}": pool[e].mean(), f"ex_{e}": R - pool[e].mean()})
        out.append(row); pools.append(pool)
    return pd.DataFrame(out), pools


def summary(d, pools, label, rng):
    out = []
    for e in EXITS:
        for y in (1, 2):
            ix = np.flatnonzero((d.year == y).values)
            g = d.iloc[ix].dropna(subset=[f"R_{e}"])
            R = g[f"R_{e}"]
            sim = sum(pools[i][e][rng.integers(len(pools[i][e]), size=5000)] for i in ix if not np.isnan(d[f"R_{e}"].iat[i]))
            out.append(dict(group=label, exit=e, year=y, n=len(g), avgR=round(R.mean(), 3) if len(g) else np.nan,
                            totR=round(R.sum(), 2), win=round(100 * (R > 0).mean(), 1) if len(g) else np.nan,
                            pips=round(g[f"pips_{e}"].sum()), rand_totR=round(float(g[f"rand_{e}"].sum()), 2),
                            excess_avgR=round(g[f"ex_{e}"].mean(), 3) if len(g) else np.nan,
                            p_rand=round(float((sim >= R.sum() - 1e-9).mean()), 3) if len(g) else np.nan,
                            open_at_end=int(g[f"open_{e}"].sum())))
    return out


def main():
    rng = np.random.default_rng(5)
    d, pools = evaluate(own.all_visits(D))
    print("frozen entries", d.groupby("year").size().to_dict(), flush=True)
    d.round(3).to_csv(T / "entries.csv", index=False)

    med = {k: d[k].median() for k in ("wave_bars", "height_pips", "height_atr", "depth", "hours_since_end", "target_pips",
                                      "target_spread", "stop_target", "signal_range_atr")}
    splits = {f"{k} <= {v:.3g} (median)": (d[k] <= v).values for k, v in med.items()}
    splits.update({"wave_bars < 6": (d.wave_bars < 6).values, "wave_bars < 10": (d.wave_bars < 10).values,
                   "bigger_low below start": (d.bigger_low == 1).values, "depth >= 0.618": (d.depth >= .618).values})
    assert len(splits) == 13

    groups = summary(d, pools, "all", rng)
    for name, m in splits.items():
        for flag, side in ((True, "A"), (False, "B")):
            ix = np.flatnonzero(m == flag)
            groups += summary(d.iloc[ix].reset_index(drop=True), [pools[i] for i in ix], f"{name} | {side}", rng)
    for lab, lo, hi in (("<50", -9, .5), ("50-61.8", .5, .618), ("61.8-78.6", .618, .786), (">=78.6", .786, 9)):
        ix = np.flatnonzero(((d.depth >= lo) & (d.depth < hi)).values)
        if len(ix):
            groups += summary(d.iloc[ix].reset_index(drop=True), [pools[i] for i in ix], f"depth bin {lab}", rng)
    pd.DataFrame(groups).to_csv(T / "groups.csv", index=False)

    # flags and chance
    M = np.array(list(splits.values()))                      # 13 x n
    years = d.year.values
    res_all = []
    for kind in ("R", "ex"):
        Y = d[[f"{kind}_{e}" for e in EXITS]].values            # n x 3
        def diffs(Y):
            out = {}
            for part, sel in (("y1", years == 1), ("y2", years == 2), ("all", years > 0)):
                y = Y[sel]; ok = ~np.isnan(y); y0 = np.nan_to_num(y)
                A = M[:, sel].astype(float); B = 1 - A
                out[part] = (A @ y0) / (A @ ok) - (B @ y0) / (B @ ok)
            return out
        obs = diffs(Y)
        nsim = 10000
        sim_all = np.empty((nsim, 13, 3)); same = np.empty((nsim, 13, 3), bool)
        i1, i2 = np.flatnonzero(years == 1), np.flatnonzero(years == 2)
        for n in range(nsim):
            perm = np.arange(len(d)); perm[i1] = rng.permutation(i1); perm[i2] = rng.permutation(i2)
            x = diffs(Y[perm])
            sim_all[n] = x["all"]; same[n] = np.sign(x["y1"]) == np.sign(x["y2"])
        p = (np.abs(sim_all) >= np.abs(obs["all"]) - 1e-12).mean(0)
        obs_same = np.sign(obs["y1"]) == np.sign(obs["y2"])
        # p of each shuffled draw against the same null, for the count of "flag and p<=.05"
        crit = np.quantile(np.abs(sim_all), .95, axis=0)
        flags = same.sum((1, 2)); strong = (same & (np.abs(sim_all) >= crit)).sum((1, 2))
        ost = int((obs_same & (p <= .05)).sum())
        print(f"{kind}: flagged {int(obs_same.sum())}/39 (chance mean {flags.mean():.1f}, 95% {np.quantile(flags,.95):.0f}); "
              f"flagged and p<=.05 {ost} (chance mean {strong.mean():.2f}, 95% {np.quantile(strong,.95):.0f}, P(>=obs) {(strong>=ost).mean():.3f})")
        for i, name in enumerate(splits):
            for k, e in enumerate(EXITS):
                res_all.append(dict(measure=kind, split=name, exit=e, nA=int(M[i].sum()), nB=int((~M[i]).sum()),
                                    diff_y1=round(obs["y1"][i, k], 3), diff_y2=round(obs["y2"][i, k], 3),
                                    diff_all=round(obs["all"][i, k], 3), same_sign=bool(obs_same[i, k]), p=round(float(p[i, k]), 3)))
    F = pd.DataFrame(res_all); F.to_csv(T / "splits.csv", index=False)
    pd.set_option("display.width", 250)
    print(F[F.same_sign].to_string(index=False))
    print(d[list(med) + ["spread_pips", "stop_pips", "move50_pips"]].describe().round(2).T.to_string())
    print("bigger_low", d.groupby("year").bigger_low.sum().to_dict(), "move50 median when yes",
          round(d[d.bigger_low == 1].move50_pips.median(), 1), "no_low10", int(d.no_low10.sum()))
    print("wave<6", int((d.wave_bars < 6).sum()), "wave<10", int((d.wave_bars < 10).sum()),
          "target<5pips", int((d.target_pips < 5).sum()), "stop_target>=4", int((d.stop_target >= 4).sum()),
          "signal>=2ATR", int((d.signal_range_atr >= 2).sum()), "htf", d.htf.value_counts().to_dict())

    # obvious wave
    vis2 = [v for htf in ("H4", "H1") for s in (1, -1) for v in detect_obvious(htf, s)]
    o, opools = evaluate(vis2)
    o.round(3).to_csv(T / "obvious_entries.csv", index=False)
    cmp_ = pd.DataFrame(summary(d, pools, "frozen wave", rng) + summary(o, opools, "obvious wave", rng))
    cmp_.to_csv(T / "obvious_vs_frozen.csv", index=False)
    print(cmp_.to_string(index=False))
    for lab, x in (("frozen", d), ("obvious", o)):
        for y, (p0, p1) in own.YEARS.items():
            wk = (p1 - p0).days / 7
            g = x[x.year == y]
            print(lab, "year", y, "n", len(g), "per week", round(len(g) / wk, 2), g.htf.value_counts().to_dict(),
                  "median bars", g.wave_bars.median(), "median height pips", round(g.height_pips.median()),
                  "target med", round(g.target_pips.median(), 1), "stop med", round(g.stop_pips.median(), 1))
    print("obvious: min bars", o.wave_bars.min(), "shared signal bars with frozen",
          len(set(zip(o.u, o.s)) & set(zip(d.u, d.s))))


if __name__ == "__main__":
    main()
