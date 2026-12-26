"""Strictly causal H1 (bid) recogniser: swings, respected levels, trendlines, patterns, triggers + placebo.

Everything decided at bar t uses bars <= t only.  Group 0 = real objects, groups 1..N = placebo (fake) objects.
"""
import numpy as np
import pandas as pd

N_PLACEBO = 5
SEED = 20261223
ZZ = 2.0            # zigzag reversal, ATR
HW = 0.25           # level half width, ATR
LV_GAP, LV_LOOK = 10, 300
LN_LOOK, LN_SEP, LN_TOUCH_SEP, LN_BODY, LN_BREAK, LN_TOL = 200, 20, 5, 0.1, 0.25, 0.25
LN_SMIN, LN_SMAX, LN_MAXAGE, LN_K = 0.01, 0.2, 400, 2
RETEST = 12
FAR = 1.0
PT_LOOK, PT_WIDTH, PT_HEIGHT, PT_SIM, PT_TREND, PT_HEAD = 100, 12, 3.0, 0.25, 3.0, 0.15


class Obj:
    def __init__(self, **kw):
        self.__dict__.update(kw)


class Recogniser:
    def __init__(self, o, h, l, c, atr, day, seg, pair_seed=0):
        self.o, self.h, self.l, self.c, self.atr, self.day, self.seg = o, h, l, c, atr, day, seg
        self.n = len(c)
        self.rng = [np.random.default_rng([SEED, pair_seed, g]) for g in range(N_PLACEBO + 1)]
        self.out = []       # triggers
        self.lines_log = []  # every real line that was ever eligible
        self.pattern_log = []
        self.respected_at = {}  # trigger bar -> [(lo, hi)] real levels alive (for 'next level' target)
        self.week = day - pd.to_timedelta(day.weekday, unit="D")

    # ------------------------------------------------------------------ main loop
    def run(self):
        n, seg = self.n, self.seg
        for t in range(n):
            if t == 0 or seg[t] != seg[t - 1]:
                self.reset(t)
                continue
            a = self.atr[t]
            if not np.isfinite(a) or a <= 0:
                continue
            sw = self.zigzag(t)
            self.named(t)
            self.level_triggers(t)
            self.line_step(t, sw)
            self.pattern_step(t, sw)
            if sw is not None:
                self.level_swing(t, sw)
            self.respected_at[t] = [(v.c - v.hw, v.c + v.hw) for v in self.levels[0] if not v.dead]
        return self.out

    def reset(self, t):
        self.s0 = t
        self.zdir, self.zhi, self.zlo = 0, t, t
        self.swings = []
        self.levels = [[] for _ in range(N_PLACEBO + 1)]
        self.lines = [[] for _ in range(N_PLACEBO + 1)]
        self.cands = []
        self.seen = set()
        self.patterns = []
        self.nd = []  # named levels bookkeeping
        self.prev_day, self.prev_week = None, None
        self.day_hl = [t, t]
        self.week_hl = [t, t]

    # ------------------------------------------------------------------ swings
    def zigzag(self, t):
        h, l, r = self.h, self.l, ZZ * self.atr[t]
        new = None
        if self.zdir >= 0 and h[t] >= h[self.zhi]:
            self.zhi = t
            up_ext = True
        else:
            up_ext = False
        if self.zdir <= 0 and l[t] <= l[self.zlo]:
            self.zlo = t
            dn_ext = True
        else:
            dn_ext = False
        if self.zdir >= 0 and not up_ext and h[self.zhi] - l[t] >= r:
            new = ("H", self.zhi, h[self.zhi], t)
            x = self.zhi
            self.zdir, self.zlo = -1, x + 1 + int(np.argmin(l[x + 1:t + 1]))
        elif self.zdir <= 0 and not dn_ext and h[t] - l[self.zlo] >= r:
            new = ("L", self.zlo, l[self.zlo], t)
            x = self.zlo
            self.zdir, self.zhi = 1, x + 1 + int(np.argmax(h[x + 1:t + 1]))
        if new:
            self.swings.append(new)
        return new

    # ------------------------------------------------------------------ levels
    def new_level(self, t, center, hw, sup, src, members, expiry):
        """Real level plus its matched fakes (same hw/expiry, centre shifted by a random 1-3 ATR)."""
        parent = Obj(c=center, hw=hw, sup=sup, src=src, members=members, expiry=expiry, born=t, dead=False, brk=None)
        parent.parent = parent
        self.levels[0].append(parent)
        a, px = self.atr[t], self.c[t]
        for g in range(1, N_PLACEBO + 1):
            for _ in range(20):
                r = self.rng[g]
                fc = center + (1 if r.random() < .5 else -1) * r.uniform(1, 3) * a
                if abs(px - fc) > hw:
                    break
            else:
                continue
            f = Obj(c=fc, hw=hw, sup=bool(px > fc), src=src, members=[], born=t, dead=False, brk=None, parent=parent)
            self.levels[g].append(f)

    def named(self, t):
        """Previous 17:00-NY day and previous week high/low."""
        h, l, d, w = self.h, self.l, self.day, self.week
        a = self.atr[t - 1]
        for key, cal, hl, maxgap in (("day", d, self.day_hl, 4), ("week", w, self.week_hl, 7)):
            if cal[t] != cal[t - 1]:
                first = hl is self.day_hl and self.prev_day is None or hl is self.week_hl and self.prev_week is None
                for g in range(N_PLACEBO + 1):
                    for lv in self.levels[g]:
                        if lv.src.startswith("prev_" + key):
                            lv.dead = True
                complete = not first  # the first (partial) period of a segment is never used
                if key == "day":
                    self.prev_day = 1
                else:
                    self.prev_week = 1
                if complete and (cal[t] - cal[t - 1]).days <= maxgap and np.isfinite(a):
                    for nm, i, sup in ((f"prev_{key}_high", hl[0], False), (f"prev_{key}_low", hl[1], True)):
                        px = h[i] if nm.endswith("high") else l[i]
                        hw = HW * a
                        # already closed beyond (gap) -> not a level
                        if (not sup and self.c[t - 1] > px + hw) or (sup and self.c[t - 1] < px - hw):
                            continue
                        self.new_level(t - 1, px, hw, sup, nm, [i], 10 ** 9)
                hl[0] = hl[1] = t
            else:
                if h[t] > h[hl[0]]:
                    hl[0] = t
                if l[t] < l[hl[1]]:
                    hl[1] = t

    def level_swing(self, t, sw):
        kind, x, p, _ = sw
        sup = kind == "L"
        joined = False
        for lv in self.levels[0]:
            if not lv.dead and lv.sup == sup and abs(p - lv.c) <= lv.hw:
                if x - lv.members[-1] >= LV_GAP:
                    lv.members.append(x)
                    if lv.src == "respected":
                        lv.expiry = lv.members[-2] + LV_LOOK  # two reversals must stay within the look-back
                joined = True
        if joined:
            return
        a = self.atr[t]
        prior = [s for s in self.swings[:-1] if s[0] == kind and x - s[1] >= LV_GAP and s[1] >= t - LV_LOOK
                 and abs(s[2] - p) <= 2 * HW * a]
        best = None
        for s in prior[::-1]:
            ctr = (s[2] + p) / 2
            seg = self.c[s[1]:t + 1]
            if (not sup and seg.max() > ctr + HW * a) or (sup and seg.min() < ctr - HW * a):
                continue
            mem = [s[1]]
            for q in prior:
                if q[1] > s[1] and abs(q[2] - ctr) <= HW * a and q[1] - mem[-1] >= LV_GAP and x - q[1] >= LV_GAP:
                    mem.append(q[1])
            mem.append(x)
            if best is None or len(mem) > len(best[1]):
                best = (ctr, mem)
        if best:
            self.new_level(t, best[0], HW * a, sup, "respected", best[1], best[1][-2] + LV_LOOK)

    def level_triggers(self, t):
        o, h, l, c, a = self.o[t], self.h[t], self.l[t], self.c[t], self.atr[t]
        for g in range(N_PLACEBO + 1):
            keep = []
            for lv in self.levels[g]:
                par = lv.parent
                lo, hi = lv.c - lv.hw, lv.c + lv.hw
                if lv.brk is not None:  # waiting for the retest
                    side, b = (1 if not lv.sup else -1), lv.brk
                    if (side > 0 and c < lo) or (side < 0 and c > hi) or t - b > RETEST:
                        continue
                    into = l <= hi if side > 0 else h >= lo
                    if into and (c > hi if side > 0 else c < lo):
                        self.emit(g, "LEVEL_BREAK_RETEST", t, side, (c - hi if side > 0 else lo - c),
                                  lo if side > 0 else hi, lv.c, self.level_geo(lv, b))
                        continue
                    keep.append(lv)
                    continue
                if lv.dead or (g == 0 and lv.src == "respected" and t > lv.expiry) or \
                        (g > 0 and par.src == "respected" and t > par.expiry):
                    continue
                if t <= lv.born:
                    keep.append(lv)
                    continue
                broke = c < lo if lv.sup else c > hi
                if broke:
                    lv.brk = t
                    lv.dead = True
                    keep.append(lv)
                    continue
                rng = h - l
                if lv.sup:
                    ok = l <= hi and c > hi and self.c[t - 1] > hi and rng > 0 and min(o, c) - l >= .5 * rng
                else:
                    ok = h >= lo and c < lo and self.c[t - 1] < lo and rng > 0 and h - max(o, c) >= .5 * rng
                if ok:
                    side = 1 if lv.sup else -1
                    self.emit(g, "LEVEL_REJECT", t, side, (c - hi if side > 0 else lo - c),
                              lo if side > 0 else hi, lv.c, self.level_geo(lv, None))
                keep.append(lv)
            self.levels[g] = keep

    def level_geo(self, lv, brk):
        p = lv.parent
        return {"lo": lv.c - lv.hw, "hi": lv.c + lv.hw, "src": lv.src, "born": lv.born, "members": list(p.members),
                "touches": len(p.members), "sup": bool(lv.sup), "break_bar": brk}

    # ------------------------------------------------------------------ trendlines
    def lv(self, ln, i):
        return ln.p1 + ln.s * (i - ln.x1)

    def line_touch_ok(self, ln, i):
        px = self.l[i] if ln.d > 0 else self.h[i]
        return abs(px - self.lv(ln, i)) <= LN_TOL * ln.a

    def body_beyond(self, ln, i0, i1, tol):
        x = np.arange(i0, i1 + 1)
        body = np.minimum(self.o[i0:i1 + 1], self.c[i0:i1 + 1]) if ln.d > 0 else \
            np.maximum(self.o[i0:i1 + 1], self.c[i0:i1 + 1])
        return int((ln.d * (self.lv(ln, x) - body) > tol * ln.a).sum())

    def line_step(self, t, sw):
        a = self.atr[t]
        # new candidates from a newly confirmed swing (second anchor)
        if sw is not None:
            kind, x2, p2, _ = sw
            d = 1 if kind == "L" else -1
            w0 = max(self.s0, t - LN_LOOK + 1)
            x1 = w0 + int(np.argmin(self.l[w0:t + 1]) if d > 0 else np.argmax(self.h[w0:t + 1]))
            if x2 - x1 >= LN_SEP and any(s[0] == kind and s[1] == x1 for s in self.swings):
                p1 = self.l[x1] if d > 0 else self.h[x1]
                s = (p2 - p1) / (x2 - x1)
                if LN_SMIN * a <= d * s <= LN_SMAX * a and (d, x1, x2) not in self.seen:
                    self.seen.add((d, x1, x2))
                    ln = Obj(d=d, x1=x1, x2=x2, p1=p1, p2=p2, s=s, a=a, touches=[], scanned=x1, det=None, brk=None)
                    if self.body_beyond(ln, x1, t, LN_BODY) == 0:
                        self.cands.append(ln)
        # pending candidates: accumulate touches, drop on any body violation
        keep = []
        for ln in self.cands:
            if self.body_beyond(ln, t, t, LN_BODY) or t - ln.x1 > LN_LOOK - 1:
                continue
            for i in range(ln.scanned, t + 1):
                if self.line_touch_ok(ln, i) and abs(i - ln.x1) >= LN_TOUCH_SEP and abs(i - ln.x2) >= LN_TOUCH_SEP \
                        and (not ln.touches or i - ln.touches[-1] >= LN_TOUCH_SEP):
                    ln.touches.append(i)
            ln.scanned = t + 1
            w0 = max(self.s0, t - LN_LOOK + 1)
            ext = self.l[w0:t + 1].min() >= ln.p1 - 1e-12 if ln.d > 0 else self.h[w0:t + 1].max() <= ln.p1 + 1e-12
            if not ext:
                continue
            if len(ln.touches) >= 2:
                ln.det = t
                ln.parent = ln
                ln.selected = False
                self.lines[0].append(ln)
            else:
                keep.append(ln)
        self.cands = keep
        for g in range(N_PLACEBO + 1):
            self.line_eval(g, t)

    def make_fakes(self, ln, t):
        a, px = self.atr[t], self.c[t]
        for g in range(1, N_PLACEBO + 1):
            r = self.rng[g]
            sh = (1 if r.random() < .5 else -1) * r.uniform(1, 3) * a
            if ln.d * (px - (self.lv(ln, t) + sh)) <= LN_TOL * ln.a:  # wrong side of price: shift away instead
                sh = -ln.d * abs(sh)
                if ln.d * (px - (self.lv(ln, t) + sh)) <= LN_TOL * ln.a:
                    continue
            f = Obj(d=ln.d, x1=ln.x1, x2=ln.x2, p1=ln.p1 + sh, p2=ln.p2 + sh, s=ln.s, a=ln.a, touches=[], det=t,
                    brk=None, parent=ln, selected=True)
            self.lines[g].append(f)

    def line_eval(self, g, t):
        o, h, l, c = self.o[t], self.h[t], self.l[t], self.c[t]
        keep, alive = [], []
        for ln in self.lines[g]:
            v, tol, d = self.lv(ln, t), LN_TOL * ln.a, ln.d
            if ln.brk is not None:  # broken: only the retest remains; the line is never reused
                side = -d
                if side * (c - v) < -tol or t - ln.brk > RETEST:
                    continue
                reach = h >= v - tol if d > 0 else l <= v + tol
                if reach and side * (c - v) > tol:
                    self.emit(g, "LINE_BREAK_RETEST", t, side, side * (c - v), v, v, self.line_geo(ln, t))
                    continue
                keep.append(ln)
                continue
            if t - ln.x1 > LN_MAXAGE:
                continue
            alive.append(ln)
        # steepest first, at most LN_K per direction, near-identical lines collapsed
        sel = []
        for d in (1, -1):
            chosen = []
            for ln in sorted((x for x in alive if x.d == d), key=lambda x: -d * x.s / x.a):
                if len(chosen) < LN_K and all(abs(self.lv(ln, t) - self.lv(q, t)) > .5 * ln.a for q in chosen):
                    chosen.append(ln)
            sel += chosen
        for ln in alive:
            v, tol, d = self.lv(ln, t), LN_TOL * ln.a, ln.d
            chosen = ln in sel
            if chosen and g == 0 and not ln.selected:
                ln.selected = True
                self.lines_log.append(self.line_geo(ln, t) | {
                    "body_any": self.body_beyond(ln, ln.x1, t, 1e-9), "body_tol": self.body_beyond(ln, ln.x1, t, LN_BODY)})
                self.make_fakes(ln, t)
            if d * (v - c) > LN_BREAK * ln.a:  # close beyond: dies permanently
                if chosen:
                    ln.brk = t
                    keep.append(ln)
                continue
            if chosen and t > ln.x2:
                reach = l <= v + tol if d > 0 else h >= v - tol
                last = max([ln.x2] + ln.touches[-1:])
                back = d * (c - v) > 0 and d * (self.c[t - 1] - self.lv(ln, t - 1)) > 0
                new_touch = reach and t - last >= LN_TOUCH_SEP
                at_det = g == 0 and ln.touches and ln.touches[-1] == t and ln.det == t
                if back and reach and (new_touch or at_det):
                    self.emit(g, "LINE_TOUCH", t, d, d * (c - v), v, v, self.line_geo(ln, t))
            if t > ln.det and self.line_touch_ok(ln, t) and abs(t - ln.x2) >= LN_TOUCH_SEP \
                    and (not ln.touches or t - ln.touches[-1] >= LN_TOUCH_SEP):
                ln.touches.append(t)
            keep.append(ln)
        self.lines[g] = keep

    def line_geo(self, ln, t):
        return {"d": ln.d, "x1": ln.x1, "x2": ln.x2, "p1": ln.p1, "p2": ln.p2, "s": ln.s, "atr0": ln.a,
                "touches_bars": [i for i in ln.touches if i <= t], "det": ln.det, "break_bar": ln.brk,
                "touches": 2 + len([i for i in ln.touches if i <= t]), "age": t - ln.x1,
                "slope_atr": abs(ln.s) / ln.a}

    # ------------------------------------------------------------------ patterns
    def pattern_step(self, t, sw):
        c, h, l = self.c, self.h, self.l
        keep = []
        for p in self.patterns:
            d, neck = p.d, p.neck  # d=+1 top pattern
            if (d > 0 and h[t] > p.ext) or (d < 0 and l[t] < p.ext) or t > p.expiry:
                continue
            if d * (neck - c[t]) > 0:  # first close beyond the neckline
                side = -d
                self.emit(0, "PATTERN_NECK", t, side, abs(c[t] - neck), neck, neck, p.geo)
                continue
            keep.append(p)
        self.patterns = keep
        if sw is None:
            return
        d = 1 if sw[0] == "H" else -1
        for name, k in (("head_and_shoulders", 5), ("double", 3)):
            if len(self.swings) < k:
                continue
            pts = self.swings[-k:]
            peaks, mids = pts[0::2], pts[1::2]
            x1, x_last = peaks[0][1], peaks[-1][1]
            val = [d * s[2] for s in peaks]
            neck = d * min(d * s[2] for s in mids)
            ext = d * max(val)
            height = d * (ext - neck)
            a = self.atr[t]
            if x_last - x1 < PT_WIDTH or height < PT_HEIGHT * a or x1 - PT_LOOK < self.s0:
                continue
            if abs(val[0] - val[-1]) > PT_SIM * height:
                continue
            if k == 5 and val[1] - max(val[0], val[2]) < PT_HEAD * height:
                continue
            w0 = x1 - PT_LOOK
            if d > 0:
                move, top = ext - l[w0:x1 + 1].min(), h[w0:t + 1].max()
                crossed = c[x1:t + 1].min() < neck
                at_ext = ext >= top - 1e-12
            else:
                move, top = h[w0:x1 + 1].max() - ext, l[w0:t + 1].min()
                crossed = c[x1:t + 1].max() > neck
                at_ext = ext <= top + 1e-12
            if move < PT_TREND * height or not at_ext or crossed:
                continue
            kind = ("H&S" if d > 0 else "inverse H&S") if k == 5 else ("double top" if d > 0 else "double bottom")
            geo = {"pattern": kind, "points": [(s[1], s[2]) for s in pts], "neck": neck, "conf": t,
                   "height_atr": height / a, "width": x_last - x1, "trend_multiple": move / height,
                   "at_100_extreme": bool(at_ext), "touches": np.nan}
            self.pattern_log.append(geo)
            self.patterns.append(Obj(d=d, neck=neck, ext=ext, a=a, geo=geo, expiry=t + max(24, x_last - x1)))
            break  # H&S takes precedence over the double it contains

    # ------------------------------------------------------------------ output
    def emit(self, g, trig, t, side, beyond, edge, obj_px, geo):
        a = self.atr[t]
        self.out.append({"group": g, "trigger": trig, "bar": t, "side": side, "atr": a, "dist_atr": beyond / a,
                         "edge": edge, "obj_px": obj_px, "geo": geo, "far": beyond > FAR * a})
