"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない(AI の仮定の決まり)。
第 68 回:2 倍に届く全部の入り(2 時間前に終わった回も)で、降り方を 1 回ずつ並べる表。合計・勝率は出さない。
  python -B research_pdca/bb_playbook/code/r68_all.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
CODE = Path(__file__).resolve().parent
sys.path.insert(0, str(CODE))
import r67_protect as R                                                      # noqa: E402
import numpy as np                                                           # noqa: E402
import pandas as pd                                                          # noqa: E402

TAB, MI = R.TAB, R.MI
RULE = (
    "# experiment only / not traded / AI-assumed. No costs. One line per distinct entry (side+entry_utc+stop_price; "
    "first by entry_utc,row) of r61_path.csv with rr=(target-entry)*side*100/stop_pips>=2 (as r62_reveal.py), including "
    "those ended early. BUY uses Bid, SELL Ask. pl_T = r61_path.csv value, blank if ended before entry+T (alive_T: base "
    "out_utc>=entry+T). out_utc = open time of the 1m bar of the exit. base: original stop/target, life end signal_utc+10 "
    "days; stop first within a 1m bar, then target, fill at the level. d120: same as base until entry+120m (ended before "
    "that = base result); at +120m if pl_120<=0 exit all at the close of the last 1m bar opening before +120m (cut120); "
    "else 60m SMA exit added: first clock 60m bar ending at/after +120m closing below (sell: above) its own SMA20 of 60m "
    "closes -> exit at that close (sma); original stop and target stay active. d60: same with +60m and pl_60 (cut60). "
    "d0: no time cut; 60m SMA exit from the first 60m bar ending after entry_utc. half: ended before +120m or pl_120<=0 "
    "(cut120) -> both halves the same; else half_a = SMA exit half (= d120), half_b = base half.\n")


def entries():
    d = pd.read_csv(TAB / "r61_path.csv", comment="#")
    s = pd.read_csv(TAB / "r53_stops.csv", comment="#", usecols=["row", "N", "signal_utc"])
    d = d.merge(s, on=["row", "N"], validate="many_to_one")
    sg = np.where(d.side.str.lower() == "buy", 1, -1)
    d["rr"] = (d.target - d.entry_price) * sg * 100 / d.stop_pips
    d["target_pips"] = (d.target - d.entry_price) * sg * 100
    d["t"] = pd.to_datetime(d.entry_utc)
    d = d[d.rr >= 2].sort_values(["t", "row"], kind="stable")
    return d.drop_duplicates(["side", "entry_utc", "stop_price"]).reset_index(drop=True)


def walk(c, q, start):
    """start(分足の時刻)から 損切り → 利確 → 60 分足の平均線 の順に調べる。-> (out_utc, out_price, reason)"""
    sg = 1 if q.side.lower() == "buy" else -1
    end = pd.Timestamp(q.signal_utc) + pd.Timedelta(days=10)
    H, L, C = (c.px[sg][k].values for k in "hlc")
    h = c.h1[sg]
    sma = h.sma.to_dict()
    i0, iend = c.at(start), c.at(end)
    hour1 = pd.Timedelta(hours=1)
    if start > q.t:                                   # 時刻ちょうどに終わる 60 分足も見る
        ends = h.index + hour1
        if start in ends:
            b = h.iloc[ends.get_loc(start)]
            if sg * (b.c - b.sma) < 0:
                return pd.Timestamp(c.T[i0 - 1]), float(b.c), "sma"
    for i in range(i0, iend):
        t = pd.Timestamp(c.T[i])
        if (L[i] <= q.stop_price) if sg > 0 else (H[i] >= q.stop_price):
            return t, float(q.stop_price), "stop"
        if (H[i] >= q.target) if sg > 0 else (L[i] <= q.target):
            return t, float(q.target), "target"
        hour = t.floor("60min")
        last = i + 1 >= len(c.T) or pd.Timestamp(c.T[i + 1]) >= hour + hour1
        if last and hour + hour1 <= end and sg * (C[i] - sma[hour]) < 0:
            return t, float(C[i]), "sma"
    return pd.Timestamp(c.T[iend - 1]), float(C[iend - 1]), "life_end"


def variants(c, q):
    """-> {base, d120, d60, d0: (out_utc, out_price, reason)}"""
    sg = 1 if q.side.lower() == "buy" else -1
    base = R.walk(c, q, "base")[:3]
    assert base[0] == pd.Timestamp(q.out_utc) and abs(base[1] - q.out_price) < 2e-5 and base[2] == q.reason, (q.row, q.N)
    res = dict(base=base)
    for name, m, pl in (("d120", 120, q.pl_120), ("d60", 60, q.pl_60)):
        cp = q.t + m * MI
        alive = base[0] >= cp
        assert alive == (getattr(q, f"alive_{m}") == 1), (q.row, q.N, m)
        if not alive:
            res[name] = base
            continue
        i = c.at(cp) - 1
        close = float(c.px[sg].c.values[i])
        assert abs(sg * (close - q.entry_price) * 100 - pl) < .06, (q.row, q.N, m, close, pl)
        res[name] = (pd.Timestamp(c.T[i]), close, f"cut{m}") if pl <= 0 else walk(c, q, cp)
    res["d0"] = walk(c, q, q.t)
    return res


def main():
    c = R.Ctx()
    old = pd.read_csv(TAB / "r67_protect.csv", comment="#").set_index(["row", "N", "attempt"])
    out, same = [], 0
    for q in entries().itertuples(index=False):
        res = variants(c, q)
        r = {k: getattr(q, k) for k in ("row", "N", "attempt", "side", "entry_utc", "entry_price", "stop_price",
                                          "stop_pips", "target", "alive_120", "pl_120", "pl_30", "pl_60")}
        for v in ("base", "d120", "d60", "d0"):
            t, p, why = res[v]
            pre = "" if v == "base" else v + "_"
            r[pre + "out_utc"], r[pre + "out_price"], r[pre + "reason"] = t, round(p, 5), why
        a = res["d120"]
        b = res["d120"] if res["d120"][2] == "cut120" else res["base"]
        for n, (t, p, why) in (("half_a", a), ("half_b", b)):
            r[n + "_out_utc"], r[n + "_out_price"], r[n + "_reason"] = t, round(p, 5), why
        key = (q.row, q.N, q.attempt)
        if key in old.index and q.pl_120 > 0:       # 第 67 回の D と同じになるはず
            o = old.loc[key]
            assert pd.Timestamp(o.sma_out_utc) == a[0] and abs(o.sma_out_price - a[1]) < 2e-5, key
            same += 1
        out.append(r)
    with open(TAB / "r68_all.csv", "w", encoding="utf-8") as fh:
        fh.write(RULE)
        pd.DataFrame(out).to_csv(fh, index=False)
    print("rows", len(out), "alive60", sum(r["pl_60"] == r["pl_60"] for r in out),
          "alive120", sum(r["alive_120"] == 1 for r in out), "same_as_r67_D", same)


if __name__ == "__main__":
    main()
