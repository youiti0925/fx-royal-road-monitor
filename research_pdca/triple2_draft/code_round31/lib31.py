"""round31 の土台。コミット 0ebe772 のコードを git archive で一時フォルダに取り出して使う(作業中のファイルは読み込まない)。
データは data/ohlc/fxcm_m1 だけ(読み込み時に 2022-01-01 〜 2025-07-01 の前で切る)。予定表 calendar.csv は git の外にあるので写して読む。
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
OUT = HERE.parent / "round31"
SCR = Path(os.environ.get("R31_SCR", "/tmp/claude-0/s/297670254253/scratchpad/r31"))
SNAP = SCR / "snap"
COMMIT = "0ebe772"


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
    patch(SNAP / "research_pdca/big_wave/code/finder.py")
    mark.write_text(COMMIT)


DEAD_CODE = """        if SW.get("DEAD") and brk is not None and "p1" in brk:      # round31: 損切りの値段に一度触れた形は終わり
            sb = brk["q"] if brk["form"] == "hs" else brk["anchor"]
            if l[sb + 1:t + 1].min() <= l[sb] - STOP * a[t]:
                brk, te = None, -1

"""


def patch(path):
    """取り出した写しの finder.py だけに、round31 の直し(損切りに触れた形は終わり)を切り替えで足す。"""
    s = path.read_text(encoding="utf-8")
    mark = '''        fired = False
        if SW["G1"] and (brk is None or brk.get("early")):'''
    assert s.count(mark) == 1
    path.write_text(s.replace(mark, DEAD_CODE + mark), encoding="utf-8")


snapshot()
os.environ.setdefault("TRIPLE2_CACHE", str(SCR / "cache"))
sys.path.insert(0, str(SNAP / "research_pdca/big_wave/code"))
sys.path.insert(1, str(SNAP / "research_pdca/triple2_draft/code_round28"))
sys.path.insert(2, str(HERE))

import numpy as np
import pandas as pd

import finder as F
import run16 as R

WAIT0 = F.WAIT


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
