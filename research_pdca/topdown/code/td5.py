"""EXPERIMENT (実験; no study_gate.py). Version 5 generator, ../PREREG_v5.md. python -B td5.py -> must-pass only."""
from td2 import *


def generate5(S, legs, body=1.0, F=None):
    sig, log = [], []
    F = {} if F is None else F
    seen_keys = set()

    def add(k, key=None):
        if key is not None:
            if (k, key) in seen_keys: return
            seen_keys.add((k, key))
        F[k] = F.get(k, 0) + 1
    F["daily legs (both sides)"] = len(legs)
    z3 = {s: [(b, c) for k, b, c in zigzag(S[s]["b"]["H1"], 3.0) if k == -1] for s in (1, -1)}
    for g in legs:
        s, n_ = g["s"], g["id"]
        H1, D = S[s]["b"]["H1"], S[s]["b"]["D"]
        o, h, l, c, a = (H1[k] for k in "ohlca")
        dix = np.searchsorted(D["start"], H1["start"], side="right") - 1
        N = len(c)
        if g["from"] >= g["end"] or g["zone"] is None or g["zone"] >= g["end"]: continue
        add("legs active and zone reached")
        broken = set()
        for i in range(max(g["zone"], g["from"]), g["end"]):
            first = g["topbar"] + 1 + int(np.argmin(l[g["topbar"] + 1:i + 1]))
            d0, d1 = dix[first], dix[i]
            crash = False
            for d in range(g["iH"] + 1, d0 + 1):
                if d < d1: rng = D["h"][d] - D["l"][d]
                else:
                    m_ = slice(int(np.searchsorted(dix, d)), i + 1); rng = h[m_].max() - l[m_].min()
                if rng >= 2.5 * D["a"][d - 1]: crash = True; break
            if crash: add("legs stopped by the crash rule", n_); continue
            band = l[first] + 0.5 * D["a"][d0 - 1]
            run = [first] + [b for b, cf in z3[s] if b > first and cf <= i and l[b] <= band and l[b] >= l[first] - 0.5 * a[b]]
            if len(run) < 2: continue
            nb = run[0] + int(np.argmax(h[run[0]:run[-1] + 1])); neck = h[nb]
            height = neck - l[run].min()
            add("necklines with 2+ lows in the band", (n_, nb))
            if len(run) > 4: add("necklines skipped: 5+ lows (range)", (n_, nb)); continue
            if height < 3.0 * a[i]: continue
            add("patterns (2-4 lows, height >= 3 ATR)", (n_, nb))
            if nb in broken or not c[i] > neck + 0.3 * a[i]: continue
            if d1 - d0 > 10: add("breaks too late (> 10 days)", (n_, nb)); continue
            broken.add(nb)
            add("neckline breaks in time")
            base = dict(leg=n_, s=s, neck=neck, nb=nb, lows=list(run), brk=i, A=a[i], zone=g["zone"], L=g["L"], H=g["H"],
                        iL=g["iL"], iH=g["iH"], T1m=neck + height, days=int(d1 - d0))
            log.append(base)
            if i + 1 < min(g["end"], N) and c[i + 1] > c[i]:
                add("E-break signals (next bar continued)")
                sig.append(dict(base, v="E-break", i=i + 1, stop=l[run[-1]] - 0.5 * a[i], touch=None))
            touch = None
            for j in range(i + 1, min(i + 25, g["end"], N)):
                if c[j] < neck - 1.0 * a[i]: add("retest voided"); break
                if touch is None and l[j] <= neck + 0.3 * a[i]: touch = j; add("retest touched")
                if touch is not None and c[j] - o[j] >= body * a[i] and c[j] > neck:
                    add("E-retest signals (confirm candle)")
                    sig.append(dict(base, v="E-retest", i=j, stop=l[i + 1:j + 1].min() - 0.5 * a[i], touch=touch))
                    break
    H1 = S[1]["b"]["H1"]
    out, taken = [], set()
    for x in sorted(sig, key=lambda x: (x["i"], x["brk"])):
        key = (x["v"], x["s"], x["i"])
        if key in taken: continue
        taken.add(key); x["T"] = pd.Timestamp(H1["end"][x["i"]]); out.append(x)
    return out, log


def mustpass():
    m, m5 = load(); B, S = prepare(m5)
    sigs = resolve2(generate5(S, legs_of(S), body=0.5)[0], Market(m, m5))
    H1 = S[1]["b"]["H1"]
    ok = False
    for x in sigs:
        if x["v"] == "E-retest" and x["s"] == 1 and pd.Timestamp("2022-05-30 15:00") <= x["T"] <= pd.Timestamp("2022-05-31 01:00"):
            lows = [round(float(H1["l"][q]), 3) for q in x["lows"]]
            good = (len(lows) == 3 and np.allclose(lows, [126.36, 126.55, 126.68], atol=.02) and abs(x["neck"] - 127.58) <= .02 and abs(x["stop"] - 127.34) <= .02
                    and abs(x["T1"] - 128.80) <= .02 and abs(x["T2"] - 131.35) <= .02 and x["valid"] and x["rr"] >= 2)
            ok = ok or good
            print("H entry", jst(x["T"]), round(x["entry"], 3), "lows", lows, "neck", x["neck"], "stop", round(x["stop"], 3), "T1", round(x["T1"], 3), "T2", x["T2"], "RR", round(x["rr"], 2), "days", x["days"])
    print("MUST-PASS v5 (relaxed):", "OK" if ok else "FAIL")


if __name__ == "__main__":
    mustpass()
