"""空のキャッシュで1分足から作り直し、33回目の表と同じかを確かめる。判断の足より後の値動きは見ない。
使い方: python repro.py"""
import os
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
os.environ["TRIPLE2_CACHE"] = tempfile.mkdtemp(prefix="big_wave_repro_")
os.environ["BW_OVERRIDE"] = '{"N50":"off","N51":"off","N52":"off","N53":"off"}'    # 53回目の直しは切って比べる

import pandas as pd

import rules as Q

ROUND33 = Path(__file__).resolve().parents[2] / "triple2_draft/round33"
COLS = ["side", "time", "kind", "entry", "stop", "g1", "neck", "low", "retrace", "wave_start", "wave_end", "end_i", "low_i"]
SELL_H4_NUMBERS = "2 3 5 6 8 9 10 11 13 14 18 19 21 22 23"     # round33/options.csv の読み3(entries.csv の番号)

judge = Q.load(entry="M15", fix=())  # 33回目の形(切り替え。三尊の直しと回数の上限も切る)
ref = pd.read_csv(ROUND33 / "step_1.csv", encoding="utf-8-sig")
numbered = pd.read_csv(ROUND33 / "entries.csv", encoding="utf-8-sig")
numbered = numbered[numbered.entry_no.isin([int(n) for n in SELL_H4_NUMBERS.split()])]
bad = 0
for name, sell4h, want in (("sell_as_buy", False, ref),
                           ("sell_h4", True, ref[[(s, t) in set(zip(numbered.side, numbered.time)) for s, t in zip(ref.side, ref.time)]])):
    d = judge.choose(sell4h, **Q.OLD)
    got, exp = d[COLS].reset_index(drop=True), want[COLS].reset_index(drop=True)
    same = len(got) == len(exp)
    if same:
        for c in COLS:
            x, y = got[c], exp[c]
            same &= bool(((x.astype(float) - y.astype(float)).abs() < 1e-6).all() if x.dtype.kind in "fi" else (x.astype(str) == y.astype(str)).all())
    print(name, "scenes", len(Q.scenes(d)), "entries", len(d), "same as round33:", same)
    bad += not same
sys.exit(1 if bad else 0)
