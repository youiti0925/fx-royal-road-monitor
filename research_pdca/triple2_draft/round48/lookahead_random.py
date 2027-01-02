"""点検役の試験: 判断の時より後の1分足を、でたらめな値動きに置き換えて作り直す(60日ぶん)。
その時までの候補・入り・記録の列が元と同じかを見る。成績は計算しない。
    python lookahead_random.py parent 作業フォルダ"""
import os, pickle, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.dont_write_bytecode = True
CODE = Path(__file__).resolve().parents[2] / "small_wave/code"
sys.path.insert(0, str(CODE))
import numpy as np, pandas as pd
import data

def child(name, cut, seed, out):
    real = data._read
    if cut != "none":
        TS = pd.Timestamp(cut)
        def fake(cols):
            d = real(cols)
            keep = d.t < TS
            last = int(np.nonzero(keep.values)[0][-1])
            d = d[d.t < TS + pd.Timedelta(days=60)].reset_index(drop=True)
            n = len(d) - last - 1
            rng = np.random.default_rng(int(seed))                       # 列の組が違っても同じ値動き
            c = 0
            step, up, dn, sp = rng.normal(0, 0.03, n), rng.exponential(0.03, n), rng.exponential(0.03, n), rng.uniform(0, 0.05, n)
            base = real(["BidClose"]).BidClose.values[last]
            c = base + np.cumsum(step); o = np.r_[base, c[:-1]] if n else c
            v = dict(BidOpen=o, BidClose=c, BidHigh=np.maximum(o, c) + up, BidLow=np.minimum(o, c) - dn, AskClose=c + sp)
            for x in cols:
                a = d[x].values.astype(float).copy(); a[last + 1:] = np.round(v[x], 3); d[x] = a
            return d
        data._read = fake
    import rules, run
    bars, pairs = data.load_bars(), {}
    ctx = rules.Ctx(bars)
    rows = run.candidates_of(bars, name, pairs)
    ent, _ = run.evaluate(bars, ctx, name, pairs)
    ent = [{k: v for k, v in r.items() if k != "_row"} for r in ent]
    T = cut if cut != "none" else "9999"
    rec = run.record(bars, ctx, name, [r for r in ent if r["time"] <= T], pairs, data.spread_table())
    Path(out).write_bytes(pickle.dumps(([{k: v for k, v in r.items() if k != "_row"} for r in rows], ent, rec)))

def go(work, name, cut, seed):
    tag = f"{name}_{cut}".replace(" ", "_").replace(":", "")
    out = work / f"{tag}.pkl"
    if not out.exists():
        env = dict(os.environ, SW_CACHE=str(work / f"cache_{tag}"))
        p = subprocess.run([sys.executable, __file__, "child", name, cut, str(seed), str(out)], env=env, capture_output=True, text=True)
        assert p.returncode == 0, p.stderr[-2000:]
    return pickle.loads(out.read_bytes())

def parent(work):
    work = Path(work); work.mkdir(parents=True, exist_ok=True)
    names = ["P05", "S3", "S4", "P15", "S2", "S1", "S6"]
    with ThreadPoolExecutor(4) as ex:
        full = dict(zip(names, ex.map(lambda n: go(work, n, "none", 0), names)))
        rng, jobs = np.random.default_rng(48), []
        for k, n in enumerate(names + ["S3"]):
            want = "戻り" if k % 2 else "抜け"
            c = [r for r in full[n][1] if r["etype"] == want]
            jobs.append((n, c[int(rng.integers(len(c)))], 100 + k))
        got = list(ex.map(lambda j: go(work, j[0], j[1]["time"], j[2]), jobs))
    R = lambda rows, t: [repr(sorted(r.items())) for r in rows if r["time"] <= t]
    res = []
    for (n, r, _), g in zip(jobs, got):
        t = r["time"]; f = full[n]
        a = f[2][f[2].time <= t].reset_index(drop=True).astype(str); b = g[2].reset_index(drop=True).astype(str)
        res.append(dict(ladder=n, time=t, side=r["side"], form=r["form"], etype=r["etype"], candidates=len(R(f[0], t)), entries=len(R(f[1], t)),
                        rows_same=R(f[0], t) == R(g[0], t), entries_same=R(f[1], t) == R(g[1], t), record_same=a.equals(b),
                        picked_present=repr(sorted(r.items())) in R(g[1], t), fake_rows_after=sum(x["time"] > t for x in g[0])))
    d = pd.DataFrame(res); d.to_csv(Path(__file__).parent / "lookahead_random.csv", index=False, encoding="utf-8-sig"); print(d.to_string(index=False))

if __name__ == "__main__":
    child(*sys.argv[2:]) if sys.argv[1] == "child" else parent(sys.argv[2])
