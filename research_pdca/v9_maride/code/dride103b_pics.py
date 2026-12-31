"""別ルートの実験。観測専用 / READY通知不可 / 売買未使用。決まりは research_pdca/v9_maride/PREREG_dride103.md の「直し」(AI の仮の決め方)。
dride103 の場面のうち、開いた絵に後の動きが写っていない物から、同じ間隔の 48(F001〜F048)。絵の描き方と入り方は dride103_pics と同じ。勝ち負け・pips の結果は計算しない。
  python -B research_pdca/v9_maride/code/dride103b_pics.py pool        写り込みの無い場面を数えて控える(時間で止まったらもう一度)
  python -B research_pdca/v9_maride/code/dride103b_pics.py 最初 最後   表(最初=0 の時)と絵"""
import pickle
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import dride103_pics as p  # noqa: E402

sc, H = p.sc, p.sc.H
DOC = sc.ROOT / "docs/research/v9_maride/dride103b"
SCRATCH = Path("/tmp/claude-0/s/297670254253/scratchpad")
REVEAL = SCRATCH / "dride103b_reveal"
CACHE = SCRATCH / "dride103b_pool.pkl"


def data():
    m1, _ = sc.load()
    assert m1.index.max() < sc.END
    one = sc.side_px(m1, "BUY")  # Bid
    return m1, one, one.Close.resample("60min").last().dropna().index


def first_bar(hours, s):
    """時刻 s で終わる 1時間足 96 本の絵の、一番古い足(1 本ぶん多めに見る)。"""
    return hours[max(hours.searchsorted(s) - 97, 0)]


def opened():
    """開いた絵の場面の時刻: dride93〜101 と、作りの確かめに開いた E001〜E006。"""
    e = pd.read_csv(sc.TAB / "dride103_entries.csv", comment="#", usecols=["name", "touch_utc"], parse_dates=["touch_utc"])
    return list(p.seen_all()) + list(e.touch_utc[e.name <= "E006"])


def scenes():
    b = pd.read_csv(sc.TAB / "dride103_scenes_bid.csv", comment="#", parse_dates=["touch_utc", "gone_utc"])
    return b[(b.state == "触れ") & b.after_gap.isna()].sort_values(["touch_utc", "wave"]).reset_index(drop=True)


def pool():
    t0 = time.time()
    m1, one, hours = data()
    old, u = opened(), scenes()
    got = pickle.loads(CACHE.read_bytes()) if CACHE.exists() else {}
    for i, x in u.iterrows():
        if i in got:
            continue
        if time.time() - t0 > 100:
            break
        t = x.touch_utc
        got[i] = None
        if any(abs(t - s) <= 8 * H for s in old):
            continue
        a_, z_ = m1.index.searchsorted([t - 45 * 24 * H, t + 6 * H])
        q = x.copy()
        q["name"] = "x"
        r, a, _b, _c = p.p98.work(q, m1.iloc[a_:z_], one.iloc[a_:z_])
        E = a["entry_utc"] if a else r["end_utc"]
        if not any(s > t and first_bar(hours, s) < E + 4 * H for s in old):
            got[i] = E
    CACHE.write_bytes(pickle.dumps(got))
    print("checked", len(got), "/", len(u), "clean", sum(v is not None for v in got.values()))


def pick():
    u = scenes()
    got = pickle.loads(CACHE.read_bytes())
    assert len(got) == len(u)
    _m1, _one, hours = data()
    keys = [i for i in range(len(u)) if got[i] is not None]
    v = u.loc[keys].reset_index(drop=True)
    E = [got[i] for i in keys]
    idx = np.round(np.linspace(0, len(v) - 1, 48)).astype(int)
    near = lambda j, ch: j in ch or any(abs(v.touch_utc.iat[j] - v.touch_utc.iat[k]) <= 8 * H for k in ch)
    leak = lambda j, ch: any(first_bar(hours, E[max(j, k)]) < E[min(j, k)] + 4 * H for k in ch)
    ch, moved, kept = [], 0, 0
    for n, i in enumerate(idx):
        start = max(int(i), ch[-1] + 1 if ch else 0)
        stop = int(idx[n + 1]) if n + 1 < len(idx) else len(v)
        clean = next((j for j in range(start, stop) if not near(j, ch) and not leak(j, ch)), None)
        j = clean
        if j is None:  # ずらしても無い: 8時間だけ守って次の場面
            j = next((j for j in range(start, len(v)) if not near(j, ch)), None)
            kept += 1
        if j is None:
            j = next(j for j in range(int(i), -1, -1) if not near(j, ch))
        moved += j != int(i)
        ch.append(j)
    order = sorted(ch)
    q = v.iloc[order].reset_index(drop=True)
    q["name"] = [f"F{i + 1:03d}" for i in range(48)]
    ee = [E[j] for j in order]
    pairs = [(q.name[0] if False else q["name"].iat[a], q["name"].iat[b]) for a in range(48) for b in range(a + 1, 48) if first_bar(hours, ee[b]) < ee[a] + 4 * H]
    old = opened()
    bad_old = sum(any(s > t and first_bar(hours, s) < e + 4 * H for s in old) or any(abs(s - t) <= 8 * H for s in old) for t, e in zip(q.touch_utc, ee))
    print("pool", len(v), "| moved", moved, "| no clean slot", kept, "| leak from opened pictures", bad_old, "| pairs among F", len(pairs), "| scenes leaked-into by a later F", len({a for a, _ in pairs}))
    print("pairs", pairs)
    return q, ee


def table(q, done, one, m1):
    real = sc.TAB
    sc.TAB = SCRATCH  # 同じ作りの表をいったん作業用の場所に出す
    try:
        p.table(q, done, one, m1)
        t = pd.read_csv(SCRATCH / "dride103_entries.csv", comment="#")
    finally:
        sc.TAB = real
    entry = t.A_result == "入る"
    d = np.where(t.side == "買い", t.A_entry - t.band_hi, t.band_lo - t.A_entry) * 100
    t["entry_from_edge_pips"] = pd.Series(d).round(1).where(entry)
    t["band_crossed_4d"] = (t.crossed_4d + t.crossed_against_4d).where(entry).astype("Int64")
    with open(sc.TAB / "dride103b_entries.csv", "w", encoding="utf-8") as fh:
        fh.write("# experiment only / not traded / AI-assumed. PREREG_dride103 amendment. 48 scenes F001-F048 not visible in opened pictures. No win/loss or pips columns.\n")
        t.to_csv(fh, index=False)
    e = t[entry]
    print("A", t.A_result.value_counts().to_dict(), "| judge", e.A_judge.value_counts().to_dict(), "| stop median", e.A_R_pips.median(), "| side", t.side.value_counts().to_dict())
    print("width median", t.width_pips.median(), "| from edge median", e.entry_from_edge_pips.median(), ">5", int((e.entry_from_edge_pips > 5).sum()), ">10", int((e.entry_from_edge_pips > 10).sum()),
          "| crossed_4d median", e.band_crossed_4d.median(), "| minutes gone->touch >4days", int((t.hours_away > 96).sum()), "| stop<3", int((e.A_R_pips < 3).sum()))


def main():
    lo, hi = int(sys.argv[1]), int(sys.argv[2])
    q, ee = pick()
    m1, one, _ = data()
    done = [p.p98.work(x, m1, one) for _, x in q.iterrows()]
    assert [a["entry_utc"] if a else r["end_utc"] for r, a, _b, _c in done] == ee
    if lo == 0:
        table(q, done, one, m1)
    DOC.mkdir(parents=True, exist_ok=True)
    REVEAL.mkdir(parents=True, exist_ok=True)
    same = 0
    for i in range(lo, min(hi, len(q))):
        x, (r, a, _again, _c) = q.iloc[i], done[i]
        cut_m1, cut_one = m1[m1.index < ee[i]], one[one.index < ee[i]]
        r2, a2, _b2, _c2 = p.p98.work(x, cut_m1, cut_one)  # 後の足を消して作り直す
        png = p.draw(x, r, a, cut_one, True)
        same += png == p.draw(x, r2, a2, cut_one, True) and p.norm(a) == p.norm(a2) and r["result"] == r2["result"]
        (DOC / f"{x['name']}.png").write_bytes(png)
        (REVEAL / f"{x['name']}.png").write_bytes(p.draw(x, r, a, one, False))
    print("cut test same", same, "/", min(hi, len(q)) - lo, "| pictures", len(list(DOC.glob("F*.png"))), "reveal", len(list(REVEAL.glob("F*.png"))),
          "max KB", max(f.stat().st_size for f in DOC.glob("F*.png")) // 1000)


if __name__ == "__main__":
    if sys.argv[1] == "pool":
        pool()
    else:
        main()
