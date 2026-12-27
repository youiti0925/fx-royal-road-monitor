"""python -B scene.py V1|V2|test|share : scene counts. No trade outcomes anywhere."""
from core import *
import pickle, os

DEEP = 0.8            # V2: give-back that makes a box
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
        if variant == "V2":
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
            if not box and len(P) >= 2 and (P[-2][1], P[-1][1]) not in used and i > P[-1][1] and cur == (1 if P[-1][0] == "H" else -1):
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


def detect(wb, rb, st, only=None):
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
        blocked = [x for x in blocked if abs(c[r] - x[0]) <= REARM * x[1] or x[2] == r]
        # ---- pending reactions
        keep = []
        for p in pend:
            L = price_at(p["q"], t); d = p["d"]; side = (c[r] - L) * d; body = (c[r] - o[r]) * d
            if p["phase"] == "wait":
                if side > m and body > 0:
                    p["out"], p["entry"], p["edir"] = ("mirror" if p["mirror"] else "bounce"), r, d
                elif side < -m:
                    if p["mirror"]: p["out"] = "mirror_failed"
                    else: p["phase"], p["k"] = "broke", r
                elif r - p["r"] >= NR: p["out"] = "none"
            elif p["phase"] == "broke":
                if side > m: p["out"] = "closed_back"
                elif r - p["k"] >= STAYR: p["phase"], p["k"], p["away"] = "passed", r, False
            else:
                touch = (h[r] >= L - m) if d == 1 else (l[r] <= L + m)
                if side > m: p["out"] = "pass_then_closed_back"
                elif not touch: p["away"] = True
                elif p["away"] and side < -m and body < 0: p["out"], p["entry"], p["edir"] = "flip", r, -d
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
            near = prices[(np.abs(prices - edge) <= m) | ((prices - l[r] >= -m) & (prices - h[r] <= m))] if len(prices) else prices
            cands = [dict(kind="flat", price=float(x)) for x in near] + slants
            best = None
            for q in cands:
                L = price_at(q, t)
                if not (l[r] <= L + m and h[r] >= L - m) or (prev - L) * nd <= m: continue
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
                p = dict(q=q, d=nd, mirror=mirror, r=r, t=t, phase="wait", out=None, entry=None, edir=0, L=L)
                side = (c[r] - L) * nd
                if side > m and (c[r] - o[r]) * nd > 0:
                    p["out"], p["entry"], p["edir"], p["end"] = ("mirror" if mirror else "bounce"), r, nd, r
                elif side < -m and mirror: p["out"] = "mirror_failed"
                elif side < -m: p["phase"], p["k"] = "broke", r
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

if __name__ == "__main__":
    B = all_bars(); mode = sys.argv[1]
    if mode == "share":
        rows = []
        for tf in ("D", "H4", "H1", "M15"):
            b = B[tf]
            y = np.array([yr(x) for x in b["start"]])
            for v in ("V1", "V2"):
                st, boxes = wave_states(b, v)
                d = np.array([s["dir"] for s in st])
                for year in (1, 2, "all"):
                    m = np.ones(len(d), bool) if year == "all" else y == year
                    rows.append(dict(tf=tf, variant=v, year=year, boxes=sum(year == "all" or yr(b["start"][x["start"]]) == year for x in boxes),
                                     **{n: round(float((d[m] == k).mean()) * 100, 1) for k, n in ((1, "up_pct"), (-1, "down_pct"), (0, "range_pct"), (9, "unknown_pct"))}))
        g = pd.DataFrame(rows); g.to_csv(HERE / "tables/state_share.csv", index=False); print(g.to_string(index=False))
    elif mode == "test":
        for wtf, rtf in (("H4", "M15"), ("H1", "M5")):
            wb, rb = B[wtf], B[rtf]
            st, _ = wave_states(wb, "V2"); full = detect(wb, rb, st)
            for frac in (.4, .75):
                n = int(len(rb["c"]) * frac); cut = rb["end"][n-1]
                wc = {k: v[wb["end"] <= cut] for k, v in wb.items()}; rc = {k: v[:n] for k, v in rb.items()}
                st2, _ = wave_states(wc, "V2")
                bad_s = sum(repr((x["dir"], x["S"], x["E"])) != repr((y["dir"], y["S"], y["E"])) for x, y in zip(st, st2))
                a = [(p["r"], p["d"], p["mirror"], p["out"], p["entry"]) for p in full if p.get("end", 10**9) < n]
                z = [(p["r"], p["d"], p["mirror"], p["out"], p["entry"]) for p in detect(wc, rc, st2) if p.get("end", 10**9) < n]
                print(wtf, frac, "state differences:", bad_s, "scene differences:", len(set(a) ^ set(z)), "of", len(a))
    else:
        rows, keep = [], {}
        for wtf, rtf, size in COMBOS:
            wb, rb = B[wtf], B[rtf]
            st, boxes = wave_states(wb, mode)
            sc = detect(wb, rb, st); en = entries(sc, wb, rb)
            keep[wtf] = en
            for year in (1, 2):
                S = [p for p in sc if yr(rb["start"][p["r"]]) == year]
                E = [p for p in en if yr(rb["start"][p["entry"]]) == year]
                pull = [p for p in S if not p["mirror"]]
                row = dict(variant=mode, size=size, wave=wtf, reaction=rtf, year=year, weeks=round(WEEKS[year], 1),
                           pullback_scenes=len(pull), slanted_scenes=sum(p["q"]["kind"] == "slant" for p in pull),
                           **{k: sum(p["out"] == k for p in pull) for k in ("bounce", "passed", "flip", "closed_back", "pass_then_closed_back", "none", "unfinished")},
                           mirror_seen=sum(p["mirror"] for p in S), mirror_turned=sum(p["out"] == "mirror" for p in S),
                           enter_points=len(E), enter_up=sum(p["edir"] == 1 for p in E))
                row["enter_not_reaching_line"] = sum(p["short"] > 0 for p in E)
                row["scenes_per_week"] = round(len(S) / WEEKS[year], 2)
                row["enter_per_week"] = round(len(E) / WEEKS[year], 2)
                rows.append(row)
            print(mode, wtf, rows[-2]["enter_per_week"], rows[-1]["enter_per_week"], flush=True)
        # big / small totals: the two frames of one size merged, same moment and direction counted once
        for size in ("big", "small"):
            pool = []
            for wtf, rtf, z in COMBOS:
                if z != size: continue
                rb = B[rtf]
                pool += [(rb["start"][p["entry"]], p["edir"], rb["c"][p["entry"]], wtf) for p in keep[wtf]]
            pool.sort()
            win = np.timedelta64(4 if size == "big" else 1, "h"); one = []
            for x in pool:
                if not any(x[0] - y[0] <= win and x[1] == y[1] and abs(x[2] - y[2]) <= .2 and x[3] != y[3] for y in one[-20:]):
                    one.append(x)
            for year in (1, 2):
                n = sum(yr(x[0]) == year for x in one)
                rows.append(dict(variant=mode, size=size, wave="merged", year=year, weeks=round(WEEKS[year], 1),
                                 enter_points=n, enter_per_week=round(n / WEEKS[year], 2)))
        pd.DataFrame(rows).to_csv(HERE / f"tables/scene_counts_{mode}.csv", index=False)
        pickle.dump(keep, open(SCRATCH / f"entries_{mode}.pkl", "wb"))
