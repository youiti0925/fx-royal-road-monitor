"""小さい波の入りを1分足から作る。成績は計算しない。
    python run.py [--jobs 4] [--out ../data] [--ladders S1,S2]
出力(--out): entries_by_ladder.csv(足の組ごと)、pool.csv(組をまたいで1時間あけ)、funnel.csv(落ちた決まりの数)。"""
import argparse
import hashlib
import os
import pickle
import sys
import time
from multiprocessing import get_context
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import pandas as pd

import candidates as C
import choose
import data
import rules
import values as V

# 候補の作り方を変える数字(これが同じなら候補は使い回せる)
GEN = {"line": "A03 A06 A07 A08 A12 A14 A15 A16 A17 A18 A19 A20 A23 A24 A25 A26 A27 A28 A29 A30 A31 A33 A34 A36 A37 A38 A39 A97".split(),
       "hs": "A03 A06 A07 A08 A12 A14 A15 A16 A17 A18 A19 A21 A33 A34 A36 A37 A38 A39 A44 A45 A46 A97".split()}
CODE = ("candidates.py", "structure.py", "shapes.py", "data.py")
COLS = ("ladder", "side", "etype", "form", "time", "entry", "stop", "level", "wave_start", "wave_end", "retrace", "brk_retrace",
        "ret_no", "depth_atr", "i", "low_i", "ref_i", "axes", "axis_a", "axis_b", "axis_c", "five", "dow_wave", "ma", "osc",
        "confirm", "rev_i", "rev_kind", "dir_w", "dir_d", "dir_h4", "dir_h1", "wall_atr", "rr", "stop_pips", "target_pips", "spread_pips")


def gen_key(name, family):
    code = "".join((HERE / f).read_text(encoding="utf-8") for f in CODE)
    val = "|".join(f"{k}={V.text(k)}" for k in GEN[family])
    return hashlib.sha1((name + family + val + code).encode()).hexdigest()[:12]


def candidates_of(bars, name, pairs):
    """足の組の候補(次の足の行, 戻りの行)。キャッシュする。"""
    out = []
    for family in ("line", "hs"):
        f = data.cache_dir() / f"cand_{name}_{family}_{gen_key(name, family)}.pkl"
        if f.exists():
            out.append(pickle.loads(f.read_bytes()))
            continue
        if name not in pairs:
            pairs[name] = C.Pair(bars, name)
        got = C.generate(pairs[name], C.scan_times(pairs[name]), family)
        tmp = f.with_suffix(f".{os.getpid()}")
        tmp.write_bytes(pickle.dumps(got))
        tmp.replace(f)
        out.append(got)
    (n1, r1), (n2, r2) = out
    rows = n1 + r1 + n2 + r2
    rows.sort(key=lambda r: (r["time"], r["side"], r["form"], r["etype"]))
    return rows


def evaluate(bars, ctx, name, pairs=None):
    """(数える入りの行, 落ちた決まりの数)。"""
    pairs = {} if pairs is None else pairs
    rows = candidates_of(bars, name, pairs)
    if name not in pairs:
        pairs[name] = C.Pair(bars, name)
    P = pairs[name]
    funnel, passed = {"candidates": len(rows)}, []
    for r in rows:
        why = rules.judge(ctx, P, r)
        if why:
            funnel[why] = funnel.get(why, 0) + 1
        else:
            r["_row"] = len(passed)
            passed.append(r)
    funnel["passed_rows"] = len(passed)
    d = choose.select(pd.DataFrame(passed), bars[P.entry].t.values)
    funnel["entries"] = len(d)
    return [passed[i] for i in d["_row"]] if len(d) else [], funnel


def record(bars, ctx, name, rows, pairs, spread):
    """選んだ入りに、記録の列を足す(週足・日足・4時間足・1時間足の向きは全部の行に。0 = 不明)。"""  # K07
    if not rows:
        return pd.DataFrame(columns=list(COLS))
    if name not in pairs:
        pairs[name] = C.Pair(bars, name)
    P = pairs[name]
    h1 = rules.direction_table(bars, "H1")                  # 1時間足の向き(記録だけ。決まりには使わない)
    out = []
    for r in rows:
        why, info = rules.judge(ctx, P, r, explain=True)
        assert why is None
        x = dict(r, **info)
        s, t, T = x["s"], x["i"], pd.Timestamp(x["time"]).to_datetime64()
        n = int(h1[0].searchsorted(T, side="right"))
        x["dir_h1"] = int(h1[1][n - 1]) * s if n else 0                                           # K07
        x["wall_atr"] = round(float((ctx.wall_price(s, T, P.D[s].c[t]) - P.D[s].c[t]) / P.D[s].a[t]), 2)   # K07
        x.setdefault("brk_retrace", None)
        if x["brk_retrace"] is None:
            x["brk_retrace"] = x["retrace"]
        s = x["s"]
        x["rr"] = round((x["wave_end"] - x["entry"]) / (x["entry"] - x["stop"]), 4)
        x["stop_pips"] = round((x["entry"] - x["stop"]) * s / data.PIP, 1)
        x["target_pips"] = round((x["wave_end"] - x["entry"]) * s / data.PIP, 1)
        x["spread_pips"] = round(float(spread[1][spread[0].searchsorted(pd.Timestamp(x["time"]).to_datetime64()) - 1]), 2)
        out.append(x)
    return pd.DataFrame(out).reindex(columns=list(COLS))


def one(name):
    t0 = time.time()
    bars = data.load_bars()
    ctx, pairs = rules.Ctx(bars), {}
    d, funnel = evaluate(bars, ctx, name, pairs)
    d = record(bars, ctx, name, d, pairs, data.spread_table())
    print(name, funnel, f"{time.time() - t0:.0f}s", flush=True)
    return name, d, funnel


def build(names, jobs=4):
    """{組: 入りの表}, {組: 落ちた数}。長い組から先に回す。"""
    data.load_bars()
    slow = {"P05": 0, "S3": 1, "S4": 2, "P15": 3, "S2": 4, "S1": 5, "S6": 6}
    todo = sorted(names, key=lambda n: slow.get(n, 9))
    if jobs > 1:
        with get_context("fork").Pool(jobs) as p:
            got = p.map(one, todo, chunksize=1)
    else:
        got = [one(n) for n in todo]
    return {n: d for n, d, _ in got}, {n: f for n, _, f in got}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--out", default=str(data.STUDY / "data"))
    ap.add_argument("--ladders", default=",".join(C.ladders()))
    a = ap.parse_args(argv)
    per, funnels = build(a.ladders.split(","), a.jobs)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    order = [n for n in V.words("A83") if n in per]
    parts = [per[n] for n in order if len(per[n])]
    pd.concat(parts, ignore_index=True).to_csv(out / "entries_by_ladder.csv", index=False, encoding="utf-8-sig")
    p = choose.pool(per)
    p.to_csv(out / "pool.csv", index=False, encoding="utf-8-sig")
    pd.DataFrame([dict(ladder=n, **funnels[n]) for n in order]).fillna(0).to_csv(out / "funnel.csv", index=False, encoding="utf-8-sig")
    print({n: len(per[n]) for n in order}, "pool", len(p))


if __name__ == "__main__":
    main()
