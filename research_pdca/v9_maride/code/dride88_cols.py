"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。列の決まりも数字も全部 AI の仮の決め方(止める条件ではない)。
a の入りごとに、入る時刻より前の足だけで ○× の列を作る。結果の列は入れない。
  python -B research_pdca/v9_maride/code/dride88_cols.py"""
import math
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import dride60_scenes as sc  # noqa: E402

PIP, H, EPS = sc.PIP, sc.H, sc.EPS
NOTE = """# experiment only / not traded / AI-assumed. NO outcome columns. Columns are labels, not stop rules. set 87 = dride87 entry a (short box), 72 / 80 = the 152 seen a entries (names T.. / V..).
# Only data before in_utc (the entry 5m close = in_price). pips "+" = trade direction. 60m bars = those before the signal 60m bar: ext120 / ext72 = BUY highest Bid high, SELL lowest Ask low of the last 120 / 72; n120 / n72 = bars really available (data starts 2022-02-11).
# c_back: past_pips<=0. c_wide: R>=30. c_ceil: 0<ext120_dist<=R. c_new72: ext72_dist<=0. c_round: round_dist<=R. rng72 / pos72 from the 72 bars (pos 0 = low end, 1 = high end, same for both sides)."""
FLAGS = ["c_back", "c_wide", "c_ceil", "c_new72", "c_round"]


def entries():
    """-> a の入り(結果なし)。"""
    a = pd.read_csv(sc.TAB / "dride87_a.csv", comment="#", parse_dates=["signal_utc", "in_utc"])
    a = a[a.state == "置ける"].assign(set="87")
    t = pd.read_csv(sc.TAB / "dride82_trades.csv", comment="#", usecols=["name", "side", "in_utc", "src"], parse_dates=["in_utc"])
    assert len(t) == 152
    d = pd.read_csv(sc.TAB / "dride77_scenes.csv", comment="#", parse_dates=["signal_utc", "in_utc"])
    k = pd.read_csv(sc.TAB / "dride77_key.csv", comment="#", parse_dates=["in_utc"])[["name", "side", "in_utc"]]
    v = pd.read_csv(sc.TAB / "dride80_scenes.csv", comment="#", parse_dates=["signal_utc", "in_utc"])
    cols = ["name", "side", "in_utc", "signal_utc", "in_price", "stop", "line"]
    seen = []
    for src, table in ((72, d.merge(k, on=["side", "in_utc"], validate="one_to_one")), (80, v)):
        x = t[t.src == src].merge(table[cols], on=["name", "side", "in_utc"], validate="one_to_one")
        assert len(x) == {72: 77, 80: 75}[src]
        seen.append(x.assign(set=str(src)))
    s = pd.concat(seen)
    chk = pd.read_csv(sc.TAB / "dride82_trades.csv", comment="#", usecols=["name", "a_in_price", "a_stop"]).dropna()
    m = chk.merge(s[["name", "in_price", "stop"]], on="name", validate="one_to_one")
    assert len(m) == 89 and np.allclose(m.a_in_price, m.in_price) and np.allclose(m.a_stop, m.stop)
    keep = ["set"] + cols
    out = pd.concat([a[keep], s[keep]]).reset_index(drop=True)
    assert len(out) == 47 + 152
    return out


def cols_of(q, h1):
    """h1: q の向きの 60 分足。合図の足より前だけを使う。"""
    sg = 1 if q.side == "BUY" else -1
    price = q.in_price
    R = round(sg * (price - q.stop) / PIP, 1)
    past = round(sg * (price - q.line) / PIP, 1) + 0.0
    before = h1.iloc[:h1.index.searchsorted(q.signal_utc - H)]
    row = dict(set=q.set, name=q.name_, side=q.side, in_utc=q.in_utc, in_price=price, stop=q.stop, R_pips=R, line=q.line, past_pips=past, past_over_R=round(past / R, 2))
    for n in (120, 72):
        w = before.iloc[-n:]
        ext = float(w.High.max() if sg > 0 else w.Low.min())
        row[f"ext{n}"] = round(ext, 3)
        row[f"ext{n}_dist_pips"] = round(sg * (ext - price) / PIP, 1) + 0.0
        row[f"n{n}"] = len(w)
    w = before.iloc[-72:]
    hi, lo = float(w.High.max()), float(w.Low.min())
    level = math.floor(price + 1e-9) + 1 if sg > 0 else math.ceil(price - 1e-9) - 1
    row.update(round_dist_pips=round(sg * (level - price) / PIP, 1), rng72_pips=round((hi - lo) / PIP, 1), pos72=round((price - lo) / (hi - lo), 3))
    flag = dict(c_back=past <= 0, c_wide=R >= 30, c_ceil=0 < row["ext120_dist_pips"] <= R, c_new72=row["ext72_dist_pips"] <= 0, c_round=row["round_dist_pips"] <= R)
    row.update({k: "○" if flag[k] else "" for k in FLAGS})
    return row


def build(main, rows):
    h1 = {s: sc.side_px(main, s).resample("60min").agg(sc.AGG).dropna() for s in ("BUY", "SELL")}
    return [cols_of(q, h1[q.side]) for q in rows.rename(columns={"name": "name_"}).itertuples()]


def main():
    e = entries()
    m1, _ = sc.load()
    assert m1.index.max() < sc.END
    d = pd.DataFrame(build(m1, e))
    with open(sc.TAB / "dride88_cols.csv", "w", encoding="utf-8") as fh:
        fh.write(NOTE + "\n")
        d.to_csv(fh, index=False)
    print("rows", len(d), d.set.value_counts().to_dict())
    print(pd.DataFrame({f: d[d[f] == "○"].set.value_counts() for f in FLAGS}).fillna(0).astype(int).to_string())
    print("n120<120:", d[d.n120 < 120].set.value_counts().to_dict(), "| n72<72:", d[d.n72 < 72].set.value_counts().to_dict())
    pick = [0, 25, 46, 100, 198]  # 先読みの確かめ: 入る時刻より後を切り落として作り直す
    same = []
    for i in pick:
        q = e.iloc[[i]]
        again = build(m1.iloc[:m1.index.searchsorted(q.in_utc.iat[0])], q)[0]
        same.append(again == build(m1, q)[0])
        print("cut-check", again["set"], again["name"], "same" if same[-1] else "DIFFERENT")
    saved = pd.read_csv(sc.TAB / "dride88_cols.csv", comment="#")
    assert len(saved) == len(d) and all(same)


if __name__ == "__main__":
    main()
