"""別ルートの実験。観測専用 / READY通知不可 / 売買未使用。決まりは PREREG_dride107(AI の仮の決め方)。
M001〜M144:dride105 の表から near_used ○ を除き、K・L のどの場面からも 24 時間より離れた行を、時刻順に同じ間隔で 144。
表と、入る所までの絵だけ。結果・勝ち負け・pips は計算しない。絵と列の作りは dride106l_pics.py・dride106b_pics.py のまま(判定は scripts/picture_gate)。
  trend72   = 触れた分の時計 72 時間前(その時刻以前で一番近い 1 分足)の Bid 終値から、触れる直前の Bid 終値まで、入る向きへ進んだ pips。
  event_min = 形 A の入る時刻(入らない場面は触れた時刻)から、次の発表(news_surprise/data/events.csv の全種類。ny_time はニューヨーク時間)までの分。
  near_k_hours は、この表では K と L の両方の中で一番近い場面までの時間。
  python -B research_pdca/v9_maride/code/dride107_pics.py table
  python -B research_pdca/v9_maride/code/dride107_pics.py pics 1 6"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import dride106l_pics as b  # noqa: E402

k, g, sc, p, H, M = b.k, b.g, b.sc, b.p, b.H, b.M
picture_gate = b.picture_gate  # draw の中の判定はこれを通る
DOC = sc.ROOT / "docs/research/v9_maride/dride107"
NAME = "dride107_pick.csv"


def trend72(one, side, T):
    now, past = one[one.index < T], one[one.index <= T - 72 * H]
    if now.empty or past.empty:
        return np.nan
    return round(float((1 if side == "買い" else -1) * (now.Close.iat[-1] - past.Close.iat[-1])) * 100, 1)


def events():
    e = pd.read_csv(sc.ROOT / "research_pdca/news_surprise/data/events.csv")
    t = pd.to_datetime(e.date + " " + e.ny_time).dt.tz_localize("America/New_York").dt.tz_convert("UTC").dt.tz_localize(None)
    return e.assign(utc=t).sort_values("utc").reset_index(drop=True)


def table():
    m1, one, _hours = g.s104.b.data()
    t = k.read(g.NAME)
    used = pd.concat([k.read(k.NAME), k.read(b.NAME)])
    assert len(used) == 144
    tu = pd.to_datetime(used.touch_utc).to_numpy()
    near = np.array([np.abs(tu - v).min() / np.timedelta64(1, "h") for v in pd.to_datetime(t.touch_utc).to_numpy()])
    t["near_k_hours"] = near.round(2)
    rest = t[(t.near_used != "○") & (near > 24)].reset_index(drop=True)
    idx = np.round(np.linspace(0, len(rest) - 1, min(144, len(rest)))).astype(int)
    assert len(set(idx)) == len(idx)
    m = rest.iloc[idx].reset_index(drop=True).rename(columns={"name": "j_name"})
    m.insert(0, "name", [f"M{i + 1:03d}" for i in range(len(m))])
    m["near_k_hours"] = m.pop("near_k_hours")
    got = [b.cols(one, r.side, pd.Timestamp(r.touch_utc)) for r in m.itertuples()]
    m["approach30"] = [v[0]["approach30"] for v in got]
    m["range24"] = [v[0]["range24"] if v[2] >= 720 else np.nan for v in got]
    m["trend72"] = [trend72(one, r.side, pd.Timestamp(r.touch_utc)) for r in m.itertuples()]
    ev, mins, kinds = events(), [], []
    for r in m.itertuples():
        at = pd.Timestamp(r.A_entry_utc) if r.A_result == "入る" else pd.Timestamp(r.touch_utc)
        nx = ev[ev.utc >= at]
        mins.append("" if nx.empty else int((nx.utc.iat[0] - at).total_seconds() // 60))
        kinds.append("" if nx.empty else "+".join(sorted(set(nx.kind[nx.utc == nx.utc.iat[0]]))))
    m["event_min"], m["event_kind"] = mins, kinds
    with open(sc.TAB / NAME, "w", encoding="utf-8") as fh:
        fh.write("# experiment only / not traded / AI-assumed. PREREG_dride107. Rows more than 24h from every K and L scene (near_used x), equally spaced. near_k_hours = nearest K or L. All columns use bars before entry only (event_min uses the published release schedule). No win/loss or pips-result columns.\n")
        m.to_csv(fh, index=False)
    T = pd.to_datetime(m.touch_utc)
    c = m.C_judge.fillna("") != ""
    print("rest", len(rest), "| picked", len(m), m.touch_utc.iat[0], "to", m.touch_utc.iat[-1], "| days", T.dt.date.nunique(), "| min near K/L h", m.near_k_hours.min(), "| min gap between M h", round(T.diff().min().total_seconds() / 3600, 1))
    print("A", m.A_result.value_counts().to_dict(), "| C", int(c.sum()), "| side", m.side.value_counts().to_dict(), "| judges", m.A_judge[m.A_result == "入る"].value_counts().to_dict())
    print("median approach30", m.approach30.median(), "range24", m.range24.median(), "trend72", m.trend72.median(), "event_min", pd.to_numeric(m.event_min).median(), "entry_from_edge", m.entry_from_edge_pips.median())
    print("empty approach30", int(m.approach30.isna().sum()), "range24", int(m.range24.isna().sum()), "trend72", int(m.trend72.isna().sum()), "event", int((m.event_min.astype(str) == "").sum()))
    print("swing", m.swing_with.value_counts().to_dict(), "| trend72 +", int((m.trend72 > 0).sum()), "-", int((m.trend72 < 0).sum()), "| event<=60", int((pd.to_numeric(m.event_min) <= 60).sum()), "| near&fast (edge<=5, ap>=10.15)", int(((m.entry_from_edge_pips <= 5) & (m.approach30 >= 10.15)).sum()))
    # 触れた分より後を切っても同じ値か
    same = 0
    for r in m.itertuples():
        T0 = pd.Timestamp(r.touch_utc)
        cut = one[one.index < T0]
        v = b.cols(cut, r.side, T0)
        u = (v[0]["approach30"], v[0]["range24"] if v[2] >= 720 else np.nan, trend72(cut, r.side, T0))
        same += all((x == y) or (pd.isna(x) and pd.isna(y)) for x, y in zip(u, (r.approach30, r.range24, r.trend72)))
    print("cut same", same, "/", len(m))
    stale = [(T0 - 72 * H - one.index[one.index <= T0 - 72 * H][-1]).total_seconds() / 3600 for T0 in T]
    print("72h base bar older than 1h (weekend/holiday)", int(sum(v > 1 for v in stale)), "max h", round(max(stale), 1))


def pictures(first, last):
    g.load()
    q, m1, one = g.DATA["q"], g.DATA["m1"], g.DATA["one"]
    assert m1.index.max() < sc.END
    DOC.mkdir(parents=True, exist_ok=True)
    m = k.read(NAME)
    same = 0
    rows = m.iloc[first - 1:last]
    for row in rows.itertuples():
        x = q[q["name"] == row.j_name].iloc[0].copy()
        assert pd.Timestamp(row.touch_utc) == x.touch_utc and row.side == x.side
        x["name"] = row.name
        r, a, bb, c = g.one_scene(x, m1, one)
        assert row.A_result == r["result"] and (a is None or (a["entry"], a["stop"]) == (row.A_entry, row.A_stop))
        assert c is None or (c["entry"], c["stop"]) == (float(row.C_entry), float(row.C_stop))
        E = a["entry_utc"] if a else c["entry_utc"] if c else r["end_utc"]
        cut_m1, cut_one = m1[m1.index < E], one[one.index < E]
        r2, a2, b2, c2 = g.one_scene(x, cut_m1, cut_one)  # 後の足を消して作り直す
        png = g.draw(x, r, a, bb, c, cut_one)
        same += png == g.draw(x, r2, a2, b2, c2, cut_one) and all(p.norm(u) == p.norm(v) for u, v in ((a, a2), (bb, b2), (c, c2)))
        (DOC / f"{row.name}.png").write_bytes(png)
    files = list(DOC.glob("M*.png"))
    print("cut test same", same, "/", len(rows), "| pictures", len(files), "max KB", max(f.stat().st_size for f in files) // 1000)


if __name__ == "__main__":
    if sys.argv[1] == "table":
        table()
    else:
        pictures(int(sys.argv[2]), int(sys.argv[3]))
