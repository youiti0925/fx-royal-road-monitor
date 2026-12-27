"""scene4 copy of scene3/code/scene.py: F1 (touch on the reaction frame) and V3 box. No trade outcomes anywhere."""
from core import *
import pickle, os

DEEP = 0.8            # V2/V3: give-back that makes a box
BOXK, BOXAVG = 1.5, 10   # V3: box height <= BOXK x mean of the last BOXAVG big legs (AI assumption)
TOLK = 0.5            # F1: touch width = TOLK x ATR14 of the REACTION frame (AI reading of the owner's answer)
ZLO, ZHI = 0.2, 1.0   # line must sit this far back inside the big push
NR, STAYR, RET, AGE, WARM = 16, 3, 96, 30, 60
COMBOS = [("D", "M15", "big"), ("H4", "M15", "big"), ("H1", "M5", "small"), ("M15", "M5", "small")]
SCRATCH = Path(os.environ.get("SCENE_TMP", "/tmp"))


def all_bars():
    m = own.load()
    m = m[m.t >= T0].reset_index(drop=True)
    out = {}
    for tf in ("D", "H4", "H1", "M15", "M5"):
        if tf == "M5":
            g = m.groupby(m.t.dt.floor("5min").values).agg(o=("BidOpen", "first"), h=("BidHigh", "max"), l=("BidLow", "min"), c=("BidClose", "last"))
            b = {k: g[k].values.astype(float) for k in "ohlc"}
            b["start"] = g.index.values.astype("datetime64[ns]"); b["end"] = b["start"] + np.timedelta64(5, "m")
            pc = np.r_[b["c"][0], b["c"][:-1]]
            tr = np.maximum(b["h"], pc) - np.minimum(b["l"], pc)
            a = pd.Series(tr).ewm(alpha=1 / 14, adjust=False).mean().values.copy(); a[:13] = np.nan; b["a"] = a
        else:
            b = own.bars(m, tf)
        start = pd.DatetimeIndex(b["start"])
        keep = np.asarray(pd.DatetimeIndex(b["end"]) <= T1)
        if tf in ("H4", "D"):
            ny = start.tz_localize("UTC").tz_convert("America/New_York")
            keep &= ~np.asarray((ny.dayofweek == 4) & (ny.hour >= 17))
        out[tf] = {k: v[keep] for k, v in b.items()}
    return out


def wave_states(b, variant):
    """per wave bar: dir (1/-1/0/9), push (S,E) in the dir, box. Only bars <= i are used."""
    h, l, c = b["h"], b["l"], b["c"]
    v1, _ = states(b)
    W = Waves(b); out, boxes, used, box, after = [], [], set(), None, None
    for i in range(len(c)):
        W.step(i); P = W.big
        d = v1[i]["dir"]
        if variant in ("V2", "V3"):
            if box:
                side = 1 if c[i] > box["top"] else -1 if c[i] < box["bot"] else 0
                if side:
                    box["end"], box["side"] = i, side
                    after = dict(side=side, bar=i, far=box["bot"] if side == 1 else box["top"])
                    box = None
            if after:
                new = sum(x[1] > after["bar"] for x in P)
                if new >= 2 or (c[i] - after["far"]) * after["side"] < 0: after = None
            cur = after["side"] if after else d          # only a give-back of a PUSH (leg in the current direction) counts
            if variant == "V2" and not box and len(P) >= 2 and (P[-2][1], P[-1][1]) not in used and i > P[-1][1] and cur == (1 if P[-1][0] == "H" else -1):
                p0, p1 = P[-2], P[-1]
                top, bot = max(p0[2], p1[2]), min(p0[2], p1[2])
                s = P[-1][0] == "H"
                back = (p1[2] - l[p1[1]+1:i+1].min()) if s else (h[p1[1]+1:i+1].max() - p1[2])
                cc = c[p1[1]+1:i+1]
                if top > bot and back / (top - bot) >= DEEP and cc.max() <= top and cc.min() >= bot:
                    used.add((p0[1], p1[1]))
                    left = p0[1]
                    if boxes: left = max(left, boxes[-1]["end"] or 0)
                    box = dict(left=left, start=i, end=None, top=top, bot=bot, side=0)
                    boxes.append(box); after = None
            if variant == "V3" and not box and len(P) >= 3 + 2 and (P[-3][1], P[-1][1]) not in used and i > P[-1][1]:
                p0, p1, p2 = P[-3], P[-2], P[-1]
                legA, legB = abs(p1[2] - p0[2]), abs(p2[2] - p1[2])
                back = (p2[2] - l[p2[1]+1:i+1].min()) if P[-1][0] == "H" else (h[p2[1]+1:i+1].max() - p2[2])
                pr = [x[2] for x in P[:-2]][-(BOXAVG + 1):]
                avg = float(np.mean(np.abs(np.diff(pr))))
                top, bot = max(p0[2], p1[2], p2[2]), min(p0[2], p1[2], p2[2])
                cc = c[p2[1]+1:i+1]
                if legA > 0 and legB > 0 and legB / legA >= DEEP and back / legB >= DEEP and top - bot <= BOXK * avg and cc.max() <= top and cc.min() >= bot:
                    used.add((p0[1], p2[1]))
                    left = p0[1]
                    if boxes: left = max(left, boxes[-1]["end"] or 0)
                    box = dict(left=left, start=i, end=None, top=top, bot=bot, side=0)
                    boxes.append(box); after = None
            if box:
                d = 0
            elif after:
                d = after["side"]
        S = E = np.nan
        if d in (1, -1) and len(P) >= 3:
            hi, lo = (h, l) if d == 1 else (l, h)
            ext = np.max if d == 1 else np.min
            if after:
                S, E = after["far"], ext(hi[after["bar"]:i+1])
            else:
                end_t = "H" if d == 1 else "L"
                if P[-1][0] == end_type_of(d):
                    S, E = P[-2][2], P[-1][2]
                    e2 = ext(hi[P[-1][1]:i+1])
                    if (e2 - E) * d > 0: E = e2
                else:
                    S, E = P[-1][2], ext(hi[P[-1][1]:i+1])
                    prev = P[-2][2]
                    if (E - prev) * d <= 0 and (E - S) * d < 3 * b["a"][i]:
                        S, E = P[-3][2], prev
        out.append(dict(dir=d, S=S, E=E, box=box is not None))
    return out, boxes


def end_type_of(d):
    return "H" if d == 1 else "L"


def slant_defs(b, W, t):
    """same choice as core.slanted, without history (history is computed only when price gets there)."""
    a0 = max(0, t - LOOK); h, l, a = b["h"], b["l"], b["a"][t]
    out = []
    allp = W.big + W.raw
    for typ, sg in (("L", 1), ("H", -1)):
        arr = l if typ == "L" else h
        s = a0 + int((np.argmin if typ == "L" else np.argmax)(arr[a0:t+1]))
        pts = sorted({(x[1], x[2]) for x in allp if x[0] == typ and x[1] > s and x[3] <= t})
        if len(pts) < 3: continue
        k_, v_ = np.array([p[0] for p in pts]), np.array([p[1] for p in pts])
        sl = (v_ - arr[s]) / np.maximum(k_ - s, 1)
        for n in np.argsort(-sl * sg):
            if sl[n] * sg <= 0: break
            if k_[n] - s < 20: continue
            near = np.abs(v_ - (arr[s] + sl[n] * (k_ - s))) <= MARGIN * a
            if near.sum() - 1 >= 2:
                out.append(dict(kind="slant", s=s, slope=float(sl[n]), v0=float(arr[s])))
                break
    return out


def price_at(q, j):
    return q["price"] if q["kind"] == "flat" else q["v0"] + q["slope"] * (j - q["s"])


def history(b, q, t, cache):
    key = (q["kind"], q.get("price"), q.get("s"), q.get("slope"), t)
    if key not in cache:
        a0 = max(0, t - LOOK) if q["kind"] == "flat" else q["s"]
        ev = events(b, lambda j: price_at(q, j), a0, t)
        cache[key] = dict(ev=ev, **summary(ev, t))
    return cache[key]


def detect(wb, rb, st, mode="new"):
    """walk the lower frame; returns list of scenes. wb wave bars, rb reaction bars."""
    o, h, l, c = (rb[k] for k in "ohlc")
    wi = np.searchsorted(wb["end"], rb["start"], side="right") - 1
    W = Waves(wb); done = -1
    cand, scenes, pend, blocked, cache = [], [], [], [], {}
    slants, npiv, flats, prices = [], None, [], np.array([])
    for r in range(1, len(c)):
        t = int(wi[r])
        if t < 0: continue
        if t > done:
            for i in range(done + 1, t + 1): W.step(i)
            done = t; cache = {}
            a0 = max(0, t - LOOK)
            prices = np.array(sorted({x[2] for x in W.big + W.raw if x[1] >= a0 and x[3] <= t}))
            sig = (len(W.raw), len(W.big), W.big[-1][1] if W.big else 0)
            if sig != npiv or (slants and min(s["s"] for s in slants) < a0):
                npiv = sig
                slants = slant_defs(wb, W, t) if t >= WARM and np.isfinite(wb["a"][t]) else []
        if t < WARM or not np.isfinite(wb["a"][t]): continue
        a = wb["a"][t]; m = MARGIN * a; s = st[t]; prev = c[r-1]
        tol = TOLK * rb["a"][r-1] if mode == "new" else m
        if not np.isfinite(tol): continue
        blocked = [x for x in blocked if abs(c[r] - x[0]) <= REARM * x[1] or x[2] == r]
        # ---- pending reactions
        keep = []
        for p in pend:
            L = price_at(p["q"], t); d = p["d"]; side = (c[r] - L) * d; body = (c[r] - o[r]) * d
            tm = p["tol"] if mode == "new" else m
            if p["phase"] == "wait":
                if side > tm and body > 0:
                    p["out"], p["entry"], p["edir"] = ("mirror" if p["mirror"] else "bounce"), r, d
                elif side < -tm:
                    if p["mirror"]: p["out"] = "mirror_failed"
                    else: p["phase"], p["k"] = "broke", r
                elif r - p["r"] >= NR: p["out"] = "none"
            elif p["phase"] == "broke":
                if side > tm: p["out"] = "closed_back"
                elif r - p["k"] >= STAYR: p["phase"], p["k"], p["away"] = "passed", r, False
            else:
                touch = (h[r] >= L - tm) if d == 1 else (l[r] <= L + tm)
                if side > tm: p["out"] = "pass_then_closed_back"
                elif not touch: p["away"] = True
                elif p["away"] and side < -tm and body < 0: p["out"], p["entry"], p["edir"] = "flip", r, -d
                if p["out"] is None and r - p["k"] >= RET: p["out"] = "passed"
            if p["out"] is None: keep.append(p)
            else: p["end"] = r
        pend = keep
        # ---- new scenes
        d = s["dir"]
        new = []
        if d in (1, -1) and np.isfinite(s["S"]) and (s["E"] - s["S"]) * d > 0:
            new.append((d, False))
        new += [(nd, True) for nd in (1, -1)]
        for nd, mirror in new:
            edge = l[r] if nd == 1 else h[r]
            near = prices[(np.abs(prices - edge) <= tol) | ((prices - l[r] >= -tol) & (prices - h[r] <= tol))] if len(prices) else prices
            cands = [dict(kind="flat", price=float(x)) for x in near] + slants
            best = None
            for q in cands:
                L = price_at(q, t)
                if not (l[r] <= L + tol and h[r] >= L - tol) or (prev - L) * nd <= tol: continue
                if any(abs(L - x[0]) <= 2 * m for x in blocked): continue
                if not mirror:
                    depth = (s["E"] - L) / (s["E"] - s["S"])
                    if not ZLO <= depth <= ZHI: continue
                hs = history(wb, q, t, cache)
                ev = [e for e in hs["ev"] if e[3] != "none"]
                if not ev: continue
                if mirror:
                    last = ev[-1]
                    if last[3] != "pass" or -last[2] != nd or t - last[1] > AGE or st[last[0]]["dir"] != -nd: continue
                if best is None or hs["strength"] > best[1]["strength"]: best = (q, hs, L)
            if best:
                q, hs, L = best
                blocked.append((L, a, r))
                p = dict(q=q, d=nd, mirror=mirror, r=r, t=t, tol=tol, phase="wait", out=None, entry=None, edir=0, L=L)
                side = (c[r] - L) * nd
                if side > tol and (c[r] - o[r]) * nd > 0:
                    p["out"], p["entry"], p["edir"], p["end"] = ("mirror" if mirror else "bounce"), r, nd, r
                elif side < -tol and mirror: p["out"] = "mirror_failed"
                elif side < -tol: p["phase"], p["k"] = "broke", r
                if p["out"] is None: pend.append(p)
                scenes.append(p)
    for p in scenes:
        if p["out"] is None: p["out"] = "unfinished"
    return scenes


def entries(scenes, wb, rb):
    """'enter here' points; same direction, same price zone, within NR bars = one."""
    out = []
    for p in sorted((p for p in scenes if p["entry"] is not None), key=lambda p: (p["entry"], not p["mirror"])):
        t = p["t"]
        t_e = int(np.searchsorted(wb["end"], rb["start"][p["entry"]], side="right") - 1)
        p["te"] = t_e
        k0 = p["r"]; L0 = price_at(p["q"], t)
        reach = rb["l"][k0:p["entry"]+1].min() if p["edir"] == 1 else rb["h"][k0:p["entry"]+1].max()
        p["short"] = float(max(0.0, (reach - L0) * p["edir"]))
        L = price_at(p["q"], t_e)
        if any(p["entry"] - q["entry"] <= NR and q["edir"] == p["edir"] and abs(price_at(q["q"], t_e) - L) <= 2 * MARGIN * wb["a"][t] for q in out[-6:]):
            continue
        out.append(p)
    return out


def yr(t):
    return 1 if pd.Timestamp(t) < pd.Timestamp("2023-02-01") else 2


WEEKS = {1: (pd.Timestamp("2023-02-01") - T0).days / 7, 2: 365 / 7}

