"""Triple-confluence detector (DESIGN.md). Everything is evaluated as of a bar close T0.

No function here reads a bar that closes after the evaluation time, and nothing
computes anything about what happened after T0.
"""
import numpy as np
import pandas as pd

import data as D

EVENTS_CSV = D.ROOT + "/research_pdca/events/events.csv"
Z_UP = {"50": 0.5, "38": 0.382}
SETS = ["STRICT", "R1", "R2", "R3", "R4", "R5", "R6", "R7", "R8"]


def load_events():
    e = pd.read_csv(EVENTS_CSV)
    t = pd.to_datetime(e.ts_utc).values.astype("datetime64[s]").astype(np.int64)
    loose = e.confidence.isin(["unverified", "date_only"]).values
    uns = e.unscheduled.values.astype(int) == 1
    # scheduled releases are known in advance; unscheduled ones count only once they happened
    return np.sort(t[~loose & ~uns]), np.unique(t[loose & ~uns] // 86400), np.sort(t[uns])


class Ctx:
    """All completed bars known at `now`, for one pair and one side."""

    def __init__(self, pair, side, m1, now, events=None):
        self.pair, self.s, self.now = pair, side, now
        assert len(m1["ts"]) == 0 or m1["ts"][-1] + 60 <= now
        self.b = {tf: D.orient(D.build_bars(m1, tf, now), side) for tf in D.TF_SEC}
        for b in self.b.values():
            assert len(b["end"]) == 0 or b["end"][-1] <= now
        self.atr = {tf: D.atr14(b) for tf, b in self.b.items()}
        self.st, self.h4c = {}, None
        for tf in ("W1", "D1", "H4", "H1"):
            st, c = D.dow_states(self.b[tf])
            self.st[tf] = st
            if tf == "H4":
                self.h4c = c
        self.piv = {}
        for tf in ("H1", "D1", "W1"):
            b = self.b[tf]
            self.piv[tf] = (np.flatnonzero(D.pivot_mask(b["h"], 5, 5, True)),
                            np.flatnonzero(D.pivot_mask(b["l"], 5, 5, False)))
        self.ev, self.evdays, self.uns = events if events else load_events()
        self.round = 1.0 if pair.endswith("JPY") else 0.01
        self._leg = {}
        self._major = {}

    # ---------- higher timeframe ----------
    def n(self, tf, t):
        return int(np.searchsorted(self.b[tf]["end"], t, side="right"))

    def state(self, tf, t):
        n = self.n(tf, t)
        return self.st[tf][n - 1] if n else D.UNKNOWN

    def leg(self, t):
        """H4 wave as of time t (needs H4 state UP in the oriented view)."""
        n15 = self.n("M15", t)
        n4 = self.n("H4", t)
        key = (n15, n4)
        if key in self._leg:
            return self._leg[key]
        res = None
        if n4 and n15 and self.st["H4"][n4 - 1] == D.UP:
            h4, m = self.b["H4"], self.b["M15"]
            for ai, A, hprev in self.h4c[n4 - 1]:
                i0 = np.searchsorted(m["start"], h4["start"][ai])
                i1 = np.searchsorted(m["start"], h4["end"][ai])
                if i1 <= i0 or i0 >= n15:
                    continue
                a = i0 + int(np.argmin(m["l"][i0:i1]))
                if a >= n15:
                    continue
                hi = m["h"][a:n15]
                hidx = a + int(np.argmax(hi))
                H = m["h"][hidx]
                if not H > hprev:
                    continue
                rm = np.maximum.accumulate(hi)
                s0 = int(np.searchsorted(rm, hprev, side="right"))
                dead = bool(np.any(m["c"][a + s0:n15] < rm[s0:] - 0.786 * (rm[s0:] - A)))
                R = H - A
                low_after = m["l"][hidx + 1:n15].min() if hidx + 1 < n15 else np.inf
                res = dict(A=A, A_i=int(ai), A_t=int(h4["start"][ai]), H=H,
                           H_t=int(m["start"][hidx]), H_end=int(m["end"][hidx]), dead=dead,
                           f382=H - 0.382 * R, f50=H - 0.5 * R, f618=H - 0.618 * R,
                           f786=H - 0.786 * R,
                           arr50=bool(low_after <= H - 0.5 * R), arr38=bool(low_after <= H - 0.382 * R))
                break
        self._leg[key] = res
        return res

    # ---------- reversal pattern ----------
    def shapes(self, tf, k, lst, H_end):
        """Bottom shapes whose last trough is at least 2 bars before bar k (as of close of k).

        lst = alternating 5-5 pivot list confirmed by bar k. Yields 3-trough shapes first.
        The caller decides whether bar k is the breakout bar."""
        b, atr = self.b[tf], self.atr[tf]
        lo, start = b["l"], b["start"]
        at = atr[k]
        if not at > 0:
            return []
        first_ok = int(np.searchsorted(start, H_end))  # all points after the wave end H
        first_ok = max(first_ok, k - 96, 5)
        out3, out2 = [], []
        sufmin = min(lo[k - 1], lo[k])
        for j in range(k - 2, first_ok, -1):
            v = lo[j]
            if v > sufmin:
                continue
            sufmin = v
            if not v < lo[j - 5:j].min():
                continue
            p = len(lst) - 1
            while p >= 0 and lst[p][0] >= j:
                p -= 1
            while p >= 0 and lst[p][1] == "L":
                p -= 1
            if p < 1 or lst[p][0] < first_ok:
                continue
            n2, b2 = lst[p], lst[p - 1]
            if b2[1] != "L" or b2[0] < first_ok:
                continue
            # double bottom
            if abs(b2[2] - v) <= 0.5 * at and n2[2] - max(b2[2], v) >= 1.0 * at:
                if lo[b2[0]:k + 1].min() >= min(b2[2], v):
                    out2.append(dict(type="DB", troughs=[(b2[0], b2[2]), (j, v)],
                                     necks=[(n2[0], n2[2])]))
            if p < 3:
                continue
            n1, b1 = lst[p - 2], lst[p - 3]
            if n1[1] != "H" or b1[1] != "L" or b1[0] < first_ok:
                continue
            t = [b1[2], b2[2], v]
            if lo[b1[0]:k + 1].min() < min(t) or abs(n1[2] - n2[2]) > 1.0 * at:
                continue
            kind = None
            if max(t) - min(t) <= 0.5 * at:
                if min(n1[2], n2[2]) - max(t) >= 1.0 * at:
                    kind = "TB"
            elif min(b1[2], v) - b2[2] > 0.5 * at:
                kind = "IHS"
            if kind:
                out3.append(dict(type=kind, troughs=[(b1[0], b1[2]), (b2[0], b2[2]), (j, v)],
                                 necks=[(n1[0], n1[2]), (n2[0], n2[2])]))
        return out3 + out2

    @staticmethod
    def neck_at(sh, i):
        nk = sh["necks"]
        if len(nk) == 1:
            return nk[0][1]
        (i1, p1), (i2, p2) = nk
        return p1 + (p2 - p1) / (i2 - i1) * (i - i1)

    def is_break(self, tf, sh, k):
        """Bar k is the first body close >= neckline + 0.3 ATR after the last trough."""
        c, atr = self.b[tf]["c"], self.atr[tf]
        if not c[k] >= self.neck_at(sh, k) + 0.3 * atr[k]:
            return False
        for i in range(sh["troughs"][-1][0] + 1, k):
            if c[i] >= self.neck_at(sh, i) + 0.3 * atr[i]:
                return False
        return True

    # ---------- lines ----------
    @staticmethod
    def clusters(prices, width, need):
        """Index groups of prices all within `width`, with at least `need` members."""
        order = np.argsort(prices, kind="stable")
        p = prices[order]
        seen, out = set(), []
        for i in range(len(p)):
            j = int(np.searchsorted(p, p[i] + width, side="right"))
            if j - i >= need and (i, j) not in seen:
                seen.add((i, j))
                out.append(order[i:j])
        return out

    def major_lines(self, t):
        """D1 / W1 levels made of 3 or more confirmed pivots within 0.5 ATR(D1)."""
        nd, nw = self.n("D1", t), self.n("W1", t)
        if (nd, nw) not in self._major:
            lv = []
            atd = self.atr["D1"][nd - 1] if nd else np.nan
            if atd > 0:
                for tf, n in (("D1", nd), ("W1", nw)):
                    hi, lo = self.piv[tf]
                    pr = np.r_[self.b[tf]["h"][hi[hi + 5 < n]], self.b[tf]["l"][lo[lo + 5 < n]]]
                    for g in self.clusters(pr, 0.5 * atd, 3):
                        lv.append((float(pr[g].mean()), tf, len(g)))
            self._major[(nd, nw)] = lv
        return self._major[(nd, nw)]

    def h1_pivots(self, n1, high=True):
        ix = self.piv["H1"][0 if high else 1]
        return ix[(ix >= n1 - 480) & (ix + 5 < n1)]

    def flip_levels(self, t):
        """Ceiling(s) touched before and then closed above by 0.3 ATR(H1), last 480 H1 bars."""
        h1 = self.b["H1"]
        n1 = self.n("H1", t)
        at = self.atr["H1"][n1 - 1]
        ix = self.h1_pivots(n1, True)
        pr = h1["h"][ix]
        c = h1["c"]
        out, seen = [], set()
        for g in self.clusters(pr, 0.5 * at, 1):
            mem = np.sort(ix[g])
            group = []
            for q, i in enumerate(mem):
                group.append(int(i))
                L = float(np.mean(h1["h"][group]))
                nxt = int(mem[q + 1]) if q + 1 < len(mem) else n1
                br = np.flatnonzero(c[i + 1:nxt] >= L + 0.3 * at)
                if len(br):
                    key = tuple(group)
                    if key not in seen:
                        seen.add(key)
                        out.append(dict(L=L, res=list(group), brk=int(i + 1 + br[0])))
                    group = []
        return out, n1, at

    def flip(self, t, plow, first_t, f618, upper, need_res):
        """Best flip level for a pattern (lowest point plow, first trough at first_t)."""
        h1 = self.b["H1"]
        levels, n1, at = self._flip_cache
        band = 0.25 * at
        best = None
        for lv in levels:
            L = lv["L"]
            if len(lv["res"]) < need_res or abs(plow - L) > band:
                continue
            if not (f618 - band <= L <= upper + band) or h1["end"][lv["brk"]] > first_t:
                continue
            seg = h1["c"][max(0, n1 - 480):n1]
            side = np.where(seg > L + band, 1, np.where(seg < L - band, -1, 0))
            side = side[side != 0]
            breaks = int(np.sum(side[1:] != side[:-1]))
            if breaks >= 3:
                continue
            sup = [int(i) for i in self.h1_pivots(n1, False)
                   if i > lv["brk"] and abs(h1["l"][i] - L) <= band and h1["end"][i] <= first_t]
            total = len(lv["res"]) + len(sup) + 1
            if need_res >= 2 and total < 3:
                continue
            key = (total, -abs(plow - L))
            if best is None or key > best[0]:
                best = (key, dict(L=L, band=band, res=lv["res"], brk=lv["brk"], sup=sup,
                                  total=total, breaks=breaks))
        return best[1] if best else None

    # ---------- evaluation at T0 ----------
    def evaluate(self, tf, j, sh, leg):
        """j = confirmation bar (T0 = its close); breakout bar is j-1."""
        b, atr = self.b[tf], self.atr[tf]
        k = j - 1
        t0 = int(b["end"][j])
        n1 = self.n("H1", t0)
        ath = self.atr["H1"][n1 - 1]
        plow = min(p for _, p in sh["troughs"])
        band = 0.25 * ath
        z50 = bool(leg["arr50"] and leg["f618"] - band <= plow <= leg["f50"] + band)
        z38 = bool(leg["arr38"] and leg["f618"] - band <= plow <= leg["f382"] + band)
        if not (z50 or z38):
            return None
        e1 = bool(b["c"][j] > self.neck_at(sh, j))
        e2 = False
        for i in (k, j):
            body = b["c"][i] - b["o"][i]
            if body >= 1.0 * atr[i] and b["h"][i] - b["c"][i] <= body:
                e2 = True
        entry = float(b["px"][j])
        stop = float(min(leg["f786"], plow) - 0.1 * ath)
        first_t = int(b["start"][sh["troughs"][0][0]])

        fl = self.flip_levels(t0)
        self._flip_cache = fl
        flips = {}
        for z, ok in (("50", z50), ("38", z38)):
            upper = leg["f50"] if z == "50" else leg["f382"]
            for need in (2, 1):
                flips[z, need] = self.flip(t0, plow, first_t, leg["f618"], upper, need) if ok else None

        major = self.major_lines(t0)
        obst = [(leg["H"], "H4波の高値安値")] if leg["H"] > entry else []
        obst += [(p, tfm + "主要線") for p, tfm, _ in major if p > entry]
        ix = self.h1_pivots(n1, True)
        pr = self.b["H1"]["h"][ix]
        obst += [(float(pr[g].mean()), "H1ライン") for g in self.clusters(pr, 0.5 * ath, 2)
                 if pr[g].mean() > entry]
        target, tkind = min(obst) if obst else (np.nan, "なし")
        risk = entry - stop
        rr = float((target - entry) / risk) if risk > 0 and obst else np.nan

        rnd = float(np.floor(entry / self.round + 1e-7) + 1) * self.round
        walls_l = [(p, tfm + "主要線") for p, tfm, _ in major if p > entry]
        lw = min(walls_l) if walls_l else (np.inf, "")
        aw = min(lw, (rnd, "キリ番"))

        i = int(np.searchsorted(self.ev, t0))
        gaps = []
        if i > 0:
            gaps.append(t0 - self.ev[i - 1])
        if i < len(self.ev):
            gaps.append(self.ev[i] - t0)
        gap = min(gaps) / 60 if gaps else np.nan
        since = (t0 - self.ev[i - 1]) / 3600 if i > 0 else np.nan
        past = self.uns[self.uns <= t0]
        if len(past):
            gap = np.nanmin([gap, (t0 - past[-1]) / 60])
            since = np.nanmin([since, (t0 - past[-1]) / 3600])
        rel_ok = bool(not (gap <= 60) and (t0 // 86400) not in set(self.evdays.tolist()))

        h1 = self.b["H1"]
        i0 = max(1, int(np.searchsorted(h1["start"], t0 - 86400)))
        rng = h1["h"][i0:n1] - h1["l"][i0:n1]
        crisis = bool(np.any(rng >= 3 * self.atr["H1"][i0 - 1:n1 - 1]))
        band158 = bool(self.pair == "USDJPY" and self.s == 1 and entry >= 158.0)

        sma = lambda e: h1["c"][e - 20:e].mean()
        pt = self.b[tf]
        micro = np.flatnonzero(D.pivot_mask(pt["l"][max(0, k - 12):k], 2, 2, False)) + max(0, k - 12)
        buildup = bool(len(micro) >= 2 and np.all(np.diff(pt["l"][micro]) > 0))
        tl = self.trendline(n1, ath)
        tl_match = bool(tl and abs(tl["now"] - plow) <= 0.5 * ath)

        s = self.s
        px = lambda v: float(s * v)
        rec = dict(
            pair=self.pair, side="BUY" if s == 1 else "SELL", tf_pattern=tf, t0=t0,
            t0_utc=str(np.datetime64(t0, "s")), leg_id=f"{self.pair}_{'BUY' if s == 1 else 'SELL'}_{np.datetime64(leg['A_t'], 's')}",
            W1=self.state("W1", t0), D1=self.state("D1", t0), H4=self.state("H4", t0),
            H1=self.state("H1", t0),
            A=px(leg["A"]), H=px(leg["H"]), fib50=px(leg["f50"]), fib618=px(leg["f618"]),
            fib786=px(leg["f786"]), pattern_type=sh["type"],
            trough_times="|".join(str(np.datetime64(int(pt["start"][i]), "s")) for i, _ in sh["troughs"]),
            trough_prices="|".join(f"{px(p):.5f}" for _, p in sh["troughs"]),
            neck_times="|".join(str(np.datetime64(int(pt["start"][i]), "s")) for i, _ in sh["necks"]),
            neck_prices="|".join(f"{px(p):.5f}" for _, p in sh["necks"]),
            neck=px(self.neck_at(sh, k)), entry=px(entry), stop=px(stop),
            stop_pattern_only=px(plow - 0.1 * ath), target=px(target), target_kind=tkind,
            measured_move=px(self.neck_at(sh, k) + (self.neck_at(sh, k) - plow)), rr=rr,
            wall_dist_atr=float((aw[0] - entry) / ath), wall_kind=aw[1],
            wall_lines_dist_atr=float((lw[0] - entry) / ath),
            min_event_gap_min=float(gap), hours_since_event=float(since), crisis=crisis,
            band158=band158,
            ma_slope="順" if sma(n1) - sma(n1 - 5) > 0 else "逆",
            buildup=buildup, tl_match=tl_match,
            round_dist=float(abs(plow - np.round(plow / self.round) * self.round) / ath),
            spread=float(b["ac"][j] - b["bc"][j]), atr_h1=float(ath),
            untestable="要人発言・中銀スタンス・一覧外の指標",
            z50=z50, z38=z38, e1=e1, e2=e2, release_ok=rel_ok)
        for (z, need), f in flips.items():
            rec[f"flip{z}_{need}"] = f is not None
        best = flips["50", 2] or flips["38", 2] or flips["50", 1] or flips["38", 1]
        rec.update(flip_level=px(best["L"]) if best else np.nan,
                   n_res_touch=len(best["res"]) if best else 0,
                   n_sup_touch=len(best["sup"]) + 1 if best else 0,
                   n_breaks=best["breaks"] if best else np.nan)
        draw = dict(shape=sh, flip=best, leg=leg, tl=tl, j=j, tf=tf)
        return rec, draw

    def trendline(self, n1, ath):
        """Owner rule (tag only): anchor at the 240-bar extreme, 2nd point >= 20 bars on,
        2 or more further touches, steepest."""
        h1 = self.b["H1"]
        w0 = max(0, n1 - 240)
        a = w0 + int(np.argmin(h1["l"][w0:n1]))
        pa = h1["l"][a]
        best = None
        for i in self.piv["H1"][1]:
            if i < a + 20 or i + 5 >= n1 or i >= n1:
                continue
            slope = (h1["l"][i] - pa) / (i - a)
            x = np.arange(a, n1)
            line = pa + slope * (x - a)
            if np.any(h1["c"][a:i + 1] < line[:i + 1 - a] - 0.25 * ath):
                continue
            touches = []
            for t in x[np.abs(h1["l"][a:n1] - line) <= 0.25 * ath]:
                if abs(t - a) >= 5 and abs(t - i) >= 5 and (not touches or t - touches[-1] >= 5):
                    touches.append(int(t))
            if len(touches) >= 2 and (best is None or slope > best["slope"]):
                best = dict(slope=slope, a=int(a), i=int(i), touches=touches,
                            now=float(pa + slope * (n1 - 1 - a)))
        return best

    # ---------- scan ----------
    def scan(self, t_from=0, legs=None, keep_draw=False):
        """Walk M15 and M5 closes. Returns candidates (breakout + next bar) and leg events."""
        cands = []
        legs = {} if legs is None else legs

        def legrec(leg):
            lid = f"{self.pair}_{'BUY' if self.s == 1 else 'SELL'}_{np.datetime64(leg['A_t'], 's')}"
            if lid not in legs:
                legs[lid] = dict(first=None, ev=set())
            return legs[lid]

        for tf in ("M15", "M5"):
            b = self.b[tf]
            alt = D.Alternator(b)
            end = b["end"]
            h4_i = np.searchsorted(self.b["H4"]["end"], end, side="right") - 1
            d1_i = np.searchsorted(self.b["D1"]["end"], end, side="right") - 1
            w1_i = np.searchsorted(self.b["W1"]["end"], end, side="right") - 1
            h1_i = np.searchsorted(self.b["H1"]["end"], end, side="right") - 1
            for j in range(len(end)):
                if j >= 1:
                    k = j - 1
                    alt.step(k)
                else:
                    continue
                if end[j] < t_from or h4_i[j] < 0 or self.st["H4"][h4_i[j]] != D.UP:
                    continue
                if h1_i[j] < 40:
                    continue
                leg = self.leg(int(end[j]))
                if leg is None:
                    continue
                d1 = self.st["D1"][d1_i[j]] if d1_i[j] >= 0 else D.UNKNOWN
                w1 = self.st["W1"][w1_i[j]] if w1_i[j] >= 0 else D.UNKNOWN
                lr = legrec(leg)
                lr["first"] = int(end[j]) if lr["first"] is None else min(lr["first"], int(end[j]))
                if tf == "M15":
                    lr["ev"].add(("F1", "", d1, w1))
                if leg["dead"] or not leg["arr38"]:
                    continue
                if tf == "M15":
                    for z in ("50", "38"):
                        if leg["arr" + z]:
                            lr["ev"].add(("F4", z, d1, w1))
                ath = self.atr["H1"][h1_i[j]]
                top = leg["f382"] + 0.25 * ath
                bot = leg["f618"] - 0.25 * ath
                # F5: a shape is forming inside the zone (no breakout yet), as of bar j
                need = [z for z in ("50", "38") if leg["arr" + z] and ("F5", z, d1, w1) not in lr["ev"]]
                if need and b["l"][max(0, j - 96):j + 1].min() <= top:
                    # pivot list confirmed up to bar k is a causal subset of that at bar j
                    for sh in self.shapes(tf, j, alt.lst, leg["H_end"]):
                        plow = min(p for _, p in sh["troughs"])
                        for z in need:
                            up = leg["f50" if z == "50" else "f382"] + 0.25 * ath
                            if bot <= plow <= up:
                                lr["ev"].add(("F5", z, d1, w1))
                # breakout at k = j-1, confirmation at j
                if k < 100:
                    continue
                if not (b["l"][max(0, k - 96):k + 1].min() <= top):
                    continue
                for sh in self.shapes(tf, k, alt.lst, leg["H_end"]):
                    plow = min(p for _, p in sh["troughs"])
                    if not (bot <= plow <= top) or not self.is_break(tf, sh, k):
                        continue
                    r = self.evaluate(tf, j, sh, leg)
                    if r is None:
                        continue
                    rec, draw = r
                    if keep_draw:
                        rec["_draw"] = draw
                    cands.append(rec)
                    break
        return cands, legs


# ---------- graded sets (all derived from the recorded flags) ----------
def gates(r, st, side_oriented=True):
    """Gate name -> passed, for set st. r holds raw (un-mirrored) state names."""
    up = "UP" if r["side"] == "BUY" else "DOWN"
    opp = "DOWN" if r["side"] == "BUY" else "UP"
    z = "38" if st == "R8" else "50"
    g = {}
    g["D1"] = r["D1"] == up or (st == "R2" and r["D1"] == "RANGE")
    g["W1"] = (r["W1"] != opp) if st == "R1" else r["W1"] in (up, "UNKNOWN")
    g["zone"] = bool(r["z" + z])
    g["confirm"] = bool(r["e1"]) and (st == "R4" or bool(r["e2"]))
    g["flip"] = True if st == "R7" else bool(r[f"flip{z}_{1 if st == 'R3' else 2}"])
    g["RR"] = True if st == "R6" else bool(r["rr"] >= 2.0)
    g["wall"] = (r["wall_lines_dist_atr"] if st == "R5" else r["wall_dist_atr"]) > 3.0
    g["release"] = bool(r["release_ok"])
    g["crisis"] = not r["crisis"]
    g["band158"] = not r["band158"]
    return g


ORDER = [("F6", ["D1", "W1", "zone"]), ("F7", ["confirm"]), ("F8", ["flip"]), ("F9", ["RR"]),
         ("F10", ["wall"]), ("F11", ["release"]), ("F12", ["crisis", "band158"])]


def state_names(side):
    """Scan runs in the mirrored view for sells: translate state names back to real direction."""
    if side == 1:
        return {}
    return {"UP": "DOWN", "DOWN": "UP"}


def unmirror(rec):
    if rec["side"] == "SELL":
        sw = state_names(-1)
        for k in ("W1", "D1", "H4", "H1"):
            rec[k] = sw.get(rec[k], rec[k])
    return rec
