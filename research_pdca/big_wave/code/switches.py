"""入る・見送るを変える決まりの切り替え。全部の既定は「切」で、切の時は今の 11 場面・14 回と同じ。
「入」にすると、その決まりを満たさない候補を外してから、今と同じ選び方(1つの押しに型ごと最初の1回、利確は損切りの2倍以上)をする。
数えるのは場面と回数だけ。使い方: python switches.py --out <フォルダ>"""
import argparse
import contextlib
import io
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.dont_write_bytecode = True
import finder as F
import run16 as R
import record as Rc
import values as V

DEPTH_LO, DEPTH_HI = V.nums("N23", r"ATR×([\d.]+) から ([\d.]+)")
AXES_MIN = V.whole("N26", r"(\d+)軸以上")
FIVE_MIN = V.whole("N27", r"(\d+)軸以上")

# 記録 x(record.one)を見て、残すなら True
FILTERS = {
    "K03": ("指標の前後60分は入らない", lambda r, x: not (x["calendar"]["covered"] and x["calendar"]["near"])),
    "K05": ("158〜162円では円売り(買い)をしない", lambda r, x: not x["band"]),
    "K06": ("急な値動きの最中は入らない", lambda r, x: not x["crisis"]),
    "K09": ("中くらいの足(1時間足)が逆向きなら入らない", lambda r, x: x["in_zone"] and x["favour"]["H1"] != -1),
    "K10": ("すぐ先に大きな線かキリ番があれば入らない", lambda r, x: x["wall_dist"] > Rc.WALL),
    "K25": ("線が狭まる形の中では入らない", lambda r, x: not x["converging"]),
    "K27": ("抜けてすぐは、ため+4時間足が同じ向きの時だけ", lambda r, x: r.kind == "B" or (x["buildup"] and x["favour"]["H4"] == 1)),
    "K29": ("3つの根拠が全部そろう時だけ", lambda r, x: x["axis_count"] == 3),
    "K30": ("根拠が2つ以上の時だけ", lambda r, x: x["axis_count"] >= AXES_MIN),
    "K31": ("戻りの深さが50〜61.8%の時だけ", lambda r, x: x["axis_a"]),
    "K40": ("帯の中で反転の足が出た時だけ", lambda r, x: x["reversal"] is not None),
    "K42": ("判断の足がふだんの値幅以上の実体の時だけ", lambda r, x: x["confirm"]),
    "K43": ("戻りの入りは、深さ0.3〜1.0の時だけ", lambda r, x: r.kind == "A" or DEPTH_LO <= x["retest_depth_atr"] <= DEPTH_HI),
    "K48": ("8項目に反対が1つでもあれば入らない", lambda r, x: -1 not in x["eight"].values()),
    "K49": ("5軸が2つ以下なら入らない", lambda r, x: x["five"] >= FIVE_MIN),
    "K50": ("6つの質問の1・2・3・5・6に「いいえ」があれば入らない", lambda r, x: all(x["six"][q] for q in ("q1_trend", "q2_line", "q3_agree", "q5_action", "q6_stop"))),
}
# 候補の行そのものを変える切り替え
CHANGES = {"K28": "抜けた次の足も同じ向きに続いた時だけ(抜けてすぐは次の足で入る)",
           "K57": "利確を手前の4時間足の山(谷)にする"}
# 所有者の答えとぶつかる項目(所有者が決める。F とは別に数える)
OWNER = {
    "K08": ("週足・日足・4時間足のどれかが逆なら入らない", lambda r, x: -1 not in (x["favour"]["W"], x["favour"]["D"], x["favour"]["H4"])),
    "K15": ("4時間足の今の向きと同じ向きだけ", lambda r, x: x["favour"]["H4"] == 1),
}
DEFAULT = {k: False for k in (*FILTERS, *CHANGES, *OWNER)}


def next_bar(book, ev):
    """資料 K28 の「次足の方向継続」: 抜けた次の足が、入る向きの色で、抜けた足の終値より先で閉じたものだけ。
    抜けてすぐの入りは、次の足の終値に移る(判断の足がその足になる。損切りの ATR もその足)。"""
    rows = []
    for r in ev.to_dict("records"):
        s = 1 if r["side"] == "long" else -1
        m15 = book.side[s]["M15"]
        m = int(r["brk_i"])
        n = m + 1
        if n >= len(m15) or not (m15.c.iat[n] > m15.c.iat[m] and m15.c.iat[n] > m15.o.iat[n]):
            continue
        if r["i"] < n:
            if m15.l.iat[n] < s * r["low"]:
                continue
            level = s * r["stop3"] + F.STOP * m15.atr.iat[r["i"]]
            r.update(i=n, time=str(pd.Timestamp(book.ends["M15"][n])), entry=round(float(s * m15.c.iat[n]), 3),
                     stop3=round(float(s * (level - F.STOP * m15.atr.iat[n])), 3),
                     hours=round(float((book.ends["M15"][n] - m15.t.values[int(r["low_i"])]) / np.timedelta64(1, "h")), 2))
        rows.append(r)
    return pd.DataFrame(rows, columns=ev.columns)


def run(book, ev, on, cache):
    """on = 「入」にする項目の集まり。戻り値: 選ばれた行。"""
    e = ev[ev.kind.isin(["A", "B"])]
    if "K28" in on:
        e = next_bar(book, e)
    if "K57" in on:
        e = e.assign(g1=e.g2)
    keep = []
    for r in e.itertuples():
        key = (r.side, r.kind, r.i, r.end_i, r.brk_i, r.entry, r.g1)
        if key not in cache:
            cache[key] = Rc.one(book, r)
        x = cache[key]
        keep.append(all(f(r, x) for k, (_, f) in {**FILTERS, **OWNER}.items() if k in on))
    e = e[np.array(keep, bool)] if len(e) else e
    return R.chosen(e) if len(e) else e.assign(scene=[])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    out = Path(ap.parse_args().out)
    with contextlib.redirect_stdout(io.StringIO()):
        book, ev, base = Rc.load()
    cache = {}
    base_keys = set(zip(base.side, base.end_i))
    off = run(book, ev, set(), cache)
    pd.testing.assert_frame_equal(off, base)
    ref = pd.read_csv(F.HERE.parents[1] / "triple2_draft/round16/scenes_L0.csv", encoding="utf-8-sig")
    text = off.copy()
    text.insert(1, "ladder", "L0")
    same = text.to_csv(index=False).replace("\r\n", "\n") == (F.HERE.parents[1] / "triple2_draft/round16/scenes_L0.csv").read_text(encoding="utf-8-sig").replace("\r\n", "\n")
    print("all switches off: scenes", off.scene.nunique(), "entries", len(off), "identical to round16/scenes_L0.csv:", same, len(ref))
    f_ids = sorted([*FILTERS, *CHANGES])
    runs = [("全部切(今)", set(), "-")]
    runs += [(k, {k}, "F") for k in f_ids]
    runs += [("F全部", set(f_ids), "F"), ("F全部(予定表K03・3つ全部K29を除く)", set(f_ids) - {"K03", "K29"}, "F")]
    runs += [(k, {k}, "所有者が決める") for k in OWNER]
    runs += [("F全部+K08+K15", set(f_ids) | set(OWNER), "両方")]
    names = {**{k: v[0] for k, v in FILTERS.items()}, **CHANGES, **{k: v[0] for k, v in OWNER.items()}}
    rows = []
    for label, on, kind in runs:
        d = run(book, ev, on, cache)
        keys = set(zip(d.side, d.end_i)) if len(d) else set()
        rows.append(dict(switch=label, group=kind, rule=names.get(label, ""), scenes=len(keys), entries=len(d),
                         same_as_now=len(keys & base_keys), new_scenes=len(keys - base_keys)))
    t = pd.DataFrame(rows)
    t.to_csv(out / "switches.csv", index=False, encoding="utf-8-sig")
    print(t.to_string(index=False))


if __name__ == "__main__":
    main()
