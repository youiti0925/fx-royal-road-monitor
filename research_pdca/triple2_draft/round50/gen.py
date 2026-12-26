"""利確2案の表と、絵にする3件を作る。勝ち負け・届いたかは計算しない。
    python gen.py <outdir>   -> entries_small.csv, entries_big.csv, picks.json, numbers.json
3件は固定の種 SEED で、2案の値段が違う入りから引く(小さい波2件・大きい波1件)。"""
import json, os, random, sys
from pathlib import Path
sys.dont_write_bytecode = True
assert not os.environ.get("SW_CUT")
ROOT = Path(__file__).resolve().parents[2]
OUT = Path(sys.argv[1])
SEED = 20261226
import pandas as pd

def small():
    sys.path.insert(0, str(ROOT / "small_wave/code"))
    import candidates as C, data, rules, run, values as V
    pool = pd.read_csv(ROOT / "small_wave/data/pool.csv", encoding="utf-8-sig")
    far = pool[pool.target == "far"].reset_index(drop=True)
    bars = data.load_bars(); ctx = rules.Ctx(bars); pairs, rows = {}, {}
    for name in V.words("A83"):
        out, _ = run.evaluate(bars, ctx, name, pairs)
        for r in out["far"]:
            rows[(name, r["time"], r["side"], r["etype"])] = r
    res = []
    for x in far.itertuples():
        r = rows[(x.ladder, x.time, x.side, x.etype)]
        P = pairs[x.ladder]
        near = C.near_line(P, r)[0]
        assert abs(r["entry"] - x.entry) < 1e-6 and abs(r["stop"] - x.stop) < 1e-6 and abs(r["wave_end"] - x.goal) < 1e-6
        D = P.D[r["s"]]
        res.append(dict(kind="small", ladder=x.ladder, side=x.side, etype=x.etype, time=x.time, entry=r["entry"], stop=r["stop"],
                        near=near, far=r["wave_end"], start_time=str(pd.Timestamp(D.times[r["start_i"]])), wave_start=r["wave_start"]))
    return pd.DataFrame(res), int((pool.target == "near").sum())

def big():
    for m in ("values", "rules", "run", "shapes", "arith", "data", "candidates"):
        sys.modules.pop(m, None)
    sys.path[0] = str(ROOT / "big_wave/code")
    import rules as Q, targets as G
    J = Q.load()
    res = []
    d = J.choose(False)                       # 版1(所有者向けのページと同じ)。2倍の決まりは波の端
    for r in d.itertuples():
        near = G.find(J.book, r, "h4last")[0]
        t = J.book.bars["H4"].t.iat[int(r.wave_start_h4)]
        res.append(dict(kind="big", ladder="H4>M5", side=r.side, etype=r.kind, time=r.time, entry=r.entry, stop=r.stop,
                        near=near, far=r.wave_end, start_time=str(t), wave_start=r.wave_start,
                        near_h4near=G.find(J.book, r, "h4near")[0]))
    return pd.DataFrame(res), len(J.choose(False, target="h4last"))

def stats(d):
    s = d.side.map({"long": 1, "short": -1})
    stop = (d.entry - d.stop) * s * 100
    near, far = (d.near - d.entry) * s * 100, (d.far - d.entry) * s * 100
    assert (stop > 0).all() and (near > 0).all() and (far > 0).all()
    return dict(n=len(d), differ=int(((d.near - d.far).abs() > 1e-6).sum()),
                med_stop=round(stop.median(), 1), med_near=round(near.median(), 1), med_far=round(far.median(), 1),
                med_rr_near=round((near / stop).median(), 2), med_rr_far=round((far / stop).median(), 2),
                keep2x_near=int((near / stop >= 2 - 1e-9).sum()), keep2x_far=int((far / stop >= 2 - 1e-9).sum()))

ds, near_pool = small()
db, near_big = big()
ds.to_csv(OUT / "entries_small.csv", index=False); db.to_csv(OUT / "entries_big.csv", index=False)
rng = random.Random(SEED)
pick = lambda d, n: rng.sample([i for i in d.index if abs(d.near[i] - d.far[i]) > 1e-6], n)
a = pick(ds, 2); # 所有者が「違う」と答えた波(M169 の6番: 2024-04〜05、始まり160.21)は、絵の候補から外す(数の表には入れたまま)
rejected = (db.wave_start - 160.209).abs() < 1e-6
b = pick(db[~rejected], 1)
picks = [ds.loc[i].to_dict() for i in a] + [db.loc[i].drop("near_h4near").to_dict() for i in b]
for p, i in zip(picks, a + b):
    p["row"] = int(i)
json.dump(picks, open(OUT / "picks.json", "w"), ensure_ascii=False, indent=1)
num = dict(seed=SEED, small=stats(ds), big=stats(db), small_near_own_selection=near_pool, big_near_own_selection=near_big, big_rejected_wave_entries=int(rejected.sum()),
           big_h4near_differs_from_h4last=int(((db.near - db.near_h4near).abs() > 1e-6).sum()))
json.dump(num, open(OUT / "numbers.json", "w"), ensure_ascii=False, indent=1)
print(json.dumps(num, ensure_ascii=False)); print(json.dumps(picks, ensure_ascii=False))
