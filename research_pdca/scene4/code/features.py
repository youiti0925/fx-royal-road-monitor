"""What is known at an entry point: class (F2), K50 answers, three grounds, K56, higher-frame wall (F5), timing (F6).
Only bars closed by the entry bar are used. No trade outcomes anywhere."""
import sys, pickle
from scene import *
sys.path.insert(0, str(HERE / "code/dw"))
import data as DW, scan as SC, filters as FL
import msa

B = all_bars()
_m1 = own.load(); _m1 = _m1[_m1.t >= T0].reset_index(drop=True)
assert _m1.t.max() < T1
_m1 = _m1.rename(columns=dict(BidOpen="o", BidHigh="h", BidLow="l", BidClose="c", AskClose="ac"))[["t", "o", "h", "l", "c", "ac"]]
MK = DW.Market(m1=_m1)
RT = dict(D="M15", H4="M15", H1="M5", M15="M5")
HIGHER = dict(D=("D",), H4=("D",), H1=("D", "H4"), M15=("D", "H4"))
ST = {tf: wave_states(B[tf], "V2") for tf in ("D", "H4", "H1", "M15")}
SIG = {tf: msa.all_signals(B[tf]) for tf in ("M15", "M5")}
_SH, _W = {}, {}


class NoNews:
    def near(self, *a): return False
    def untimed_day(self, *a): return False


def shapes(wtf, rtf, d):
    if (wtf, rtf, d) not in _SH:
        _SH[wtf, rtf, d] = SC.Shapes(MK, wtf, rtf, d, dict(SC.P), NoNews())
    return _SH[wtf, rtf, d]


def closed_index(tf, when):
    return int(np.searchsorted(B[tf]["end"], when, side="right") - 1)


def waves_at(tf, t):
    W, done = _W.get(tf, (None, -1))
    if W is None or t < done: W, done = Waves(B[tf]), -1
    for i in range(done + 1, t + 1): W.step(i)
    _W[tf] = (W, max(t, done))
    return W


def turns(b):
    """K13/K14: per bar (turn, bar of the turn). -1 = a close went under the last higher low and no new up structure since."""
    c = b["c"]; W = Waves(b); key = {1: None, -1: None}; used = set(); turn, tb, out = 0, -1, []
    for i in range(len(c)):
        W.step(i)
        H = [x for x in W.big if x[0] == "H"][-2:]; L = [x for x in W.big if x[0] == "L"][-2:]
        if len(H) == 2 and len(L) == 2:
            if H[1][2] > H[0][2] and L[1][2] > L[0][2]:
                if L[1][1] not in used: key[-1] = (L[1][1], L[1][2])       # last higher low
                if turn == -1 and L[1][1] > tb: turn = 0
            elif H[1][2] < H[0][2] and L[1][2] < L[0][2]:
                if H[1][1] not in used: key[1] = (H[1][1], H[1][2])        # last lower high
                if turn == 1 and H[1][1] > tb: turn = 0
        for s in (-1, 1):
            if key[s] and (c[i] - key[s][1]) * s > 0:
                turn, tb = s, i; used.add(key[s][0]); key[s] = None
        out.append((turn, tb))
    return out


TURN = {tf: turns(B[tf]) for tf in ("D", "H4", "H1", "M15")}


def pattern(wtf, rtf, d, e, push_end):
    """reversal / continuation shape whose neckline was broken by a body close shortly before bar e (copied from scene3)."""
    sh = shapes(wtf, rtf, d); L = sh.L; rb = B[rtf]
    j = int(np.searchsorted(L.t, rb["start"][e]))
    a0 = max(0, j - 1500)
    if np.isfinite(push_end):
        hit = np.flatnonzero((L.h[a0:j] >= d * push_end - 1e-9))
        top = a0 + int(hit[-1]) if len(hit) else a0 + int(np.argmax(L.h[a0:j]))
    else:
        top = max(0, j - 200) + int(np.argmax(L.h[max(0, j - 200):j]))
    if j - top < 8: return None
    low = top + 1 + int(np.argmin(L.l[top + 1:j + 1]))
    for t in range(j - 1, max(low + 1, j - NR) - 1, -1):
        if not sh.cont(t): continue
        for f in (sh.inverse_hs, sh.double_bottoms, sh.continuation):
            h = f(t, top, low)
            if h: return dict(h, t=t, shift=e - j)
    return None


def candle_name(wtf, rtf, d, e):
    L = shapes(wtf, rtf, d).L
    j = int(np.searchsorted(L.t, B[rtf]["start"][e]))
    n = FL.candle(L, j)
    if d == -1: n = {"大陽線": "大陰線"}.get(n, n)
    return n


def klass(dD, dH4, d, broken_retest, turn, turn_bar, touch_bar):
    if dD == d and dH4 == d: return "a"
    if dD == 0 and dH4 == d: return "b"
    if broken_retest and turn == d and 0 <= touch_bar - turn_bar <= AGE: return "c"   # turn fresh: same 30 wave bars as S12
    return "x"


def dirs_at(wtf, when):
    return {tf: ST[tf][0][closed_index(tf, when)]["dir"] for tf in ("D", "H4", wtf)}


def feat(wtf, p):
    wb, rtf = B[wtf], RT[wtf]; rb = B[rtf]
    e = p["entry"]; d = p["edir"]; t = closed_index(wtf, rb["start"][e])
    a = wb["a"][t]; m = MARGIN * a; s = ST[wtf][0][t]
    q = p["q"]; L = price_at(q, t); entry = rb["c"][e]
    x = dict(wtf=wtf, rtf=rtf, e=e, t=t, d=d, q=q, L=L, m=m, a=a, s=s, entry=entry, tol=p["tol"], mirror=p["mirror"], out=p["out"], touch=p["r"], short=p["short"],
             time=rb["start"][e], price_end=rb["end"][e])
    x["dirs"] = dirs_at(wtf, rb["start"][e])
    broken = p["mirror"] or p["out"] == "flip"
    turn, tb = TURN[wtf][p["t"]]
    x["turn"], x["turn_age"], x["broken"] = turn, p["t"] - tb, broken
    x["cls"] = klass(x["dirs"]["D"], x["dirs"]["H4"], d, broken, turn, tb, p["t"])
    x["hist"] = history(wb, q, t, {})
    push = s["dir"] in (1, -1) and np.isfinite(s["S"]) and (s["E"] - s["S"]) * s["dir"] > 0
    x["fib"] = {f: s["E"] - f * (s["E"] - s["S"]) for f in (.382, .5, .618)} if push and d == s["dir"] else None
    x["pat"] = pattern(wtf, rtf, d, e, s["E"] if push and s["dir"] == d else np.nan)
    x["candle"] = candle_name(wtf, rtf, d, e)
    # three grounds (triple)
    zone = bool(x["fib"]) and min(x["fib"][.5], x["fib"][.618]) - m <= L <= max(x["fib"][.5], x["fib"][.618]) + m
    x["g3"] = dict(fib=zone, pat=x["pat"] is not None, flip=bool(broken or x["hist"]["flip"] >= 1))
    x["n3"] = sum(x["g3"].values())
    # chart places: stop and target
    stop = L - d * m
    ext = s["E"] if push and s["dir"] == d else (rb["h"][max(0, e - 200):e].max() if d == 1 else rb["l"][max(0, e - 200):e].min())
    tg = ext if (ext - entry) * d > 0 else None
    x["stop"], x["target"] = stop, tg
    x["rr"] = abs(tg - entry) / abs(entry - stop) if tg is not None and abs(entry - stop) > 0 else np.nan
    stop_r = L - d * TOLK * rb["a"][e-1]       # side reading only: stop measured on the reaction frame
    x["rr_react"] = abs(tg - entry) / abs(entry - stop_r) if tg is not None else np.nan
    # higher-frame swing level directly ahead (K10: within ATR x 3; wave-frame ATR as in scene3)
    di = closed_index("D", rb["start"][e]); Wd = waves_at("D", di)
    major = [(abs(v[2] - entry), v[2], "D") for v in Wd.big if v[3] <= di and (v[2] - entry) * d > 0]   # K10: MAJOR daily level
    x["wall"] = min(major) if major else None
    x["wall_near"] = bool(major) and x["wall"][0] <= 3 * a
    walls = []                                   # side reading: any swing of any higher frame (scene3 used every daily swing)
    for tf in HIGHER[wtf]:
        i = closed_index(tf, rb["start"][e]); W = waves_at(tf, i)
        walls += [(abs(v[2] - entry), v[2], tf) for v in W.big + W.raw if v[3] <= i and (v[2] - entry) * d > 0]
    x["wall_any_near"] = bool(walls) and min(walls)[0] <= 3 * a
    ma = pd.Series(wb["c"][max(0, t - 40):t+1]).rolling(20).mean().values
    x["k50"] = [s["dir"] == d,
                x["hist"]["bounce"] + x["hist"]["flip"] >= 1,
                x["cls"] in ("a", "b"),
                bool(np.isfinite(ma[-6]) and (ma[-1] - ma[-6]) * d > 0),
                bool(x["candle"]),
                (entry - stop) * d > 0]
    x["k50_ok"] = all(v for n, v in enumerate(x["k50"]) if n != 3)      # question 4 (indicator) is recorded only
    for k in "ABC":
        sig = SIG[rtf][k, d]
        hit = sig[(sig >= p["r"]) & (sig <= p["r"] + NR)]
        x["msa_" + k] = int(hit[0]) if len(hit) else None
    return x
