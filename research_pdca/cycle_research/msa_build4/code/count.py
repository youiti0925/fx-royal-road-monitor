"""4回目の数え上げだけ(観測専用。入った後は調べない)。python3 count.py"""
import json, sys
sys.dont_write_bytecode = True
import numpy as np
import pandas as pd
import core as C

MONTHS = pd.period_range("2022-01", "2025-06", freq="M").astype(str)
BASE = {k: getattr(C, k) for k in ("N5", "LOW_K", "PEAK_K", "STOP_ATR", "MIN_STOP", "GAP", "DOW_K", "SWING_K",
                                   "PROG_DAYS", "PROG_K", "EXT_N", "PUSH_MIN", "FIRST_ONLY")}
h = pd.Timedelta
# (名前, 変える値)。AIの仮定の値をゆるめるだけ。条件は足さない。1つずつ。
LOOSE = [("損切り10pips → 8", dict(MIN_STOP=8.0)), ("損切り10pips → 6", dict(MIN_STOP=6.0)), ("損切り10pips → 5", dict(MIN_STOP=5.0)),
         ("同じ向き2時間 → 1時間", dict(GAP=h("1h"))), ("同じ向き2時間 → 30分", dict(GAP=h("30min"))),
         ("底の左右3本 → 2本", dict(LOW_K=2)), ("底の左右3本 → 1本", dict(LOW_K=1)), ("小さい山の左右2本 → 1本", dict(PEAK_K=1)),
         ("押しの長さ16本 → 12本", dict(PUSH_MIN=12)), ("押しの長さ16本 → 8本", dict(PUSH_MIN=8)),
         ("波の山の左右16本 → 12本(押しの長さは16本のまま)", dict(N5=12)), ("波の山の左右16本 → 8本(押しの長さは16本のまま)", dict(N5=8)),
         ("3日でATR1本分 → 0.5本分", dict(PROG_K=0.5)), ("3日でATR1本分 → 0本分(同じ向きなら可)", dict(PROG_K=0.0)),
         ("288本 → 144本", dict(EXT_N=144)), ("4時間足の山谷 左右5本 → 3本", dict(DOW_K=3)), ("4時間足の山谷 左右5本 → 8本", dict(DOW_K=8)),
         ("直近の1時間の谷 左右3本 → 5本", dict(SWING_K=5))]


def setv(ch):
    for k, v in {**BASE, **ch}.items():
        setattr(C, k, v)


def run(raw, ch, off=()):
    setv(ch)
    d = C.prepare(raw)
    s, drop = C.select(C.find(d), off)
    setv({})
    return s, drop


def stat(name, s):
    mon = pd.Series([r["time"].strftime("%Y-%m") for r in s], dtype=str).value_counts().reindex(MONTHS, fill_value=0)
    med = lambda v: round(float(np.median(v)), 1) if len(v) else None
    return dict(name=name, n=len(s), per_month=round(len(s) / 42, 2), zero=int((mon == 0).sum()), max=int(mon.max()),
                buy=sum(r["side"] == 1 for r in s), sell=sum(r["side"] == -1 for r in s),
                sd=med([r["sd"] for r in s]), td=med([r["td"] for r in s]), rr=med([r["td"] / r["sd"] for r in s]))


def pairs(s):
    return {(r["time"], r["side"]) for r in s}


if __name__ == "__main__":
    raw = C.load_raw()
    assert raw.index.min() >= pd.Timestamp("2022-01-01") and raw.index.max() < pd.Timestamp("2025-07-01")
    d = C.prepare(raw)
    rows = C.find(d)
    s22 = C.select([dict(r, ext=r["h1_dow"]) for r in rows])[0]
    s50 = C.select(rows, ("ext",))[0]
    assert (len(s22), len(s50)) == (22, 50), (len(s22), len(s50))
    base = C.select(rows)[0]
    out = dict(shape=len(rows), ref=[stat("3回目(1時間足の条件)", s22), stat("1時間足の条件なし", s50)], ext=[], loss=[], loose=[])
    for n in (144, 288, 576):
        s = run(raw, dict(EXT_N=n))[0]
        out["ext"].append(dict(stat(f"{n}本", s), keep22=len(pairs(s) & pairs(s22))))
    for off, word in (("ext", "波の先が直近288本で一番"), ("h4_ok", "4時間足が逆でない"), ("prog", "3日で日足ATR1本分進んでいる"),
                      ("above_swing", "押しの底が直近の1時間の谷を割らない"), ("stop10", "損切り10pips以上"), ("rr2", "利確が損切りの2倍以上(外さない。参考)"),
                      ("per_top", "同じ波の山で1回"), ("gap", "同じ向きは2時間に1回")):
        s = C.select(rows, (off,))[0]
        out["loss"].append(dict(stat(word, s), key=off, plus=len(s) - len(base)))
    for word, ch in (("押しの長さ16本以上", dict(PUSH_MIN=1)), ("小さい山を最初に越えた足だけ", dict(FIRST_ONLY=False))):
        s = run(raw, ch)[0]
        out["loss"].append(dict(stat(word, s), key=next(iter(ch)), plus=len(s) - len(base)))
    for word, ch in LOOSE:
        s = run(raw, ch)[0]
        out["loose"].append(dict(stat(word, s), ch={k: str(v) for k, v in ch.items()}, plus=len(s) - len(base),
                                 new=len(pairs(s) - pairs(base)), lost=len(pairs(base) - pairs(s))))
    out["drop_base"] = C.select(rows)[1]
    (C.BUILD / "counts.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
    for k in ("ref", "ext", "loss", "loose"):
        print("##", k)
        print(pd.DataFrame(out[k]).drop(columns=["ch"], errors="ignore").to_string(index=False))
    print(out["shape"], out["drop_base"])
