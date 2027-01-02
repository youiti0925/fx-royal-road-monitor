"""実験。観測専用。FZ10: 場面の行(scene_lines_*.csv)と id の対応。"""
import sys
sys.dont_write_bytecode = True
from step_fz10_common import *


def scene_rows():
    S = pd.concat([pd.read_csv(H / f"tables/scene_lines_{p}.csv", comment="#", dtype=str, keep_default_na=False).assign(src=p) for p in ("halfyear", "2y_extra", "5days")])
    return S[S.after_back_t != ""].groupby(["after_back_t", "side"])          # 場面の時刻 = 戻って返した時刻
