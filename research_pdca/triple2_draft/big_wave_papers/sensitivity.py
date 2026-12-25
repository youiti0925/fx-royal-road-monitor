"""AI の仮定の値を 1 つずつ動かして、11 場面(入る回数 14)が変わるかを数える。成績は計算しない。
出すのは場面の数と、入る所・損切り・利確の線が同じかだけ。判断の足より後の値動きは見ない。
使い方: python research_pdca/triple2_draft/big_wave_papers/sensitivity.py  -> sensitivity.csv
"""
import os
import sys
import tempfile
import types
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
CODE = HERE.parents[1] / "big_wave/code"
sys.path.insert(0, str(CODE))
ROOT_CACHE = Path(tempfile.mkdtemp(prefix="big_wave_sens_"))
os.environ["TRIPLE2_CACHE"] = str(ROOT_CACHE / "base")

import numpy as np
import pandas as pd

import common

SRC = (CODE / "finder.py").read_text(encoding="utf-8")
BASE_SW = dict(F1="close", F2="near", F4=True, G1=12, H1=False, H2A=False, H2B=True, H4=False, RE=False,
               R1=True, R2=True, R3=True, W1=27, W2=True)
BARS = {}


def module(subs=()):
    s = SRC
    for a, b in subs:
        assert s.count(a) == 1, a
        s = s.replace(a, b)
    m = types.ModuleType("finder_variant")
    m.__file__ = str(CODE / "finder.py")
    exec(compile(s, m.__file__, "exec"), m.__dict__)
    return m


def run(glob=None, sw=None, subs=(), p=None, data="base", ladder="L0", one_bar=0.5, same_bar=True, rr=2, zone="Z3",
        kinds=("A", "B")):
    F = module(subs)
    for k, v in (glob or {}).items():
        assert hasattr(F, k), k
        setattr(F, k, v)
    F.SW.update(BASE_SW)
    F.SW.update(sw or {})
    P = F.params()
    for k, v in (p or {}).items():
        assert hasattr(P, k), k
        setattr(P, k, v)
    cache = ROOT_CACHE / data
    common.CACHE = F.CACHE = cache
    if data not in BARS:
        BARS[data] = F.all_bars(P)
    ev = F.run(P, F.context(P, BARS[data], ladder), F.LADDERS[ladder][1], 5)[0]
    ev = ev[~((ev.same_bar & same_bar) | (ev.one_bar > one_bar))].copy()
    ev["stop"] = ev.stop3
    ev["rr1"] = ((ev.g1 - ev.entry) / (ev.entry - ev.stop)).round(3)
    full = F.pick(ev, zone, kinds)
    return full[full.rr1 >= rr].sort_values(["i", "side", "kind"]).reset_index(drop=True)


def key(d, cols):
    return set(map(tuple, d[cols].astype(str).values))


def compare(base, d):
    """場面は (向き, 大きい波の端の時刻を含む日) で数える。同じ場面の判定は、入る時刻が 1 つでも同じか。"""
    b, n = key(base, ["side", "time", "kind"]), key(d, ["side", "time", "kind"])
    bs = {(s, e) for s, e in key(base, ["side", "wave_end"])}
    ns = {(s, e) for s, e in key(d, ["side", "wave_end"])}
    full = ["side", "time", "kind", "entry", "stop", "g1"]
    return dict(scenes=len(ns), entries=len(d), scenes_kept=len(bs & ns), scenes_lost=len(bs - ns), scenes_new=len(ns - bs),
                entries_same_time=len(b & n), entries_same_lines=len(key(base, full) & key(d, full)),
                identical=key(base, full) == key(d, full) and len(base) == len(d))


h = lambda x: np.timedelta64(x, "h")
V = []      # (id, 値の名前, 試した値, 引数)


def add(vid, name, values, make):
    for v in values:
        V.append((vid, name, v, make(v)))


g = lambda name: (lambda v: dict(glob={name: v}))
add("WAIT27", "端から入るまで最低の本数", (0, 8, 12, 20, 24, 30, 36, 48), lambda v: dict(sw={"W1": v}))
add("G1MIN", "型の最短の本数", (0, 6, 8, 16, 24, 27), lambda v: dict(sw={"G1": v or 1}))
add("G1MAX", "型の最長の本数", (96, 112, 176, 250, 400), g("G1_MAX"))
add("G1K", "谷・山の左右の本数", (2, 4, 5), g("G1_K"))
add("G1GAP", "2 回の試しの最短の間", (3, 4, 8, 10, 12), g("G1_GAP"))
add("SAME", "同じ高さの幅 (ATR 倍)", (0.3, 0.4, 0.7, 1.0), g("SAME"))
add("BRK", "抜けの幅 (ATR 倍)", (0.0, 0.1, 0.2, 0.4, 0.5), g("BRK"))
add("H2B", "左の試しは最後の下げの端側のどこまで", (4, 2, 1.5), lambda v: dict(subs=[("(leg_high(e5, t) - l[L]) / 3:", f"(leg_high(e5, t) - l[L]) / {v}:")]))
V.append(("H2B", "左の試しの場所の決まり", "なし", dict(sw={"H2B": False})))
add("MIDK", "中くらいの足の山谷の左右の本数", (2, 4, 5), g("MID_K"))
add("R1", "右肩がネックから離れる割合", (0.2, 0.25, 0.4, 0.5), g("R1_FRAC"))
V.append(("R1", "右肩の決まり", "なし", dict(sw={"R1": False})))
add("R2RANGE", "抜けた足が大きすぎる (ATR 倍)", (1.5, 2.5, 3.0), g("R2_RANGE"))
add("R2FAR", "抜けた終値がネックから遠すぎる (ATR 倍)", (0.5, 0.75, 1.5, 2.0), g("R2_BEYOND"))
V.append(("R2", "大きい・遠い抜けは戻りを待つ決まり", "なし", dict(sw={"R2": False})))
add("R3", "週の始まりから何時間以内の抜けは数えない", (0, 2, 4, 8, 12, 24), lambda v: dict(glob={"R3_WAIT": h(v)}))
add("RETWAIT", "抜けてから戻りを待つ本数", (12, 18, 36, 48, 96), g("WAIT"))
add("AWAY", "一度離れたとする幅 (ATR 倍)", (0.0, 0.15, 0.5, 1.0), g("AWAY"))
add("NEAR", "ネックに戻ったとする近さ (ATR 倍)", (0.0, 0.15, 0.5, 1.0), g("NEAR"))
add("TOUCH", "戻りの回数の上限", (1, 3, 5), g("TOUCH"))
add("W2", "戻りの入りはネックから ATR の何倍まで", (0.5, 0.75, 1.5, 2.0), lambda v: dict(subs=[("c[t] - neck > a[t - 1]:", f"c[t] - neck > {v} * a[t - 1]:")]))
V.append(("W2", "戻りの入りの近さの決まり", "なし", dict(sw={"W2": False})))
V.append(("CONFIRM", "戻りの入りの確認の足", "前の足の高値越えを要らない", dict(subs=[("c[t] > h[t - 1] and", "True and")])))
V.append(("NEEDNECK", "戻りの入りはネックの外で閉じる", "要らない", dict(glob={"NEED_NECK": False})))
V.append(("FIRSTBRK", "最初の抜けだけ", "2 回目以降の抜けも数える", dict(subs=[("np.nanmax(np.r_[cm[j0:t], -np.inf]) >= neck:", "False:")])))
add("STOPATR", "損切りの外側の幅 (ATR 倍)", (0.25, 0.75), g("STOP"))
add("RRMIN", "利確が損切りの何倍以上", (1.5, 3, 4), lambda v: dict(rr=v))
V.append(("ZONE", "戻りの帯", "50-61.8%", dict(zone="Z1")))
V.append(("ZONE", "戻りの帯", "38.2-61.8%", dict(zone="Z2")))
add("ONEBAR", "1 本の足が波の何割までか", (0.4, 0.6, 0.7, 1.01), lambda v: dict(one_bar=v))
V.append(("SAMEBAR", "波の始まりと終わりが同じ 4 時間足", "使う", dict(same_bar=False)))
add("LOOKBACK", "大きい波の始まりを探す本数", (120, 180, 350, 500), lambda v: dict(p={"lookback": v}))
add("EXTMARGIN", "窓を広げる条件 (左端から何本)", (1, 5, 20, 30), lambda v: dict(subs=[('margin = 10 if extend == "near" else 1', f"margin = {v}")]))
V.append(("EXTMARGIN", "窓を広げる", "広げない", dict(sw={"F2": False})))
add("FIBEND", "波をやめる戻り", (0.7, 0.886, 1.0), lambda v: dict(p={"fib_end": v}))
add("KH4", "4 時間足の山谷の左右の本数", (3, 4, 7), lambda v: dict(p={"k_h4": v}))
add("KD", "日足の山谷の左右の本数", (2, 3, 7), lambda v: dict(p={"k_htf": v}))
V.append(("DAILY", "日足の向き", "はっきり同じ向きの時だけ", dict(subs=[('daily_bad = dstate[jd] == "down"', 'daily_bad = dstate[jd] != "up"')])))
V.append(("DAILY", "日足の向き", "日足を見ない", dict(subs=[('daily_bad = dstate[jd] == "down"', 'daily_bad = False')])))
V.append(("KEEP", "4 時間足が向きを戻したら波を引き直す", "引き直す", dict(p={"keep_redraw": True})))
add("GAPH", "値段の穴とする時間", (2, 8, 24), lambda v: dict(subs=[('np.timedelta64(3, "h")', f'np.timedelta64({v}, "h")')]))
V.append(("GAPH", "穴の隣の足を使わない決まり", "なし", dict(subs=[('np.timedelta64(3, "h")', 'np.timedelta64(10000, "h")')])))
V.append(("F4", "山でも谷でもある足の順番", "1 分足を見ない", dict(sw={"F4": False})))
add("ATRN", "ATR の本数", (10, 20), lambda v: dict(p={"atr_n": v}, data=f"atr{v}"))
V.append(("ATRAVG", "ATR の平均のしかた", "単純平均", dict(p={"atr_simple": True}, data="simple")))
V.append(("DAYCUT", "日足・4 時間足の区切り", "世界標準時の 0 時", dict(p={"utc_bars": True}, data="utc")))


def main():
    base = run()
    ref = pd.read_csv(HERE.parent / "round16/scenes_L0.csv", encoding="utf-8-sig")
    assert compare(ref, base)["identical"], compare(ref, base)
    rows = []
    for vid, name, value, kw in V:
        rows.append(dict(id=vid, name=name, tried=value, **compare(base, run(**kw))))
        print(rows[-1], flush=True)
    pd.DataFrame(rows).to_csv(HERE / "sensitivity.csv", index=False, encoding="utf-8-sig")


if __name__ == "__main__":
    main()
