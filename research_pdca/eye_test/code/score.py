"""EXPERIMENT (実験). Score blind answers (../PREREG.md).
python -B score.py ANSWERS.csv [--key KEY.csv] [--out DIR]"""
import argparse
from common import *

KEY = "/tmp/claude-0/s/297670254253/scratchpad/eye_test_key.csv"
HERE = Path(__file__).resolve().parents[1]
SLIP, HOLD, NRAND, SPLIT = 0.5, 10 * 288, 1000, pd.Timestamp("2023-02-01")
UNITS = 10000


def m5_bars(m):
    g = m.groupby(m.t.dt.floor("5min").values).agg(
        bo=("BidOpen", "first"), bh=("BidHigh", "max"), bl=("BidLow", "min"), bc=("BidClose", "last"),
        ao=("AskOpen", "first"), ah=("AskHigh", "max"), al=("AskLow", "min"), ac=("AskClose", "last"))
    B = {k: g[k].values.astype(float) for k in g}
    B["t"] = g.index.values.astype("datetime64[ns]")
    return B


def walk(B, i, side, d_stop, d_tp):
    """side +-1 (real), distances in price from the fill. -> (net pips, outcome, exit time)."""
    entry = B["ao"][i] if side > 0 else B["bo"][i]
    stop, tp = entry - side * d_stop, entry + side * d_tp
    j = slice(i, min(i + HOLD, len(B["t"])))
    o, h, l, c = ((B[k][j] for k in ("bo", "bh", "bl", "bc")) if side > 0 else (B[k][j] for k in ("ao", "ah", "al", "ac")))
    hs = (l <= stop) if side > 0 else (h >= stop)
    ht = (h >= tp) if side > 0 else (l <= tp)
    hit = hs | ht
    if hit.any():
        q = int(np.argmax(hit))
        if hs[q]:                                   # both in one bar -> stop; a gap fills at the open
            ex, how = (min(stop, o[q]) if side > 0 else max(stop, o[q])), "stop"
        else:
            ex, how = tp, "target"
    else:
        q, how = len(c) - 1, "time"; ex = c[q]
    return side * (ex - entry) / PIP - SLIP, how, B["t"][i + q]


def prepare(ans, key, B, m):
    """-> (trades list, wait list, invalid list[(id, why)])."""
    trades, waits, bad = [], [], []
    K = key.set_index("id")
    h1 = own.bars(m, "H1")
    seen = set()
    for r in ans.to_dict("records"):
        pid = str(r["id"]).strip().removesuffix(".png")
        dec = str(r["decision"]).strip().lower()
        if pid not in K.index: bad.append((pid, "unknown id")); continue
        if pid in seen: bad.append((pid, "duplicate row (first kept)")); continue
        seen.add(pid)
        if dec == "wait": waits.append(pid); continue
        if dec not in ("buy", "sell"): bad.append((pid, f"decision '{dec}'")); continue
        stop, tp = pd.to_numeric(r["stop"], errors="coerce"), pd.to_numeric(r["target"], errors="coerce")
        if not (np.isfinite(stop) and np.isfinite(tp)): bad.append((pid, "missing level")); continue
        cs = 1 if dec == "buy" else -1              # side on the picture
        if not (cs * (100 - stop) > 0 and cs * (tp - 100) > 0): bad.append((pid, "stop or target on the wrong side of 100")); continue
        k = K.loc[pid]; mir = int(k.mirrored); unit = float(k.price_per_unit)
        T = np.datetime64(pd.Timestamp(k.time_utc), "ns")
        assert np.datetime64(T0, "ns") <= T < np.datetime64(T1, "ns")
        side = -cs if mir else cs
        real = lambda u: ((200 - u) if mir else u) * unit
        i = int(np.searchsorted(B["t"], T))
        entry = B["ao"][i] if side > 0 else B["bo"][i]
        mark = B["bo"][i] if side > 0 else B["ao"][i]
        rs, rt = real(stop), real(tp)
        if not (side * (mark - rs) > 0 and side * (rt - mark) > 0): bad.append((pid, "level already passed at the entry bar")); continue
        q = int(np.searchsorted(h1["end"], T, side="right")) - 1
        mom = int(np.sign(h1["c"][q] - h1["c"][q - 120]))    # last 5 trading days, up to the decision close
        trades.append(dict(id=pid, time_utc=str(k.time_utc), mirrored=mir, picture_side=dec, i=i, side=side, mom=mom,
                           entry=entry, stop=rs, target=rt, d_stop=side * (entry - rs), d_tp=side * (rt - entry),
                           reason=r.get("reason", "")))
    bad += [(p, "no answer row") for p in K.index if p not in seen]
    return trades, waits, bad


def stats(p):
    p = np.asarray(p, float); w, l = p[p > 0], p[p <= 0]
    f = lambda x, n=1: round(float(x), n) if np.isfinite(x) else np.nan
    return dict(trades=len(p), wins=len(w), losses=len(l), win_pct=f(100 * len(w) / len(p)) if len(p) else np.nan,
                net_pips=f(p.sum()), yen_10000=f(p.sum() * PIP * UNITS, 0),
                avg_win_pips=f(w.mean()) if len(w) else np.nan, avg_loss_pips=f(l.mean()) if len(l) else np.nan,
                median_pips=f(np.median(p)) if len(p) else np.nan)


def score(ans, key, out, name):
    m = load(); B = m5_bars(m)
    trades, waits, bad = prepare(ans, key, B, m)
    both = []                                       # per trade: {side: (pips, outcome, exit time)}
    for t in trades:
        both.append({s: walk(B, t["i"], s, t["d_stop"], t["d_tp"]) for s in (1, -1)})
    rows = []
    for t, b in zip(trades, both):
        pips, how, x = b[t["side"]]
        rows.append(dict(id=t["id"], time_utc=t["time_utc"], mirrored=t["mirrored"], picture_side=t["picture_side"],
                         real_side="buy" if t["side"] > 0 else "sell", entry=round(t["entry"], 3), stop=round(t["stop"], 3),
                         target=round(t["target"], 3), stop_pips=round(t["d_stop"] / PIP, 1), target_pips=round(t["d_tp"] / PIP, 1),
                         exit_utc=str(pd.Timestamp(x)), outcome=how, pips=round(pips, 1), R=round(pips / (t["d_stop"] / PIP), 2),
                         flipped_pips=round(b[-t["side"]][0], 1), momentum_side={1: "buy", -1: "sell", 0: "none"}[t["mom"]],
                         momentum_pips=round(b[t["mom"]][0], 1) if t["mom"] else 0.0, reason=t["reason"]))
    d = pd.DataFrame(rows)
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    d.to_csv(out / f"{name}_trades.csv", index=False)
    pd.DataFrame(bad, columns=["id", "why"]).to_csv(out / f"{name}_invalid.csv", index=False)
    none = [p for p, why in bad if why == "no answer row"]
    wrong = [(p, why) for p, why in bad if why != "no answer row"]
    print(f"answer rows {len(ans)} | trades {len(d)} | wait {len(waits)} | invalid/skipped {len(wrong)} | pictures with no answer {len(none)}")
    for pid, why in wrong: print("  skipped", pid, why)
    if not len(d): return
    early = pd.to_datetime(d.time_utc) < SPLIT
    groups = {"all": d.pips > -1e18, "real buy": d.real_side == "buy", "real sell": d.real_side == "sell",
              "mirrored": d.mirrored == 1, "not mirrored": d.mirrored == 0, "first half": early, "second half": ~early}
    tot = [dict(group=g, **stats(d.pips[x]), mean_R=round(float(d.R[x].mean()), 3) if x.any() else np.nan) for g, x in groups.items()]
    tot.append(dict(group="baseline: every side flipped", **stats(d.flipped_pips)))
    tot.append(dict(group="baseline: 5-day momentum side", **stats(d.momentum_pips[d.momentum_side != "none"])))
    pair = np.array([[b[1][0], b[-1][0]] for b in both])
    pick = np.random.default_rng(SEED).integers(0, 2, (NRAND, len(pair)))
    sim = pair[np.arange(len(pair)), pick]
    net, win = sim.sum(1), 100 * (sim > 0).mean(1)
    actual, awin = d.pips.sum(), 100 * (np.array([b[t["side"]][0] for t, b in zip(trades, both)]) > 0).mean()
    rnd = dict(runs=NRAND, net_pips_mean=round(float(net.mean()), 1), net_pips_p95=round(float(np.percentile(net, 95)), 1),
               p_net=round((1 + int((net >= actual - 1e-9).sum())) / (NRAND + 1), 4),
               win_pct_mean=round(float(win.mean()), 1), win_pct_p95=round(float(np.percentile(win, 95)), 1),
               p_win=round((1 + int((win >= awin - 1e-9).sum())) / (NRAND + 1), 4))
    T = pd.DataFrame(tot)
    T.to_csv(out / f"{name}_totals.csv", index=False)
    pd.DataFrame([dict(wait=len(waits), invalid=sum(w != "no answer row" for _, w in bad), no_answer=sum(w == "no answer row" for _, w in bad), outcomes=str(d.outcome.value_counts().to_dict()), **rnd)]).to_csv(out / f"{name}_random.csv", index=False)
    print(T.to_string(index=False)); print("random sides, same distances:", rnd); print("outcomes:", d.outcome.value_counts().to_dict())


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("answers"); ap.add_argument("--key", default=KEY); ap.add_argument("--out", default=str(HERE / "tables"))
    a = ap.parse_args()
    score(pd.read_csv(a.answers), pd.read_csv(a.key), a.out, Path(a.answers).stem)
