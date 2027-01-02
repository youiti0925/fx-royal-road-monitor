"""使い方: python brun.py run L0|L1|L3   /   python brun.py report   。成績は計算しない。"""
import pickle
import sys

sys.dont_write_bytecode = True
import pandas as pd

import bfind as B
F = B.F
MONTHS, YEARS = 42, ("2022", "2023", "2024", "2025")
NAME = {"L0": "4時間足の波(1時間足で向き、15分足で入る)", "L1": "1時間足の波(15分足で向き、5分足で入る)",
        "L3": "15分足の波(5分足で向き、1分足で入る)"}


def one(name):
    P = F.params()
    ev, waves, stage = B.run(P, F.all_bars(P), name)
    pickle.dump((ev, waves, stage), open(F.CACHE / f"B_{name}.pkl", "wb"))
    print(name, "waves", len(waves), {v: {s: len(x) for s, x in st.items()} for v, st in stage.items()})


def report():
    rows = []
    for name in B.LADDERS:
        ev, waves, stage = pickle.load(open(F.CACHE / f"B_{name}.pkl", "rb"))
        for v in B.VARIANTS:
            s = B.scenes(ev, v)
            s.to_csv(B.OUT / (f"B_scenes_{name}.csv" if v == "25-75" else f"B_scenes_{name}_{v}.csv"), index=False, encoding="utf-8-sig")
            st = stage[v]
            chain = [st[x] for x in B.STAGES]
            assert all(b <= a for a, b in zip(chain, chain[1:]))
            bad = ev[(ev.variant == v) & (ev.why != "")]
            lost = bad[[(r.side, r.end_i) not in st["entry"] for r in bad.itertuples()]].drop_duplicates(["side", "end_i"], keep="last")
            med = lambda col: round(float(s[col].median()), 2) if len(s) else None
            r = dict(ladder=name, variant=v, waves=len(waves), **{x: len(st[x]) for x in B.STAGES},
                     lost_big_bar=int((lost.why == "big_bar").sum()), lost_gap=int((lost.why == "gap").sum()),
                     lost_rr=int((lost.why == "rr").sum()), per_month=round(len(s) / MONTHS, 2),
                     **{"y" + y: int((s.time.str[:4] == y).sum()) for y in YEARS},
                     buy=int((s.side == "long").sum()), sell=int((s.side == "short").sum()),
                     median_stop_pips=med("stop_pips"), median_target_over_stop=med("target_over_stop"),
                     median_stop_alt_pips=med("stop_alt_pips"), median_target_over_stop_alt=med("target_over_stop_alt"),
                     median_hours=med("hours"), alt_rr_2plus=int((s.target_over_stop_alt >= 2).sum()),
                     dip_first=int((s.dip_number == 1).sum()))
            rows.append(r)
    c = pd.DataFrame(rows)
    c.to_csv(B.OUT / "B_counts.csv", index=False, encoding="utf-8-sig")
    print(c.T.to_string())


if __name__ == "__main__":
    one(sys.argv[2]) if sys.argv[1] == "run" else report()
