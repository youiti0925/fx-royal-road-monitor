"""python -B part23.py <scratch dir>   Parts 2 and 3 (rules: ../PLAN.md)."""
import sys
from common import *
from own import PIP

E2.Side = Side
LABEL = {"F1": "dF1", "F2": "dF2"}
MONTH = 365.25 / 12
PERIODS = ((1, own.YEARS[1]), (2, own.YEARS[2]), ("both", (own.YEARS[1][0], own.YEARS[2][1])))
weeks = {y: (b - a).days / 7 for y, (a, b) in own.YEARS.items()}
months = {y: (b - a).days / MONTH for y, (a, b) in own.YEARS.items()}


def lots(d):
    ev = sorted([(a, 1) for a in d.i] + [(b, -1) for b in d.k])
    return int(np.max(np.cumsum([x for _, x in ev]))) if ev else 0


def part2(filt, Wf, S, Wk, frames):
    rng = np.random.default_rng(3)
    main_r, flag_r = [], []
    for name in E2.NAMES:
        d, res = E2.evaluate(Wf, S, Wk, name, frames[name], rng)
        frames[name] = d
        lab = LABEL.get(name, name)
        chance = np.ones(E2.DRAWS, bool); beat, pos = [], []
        for y in (1, 2):
            m = (d.year == y).values
            row = dict(filter=filt, cand=lab, year=y, n=int(m.sum()), per_week=round(m.sum() / weeks[y], 2),
                       stop_med=round(float(d.stop_pips[m].median()), 1), target_med=round(float(d.target_pips[m].median()), 1))
            for rd, col in (("own", "pips_own"), ("20", "pips20"), ("40", "pips40")):
                real = res[rd][0][m]; real = real[~np.isnan(real)]
                rand = res[rd][1][m]; rand = rand[~np.isnan(rand[:, 0])]
                w = 100 * (real > 0).mean(); rw = 100 * (rand > 0).mean(0)
                row.update({f"win_{rd}": round(w, 1), f"rand_{rd}": round(rw.mean(), 1), f"p95_{rd}": round(float(np.quantile(rw, .95)), 1),
                            f"p_{rd}": round(float((rw >= w - 1e-9).mean()), 3), f"pips_sym{rd}": round(real.sum()),
                            f"randpips_sym{rd}": round(rand.sum(0).mean())})
                if rd == "own":
                    beat.append(w > rw.mean()); chance &= rw > rw.mean()
            t = d[m & d.pips.notna().values].sort_values("k")
            p = t.pips.values
            rand = res["chart"][1][m]; rand = rand[~np.isnan(rand[:, 0])]
            tot = rand.sum(0)
            row.update(ch_n=len(t), ch_win=round(100 * (p > 0).mean(), 1), ch_pips=round(p.sum()), ch_per=round(p.mean(), 1),
                       ch_month=round(p.sum() / months[y]), pct_of_1100=round(100 * p.sum() / months[y] / 1100, 1),
                       ch_worst=round(p.min()), ch_maxdd=round(E2.maxdd(p)), ch_wo5=round(np.sort(p)[:-5].sum()),
                       max_lots=lots(t), ch_rand=round(tot.mean()), ch_rand_p95=round(float(np.quantile(tot, .95))),
                       ch_p=round(float((tot >= p.sum() - 1e-9).mean()), 3))
            pos.append(p.sum() > 0); chance &= tot > 0
            main_r.append(row)
        flag_r.append(dict(filter=filt, cand=lab, above_random_both=all(beat), pips_pos_both=all(pos),
                           flag=all(beat) and all(pos), chance_p=round(float(chance.mean()), 3)))
    return main_r, flag_r


def strict(filt, Wf, Wk):
    """G: random early bar after the touch (run5)."""
    E = Wf.entries(v2.V2)
    rng = np.random.default_rng(1)
    rows = []
    for y in (1, 2):
        V = []
        for r in E[E.year == y].itertuples():
            v = r.vis
            bars = [x for x in v["bars"][1:] if x["ok"] and x["time"] < np.datetime64(own.YEARS[y][1])
                    and Wf.valid(v, x, v2.V2) and Wf.X.minute(x["time"]) < Wk.N]
            res = {k: np.full(len(bars), np.nan) for k in ("own", "20", "40", "chart")}
            s = v["s"]
            i = np.array([Wf.X.minute(x["time"]) for x in bars])
            f = Wk.S[s]["fill"][i]
            a = np.array([x["a"] - Wf.buf(v, x) for x in bars]); z = np.array([x["z"] for x in bars])
            for rd in res:
                sd = f - a if rd in ("own", "chart") else np.full(len(i), int(rd) * PIP)
                td = z - f if rd == "chart" else sd
                ok = (sd > 0) & (td > 0)
                p, _ = Wk.walk(s, i, f - sd, f + td)
                res[rd] = np.where(ok, p, np.nan)
            up = np.array([x["up"] for x in bars])
            assert bars[int(up.argmax())]["u"] == r.u
            V.append((up, res))
        rate = np.concatenate([u for u, _ in V]).mean()
        n = len(V)
        picks = []
        for up, res in V:
            hit = rng.random((1000, len(up))) < rate
            picks.append(np.where(hit.any(1), hit.argmax(1), -1))
        for rd in ("own", "20", "40", "chart"):
            real = np.array([res[rd][up.argmax()] for up, res in V])
            A = np.stack([np.where(k >= 0, res[rd][np.clip(k, 0, None)], np.nan) for k, (up, res) in zip(picks, V)])
            win = 100 * np.nansum(A > 0, 0) / (~np.isnan(A)).sum(0)
            tot = np.nansum(A, 0)
            rw = real[~np.isnan(real)]; w = 100 * (rw > 0).mean()
            rows.append(dict(filter=filt, year=y, reading=rd, visits=n, up_rate=round(float(rate), 2), win=round(w, 1),
                             early_win=round(float(win.mean()), 1), p_win=round(float((win >= w - 1e-9).mean()), 3),
                             pips=round(rw.sum()), early_pips=round(float(tot.mean())), early_p95=round(float(np.quantile(tot, .95))),
                             p_pips=round(float((tot >= rw.sum() - 1e-9).mean()), 3)))
    return rows


def flip_state(filt, cand, s, X):
    """side-form mask on M15 closes: the filter still says the side."""
    if filt == "F0": return X.st["D"] == 1 if cand.startswith("dF") else X.up
    return X.up


def part3(filt, Wf, S, Wk, frames):
    rows = []
    for name in E2.NAMES:
        lab = LABEL.get(name, name)
        d = frames[name].sort_values(["i", "s"])
        segs, last, stopped = [], -1, []
        for r in d.itertuples():
            i = int(r.i); s = int(r.s); X = S[s]
            if i < last: continue
            keep = flip_state(filt, lab, s, X)
            assert keep[r.u]
            off = np.flatnonzero(~keep[r.u:])
            kc = Wk.N if not len(off) else min(int(Wk.minute(X.M["end"][r.u + off[0]])), Wk.N)
            px = s * r.fill; stop = s * r.stop      # side form
            SD = W.X.SIDE[s]
            if px <= stop or SD["o"][i] <= stop or kc <= i: continue
            ex, k, how = W.X.walk(s, i, stop, kc, None)
            b = Wk.N if how == "end" else int(k)
            segs.append((s, i, s * px, b, s * ex)); stopped.append(how == "stop"); last = b
        V = np.array([T.seg_value(x) for x in segs])
        for y, (a, b) in PERIODS:
            m = T.measure(segs, V, a, b)
            ent = [(x, st) for x, st in zip(segs, stopped) if a <= pd.Timestamp(Wk.t[x[1]]) < b]
            pn = [x[0] * (x[4] - x[2]) / PIP - 0.5 for x, _ in ent]
            rows.append(dict(filter=filt, cand=lab, year=y, entries=len(ent), stopped=sum(st for _, st in ent), pips=m["pips"],
                             per_month=m["per_month"], maxdd=m["maxdd"], worst=round(min(pn)) if pn else 0, wo_best=m["wo_best"],
                             in_market_pct=100 - m["flat_pct"]))
    return rows


def holding():
    end = W.B[True]["H4"]["end"]
    ST = T.states()
    rules = {"F0 (R3)": ST["R3"], "F1 (R6)": ST["R6"], "F2": (end, new_state("F2", end)), "F0 daily only (R1)": ST["R1"]}
    rows = []
    for k, (e, st) in rules.items():
        segs = T.segments(T.changes(e, st)); V = np.array([T.seg_value(x) for x in segs])
        for y, (a, b) in PERIODS:
            rows.append(dict(rule=k, year=y, **T.measure(segs, V, a, b)))
    return rows


def main(scratch):
    Wk = E2.Walker(W)
    M, F, P3, ST = [], [], [], []
    for filt in FILTERS:
        Wf = World(filt)
        S, frames = E2.candidates(Wf)
        m, f = part2(filt, Wf, S, Wk, frames)
        M += m; F += f
        ST += strict(filt, Wf, Wk)
        P3 += part3(filt, Wf, S, Wk, frames)
        pd.concat([frames[n].assign(cand=LABEL.get(n, n), filter=filt) for n in E2.NAMES])[
            ["filter", "cand", "year", "time", "s", "frame", "fill", "stop", "target", "pips_own", "pips20", "pips40", "pips"]
        ].to_csv(HERE / f"tables/trades_{filt}.csv", index=False, float_format="%.3f")
        print(filt, "done", flush=True)
    # check: F0 reproduces entry2
    old = pd.read_csv(HERE.parent / "entry2/tables/main.csv").replace({"cand": LABEL}).set_index(["cand", "year"])
    new = pd.DataFrame(M).query("filter=='F0'").set_index(["cand", "year"])
    for c in ("n", "ch_pips", "win_own", "rand_own", "ch_maxdd"):
        assert np.allclose(old.loc[new.index, c], new[c]), c
    print("F0 reproduces entry2/tables/main.csv")
    T_ = HERE / "tables"
    for fn, rows in (("main", M), ("flags", F), ("strict_G", ST), ("flip_exit", P3), ("holding", holding())):
        pd.DataFrame(rows).to_csv(T_ / f"{fn}.csv", index=False)


if __name__ == "__main__":
    main(sys.argv[1])
