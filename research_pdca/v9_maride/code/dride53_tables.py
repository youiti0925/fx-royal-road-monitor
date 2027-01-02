"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮定。
dride42_exits.csv の 193 回のうち、絵にしていない(dride41_key・dride42_key にない)97 回の表を 2 つ作る:
入る前の状況(dride52 と同じコード)と、結果(別のファイル。画面には出さない)。合計・勝ち数・勝率は出さない。
  python -B research_pdca/v9_maride/code/dride53_tables.py [行数]   (行数を付けると試し。scratch に書く)"""
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pandas as pd  # noqa: E402

import dride46_state as st  # noqa: E402
import dride52_state224 as s52  # noqa: E402
from dride48_delayed import END, KEY, M, PIP, TAB, USE, load, walk  # noqa: E402

WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/d53w")

RESULT_NOTE = """# experiment only / not traded / AI-assumed (観測専用). RESULTS of the 97 never-pictured entries: look at the pictures (dride53/Q*.png) first. No totals.
# rows: dride43_spread.csv (= dride42_exits.csv: distinct rng_rule=40 rr>=2 entries of dride41_entries.csv) minus the keys of dride41_key.csv + dride42_key.csv. Keys: row,N,scene_side,side,rng_rule,entry_utc.
# stop_pips, target_pips: as dride41 (from the chart-side entry_price; BUY Bid, SELL Ask). rr_ok: yes if, from the REAL entry price (BUY + spread, SELL - spread), target distance >= 2 x stop distance (rounded to 0.1), as dride48.
# out_utc (1m bar label), out_price, reason: original exit (stop / target / 8h life_end). real_pips: trade-direction (out_price - real_entry_price) = real_orig_pips of dride43_spread.
# confirmed_03_30: yes if a 1m close reached entry_price + 0.3 x stop distance in a bar ending within 30 minutes of entry_utc and before the bar of the exit (as dride51 X=0.3, T=30)."""


def never():
    s = pd.read_csv(TAB / "dride43_spread.csv", comment="#", usecols=USE, dtype=str)
    seen = pd.concat([pd.read_csv(TAB / f"dride{n}_key.csv", comment="#", usecols=KEY, dtype=str) for n in (41, 42)])
    m = s.merge(seen, on=KEY, how="left", indicator=True)
    d = m[m._merge == "left_only"].drop(columns="_merge")
    g = pd.read_csv(TAB / "dride51_timeexit.csv", comment="#", usecols=KEY, dtype=str).drop_duplicates()
    assert len(s) == 193 and len(seen) == 96 and len(d) == 97 and len(g) == 224 and not len(d.merge(g, on=KEY))
    return d.assign(at=pd.to_datetime(d.entry_utc)).sort_values(["at", "row", "N"]).drop(columns="at")


def main():
    t0 = time.time()
    n = int(sys.argv[1]) if len(sys.argv) > 1 else None
    WORK.mkdir(parents=True, exist_ok=True)
    log = open(WORK / "progress.log", "a", encoding="utf-8")
    d = never()
    rng = pd.read_csv(TAB / "dride41_entries.csv", comment="#", usecols=KEY + ["range_top", "range_bot", "target_pips"], dtype=str)
    d = d.merge(rng, on=KEY, how="left", validate="one_to_one")
    assert d.range_top.notna().all()
    d = d.iloc[:n]
    m1 = load()
    assert m1.index.max() < END
    data = {side: m1[[s + k for k in st.AGG]].set_axis(list(st.AGG), axis=1) for side, s in (("BUY", "Bid"), ("SELL", "Ask"))}
    print(f"tables: loaded {time.time() - t0:.1f}s", file=log, flush=True)
    states, results = [], []
    for i, q in enumerate(d.itertuples(index=False)):
        sg = 1 if q.side == "BUY" else -1
        x = data[q.side]
        at = pd.Timestamp(q.entry_utc)
        e, stop, tgt, real = float(q.entry_price), float(q.stop_price), float(q.target_price), float(q.real_entry_price)

        full = st.row(q, data)
        edge = float(q.range_bot if sg > 0 else q.range_top)
        r = {k: getattr(q, k) for k in KEY}
        r["group"] = "never97"
        r.update({k: full[k] for k in s52.OLD})
        r.update({new: full[old] for new, old in s52.ALIAS.items()})
        r.update(dist_to_range_edge_pips=round(sg * (e - edge) / PIP, 1) + 0.0,
                 touches_of_level_last_24h=s52.touches(x, at, sg, edge))
        states.append(r)

        ot, op, why = walk(x, at, sg, stop, tgt)
        pips = round(float(sg * (op - real) / PIP), 2) + 0.0
        assert why == q.orig_reason and ot == pd.Timestamp(q.orig_out_utc) and abs(pips - float(q.real_orig_pips)) < .011, (q.row, q.N, q.entry_utc)
        w = x.iloc[x.index.searchsorted(at):x.index.searchsorted(min(at + 30 * M, ot))]
        risk, gain = round(sg * (real - stop) / PIP, 1), round(sg * (tgt - real) / PIP, 1)
        res = {k: getattr(q, k) for k in KEY}
        res.update(stop_pips=q.stop_pips, target_pips=q.target_pips, rr_ok="yes" if risk > 0 and gain / risk >= 2 - 1e-9 else "no",
                   out_utc=ot, out_price=round(float(op), 5), reason=why, real_pips=pips,
                   confirmed_03_30="yes" if (sg * (w.Close - e) >= .3 * float(q.stop_pips) * PIP - 1e-7).any() else "no")
        results.append(res)
        if (i + 1) % 16 == 0 or i + 1 == len(d):
            print(f"tables: {i + 1}/{len(d)} {time.time() - t0:.1f}s", file=log, flush=True)

    out = WORK if n else TAB
    note = s52.NOTE.split("\n")
    note[0] = ("# experiment only / not traded / AI-assumed (観測専用). Rows = the 97 never-pictured entries (dride43_spread.csv minus dride41_key + "
               "dride42_key). Same columns and code as dride52_state224.csv. No result columns, no totals. FXCM 1m < 2024-02-01; BUY = Bid, SELL = Ask.")
    note = [v.replace("group: used128 (dride44_exits.csv) / pictured96 (dride41_key + dride42_key).", "group: never97.") for v in note]
    for name, head, rows in (("dride53_state97.csv", "\n".join(note), states), ("dride53_results.csv", RESULT_NOTE, results)):
        with open(out / name, "w", encoding="utf-8") as fh:
            fh.write(head + "\n")
            pd.DataFrame(rows).to_csv(fh, index=False)
    cols = pd.read_csv(TAB / "dride52_state224.csv", comment="#", nrows=0).columns.tolist()
    assert list(states[0]) == cols
    print("rows", len(states), "state columns = dride52", f"{time.time() - t0:.1f}s", out)


if __name__ == "__main__":
    main()
