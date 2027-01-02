"""the two deck claims measured directly (PREREG.md). No bias filter, no costs."""
from lib import *


def race(D, s, i, up, dn):
    """from 1m index i on the bid chart (buy form): True = up first, False = down first (same minute = down), None = neither."""
    h, l = (D.X[1]["h"], D.X[1]["l"]) if s > 0 else (-D.X[1]["l"], -D.X[1]["h"])
    a, step = i, 512
    while a < D.N:
        b = min(D.N, a + step); m = (h[a:b] >= up) | (l[a:b] <= dn)
        j = int(m.argmax())
        if m[j]: return not l[a + j] <= dn
        a, step = b, step * 4


def zone_hold(D):
    out = []
    for htf, ltf in PAIRS:
        for s in (1, -1):
            H, L = D.bars(s, htf), D.bars(s, ltf)
            for z in D.zones(s, htf):
                start = int(np.searchsorted(L["end"], H["end"][z["known"]], side="right"))
                above = np.flatnonzero(L["l"][start:] > z["hi"])
                if not len(above): continue
                a0 = start + int(above[0]); back = np.flatnonzero(L["l"][a0:] <= z["hi"])
                if not len(back): continue
                u = a0 + int(back[0])
                if not START <= L["end"][u] < END: continue
                i = int(np.searchsorted(D.t, L["start"][u]))
                l = D.X[1]["l"] if s > 0 else -D.X[1]["h"]
                i += int(np.argmax(l[i:i + 20] <= z["hi"]))        # the touching minute
                r = race(D, s, i, z["hi"] + (z["hi"] - z["lo"]), z["lo"])
                if r is None: continue
                out.append(dict(frame=htf, kind=z["kind"], year=1 if L["end"][u] < SPLIT else 2, held=r))
    d = pd.DataFrame(out)
    g = d.groupby(["frame", "kind", "year"]).held.agg(n="size", held="sum").reset_index()
    g["held_pct"] = (100 * g.held / g.n).round(1)
    g.to_csv(HERE / "tables/zone_hold.csv", index=False); print(g.to_string(index=False))


def classify(b, born, lev, P):
    """(event, bar): grab / break / touch — the same rules as lines_and_grabs."""
    l, c, atr = b["l"], b["c"], b["atr"]; end = min(len(c), born + 1 + P["line_life"])
    br = np.flatnonzero(l[born + 1:end] < lev); brk = born + 1 + int(br[0]) if len(br) else None
    stop = brk if brk is not None else end
    near = l[born + 1:stop] <= lev + P["tol"] * atr[born + 1:stop]
    away = np.r_[False, np.logical_or.accumulate(~near)[:-1]] if len(near) else near
    hit = np.flatnonzero(near & away & (c[born + 1:stop] > lev))
    out = []
    if len(hit): out.append(("touch", born + 1 + int(hit[0])))
    if brk is not None:
        back = np.flatnonzero(c[brk:brk + P["reclaim"]] > lev)
        out.append(("grab", brk + int(back[0])) if len(back) else ("break", min(len(c) - 1, brk + P["reclaim"] - 1)))
    return out


def grab_claim(D):
    rng = np.random.default_rng(104); out = []; P = D.P
    for tf in ("M5", "M15", "H1"):
        for s in (1, -1):
            b = D.bars(s, tf); n = len(b["c"]); c, atr = b["c"], b["atr"]
            first = int(np.searchsorted(b["end"], START))
            real = [(x["born"], x["lev"]) for x in D.lines(s, tf)]
            fake = []
            for born, lev in real:
                off = (c[born] - lev) / atr[born]
                for q in rng.integers(first, n - 1, size=20 if tf == "H1" else 5):
                    fake.append((int(q), c[q] - off * atr[q]))
            for src, lines in (("real line", real), ("random line", fake)):
                for born, lev in lines:
                    for ev, i in classify(b, born, lev, P):
                        if not START <= b["end"][i] < END: continue
                        k = int(np.searchsorted(D.t, b["end"][i]))
                        if k >= D.N: continue
                        for mult in (2, 4):
                            r = race(D, s, k, c[i] + mult * atr[i], c[i] - mult * atr[i])
                            if r is not None:
                                out.append(dict(frame=tf, line=src, event=ev, D_atr=mult, year=1 if b["end"][i] < SPLIT else 2, away=r))
    d = pd.DataFrame(out)
    g = d.groupby(["frame", "D_atr", "event", "line", "year"]).away.agg(n="size", away="sum").reset_index()
    g["away_pct"] = (100 * g.away / g.n).round(1)
    g.to_csv(HERE / "tables/grab_claim.csv", index=False); print(g.to_string(index=False))


if __name__ == "__main__":
    D = Data(); zone_hold(D); grab_claim(D)
