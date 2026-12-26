"""Auditor PART 2: pullback entry (P) re-implemented from the written rules, own M1 simulator.
`p2.py PAIR lib|own [cut]`  lib = repo zigzag pivots, own = auditor zigzag."""
import sys
from alib import *

G80 = pd.Timedelta(hours=80)


class TFs:
    def __init__(self, b, seg_bounds, pip, variant, k, lvl, need):
        self.b = b
        self.h, self.l, self.c, self.o = (b[x].values.astype(float) for x in "hlco")
        n = len(b)
        self.seg = np.searchsorted(seg_bounds, b.t_open.values.astype("datetime64[ns]"), "right")
        self.atr, self.sma, self.state, self.start = np.full(n, np.nan), np.full(n, np.nan), np.zeros(n, int), np.zeros(n, int)
        self.piv = []
        for s in np.unique(self.seg):
            ix = np.flatnonzero(self.seg == s); a, e = ix[0], ix[-1] + 1
            sub = b.iloc[a:e].reset_index(drop=True)
            if variant == "lib":
                pv, atr = lib_pivots(sub, pip, lvl)
            else:
                atr = wilder(self.h[a:e], self.l[a:e], self.c[a:e])
                pv = zigzag(self.h[a:e], self.l[a:e], atr, k)
            self.atr[a:e] = atr
            self.start[a:e] = a
            self.sma[a:e] = pd.Series(self.c[a:e]).rolling(20).mean().values
            if need:
                self.state[a:e] = dow(self.c[a:e], pv, need)[0]
            self.piv += [(a + i, p, kd, a + cf, int(s)) for i, p, kd, cf in pv]
        self.conf = np.array([x[3] for x in self.piv], dtype=int)

    def known(self, i):
        return self.piv[:int(np.searchsorted(self.conf, i, "right"))]


def h1_swings(q):
    out, h, l = [], q.h, q.l
    for i in range(5, len(h) - 5):
        a = q.atr[i]
        if np.isnan(a) or q.seg[i - 5] != q.seg[i + 5]:
            continue
        j = max(int(q.start[i]), i - 12)
        if h[i] >= h[i - 5:i + 6].max() and h[i] > h[i - 5:i].max() and h[i] - max(l[j:i + 1].min(), l[i:i + 6].min()) >= a:
            out.append((i, h[i], "H", i + 5, int(q.seg[i])))
        if l[i] <= l[i - 5:i + 6].min() and l[i] < l[i - 5:i].min() and min(h[j:i + 1].max(), h[i:i + 6].max()) - l[i] >= a:
            out.append((i, l[i], "L", i + 5, int(q.seg[i])))
    return out


def gen_P(pair, variant, cut=None):
    pip = xlib.pip_of(pair)
    m1 = load(pair, cut)
    b1, b4, bd = bars(m1, "1h"), bars(m1, "4h"), bars(m1, "D")
    gap = np.flatnonzero((b1.t_open.values[1:] - b1.t_close.values[:-1]) > G80)
    bounds = b1.t_open.values[gap + 1].astype("datetime64[ns]")
    q1 = TFs(b1, bounds, pip, variant, 3.0, 1, 0)
    q4 = TFs(b4, bounds - np.timedelta64(4, "h"), pip, variant, 3.0, 1, 3)
    qd = TFs(bd, bounds - np.timedelta64(30, "h"), pip, variant, 1.5, 0, 2)
    tc1 = b1.t_close.values
    i4 = asof(b4.t_close, tc1); idd = asof(bd.t_close, tc1)
    mid = np.array([(q4.h[max(q4.start[i], i - 149):i + 1].max() + q4.l[max(q4.start[i], i - 149):i + 1].min()) / 2 for i in range(len(b4))])
    sw = h1_swings(q1)
    swc = np.array([x[3] for x in sw])
    tcl = pd.DatetimeIndex(tc1)
    friday = (tcl.weekday == 4) & (tcl.hour >= 12)
    k0_of = np.searchsorted(b1.t_open.values, b4.t_open.values)
    sigs, used, gate = [], set(), np.zeros(len(b1), int)
    for t in range(12, len(b1)):
        a4, ad = i4[t], idd[t]
        if a4 < 0 or ad < 0 or q4.seg[a4] != q1.seg[t]:
            continue
        g = q4.state[a4]
        if g == 0 or qd.state[ad] != g or np.sign(q1.c[t] - mid[a4]) != g:
            continue
        gate[t] = g
        d, a = g, q1.atr[t]
        if np.isnan(a):
            continue
        H = q1.h if d > 0 else -q1.l
        L = q1.l if d > 0 else -q1.h
        C = d * q1.c
        if not C[t] > H[t - 1]:
            continue
        kn = [x for x in q4.known(a4)[-12:] if x[4] == q4.seg[a4]]
        kn.sort(key=lambda x: (x[0], x[2]))
        lows = [x for x in kn if x[2] == ("L" if d > 0 else "H")]
        highs = [x for x in kn if x[2] == ("H" if d > 0 else "L")]
        if not lows or len(highs) < 2:
            continue
        hl, sh = lows[-1], highs[-1]
        broke = (d * q4.c[sh[0] + 1:a4 + 1] > d * sh[1]).any()
        ph = sh if broke else highs[-2]
        k0 = int(k0_of[hl[0]])
        if t - k0 < 10:
            continue
        top = k0 + int(np.argmax(H[k0:t + 1]))
        if top >= t - 5 or (d, top) in used or C[t] >= H[top]:
            continue
        jl = top + 1 + int(np.argmin(L[top + 1:t + 1]))
        low = L[jl]
        hlm, phm, sma = d * hl[1], d * ph[1], d * q4.sma[a4]
        depth, height = H[top] - low, H[top] - hlm
        if not (low > hlm and (low <= phm or low <= sma) and (depth >= 0.38 * height or depth >= q4.atr[a4])):
            continue
        # filtered H1 higher low confirmed by t, located after the pullback bottom
        k = int(np.searchsorted(swc, t, "right")) - 1
        s = None
        while k >= 0 and sw[k][0] > jl and sw[k][4] == q1.seg[t]:
            if sw[k][2] == ("L" if d > 0 else "H"):
                s = sw[k]; break
            k -= 1
        if s is None or not d * s[1] > low:
            continue
        stop = min(low - 0.3 * a, C[t] - max(a, 15 * pip))
        risk = C[t] - stop
        kind = "H" if d > 0 else "L"
        walls = [d * x[1] for x in q4.known(a4) if x[2] == kind and x[0] >= a4 - 600 and d * x[1] > C[t]]
        walls += [d * x[1] for x in qd.known(ad) if x[2] == kind and x[0] >= ad - 250 and d * x[1] > C[t]]
        if H[top] > C[t]:
            walls.append(H[top])
        target = min(walls) - 0.1 * a if walls else C[t] + 2 * risk
        room = (target - C[t]) / risk
        ext = d * (q1.c[t] - q4.sma[a4]) > 2 * q4.atr[a4]
        if friday[t] or ext or room < 1.5:
            continue
        used.add((d, top))
        sigs.append({"signal_close": pd.Timestamp(tc1[t]), "side": int(d), "stop": float(d * stop), "tph": float(d * target),
                     "depth_frac": float(depth / height), "risk_pips_sig": float(risk / pip), "room": float(room)})
    return m1, sigs, pd.Series(gate, index=tcl), pd.Series(q4.state, index=b4.t_close), pd.Series(qd.state, index=bd.t_close)


def simulate(m1, sigs, pip, cost=0.3):
    ts = m1.index.values
    day = data.trading_day(m1.index)
    wk = (day - pd.to_timedelta(day.weekday, unit="D")).values
    rows = []
    for s in sigs:
        i = int(np.searchsorted(ts, np.datetime64(s["signal_close"], "ns")))
        if i >= len(ts) or ts[i] - np.datetime64(s["signal_close"], "ns") > np.timedelta64(60, "m"):
            continue
        o, c = data.week_bounds(day[i])
        if not (o + pd.Timedelta(hours=2) <= pd.Timestamp(ts[i]) < c - pd.Timedelta(hours=2)):
            continue
        side = s["side"]
        entry = m1.ao.values[i] if side > 0 else m1.bo.values[i]
        risk = side * (entry - s["stop"])
        if risk <= 0:
            continue
        for tg in ("1R", "WALL"):
            target = entry + side * risk if tg == "1R" else s["tph"]
            if tg == "WALL" and side * (target - entry) < 1.3 * risk - 1e-9:
                continue
            dead = ts[i] + np.timedelta64(48, "h")
            j, px, why = i, None, None
            while True:
                if j >= len(ts) or wk[j] != wk[i]:
                    j -= 1; px = (m1.bc.values[j] if side > 0 else m1.ac.values[j]); why = "week_end"; break
                if ts[j] >= dead:
                    px = m1.bo.values[j] if side > 0 else m1.ao.values[j]; why = "time"; break
                lo, hi, op = (m1.bl.values[j], m1.bh.values[j], m1.bo.values[j]) if side > 0 else (m1.al.values[j], m1.ah.values[j], m1.ao.values[j])
                if side > 0 and lo <= s["stop"]:
                    px, why = min(s["stop"], op), "stop"; break
                if side < 0 and hi >= s["stop"]:
                    px, why = max(s["stop"], op), "stop"; break
                if (side > 0 and hi >= target) or (side < 0 and lo <= target):
                    px, why = target, "target"; break
                j += 1
            gross = side * (px - entry) / pip
            rows.append({"signal_close": s["signal_close"], "tg": tg, "side": side, "entry_time": pd.Timestamp(ts[i]), "entry": entry,
                         "stop": s["stop"], "target": target, "exit_time": pd.Timestamp(ts[j]), "exit_reason": why,
                         "risk_pips": risk / pip, "pips": gross - cost, "R": (gross - cost) / (risk / pip)})
    return pd.DataFrame(rows)


if __name__ == "__main__":
    pair, variant = sys.argv[1], sys.argv[2]
    pip = xlib.pip_of(pair)
    m1, sigs, gate, s4, sd = gen_P(pair, variant)
    tr = simulate(m1, sigs, pip)
    tr.to_csv(HERE / f"p2_{pair}_{variant}.csv", index=False)
    pd.set_option("display.width", 250)
    print(pair, variant, "signals", len(sigs), "gate share up/down/none %.3f %.3f %.3f" % ((gate == 1).mean(), (gate == -1).mean(), (gate == 0).mean()))
    print(tr[["signal_close", "tg", "side", "entry", "stop", "target", "exit_time", "exit_reason", "risk_pips", "R"]].to_string())
    if variant == "lib":
        B = pd.read_csv(ROOT / "research_pdca/trendfirst/out/v2/p2_trades.csv.gz", parse_dates=["signal_close", "entry_time", "exit_time"])
        B = B[(B.pair == pair) & (B.type == "P")]
        m = B.merge(tr, on=["signal_close", "tg", "side"], how="outer", suffixes=("_B", "_A"), indicator=True)
        print("merge", m._merge.value_counts().to_dict())
        both = m[m._merge == "both"]
        print("max |dR| %.5f max |dstop| %.6f max |dtarget| %.6f exit reason equal %s exit time equal %s" % (
            (both.R_B - both.R_A).abs().max(), (both.stop_B - both.stop_A).abs().max(), (both.target_B - both.target_A).abs().max(),
            (both.exit_reason_B == both.exit_reason_A).all(), (both.exit_time_B == both.exit_time_A).all()))
    # prefix test of own signals / gate
    for cut in ("2023-05-17 12:00", "2025-03-12 12:00"):
        cut = pd.Timestamp(cut)
        _, s2, g2, s42, sd2 = gen_P(pair, variant, cut)
        upto = cut - pd.Timedelta(days=1)
        key = lambda xs: {(x["signal_close"], x["side"], round(x["stop"], 6), round(x["tph"], 6)) for x in xs if x["signal_close"] < upto}
        print(" prefix", cut, "signals", len(key(sigs)), len(key(s2)), "diff", len(key(sigs) ^ key(s2)),
              "gate diff", int((gate[:upto].values != g2[:upto].values).sum()), "H4 state diff", int((s4[:upto].values != s42[:upto].values).sum()),
              "D1", int((sd[:upto].values != sd2[:upto].values).sum()))
