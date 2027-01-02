"""round33 の土台。round31 と同じくコミット 0ebe772 のコードを一時フォルダに取り出し、写しの finder.py だけに直しを切り替えで足す。
データは data/ohlc/fxcm_m1 の USDJPY だけ(読み込み時に 2022-01-01〜2025-07-01 の前で切る)。
成績(勝ち負け・判断の足より後の値動き)は計算しない。"""
import io
import os
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
OUT = HERE.parent / "round33"
SCR = Path(os.environ.get("R33_SCR", "/tmp/claude-0/s/297670254253/scratchpad/r33"))
SNAP = SCR / "snap"
COMMIT = "0ebe772"

PATCHES = [
    # 1) round31 の直し: 損切りの値段に一度触れた形は終わり
    ('''        fired = False
        if SW["G1"] and (brk is None or brk.get("early")):''',
     '''        if SW.get("DEAD") and brk is not None and "p1" in brk:
            sb = brk["q"] if brk["form"] == "hs" else brk["anchor"]
            if l[sb + 1:t + 1].min() <= l[sb] - STOP * a[t]:
                brk, te = None, -1

        fired = False
        if SW["G1"] and (brk is None or brk.get("early")):'''),
    # 2) round33: 波の端は、始まりから判断の足までの本当の一番端
    ('''            end, e4 = h[e5], j + 1
        if end <= start or e5 >= t:
            key, brk = None, None
            continue''',
     '''            end, e4 = h[e5], j + 1
        if SW.get("END"):
            fixed = true_end(P, H4h, H4l, H4c, hi5, h, last5, j, t, i0)
            if fixed is None:
                key, brk = None, None
                continue
            i0, window, e4, e5, start, end = fixed
        if end <= start or e5 >= t:
            key, brk = None, None
            continue'''),
    # 3) 戻りの回数を行に残す
    ('''                stop3=rv(stop3), anchor_i=an,''',
     '''                stop3=rv(stop3), returns=int(brk["n"]) if brk else 0, anchor_i=an,'''),
]

TRUE_END = '''

def true_end(P, H4h, H4l, H4c, hi5, h, last5, j, t, i0):
    """round33(買いの向き): 端 = 始まりから判断の足 t までの一番高い所(閉じた4時間足 j まで + できかけの15分足)。
    端が動いたら始まり(端から前の250本の一番安い足)を取り直す。端の後に4時間足の終値が78.6%を越えていたら、波は終わり。"""
    s = last5[j] + 1
    tail = h[s:t + 1].max() if s <= t else -np.inf
    window = P.lookback
    for _ in range(20):
        k = i0 + int(np.argmax(H4h[i0:j + 1]))
        e4, end, e5 = k, H4h[k], int(hi5[k])
        if tail > end:
            e4, end, e5 = j + 1, tail, s + int(np.argmax(h[s:t + 1]))
        n0, window = start_index(H4l, min(e4, j), P.lookback, SW["F2"])
        if n0 == i0:
            break
        i0 = n0
    else:
        raise AssertionError("始まりが決まらない")
    start = H4l[i0]
    if (H4c[e4 + 1:j + 1] < end - P.fib_end * (end - start)).any():
        return None
    return i0, window, e4, e5, start, end
'''


def snapshot():
    mark = SNAP / ".done"
    if mark.exists():
        return
    shutil.rmtree(SNAP, ignore_errors=True)
    SNAP.mkdir(parents=True)
    tar = subprocess.run(["git", "-C", str(REPO), "archive", COMMIT, "research_pdca/big_wave",
                          "research_pdca/triple2_draft/code_round28/shapes28.py",
                          "research_pdca/triple2_draft/round16/scenes_L0.csv"], check=True, capture_output=True).stdout
    tarfile.open(fileobj=io.BytesIO(tar)).extractall(SNAP, filter="data")
    (SNAP / "data/ohlc").mkdir(parents=True)
    (SNAP / "data/ohlc/fxcm_m1").symlink_to(REPO / "data/ohlc/fxcm_m1")
    (SNAP / "research_pdca/big_wave/data").mkdir(exist_ok=True)
    shutil.copy(REPO / "research_pdca/big_wave/data/calendar.csv", SNAP / "research_pdca/big_wave/data/calendar.csv")
    f = SNAP / "research_pdca/big_wave/code/finder.py"
    s = f.read_text(encoding="utf-8")
    for old, new in PATCHES:
        assert s.count(old) == 1, old
        s = s.replace(old, new)
    old = "\n\ndef held_end(S, ix):"
    assert s.count(old) == 1
    f.write_text(s.replace(old, TRUE_END + old), encoding="utf-8")
    mark.write_text(COMMIT)


snapshot()
os.environ.setdefault("TRIPLE2_CACHE", str(SCR / "cache"))
sys.path.insert(0, str(SNAP / "research_pdca/big_wave/code"))
sys.path.insert(1, str(HERE))

import numpy as np
import pandas as pd

import finder as F
import run16 as R

WAIT0, TOUCH0 = F.WAIT, F.TOUCH
ZONE_WIDE, ZONE_NARROW = F.ZONES["Z3"], (0.50, 0.618)


def load(end=None):
    P = F.params()
    if end:
        P.end = end
    bars = F.all_bars(P)
    assert bars["M1"].t.min() >= pd.Timestamp("2022-01-01") and bars["M1"].t.max() < pd.Timestamp(P.end) <= pd.Timestamp("2025-07-01 00:00")
    for x in bars.values():
        for col in ("o", "h", "l", "c", "atr"):
            x[col] = x[col].astype(float)
    return P, bars
