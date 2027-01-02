"""別ルートの実験。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮の決め方。
dride97 の B019〜B024 だけを差し替える(B001〜B018 の絵と表の行は変えない)。結果は計算しない。絵 B は開かない。
除く: 後 7 日以内に、前に開いた絵(dride93 Z・94 W・95 V・96 U)の場面がある物、B001〜B018 の前後 7 日。前の除外(空き・前後 8 時間)はそのまま。
注意: dride97_pics.py をもう一度回すと B019〜B024 が前の場面に戻る。
  python -B research_pdca/v9_maride/code/dride97_swap.py"""
import io
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import dride60_scenes as sc  # noqa: E402
import dride97_pics as p  # noqa: E402

DAY = 24 * sc.H


def opened_times():
    def read(name, col):
        d = pd.read_csv(sc.TAB / name, comment="#")
        d = d[d["name"].notna()] if name != "dride96_entries.csv" else d
        if name in ("dride93_scenes.csv", "dride94_scenes.csv"):
            d = d[d["name"].isin([f"{'Z' if '93' in name else 'W'}{i:03d}" for i in range(1, 7)])]  # 描いたのは 6 枚
        return list(pd.to_datetime(d[col])), len(d)
    out, n = [], []
    for name, col in (("dride93_scenes.csv", "time_utc"), ("dride94_scenes.csv", "touch_utc"), ("dride95_scenes.csv", "touch_utc"), ("dride96_entries.csv", "touch_utc")):
        t, k = read(name, col)
        out += t
        n.append(k)
    assert n == [6, 6, 24, 24], n
    return sorted(out)


def main():
    path = sc.TAB / "dride97_entries.csv"
    lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
    old = pd.read_csv(path, comment="#", parse_dates=["touch_utc"])
    keep = old.iloc[:18]
    assert list(keep["name"]) == [f"B{i:03d}" for i in range(1, 19)]
    opened = opened_times()
    later = lambda t: any(t < s <= t + 7 * DAY for s in opened)
    q0, seen, _ = p.pick()
    b = p.seen_times()[1]
    base = b[(b.group == "確かめる組") & b.after_gap.isna()]
    a = base[~base.touch_utc.apply(lambda t: any(abs(t - s) <= 8 * sc.H for s in seen))]
    c = a[~a.touch_utc.apply(later)]
    pool = c[~c.touch_utc.apply(lambda t: any(abs(t - s) <= 7 * DAY for s in keep.touch_utc))].sort_values(["touch_utc", "wave"])
    q = pool.iloc[np.round(np.linspace(0, len(pool) - 1, 6)).astype(int)].reset_index(drop=True)
    q["name"] = [f"B{i:03d}" for i in range(19, 25)]
    m1, _ = sc.load()
    assert m1.index.max() < sc.END
    one = sc.side_px(m1, "BUY")  # Bid
    assert float((one.Close - m1.BidClose).abs().max()) == 0.0
    rows, ok = [], 0
    for _, x in q.iterrows():
        r = p.work(x, m1, one)
        E = r["end_utc"]
        ok += repr(sorted(p.work(x, m1[m1.index < E], one[one.index < E]).items())) == repr(sorted(r.items()))
        rows.append({**r, **p.extra(x, r, one), "decided_utc": E})
        p.draw(x, r, one[one.index < E], True, p.DOC)
        p.draw(x, r, one, False, p.REVEAL)
    new = pd.DataFrame(rows).reindex(columns=old.columns)
    for col in ("minutes", "run60_bars", "minutes_in_band"):
        new[col] = new[col].astype("Int64")
    buf = io.StringIO()
    new.to_csv(buf, index=False, header=False)
    head = 2  # 説明の行と列の名前
    path.write_text("".join(lines[:head + 18]) + buf.getvalue(), encoding="utf-8")
    again = pd.read_csv(path, comment="#", parse_dates=["touch_utc"])
    assert len(again) == 24 and path.read_text(encoding="utf-8").splitlines(keepends=True)[:head + 18] == lines[:head + 18]
    print("base (check, no gap)", len(base), "| after 8h", len(a), "(removed", len(base) - len(a), ")| 7day-opened removed", len(a) - len(c), "| near B001-018 removed", len(c) - len(pool), "| left", len(pool))
    for _, x in q.iterrows():
        print(x["name"], f"{x.touch_utc:%Y-%m-%d %H:%M} UTC")
    print("cut test same", ok, "/ 6 | B001-018 hit by 7day rule:", [r["name"] for _, r in keep.iterrows() if later(r.touch_utc)])
    t = again.touch_utc.sort_values()
    print("new six hit by rule", sum(later(x) for x in q.touch_utc), "| min gap days among all 24", round(t.diff().min() / DAY, 1))


if __name__ == "__main__":
    main()
