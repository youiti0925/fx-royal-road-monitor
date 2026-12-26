"""round39: round36 の部品を読んで使う(既存のファイルは書き換えない)。どの値も判断の足まで。成績は計算しない。"""
import os
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
REPO = HERE.parents[2]
OUT = ROOT / "round39"
SCR = Path(os.environ.get("R39_SCR", "/tmp/claude-0/s/297670254253/scratchpad/r39"))
os.environ.setdefault("R36_SCR", str(SCR / "r36"))
os.environ.setdefault("R34_SCR", str(SCR / "r34"))
sys.path.insert(0, str(ROOT / "code_round36"))
import lib36 as L

# 30分足→5分(S2)は 20〜25回目にある組。15分足→1分(S3)は 20回目の組の上の足を4時間足にした物(4時間足の向きを同じ式で見るため)
L.B.LADDERS["S3"] = L.W.LADDERS["S3"] = ("M15", "M1", "H4", "M5")
NAMES = {"S1": "1時間足の波→5分足", "S6": "1時間足の波→15分足", "S4": "1時間足の波→1分足",
         "S2": "30分足の波→5分足", "S3": "15分足の波→1分足"}
