"""実験。観測専用 / READY通知不可 / 売買未使用。数える場面の損切り・利確に封をする(K52・D08)。勝ち負けは計算しない。
45 項目の表と場面の表が決まった後に 1 回だけ動かし、できた 2 つ(tables/royal1_frozen.csv と .seal.json)をコミットしてから数える。作り直しはできない(freeze.py が止める)。
python3 -B royal_freeze_by_designer.py 場面の数   # 数が違えば止まる(うっかり古い表で封をしない)"""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
import pandas as pd
FOLDER = Path(__file__).resolve().parents[1]


def rows(M):
    live = M[M["形"].isin(["e2", "c_cf"]) & M["組_合わせ"].isin(["主", "重ね"])]; t = live["入る時刻_utc"].str.slice(0, 16).str.replace("T", " ") + ":00"
    return [dict(id=i, side=s, entry=p, stop=a, target=b, decided_utc=u, entry_bar_utc=u) for i, s, p, a, b, u in zip(live.id, live["向き"], live["入る値段"], live["損切り"], live["利確"], t)]


if __name__ == "__main__":
    sp = importlib.util.spec_from_file_location("fz", FOLDER.parent / "v7_guard/code/freeze.py"); F = importlib.util.module_from_spec(sp); sp.loader.exec_module(F)
    R = rows(pd.read_csv(FOLDER / "tables/step_dw7_main.csv.gz", dtype=str, keep_default_na=False, comment="#"))
    if len(sys.argv) != 2 or int(sys.argv[1]) != len(R): raise SystemExit(f"封をしない: 場面は {len(R)}。数を確かめて引数に書く")
    F.freeze(R, FOLDER / "tables/royal1_frozen.csv"); print("封をした", len(R))
