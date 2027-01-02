"""EXPERIMENT (study gate not passed). Label triple_dir's no-filter shape trades with grounds A / C / direction. Rules: ../PREREG.md
python -B ax.py"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research_pdca/triple_dir/code"))
sys.path.insert(0, str(ROOT / "research_pdca/dir_label/code"))
from td import *            # noqa: E402,F403
import lab                  # noqa: E402
HERE = Path(__file__).resolve().parents[1]        # td exports its own HERE

FLIPN, ZONE, WIDE = 20, (50.0, 61.8), (38.2, 78.6)
SIZES = ("small", "big")


def h4_info(h4):
    """per H4 bar: L1 state, snapshot of the swing list known at its close."""
    lists = [[tuple(x) for x in P[-8:]] for P in reversal(h4, 2.0)]
    L1 = lab.labels(h4["c"], lab.swings(h4, "2ATR"))[0]["L1"]
    return L1, lists


def labels(h4, info, line, shape, s, side, T):
    L1, lists = info
    k = int(np.searchsorted(h4["end"], T, side="right")) - 1
    state = int(L1[k]) if k >= 0 else 0
    out = dict(l1=state, D=state == side, pct=np.nan, A=False, Aw=False, leg=None)
    P = lists[k] if k >= 0 else []
    end_type = "H" if side > 0 else "L"
    for q in range(len(P) - 1, 0, -1):
        if P[q][0] == end_type and h4["end"][P[q][1]] <= shape["start"][s["i2"]]:
            a, b = P[q - 1], P[q]                                  # leg start, leg end
            span = b[2] - a[2]
            if span * side > 0:
                pct = float((b[2] - s["p2"]) / span * 100)
                out.update(pct=pct, A=ZONE[0] - 1e-9 <= pct <= ZONE[1] + 1e-9, Aw=WIDE[0] - 1e-9 <= pct <= WIDE[1] + 1e-9,
                           leg=((int(a[1]), float(a[2])), (int(b[1]), float(b[2]))))
            break
    n = int(np.searchsorted(line["end"], shape["start"][s["i1"]], side="right"))
    c = line["c"][:n]
    lo, hi = s["lo"], s["hi"]
    other = np.flatnonzero(c < lo if side > 0 else c > hi)
    out.update(C=False, flip_r=None, flip_n=0)
    if len(other):
        r = int(other[-1])
        crossed = bool((c[r + 1:] > hi).any() if side > 0 else (c[r + 1:] < lo).any())
        j, cnt = r, 0
        while j >= 0 and (c[j] <= hi if side > 0 else c[j] >= lo):
            cnt += bool(c[j] < lo if side > 0 else c[j] > hi); j -= 1
        out.update(C=crossed and cnt >= FLIPN, flip_r=r, flip_n=int(cnt))
    out["n3"] = int(out["A"]) + int(out["C"]) + int(out["D"])
    out["nm"] = 1 + int(out["A"]) + int(out["C"])
    return out


def build(size):
    """-> Ctx, [dict(size, entry, year, u, lab)], days per year. Reproduces triple_dir first."""
    C = Ctx(size); W, t, m = C.W, C.t, C.m
    h4 = C.D.b["H4"]; info = h4_info(h4)
    old = pd.read_csv(ROOT / f"research_pdca/triple_dir/tables/trades_{size}.csv")
    got = []
    for e in ENTRIES:
        tr = [(y + 1, u) for y in (0, 1) for u in C.trades(e, "none", y)]
        o = old[(old.entry_type == e) & (old["row"] == "none")]
        assert len(tr) == len(o) and all(u["i"] == i and u["j"] == j for (_, u), i, j in zip(tr, o.i, o.j)) and np.allclose([u["pips"] for _, u in tr], o.pips, atol=2e-3), (size, e, len(tr), len(o))
        print(size, e, "reproduced:", len(tr), "trades", round(sum(u["pips"] for _, u in tr)), "pips", flush=True)
        if (size, e) == ("small", "E1"): assert len(tr) == 184 and round(sum(u["pips"] for _, u in tr)) == 34
        for y, u in tr:
            s = u["sig"]; T = m["end"][s["i"]]
            got.append(dict(size=size, entry=e, year=y, u=u, lab=labels(h4, info, W.B["H4"], m, s, u["side"], T)))
    first = W.B["H4"]["end"][14]
    ny = pd.DatetimeIndex(t).tz_localize("UTC").tz_convert("America/New_York").tz_localize(None) + pd.Timedelta("7h")
    days = []
    for lo, hi in C.E:
        d = pd.DatetimeIndex(np.unique(ny[max(lo, np.searchsorted(t, first)):hi].normalize()))
        days.append(int((d.dayofweek < 5).sum()))
    return C, got, days


def cell(P, nd):
    P = np.asarray(P, float); n = len(P)
    if not n: return "0 trades"
    w, l = P[P > 0], P[P <= 0]
    f = lambda x: f"{x.mean():+.1f}" if len(x) else "-"
    return (f"{n} trades, {len(w)} wins {len(l)} losses, win {100*len(w)/n:.1f}%, net {P.sum():+.0f} pips ({P.sum()*100:+,.0f} yen), "
            f"avg win {f(w)} / avg loss {f(l)}, {n/(nd/5):.2f}/week")


def slope(x, p):
    x = x - x.mean(); d = (x * x).sum()
    return float((x * p).sum() / d) if d else np.nan


def shuffle_test(cnt, P, yr, draws=1000):
    rng = np.random.default_rng(123)
    obs = [slope(cnt[m], P[m]) for m in (yr == 1, yr == 2, yr > 0)]
    hit = np.zeros(3)
    idx = [np.flatnonzero(yr == y) for y in (1, 2)]
    for _ in range(draws):
        z = cnt.copy()
        for q in idx: z[q] = cnt[rng.permutation(q)]
        for k, m in enumerate((yr == 1, yr == 2, yr > 0)):
            hit[k] += slope(z[m], P[m]) >= obs[k] - 1e-9
    return obs, hit / draws


def main():
    out, rows, per = [], [], []
    for size in SIZES:
        C, got, days = build(size); t = C.t
        nd = {1: days[0], 2: days[1], 0: sum(days)}
        for e in ENTRIES:
            g = [x for x in got if x["entry"] == e]
            P = np.array([x["u"]["pips"] for x in g]); yr = np.array([x["year"] for x in g])
            get = lambda k: np.array([x["lab"][k] for x in g])
            tag = f"{size} {e}" + (" (E1 = AI assumption)" if e == "E1" else "")

            def split(kind, name, mask):
                for y in (1, 2, 0):
                    m = mask & ((yr == y) if y else True)
                    out.append(f"{tag} | {name} | year {y or '1+2'}: {cell(P[m], nd[y])}")
                    q = P[m]
                    rows.append(dict(size=size, entry=e, split=kind, value=name, year=y or "1+2", trades=len(q), wins=int((q > 0).sum()), net_pips=round(float(q.sum()), 1)))

            out.append(f"## {tag}: all {len(g)} trades")
            split("all", "all", np.ones(len(g), bool))
            for k in range(4): split("n3", f"grounds(A,C,dir)={k}", get("n3") == k)
            for k in (1, 2, 3): split("materials", f"materials axes(B+A+C)={k}", get("nm") == k)
            for k, nm in (("A", "A fib 50-61.8"), ("Aw", "A-wide 38.2-78.6"), ("C", "C flip"), ("D", "with direction")):
                for v, w in ((True, "present"), (False, "absent")): split(k, f"{nm} {w}", get(k) == v)
            l1 = get("l1")
            out.append(f"{tag} | L1 state at entry: " + ", ".join(f"{n} {int((l1==v).sum())}" for n, v in (("up", 1), ("down", -1), ("BRK-up", 2), ("BRK-down", -2), ("none", 0))))
            out.append(f"{tag} | all of A, C, dir: {int((get('n3')==3).sum())}; all three materials axes (B, A, C): {int((get('nm')==3).sum())}")
            pct = get("pct").astype(float)
            bins = [("unknown", np.isnan(pct)), ("<0", pct < 0)] + [(f"{a}-{a+10}", (pct >= a) & (pct < a + 10)) for a in range(0, 100, 10)] + [(">=100", pct >= 100)]
            for nm, mk in bins:
                for y in (1, 2, 0):
                    q = P[mk & ((yr == y) if y else True)]
                    rows.append(dict(size=size, entry=e, split="pct", value=nm, year=y or "1+2", trades=len(q), wins=int((q > 0).sum()), net_pips=round(float(q.sum()), 1)))
            out.append(f"{tag} | retracement % bins (trades, wins, net pips; y1/y2): " + "; ".join(
                f"{nm}: {int(mk.sum())}t {int((P[mk]>0).sum())}W {P[mk].sum():+.0f} ({P[mk&(yr==1)].sum():+.0f}/{P[mk&(yr==2)].sum():+.0f})" for nm, mk in bins))
            for cname, key in (("n3", "n3"), ("materials", "nm")):
                obs, p = shuffle_test(get(key).astype(float), P, yr)
                yes = obs[0] > 0 and obs[1] > 0 and p[0] < .05 and p[1] < .05
                out.append(f"{tag} | trend {cname}: slope pips/trade per +1 ground: y1 {obs[0]:+.2f} (shuffle as strong {p[0]:.3f}), y2 {obs[1]:+.2f} ({p[1]:.3f}), both {obs[2]:+.2f} ({p[2]:.3f}) -> {'YES' if yes else 'NO'}")
        for x in got:
            u, L = x["u"], x["lab"]
            per.append(dict(size=size, entry=x["entry"], year=x["year"], entry_jst=str(pd.Timestamp(t[u["i"]]) + pd.Timedelta("9h")), side=u["side"], i=u["i"], j=u["j"], pips=round(float(u["pips"]), 3),
                            l1=L["l1"], D=int(L["D"]), pct=round(L["pct"], 2), A=int(L["A"]), A_wide=int(L["Aw"]), C=int(L["C"]), flip_bars=L["flip_n"], n3=L["n3"], materials_axes=L["nm"]))
        print(size, "weekdays", days, flush=True)
    pd.DataFrame(rows).to_csv(HERE / "tables/splits.csv", index=False)
    pd.DataFrame(per).to_csv(HERE / "tables/trades.csv", index=False)
    (HERE / "tables/report_lines.txt").write_text("\n".join(out) + "\n")


if __name__ == "__main__":
    main()
