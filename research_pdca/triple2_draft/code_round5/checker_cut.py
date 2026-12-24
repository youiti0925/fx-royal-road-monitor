"""点検役: 判断の足でデータを切って走らせ、それまでの行が全部同じかを見る(後の足を使っていない確かめ)。
使い方: TRIPLE2_CACHE=... python checker_cut.py   (先に count.py run が済んでいること)
勝ち負けは計算しない。
"""
import sys
from multiprocessing import Pool

import pandas as pd

from count import JOBS, params, walk

# (足の組, 設定, 波, 売買, 通った場面の何番目か)
PICKS = [("H1_M1", "ai_off", "big", "short", 3), ("H1_M1", "ai_off", "small", "long", 30), ("H1_M1", "ai_off", "small", "short", -1),
         ("M15_M1", "ai_off", "big", "long", 2), ("M15_M1", "ai_off", "small", "short", 15), ("M15_M1", "ai_off", "big", "short", -1),
         ("H1_M5", "ai_off", "small", "long", -1), ("H4_M5", "ai_off", "big", "short", 4)]


def one(pick):
    ladder, setting, stream, side, k = pick
    full = pd.read_pickle(JOBS / f"{ladder}_{setting}_{stream}_{side}.pkl")
    e = full[full.enter].reset_index(drop=True)
    until = e.decision_close_utc.iloc[k]
    cut = walk(params(ladder, setting), 1 if side == "long" else -1, stream, until)
    head = full[full.decision_close_utc <= until].reset_index(drop=True)
    na = lambda x: x.astype(object).where(x.notna(), None)
    same = len(head) == len(cut) and na(head).equals(na(cut))
    if not same and len(head) == len(cut):
        try:
            pd.testing.assert_frame_equal(na(head), na(cut), check_dtype=False)
            same = True
        except AssertionError as ex:
            same = str(ex)[:300]
    last = cut.iloc[-1] if len(cut) else None
    return (ladder, stream, side, until, "行数", len(head), len(cut), "同じ" if same is True else f"違う {same}",
            "切った最後の行が判断の足で通る:", None if last is None else (last.decision_close_utc == until and bool(cut[cut.decision_close_utc == until].enter.any())))


if __name__ == "__main__":
    with Pool(4) as p:
        for r in p.imap(one, PICKS):
            print(*r, flush=True)
