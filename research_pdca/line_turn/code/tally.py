"""python -B tally.py : totals and big legs. EXPERIMENT. Rules: ../PREREG.md"""
from lt import *
T0, T1 = np.datetime64("2022-02-11", "ns"), np.datetime64("2024-02-01", "ns")
CMP = ("X0", "PB1", "ZT-hold", "ZT-tp")


def main():
    W = LTWorld(); h, m, t = W.B["H4"], W.B["M15"], W.t
    rng = np.random.default_rng(122)
    opens = np.unique(np.searchsorted(t, m["start"])); opens = opens[opens < len(t)]
    span = [(T0, MID_Y), (MID_Y, T1)]
    ends = [(np.searchsorted(t, a), np.searchsorted(t, b)) for a, b in span]
    weeks = [(t[hi - 1] - t[int(W.fills("H4", y)[1][0])]) / np.timedelta64(7, "D") for y, (lo, hi) in enumerate(ends, 1)]

    def frame(v, y):
        lo, hi = ends[y - 1]
        if v.startswith("LT"):
            _, base, ex = v.split("-")
            d = pd.DataFrame(W.ltrades(base, ex, lo, hi))
        elif v.startswith("ZT"):
            d = pd.DataFrame(W.trades(v, lo, hi)); d["stopd"] = d.stop_pips
        else:
            d = W.vrides("H4", v, y).copy()
            lv = {}
            for i, sg, x in W.V["H4", v][2]:
                if i + 1 < len(h["c"]): lv[int(np.searchsorted(t, h["end"][i])), sg] = sg * (h["o"][i + 1] - x)
            d["stopd"] = [lv.get((r.i, r.side), np.nan) / PIP for r in d.itertuples()]
        return d, lo, hi

    def k(o, x): return np.searchsorted(o, x, side="right") - 1

    def random_starts(d, lo, hi, draws=1000):
        """start and end positions (indexes into the year's M15 opens) of random copies."""
        o = opens[(opens >= lo) & (opens < hi)]; N = len(o)
        dur = np.clip(k(o, d.j.values) - k(o, d.i.values), 1, N)
        a = (rng.random((draws, len(d))) * (N - dur + 1)).astype(int)
        return o, a, a + dur

    def random_totals(d, lo, hi):
        o, a, b = random_starts(d, lo, hi)
        bid = np.r_[W.bo[o], W.bc[hi - 1]]; ask = np.r_[W.ao[o], W.ac[hi - 1]]
        p = np.where(d.side.values > 0, bid[b] - ask[a], bid[a] - ask[b]) / PIP - 0.5
        return p.sum(axis=1)

    def stats(e):
        P = e.pips.values.astype(float); n = len(P); win, loss = P[P > 0], P[P <= 0]
        return dict(trades=n, wins=len(win), losses=len(loss), win_pct=round(100 * len(win) / n, 1) if n else np.nan,
                    pips=round(P.sum()), yen=round(P.sum() * 100), avg_win=round(win.mean(), 1) if len(win) else np.nan,
                    avg_loss=round(loss.mean(), 1) if len(loss) else np.nan,
                    median_stop_pips=round(float(np.nanmedian(e.stopd))) if n else np.nan,
                    without_top5=round(P.sum() - np.sort(P)[::-1][:5].sum()))

    # ---- big legs ----
    for P in M["reversal"](h, 3.0): pass

    def minute(q, typ):
        lo, hi = np.searchsorted(t, h["start"][q]), np.searchsorted(t, h["end"][q])
        return int(lo + (np.argmax(W.bh[lo:hi]) if typ == "H" else np.argmin(W.bl[lo:hi])))
    legs = []
    for p, q in zip(P, P[1:]):
        if not np.isfinite(h["a"][p[1]]) or abs(q[2] - p[2]) < 4 * h["a"][p[1]]: continue
        legs.append((1 if p[0] == "L" else -1, minute(p[1], p[0]), minute(q[1], q[0]), p[2], q[2]))
    ref = pd.read_csv(ROOT / "research_pdca/zone_turn_diag/tables/big_legs.csv")
    assert len(legs) == len(ref) == 107 and np.allclose(ref.from_price, [x[3] for x in legs]) and np.allclose(ref.to_price, [x[4] for x in legs])
    ls = np.array([x[0] for x in legs]); l0 = np.array([x[1] for x in legs]); l1 = np.array([x[2] for x in legs])
    nozone = (ref.why_no_trade == "no_zone").values
    assert nozone.sum() == 49

    def ridden(side, i, j):
        return ((side[None, :] == ls[:, None]) & (i[None, :] < l1[:, None]) & (j[None, :] > l0[:, None])).any(axis=1)

    rows, legrows = [], []
    legtab = ref[["leg", "side", "start_jst", "end_jst", "pips", "why_no_trade"]].rename(columns={"why_no_trade": "zt_why_missed"}).copy()
    for v in LTV + CMP:
        D, R2 = [], {0: 0, 1: 0, -1: 0}
        ri, rj, rs = [], [], []
        for y in (1, 2):
            d, lo, hi = frame(v, y); D.append(d)
            for side, label in ((0, "all"), (1, "buy"), (-1, "sell")):
                e = d if side == 0 else d[d.side == side]
                R = random_totals(e, lo, hi); R2[side] = R2[side] + R
                rows.append(dict(var=v, year=str(y), side=label, **stats(e), per_week=round(len(e) / weeks[y - 1], 2),
                                 rand_mean=round(R.mean()), rand_p95=round(np.percentile(R, 95)), p=round(float((R >= e.pips.sum() - 1e-9).mean()), 3)))
            o, a, b = random_starts(d, lo, hi)
            om = np.r_[o, hi - 1]
            ri.append(om[a]); rj.append(om[b]); rs.append(d.side.values)
        d = pd.concat(D, ignore_index=True)
        for side, label in ((0, "all"), (1, "buy"), (-1, "sell")):
            e = d if side == 0 else d[d.side == side]; R = R2[side]
            rows.append(dict(var=v, year="1+2", side=label, **stats(e), per_week=round(len(e) / sum(weeks), 2),
                             rand_mean=round(R.mean()), rand_p95=round(np.percentile(R, 95)), p=round(float((R >= e.pips.sum() - 1e-9).mean()), 3)))
        got = ridden(d.side.values, d.i.values, d.j.values)
        if v == "ZT-hold": assert got.sum() == 23, got.sum()
        ri, rj, rs = np.hstack(ri), np.hstack(rj), np.concatenate(rs)
        rn = np.array([ridden(rs, ri[x], rj[x]).sum() for x in range(1000)])
        legrows.append(dict(var=v, legs_ridden=int(got.sum()), of=107, of_zt_no_zone_49=int((got & nozone).sum()),
                            up=int((got & (ls > 0)).sum()), down=int((got & (ls < 0)).sum()),
                            rand_mean=round(float(rn.mean()), 1), rand_p95=float(np.percentile(rn, 95)), p=round(float((rn >= got.sum()).mean()), 3),
                            max_open_at_once=max(int(((d.i <= x) & (d.j > x)).sum()) for x in d.i),
                            stop=int((d.how == "stop").sum()) if "how" in d else np.nan, k14=int((d.how == "k14").sum()) if "how" in d else np.nan,
                            tp=int((d.how == "tp").sum()) if "how" in d else np.nan, end=int((d.how == "end").sum()) if "how" in d else np.nan))
        legtab[v] = got
        if v.startswith("LT-all"):
            d.drop(columns=["line", "sig"]).to_csv(HERE / f"tables/trades_{v}.csv", index=False)
    r = pd.DataFrame(rows); r.to_csv(HERE / "tables/rows.csv", index=False)
    L = pd.DataFrame(legrows); L.to_csv(HERE / "tables/legs_summary.csv", index=False)
    legtab.to_csv(HERE / "tables/legs.csv", index=False)
    print(r.to_string(index=False)); print(L.to_string(index=False))
    # entry facts
    s = W.lt
    inside = np.mean([x["arr"] == 0 for x in s])
    same_bar = len(s) - len({(x["i"], x["side"]) for x in s})
    both = sum(1 for i in {x["i"] for x in s} if len({x["side"] for x in s if x["i"] == i}) == 2)
    past = sum(1 for x in s if x["side"] * (m["c"][x["i"]] - (x["hi"] if x["side"] > 0 else x["lo"])) > x["A"])
    wrong = sum(1 for x in s if x["side"] * (m["c"][x["i"]] - (x["lo"] if x["side"] > 0 else x["hi"])) < 0)
    wait = np.median([(m["start"][x["i"]] - m["start"][x["arr"]]) / np.timedelta64(1, "h") for x in s])
    U = W.ltrades("all", "hold")
    no_line = sum(1 for u in U if u["line"][0][1] is None)
    dist = np.median([u["side"] * (u["entry"] - u["sig"]["ext"]) / u["sig"]["A"] for u in U])
    stopA = np.median([u["stopd"] * PIP / u["sig"]["A"] for u in U])
    notg = sum(1 for u in U if not np.isfinite(u["target"]))
    print(dict(signals=len(s), extra_same_bar_same_side=same_bar, signal_more_than_1atr_beyond_band=past, signal_close_on_wrong_side_of_band=wrong,
               wait_hours_median=round(float(wait), 2), entry_dist_from_extreme_atr=round(float(dist), 2), stop_atr=round(float(stopA), 2),
               no_k14_line_at_entry=no_line, no_target=notg))


if __name__ == "__main__":
    main()
