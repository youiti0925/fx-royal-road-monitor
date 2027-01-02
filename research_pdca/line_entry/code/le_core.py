"""Orders (L1 / L2 / L0) and the fill / exit engine of line_entry (../PREREG.md). 実験."""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE / "code"), str(ROOT / "research_pdca/signal_rebuild/code"), str(ROOT / "scripts")]
import conditions_gate                                    # noqa: E402
BANNER = conditions_gate.require(HERE)                    # first: nothing without the item count
import signals as S                                       # noqa: E402  (signal_rebuild, read only)
import outcomes as O                                      # noqa: E402  (signal_rebuild, read only: Market)
from signals import np, pd, gen, broad                    # noqa: E402
import find                                               # noqa: E402  (zone_scenes, read only)

TAB = HERE / "tables"
HEAD = f"# {BANNER}\n# 実験(王道の検証ではない)。study_gate 不合格のまま。観測専用 / READY通知不可 / 売買未使用。開発の2年(何度も使った数字)。\n"
FLOOR, COST, SEED, NS, DAYS = .004, .5, 20261229, (6, 12, 24), 3
HOLE = O.HOLE
EX = ("R1", "R2", "MM", "PE")


def save(df, name):
    with open(TAB / name, "w", encoding="utf-8") as f:
        f.write(HEAD); df.to_csv(f, index=False)


def data(cut=None):
    m1 = gen.load_m1(); assert m1.t.max() < pd.Timestamp("2024-02-01")
    if cut is not None: m1 = m1[m1.t <= cut].reset_index(drop=True)
    return m1


def flip_edge(X, size, sg, nd, lo_end, neck):
    """K36 flips of broad_scenes (same filters) whose broken edge lies in (pattern end, neck]; -> the one reached first, or None."""
    c_ = broad.SIZES[size]; dtf = c_["dtf"]; x = X[dtf]; A = X["atr"][dtf][nd - 1]
    a = int(np.searchsorted(x.end.values, np.datetime64(x.end.iloc[nd - 1] - pd.Timedelta(c_["far"])), "right"))
    w = x.iloc[a:nd].reset_index(drop=True); cl = w.c.values; width = .25 * A
    lo, hi = min(lo_end, neck), max(lo_end, neck)
    out = []
    for q in find.bands(w, width, "H" if sg > 0 else "L", lo=lo - width, hi=hi + width):
        if q["n"] < 2: continue
        second = q["bars"][1]; edge, other = (q["hi"], q["lo"]) if sg > 0 else (q["lo"], q["hi"])
        br = np.flatnonzero(sg * (cl[second + 3:] - edge) >= .3 * A)
        if not len(br): continue
        br = second + 3 + int(br[0])
        if (sg * (cl[br:] - other) < -.3 * A).any(): continue
        if sg * (edge - lo_end) > 0 and sg * (neck - edge) >= -1e-9: out.append(float(edge))
    return (max(out) if sg > 0 else min(out)) if out else None


def orders(X, size, only_plain=None):
    """-> (list of pattern orders, episodes, S2-bar by (plain, j))."""
    ttf = S.SIG[size]; x = X[ttf]; A = X["atr"][ttf]; ep = S.episodes(X, size)
    out, seen = [], set()
    for b in sorted(S.patterns(X, size, ep), key=lambda b: b["j"]):
        key = (b["plain"], b["j"])
        if key in seen: continue
        seen.add(key)
        j, i, sg = b["j"], b["i"], b["sg"]; pts = {n: (k, v) for n, k, v in b["pts"]}
        low = pts["head"][1] if b["kind"] == "ihs" else b["end"]
        Ei = int(ep["Ei"][j]); PE = float((x.h if sg > 0 else x.l).iat[Ei])
        s2, _, _ = S.retests(X, size, ep, b)
        nd = int(ep["nd"][j])
        out.append(dict(size=size, plain=bool(b["plain"]), kind=b["kind"], sg=sg, ep=b["ep"], i=i, j=j, pts=b["pts"], neck=float(b["neck"]),
                        end=float(b["end"]), low=float(low), height=float(sg * (b["neck"] - low)), atr=float(A[j]),
                        stop=float(b["end"] - sg * .5 * A[j]), MM=float(2 * b["neck"] - low), PE=PE, Ei=Ei, nd=nd,
                        placed=x.end.iat[j], s2=s2, flip=flip_edge(X, size, sg, nd, float(b["end"]), float(b["neck"]))))
    return out, ep


def fill(M, X, size, ep, r, level, N):
    """first minute index after placement and before the close of bar i+N (and before a side change) where the entry side reaches level."""
    x = X[S.SIG[size]]; sg = r["sg"]; stop_bar = min(r["i"] + N, len(x) - 1)
    for k in range(r["j"] + 1, stop_bar + 1):
        if ep["side"][k] != sg: stop_bar = k; break
    t_end = x.end.values[stop_bar] if r["i"] + N < len(x) or stop_bar < len(x) - 1 else M.t[-1] + np.timedelta64(1, "m")
    a = int(np.searchsorted(M.t, np.datetime64(r["placed"]), "left"))
    if a >= M.n: return None
    name = "al" if sg > 0 else "bh"; lvl = np.array([level + sg * 1e-9])
    k = int(M.first(name, np.array([a]), lvl)[0])
    return k if k < M.n and M.t[k] < t_end else None


def run(M, i0, sg, entry, stop, targets, resting):
    """arrays. i0 = entry minute. resting: targets count from the next minute. targets: {name: price}.
    -> dict name -> net pips (nan = left out), 'exit_<name>' = 'stop'/'target'/'time'."""
    n = M.n; buy = sg > 0; e = entry * sg; st = stop * sg; i1 = M.i1[i0]; last = i1 - 1
    bad = (e - st <= 1e-9) | ((M.t[i0] < HOLE[1]) & (M.dl[i0] > HOLE[0]))
    a = np.where(buy, M.first("bl", i0, st + 1e-9), M.first("ah", i0, -st - 1e-9)); a = np.where(a < i1, a, n)
    ia = np.minimum(a, n - 1)
    stop_fill = np.minimum(st, np.where(buy, M.bid["Open"][ia], M.ask["Open"][ia]) * sg)
    close = np.where(buy, M.bid["Close"][last], M.ask["Close"][last]) * sg
    start = np.minimum(i0 + 1, n - 1) if resting else i0
    out = dict(bad=bad)
    for name, price in targets.items():
        g = price * sg; ok = np.isfinite(g) & (g > e + 1e-9); g = np.where(ok, g, np.nan)
        b = np.where(buy, M.first("bh", start, g - 1e-9), M.first("al", start, -g + 1e-9)); b = np.where((b < i1) & ok, b, n)
        px = np.where((a < n) & (a <= b), stop_fill, np.where(b < n, g, close))
        out[name] = np.where(bad | ~ok, np.nan, 100 * (px - e) - COST)
    return out


def build(M, X, size, ep, rows):
    """every entry of every variant -> list of dict(variant, order, i0, entry, stop) plus counts."""
    E, drop = [], {}

    def add(variant, r, k, price, resting, **kw):
        E.append(dict(variant=variant, r=r, i0=k, entry=price, resting=resting, **kw))
    for r in rows:
        brk = "plain" if r["plain"] else "K28"; sg = r["sg"]
        for tag, level in (("L1", r["neck"]), ("L2", r["flip"])):
            for N in NS:
                v = f"{tag}|{brk}|N{N}"; d = drop.setdefault(v, dict(patterns=0, no_level=0, too_far=0, not_filled=0, filled=0))
                d["patterns"] += 1
                if level is None: d["no_level"] += 1; continue
                if sg * (level - r["stop"]) > 3 * r["height"] + 1e-9: d["too_far"] += 1; continue
                k = fill(M, X, size, ep, r, level, N)
                if k is None: d["not_filled"] += 1; continue
                d["filled"] += 1; add(v, r, k, level, True)
        for tag, bar in (("S1", r["j"]), ("S2", r["s2"])):
            if bar is None: continue
            T = np.datetime64(X[S.SIG[size]].end.iat[bar])
            k = int(np.searchsorted(M.t, T, "left"))
            if k >= M.n: continue
            price = float(M.ask["Open"][k] if sg > 0 else M.bid["Open"][k])
            add(f"L0-{tag}|{brk}", r, k, price, False, bar=bar)
    return E, drop
