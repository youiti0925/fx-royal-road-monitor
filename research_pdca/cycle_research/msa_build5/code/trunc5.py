"""切り落とし確認: 決めた足より後の1分足を消して作り直し、その時刻までの一覧と値が同じか。python trunc5.py → truncation.csv"""
import sys
sys.dont_write_bytecode = True
from multiprocessing import Pool
import pandas as pd
import m5 as M
C = M.C
AI = ("ext", "prog", "swing_close", "stop10", "per_top", "gap")
FIX = ("ext", "h4_m166", "prog", "swing_close", "stop10", "rr2", "per_top", "gap", "d_ok", "k28")
MAT = tuple(k for k in FIX if k not in AI)
VERS = dict(fixed=(FIX, False, {}), retest=(FIX, True, {}), ai_off=(MAT, False, dict(PUSH_MIN=1, FIRST_ONLY=False)))
KEYS = ("time", "side", "etype", "entry", "stop", "target", "level", "top_i", "low_i", "brk_i")


def run(d, v):
    on, ret, prm = VERS[v]
    return M.version(d, on, retest=ret, **prm)


def key(r):
    return tuple(round(float(r[k]), 5) if k in ("entry", "stop", "target", "level") else r[k] for k in KEYS)


def one(a):
    v, q = a
    full = run(D, v)
    r = full[q]
    cut = M.C.to_utc(r["time"]).tz_localize(None)
    raw2 = RAW[RAW.index < cut]
    short = run(M.prepare(raw2, "USDJPY"), v)
    a_ = [key(x) for x in full if x["time"] <= r["time"]]
    return dict(version=v, decided_utc=str(cut), scenes_until=len(a_), same=a_ == [key(x) for x in short],
                minutes_removed=len(RAW) - len(raw2))


RAW = M.load("USDJPY")
D = M.prepare(RAW, "USDJPY")
if __name__ == "__main__":
    jobs = []
    for v in VERS:
        n = len(run(D, v))
        jobs += [(v, n // 3), (v, n - 1)]
    with Pool(4) as p:
        t = pd.DataFrame(p.map(one, jobs))
    t.to_csv(M.OUT / "truncation.csv", index=False, encoding="utf-8-sig")
    print(t.to_string(index=False))
