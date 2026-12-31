"""別ルートの実験。観測専用 / READY通知不可 / 売買未使用。PREREG_dride105 の場面の取り直し(AI の仮の決め方)。
表 dride105_entries.csv の near_used が ○ でない行から、時刻順に同じ間隔で 72(K001〜K072)。表と入る所までの絵。勝ち負けは計算しない。
絵の作りは dride105_pics.draw のまま。2 倍に足りない回の倍率だけ小数 2 桁(切り捨て)で出す。
  python -B research_pdca/v9_maride/code/dride105k_pics.py pick
  python -B research_pdca/v9_maride/code/dride105k_pics.py 1 36"""
import math
import sys
from pathlib import Path
from types import SimpleNamespace

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import dride105_pics as g  # noqa: E402

sc, p, picture_gate = g.sc, g.p, g.picture_gate
OUT = g.SCRATCH / "dride105k"
NAME = "dride105_pick72.csv"


def headline(sg, entry, stop, target):
    ok, risk, gain, rr = picture_gate.check(sg, entry, stop, target)
    if ok:
        return picture_gate.headline(sg, entry, stop, target)
    return f"見送り(損切り {risk} / 利確 {gain} pips = {math.floor(rr * 100 + 1e-7) / 100:.2f}倍。2倍に足りない)"


g.picture_gate = SimpleNamespace(check=picture_gate.check, headline=headline)


def read(name):
    return pd.read_csv(sc.TAB / name, comment="#")


def pick():
    t = read(g.NAME)
    rest = t[t.near_used != "○"].reset_index(drop=True)
    assert list(rest.touch_utc) == sorted(rest.touch_utc)
    idx = np.round(np.linspace(0, len(rest) - 1, 72)).astype(int)
    assert len(set(idx)) == 72
    k = rest.iloc[idx].reset_index(drop=True).rename(columns={"name": "j_name"})
    k.insert(0, "name", [f"K{i + 1:03d}" for i in range(72)])
    with open(sc.TAB / NAME, "w", encoding="utf-8") as fh:
        fh.write("# experiment only / not traded / AI-assumed. PREREG_dride105. 72 of dride105_entries.csv (near_used x), equally spaced in time. j_name = row there. No win/loss or pips columns.\n")
        k.to_csv(fh, index=False)
    T = pd.to_datetime(k.touch_utc)
    c = k.C_judge.fillna("") != ""
    e = k[k.A_result == "入る"]
    print("from", len(rest), "| A", k.A_result.value_counts().to_dict(), "| C", int(c.sum()), "| days", T.dt.date.nunique(), "| min gap hours", round(T.diff().min().total_seconds() / 3600, 1), "| side", k.side.value_counts().to_dict())
    print("months", T.dt.strftime("%y-%m").value_counts().sort_index().to_dict())
    for letter, v in (("A", e), ("B", e), ("C", k[c])):
        x = v[f"{letter}_R_pips"].astype(float)
        print(letter, v[f"{letter}_judge"].value_counts().to_dict(), "stop med", x.median(), ">15", int((x > 15).sum()), "<3", list(v["name"][x < 3]), "max", x.max(), list(v["name"][x > 40]))
    print("edge>20", list(e["name"][e.entry_from_edge_pips > 20]), "| width>30", list(k["name"][k.width_pips > 30]), "| C names", list(k["name"][c]))


def pictures(first, last):
    g.load()
    q, m1, one = g.DATA["q"], g.DATA["m1"], g.DATA["one"]
    OUT.mkdir(parents=True, exist_ok=True)
    k = read(NAME)
    same = 0
    for row in k.iloc[first - 1:last].itertuples():
        x = q[q["name"] == row.j_name].iloc[0].copy()
        assert pd.Timestamp(row.touch_utc) == x.touch_utc and row.side == x.side
        x["name"] = row.name
        r, a, b, c = g.one_scene(x, m1, one)
        assert row.A_result == r["result"] and (a is None or (a["entry"], a["stop"]) == (row.A_entry, row.A_stop))
        assert c is None or (c["entry"], c["stop"]) == (float(row.C_entry), float(row.C_stop))
        E = a["entry_utc"] if a else c["entry_utc"] if c else r["end_utc"]
        cut_m1, cut_one = m1[m1.index < E], one[one.index < E]
        r2, a2, b2, c2 = g.one_scene(x, cut_m1, cut_one)  # 後の足を消して作り直す
        png = g.draw(x, r, a, b, c, cut_one)
        same += png == g.draw(x, r2, a2, b2, c2, cut_one) and all(p.norm(u) == p.norm(v) for u, v in ((a, a2), (b, b2), (c, c2)))
        (OUT / f"{row.name}.png").write_bytes(png)
    files = list(OUT.glob("K*.png"))
    print("cut test same", same, "/", last - first + 1, "| pictures", len(files), "max KB", max(f.stat().st_size for f in files) // 1000)


if __name__ == "__main__":
    if sys.argv[1] == "pick":
        pick()
    else:
        pictures(int(sys.argv[1]), int(sys.argv[2]))
