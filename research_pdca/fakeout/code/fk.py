"""Fakeout / shake-out, chart-place stops, exits, reverse. Experiment; ../PLAN.md.
usage: python fk.py <big|small> <scratch dir>"""
import ctypes, subprocess, sys
from pathlib import Path

sys.dont_write_bytecode = True
SIZE = sys.argv[1]
SCR = Path(sys.argv[2]) / SIZE
SCR.mkdir(parents=True, exist_ok=True)
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = HERE.parent / "tables"
RR = ROOT / "research_pdca/royal_repair"
sys.path.insert(0, str(RR / "code"))
sys.argv = [sys.argv[0], "-", str(SCR)]
import numpy as np
import pandas as pd
import run as R
import lists as LS
import data, filters as F, scan as S, zonefirst as Z, ground as G, k30why as K
from common import pivot_flags

PIP, DRAWS, W, LOOK, EXTRA = 0.01, 1000, 5, 250, 0.5
FR, T1, NM, mk, YEARS = R.FR, R.T1, R.NM, R.mk, R.YEARS
P_ = R.P
subprocess.run(["gcc", "-O2", "-shared", "-fPIC", str(HERE / "post.c"), "-o", str(SCR / "post.so")], check=True)
CL = ctypes.CDLL(str(SCR / "post.so"))
GR = G.Ground(mk)
BIG = 1e9
LISTS = [("triple", "ABC"), ("two", "AB_BC_AC"), ("A", "A"), ("B", "B_all"), ("C", "C")]


def Ci(a, t=np.int64):
    return np.ascontiguousarray(a, t)


# ------------------------------------------------ frames
class Ctx:
    """chart places of one ladder and side, buy form"""
    memo = {}

    def __init__(self, ladder, s):
        self.htf, self.ltf = ladder.split(">")
        self.s, self.ladder = s, ladder
        self.L = data.mirror(mk.bars(self.ltf), s)
        self.H = data.mirror(mk.bars(self.htf), s)
        self.Dd = data.mirror(mk.bars("D"), s)
        piv = {}
        for k, b in (("L", self.L), ("H", self.H), ("D", self.Dd)):
            hi, lo = pivot_flags(b.h, b.l, W)
            piv[k] = (np.flatnonzero(hi), np.flatnonzero(lo))
        self.piv = piv
        self.nh = np.searchsorted(self.H.end, self.L.end, side="right")
        self.nd = np.searchsorted(self.Dd.end, self.L.end, side="right")
        self.hmem, self.emem = {}, {}

    @classmethod
    def get(cls, ladder, s):
        if (ladder, s) not in cls.memo:
            cls.memo[ladder, s] = cls(ladder, int(s))
        return cls.memo[ladder, s]

    def recent(self, k, n, which):
        p = self.piv[k][which]
        return p[np.searchsorted(p, n - LOOK):np.searchsorted(p, n - 1 - W, side="right")]

    def flips(self, side, n):
        d, _ = GR.frame(side, self.htf, n)
        if len(d) < 3 * W or not np.isfinite(d.atr.values[-1]):
            return []
        return [(lo, hi) for lo, hi, diff, brk, _ in K.flip_pairs(d) if diff <= Z.BL.SAME and brk == 1.0]

    def higher(self, n):
        if n not in self.hmem:
            hi, lo = self.recent("H", n, 0), self.recent("H", n, 1)
            res = [-z[1] for z in self.flips(-self.s, n)]      # support broken down = resistance (near edge)
            rng = True
            if len(hi) > 1 and len(lo) > 1:
                rng = not (self.H.h[hi[-1]] > self.H.h[hi[-2]] and self.H.l[lo[-1]] > self.H.l[lo[-2]])
            self.hmem[n] = (np.r_[self.H.h[hi], res], rng, self.H.a[max(n - 1, 0)])
        return self.hmem[n]

    def at(self, e):
        if e not in self.emem:
            hp, rng, aH = self.higher(int(self.nh[e]))
            lp = self.L.h[self.recent("L", e + 1, 0)]
            dh = self.Dd.h[self.recent("D", int(self.nd[e]), 0)]
            self.emem[e] = (np.r_[hp, lp], rng, aH, dh)
        return self.emem[e]


def place(ctx, e, fill, tp):
    """buy form. -> (place or nan, w1, w2, w3)"""
    pl, rng, aH, dh = ctx.at(e)
    x = pl[(pl > fill + 1e-9) & (pl < tp - 1e-9)]
    p = x.min() if len(x) else np.nan
    w2 = bool(len(x) and p - fill < aH)
    w3 = bool(((dh > fill) & (dh <= fill + 3 * aH)).any())
    return p, rng, w2, w3


STATE = {}


def state(tf):
    if tf not in STATE:
        b = mk.bars(tf)
        st = {}
        for hf in ("D", "H4"):
            h = mk.bars(hf)
            j = np.searchsorted(h.end, b.end, side="right") - 1
            st[hf] = np.where(j >= 0, mk.state(hf, 5)[0][np.maximum(j, 0)], 0)
        STATE[tf] = (st["D"], st["H4"], pd.DatetimeIndex(b.end).hour.values)
    return STATE[tf]


# ------------------------------------------------ walking
def walk(tf, start, side, ct, stop, tp):
    pips, pin, pout, xi, res = R.walk(FR[tf], start, side, ct, stop, tp)
    return dict(pips=pips, pin=pin, pout=pout, xi=xi, res=res.astype(int))


def t2(tf, a, side, pin, P, tp):
    """a: walk with target = P (place). half out there, rest to tp with stop at entry."""
    hit = (a["res"] == 1) & (side * (a["pout"] - P) >= -1e-9)
    pips, xi = a["pips"].copy(), a["xi"].copy()
    i = np.flatnonzero(hit)
    if len(i):
        x = a["xi"][i]
        s = side[i]
        same = np.where(s > 0, R.bh[x] >= tp[i] - 1e-9, R.al[x] <= tp[i] + 1e-9)
        b = walk(tf, np.minimum(x + 1, NM - 1), s, np.zeros(len(i)), pin[i], tp[i])
        leg2 = np.where(same, s * (tp[i] - pin[i]) / PIP, s * (b["pout"] - pin[i]) / PIP)
        leg2 = np.where(same | (b["res"] == 1), leg2, np.nan)
        pips[i] = (a["pips"][i] + leg2) / 2
        xi[i] = np.where(same, x, b["xi"])
    return pips, xi


# ------------------------------------------------ summaries
def summary(pips, xi, y, z=None, geo=None):
    """pips / exit minute of one row; z: (n x DRAWS) random pips aligned with pips"""
    m = np.isfinite(pips)
    p, t = pips[m], xi[m]
    a, b = YEARS[y]
    r = dict(entries=len(pips), open=int((~m).sum()), per_week=round(len(pips) / R.WEEKS[y], 2),
             wins=int((p > 0).sum()), losses=int((p <= 0).sum()))
    if not len(p):
        return r
    cum = np.r_[0, np.cumsum(p[np.argsort(t, kind="stable")])]
    aw = p[p > 0].mean() if (p > 0).any() else np.nan
    al = -p[p <= 0].mean() if (p <= 0).any() else np.nan
    r.update(win=round(100 * (p > 0).mean(), 1), pips=round(p.sum()), yen=round(p.sum() * 100), worst=round(p.min()),
             maxdd=round((np.maximum.accumulate(cum) - cum).max()), avg_win=round(aw, 1), avg_loss=round(al, 1),
             be_real=round(100 * al / (aw + al), 1))
    if geo is not None:
        r["be_geo"] = round(100 * np.nanmean(geo[m]), 1)
    if z is not None:
        z = z[m]
        cnt = np.maximum(np.isfinite(z).sum(axis=0), 1)
        tot = np.nansum(z, axis=0, dtype=float) / cnt * len(p)
        win = (np.nan_to_num(z, nan=-1.0) > 0).sum(axis=0) / cnt * 100
        r.update(r_pips=round(tot.mean()), r_p95=round(np.quantile(tot, .95)),
                 p=round((1 + int((tot >= p.sum() - 1e-9).sum())) / (DRAWS + 1), 3), r_win=round(win.mean(), 1))
    return r


# ------------------------------------------------ one list, one year
def neckline(ctx, r):
    """break line in buy form as function of bar index (None if the row has none)"""
    L = ctx.L
    if isinstance(r.pts, str) and r.pts:
        pts = {k: int(v) for k, v in (q.split(":") for q in r.pts.split(";"))}
        if r.pattern == "IHS":
            p1, p2 = pts["N"], pts["N2"]
        elif r.pattern == "DB":
            p1 = p2 = pts["N"]
        elif "h1" in pts:
            p1, p2 = pts["h1"], pts["h2"]
        else:
            p1, p2 = pts["A"], pts["N"]
        g = 0.0 if p1 == p2 else (L.h[p2] - L.h[p1]) / (p2 - p1)
        return lambda x: L.h[p1] + g * (x - p1)
    if bool(r.C):
        v = float(r.flip_hi)
        return lambda x: v
    return None


WAVE = {}


def wave_start(ladder, s):
    if (ladder, s) not in WAVE:
        htf, ltf = ladder.split(">")
        sh = S.Shapes(mk, htf, ltf, s, dict(S.P), F.News(mk.pair))
        sh.memo = {}
        WAVE[ladder, s] = Z.waves(sh, "turn")["start"]
    return WAVE[ladder, s]


def analyse(name, d, y):
    """d: the saved repaired list rows of one year. returns dict of table -> rows, and per-trade frame"""
    d = d.reset_index(drop=True)
    n = len(d)
    out = {k: [] for k in ("shake", "stops", "mfe", "exits", "reverse", "signs", "reentry")}
    lab = dict(size=SIZE, list=name, year=y)
    tfs = d.ladder.str.split(">").str[1].values
    s = d.s.values.astype(int)
    e = d.e.values.astype(int)
    ct = d.ctype.values.astype(int)
    lv, tp = d.level.values.astype(float), d.tp.values.astype(float)
    assert n == 0 or (pd.to_datetime(d.time).between(*YEARS[y]).all())
    atr = np.array([Ctx.get(d.ladder[i], s[i]).L.a[e[i]] for i in range(n)])
    start = np.array([FR[tfs[i]].start[e[i]] for i in range(n)], np.int64)
    rng = np.random.default_rng(20261227 + sum(map(ord, name + SIZE)) + y)
    rbar = np.zeros((n, DRAWS), np.int64)
    for i in range(n):
        pool = FR[tfs[i]].pool[y, s[i]]
        rbar[i] = pool[rng.integers(len(pool), size=DRAWS)]
    groups = [(tf, np.flatnonzero(tfs == tf)) for tf in pd.unique(tfs)]

    def run_all(level, ctype, target):
        o = {k: np.zeros(n, v) for k, v in (("pips", float), ("pin", float), ("pout", float), ("xi", np.int64), ("res", int))}
        for tf, i in groups:
            w = walk(tf, start[i], s[i], ctype[i], level[i], target[i])
            for k in o:
                o[k][i] = w[k]
        o["pips"] = np.where(o["res"] == 1, o["pips"], np.nan)
        return o

    base = run_all(lv, ct, tp)
    pin = base["pin"]
    csv = d.pips.values.astype(float)
    mismatch = int((np.abs(np.nan_to_num(base["pips"] - csv)) > 0.3).sum())
    ds = np.maximum(s * (pin - lv), 0.1 * PIP)
    dt = np.maximum(s * (tp - pin), 0.1 * PIP)
    # random bars, fills
    rfill = np.zeros((n, DRAWS))
    rstart = np.zeros((n, DRAWS), np.int64)
    for i in range(n):
        F_ = FR[tfs[i]]
        rfill[i] = R.fill_prices(F_, rbar[i], np.full(DRAWS, s[i]), False)
        rstart[i] = F_.start[rbar[i]]
    rs = np.repeat(s[:, None], DRAWS, 1)

    def run_rand(st_dist, t_dist, ctype, idx=None, target=None):
        idx = np.arange(n) if idx is None else idx
        o = {k: np.full((n, DRAWS), np.nan) for k in ("pips", "pin", "pout", "xi", "res", "level", "tp")}
        level = rfill - rs * st_dist[:, None]
        tg = rfill + rs * t_dist[:, None] if target is None else target
        o["level"], o["tp"] = level, tg
        for tf, i in groups:
            i = np.intersect1d(i, idx)
            if not len(i):
                continue
            w = walk(tf, rstart[i].ravel(), rs[i].ravel(), np.repeat(ctype[i], DRAWS), level[i].ravel(), tg[i].ravel())
            for k in ("pips", "pin", "pout", "xi", "res"):
                o[k][i] = w[k].reshape(len(i), DRAWS)
        o["pips"] = np.where(o["res"] == 1, o["pips"], np.nan)
        return o

    rbase = run_rand(ds, dt, ct)

    def post(tfa, side, ctype, pinv, level, target, xi, stopped):
        m = len(side)
        out_ = {}
        ends = {}
        for N in (5, 20, 60):
            en = np.zeros(m, np.int64)
            for tf in ("M15", "M5", "M1"):
                i = np.flatnonzero(tfa == tf)
                if not len(i):
                    continue
                F_ = FR[tf]
                k = np.searchsorted(F_.start, xi[i], side="right") - 1
                k = k + N + 1
                en[i] = np.where(k < len(F_.start), F_.start[np.minimum(k, len(F_.start) - 1)], NM)
            ends[N] = np.minimum(en, NM)
        ret, depth, a2 = np.zeros(m, np.int64), np.zeros(m), np.zeros(m, np.int8)
        x = Ci(np.where(stopped, xi, -1))
        CL.post(ctypes.c_long(m), ctypes.c_long(NM), P_(x), P_(Ci(ends[60])), P_(Ci(side, np.int8)), P_(Ci(ctype, np.int8)),
                P_(Ci(pinv, float)), P_(Ci(level, float)), P_(Ci(target, float)), P_(R.bh), P_(R.bl), P_(R.ah), P_(R.al),
                P_(ret), P_(depth), P_(a2))
        for N in (5, 20, 60):
            out_[N] = stopped & (ret >= 0) & (ret < ends[N])
        return out_, depth, a2.astype(bool)

    def stopped_of(o, level, side, ctype):
        """exited by the stop (not by the target)"""
        return (o["res"] == 1) & (np.nan_to_num(o["pips"], nan=1.0) <= 0)

    lost = stopped_of(base, lv, s, ct)
    ret, depth, a2 = post(tfs, s, ct, pin, lv, tp, base["xi"], lost)
    rlost = stopped_of(rbase, None, None, None)
    rret, _, ra2 = post(np.repeat(tfs, DRAWS), rs.ravel(), np.repeat(ct, DRAWS), rbase["pin"].ravel(), rbase["level"].ravel(),
                        rbase["tp"].ravel(), np.nan_to_num(rbase["xi"].ravel(), nan=-1).astype(np.int64), rlost.ravel())
    pips = base["pips"]
    nl = int(lost.sum())
    row = dict(lab, entries=n, losers=nl, loser_pips=round(pips[lost].sum()) if nl else 0, csv_mismatch=mismatch)
    for N in (5, 20, 60):
        sh = ret[N]
        row.update({f"back{N}": int(sh.sum()), f"back{N}_pips": round(pips[sh].sum()), f"back{N}_tgt": int((sh & a2).sum()),
                    f"back{N}_tgt_pips": round(pips[sh & a2].sum()),
                    f"rand_back{N}_pct": round(100 * rret[N].sum() / max(rlost.sum(), 1), 1),
                    f"rand_back{N}_tgt_pct": round(100 * (rret[N] & ra2).sum() / max(rlost.sum(), 1), 1)})
    sh60 = ret[60]
    for q, qn in ((.5, "med"), (.75, "p75"), (.9, "p90")):
        row[f"depth_{qn}_pips"] = round(float(np.quantile(depth[sh60] / PIP, q)), 1) if sh60.any() else np.nan
        row[f"depth_{qn}_atr"] = round(float(np.quantile(depth[sh60] / atr[sh60], q)), 2) if sh60.any() else np.nan
    out["shake"].append(row)

    # ---- references and stop places (buy form)
    pull = np.zeros(n)
    refs = {k: np.full(n, np.nan) for k in ("line", "wave", "extreme")}
    near = np.full(n, np.nan)
    for i, r in enumerate(d.itertuples()):
        c = Ctx.get(r.ladder, r.s)
        fam = str(r.fam)
        if fam == "LINE":
            x = int(np.searchsorted(T1, np.datetime64(pd.Timestamp(r.opp), "ns")))
            pull[i] = R.bl[x] if r.s > 0 else -R.ah[x]
            refs["wave"][i] = wave_start(r.ladder, int(r.s))[r.e]
        else:
            pull[i] = r.bottom
            refs["wave"][i] = r.a
        refs["extreme"][i] = pull[i]
        if bool(r.C):
            refs["line"][i] = r.flip_lo
        lb = s[i] * lv[i]
        sup = [z[0] for z in c.flips(int(r.s), int(c.nh[r.e]))]
        near[i] = refs["line"][i] if bool(r.C) else (min(sup, key=lambda v: abs(v - lb)) if sup else np.nan)
    lbuy = s * lv
    for ref, v in (("line", near), ("wave", refs["wave"]), ("extreme", refs["extreme"])):
        diff = (lbuy - v) / PIP
        for cls, m in (("in_front", diff > 0.5), ("on", np.abs(diff) <= 0.5), ("beyond", diff < -0.5), ("none", ~np.isfinite(diff))):
            out.setdefault("position", []).append(dict(lab, ref=ref, where=cls, losers=int((lost & m).sum()),
                                                       back60=int((sh60 & m).sum()), true_fail=int((lost & ~sh60 & m).sum())))

    # ---- 2. stop places
    levels = {"S0": lv}
    for key, ref in (("S1", "line"), ("S2", "extreme"), ("S3", "wave")):
        levels[key] = s * (refs[ref] - 0.5 * atr)
    for key, level in levels.items():
        ok = np.isfinite(level) & (s * (pin - level) > 0)
        sub = np.flatnonzero(ok)
        if key == "S0":
            o, rz, sd, c_ = base, rbase, ds, ct
        else:
            level = np.where(ok, level, lv)
            c_ = np.zeros(n, int)
            o = run_all(level, c_, tp)
            sd = np.maximum(s * (pin - level), 0.1 * PIP)
            rz = run_rand(sd, dt, c_, idx=sub)
        geo = sd / (sd + dt)
        r = summary(o["pips"][sub], o["xi"][sub], y, rz["pips"][sub], geo[sub])
        r0 = summary(base["pips"][sub], base["xi"][sub], y)
        was = sh60[sub]
        lostb = lost[sub]
        newwin = np.nan_to_num(o["pips"][sub], nan=-1) > 0
        r.update(lab, stop=key, S0_same_pips=r0.get("pips", 0), S0_same_wins=r0.get("wins", 0), S0_same_losses=r0.get("losses", 0),
                 stop_pips_med=round(float(np.median(sd[sub] / PIP)), 1) if len(sub) else np.nan,
                 wider=int((s * (lv - level))[sub].__gt__(1e-9).sum()), rr_below2=int((dt[sub] < 2 * sd[sub]).sum()),
                 shake_to_win=int((was & newwin).sum()), shake_n=int(was.sum()), fail_to_win=int((lostb & ~was & newwin).sum()),
                 lost_bigger=int((lostb & ~newwin & (o["pips"][sub] < base["pips"][sub] - 0.05)).sum()),
                 lost_bigger_pips=round(float(np.nansum(np.where(lostb & ~newwin, np.minimum(o["pips"][sub] - base["pips"][sub], 0), 0)))),
                 saved_pips=round(float(np.nansum(np.where(lostb & newwin, o["pips"][sub] - base["pips"][sub], 0)))))
        out["stops"].append(r)

    # ---- 2b. best favourable move
    far = run_all(lv, ct, s * BIG)
    stopm = np.where(far["xi"] >= 0, far["xi"], NM)
    mf = np.zeros(n)
    CL.mfe(ctypes.c_long(n), P_(Ci(start)), P_(Ci(stopm)), P_(Ci(s, np.int8)), P_(Ci(pin, float)), P_(R.bh), P_(R.bl),
           P_(R.ah), P_(R.al), P_(mf))
    win = np.nan_to_num(pips, nan=-1) > 0
    for cls, m in (("win", win), ("shake_out", sh60), ("true_fail", lost & ~sh60)):
        if m.any():
            p, sh_ = mf[m] / PIP, mf[m] / dt[m]
            out["mfe"].append(dict(lab, cls=cls, n=int(m.sum()), mfe_p25=round(np.quantile(p, .25), 1), mfe_med=round(np.median(p), 1),
                                   mfe_p75=round(np.quantile(p, .75), 1), share_med=round(100 * np.median(sh_)),
                                   share_ge25=int((sh_ >= .25).sum()), share_ge50=int((sh_ >= .5).sum()),
                                   share_ge75=int((sh_ >= .75).sum()), share_ge100=int((sh_ >= 1).sum())))

    # ---- places for the real and the random entries
    Pb = np.full(n, np.nan)
    W_ = np.zeros((n, 3), bool)
    rP = np.full((n, DRAWS), np.nan)
    rweak = np.zeros((n, DRAWS), bool)
    for i in range(n):
        c = Ctx.get(d.ladder[i], s[i])
        Pb[i], *W_[i] = place(c, e[i], s[i] * pin[i], s[i] * tp[i])
        for k in range(DRAWS):
            p, a1, a2_, a3 = place(c, int(rbar[i, k]), s[i] * rfill[i, k], s[i] * rfill[i, k] + dt[i])
            rP[i, k], rweak[i, k] = p, a1 or a2_ or a3
    has = np.isfinite(Pb)
    weak = W_.any(axis=1)
    P = np.where(has, s * Pb, tp)
    t1 = run_all(lv, ct, P)
    rhas = np.isfinite(rP)
    rPa = np.where(rhas, rs * rP, rbase["tp"])
    r1 = run_rand(ds, dt, ct, target=rPa)
    T2 = np.full(n, np.nan)
    X2 = np.zeros(n, np.int64)
    r2p = np.full((n, DRAWS), np.nan)
    for tf, i in groups:
        a = {k: t1[k][i] for k in ("pips", "pout", "xi", "res")}
        a["pips"] = t1["pips"][i]
        v, x = t2(tf, a, s[i], pin[i], P[i], tp[i])
        T2[i], X2[i] = np.where(has[i], v, pips[i]), np.where(has[i], x, base["xi"][i])
        flat = lambda q: q[i].ravel()
        a = dict(pips=flat(r1["pips"]), pout=flat(r1["pout"]), res=flat(r1["res"]),
                 xi=np.nan_to_num(flat(r1["xi"]), nan=0).astype(np.int64))
        v, _ = t2(tf, a, flat(rs), flat(r1["pin"]), flat(rPa), flat(rbase["tp"]))
        r2p[i] = np.where(rhas[i].ravel(), v, flat(rbase["pips"])).reshape(len(i), DRAWS)
    geo0 = ds / (ds + dt)
    geo1 = ds / (ds + np.where(has, np.maximum(s * (P - pin), 0.1 * PIP), dt))
    T3 = np.where(weak, t1["pips"], pips)
    X3 = np.where(weak, t1["xi"], base["xi"])
    pdist = s * (P - pin) / dt
    for key, v, x, z, g in (("T0", pips, base["xi"], rbase["pips"], geo0), ("T1", t1["pips"], t1["xi"], r1["pips"], geo1),
                            ("T2", T2, X2, r2p, geo1), ("T3", T3, X3, np.where(rweak, r1["pips"], rbase["pips"]),
                                                        np.where(weak, geo1, geo0))):
        r = summary(v, x, y, z, g)
        r.update(lab, exit=key, has_place=int(has.sum()), place_share_med=round(100 * np.median(pdist[has])) if has.any() else np.nan,
                 w1=int(W_[:, 0].sum()), w2=int(W_[:, 1].sum()), w3=int(W_[:, 2].sum()), weak=int(weak.sum()))
        out["exits"].append(r)

    # ---- 2c. reverse
    def reverse(kind):
        first, rfirst = (t1, r1) if kind in ("R1", "R2") else (base, rbase)
        where = P if kind in ("R1", "R2") else tp
        took = (first["res"] == 1) & (s * (first["pout"] - where) >= -1e-9) & (has if kind != "R3" else True)
        val = {k: np.full(n, np.nan) for k in ("pips", "stop", "tp", "ds", "dt")}
        rx = np.zeros(n, np.int64)
        rev = np.zeros(n, bool)
        agst, hr = np.zeros(n, bool), np.zeros(n, int)
        for i in np.flatnonzero(took):
            tf = tfs[i]
            F_, c = FR[tf], Ctx.get(d.ladder[i], s[i])
            k = int(np.searchsorted(F_.start, first["xi"][i], side="right"))     # bar that contains the exit minute
            if kind == "R2":
                got = None
                for j in range(k, min(k + 6, len(F_.start))):
                    if c.L.c[j] > s[i] * where[i]:
                        break
                    if c.L.c[j] < s[i] * where[i] and c.L.c[j] < c.L.o[j]:
                        got = j
                        break
                if got is None:
                    continue
                k = got
            if k >= len(F_.start) or F_.start[k] >= NM:          # start[k] = first minute after bar k closes
                continue
            m = F_.start[k]
            side = -s[i]
            stp, tg = where[i] + s[i] * 0.5 * atr[i], pin[i]
            fill = R.ao[m] if side > 0 else R.bo[m]
            if not (side * (fill - stp) > 0 and side * (tg - fill) > 0):
                continue
            w = walk(tf, np.array([m]), np.array([side]), np.array([0]), np.array([stp]), np.array([tg]))
            rev[i] = True
            val["pips"][i] = w["pips"][0] - EXTRA if w["res"][0] == 1 else np.nan
            val["ds"][i], val["dt"][i] = side * (fill - stp), side * (tg - fill)
            rx[i] = w["xi"][0]
            Dst, H4st, hour = state(tf)
            agst[i], hr[i] = Dst[k] == s[i] and H4st[k] == s[i], hour[k]
        z = np.full((n, DRAWS), np.nan)
        for i in np.flatnonzero(rev):
            tf = tfs[i]
            F_ = FR[tf]
            Dst, H4st, hour = state(tf)
            end = mk.bars(tf).end
            a, b = YEARS[y]
            both = (Dst == s[i]) & (H4st == s[i])
            pool = np.flatnonzero((end >= np.datetime64(a)) & (end < np.datetime64(b)) & (F_.start < NM) & (hour == hr[i]) & (both == agst[i]))
            if not len(pool):
                continue
            rb = pool[rng.integers(len(pool), size=DRAWS)]
            side = np.full(DRAWS, -s[i])
            fill = R.fill_prices(F_, rb, side, False)
            w = walk(tf, F_.start[rb], side, np.zeros(DRAWS), fill - side * val["ds"][i], fill + side * val["dt"][i])
            z[i] = np.where(w["res"] == 1, w["pips"] - EXTRA, np.nan)
        f1 = first["pips"] - EXTRA
        comb = f1 + np.where(rev, val["pips"], 0)
        cx = np.where(rev, rx, first["xi"])
        rz_first = rfirst["pips"] - EXTRA
        rz_comb = rz_first + np.where(rev[:, None], z, 0)
        geo_r = val["ds"] / (val["ds"] + val["dt"])
        rows = []
        tri = d.pattern.isin(["TRI", "SYM", "FLAT", "FLATBREAK"]).values
        for leg, group, m, v, x, zz, g in (
                ("first", "all", np.ones(n, bool), f1, first["xi"], rz_first, geo1 if kind in ("R1", "R2") else geo0),
                ("reverse", "all", rev, val["pips"], rx, z, geo_r),
                ("reverse", "against_higher", rev & agst, val["pips"], rx, z, geo_r),
                ("reverse", "not_against", rev & ~agst, val["pips"], rx, z, geo_r),
                ("reverse", "triangle", rev & tri, val["pips"], rx, z, geo_r),
                ("combined", "all", np.ones(n, bool), comb, cx, rz_comb, None)):
            r = summary(v[m], x[m], y, zz[m], None if g is None else g[m])
            if leg == "reverse":
                done = np.isfinite(v[m])
                tgt = int(((v[m] + EXTRA)[done] > 0).sum())
                r.update(turned=tgt, ran_through=int(done.sum()) - tgt, took_profit=int(took.sum()))
            r.update(lab, rule=kind, leg=leg, group=group)
            rows.append(r)
        return rows

    for kind in ("R1", "R2", "R3"):
        out["reverse"] += reverse(kind)

    # ---- 3. fakeout signs and re-entry
    sg = np.full((n, 4), np.nan)
    re = dict(e=np.full(n, -1), stop=np.full(n, np.nan))
    for i, r in enumerate(d.itertuples()):
        c = Ctx.get(r.ladder, r.s)
        L, tf = c.L, tfs[i]
        F_ = FR[tf]
        line = neckline(c, r)
        fam = str(r.fam)
        b = int(r.i_break)
        if line is not None and not fam.startswith("AC") and b + 4 < len(L.c):
            sg[i, 0] = not (L.c[b + 1] > L.c[b] and L.c[b + 1] > L.o[b + 1])
            sg[i, 1] = any(L.c[x] < line(x) for x in range(b + 1, b + 4))
        sg[i, 2] = any(L.h[x] - max(L.o[x], L.c[x]) > abs(L.c[x] - L.o[x]) for x in {b, int(r.e)})
        if not lost[i]:
            continue
        k = int(np.searchsorted(F_.start, base["xi"][i], side="right"))        # bar that contains the stop minute
        if ct[i] == 0:                                       # body-close stops are never wick only
            sg[i, 3] = L.c[k] > s[i] * lv[i]
        if line is None:
            continue
        for j in range(k, min(k + 21, len(L.c))):
            if F_.start[j] > base["xi"][i] and L.c[j] > line(j) and L.c[j] > L.o[j]:
                re["e"][i] = j
                low = R.bl if s[i] > 0 else -R.ah
                re["stop"][i] = s[i] * (low[base["xi"][i]:F_.start[j]].min() - 0.5 * atr[i])
                break
    for cls, m in (("shake_out", sh60), ("true_fail", lost & ~sh60), ("win", win)):
        for q, qn in enumerate(("F1_no_follow", "F2_back_inside", "F3_long_wick", "F4_wick_only_stop")):
            if q == 3 and cls == "win":
                continue
            v = sg[m, q]
            v = v[np.isfinite(v)]
            out["signs"].append(dict(lab, cls=cls, sign=qn, present=int(v.sum()), of=len(v)))
    ok = re["e"] >= 0
    v2, x2 = np.full(n, np.nan), np.zeros(n, np.int64)
    rz2 = np.full((n, DRAWS), np.nan)
    g2 = np.full(n, np.nan)
    for i in np.flatnonzero(ok):
        tf = tfs[i]
        F_ = FR[tf]
        j = re["e"][i]
        m = F_.start[j]
        fill = (R.ao if s[i] > 0 else R.bo)[min(m, NM - 1)]
        stp = re["stop"][i]
        if m >= NM or not (s[i] * (tp[i] - fill) > 0 and s[i] * (fill - stp) > 0):
            ok[i] = False
            continue
        w = walk(tf, np.array([m]), s[i:i + 1], np.array([0]), np.array([stp]), tp[i:i + 1])
        v2[i] = w["pips"][0] if w["res"][0] == 1 else np.nan
        x2[i] = w["xi"][0]
        a_, b_ = s[i] * (fill - stp), s[i] * (tp[i] - fill)
        g2[i] = a_ / (a_ + b_)
        rb = rbar[i]
        w = walk(tf, rstart[i], rs[i], np.zeros(DRAWS), rfill[i] - s[i] * a_, rfill[i] + s[i] * b_)
        rz2[i] = np.where(w["res"] == 1, w["pips"], np.nan)
    for leg, m, v, x, z, g in (("reentry_leg", ok, v2, x2, rz2, g2),
                               ("baseline+reentry", np.ones(n, bool), pips + np.where(ok, v2, 0), np.where(ok, x2, base["xi"]),
                                rbase["pips"] + np.where(ok[:, None], rz2, 0), None)):
        r = summary(v[m], x[m], y, z[m], None if g is None else g[m])
        r.update(lab, leg=leg, stopped=int(lost.sum()), reentries=int(ok.sum()), on_shake_out=int((ok & sh60).sum()),
                 on_true_fail=int((ok & ~sh60).sum()))
        out["reentry"].append(r)

    per = d[["ladder", "s", "e", "time", "level", "tp", "ctype", "pattern", "C", "flip_lo", "flip_hi", "pts", "a", "wave_j"]].copy()
    per["pips_now"], per["pin"], per["xi"] = pips, pin, base["xi"]
    per["shake5"], per["shake20"], per["shake60"], per["a2"] = ret[5], ret[20], ret[60], a2 & sh60
    for k_ in ("S1", "S2", "S3"):
        per[k_] = levels[k_]
    per["T1_place"] = np.where(has, P, np.nan)
    per["atr"], per["list"], per["year"], per["size"] = atr, name, y, SIZE
    return out, per


def main():
    tables, pers = {}, []
    for name, part in LISTS:
        d = pd.read_csv(RR / f"tables/trades_{SIZE}_{part}.csv", parse_dates=["time", "exit_time"])
        for y, (a, b) in YEARS.items():
            x = d[(d.time >= a) & (d.time < b)]
            out, per = analyse(name, x, y)
            for k, v in out.items():
                tables.setdefault(k, []).extend(v)
            pers.append(per)
            print(SIZE, name, y, len(x), "done", flush=True)
            for k, v in tables.items():
                pd.DataFrame(v).to_csv(OUT / f"{k}_{SIZE}.csv", index=False)
    pd.concat(pers).to_csv(OUT / f"per_trade_{SIZE}.csv", index=False, float_format="%.7g")


if __name__ == "__main__":
    main()
