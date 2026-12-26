"""今の一覧の入りの行を作り直す。HEAD の small_wave・big_wave のコードを一時フォルダに取り出して動かす
(作業中の他の人の直しは読まない)。成績の計算はしない。1プロセス、約10分。
    python head_rows.py <出力のフォルダ>     → head_small.pkl・head_big.pkl(git には入れない)"""
import os
import pickle
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[3]
PARTS = ["research_pdca/small_wave", "research_pdca/big_wave", "research_pdca/triple2_draft/round55/code",
         "research_pdca/materials/CORE.csv", "docs/doctrine_v7.md", "src", "scripts"]


def one(kind, root, out):
    R = root / "research_pdca"
    sys.path.insert(0, str(R / "triple2_draft/round55/code"))
    if kind == "small":
        sys.path.insert(0, str(R / "small_wave/code"))
        import pandas as pd
        import choose
        import collect
        import data
        data.load_bars()
        got = [collect.small_one(n) for n in collect.LADDERS]
        per = {k: {n: d[k] for n, d, _ in got} for k in ("near", "far")}
        rows = {k: choose.pool({n: pd.DataFrame(v) for n, v in per[k].items()}) for k in per}
    else:
        sys.path.insert(0, str(R / "big_wave/code"))
        import collect
        collect.RESEARCH = R
        rows = collect.big()
    (out / f"head_{kind}.pkl").write_bytes(pickle.dumps(rows))
    print(kind, {k: len(v) for k, v in rows.items()})


def main(out):
    out.mkdir(parents=True, exist_ok=True)
    root = Path(tempfile.mkdtemp())
    tar = subprocess.run(["git", "-C", str(REPO), "archive", "HEAD", *PARTS], capture_output=True, check=True).stdout
    subprocess.run(["tar", "-x", "-C", str(root)], input=tar, check=True)
    (root / "data/ohlc").mkdir(parents=True)
    (root / "data/ohlc/fxcm_m1").symlink_to(REPO / "data/ohlc/fxcm_m1")     # holdout と old はつながない
    env = dict(os.environ, SW_CACHE=str(root / "cache"), TRIPLE2_CACHE=str(root / "cache"), OMP_NUM_THREADS="1")
    for kind in ("small", "big"):
        subprocess.run([sys.executable, __file__, kind, str(root), str(out)], env=env, check=True)


if __name__ == "__main__":
    if sys.argv[1] in ("small", "big"):
        one(sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3]))
    else:
        main(Path(sys.argv[1]).resolve())
