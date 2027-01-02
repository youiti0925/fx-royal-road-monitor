"""EXPERIMENT (実験; no study_gate.py). Version 2 of the generator, ../PREREG_v2.md (zone / leg / data from td.py).
python -B td2.py  -> must-pass check only (no totals)."""
from td import *


def chain2(H1, lows3, i, top):
    """pullback low (lowest H1 low since the top, known at i) + later 3xATR swing lows."""
    first = top + 1 + int(np.argmin(H1["l"][top + 1:i + 1]))
    floor = H1["l"][first]
    return [first] + [b for b, c in lows3 if b > first and c <= i and H1["l"][b] >= floor - 0.5 * H1["a"][b]]


def generate2(S, legs, body=1.0, F=None):
    sig, log = [], []
    F = {} if F is None else F
    def add(k): F[k] = F.get(k, 0) + 1
    F["daily legs (both sides)"] = len(legs)
    z3 = {s: [(b, c) for k, b, c in zigzag(S[s]["b"]["H1"], 3.0) if k == -1] for s in (1, -1)}
    for g in legs:
        s = g["s"]
        H1 = S[s]["b"]["H1"]; o, h, l, c, a = (H1[k] for k in "ohlca")
        N = len(c)
        if g["from"] >= g["end"] or g["zone"] is None or g["zone"] >= g["end"]: continue
        broken, two, pat = set(), set(), set()
        add("legs active and zone reached")
        for i in range(max(g["zone"], g["from"]), g["end"]):
            run = chain2(H1, z3[s], i, g["topbar"])
            if len(run) < 2: continue
            nb = run[0] + int(np.argmax(h[run[0]:run[-1] + 1])); neck = h[nb]
            height = neck - l[run].min()
            if nb not in two: two.add(nb); add("necklines with 2+ lows")
            if height < 3.0 * a[i]: continue
            if nb not in pat: pat.add(nb); add("patterns (height >= 3 ATR)")
            if nb in broken or not c[i] > neck + 0.3 * a[i]: continue
            add("neckline breaks")
            broken.add(nb)
            base = dict(leg=g["id"], s=s, neck=neck, nb=nb, lows=list(run), brk=i, A=a[i], zone=g["zone"], L=g["L"], H=g["H"],
                        iL=g["iL"], iH=g["iH"], T1m=neck + height)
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


def resolve2(sigs, M):
    out = []
    for x in sigs:
        e = M.entry(x["T"], x["s"])
        if e is None: continue
        i, px, when = e
        T2 = x["H"]; T1 = min(x["T1m"], T2)
        ok = T2 > px and px > x["stop"]
        out.append(dict(x, m5=i, entry=px, when=when, T1=T1, T2=T2, valid=ok, rr=(T1 - px) / (px - x["stop"]) if ok else np.nan))
    return out


def mustpass():
    m, m5 = load()
    B, S = prepare(m5)
    sigs, log = generate2(S, legs_of(S))
    sigs = resolve2(sigs, Market(m, m5))
    NOW = pd.Timestamp("2022-05-31 00:00")          # 09:00 JST
    H1 = S[1]["b"]["H1"]
    hit = [x for x in sigs if x["v"] == "E-retest" and x["s"] == 1 and abs(x["T"] - NOW) <= pd.Timedelta("1h")]
    found = [x for x in hit if abs(x["stop"] - 127.35) <= .10 and abs(x["T2"] - 131.35) <= .10]
    good = [x for x in found if x["valid"] and x["rr"] >= 2]
    for x in hit:
        print("signal entry time", jst(x["T"]), "entry", round(x["entry"], 3), "stop", round(x["stop"], 3), "T1", round(x["T1"], 3), "T2", round(x["T2"], 3),
              "risk pips", round((x["entry"] - x["stop"]) * 100, 1), "T1 pips", round((x["T1"] - x["entry"]) * 100, 1), "RR", round(x["rr"], 2))
        j = x["i"]
        print("  lows", [(jst(H1["start"][q])[5:16], round(float(H1["l"][q]), 3)) for q in x["lows"]], "neck", round(float(x["neck"]), 3),
              "break bar", jst(H1["start"][x["brk"]])[5:16], "touch", jst(H1["start"][x["touch"]])[5:16], "A", round(float(x["A"]), 3),
              "confirm bar", jst(H1["start"][j])[5:16], "body", round(float(H1["c"][j] - H1["o"][j]), 3))
    for j in range(len(H1["c"])):
        t = pd.Timestamp(H1["start"][j]) + JST
        if t == pd.Timestamp("2022-05-31 08:00"): print("08:00 bar body", round(float(H1["c"][j] - H1["o"][j]), 4))
    print("MUST-PASS v2:", "OK" if good else "FAIL", "| signal found with stop/T2:", bool(found), "| kept by K56:", bool(good))


if __name__ == "__main__":
    mustpass()
