"""53回目: 1つの切り替えの組と通貨について、数える入りの行を集めて pickle に書く。成績は計算しない。
    SW_OVERRIDE / SW_PAIR を付けて   python collect.py small 出力.pkl [retest_first]
    BW_OVERRIDE / BW_PAIR を付けて   python collect.py big 出力.pkl [retest_first]
retest_first: 抜けの入りは今の切り替えのまま、戻りの入りは「次の足を求めない・最初の終値抜け」で作る(所有者に聞く読み)。"""
import json
import os
import pickle
import subprocess
import sys
import tempfile
from multiprocessing import get_context
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
RESEARCH = HERE.parents[2]
LADDERS = ["P05", "S3", "S4", "P15", "S2", "S1", "S6"]


def small_one(name):
    import candidates as C, data, rules, run
    bars = data.load_bars()
    ctx, pairs = rules.Ctx(bars), {}
    got, funnel = run.evaluate(bars, ctx, name, pairs)
    P = pairs[name]
    for k, rows in got.items():
        for r in rows:
            r["bar_tf"] = P.entry
            r["completion"] = {"C2": r.get("low_i"), "C3": r.get("low3_i"), "HS": r.get("hs_p2")}.get(r["form"], max(r.get("b_i", 0), r.get("c2_i", 0)))
            r["brk_bar"] = r["break_i"] if r["etype"] == "戻り" else r["i"] - 1
    return name, got, funnel


def small():
    sys.path.insert(0, str(RESEARCH / "small_wave/code"))
    import pandas as pd
    import choose, data
    data.load_bars()
    with get_context("fork").Pool(4) as p:
        got = p.map(small_one, LADDERS, chunksize=1)
    per = {k: {n: d[k] for n, d, _ in got} for k in ("near", "far")}
    pool = {k: choose.pool({n: pd.DataFrame(v) for n, v in per[k].items()}) for k in per}
    return dict(pool=pool, funnel={n: f for n, _, f in got})


def big(retest_first):
    sys.path.insert(0, str(RESEARCH / "big_wave/code"))
    import pandas as pd
    import finder as F, rules as Q, shapes
    P, bars, _, rows = F.load()
    if retest_first:                                   # 戻りの行だけ、前の「最初の終値抜け」で作り直す
        on = (F.K28_ALL, F.K28_EXTRA)
        F.K28_ALL = F.K28_EXTRA = False
        old = F.load()[3]
        F.K28_ALL, F.K28_EXTRA = on
        back = ["B", "T"]
        rows = pd.concat([rows[~rows.kind.isin(back)], old[old.kind.isin(back)]], ignore_index=True)
    J = Q.Judge(P, bars, rows)
    out = {}
    for name, sell, target in (("ver1", False, "wave"), ("ver2", True, "wave"), ("ver1_near", False, "h4last"), ("ver2_near", True, "h4last")):
        d = J.choose(sell, target=target, k28=not retest_first)
        recs = [J.record(r) for r in d.itertuples()]
        out[name] = d.assign(depth=[x["retest_depth_atr"] for x in recs], h4=[x["favour"]["H4"] for x in recs], opp=Q.opportunities(d) if len(d) else [])
    return out


if __name__ == "__main__":
    kind, path = sys.argv[1], sys.argv[2]
    retest_first = "retest_first" in sys.argv[3:]
    if kind == "big":
        res = big(retest_first)
    elif not retest_first:
        res = small()
    else:                                              # 小さい波: 戻りは A128・A122 を切って作った物と入れ替える
        res = small()
        with tempfile.TemporaryDirectory() as tmp:
            other = Path(tmp) / "x.pkl"
            ov = json.loads(os.environ.get("SW_OVERRIDE") or "{}")
            env = dict(os.environ, SW_OVERRIDE=json.dumps(dict(ov, A128="off", A122="off", A133="off")))
            subprocess.run([sys.executable, str(HERE / "collect.py"), "small", str(other)], env=env, check=True)
            b = pickle.loads(other.read_bytes())
        import pandas as pd
        # 組をまたぐ一覧は抜けと戻りを別々にまとめるので、まとめた後で入れ替えてよい
        res["pool"] = {k: pd.concat([res["pool"][k][res["pool"][k].etype == "抜け"], b["pool"][k][b["pool"][k].etype == "戻り"]], ignore_index=True)
                       for k in res["pool"]}
    Path(path).write_bytes(pickle.dumps(res))
