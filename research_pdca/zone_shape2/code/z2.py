"""EXPERIMENT (実験; no study_gate). Neighbours of the zone_shape finding. Rules: ../PREREG.md
python -B z2.py"""
import copy, sys
from collections import Counter
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "research_pdca/zone_shape/code"))
import numpy as np, pandas as pd
from zs import Env, detect, band_of, load, events, hist_of, trade, group, PIP, HALF, JST, NPOOL, NDRAW   # noqa: E402
from wx import live_x                                                                                    # noqa: E402

INTERV = [(np.datetime64(d, "ns"), np.datetime64(d, "ns") + np.timedelta64(1, "D")) for d in ("2022-09-22", "2022-10-21")]
BLOCKS = [pd.Timestamp(x) for x in ("2022-02-01", "2022-05-01", "2022-08-01", "2022-11-01", "2023-02-01", "2023-05-01", "2023-08-01", "2023-11-01", "2024-02-01")]


class Frame:
    """shape bars + the world whose 'M15' slot holds them"""
    def __init__(self, X, b):
        assert b["end"][-1] <= np.datetime64("2024-02-01T00:00", "ns")
        self.b = b
        self.W = copy.copy(X.W); self.W.B = dict(X.W.B, M15=b)
        self.ev, self.hist = events(b, 2.0), hist_of(b)
        self.sigs = sorted(detect(b, "E2a"), key=lambda s: s["end"])


class Lab:
    def __init__(self):
        X = self.X = Env()
        self.t, self.E = X.t, X.E
        big = load("big")[0].B["M15"]
        self.F = {"M5": Frame(X, X.m), "M15": Frame(X, big), "M1": Frame(X, X.m1)}
        assert X.B["H1"]["end"][-1] <= np.datetime64("2024-02-01T00:00", "ns")
        H4, H1 = X.B["H4"], X.B["H1"]
        self.waves = {"R3x": (H4, X.WV["R3x"]), "R2x": (H4, X.WV["R2x"]), "k2.5": (H4, live_x(H4, 2.5, [])),
                      "k3.5": (H4, live_x(H4, 3.5, [])), "H1": (H1, live_x(H1, 3.0, []))}

    def take(self, wave, frame, sigs, kind="E2a"):
        """zone_shape Env.take: all depths 0-78.6, one open trade per wave, RC+N."""
        F, (h, Wv) = self.F[frame], self.waves[wave]
        out = []
        for y, (lo, hi) in enumerate(self.E, 1):
            last = {}
            for s in sigs:
                i = int(np.searchsorted(self.t, F.b["end"][s["i"]]))
                if not lo <= i < hi: continue
                px = F.W.ao[i] if s["side"] > 0 else F.W.bo[i]
                if s["side"] * (px - s["stop"]) <= 0: continue
                g, pct, info = group(h, Wv, F.b, s, s["side"])
                if not g.startswith("with") or band_of(pct) is None: continue
                k = int(np.searchsorted(h["end"], F.b["end"][s["i"]], side="right")) - 1
                wid = (Wv[k]["side"], Wv[k]["s"][0])
                if last.get(wid, -1) >= i: continue
                u = trade(F.W, s, kind, "RC+N", F.ev, F.hist, hi)
                last[wid] = u["j"]
                out.append(dict(u, year=y, pct=pct, wave=info, kind=kind))
        return out

    def exit(self, F, s, kind, row, hi, tdist):
        """rc2 trade (row RC or RC+N) plus an optional take-profit at entry + side * tdist."""
        u = trade(F.W, s, kind, row, F.ev, F.hist, hi)
        if tdist is None or not tdist > 0: return u
        W, sg, i, j = F.W, u["side"], u["i"], u["j"]
        tg = u["entry"] + sg * tdist
        end = j + 1 if u["how"] == "end" else j          # stop minute: stop first; neck/stairs exit at that open
        hit = (W.bh[i:end] >= tg) if sg > 0 else (W.al[i:end] <= tg)
        if not hit.any(): return u
        m = i + int(np.argmax(hit)); op = W.bo[m] if sg > 0 else W.ao[m]
        ex = max(tg, op) if sg > 0 else min(tg, op)
        return dict(u, j=m, exit=ex, pips=sg * (ex - u["entry"]) / PIP - 0.5, how="target")

    def retarget(self, trades, frame, mode):
        F = self.F[frame]; out = []
        for u in trades:
            s, sg, hi = u["sig"], u["side"], self.E[u["year"] - 1][1]
            if mode == "rc":
                v = self.exit(F, s, u["kind"], "RC", hi, None)
            else:
                low = min(s["p1"], s["p2"]) if sg > 0 else max(s["p1"], s["p2"])
                tg = u["wave"]["E"] if mode == "wave_end" else s["neck"] + (s["neck"] - low)
                v = self.exit(F, s, u["kind"], "RC+N", hi, sg * (tg - u["entry"]))
                v["tdist"] = sg * (tg - u["entry"])
            out.append(dict(u, **v))
        return out

    def pool(self, wave, frame, zlo, zhi):
        """zone_shape Env.pool for any wave frame, shape frame and zone."""
        (h, W), m = self.waves[wave], self.F[frame].b
        n = len(m["c"])
        k = np.searchsorted(h["end"], m["end"], side="right") - 1
        side = np.array([W[x]["side"] if x >= 0 and W[x] else 0 for x in k])
        q = np.array([W[x]["s"][0] if x >= 0 and W[x] else 0 for x in k])
        S = np.array([W[x]["s"][1] if x >= 0 and W[x] else np.nan for x in k])
        a = np.searchsorted(m["start"], h["start"][q])
        ext = np.full(n, np.nan)
        for sd, name, f in ((1, "h", np.maximum), (-1, "l", np.minimum)):
            for a0 in np.unique(a[side == sd]):
                idx = np.flatnonzero((side == sd) & (a == a0) & (np.arange(n) > a0))
                if not len(idx): continue
                acc = f.accumulate(m[name][a0:idx[-1]])
                ext[idx] = acc[idx - 1 - a0]
        p = np.where(side > 0, m["l"], m["h"])
        with np.errstate(invalid="ignore", divide="ignore"):
            size = (ext - S) * side
            pct = np.where(size > 0, (ext - p) * side / size * 100, np.nan)
        inz = (pct >= zlo - 1e-9) & (pct <= zhi + 1e-9)
        entry_i = np.searchsorted(self.t, m["end"])
        return {(y, sd): np.flatnonzero((entry_i >= lo) & (entry_i < hi) & (side == sd) & inz)
                for y, (lo, hi) in enumerate(self.E, 1) for sd in (1, -1)}

    def draws(self, tr, wave, frame, zone, mode):
        """-> draws x trades"""
        F = self.F[frame]; P = self.pool(wave, frame, *zone)
        rng = np.random.default_rng(123)
        R = np.zeros((len(tr), NPOOL))
        for r, u in enumerate(tr):
            sg, y = u["side"], u["year"]; pool = P[y, sg]; hi = self.E[y - 1][1]
            dstop, dneck = sg * (u["entry"] - u["stop"]), sg * (u["entry"] - u["neck"])
            for q, j in enumerate(pool[rng.integers(0, len(pool), NPOOL)]):
                i = int(np.searchsorted(self.t, F.b["end"][j]))
                e = F.W.ao[i] if sg > 0 else F.W.bo[i]
                s = dict(side=sg, i=int(j), i1=int(j), stop=e - sg * dstop, neck=e - sg * dneck)
                R[r, q] = self.exit(F, s, u["kind"], "RC" if mode == "rc" else "RC+N", hi, u.get("tdist"))["pips"]
        pick = np.random.default_rng(124).integers(0, NPOOL, (NDRAW, len(tr)))
        return R[np.arange(len(tr)), pick]

    def mfe(self, u):
        W, sg, i, j = self.X.W, u["side"], u["i"], u["j"]
        end = j + 1 if u["how"] == "end" else j
        best = sg * (u["exit"] - u["entry"])
        if end > i:
            x = W.bh[i:end].max() if sg > 0 else W.al[i:end].min()
            best = max(best, sg * (x - u["entry"]))
        return best / PIP - 0.5

    def weekdays(self):
        t = pd.DatetimeIndex(self.t).tz_localize("UTC").tz_convert("America/New_York").tz_localize(None) + pd.Timedelta("7h")
        first = self.X.W.B["H4"]["end"][14]
        d = pd.DatetimeIndex(np.unique(t[np.searchsorted(self.t, first):self.E[-1][1]].normalize()))
        return d[d.dayofweek < 5]


def row(lab, name, tr, D, nd, mode="rcn"):
    P = np.array([u["pips"] for u in tr]); yr = np.array([u["year"] for u in tr])
    when = pd.DatetimeIndex(lab.t[[u["i"] for u in tr]])
    plan = np.array([(u["stopd"] if mode == "rc" else u["nd"]) + .5 for u in tr])
    mf = np.array([lab.mfe(u) for u in tr])
    n = len(P); w, l = P[P > 0], P[P <= 0]; tot = D.sum(axis=1)
    halves = [P[(when >= HALF[q]) & (when < HALF[q + 1])] for q in range(4)]
    r = dict(row=name, trades=n, wins=len(w), losses=len(l), win_pct=round(100 * len(w) / n, 1), net=round(P.sum()), yen=round(P.sum() * 100),
             y1=round(P[yr == 1].sum()), y2=round(P[yr == 2].sum()), n_y1=int((yr == 1).sum()), n_y2=int((yr == 2).sum()),
             avg_win=round(w.mean(), 1) if len(w) else np.nan, avg_loss=round(l.mean(), 1) if len(l) else np.nan,
             per_week=round(5 * n / nd, 2), no_top5=round(P.sum() - np.sort(P)[::-1][:5].sum()), median=round(float(np.median(P)), 1),
             reach2x=round(100 * (mf >= 2 * plan).mean(), 1), rand_mean=round(tot.mean()), p=round(float((tot >= P.sum() - 1e-9).mean()), 3))
    for q in range(4): r[f"h{q+1}"] = f"{len(halves[q])}:{halves[q].sum():+.0f}"
    if mode == "rc": r["reach2x_neck"] = round(100 * (mf >= 2 * np.array([u["nd"] + .5 for u in tr])).mean(), 1)
    if mode in ("wave_end", "measured"):
        r["target_exits"] = sum(u["how"] == "target" for u in tr); r["no_target"] = sum(not u["tdist"] > 0 for u in tr)
    return r


def line(r):
    x = (f"{r['row']}: {r['trades']} trades, {r['wins']}W {r['losses']}L, win {r['win_pct']}%, net {r['net']:+} pips ({r['yen']:+,} yen), "
         f"y1 {r['y1']:+} ({r['n_y1']}) / y2 {r['y2']:+} ({r['n_y2']}), halves {r['h1']} {r['h2']} {r['h3']} {r['h4']} (trades:pips), "
         f"avg win {r['avg_win']} / loss {r['avg_loss']}, {r['per_week']}/week, without top5 {r['no_top5']:+}, median {r['median']:+}, "
         f"reached 2x planned loss {r['reach2x']}%, random mean {r['rand_mean']:+} p {r['p']}")
    if pd.notna(r.get("reach2x_neck", np.nan)): x += f" (2x neckline distance: {r['reach2x_neck']}%)"
    if pd.notna(r.get("target_exits", np.nan)): x += f" (target exits {int(r['target_exits'])}, no target {int(r['no_target'])})"
    return x


def variants(lab):
    """-> {name: (wave, frame, zone, mode, all-depth trades)}"""
    V = {}
    sig = {f: F.sigs for f, F in lab.F.items()}
    base = lab.take("R3x", "M5", sig["M5"])
    V["base (R3x, 50-61.8, M5, RC+N)"] = ("R3x", "M5", (50, 61.8), "rcn", base)
    e2 = sorted(detect(lab.X.m, "LS"), key=lambda s: s["end"])
    V["ref E2 entry (not counted)"] = ("R3x", "M5", (50, 61.8), "rcn", lab.take("R3x", "M5", e2, "E2"))
    V["ref R2x 2xATR (not counted)"] = ("R2x", "M5", (50, 61.8), "rcn", lab.take("R2x", "M5", sig["M5"]))
    for n, w in (("1 wave 2.5xATR", "k2.5"), ("1 wave 3.5xATR", "k3.5")):
        V[n] = (w, "M5", (50, 61.8), "rcn", lab.take(w, "M5", sig["M5"]))
    for z in ((45, 65), (55, 70), (40, 55)):
        V[f"2 zone {z[0]}-{z[1]}"] = ("R3x", "M5", z, "rcn", base)
    for f in ("M15", "M1"):
        V[f"3 shapes on {f}"] = ("R3x", f, (50, 61.8), "rcn", lab.take("R3x", f, sig[f]))
    V["3 H1 wave, M5 shapes"] = ("H1", "M5", (50, 61.8), "rcn", lab.take("H1", "M5", sig["M5"]))
    zone = [u for u in base if 50 - 1e-9 <= u["pct"] <= 61.8 + 1e-9]
    for n, mode in (("4 exit RC only", "rc"), ("4 target wave end", "wave_end"), ("4 target measured move", "measured")):
        V[n] = ("R3x", "M5", (50, 61.8), mode, lab.retarget(zone, "M5", mode))
    return V


def inzone(tr, z):
    return sorted([u for u in tr if z[0] - 1e-9 <= u["pct"] <= z[1] + 1e-9], key=lambda u: u["i"])


def main():
    lab = Lab()
    V = variants(lab)
    for key, want in (("base (R3x, 50-61.8, M5, RC+N)", (59, 854)), ("ref E2 entry (not counted)", (28, 796))):
        tr = inzone(V[key][4], V[key][2])
        got = (len(tr), round(sum(u["pips"] for u in tr)))
        print("reproduce", key, got, flush=True); assert got == want
    days = lab.weekdays(); rows = []
    for name, (wave, frame, zone, mode, all_) in V.items():
        tr = inzone(all_, zone)
        D = lab.draws(tr, wave, frame, zone, mode)
        rows.append(row(lab, name, tr, D, len(days), mode))
        print(line(rows[-1]), flush=True)
        if name.startswith("base"): base, BD = tr, D
    jst = pd.DatetimeIndex(lab.t[[u["i"] for u in base]]) + JST
    utc = pd.DatetimeIndex(lab.t[[u["i"] for u in base]])

    def leave(name, keep, nd):
        keep = np.asarray(keep, bool)
        rows.append(row(lab, name, [u for u, k in zip(base, keep) if k], BD[:, keep], nd))
        print(line(rows[-1]), flush=True)
    for q in range(8):
        a, b = BLOCKS[q], BLOCKS[q + 1]
        leave(f"5 without {a:%Y-%m}..{b - pd.Timedelta('1d'):%Y-%m}", ~((utc >= a) & (utc < b)), len(days) - int(((days >= a) & (days < b)).sum()))
    day = pd.Series([u["pips"] for u in base]).groupby(jst.date).sum()
    best = day.idxmax()
    leave(f"5 without best day {best} ({day.max():+.0f})", jst.date != best, len(days) - 1)
    side = np.array([u["side"] for u in base])
    leave("5 buys only", side > 0, len(days)); leave("5 sells only", side < 0, len(days))
    out = np.array([any(lab.t[u["i"]] < b and lab.t[u["j"]] >= a for a, b in INTERV) for u in base])
    print("trades open on intervention days", int(out.sum()), round(sum(u["pips"] for u, o in zip(base, out) if o), 1))
    leave(f"5 without intervention days ({int(out.sum())} trades dropped)", ~out, len(days) - 2)

    T = HERE / "tables"
    pd.DataFrame(rows).to_csv(T / "rows.csv", index=False)
    per = [dict(entry_jst=f"{d:%Y-%m-%d %H:%M}", side="buy" if u["side"] > 0 else "sell", retracement_pct=round(u["pct"], 1),
                planned_loss=round(u["nd"] + .5, 1), result_pips=round(float(u["pips"]), 1), max_favourable=round(float(lab.mfe(u)), 1), how=u["how"])
           for d, u in zip(jst, base)]
    pd.DataFrame(per).to_csv(T / "base_trades.csv", index=False)
    mf = np.array([lab.mfe(u) for u in base]); P = np.array([u["pips"] for u in base])
    nb = [r for r in rows if r["row"][0] in "1234"]
    nrows = len([r for r in rows if not r["row"].startswith("ref")])
    summ = [f"base: reached +20 pips at some point {int((mf >= 20).sum())} of {len(P)}; ended >= +20 {int((P >= 20).sum())}; median max favourable {np.median(mf):.1f}",
            f"neighbour rows (sections 1-4): {len(nb)}; net>0 in both years {sum(r['y1'] > 0 and r['y2'] > 0 for r in nb)}; net>0 overall {sum(r['net'] > 0 for r in nb)}; "
            f"median>0 {sum(r['median'] > 0 for r in nb)}; without top5>0 {sum(r['no_top5'] > 0 for r in nb)}; p<0.05 {sum(r['p'] < .05 for r in nb)}; p<0.05/{nrows} {sum(r['p'] < .05 / nrows for r in nb)}",
            f"all rows except ref: {nrows}; p<0.05/{nrows}: {sum(r['p'] < .05 / nrows for r in rows if not r['row'].startswith('ref'))}",
            f"cells: {len(rows)} rows x 7 periods = {len(rows) * 7}; weekdays {len(days)}"]
    print("\n".join(summ))
    (T / "report_lines.txt").write_text("\n".join([line(r) for r in rows] + summ) + "\n")


if __name__ == "__main__":
    main()
