"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮定。
dride41 の rng_rule=40・rr>=2 の別々の入りに、降り方の列を足す。入り方は変えない。合計・勝率は出さない。
  python -B research_pdca/v9_maride/code/dride42_exits.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pandas as pd  # noqa: E402

from dride33_horizon import END, load  # noqa: E402  (>=2024-02-01 は読んですぐ捨てる)

TAB = Path(__file__).resolve().parents[1] / "tables"
PIP, EPS = .01, 1e-9
M, FIVE = pd.Timedelta("1min"), pd.Timedelta("5min")
KEY = ["row", "N", "scene_side", "side", "rng_rule", "entry_utc"]
NOTE = ("# experiment only / not traded / AI-assumed (観測専用). Rows = distinct (side+entry_utc+stop_price, earliest row,N) "
        "rng_rule=40 rr>=2 entries of dride41_entries.csv; entries unchanged. FXCM 1m <2024-02-01, BUY Bid / SELL Ask, no costs. "
        "All exits: 1m bars from entry_utc to <entry+8h, stop first then target, fill at level, else life_end at last close; "
        "out_utc = 1m bar label. R = |entry-stop|; 1R reached = bar favourable extreme >= R. orig_* = dride41 outcome (recomputed, "
        "checked equal). x1_*: all out at +1R (reason 1R). h1_a = half out at +1R (same as x1); h1_b = other half with stop moved "
        "to entry from the 1m bar after +1R, original target (= dride41 be_*). t5_*: from the 1m bar after +1R the stop trails the "
        "latest confirmed 5m swing (BUY: low of 2 bars each side minus 1p; SELL: high plus 1p; clock-aligned, known at end of 2nd "
        "bar after; may predate entry); only tightens; a level on the wrong side of the last 1m close is not placed; original "
        "target kept (reason trail_stop). q30_*: if not ended and max favourable < 0.5R in the 1m bars entry..entry+30m, out at the "
        "last close of those bars (reason q30), else original. pre60_move_pips = trade-direction change of the last completed 5m "
        "close at entry_utc vs the last completed 5m close 60 min earlier. edge_touches, stop_pips as dride41.")


def entries():
    t = pd.read_csv(TAB / "dride41_entries.csv", comment="#", parse_dates=["entry_utc", "out_utc"])
    t = t[(t.rng_rule == 40) & (t.rr >= 2)].sort_values(["entry_utc", "row", "N"])
    return t.drop_duplicates(["side", "entry_utc", "stop_price"])


def main():
    d = entries()
    m1 = load()
    assert m1.index.max() < END
    data = {}
    for side, s in (("BUY", "Bid"), ("SELL", "Ask")):
        sg = 1 if side == "BUY" else -1
        x = m1[[s + k for k in ("High", "Low", "Close")]].set_axis(["h", "l", "c"], axis=1)
        f = x.resample("5min").agg(dict(h="max", l="min", c="last")).dropna()
        # 押し安値(BUY)/戻り高値(SELL): 前後 2 本。2 本あとの足が終わった時に分かる
        v = f.l if sg > 0 else -f.h
        is_sw = v <= v.rolling(5, center=True).min() + EPS
        idx = [i for i, ok in enumerate(is_sw) if ok and 2 <= i < len(f) - 2]
        known = pd.DatetimeIndex([f.index[i + 2] + FIVE for i in idx])
        level = [(f.l.iloc[i] - PIP) if sg > 0 else (f.h.iloc[i] + PIP) for i in idx]
        data[side] = (x, f.c, known, level)
    rows = []
    for q in d.itertuples(index=False):
        sg = 1 if q.side == "BUY" else -1
        x, c5, known, level = data[q.side]
        e, stop, tgt = q.entry_price, q.stop_price, q.target_price
        R = sg * (e - stop)
        a, z = x.index.searchsorted(q.entry_utc), x.index.searchsorted(q.entry_utc + pd.Timedelta("8h"))
        T = x.index[a:z]
        h, l, c = (x[k].to_numpy()[a:z] for k in ("h", "l", "c"))
        fav, adv = (h, l) if sg > 0 else (l, h)

        def hit_stop(j, s):
            return sg * (adv[j] - s) <= EPS

        def walk(stops, target, t_why):
            for j in range(len(T)):
                if hit_stop(j, stops[j]):
                    return j, ("stop" if abs(stops[j] - stop) < EPS else "moved"), stops[j]
                if sg * (fav[j] - target) >= -EPS:
                    return j, t_why, target
            return len(T) - 1, "life_end", c[-1]

        flat = [stop] * len(T)
        j0, why0, px0 = walk(flat, tgt, "target")
        assert why0 == q.reason and abs(px0 - q.out_price) < 2e-5 and T[j0] == q.out_utc, (q.row, q.N, q.entry_utc, why0, px0)
        one = next((j for j in range(len(T)) if sg * (fav[j] - e) >= R - 1e-8), None)

        jx, xwhy, xpx = walk(flat, e + sg * R, "1R")

        be = flat if one is None else [stop] * (one + 1) + [e] * (len(T) - one - 1)
        jb, bwhy, bpx = walk(be, tgt, "target")
        bwhy = "be_stop" if bwhy == "moved" else bwhy
        assert abs(bpx - q.be_out_price) < 2e-5, (q.row, q.N, q.entry_utc, "be", bpx, q.be_out_price)

        tr = list(flat)
        if one is not None:
            cur, k = stop, 0
            for j in range(one + 1, len(T)):
                n = known.searchsorted(T[j], side="right")
                if n and sg * (level[n - 1] - cur) > EPS and sg * (c[j - 1] - level[n - 1]) > EPS:
                    cur = level[n - 1]
                tr[j] = cur
        jt, twhy, tpx = walk(tr, tgt, "target")
        twhy = "trail_stop" if twhy == "moved" else twhy

        b30 = x.index.searchsorted(q.entry_utc + pd.Timedelta("30min")) - a
        best = max(sg * (fav[j] - e) for j in range(b30))
        if j0 >= b30 and best < .5 * R - 1e-8:
            jq, qwhy, qpx = b30 - 1, "q30", c[b30 - 1]
        else:
            jq, qwhy, qpx = j0, why0, px0

        now = c5[c5.index <= q.entry_utc - FIVE].iloc[-1]
        ago = c5[c5.index <= q.entry_utc - pd.Timedelta("60min") - FIVE].iloc[-1]
        r = {k: getattr(q, k) for k in KEY}
        r.update(entry_price=e, stop_price=stop, stop_pips=q.stop_pips, target_price=tgt, rr=q.rr,
                 orig_out_price=round(px0, 5), orig_out_utc=T[j0], orig_reason=why0,
                 x1_out_price=round(xpx, 5), x1_out_utc=T[jx], x1_reason=xwhy,
                 h1_a_price=round(xpx, 5), h1_a_utc=T[jx], h1_a_reason=xwhy,
                 h1_b_price=round(bpx, 5), h1_b_utc=T[jb], h1_b_reason=bwhy,
                 t5_out_price=round(tpx, 5), t5_out_utc=T[jt], t5_reason=twhy,
                 q30_out_price=round(qpx, 5), q30_out_utc=T[jq], q30_reason=qwhy,
                 pre60_move_pips=round(sg * (now - ago) / PIP, 1) + 0.0, edge_touches=q.edge_touches)
        rows.append(r)
    out = pd.DataFrame(rows)
    with open(TAB / "dride42_exits.csv", "w", encoding="utf-8") as fh:
        fh.write(NOTE + "\n")
        out.to_csv(fh, index=False)
    print("rows", len(out), "median stop_pips", out.stop_pips.median())


if __name__ == "__main__":
    main()
