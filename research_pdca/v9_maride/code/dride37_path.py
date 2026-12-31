"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮定。
dride35_entries.csv の入り 1 行ずつに、入った後の値段の道すじを決まった時刻ごとに並べる表(r61_path.py と同じ定義)。
合計・平均・勝率は出さない。
  python -B research_pdca/v9_maride/code/dride37_path.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from dride33_horizon import END, load  # noqa: E402  (< 2024-02-01 は読んだ直後に捨てる)

TAB = Path(__file__).resolve().parents[1] / "tables"
CHECK = (15, 30, 60, 120, 240, 480)
MI = pd.Timedelta(minutes=1)
KEEP = "row,N,side,attempt,entry_utc,entry_price,stop_price,stop_pips,target,out_utc,out_price,reason".split(",")
RULE = ("# experiment only / not traded / AI-assumed (観測専用). One line per entry line (attempt>=1) of dride35_entries.csv. "
        "BUY uses Bid, SELL Ask; pips are in trade direction, no cost subtracted. Checkpoint T = entry_utc + T minutes "
        "(clock time, weekends count); only 1m bars opening before it are used. alive_T=1 if out_utc >= entry_utc+T. "
        "pl_T = last 1m close (blank if not alive). mfe_T/mae_T = best/worst from entry price (mfe>=0, mae<=0) up to T or "
        "the exit: on a stop the exit bar gives mae=-stop_pips and its favourable side is ignored; on a target the exit "
        "bar's favourable side is capped at target. t_first_1R/2R_min = minutes to the end of the first such 1m bar "
        "reaching +1R/+2R before exit. Data before 2024-02-01. UTC.\n")


def main():
    m1 = load()
    assert m1.index.max() < END
    T = m1.index.values
    one = {sg: tuple(m1[px + c].values for c in ("High", "Low", "Close")) for sg, px in ((1, "Bid"), (-1, "Ask"))}
    at = lambda ts: int(np.searchsorted(T, np.datetime64(ts)))
    d = pd.read_csv(TAB / "dride35_entries.csv", comment="#")
    d = d[d.attempt >= 1]
    rows = []
    for q in d.itertuples(index=False):
        sg = {"BUY": 1, "SELL": -1}[q.side]
        H, L, C = one[sg]
        entry, out = pd.Timestamp(q.entry_utc), pd.Timestamp(q.out_utc)
        ie, j = at(entry), at(out)
        assert pd.Timestamp(T[j]) == out and j >= ie, (q.row, q.N)
        fav = 100 * ((H[ie:j + 1] - q.entry_price) if sg > 0 else (q.entry_price - L[ie:j + 1]))
        adv = 100 * ((L[ie:j + 1] - q.entry_price) if sg > 0 else (q.entry_price - H[ie:j + 1]))
        if q.reason == "stop":
            fav[-1], adv[-1] = 0.0, -q.stop_pips
        elif q.reason == "target":
            fav[-1] = q.target_pips
        best = np.maximum.accumulate(np.maximum(fav, 0))
        worst = np.minimum.accumulate(np.minimum(adv, 0))
        r = {k: getattr(q, k) for k in KEEP}
        r["attempt"] = int(q.attempt)
        for n in (1, 2):
            hit = np.flatnonzero(fav >= n * q.stop_pips - 1e-6)
            r[f"t_first_{n}R_min"] = int((pd.Timestamp(T[ie + hit[0]]) + MI - entry) / MI) if len(hit) else None
        for t in CHECK:
            cp = entry + t * MI
            alive = int(out >= cp)
            k = min(at(cp), j + 1) - ie            # 使う足の本数
            r[f"alive_{t}"] = alive
            r[f"pl_{t}"] = round(float(sg * (C[ie + k - 1] - q.entry_price) * 100), 2) if alive and k else None
            r[f"mfe_{t}"] = round(float(best[k - 1]), 2) if k else None
            r[f"mae_{t}"] = round(float(worst[k - 1]), 2) if k else None
        rows.append(r)
    cols = KEEP + ["t_first_1R_min", "t_first_2R_min"]
    for t in CHECK:
        cols += [f"{k}_{t}" for k in ("alive", "pl", "mfe", "mae")]
    o = pd.DataFrame(rows, columns=cols)
    for c in ("t_first_1R_min", "t_first_2R_min"):
        o[c] = o[c].astype("Int64")
    with open(TAB / "dride37_path.csv", "w", encoding="utf-8") as fh:
        fh.write(RULE)
        o.to_csv(fh, index=False)
    print("lines", len(o))


if __name__ == "__main__":
    main()
