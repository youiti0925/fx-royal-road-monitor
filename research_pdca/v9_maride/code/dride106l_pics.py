"""別ルートの実験。観測専用 / READY通知不可 / 売買未使用。決まりは research_pdca/v9_maride/PREREG_dride106.md(AI の仮の決め方)。
L001〜L072:dride105 の表から K の 72 と near_used ○ を除いた残りを、時刻順に同じ間隔で 72。列 approach30・range24 を足した表と、入る所までの絵。
dride105 の K の 72 にも同じ 2 列を付けた表を別に出す。入った後の値動き・勝ち負け・pips は計算しない。絵の作りは dride105k_pics.py と同じ。
  approach30 = 触れた分より前の 30 分の 1 分足(Bid)で、最初の始値から最後の終値まで帯の方へ進んだ pips(離れた時はマイナス)。
  range24    = 触れた分より前の 24 時間(時計の時間。週末は足が無い)の Bid の高値 − 安値 pips。
  python -B research_pdca/v9_maride/code/dride106l_pics.py table
  python -B research_pdca/v9_maride/code/dride106l_pics.py pics 1 6"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import dride105k_pics as k  # noqa: E402  (scripts/picture_gate と、見送りの倍率を小数 2 桁にする差し替え)

g, sc, p, H, M = k.g, k.sc, k.p, k.g.H, k.g.M
picture_gate = g.picture_gate  # draw の中の判定はこれを通る
DOC = sc.ROOT / "docs/research/v9_maride/dride106"
NAME = "dride106_pick72.csv"


def cols(one, x_side, T):
    sg = 1 if x_side == "買い" else -1
    a = one[(one.index >= T - 30 * M) & (one.index < T)]
    d = one[(one.index >= T - 24 * H) & (one.index < T)]
    return dict(approach30=np.nan if a.empty else round(float(sg * (a.Open.iat[0] - a.Close.iat[-1])) * 100, 1),
                range24=np.nan if d.empty else round(float(d.High.max() - d.Low.min()) * 100, 1)), len(a), len(d)


def add(t, one):
    got = [cols(one, row.side, pd.Timestamp(row.touch_utc)) for row in t.itertuples()]
    t["approach30"] = [v[0]["approach30"] for v in got]
    t["range24"] = [v[0]["range24"] for v in got]
    return got


def table():
    m1, one, _hours = g.s104.b.data()
    t = k.read(g.NAME)
    kk = k.read(k.NAME)
    assert len(kk) == 72
    rest = t[(t.near_used != "○") & ~t["name"].isin(kk.j_name)].reset_index(drop=True)
    idx = np.round(np.linspace(0, len(rest) - 1, 72)).astype(int)
    assert len(set(idx)) == 72
    L = rest.iloc[idx].reset_index(drop=True).rename(columns={"name": "j_name"})
    L.insert(0, "name", [f"L{i + 1:03d}" for i in range(72)])
    got = add(L, one)
    with open(sc.TAB / NAME, "w", encoding="utf-8") as fh:
        fh.write("# experiment only / not traded / AI-assumed. PREREG_dride106. 72 of the rest (not K, near_used x), equally spaced. approach30/range24 use bars before touch only. No win/loss or pips-result columns.\n")
        L.to_csv(fh, index=False)
    after = kk[["name", "side", "touch_utc"]].copy()
    add(after, one)
    with open(sc.TAB / "dride105_cols_after.csv", "w", encoding="utf-8") as fh:
        fh.write("# experiment only / AI-assumed. PREREG_dride106 columns added afterwards to K001-K072. No results.\n")
        after[["name", "approach30", "range24"]].to_csv(fh, index=False)
    # 後の足を消しても同じ値か
    same = sum(cols(one[one.index < pd.Timestamp(r.touch_utc)], r.side, pd.Timestamp(r.touch_utc))[0] == dict(approach30=r.approach30, range24=r.range24) for r in L.itertuples())
    T, TK = pd.to_datetime(L.touch_utc), pd.to_datetime(kk.touch_utc)
    gap = np.array([(TK - v).abs().min().total_seconds() / 3600 for v in T])
    nearest = [int((TK - v).abs().idxmin()) for v in T]
    c = L.C_judge.fillna("") != ""
    print("rest", len(rest), "| L", L.touch_utc.iat[0], "to", L.touch_utc.iat[-1], "| A", L.A_result.value_counts().to_dict(), "| C", int(c.sum()), "| side", L.side.value_counts().to_dict())
    print("median L approach30", L.approach30.median(), "range24", L.range24.median(), "| K approach30", after.approach30.median(), "range24", after.range24.median(), "| cut same", same, "/ 72")
    print("nan", int(L.approach30.isna().sum()), int(L.range24.isna().sum()), "| short 24h data (<12h)", list(L["name"][[v[2] < 720 for v in got]]), "| 30m bars<30", sum(v[1] < 30 for v in got))
    print("hours to nearest K: median", round(float(np.median(gap)), 2), "| <=8h", int((gap <= 8).sum()), "<=24h", int((gap <= 24).sum()), "| same touch minute", int((gap == 0).sum()))
    ent = L[L.A_result == "入る"]
    ke = kk[kk.A_result == "入る"]
    print("same entry time+side as a K", int(sum(((ke.A_entry_utc == r.A_entry_utc) & (ke.side == r.side)).any() for r in ent.itertuples())), "of", len(ent))
    days = T.dt.date
    print("same UTC day as a K", int(days.isin(set(TK.dt.date)).sum()), "| days", days.nunique(), "| judges A", ent.A_judge.value_counts().to_dict(), "B", ent.B_judge.value_counts().to_dict())


def pictures(first, last):
    g.load()
    q, m1, one = g.DATA["q"], g.DATA["m1"], g.DATA["one"]
    DOC.mkdir(parents=True, exist_ok=True)
    L = k.read(NAME)
    same = 0
    for row in L.iloc[first - 1:last].itertuples():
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
        (DOC / f"{row.name}.png").write_bytes(png)
    files = list(DOC.glob("L*.png"))
    print("cut test same", same, "/", last - first + 1, "| pictures", len(files), "max KB", max(f.stat().st_size for f in files) // 1000)


if __name__ == "__main__":
    if sys.argv[1] == "table":
        table()
    else:
        pictures(int(sys.argv[2]), int(sys.argv[3]))
