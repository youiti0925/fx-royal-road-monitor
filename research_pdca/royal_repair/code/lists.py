"""Candidate entries of the repaired royal road (experiment; ../PLAN.md). No outcome is computed here.
usage: python lists.py <cache dir with deck_wave intermediates tri/ long2/ m51/ c3/> <out.pkl>
deck_wave is imported read-only; every change lives in this folder."""
import sys
from multiprocessing import Pool
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "research_pdca/deck_wave/code"))
import numpy as np
import pandas as pd

import data as D
import filters as F
import scan as S
import zonefirst as Z

CUT = pd.Timestamp("2024-02-01")
START = pd.Timestamp("2022-02-11")
LADDERS = ("H4>M15", "H1>M15", "M15>M5", "M15>M1", "M5>M1")
MARGIN = 0.5          # M162 Q2 "a little outside"; width = AI assumption
NEAR_C = 0.5          # flip line within this x wave-frame ATR of the reaction price (AI)
BREAK = 0.3           # K28
OLD_TYPES = ("DB", "IHS")          # before (e2): flags / triangles / wedges not counted


def load_m1():
    cols = ["DateTime", "BidOpen", "BidHigh", "BidLow", "BidClose", "AskOpen", "AskHigh", "AskLow", "AskClose"]
    parts = []
    for y in (2022, 2023, 2024):
        d = pd.read_csv(ROOT / f"data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz", usecols=cols)
        d["t"] = pd.to_datetime(d.pop("DateTime"), format="%m/%d/%Y %H:%M:%S.%f")
        parts.append(d[d.t < CUT])                      # nothing from 2024-02-01 is kept
    m = pd.concat(parts).sort_values("t").reset_index(drop=True)
    assert m.t.max() < CUT
    return m


def market(m):
    x = m.rename(columns=dict(BidOpen="o", BidHigh="h", BidLow="l", BidClose="c", AskClose="ac"))
    return D.Market(m1=x[["t", "o", "h", "l", "c", "ac"]])


def candle_ok(L, k):  # CORE K40, K41, K42 (bars in "buy" form)
    o, h, l, c = L.o[k], L.h[k], L.l[k], L.c[k]
    body = c - o
    if not body > 0 or h - c > body:                    # opposite wick longer than body: not a confirmation
        return False
    pin = (o - l) >= 2 * body
    engulf = L.c[k - 1] < L.o[k - 1] and c >= L.o[k - 1] and o <= L.c[k - 1]
    return bool(pin or engulf or body >= 1.0 * L.a[k - 1])


def common(sh, e, entry):
    """gates that do not depend on stop / target"""
    when = pd.Timestamp(sh.Lb.end[e])
    j = int(sh.j[e])
    if sh.news.near(when):
        return "news"
    if F.sharp(sh.Lb, e, F.FALL_BARS, sh.s) or F.sharp(sh.Hb, j, F.FALL_HBARS, sh.s):
        return "sharp"
    if F.in_band(sh.mk.pair, sh.s, sh.s * entry):
        return "band"
    return ""


def outside(sh, cache):
    """triangles / wedges found by deck_wave tri_slant and long2 (cached; past-only code). As zonefirst.outside,
    keeping only rows inside the cut bars, and checking that the row sits on the same bar."""
    import long2 as N2
    stem, mine = f"USDJPY_{sh.htf}-{sh.ltf}", sh.name == "M5>M1"
    files = (cache / "m51" / f"{stem}_tri.pkl" if mine else cache / "tri" / f"{stem}_base.pkl",
             cache / "m51" / f"{stem}_long2.pkl" if mine else cache / "long2" / f"{stem}_{N2.variant('both', 'm039', '07')}.pkl")
    L, out = sh.L, {}
    for f in files:
        d = pd.read_pickle(f)
        d = d[(d.etype == "break") & (d.group == "A") & (d.side == ("long" if sh.s > 0 else "short"))]
        d = d[pd.to_datetime(d.time) < CUT]
        for r in d.itertuples():
            b, e = int(r.brk_i), int(r.i)
            assert abs(sh.s * L.c[e] - r.entry) < 1e-3, "cached row does not match bars"
            q = [int(r.q_h1), int(r.q_h2), int(r.q_l1), int(r.q_l2)]
            slope = (L.h[q[1]] - L.h[q[0]]) / max(q[1] - q[0], 1)
            out.setdefault(e, dict(t=b, e=e, stop=sh.s * r.stop, R=q[3], bottom=float(L.l[min(q):b + 1].min()),
                                   pattern=r.pattern, pts=dict(h1=q[0], h2=q[1], l1=q[2], l2=q[3]),
                                   level=float(L.h[q[0]] + slope * (b - q[0]))))
    return out


def one(job):
    ladder, s, cache, m1path = job
    mk = market(pd.read_pickle(m1path))
    htf, ltf = ladder.split(">")
    cache = Path(cache)
    sh = S.Shapes(mk, htf, ltf, s, dict(S.P), F.News(mk.pair))
    sh.memo = {}
    L, H = sh.L, sh.H
    ok = Z.direction_ok(sh)
    w = Z.waves(sh, "turn")                                           # M168
    old_end = np.where(sh.top >= 0, L.h[np.clip(sh.top, 0, None)], np.nan)
    w_old = dict(w, end=old_end, top=sh.top)                          # before (e3)
    V = {"main": Z.visits(sh, w, ok, "50-61.8", MARGIN), "m0": Z.visits(sh, w, ok, "50-61.8", 0.0),
         "e3": Z.visits(sh, w_old, ok, "50-61.8", MARGIN)}
    flips = Z.Flips(sh)
    jj = np.clip(sh.j, 0, None)
    lowmin = lambda i: str(mk.low_minute(sh.Lb, int(i), s))

    def flip_at(e, price):
        half = NEAR_C * H.a[jj[e]]
        return flips.at(int(sh.j[e]) + 1, price - half, price + half, True)

    rows = []
    # ---- pattern break entries (family P)
    n = len(L.c)
    mask = ok & (L.end >= np.datetime64(START)) & (w["top"] >= 0)
    pats = Z.find_patterns(sh, w, mask)
    extra = outside(sh, cache)
    for e, h in extra.items():
        if e < n and mask[e]:
            pats.setdefault(e, h)
    for e, h in pats.items():
        if e >= n or not mask[e] or min(h["pts"].values()) < w["top"][e]:
            continue
        entry, stop, R, bot = float(L.c[e]), float(h["stop"]), int(h["R"]), float(h["bottom"])
        if not entry > stop or (L.l[R + 1:e + 1] <= stop).any():
            continue
        a, z, zo = float(w["start"][e]), float(w["end"][e]), float(old_end[e])
        half = MARGIN * H.a[jj[e]]

        def in_zone(end, m):
            return bool(end - 0.618 * (end - a) - m <= bot <= end - 0.5 * (end - a) + m)

        def after_touch(key, end, m):
            vs, of = V[key]
            return bool(of[e] >= 0 and h["t"] >= vs[of[e]]["touch"] and in_zone(end, m))

        fl = flip_at(e, bot)
        low = int(w["low"][e])
        rows.append(dict(fam="P", e=int(e), i_break=int(h["t"]), pattern=h["pattern"], entry=entry, stop=stop, close_stop=np.nan,
                         wick_stop=np.nan, z=z, z_old=zo, a=a, bottom=bot,
                         A=after_touch("main", z, half), A_m0=after_touch("m0", z, 0.0), A_e3=after_touch("e3", zo, half),
                         A_pf=in_zone(z, half), C=fl is not None, flip_lo=fl[0] if fl else np.nan,
                         flip_hi=fl[1] if fl else np.nan,
                         candle=candle_ok(L, h["t"]) or candle_ok(L, e), block=common(sh, e, entry), opp=lowmin(low),
                         wave_j=int(w["start_j"][e]), top=int(w["top"][e]), R=R,
                         pts=";".join(f"{k}:{v}" for k, v in h["pts"].items())))
    # ---- candle entries without a pattern (A alone, A+C), one per zone visit
    for key, end_arr, m in (("main", w["end"], MARGIN), ("m0", w["end"], 0.0), ("e3", old_end, MARGIN)):
        vs, of = V[key]
        for v in vs:
            u, stop_bar = v["touch"], v["stop"]
            bars = [k for k in range(u, stop_bar) if ok[k]]
            if not bars:
                continue
            a = float(w["start"][u])
            picks = {}
            for k in bars:
                z = float(end_arr[k])
                low_i = u + int(np.argmin(L.l[u:k + 1]))
                good = candle_ok(L, k)
                if "A_nocandle" not in picks:
                    picks["A_nocandle"] = (k, low_i, z)
                if good and "A" not in picks:
                    picks["A"] = (k, low_i, z)
                if "AC" not in picks or "AC_nocandle" not in picks:
                    fl = flip_at(k, float(L.l[low_i]))
                    if fl:
                        picks.setdefault("AC_nocandle", (k, low_i, z, fl))
                        if good:
                            picks.setdefault("AC", (k, low_i, z, fl))
                if "A" in picks and "AC" in picks:
                    break
            for name, got in picks.items():
                k, low_i, z = got[:3]
                entry = float(L.c[k])
                line786 = z - 0.786 * (z - a)
                pull = float(L.l[low_i])
                if name.startswith("AC"):
                    zlo, zhi = got[3]
                    close_stop = float(zlo - BREAK * L.a[k])
                    wick = float(min(pull, zlo) - 0.5 * L.a[k])            # before (b)
                else:
                    zlo = zhi = np.nan
                    close_stop, wick = float(line786), float(line786 - 0.5 * L.a[k])
                if not entry > close_stop:
                    continue
                rows.append(dict(fam=name + "|" + key, e=int(k), i_break=int(k), pattern="", entry=entry, stop=np.nan,
                                 close_stop=close_stop, wick_stop=wick, z=z, z_old=float(old_end[k]), a=a, bottom=pull,
                                 C=name.startswith("AC"), flip_lo=zlo, flip_hi=zhi, candle=not name.endswith("nocandle"),
                                 block=common(sh, k, entry), opp=lowmin(low_i), wave_j=int(w["start_j"][u]),
                                 top=int(w["top"][u]), R=low_i, pts=""))
    d = pd.DataFrame(rows)
    # ---- line retests (C alone): the rows scan.py already made, both candle readings
    for tag, fam in (("candle", "LINE"), ("color", "LINE_nocandle")):
        x = S.find(mk, htf, ltf, dict(confirm=tag), methods=("line_htf",))   # scan.py, run here on the cut data
        x = x[(x.method == "line_htf") & (x.side == ("long" if s > 0 else "short"))]
        t = pd.to_datetime(x.time)
        x = x[(t >= START) & (t < CUT)]
        lr = []
        for r in x.itertuples():
            e = int(np.searchsorted(L.end, np.datetime64(pd.Timestamp(r.time), "ns")))
            assert abs(s * L.c[e] - r.entry) < 1e-3, "row does not match bars"
            if not ok[e]:
                continue
            entry, line = float(L.c[e]), float(s * r.line)
            close_stop = line - BREAK * L.a[e]
            if not entry > close_stop or (fam == "LINE" and not candle_ok(L, e)):
                continue
            lr.append(dict(fam=fam, e=e, i_break=int(r.break_i), pattern="LINE", entry=entry, stop=np.nan, close_stop=float(close_stop),
                           wick_stop=float(s * r.stop), z=float(s * r.target), z_old=float(s * r.target), a=np.nan,
                           bottom=line, C=True, flip_lo=line, flip_hi=line, candle=fam == "LINE", block=common(sh, e, entry),
                           opp=r.opp, wave_j=-1, top=-1, R=-1, pts=""))
        d = pd.concat([d, pd.DataFrame(lr)], ignore_index=True)
    d["ladder"], d["s"], d["time"] = ladder, s, pd.DatetimeIndex(L.end[d.e.values.astype(int)])
    print("done", ladder, s, len(d), flush=True)
    return d


def main(cache, out):
    out = Path(out)
    m = load_m1()
    m1path = out.with_name("m1.pkl")
    m.to_pickle(m1path)
    jobs = [(lad, s, cache, m1path) for lad in LADDERS for s in (1, -1)]
    with Pool(2) as p:
        got = p.map(one, jobs, chunksize=1)
    d = pd.concat(got, ignore_index=True)
    d = d[(d.time >= START) & (d.time < CUT)].reset_index(drop=True)
    d.to_pickle(out)
    print(d.groupby(["fam", "ladder"]).size().unstack().to_string())


if __name__ == "__main__":
    main(*sys.argv[1:3])
