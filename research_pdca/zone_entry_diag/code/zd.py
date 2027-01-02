"""EXPERIMENT (実験; no study_gate). Where in the pullback / what wave. Rules: ../PREREG.md
python -B zd.py"""
import sys
from collections import Counter
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "research_pdca/zone_shape/code"))
sys.path.insert(0, str(ROOT / "src/fx_monitor/structure"))
import numpy as np, pandas as pd
from zs import Env, detect, JST, ZONE, PIP, KEY      # noqa: E402
from candles import is_pin, is_engulf                # noqa: E402

GROUPS = ("E2a zone", "E2a all-depth", "E2 zone", "E2 all-depth")
SPLITS = dict(S1="break margin >0.3 ATR", S2="next bar went further", S3="margin AND next bar (K28)", S4="break bar body >=1 ATR",
              S5="second point to neckline >=3 ATR", S6="reversal candle at second point", S7="retest held", d1="d1 spike wave", d2="d2 deeper-before / not-deepest")


def part1_flags(m, h4, u):
    """uses m[..t] only"""
    s = u["sig"]; sg = s["side"]; w = u["wave"]; t, i1, i2 = s["i"], s["i1"], s["i2"]
    ext = m["h" if sg > 0 else "l"]
    a0 = int(np.searchsorted(m["start"], w["s_time"]))
    e = a0 + int(np.argmax(ext[a0:i2] * sg))
    assert np.isclose(ext[e], w["E"])
    k = np.searchsorted(h4["start"], m["start"][a0:e + 1], side="right") - 1
    reach, share = 0.0, []
    for q in np.unique(k):
        top = max(reach, float(((ext[a0:e + 1][k == q] - w["S"]) * sg).max()))
        share.append(top - reach); reach = top
    assert np.isclose(sum(share), w["size"])
    two = sum(sorted(share)[-2:]) / w["size"]
    low = m["l" if sg > 0 else "h"]
    pre = low[e + 1:i1]
    d2a = bool(len(pre)) and float(((w["E"] - pre) * sg).max()) / w["size"] * 100 > 61.8 + 1e-9
    deep = low[e + 1:t + 1].min() if sg > 0 else low[e + 1:t + 1].max()
    d2b = bool(sg * (s["p2"] - deep) > 0.5 * m["a"][i2] + 1e-9)
    return dict(d1=bool(two > 0.5), d2a=bool(d2a), d2b=d2b, d2=bool(d2a or d2b), two=two, h4bars=len(share), no_pre=not len(pre))


def br_of(u):
    return u["sig"]["i"] - (1 if u["kind"] == "E2" else 0)


def entry_splits(m, u):
    """known at signal bar t"""
    s = u["sig"]; sg = s["side"]; br = br_of(u); i2 = s["i2"]; N = s["neck"]
    o, h, l, c, a = (m[q] for q in "ohlca")
    d = "UP" if sg > 0 else "DOWN"
    rev = any(is_pin(o, h, l, c, j, d, PIP) or is_engulf(o, h, l, c, j, d) for j in (i2, i2 + 1) if j <= s["i"])
    return dict(S1=bool(sg * (c[br] - N) > 0.3 * a[br]), S4=bool(sg * (c[br] - o[br]) >= 1.0 * a[br]), S5=bool(abs(N - s["p2"]) >= 3 * a[i2]), S6=bool(rev),
                margin=float(sg * (c[br] - N) / a[br]), dist=float(abs(N - s["p2"]) / a[i2]))


def next_bar(m, u):
    br = br_of(u)
    return bool(u["sig"]["side"] * (m["c"][br + 1] - m["c"][br]) > 0)


def retest(m, u):
    s = u["sig"]; sg = s["side"]; t = s["i"]; N = s["neck"] * sg; a = m["a"][t]
    hi = sg * m["h" if sg > 0 else "l"]; lo = sg * m["l" if sg > 0 else "h"]; c = sg * m["c"]
    r, R, low = None, hi[t], np.inf
    for j in range(t + 1, min(t + 13, len(c))):
        if c[j] < N: return False
        if r is None and lo[j] <= N + 0.3 * a and R - lo[j] >= 0.3 * a: r = j
        if r is None: R = max(R, hi[j]); continue
        low = min(low, lo[j])
        if c[j] > R: return bool(R - low <= 1.0 * a + 1e-9)
    return False


class Lab:
    def __init__(self):
        X = self.X = Env()
        self.m, self.t, self.h4 = X.m, X.t, X.B["H4"]
        self.lists = {}
        for name, det, kind in (("E2a", "E2a", "E2a"), ("E2", "LS", "E2")):
            sigs = sorted(detect(X.m, det), key=lambda s: s["end"])
            self.lists[name] = [dict(u, kind=kind) for u in X.take("R3x", kind, sigs, Counter())]
        for name, want in (("E2a", (59, 854)), ("E2", (28, 796))):
            z = [u for u in self.lists[name] if u["band"] == ZONE]
            got = (len(z), round(sum(u["pips"] for u in z)))
            print("reproduce", name, got, flush=True); assert got == want
        for L in self.lists.values():
            for u in L: self.label(u)

    def label(self, u):
        m = self.m; t = u["sig"]["i"]
        u.update(part1_flags(m, self.h4, u)); u.update(entry_splits(m, u))
        u["S2"] = next_bar(m, u); u["S3"] = u["S1"] and u["S2"]; u["S7"] = retest(m, u)
        je = int(np.searchsorted(m["start"], self.t[u["i"]], side="right")) - 1
        jx = int(np.searchsorted(m["start"], self.t[u["j"]], side="right")) - 1
        u["je"], u["jx"], u["bars"] = je, jx, jx - je
        u["mfe"] = self.mfe(u)
        for n in (3, 6, 12):
            u[f"back{n}"] = bool((u["side"] * (m["c"][t + 1:t + 1 + n] - u["sig"]["neck"]) < 0).any())
        u["fast"] = bool(u["pips"] <= 0 and u["bars"] <= 12); u["runner"] = bool(u["pips"] >= 20)

    def mfe(self, u):
        W, sg, i, j = self.X.W, u["side"], u["i"], u["j"]
        end = j + 1 if u["how"] == "end" else j
        best = sg * (u["exit"] - u["entry"])
        if end > i:
            x = W.bh[i:end].max() if sg > 0 else W.al[i:end].min()
            best = max(best, sg * (x - u["entry"]))
        return best / PIP - 0.5

    def group(self, g):
        name, what = g.split(" ", 1)
        L = self.lists[name]
        return sorted([u for u in L if what == "all-depth" or u["band"] == ZONE], key=lambda u: u["i"])


def money(L):
    P = np.array([u["pips"] for u in L]); yr = np.array([u["year"] for u in L])
    if not len(P): return "0 trades"
    w, l = P[P > 0], P[P <= 0]
    f = lambda x: f"{x.mean():+.1f}" if len(x) else "-"
    ys = " / ".join(f"year{y}: {(yr == y).sum()} trades {int((P[yr == y] > 0).sum())}W {P[yr == y].sum():+.0f}" for y in (1, 2))
    return (f"{len(P)} trades, {len(w)}W {len(l)}L, win {100 * len(w) / len(P):.0f}%, net {P.sum():+.0f} pips ({P.sum() * 100:+,.0f} yen), {ys}, "
            f"median {np.median(P):+.1f}, avg win {f(w)} / loss {f(l)}, fast losers {sum(u['fast'] for u in L)}, runners {sum(u['runner'] for u in L)}")


def cell(L):
    return f"{len(L)} (fast {sum(u['fast'] for u in L)}, runners {sum(u['runner'] for u in L)}, net {sum(u['pips'] for u in L):+.0f})"


def shuffle(L, key, draws=10000):
    z = np.array([u[key] for u in L]); yr = np.array([u["year"] for u in L])
    if z.all() or not z.any(): return None
    V = np.array([[float(u["fast"]) for u in L], [u["pips"] for u in L]])
    rng = np.random.default_rng(123)
    Z = np.tile(z, (draws, 1))
    for y in (1, 2):
        q = np.flatnonzero(yr == y)
        Z[:, q] = rng.permuted(Z[:, q], axis=1)
    n1 = z.sum(); n0 = len(z) - n1
    out = []
    for v in V:
        obs = v[z].mean() - v[~z].mean()
        s = Z @ v
        sim = s / n1 - (v.sum() - s) / n0
        out.append(float((np.abs(sim) >= abs(obs) - 1e-9).mean()))
    return out


def main():
    lab = Lab()
    R = []
    say = lambda x="": R.append(x)
    say("## Part 1")
    for g in ("E2a zone", "E2 zone"):
        L = lab.group(g)
        say(f"{g}: waves {sum(u['h4bars'] <= 2 for u in L)} of 1-2 H4 bars; no bar between wave end and first point {sum(u['no_pre'] for u in L)}")
        for nm, f in (("all", lambda u: True), ("d1", lambda u: u["d1"]), ("not d1", lambda u: not u["d1"]), ("d2", lambda u: u["d2"]), ("not d2", lambda u: not u["d2"]),
                      ("d2a", lambda u: u["d2a"]), ("d2b", lambda u: u["d2b"]), ("neither d1 nor d2", lambda u: not (u["d1"] or u["d2"]))):
            say(f"{g} [{nm}]: {money([u for u in L if f(u)])}")
    say(); say("## Part 2 distributions")
    for g in GROUPS:
        L = lab.group(g)
        say(f"{g}: {money(L)}")
        for nm, key, edges, labels in (("bars to exit", "bars", (1, 3, 6, 12, 48), ("0-1", "2-3", "4-6", "7-12", "13-48", "49+")),
                                       ("max favourable pips", "mfe", (0, 5, 10, 20, 50), ("<=0", "0-5", "5-10", "10-20", "20-50", ">50"))):
            v = np.array([u[key] for u in L]); b = np.searchsorted(edges, v, side="left"); P = np.array([u["pips"] for u in L])
            say(f"  {nm}: median {np.median(v):.1f}; " + "; ".join(f"{x}: {(b == k).sum()} (net {P[b == k].sum():+.0f})" for k, x in enumerate(labels)))
        for n in (3, 6, 12):
            say(f"  closed back through neckline within {n} bars: yes {cell([u for u in L if u[f'back{n}']])}; no {cell([u for u in L if not u[f'back{n}']])}")
    say(); say("## Part 2 splits")
    cells = 0; sep = []
    for key, nm in SPLITS.items():
        for g in GROUPS:
            L = lab.group(g); p = shuffle(L, key)
            parts, diff = [], []
            for yn, val in (("yes", True), ("no", False)):
                sub = [u for u in L if u[key] == val]
                parts.append(f"{yn} " + ", ".join(f"{pn} {cell([u for u in sub if pn == 'both' or u['year'] == int(pn[1])])}" for pn in ("y1", "y2", "both")))
                cells += 3
            for y in (1, 2):
                a = [u["fast"] for u in L if u[key] and u["year"] == y]; b = [u["fast"] for u in L if not u[key] and u["year"] == y]
                diff.append(100 * (np.mean(a) - np.mean(b)) if a and b else np.nan)
            ok = p is not None and all(abs(d) >= 15 for d in diff) and diff[0] * diff[1] > 0 and p[0] < 0.05
            if ok: sep.append(f"{key} {g}")
            tail = "constant: no test" if p is None else f"fast-loser share yes-no: y1 {diff[0]:+.0f} pts, y2 {diff[1]:+.0f} pts; p share {p[0]:.3f}, p mean pips {p[1]:.3f}; separates both years: {'YES' if ok else 'no'}"
            say(f"{key} {nm} | {g}: " + " || ".join(parts) + " || " + tail)
    say(f"cells looked at in splits: {cells}; separating by the preset test: {sep or 'none'}")
    (HERE / "tables/report_lines.txt").write_text("\n".join(R) + "\n")
    print("\n".join(R))
    rows = []
    for name, L in lab.lists.items():
        for u in L:
            rows.append(dict(entry_type=name, entry_jst=f"{pd.Timestamp(lab.t[u['i']]) + JST:%Y-%m-%d %H:%M}", side=u["side"], year=u["year"], pct=round(u["pct"], 1), zone=u["band"] == ZONE,
                             pips=round(float(u["pips"]), 1), how=u["how"], bars=u["bars"], mfe=round(float(u["mfe"]), 1), fast=u["fast"], runner=u["runner"],
                             two_bar_share=round(u["two"], 2), h4bars=u["h4bars"], margin_atr=round(u["margin"], 2), dist_atr=round(u["dist"], 2),
                             **{k: u[k] for k in ("d1", "d2a", "d2b", "d2", "S1", "S2", "S3", "S4", "S5", "S6", "S7", "back3", "back6", "back12")}))
    pd.DataFrame(rows).to_csv(HERE / "tables/trades_flags.csv", index=False)


if __name__ == "__main__":
    main()
