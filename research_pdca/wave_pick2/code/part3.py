"""python -B part3.py : axis_count's trade lists grouped by the fixed wave (../PREREG.md Part 3). EXPERIMENT."""
from wx import *
sys.path.insert(0, str(ROOT / "research_pdca/axis_count/code"))
import ax                                           # noqa: E402  (build() reproduces triple_dir; main guarded)

JST = pd.Timedelta("9h")
GROUPS = ("no wave", "against the wave", "with <0", "with 0-38.2", "with 38.2-50", "with 50-61.8", "with 61.8-78.6", "with >78.6")
ZONE = "with 50-61.8"
RULES3 = ("R2x", "R3x")


def group(h4, W, m, sig, side):
    """-> (group, pct, wave dict or None). At entry: direction/start at signal close T; end = extreme before the p2 bar."""
    T = m["end"][sig["i"]]
    k = int(np.searchsorted(h4["end"], T, side="right")) - 1
    w = W[k] if k >= 0 else None
    if w is None: return "no wave", np.nan, None
    wd, (q, S) = w["side"], w["s"]
    a = int(np.searchsorted(m["start"], h4["start"][q])); b = sig["i2"]
    if b <= a: return "no wave", np.nan, None
    v = m["h" if wd > 0 else "l"][a:b]
    x = int(np.argmax(v * wd)); E = float(v[x])
    size = (E - S) * wd
    if size <= 0: return "no wave", np.nan, None
    info = dict(side=wd, S=float(S), E=E, s_time=h4["start"][q], e_time=m["start"][a + x], size=size)
    if side != wd: return "against the wave", np.nan, info
    pct = float((E - sig["p2"]) * wd / size * 100)
    g = ("with <0" if pct < 0 else "with 0-38.2" if pct < 38.2 else "with 38.2-50" if pct < 50 - 1e-9 else
         "with 50-61.8" if pct <= 61.8 + 1e-9 else "with 61.8-78.6" if pct <= 78.6 else "with >78.6")
    return g, pct, info


def cell(P, nd):
    n = len(P)
    if not n: return "0 trades"
    w, l = P[P > 0], P[P <= 0]
    f = lambda x: f"{x.mean():+.1f}" if len(x) else "-"
    return (f"{n} trades, {len(w)} wins {len(l)} losses, win {100*len(w)/n:.1f}%, net {P.sum():+.0f} pips ({P.sum()*100:+,.0f} yen), "
            f"avg win {f(w)} / avg loss {f(l)}, {n/(nd/5):.2f}/week")


def shuffle_p(z, P, yr, draws=1000):
    rng = np.random.default_rng(123)
    ms = (yr == 1, yr == 2, yr > 0)
    stat = lambda z_, m: P[m & z_].mean() - P[m & ~z_].mean() if (m & z_).any() and (m & ~z_).any() else np.nan
    obs = [stat(z, m) for m in ms]; hit = np.zeros(3)
    idx = [np.flatnonzero(yr == y) for y in (1, 2)]
    for _ in range(draws):
        s = z.copy()
        for q in idx: s[q] = z[rng.permutation(q)]
        for k, m in enumerate(ms): hit[k] += stat(s, m) >= obs[k] - 1e-9
    return obs, [np.nan if np.isnan(o) else h / draws for o, h in zip(obs, hit)]


def main():
    B = bars(); W = compute(B)
    out, per = [], []
    for size in ax.SIZES:
        C, got, days = ax.build(size)
        nd = {1: days[0], 2: days[1], 0: sum(days)}
        m = C.m
        for r in RULES3:
            for e in ax.ENTRIES:
                g = [x for x in got if x["entry"] == e]
                P = np.array([x["u"]["pips"] for x in g], float); yr = np.array([x["year"] for x in g])
                G = []
                for x in g:
                    u = x["u"]; s = u["sig"]
                    name, pct, w = group(B["H4"], W[r], m, s, u["side"])
                    G.append(name)
                    per.append(dict(rule=r, size=size, entry=e, year=x["year"], entry_jst=str(pd.Timestamp(C.t[u["i"]]) + JST), i=u["i"], j=u["j"], side=u["side"],
                                    pips=round(float(u["pips"]), 3), group=name, pct=round(pct, 2), wave_side=w["side"] if w else 0, S=w["S"] if w else np.nan, E=w["E"] if w else np.nan))
                G = np.array(G)
                tag = f"{r} {size} {e}" + (" (E1 = AI assumption)" if e == "E1" else "")
                out.append(f"## {tag}: all {len(g)} trades, {int(yr.size)} | zone trades {int((G==ZONE).sum())}")
                for name in ("all",) + GROUPS:
                    mask = np.ones(len(g), bool) if name == "all" else G == name
                    for y in (1, 2, 0):
                        mm = mask & ((yr == y) if y else True)
                        out.append(f"{tag} | {name} | year {y or '1+2'}: {cell(P[mm], nd[y])}")
                verdict = True; lines = []
                for y in (1, 2):
                    z = P[(G == ZONE) & (yr == y)]
                    if not len(z): verdict = False; lines.append(f"year {y}: zone empty"); continue
                    cmp = []
                    for other in ("with 0-38.2", "with 38.2-50", "with 61.8-78.6", "against the wave"):
                        o = P[(G == other) & (yr == y)]
                        if len(o):
                            cmp.append(f"{other} {o.mean():+.2f}"); verdict &= bool(z.mean() > o.mean())
                    lines.append(f"year {y}: zone {z.mean():+.2f}/trade vs " + ", ".join(cmp))
                out.append(f"{tag} | zone better than each other band in both years: {'YES' if verdict else 'NO'} | " + " | ".join(lines))
                obs, p = shuffle_p(G == ZONE, P, yr)
                out.append(f"{tag} | zone minus rest, pips/trade (shuffle p): y1 {obs[0]:+.2f} ({p[0]:.3f}), y2 {obs[1]:+.2f} ({p[1]:.3f}), both {obs[2]:+.2f} ({p[2]:.3f})")
        print(size, "weekdays", days, flush=True)
    pd.DataFrame(per).to_csv(HERE / "tables/trades.csv", index=False)
    (HERE / "tables/report_lines.txt").write_text("\n".join(out) + "\n")


if __name__ == "__main__":
    main()
