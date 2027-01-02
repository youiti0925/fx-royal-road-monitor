"""足の組ごとに場面の「数」と、入る時点の損切りの幅だけを数える。成績・その後の値動きは計算しない。

使い方: python count.py run [ladder ...]   1組×設定×買い売り×波 ごとに走らせて保存する
        python count.py check ladder       途中でデータを切っても同じ行になるか(先読みの確かめ)
        python count.py table              round5/fine_counts.csv を作る
"""
import ast
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import pandas as pd

from common import CACHE, LADDERS, OUT, REPO, Params, load_bars
from find_scenes import Side, Walker, prepare

# 「AIが足した決まりを外す」は元の rules_off.py の AI_OFF をそのまま読む(書き写さない)
_src = (REPO / "research_pdca/triple2/code/rules_off.py").read_text(encoding="utf-8")
_ns = {"LONG_WAIT": 1440}
for node in ast.parse(_src).body:
    if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == "AI_OFF":
        _ns["AI_OFF"] = eval(compile(ast.Expression(node.value), "rules_off", "eval"), {"dict": dict}, _ns)
SETTINGS = {"ai_off": _ns["AI_OFF"], "full": {}}
JOBS = CACHE / "jobs"


def params(ladder, setting):
    P = Params(ladder)
    for k, v in SETTINGS[setting].items():
        assert hasattr(P, k), k
        setattr(P, k, v)
    return P


def walk(P, sign, stream, until=None):
    from collections import Counter
    bars, states, ix = prepare(P, until)
    rows = []
    Walker(Side(bars, sign, P, states), ix, Counter(), rows, stream).run()
    df = pd.DataFrame(rows)
    if len(df):   # 元の find() と同じ並べ方と重なりの消し方
        df = df.sort_values(["stream", "decision_i", "side", "entry_kind", "pattern_id"])
        if not P.keep_dups:
            df = df.drop_duplicates(["stream", "decision_i", "side", "entry_kind"], keep="last")
    return df.reset_index(drop=True)


def job(j):
    ladder, setting, sign, stream = j
    path = JOBS / f"{ladder}_{setting}_{stream}_{'long' if sign > 0 else 'short'}.pkl"
    if path.exists():
        return
    t0 = time.time()
    walk(params(ladder, setting), sign, stream).to_pickle(path)
    print(path.name, round(time.time() - t0), "s", flush=True)


def load(ladder, setting, stream):
    return pd.concat([pd.read_pickle(JOBS / f"{ladder}_{setting}_{stream}_{s}.pkl") for s in ("long", "short")],
                     ignore_index=True)


def table():
    rows = []
    for ladder, tfs in LADDERS.items():
        for setting in SETTINGS:
            for stream in ("big", "small"):
                d = load(ladder, setting, stream)
                for pop, x in (("scenes", d[d.enter]), ("decision_bars", d)):
                    n = len(x)
                    year = x.decision_close_utc.str[:4]
                    dist = (x.entry - x.stop).abs() / 0.01
                    pct = lambda m: round(100 * float(m.mean()), 1) if n else None
                    rows.append(dict(
                        ladder=ladder, wave_tf=tfs["H4"], entry_tf=tfs["M5"], higher_tf=tfs["D"], wall_tfs=f"{tfs['D']}+{tfs['W']}",
                        setting=setting, wave=stream, population=pop, total=n,
                        **{f"y{y}": int((year == y).sum()) for y in ("2022", "2023", "2024", "2025")},
                        buys=int((x.side == "long").sum()), sells=int((x.side == "short").sum()),
                        reasons3=int((x.reason_count == 3).sum()), reasons2=int((x.reason_count == 2).sum()),
                        reasons1=int((x.reason_count == 1).sum()),
                        stop_median_pips=round(float(dist.median()), 1) if n else None,
                        stop_under3_pct=pct(dist < 3), stop_under5_pct=pct(dist < 5),
                        atr_entry_median_pips=round(float(x.atr5_pips.median()), 1) if n else None))
    OUT.mkdir(parents=True, exist_ok=True)
    t = pd.DataFrame(rows)
    t.to_csv(OUT / "fine_counts.csv", index=False, encoding="utf-8-sig")
    print(t.drop(columns=["wave_tf", "entry_tf", "higher_tf", "wall_tfs"]).to_string(index=False))


def check(ladder, until="2023-03-15"):
    cols = None
    for setting in SETTINGS:
        for sign, side in ((1, "long"), (-1, "short")):
            full = pd.read_pickle(JOBS / f"{ladder}_{setting}_big_{side}.pkl")
            cut = walk(params(ladder, setting), sign, "big", until)
            head = full[full.decision_close_utc <= until].reset_index(drop=True)
            na = lambda x: x.astype(object).where(x.notna(), None)    # 値なし(NaN と None)は同じ扱い
            pd.testing.assert_frame_equal(na(head), na(cut), check_dtype=False)
            print(ladder, setting, side, "same rows:", len(cut))


if __name__ == "__main__":
    cmd, args = sys.argv[1], sys.argv[2:]
    if cmd == "run":
        JOBS.mkdir(parents=True, exist_ok=True)
        ladders = args or list(LADDERS)
        P = Params()
        load_bars(P)     # 足を一度だけ作る
        jobs = [(l, s, sign, st) for l in ladders for s in SETTINGS for sign in (1, -1) for st in ("big", "small")]
        with Pool(4) as pool:
            pool.map(job, jobs, chunksize=1)
    elif cmd == "check":
        check(args[0])
    else:
        table()
