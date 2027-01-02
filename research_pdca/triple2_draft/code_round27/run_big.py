"""round27: 大きい波(16回目 L0)。通貨ごとに元の決まりの場面と、条件を1つずつ外した数。勝ち負けは計算しない。
PAIR=EURJPY python run_big.py          (打ち切り試験は CUT='...' を足し、引数 base)"""
import os
import pickle
import sys
from pathlib import Path

sys.dont_write_bytecode = True
os.environ["METHOD"] = "big"
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(1, str(HERE / "big"))
import pair as PR
import pandas as pd
import run16 as R
F = R.F

# key, 条件の名前, 出どころ, 切り替え(SW / C=定数 / OFF / P)
from run_conds import BIG as CONDS
BASE_C = {k: getattr(F, k) for k in ("G1_MAX", "G1_GAP", "SAME", "BRK", "NEAR", "TOUCH", "WAIT", "NEED_NECK")}


def run(bars, over):
    R.switch(R.BASE_N, 1)
    for k, v in BASE_C.items():
        setattr(F, k, v)
    F.SW.update(over.get("SW", {}))
    for k, v in over.get("C", {}).items():
        setattr(F, k, v)
    PR.OFF.clear()
    if "OFF" in over:
        PR.OFF.add(over["OFF"])
    P = F.params()
    for k, v in over.get("P", {}).items():
        setattr(P, k, v)
    F.OFFRUN = bool(over)
    ev = F.run(P, F.context(P, bars, "L0"), F.LADDERS["L0"][1], 5)[0]
    d = R.chosen(ev)
    assert "rr" in PR.OFF or (d.bars_from_extreme >= F.SW["W1"]).all()
    return d


def main(base_only):
    P = F.params()
    bars = F.all_bars(P)
    if PR.CUT:
        for d in bars.values():
            for col in ("o", "h", "l", "c", "atr"):
                d[col] = d[col].astype(float)
        assert all(d.t.max() < pd.Timestamp(PR.CUT) for d in bars.values())
    assert bars["M1"].t.min() >= pd.Timestamp("2022-01-01") and bars["M1"].t.max() < pd.Timestamp("2025-07-01")
    res = dict(base=run(bars, {}))
    res["base"].insert(1, "ladder", "L0")
    if not base_only:
        for key, _, _, over in CONDS:
            res[key] = R.firsts(run(bars, over))
    tag = "" if not PR.CUT else "_cut_" + PR.CUT.replace(" ", "_").replace(":", "")
    with open(PR.SCRATCH / f"big_{PR.PAIR}{tag}.pkl", "wb") as fh:
        pickle.dump(res, fh)
    print(PR.PAIR, {k: (len(R.firsts(v))) for k, v in res.items()}, flush=True)


if __name__ == "__main__":
    PR.SCRATCH.mkdir(parents=True, exist_ok=True)
    main(sys.argv[1:] == ["base"])
