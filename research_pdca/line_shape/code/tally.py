"""python -B tally.py : checks, totals, big legs. EXPERIMENT. Rules: ../PREREG.md"""
from ls import *
T0, T1 = np.datetime64("2022-02-11", "ns"), np.datetime64("2024-02-01", "ns")
CMP = ("X0", "PB1", "ZT-hold", "LT-all-hold", "LT-noagainst-hold")


COLS = ["side", "i", "j", "entry", "exit", "pips", "how", "stop", "target", "stopd", "line", "sig"]


def main():
    W = LSWorld(); h, m, t = W.B["H4"], W.B["M15"], W.t
    rng = np.random.default_rng(123)
    opens = np.unique(np.searchsorted(t, m["start"])); opens = opens[opens < len(t)]
    ends = [(np.searchsorted(t, a), np.searchsorted(t, b)) for a, b in ((T0, MID_Y), (MID_Y, T1))]
    weeks = [(t[hi - 1] - t[int(W.fills("H4", y)[1][0])]) / np.timedelta64(7, "D") for y, (lo, hi) in enumerate(ends, 1)]

    # ---- reproduction ----
    lt = [x for lo, hi in ends for x in W.ltrades("all", "hold", lo, hi)]
    zt = [round(sum(x["pips"] for x in W.trades("ZT-hold", lo, hi))) for lo, hi in ends]
    print("reproduce LT-all-hold", len(lt), round(sum(x["pips"] for x in lt)), "ZT-hold", zt)
    assert (len(lt), round(sum(x["pips"] for x in lt)), zt) == (116, -941, [308, -235])
    print("cut-off check identical for", W.check_cutoff_ls(), "random LS entries")

    def frame(v, y, skipped):
        lo, hi = ends[y - 1]
        if v.startswith("LS"):
            p = v.split("-"); tf = "H1" if p[1] == "H1" else "M15"
            d = pd.DataFrame(W.lstrades(tf, p[-2], p[-1], lo, hi, skipped), columns=COLS)
            d = d.astype({"side": int, "i": int, "j": int})
        elif v.startswith("LT"):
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
        o = opens[(opens >= lo) & (opens < hi)]; N = len(o)
        dur = np.clip(k(o, d.j.values) - k(o, d.i.values), 1, N)
        a = (rng.random((draws, len(d))) * (N - dur + 1)).astype(int)
        return o, a, a + dur

    def random_totals(d, lo, hi):
        o, a, b = random_starts(d, lo, hi)
        bid = np.r_[W.bo[o], W.bc[hi - 1]]; ask = np.r_[W.ao[o], W.ac[hi - 1]]
        return (np.where(d.side.values > 0, bid[b] - ask[a], bid[a] - ask[b]) / PIP - 0.5).sum(axis=1)

    def stats(e):
        P = e.pips.values.astype(float); n = len(P); win, loss = P[P > 0], P[P <= 0]
        return dict(trades=n, wins=len(win), losses=len(loss), win_pct=round(100 * len(win) / n, 1) if n else np.nan,
                    pips=round(P.sum()), yen=round(P.sum() * 100), avg_win=round(win.mean(), 1) if len(win) else np.nan,
                    avg_loss=round(loss.mean(), 1) if len(loss) else np.nan,
                    median_stop_pips=round(float(np.nanmedian(e.stopd))) if n else np.nan,
                    without_top5=round(P.sum() - np.sort(P)[::-1][:5].sum()),
                    stopped=int((e.how == "stop").sum()) if "how" in e else np.nan)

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
    ls_, l0, l1 = (np.array([x[n] for x in legs]) for n in (0, 1, 2))

    def ridden(side, i, j):
        return ((side[None, :] == ls_[:, None]) & (i[None, :] < l1[:, None]) & (j[None, :] > l0[:, None])).any(axis=1)

    rows, legrows, facts = [], [], []
    for v in LSV + CMP:
        D, R2, skipped = [], {0: 0, 1: 0, -1: 0}, {}
        ri, rj, rs = [], [], []
        for y in (1, 2):
            d, lo, hi = frame(v, y, skipped); D.append(d)
            for side, label in ((0, "all"), (1, "buy"), (-1, "sell")):
                e = d if side == 0 else d[d.side == side]
                R = random_totals(e, lo, hi) if len(e) else np.zeros(1000); R2[side] = R2[side] + R
                rows.append(dict(var=v, year=str(y), side=label, **stats(e), per_week=round(len(e) / weeks[y - 1], 2),
                                 rand_mean=round(np.mean(R)), rand_p95=round(np.percentile(R, 95)), p=round(float((R >= e.pips.sum() - 1e-9).mean()), 3)))
            if not len(d): continue
            o, a, b = random_starts(d, lo, hi)
            om = np.r_[o, hi - 1]
            ri.append(om[a]); rj.append(om[b]); rs.append(d.side.values)
        d = pd.concat(D, ignore_index=True)
        for side, label in ((0, "all"), (1, "buy"), (-1, "sell")):
            e = d if side == 0 else d[d.side == side]; R = R2[side]
            rows.append(dict(var=v, year="1+2", side=label, **stats(e), per_week=round(len(e) / sum(weeks), 2),
                             rand_mean=round(np.mean(R)), rand_p95=round(np.percentile(R, 95)), p=round(float((R >= e.pips.sum() - 1e-9).mean()), 3)))
        got = ridden(d.side.values, d.i.values, d.j.values)
        if ri:
            ri, rj, rs = np.hstack(ri), np.hstack(rj), np.concatenate(rs)
            rn = np.array([ridden(rs, ri[x], rj[x]).sum() for x in range(1000)])
        else: rn = np.zeros(1000)
        legrows.append(dict(var=v, legs_ridden=int(got.sum()), of=107, up=int((got & (ls_ > 0)).sum()), down=int((got & (ls_ < 0)).sum()),
                            rand_mean=round(float(rn.mean()), 1), rand_p95=float(np.percentile(rn, 95)), p=round(float((rn >= got.sum()).mean()), 3)))
        if v.startswith("LS"):
            d.drop(columns=["line", "sig"]).to_csv(HERE / f"tables/trades_{v}.csv", index=False)
            risk = d.side * (d.entry - d.stop); rr = d.side * (d.target - d.entry) / risk
            tg = [(W.candidates(s, e, W.S4, int(np.searchsorted(h["end"], t[i], side="right"))), s) for s, e, i in zip(d.sig, d.entry, d.i)]
            facts.append(dict(var=v, **skipped, rr_median=round(float(rr.median()), 2) if len(d) else None, rr_2_or_more=int((rr >= 2).sum()), no_target=int(rr.isna().sum()),
                              target_is_measured=sum(1 for (mm, bd), _ in tg if mm is not None and (bd is None or s_near(mm, bd, _))),
                              both_exist_measured_nearer=sum(1 for (mm, bd), s in tg if mm is not None and bd is not None and s_near(mm, bd, s)),
                              how=dict(d.how.value_counts())))
    r = pd.DataFrame(rows); r.to_csv(HERE / "tables/rows.csv", index=False)
    L = pd.DataFrame(legrows); L.to_csv(HERE / "tables/legs_summary.csv", index=False)
    pd.DataFrame(facts).to_csv(HERE / "tables/facts.csv", index=False)
    print(r[r.side == "all"].to_string(index=False)); print(r[(r.side != "all") & (r.year == "1+2")].to_string(index=False))
    print(L.to_string(index=False))
    for f in facts: print(f)
    for tf in TFS:
        S = W.ls[tf]
        print(tf, "signals", len(S), "buy", sum(s["side"] > 0 for s in S), W.diag[tf])
    print("weeks", [round(float(w), 1) for w in weeks])


def s_near(mm, bd, s):
    return s["side"] * (bd - mm) >= 0


if __name__ == "__main__":
    main()
