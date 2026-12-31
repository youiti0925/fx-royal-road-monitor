"""別ルートの実験。観測専用 / READY通知不可 / 売買未使用。PREREG_dride104.md の「直し」(AI の仮の決め方)。
開いた絵に写り込まない場面から時刻順に同じ間隔で 48(G001〜G048。互いの写り込みは許す。H の前後 8 時間は除く)。
表(sees_prev の列を足す)と、入る所までの絵。結果の絵は作らない。勝ち負け・pips は計算しない。
  python -B research_pdca/v9_maride/code/dride104b_pics.py table   / そのあと 0 24 と 24 48
注意:dride104_pics.py をもう一度動かすと dride104_entries.csv が 30 場面の表で上書きされる。"""
import pickle
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import dride104_pics as p104  # noqa: E402

s, sc, H = p104.s104, p104.sc, p104.s104.H
DOC = sc.ROOT / "docs/research/v9_maride/dride104"
CACHE = p104.SCRATCH / "dride104b.pkl"
NAME = "dride104_entries.csv"


def pool(m1, one, hours):
    """dride104_scenes.pick_g の前半と同じ(開いた絵に写り込まない場面)。"""
    old, u = s.opened(), s.b.scenes()
    out = []
    for _, x in u.iterrows():
        T = x.touch_utc
        if any(abs(T - t) <= 8 * H for t in old) or any(t > T and s.leaks(t, T, hours) for t in old):
            continue
        r, a, E = s.work(x, m1, one)
        if not any(t > T and s.leaks(t, E, hours) for t in old):
            out.append((x, r, a, E))
    return sorted(out, key=lambda v: (v[0].touch_utc, v[0].wave)), len(old)


def make_table():
    m1, one, hours = s.b.data()
    got, n_old = pool(m1, one, hours)
    h = pd.read_csv(sc.TAB / "dride104_build_entries.csv", comment="#", usecols=["name", "touch_utc"], parse_dates=["touch_utc"])
    rest = [v for v in got if not any(abs(v[0].touch_utc - t) <= 8 * H for t in h.touch_utc)]
    idx = np.round(np.linspace(0, len(rest) - 1, 48)).astype(int)
    assert len(set(idx)) == 48
    picked = [rest[i] for i in idx]
    q = pd.DataFrame([v[0] for v in picked]).reset_index(drop=True)
    q["name"] = [f"G{i + 1:03d}" for i in range(48)]
    done = [(r, a, None, None) for _x, r, a, _E in picked]
    bs = [p104.form_b(x, one, d[1]) for (_, x), d in zip(q.iterrows(), done)]
    t = p104.table(q, done, bs, one, m1, NAME, "G001-G048 (amendment): not visible in opened pictures; may show each other. Answer in number order.")
    E = [v[3] for v in picked]
    prev = [[i for i in range(j) if E[j] > E[i] and s.leaks(E[j], E[i], hours)] for j in range(48)]
    t["sees_prev"] = ["○" if v else "×" for v in prev]
    head = (sc.TAB / NAME).read_text(encoding="utf-8").split("\n", 1)[0]
    with open(sc.TAB / NAME, "w", encoding="utf-8") as fh:
        fh.write(head + "\n")
        t.to_csv(fh, index=False)
    CACHE.write_bytes(pickle.dumps((q, done, bs)))
    # 確かめ(結果は見ない)
    later = sum(any(E[i] > E[j] and s.leaks(E[i], E[j], hours) for j in range(i + 1, 48)) for i in range(48))
    T = q.touch_utc
    print("opened", n_old, "pool", len(got), "after H", len(rest), "| picked days", T.dt.date.nunique(), "| earlier number shows later one", later)
    print("sees_prev ○", int((t.sees_prev == "○").sum()), "| of which entered prev", sum(any(done[i][1] is not None for i in v) for v in prev),
          "| within 8h of previous", int((T.diff() <= 8 * H).sum()), [f"{q['name'].iat[i]}" for i in np.flatnonzero((T.diff() <= 8 * H).to_numpy())])
    ent = t[t.A_result == "入る"]
    print("same entry time+side", list(ent[ent.duplicated(["A_entry_utc", "side"], keep=False)]["name"]))
    print("edge>20", list(ent[ent.entry_from_edge_pips > 20]["name"]), "| A stop<3", list(ent[ent.A_R_pips.astype(float) < 3]["name"]),
          "| B stop>30", [(n, v) for n, v in zip(ent["name"], ent.B_R_pips) if float(v) > 30], "| width>30", list(t[t.width_pips > 30]["name"]))
    print("見送り", list(ent[(ent.A_judge == "見送り") | (ent.B_judge == "見送り")]["name"]), "| touch", T.min(), T.max())


def pictures(lo, hi):
    m1, one, hours = s.b.data()
    q, done, bs = pickle.loads(CACHE.read_bytes())
    DOC.mkdir(parents=True, exist_ok=True)
    same = 0
    for i in range(lo, hi):
        x, (r, a, _b, _c), v = q.iloc[i], done[i], bs[i]
        E = a["entry_utc"] if a else r["end_utc"]
        cut_m1, cut_one = m1[m1.index < E], one[one.index < E]
        r2, a2, _E = s.work(x, cut_m1, cut_one)  # 後の足を消して作り直す
        png = p104.draw(x, r, a, v, cut_one)
        v2 = p104.form_b(x, cut_one, a2)
        same += png == p104.draw(x, r2, a2, v2, cut_one) and p104.p.norm(a) == p104.p.norm(a2) and p104.p.norm(v) == p104.p.norm(v2)
        (DOC / f"{x['name']}.png").write_bytes(png)
    print("cut test same", same, "/", hi - lo, "| pictures", len(list(DOC.glob("*.png"))), "max KB", max(f.stat().st_size for f in DOC.glob("*.png")) // 1000)


if __name__ == "__main__":
    if sys.argv[1] == "table":
        make_table()
    else:
        pictures(int(sys.argv[1]), int(sys.argv[2]))
