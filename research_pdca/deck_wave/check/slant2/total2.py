"""直した後の足し合わせ。check/slant/total.py をそのまま今の出力で動かす(利益2倍は丸めない値になっている)。"""
import sys, runpy
from pathlib import Path
sys.dont_write_bytecode = True; p = Path(__file__).resolve().parents[1] / "slant"; sys.path.insert(0, str(p)); runpy.run_path(str(p / "total.py"), run_name="__main__")
