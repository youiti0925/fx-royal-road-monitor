"""round27: 細かい版(25回目 BASE25)。勝ち負けは計算しない。
PAIR=EURJPY python run_small.py        (打ち切り試験は CUT='...' を足し、引数 base)"""
import os
import pickle
import sys
from pathlib import Path

sys.dont_write_bytecode = True
os.environ["METHOD"] = "small"
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(1, str(HERE / "small"))
import pair as PR
import pandas as pd
import entry25 as G

BASE = dict(f1=True, f2="k3", f3=0.5, t2="wait", t1="b3")   # report25.py の BASE と同じ
# key, 条件の名前, 出どころ, OFF(候補を作り直す) または passing の旗
from run_conds import SMALL as CONDS


def cands(P, bars):
    return {n: G.Ladder(P, bars, n).cands() for n in G.ORDER}


def scenes(c, T, flags):
    out = []
    for n in G.ORDER:
        d = c[n]
        if not len(d):
            continue
        tr = pd.DataFrame([T.at(t, s) for t, s in zip(d.time, d.side)]).add_prefix("t_") if "t_a" not in d else None
        if tr is not None:
            c[n] = d = pd.concat([d.reset_index(drop=True), tr], axis=1)
        out += [G.passing(d[d.form == f], **flags) for f in ("C3", "C2")]
    return G.union(out)


def pullkey(d, bars):
    """同じ押し = 同じ向き・同じ脚の先(1時間足の足で見る)。"""
    if not len(d):
        return []
    E = {n: bars[G.W.LADDERS[n][1]].t.values for n in G.ORDER}
    return [str(pd.Timestamp(E[l][e]).floor("1h")) for l, e in zip(d.ladder, d.end_i)]


def main(base_only):
    P = G.F.params()
    bars = G.F.all_bars(P)
    for d in bars.values():
        for col in ("o", "h", "l", "c", "atr"):
            d[col] = d[col].astype(float)
    if PR.CUT:
        assert all(d.t.max() < pd.Timestamp(PR.CUT) for d in bars.values())
    assert bars["M1"].t.min() >= pd.Timestamp("2022-01-01") and bars["M1"].t.max() < pd.Timestamp("2025-07-01")
    T = G.Trend(P, bars)
    PR.OFF.clear()
    c0 = cands(P, bars)
    base = scenes(c0, T, BASE)
    if len(base):
        base.insert(0, "number", range(1, len(base) + 1))
    res = dict(base=base, keys=pullkey(base, bars))
    if not base_only:
        for key, _, _, how in CONDS:
            flags = dict(BASE, **how.get("flags", {}))
            PR.OFF.clear()
            c = c0
            if "off" in how:
                PR.OFF.add(how["off"])
                if not how.get("keep"):
                    c = cands(P, bars)
            res[key] = scenes(c, T, flags)
    tag = "" if not PR.CUT else "_cut_" + PR.CUT.replace(" ", "_").replace(":", "")
    with open(PR.SCRATCH / f"small_{PR.PAIR}{tag}.pkl", "wb") as fh:
        pickle.dump(res, fh)
    print(PR.PAIR, {k: len(v) for k, v in res.items() if k != "keys"}, flush=True)


if __name__ == "__main__":
    PR.SCRATCH.mkdir(parents=True, exist_ok=True)
    main(sys.argv[1:] == ["base"])
