import sys, json, time
import numpy as np
sys.path.insert(0, "/home/user/fx-royal-road-monitor/src")
from algos import *

t, o, h, l, c = load()
n = len(c)
atr = wilder_atr(h, l, c)
ATRP = atr / PIP
R = {}   # results rows
print("bars", n, "ATR pips median %.2f mean %.2f p10 %.2f p90 %.2f" % (np.median(ATRP), ATRP.mean(), *np.percentile(ATRP, [10, 90])))


def skel_metrics(piv, lo=None, hi=None, use_close=False):
    """piv: list of (idx, kind, price) sorted by idx."""
    piv = sorted(piv, key=lambda p: p[0])  # stable: keeps chronological order of same-bar pivots
    m = {}
    H_, L_ = (c, c) if use_close else (h, l)
    idx = np.array([p[0] for p in piv]); kd = np.array([p[1] for p in piv]); pr = np.array([p[2] for p in piv])
    span = (hi - lo) if lo is not None else n
    m["n"] = len(piv)
    m["per100"] = 100 * len(piv) / span
    if len(piv) < 3:
        return m
    m["alt"] = float(np.mean(kd[1:] != kd[:-1]))
    # reconstruction vs close on [first, last]
    xs = np.arange(idx[0], idx[-1] + 1)
    # same-index high+low: np.interp needs increasing x; nudge duplicates
    ix = idx.astype(float).copy()
    for i in range(1, len(ix)):
        if ix[i] <= ix[i - 1]: ix[i] = ix[i - 1] + 1e-6
    sk = np.interp(xs, ix, pr)
    err = np.abs(sk - c[xs])
    m["mae_pip"] = float(err.mean() / PIP)
    m["mae_atr"] = float((err / atr[xs]).mean())
    # envelope violation: price between two consecutive pivots escapes them
    viol = 0; tot = 0
    for a in range(len(piv) - 1):
        i0, i1 = idx[a], idx[a + 1]
        if i1 == i0: continue
        tot += 1
        top = max(pr[a], pr[a + 1]); bot = min(pr[a], pr[a + 1])
        if H_[i0:i1 + 1].max() - top > 0.05 * PIP or bot - L_[i0:i1 + 1].min() > 0.05 * PIP: viol += 1
    m["env_viol"] = viol / max(tot, 1)
    legs = np.abs(np.diff(pr)) / PIP; durs = np.diff(idx)
    m["leg_pip_med"] = float(np.median(legs)); m["leg_bars_med"] = float(np.median(durs))
    return m


def lag_metrics(ev):
    lag = np.array([e[0] - e[1] for e in ev])
    gb = np.array([abs(c[e[0]] - e[3]) for e in ev])
    ga = np.array([abs(c[e[0]] - e[3]) / atr[e[0]] for e in ev])
    return dict(lag_mean=float(lag.mean()), lag_med=float(np.median(lag)), lag_p90=float(np.percentile(lag, 90)), lag_max=int(lag.max()),
                giveback_pip=float(gb.mean() / PIP), giveback_atr=float(ga.mean()))


def repaint_online(fn, step=1):
    """fn(m) -> events on prefix of length m. Returns (repaint_rate, n_ever)."""
    ever = {}
    for m in range(30, n + 1, step):
        for e in fn(m):
            ever.setdefault((e[1], e[2]), e[3])
    final = {(e[1], e[2]): e[3] for e in fn(n)}
    gone = [k for k in ever if k not in final or final[k] != ever[k]]
    return len(gone) / max(len(ever), 1), len(ever)


def prov_stats(ev, prov):
    """Naive-display repaint: distinct provisional tips ever displayed that never became a pivot."""
    conf = {(e[1], e[2]) for e in ev}
    shown = {p for p in prov if p is not None}
    never = [p for p in shown if p not in conf]
    return len(never) / max(len(shown), 1)


def add(name, ev, prov=None, repaint=None, extra=None):
    piv = [(e[1], e[2], e[3]) for e in ev]
    m = skel_metrics(piv, use_close=name.startswith('e_dc')); m.update(lag_metrics(ev))
    if prov is not None: m["prov_tip_never_pivot"] = prov_stats(ev, prov)
    if repaint is not None: m["repaint"] = repaint
    if extra: m.update(extra)
    R[name] = m
    return m

# sanity: causal ATR on prefix == prefix of ATR
for m_ in (50, 400, 900):
    assert np.allclose(wilder_atr(h[:m_], l[:m_], c[:m_]), atr[:m_])

EV = {}
# (b) fixed pip zigzag
for p in (3, 5, 8, 12):
    ev, prov = zigzag_fixed_pips(h, l, c, p)
    rp, _ = repaint_online(lambda m, p=p: zigzag_fixed_pips(h[:m], l[:m], c[:m], p)[0], step=3)
    add(f"b_zz_fixed_{p}pip", ev, prov, rp); EV[f"b_zz_fixed_{p}pip"] = ev
# (c) ATR zigzag
KS = (1.0, 1.5, 2.0, 2.5, 3.0, 4.0, 5.0, 6.0)
for k in KS:
    ev, prov = zigzag_atr(h, l, c, atr, k)
    rp, _ = repaint_online(lambda m, k=k: zigzag_atr(h[:m], l[:m], c[:m], wilder_atr(h[:m], l[:m], c[:m]), k)[0], step=3) if k in (1.0, 2.0, 4.0) else (None, 0)
    add(f"c_zz_atr_k{k}", ev, prov, rp); EV[f"c_zz_atr_k{k}"] = ev
# (d) fractals
for N in (2, 3, 5, 8):
    for strict in (True, False):
        ev = fractal(h, l, N, strict)
        nm = f"d_fractal_N{N}" + ("" if strict else "_tie")
        rp, _ = repaint_online(lambda m, N=N, s=strict: fractal(h[:m], l[:m], N, s), step=7)
        add(nm, ev, None, rp); EV[nm] = ev
# (e) DC
for th in (0.0002, 0.0003, 0.0005, 0.001):
    ev, prov, osr = directional_change(c, th)
    rp, _ = repaint_online(lambda m, th=th: directional_change(c[:m], th)[0], step=3)
    add(f"e_dc_{th*100:.2f}pct", ev, prov, rp, dict(os_over_theta_mean=float(np.mean(osr)) if osr else None, thr_pips=th * c.mean() / PIP))
    EV[f"e_dc_{th*100:.2f}pct"] = ev
# (g) hierarchical
for ks in ((1.0, 2.0, 4.0), (1.5, 3.0, 6.0), (2.0, 4.0, 8.0)):
    lv = hierarchical(h, l, c, atr, ks)
    for j, ev in enumerate(lv):
        nm = f"g_hier_{ks[0]}-{ks[1]}-{ks[2]}_L{j}(k={ks[j]})"
        rp = None
        if ks == (1.0, 2.0, 4.0) or ks == (1.5, 3.0, 6.0):
            rp, _ = repaint_online(lambda m, ks=ks, j=j: hierarchical(h[:m], l[:m], c[:m], atr[:m], ks)[j], step=6)
        if len(ev) >= 3:
            lowset = {(e[1], e[2]) for e in lv[j - 1]} if j else None
            nest = None if j == 0 else float(np.mean([(e[1], e[2]) in lowset for e in ev]))
            add(nm, ev, None, rp, dict(nested_in_lower=nest)); EV[nm] = ev

# nestedness of independent zigzags
def nest(a, b):
    sb = {(e[1], e[2]) for e in EV[b]}
    return float(np.mean([(e[1], e[2]) in sb for e in EV[a]]))
NEST = {
 "indep zz_atr k2 in k1": nest("c_zz_atr_k2.0", "c_zz_atr_k1.0"),
 "indep zz_atr k4 in k2": nest("c_zz_atr_k4.0", "c_zz_atr_k2.0"),
 "indep zz_atr k1.5 in k1": nest("c_zz_atr_k1.5", "c_zz_atr_k1.0"),
 "indep zz_atr k3 in k1.5": nest("c_zz_atr_k3.0", "c_zz_atr_k1.5"),
 "indep zz_atr k6 in k3": nest("c_zz_atr_k6.0", "c_zz_atr_k3.0"),
 "zz_fixed 8pip in 5pip": nest("b_zz_fixed_8pip", "b_zz_fixed_5pip"),
 "zz_fixed 12pip in 8pip": nest("b_zz_fixed_12pip", "b_zz_fixed_8pip"),
 "fractal N5 in N3": nest("d_fractal_N5", "d_fractal_N3"),
 "fractal N8 in N5": nest("d_fractal_N8", "d_fractal_N5"),
 "dc 0.05% in 0.03%": nest("e_dc_0.05pct", "e_dc_0.03pct"),
}
# sensitivity: elasticity of swing count wrt threshold
ks = np.array(KS); cnt = np.array([R[f"c_zz_atr_k{k}"]["n"] for k in KS])
SENS = {"zz_atr count by k": dict(zip(map(str, KS), map(int, cnt))),
        "zz_atr elasticity dlogN/dlogk": float(np.polyfit(np.log(ks), np.log(cnt), 1)[0])}
ps = np.array([3, 5, 8, 12]); cp = np.array([R[f"b_zz_fixed_{p}pip"]["n"] for p in ps])
SENS["zz_fixed elasticity"] = float(np.polyfit(np.log(ps), np.log(cp), 1)[0])
Ns = np.array([2, 3, 5, 8]); cN = np.array([R[f"d_fractal_N{N}"]["n"] for N in Ns])
SENS["fractal count by N"] = dict(zip(map(str, Ns), map(int, cN)))
SENS["fractal elasticity dlogN/dlogN"] = float(np.polyfit(np.log(Ns), np.log(cN), 1)[0])

# (f) PIP / RDP (offline) -----------------------------------------------
def pip_row(name, fn, step=2):
    final = fn(c)
    interior = set(final[1:-1])
    ever = {}; last_absent = {}
    for m in range(30, n + 1, step):
        pts = set(fn(c[:m])[1:-1])
        for p in pts: ever.setdefault(p, m - 1)
        for p in ever:
            if p not in pts: last_absent[p] = m - 1
    gone = [p for p in ever if p not in interior]
    # effective lag: first time after which the point stays for good
    lags = []
    for p in interior:
        st = max(ever.get(p, n - 1), last_absent.get(p, -1) + step)
        lags.append(st - p)
    y = c[final]
    turn = [(y[i] - y[i - 1]) * (y[i + 1] - y[i]) < 0 for i in range(1, len(final) - 1)]
    kinds = [(+1 if y[i] > y[i - 1] else -1) for i in range(1, len(final) - 1)]
    piv = [(final[i], kinds[i - 1], y[i]) for i in range(1, len(final) - 1)]
    m_ = skel_metrics(piv, use_close=True)
    m_["alt"] = float(np.mean(turn))  # share of kept points that are real turning points
    m_.update(repaint=len(gone) / max(len(ever), 1), lag_mean=float(np.mean(lags)), lag_med=float(np.median(lags)),
              lag_p90=float(np.percentile(lags, 90)), lag_max=int(np.max(lags)), offline=True)
    R[name] = m_; EV[name] = [(None, p[0], p[1], p[2]) for p in piv]

medatr = float(np.median(atr))
for k in (1.0, 2.0, 3.0):
    pip_row(f"f_pipVD_eps{k}xATRmed", lambda y, k=k: pip_threshold(y, k * medatr))
xs = medatr / 3.0   # 1 bar ~ 1/3 ATR horizontally
pip_row("f_rdp_perp_eps1xATRmed", lambda y: rdp_perp(y, 1.0 * medatr, xs))
pip_row("f_pip_fixed_1per8bars", lambda y: pip_fixed_count(y, max(3, len(y) // 8)), step=12)

# (a) repo method -------------------------------------------------------
from fx_monitor.live.pivots_v2 import detect_multi_scale_pivots
from fx_monitor.live.candle import Candle
from fx_monitor.live.atr import atr as repo_atr
from fx_monitor.live import structure_detector as sd
import datetime as dt
raw = json.load(open(DATA))
try:
    cands = [Candle(**x) for x in raw]
except Exception as ex:
    print("Candle ctor failed:", ex); raise
W = 60
# verify my re-implementation against the real function on a few windows
for s in (0, 300, 777, 1200):
    win = cands[s:s + W]; a = repo_atr(win, period=14)
    real = [(p.index, +1 if p.kind == "HIGH" else -1, p.price, p.scale) for p in detect_multi_scale_pivots(win, atr_m5=a)]
    mine = repo_pivots(h[s:s + W], l[s:s + W], a)
    assert real == mine, (s, real[:3], mine[:3])
print("repo re-implementation matches real detect_multi_scale_pivots")

reports = {}   # (abs idx, kind) -> list of (t, scale)
winstats = []; dow = []; pat = dict(double_top=0, double_bottom=0, hs=0, triangle=0, chan=0, tl_h=0, tl_l=0)
nwin = 0
for te in range(W - 1, n):
    s = te - W + 1
    a = repo_atr(cands[s:te + 1], period=14)
    pv = repo_pivots(h[s:te + 1], l[s:te + 1], a)
    for (i, kd, p, sc) in pv:
        reports.setdefault((s + i, kd), []).append((te, sc))
    cur = {(s + i, kd) for (i, kd, p, sc) in pv}
    winstats.append(dict(te=te, n=len(pv), micro=sum(x[3] == "micro" for x in pv), swing=sum(x[3] == "swing" for x in pv),
                         major=sum(x[3] == "major" for x in pv), cur=cur, s=s,
                         **{k: v for k, v in skel_metrics([(s + i, kd, p) for (i, kd, p, sc) in pv], s, te + 1).items() if k in ("alt", "mae_pip", "mae_atr", "env_viol")}))
    pd_ = [dict(index=i, price=p, kind="HIGH" if kd > 0 else "LOW", scale=sc) for (i, kd, p, sc) in pv]
    ds = sd.detect_dow_state(pd_); dow.append((ds.state, ds.reason))
    if te % 5 == 0:
        nwin += 1
        pat["double_top"] += sd.detect_double_top(pd_) is not None
        pat["double_bottom"] += sd.detect_double_bottom(pd_) is not None
        pat["hs"] += sd.detect_head_and_shoulders(pd_) is not None
        pat["triangle"] += sd.detect_triangle(pd_) is not None
        pat["chan"] += len(sd.detect_channels(pd_)) > 0
        pat["tl_h"] += len(sd.enumerate_trendlines(pd_, kind="HIGH"))
        pat["tl_l"] += len(sd.enumerate_trendlines(pd_, kind="LOW"))
# repaint: reported once, later absent while still detectable as micro (idx-2 >= s, idx+2 <= te)
wd = {w["te"]: w for w in winstats}
gone = 0; relabel = 0; downgrade = 0
for key, reps in reports.items():
    idx = key[0]; ts = {r[0] for r in reps}
    first = min(ts)
    vanished = any((te not in ts) for te in range(first, min(n, idx + W - 2)) if idx - 2 >= te - W + 1)
    gone += vanished
    scs = [r[1] for r in sorted(reps)]
    rank = {"micro": 0, "swing": 1, "major": 2}
    relabel += len(set(scs)) > 1
    downgrade += any(rank[b] < rank[a] for a, b in zip(scs[:-1], scs[1:]))
A = dict(
    windows=len(winstats),
    pivots_per_window_mean=float(np.mean([w["n"] for w in winstats])),
    micro_mean=float(np.mean([w["micro"] for w in winstats])), swing_mean=float(np.mean([w["swing"] for w in winstats])),
    major_mean=float(np.mean([w["major"] for w in winstats])),
    per100=float(np.mean([w["n"] for w in winstats]) / W * 100),
    alt=float(np.nanmean([w.get("alt", np.nan) for w in winstats])),
    mae_pip=float(np.nanmean([w.get("mae_pip", np.nan) for w in winstats])),
    mae_atr=float(np.nanmean([w.get("mae_atr", np.nan) for w in winstats])),
    env_viol=float(np.nanmean([w.get("env_viol", np.nan) for w in winstats])),
    distinct_pivots_ever=len(reports), repaint=gone / len(reports), relabel_rate=relabel / len(reports), downgrade_rate=downgrade / len(reports),
    dow_counts={k: sum(1 for d in dow if d[0] == k) for k in set(d[0] for d in dow)},
    dow_insufficient=float(np.mean([d[1] == "insufficient swing pivots" for d in dow])),
    dow_flip_rate_per_bar=float(np.mean([dow[i][0] != dow[i - 1][0] for i in range(1, len(dow))])),
    windows_with_lt4_swingmajor=float(np.mean([(w["swing"] + w["major"]) < 4 for w in winstats])),
    pattern_hit_share={k: v / nwin for k, v in pat.items()},
)
# swing+major-only skeleton quality (what Dow/double-top code consumes)
sm = []
for te in range(W - 1, n, 3):
    s = te - W + 1; a = repo_atr(cands[s:te + 1], period=14)
    pv = [(s + i, kd, p) for (i, kd, p, sc) in repo_pivots(h[s:te + 1], l[s:te + 1], a) if sc != "micro"]
    sm.append(skel_metrics(pv, s, te + 1))
A["swingmajor_only"] = {k: float(np.nanmean([x.get(k, np.nan) for x in sm])) for k in ("per100", "alt", "mae_pip", "mae_atr", "env_viol")}
# full-series run for charts
full = repo_pivots(h, l, float(np.median(atr)))
R["a_repo_fullseries_all"] = dict(skel_metrics([(i, kd, p) for i, kd, p, sc in full]), lag_note="2/5/10 bars by construction")
R["a_repo_fullseries_swing+major"] = skel_metrics([(i, kd, p) for i, kd, p, sc in full if sc != "micro"])
EV["a_repo_full"] = full
# same index both HIGH and LOW?
A["same_bar_high_and_low"] = sum(1 for (i, kd) in reports if (i, -kd) in reports and kd > 0)

# data facts
D = dict(bars=n, zero_range_share=float(np.mean(h == l)), median_range_pip=float(np.median(h - l) / PIP),
         price_step_pip=float(np.median(np.diff(np.unique(np.r_[h, l])))/PIP),
         equal_high_prev=float(np.mean(h[1:] == h[:-1])), equal_low_prev=float(np.mean(l[1:] == l[:-1])),
         open_at_extreme=float(np.mean((o == h) | (o == l))), close_at_extreme=float(np.mean((c == h) | (c == l))),
         atr_pip_median=float(np.median(ATRP)))
json.dump(dict(R=R, NEST=NEST, SENS=SENS, REPO=A, DATA=D), open("results.json", "w"), indent=1, default=str)
import pickle; pickle.dump(EV, open("ev.pkl", "wb"))

cols = ["n", "per100", "alt", "env_viol", "mae_pip", "mae_atr", "leg_pip_med", "leg_bars_med", "lag_mean", "lag_p90", "lag_max", "giveback_pip", "giveback_atr", "repaint", "prov_tip_never_pivot", "nested_in_lower"]
print("%-40s" % "algo" + "".join("%9s" % x[:8] for x in cols))
for k, m in R.items():
    print("%-40s" % k[:40] + "".join(("%9.2f" % m[x]) if isinstance(m.get(x), (int, float)) else "%9s" % "-" for x in cols))
print(json.dumps(NEST, indent=1)); print(json.dumps(SENS, indent=1)); print(json.dumps(A, indent=1)); print(json.dumps(D, indent=1))
for k in R:
    if k.startswith("e_dc"): print(k, "OS/theta", R[k].get("os_over_theta_mean"), "thr pips", R[k].get("thr_pips"))
