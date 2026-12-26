"""round27: 周期・MSA の A(3回目)。本体と「1時間足のダウなし」の2つ。勝ち負けは計算しない。
PAIR=EURJPY python run_msa.py          (打ち切り試験は CUT='...' を足し、引数 base)"""
import os
import pickle
import sys
from pathlib import Path

sys.dont_write_bytecode = True
os.environ["METHOD"] = "msa"
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(1, str(HERE / "msa"))
import pair as PR
import pandas as pd
import core as C

# key, 条件の名前, 出どころ, select で外す / find で外す
from run_conds import MSA as CONDS


def main(base_only):
    raw = C.load_raw()
    assert raw.index.min() >= pd.Timestamp("2022-01-01") and raw.index.max() < pd.Timestamp("2025-07-01")
    assert not PR.CUT or raw.index.max() < pd.Timestamp(PR.CUT)
    d = C.prepare(raw)
    PR.OFF.clear()
    rows = C.find(d)
    res = dict(base=C.select(rows)[0], base50=C.select(rows, ("h1_dow",))[0], shapes=len(rows))
    if not base_only:
        for key, _, _, how in CONDS:
            PR.OFF.clear()
            r = rows
            if "off" in how:
                PR.OFF.add(how["off"])
                r = C.find(d)
            off = (how["sel"],) if "sel" in how else ()
            res[key] = C.select(r, off)[0]
            res[key + "|50"] = C.select(r, off + ("h1_dow",))[0]
    tag = "" if not PR.CUT else "_cut_" + PR.CUT.replace(" ", "_").replace(":", "")
    with open(PR.SCRATCH / f"msa_{PR.PAIR}{tag}.pkl", "wb") as fh:
        pickle.dump(res, fh)
    print(PR.PAIR, {k: (len(v) if k != "shapes" else v) for k, v in res.items()}, flush=True)


if __name__ == "__main__":
    PR.SCRATCH.mkdir(parents=True, exist_ok=True)
    main(sys.argv[1:] == ["base"])
