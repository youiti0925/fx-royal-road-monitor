"""別ルートの実験。観測専用 / READY通知不可 / 売買未使用。PREREG_dride106 の「直し」(AI の仮の決め方)。
L の 72 場面の取り直し:near_used ○ を除き、K001〜K072 のどの場面からも 24 時間より離れた行から、時刻順に同じ間隔で 72。
range24 は足が 12 時間分(720 本)より少なければ空。絵と列の作り方は dride106l_pics.py のまま。結果・勝ち負け・pips は計算しない。
  python -B research_pdca/v9_maride/code/dride106b_pics.py table
  python -B research_pdca/v9_maride/code/dride106b_pics.py pics 1 36"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import dride106l_pics as b  # noqa: E402  (絵は b.pictures。中の判定は scripts/picture_gate)

k, g, sc, H = b.k, b.g, b.sc, b.H
picture_gate = b.picture_gate


def add(t, one):
    got = [b.cols(one, row.side, pd.Timestamp(row.touch_utc)) for row in t.itertuples()]
    t["approach30"] = [v[0]["approach30"] for v in got]
    t["range24"] = [v[0]["range24"] if v[2] >= 720 else np.nan for v in got]


def table():
    m1, one, _hours = g.s104.b.data()
    t, kk = k.read(g.NAME), k.read(k.NAME)
    assert len(kk) == 72
    tk = pd.to_datetime(kk.touch_utc).to_numpy()
    near = np.array([np.abs(tk - v).min() / np.timedelta64(1, "h") for v in pd.to_datetime(t.touch_utc).to_numpy()])
    t["near_k_hours"] = near.round(2)
    rest = t[(t.near_used != "○") & (near > 24)].reset_index(drop=True)
    idx = np.round(np.linspace(0, len(rest) - 1, 72)).astype(int)
    assert len(set(idx)) == 72
    L = rest.iloc[idx].reset_index(drop=True).rename(columns={"name": "j_name"})
    L.insert(0, "name", [f"L{i + 1:03d}" for i in range(72)])
    L["near_k_hours"] = L.pop("near_k_hours")  # 一番後ろへ
    add(L, one)
    with open(sc.TAB / b.NAME, "w", encoding="utf-8") as fh:
        fh.write("# experiment only / not traded / AI-assumed. PREREG_dride106 amended. 72 rows more than 24h from every K scene (near_used x), equally spaced. approach30/range24 use bars before touch only. No win/loss or pips-result columns.\n")
        L.to_csv(fh, index=False)
    after = kk[["name", "side", "touch_utc"]].copy()
    add(after, one)
    with open(sc.TAB / "dride105_cols_after.csv", "w", encoding="utf-8") as fh:
        fh.write("# experiment only / AI-assumed. PREREG_dride106 columns added afterwards to K001-K072 (range24 empty if <12h of bars). No results.\n")
        after[["name", "approach30", "range24"]].to_csv(fh, index=False)
    T = pd.to_datetime(L.touch_utc)
    c = L.C_judge.fillna("") != ""
    print("rest", len(rest), "| L", L.touch_utc.iat[0], "to", L.touch_utc.iat[-1], "| days", T.dt.date.nunique(), "| min near_k", L.near_k_hours.min(), "| min gap between L (h)", round(T.diff().min().total_seconds() / 3600, 1))
    print("A", L.A_result.value_counts().to_dict(), "| C", int(c.sum()), "| side", L.side.value_counts().to_dict())
    for lab, v in (("L", L), ("K", after)):
        print(lab, "approach30", v.approach30.median(), "range24", v.range24.median(), "| range24 empty", list(v["name"][v.range24.isna()]))
    print("same UTC day as a K", int(T.dt.date.isin(set(pd.to_datetime(kk.touch_utc).dt.date)).sum()))
    # 後の足を消しても同じ値か
    same = sum(b.cols(one[one.index < pd.Timestamp(r.touch_utc)], r.side, pd.Timestamp(r.touch_utc))[0]["approach30"] == r.approach30 for r in L.itertuples())
    print("cut same", same, "/ 72")


if __name__ == "__main__":
    if sys.argv[1] == "table":
        table()
    else:
        b.pictures(int(sys.argv[2]), int(sys.argv[3]))
