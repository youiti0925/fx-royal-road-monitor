"""実験。観測専用 / 売買未使用。step_ck_extra を step_ck_swap4 の名前で動かす(決め 92〜97 の戻りの帯の表から K40_先からの距離・K24 を作り直す)。
中身は step_ck_extra のまま。出す表の名前は step_ck_swap4.EXTRA(今の step_ck_extra.csv.gz は、戻りの帯の表が替わらない限り書き換えない)。勝ち負けは読まない。"""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True


def load(name, file):
    sp = importlib.util.spec_from_file_location(name, Path(__file__).resolve().parent / file); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


E = load("ck_extra4", "step_ck_extra.py"); E.SW = load("step_ck_swap4", "step_ck_swap4.py")
assert E.SW.EXTRA != "step_ck_extra", "戻りの帯の表が新しくない(作り直す物が無い)"
E.main()
