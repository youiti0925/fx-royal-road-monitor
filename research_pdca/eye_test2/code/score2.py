"""EXPERIMENT (実験; no study_gate). Score take/pass labels (../PREREG.md).
python -B score2.py LABELS.csv [--key KEY.csv] [--out DIR]     columns: id,decision,stop,target,grounds,reason"""
import argparse, sys
from pathlib import Path
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "research_pdca/eye_test/code"))
sys.path.insert(0, str(ROOT / "scripts"))
import conditions_gate
BANNER = conditions_gate.require(ROOT / "research_pdca/eye_test2")   # stops unless every required item is answered
import numpy as np, pandas as pd
from common import load, SEED, PIP                   # eye_test: data 2022-02-11..2024-01-31 only
from score import m5_bars, walk, stats               # eye_test: M5 first touch (10 trading days, both = stop, +0.5 pip)

KEY = "/tmp/claude-0/s/297670254253/scratchpad/eye_test2_key.csv"
DRAWS = 10000


def bars():
    m = load()
    for k in ("Open", "High", "Low", "Close"):       # spread floor 0.4 pip, as in the mechanical result
        m["Ask" + k] = np.maximum(m["Ask" + k], m["Bid" + k] + 0.004)
    return m5_bars(m)


def read(ans, key):
    """-> key rows with decision/stop/target/grounds/reason, list of (id, problem)."""
    K = key.set_index("id"); bad, rows, seen = [], {}, set()
    for r in ans.to_dict("records"):
        pid = str(r["id"]).strip().removesuffix(".png")
        dec = str(r["decision"]).strip().lower()
        if pid not in K.index: bad.append((pid, "unknown id")); continue
        if pid in seen: bad.append((pid, "duplicate row (first kept)")); continue
        seen.add(pid)
        if dec not in ("take", "pass"): bad.append((pid, f"decision '{dec}' (left out)")); continue
        g = pd.to_numeric(r.get("grounds"), errors="coerce")
        if not (np.isfinite(g) and g in (0, 1, 2, 3)):
            if dec == "take": bad.append((pid, "grounds not 0-3"))
            g = np.nan
        rows[pid] = dict(decision=dec, stop=pd.to_numeric(r.get("stop"), errors="coerce"), target=pd.to_numeric(r.get("target"), errors="coerce"),
                         grounds=g, reason=r.get("reason", ""))
    bad += [(p, "no answer row (left out)") for p in K.index if p not in seen]
    d = K.join(pd.DataFrame.from_dict(rows, orient="index"), how="inner").rename_axis("id").reset_index()
    return d, bad


def own_levels(d, B):
    """taken rows: the reader's stop/target turned into real distances from the fill, then walked."""
    d = d.copy(); bad = []
    for c in ("own_pips", "d_stop", "d_tp"): d[c] = np.nan
    d["own_how"] = ""
    for k, r in d.iterrows():
        side = 1 if r.real_side == "buy" else -1
        i = int(np.searchsorted(B["t"], np.datetime64(pd.Timestamp(r.time_utc), "ns")))
        entry = B["ao"][i] if side > 0 else B["bo"][i]
        assert abs(entry - r.mech_entry) < 1e-6, (r.id, entry, r.mech_entry)
        d.loc[k, "i"] = i
        if r.decision != "take": continue
        if not (np.isfinite(r.stop) and np.isfinite(r.target)): bad.append((r.id, "missing level (no own-level trade)")); continue
        cs = -side if r.mirrored else side           # side on the picture
        if not (cs * (100 - r.stop) > 0 and cs * (r.target - 100) > 0): bad.append((r.id, "stop or target on the wrong side of 100 (no own-level trade)")); continue
        real = lambda u: ((200 - u) if r.mirrored else u) * float(r.price_per_unit)
        rs, rt = real(r.stop), real(r.target)
        mark = B["bo"][i] if side > 0 else B["ao"][i]
        if not (side * (mark - rs) > 0 and side * (rt - mark) > 0): bad.append((r.id, "level already passed at the entry bar (no own-level trade)")); continue
        ds, dt = side * (entry - rs), side * (rt - entry)
        pips, how, _ = walk(B, i, side, ds, dt)
        d.loc[k, ["own_pips", "d_stop", "d_tp"]] = pips, ds, dt
        d.loc[k, "own_how"] = how
    return d, bad


def row(label, pips, year=None):
    out = [dict(group=label, **stats(pips))]
    if year is not None:
        out += [dict(group=f"{label}, year {y}", **stats(pips[year == y])) for y in (1, 2)]
    return out


def shuffle_p(take, pips):
    """one-sided: mean(taken) - mean(passed) under random labels with the same number taken."""
    n, N = int(take.sum()), len(pips)
    if not 0 < n < N: return np.nan, np.nan
    obs = pips[take].mean() - pips[~take].mean()
    rng = np.random.default_rng(SEED); tot = pips.sum()
    s = np.array([pips[rng.permutation(N)[:n]].sum() for _ in range(DRAWS)])
    sim = s / n - (tot - s) / (N - n)
    return float(obs), (1 + int((sim >= obs - 1e-9).sum())) / (DRAWS + 1)


def random_take(d, pool, B):
    """n candidates at random (no repeats) from all candidates; the reader's n (stop, target) pairs, in M5 ATR multiples,
    dealt to them at random; each candidate keeps its own side, entry and ATR."""
    t = d[d.own_pips.notna()]; n = len(t); N = len(pool)
    pairs = np.c_[t.d_stop / t.atr_m5, t.d_tp / t.atr_m5]
    idx = np.searchsorted(B["t"], pd.to_datetime(pool.time_utc).values.astype("datetime64[ns]"))
    M = np.empty((N, n))
    for c, (i, sd, a) in enumerate(zip(idx, pool.real_side, pool.atr_m5)):
        for q in range(n):
            M[c, q] = walk(B, int(i), 1 if sd == "buy" else -1, pairs[q, 0] * a, pairs[q, 1] * a)[0]
    rng = np.random.default_rng(SEED)
    sim = np.array([M[rng.permutation(N)[:n], rng.permutation(n)] for _ in range(DRAWS)])
    net, win = sim.sum(1), 100 * (sim > 0).mean(1)
    anet, awin = t.own_pips.sum(), 100 * (t.own_pips > 0).mean()
    p = lambda x, a: round((1 + int((x >= a - 1e-9).sum())) / (DRAWS + 1), 4)
    return dict(draws=DRAWS, n=n, actual_net=round(float(anet), 1), rand_net_mean=round(float(net.mean()), 1), rand_net_p95=round(float(np.percentile(net, 95)), 1),
                p_net=p(net, anet), actual_win_pct=round(float(awin), 1), rand_win_mean=round(float(win.mean()), 1), rand_win_p95=round(float(np.percentile(win, 95)), 1), p_win=p(win, awin))


def score(ans, key, out, name):
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    d, bad = read(ans, key)
    B = bars()
    d, bad2 = own_levels(d, B); bad += bad2
    pd.DataFrame(bad, columns=["id", "why"]).to_csv(out / f"{name}_invalid.csv", index=False)
    d.drop(columns="i").to_csv(out / f"{name}_rows.csv", index=False)
    take = (d.decision == "take").values
    print(f"labels used {len(d)} | take {int(take.sum())} | pass {int((~take).sum())} | problems {len(bad)} (see {name}_invalid.csv)")
    yr, mp = d.year.values, d.mech_pips.values.astype(float)

    print("\n(a) same mechanical exit RC+N, each candidate alone")
    a = row("taken", mp[take], yr[take]) + row("passed", mp[~take], yr[~take]) + row("all", mp, yr)
    obs, p = shuffle_p(take, mp)
    A = pd.DataFrame(a); A.to_csv(out / f"{name}_a.csv", index=False); print(A.to_string(index=False))
    print(f"mean(taken) - mean(passed) = {obs:+.2f} pips; label-shuffle p (taken better) = {p:.4f} ({DRAWS} shuffles)")

    print("\n(b) taken, reader's own stop and target")
    t = d[d.own_pips.notna()]
    b = pd.DataFrame(row("own levels", t.own_pips.values, t.year.values)); b.to_csv(out / f"{name}_b.csv", index=False)
    extra = dict(a_mean_diff=round(obs, 3), a_p=round(p, 4))
    if len(t):
        win, loss = (t.d_tp / PIP - .5).mean(), (t.d_stop / PIP + .5).mean()
        be = 100 * loss / (loss + win)
        print(b.to_string(index=False))
        print(f"average if target hit {win:+.1f} pips / if stopped {-loss:+.1f} pips -> break-even win rate {be:.1f}% | outcomes {t.own_how.value_counts().to_dict()}")
        rnd = random_take(d, key, B)
        print("vs random take, same stop/target distances in ATR:", rnd)
        extra.update(break_even_win_pct=round(float(be), 1), **rnd)
    pd.DataFrame([extra]).to_csv(out / f"{name}_tests.csv", index=False)

    print("\n(c) by grounds count")
    c = []
    for g in (0, 1, 2, 3):
        for dec in ("take", "pass"):
            x = d[(d.grounds == g) & (d.decision == dec)]
            c.append(dict(grounds=g, decision=dec, exit="RC+N", **stats(x.mech_pips.values)))
            if dec == "take": c.append(dict(grounds=g, decision=dec, exit="own", **stats(x.own_pips.dropna().values)))
    C = pd.DataFrame(c); C.to_csv(out / f"{name}_c.csv", index=False); print(C[C.trades > 0].to_string(index=False))

    print("\n(d) by mirrored flag (the reader should not do better on unmirrored pictures)")
    e = []
    for mir in (0, 1):
        x = d.mirrored.values == mir
        lab = "mirrored" if mir else "not mirrored"
        for g, v in (("taken RC+N", mp[x & take]), ("passed RC+N", mp[x & ~take]), ("taken own", d.own_pips.values[x & take][~np.isnan(d.own_pips.values[x & take])])):
            e.append(dict(group=f"{lab}: {g}", take_rate_pct=round(100 * float(take[x].mean()), 1) if x.any() else np.nan, **stats(v)))
    E = pd.DataFrame(e); E.to_csv(out / f"{name}_d.csv", index=False); print(E.to_string(index=False))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("labels"); ap.add_argument("--key", default=KEY); ap.add_argument("--out", default=str(Path(__file__).resolve().parents[1] / "tables"))
    a = ap.parse_args()
    score(pd.read_csv(a.labels), pd.read_csv(a.key), a.out, Path(a.labels).stem)
