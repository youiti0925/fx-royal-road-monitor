"""Chance level of the 'holds' rule (label permutation within pair x period) and the combined rules."""
from judge import *
og = T[T.rule == "original"].reset_index(drop=True)
fzkeys = set(zip(T[T.rule == "frozen"].pair, T[T.rule == "frozen"].signal_close))
og["fz"] = [(p, s) in fzkeys for p, s in zip(og.pair, og.signal_close)]
rng = np.random.default_rng(5)
cells = {(p, per): np.where((og.pair == p) & (og.period == per))[0] for p in PAIRS for per in ("TRAIN", "TEST")}

def hold_arr(w, R, fz, use_fz, valid):
    """w bool array (with), valid bool array (rows that count)"""
    ok = valid & (fz if use_fz else True)
    def diff(idx):
        a = ok[idx]; ww = w[idx] & a; rr = a & ~w[idx]
        if ww.sum() == 0 or rr.sum() == 0: return np.nan
        return R[idx][ww].mean() - R[idx][rr].mean()
    tr = [diff(cells[(p, "TRAIN")]) for p in PAIRS]
    te = [diff(cells[(p, "TEST")]) for p in PAIRS]
    allte = np.concatenate([cells[(p, "TEST")] for p in PAIRS])
    pooled = diff(allte)
    return np.nansum(np.array(tr) > 0) >= 4 and pooled > 0 and np.nansum(np.array(te) > 0) >= 3

R = og.R.values; fz = og.fz.values
tests = [(c, a) for c, a, _ in G if c != "G8_event"]
obs = {(c, uf): hold_arr((og[c] == a).values, R, fz, uf, np.ones(len(og), bool)) for c, a in tests for uf in (False, True)}
print("tests", len(obs), "observed passes", sum(obs.values()), [k for k, v in obs.items() if v])
NP = 2000
cnt = np.zeros(NP); per_test = np.zeros(len(obs))
for b in range(NP):
    perm = np.arange(len(og))
    for idx in cells.values():
        perm[idx] = rng.permutation(idx)
    k = 0
    for j, ((c, a), uf) in enumerate(((t, uf) for t in tests for uf in (False, True))):
        h = hold_arr((og[c] == a).values[perm], R, fz, uf, np.ones(len(og), bool))
        k += h; per_test[j] += h
    cnt[b] = k
print("null: mean passes per run of %d tests = %.2f; per-test pass prob = %.3f; P(>=3 passes) = %.2f; P(>=1) = %.2f; dist" % (len(obs), cnt.mean(), per_test.mean() / NP, (cnt >= 3).mean(), (cnt >= 1).mean()), np.bincount(cnt.astype(int)) / NP)

print("\n===== combined rules")
RULES = {"original + G3 broke watched level": T[(T.rule == "original") & (T.G3_broke == "yes")],
         "original, G3 = no (removed part)": T[(T.rule == "original") & (T.G3_broke == "no")],
         "frozen + G2 vs SMA75 with": T[(T.rule == "frozen") & (T.G2_sma75 == "with")],
         "frozen + G2 composite with (both holding grounds)": T[(T.rule == "frozen") & (T.G2 == "with")],
         "frozen, G2 composite not with (removed part)": T[(T.rule == "frozen") & (T.G2 != "with")],
         "[info, not allowed] frozen + G3 broke": T[(T.rule == "frozen") & (T.G3_broke == "yes")],
         "[info, not allowed] frozen + G2 composite + G3 broke": T[(T.rule == "frozen") & (T.G2 == "with") & (T.G3_broke == "yes")],
         "[info, not allowed] original + G3 broke + G2 composite": T[(T.rule == "original") & (T.G2 == "with") & (T.G3_broke == "yes")]}
for name, t in RULES.items():
    print("\n##", name)
    for per in PER:
        x = t[t.period == per]
        s = st(x, per)
        print(per, fmt(s), dd(x, per), "| per pair R(n):", " ".join(f"{p[:3]}{p[3:]} {x[x.pair == p].R.mean():+.3f}({(x.pair == p).sum()})" for p in PAIRS),
              "pairs>0:", sum(x[x.pair == p].R.mean() > 0 for p in PAIRS))
    x = t; allm = pd.period_range("2022-01", "2026-12", freq="M")
    eq = np.r_[0, x.sort_values(["exit_time", "entry_time"]).R.cumsum().values]
    print("ALL n", len(x), f"win {100 * x.win.mean():.1f} R {x.R.mean():+.3f} tot {x.R.sum():+.1f} maxDD {(np.maximum.accumulate(eq) - eq).max():.1f}")
# paired improvement of combined vs base (month bootstrap)
print("\n===== combined minus base rule (mean R), month bootstrap")
for name, base, sub in (("orig+G3", T[T.rule == "original"], RULES["original + G3 broke watched level"]),
                        ("frozen+SMA75", T[T.rule == "frozen"], RULES["frozen + G2 vs SMA75 with"]),
                        ("frozen+G2comp", T[T.rule == "frozen"], RULES["frozen + G2 composite with (both holding grounds)"])):
    for per in PER:
        d = d2(sub[sub.period == per], base[base.period == per], per)
        k = sum(sub[(sub.period == per) & (sub.pair == p)].R.mean() > base[(base.period == per) & (base.pair == p)].R.mean() for p in PAIRS)
        print(name, per, f"{d[0]:+.3f}[{d[1]:+.3f},{d[2]:+.3f}] pairs improved {k}/5")
# year split for the combined rules
for name in list(RULES)[:4]:
    t = RULES[name]
    print(name, " ".join(f"{y}: {g.R.mean():+.3f}({len(g)})" for y, g in t.groupby(t.entry_time.dt.year)))
