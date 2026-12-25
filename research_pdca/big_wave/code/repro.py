"""大きい波の版の場面 11(入る回数 14)を作り直し、round16/scenes_L0.csv と 1 バイトまで同じかを確かめる。
判断の足より後の値動きは見ない。使い方: python research_pdca/big_wave/code/repro.py
"""
import os
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
os.environ["TRIPLE2_CACHE"] = tempfile.mkdtemp(prefix="big_wave_cache_")    # 元の 1 分足から作り直す

import finder as F
import run16 as R

F.OUT.mkdir(parents=True, exist_ok=True)
R.events("L0", R.BASE_N, 1)
d = R.load("L0", R.BASE_N, 1, 0)
d.insert(1, "ladder", "L0")
out = F.OUT / "scenes_L0.csv"
d.to_csv(out, index=False, encoding="utf-8-sig")
ref = HERE.parents[1] / "triple2_draft/round16/scenes_L0.csv"
same = out.read_bytes().replace(b"\r\n", b"\n") == ref.read_bytes().replace(b"\r\n", b"\n")
print("scenes", d.scene.nunique(), "entries", len(d), "same as round16/scenes_L0.csv:", same)
sys.exit(0 if same else 1)
