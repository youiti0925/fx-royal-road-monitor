"""55回目: 所有者が ○ とした24の形が、新しい決まりで失われないか。判断の足まで。成績は計算しない。
    SW_CACHE を runall.py と同じにして  python owner24.py"""
import os
import pickle
import subprocess
import sys
import json
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
RESEARCH = HERE.parents[2]
sys.path.insert(0, str(RESEARCH / "small_wave/code"))
sys.path.insert(0, str(HERE))
import numpy as np
import pandas as pd

M5_LADDERS = ["S3", "S4", "P15", "S2", "S1", "S6"]


def found(out):
    """候補の行のうち、24の形の時刻・向きに当たる物(足の組のうち入る足が M5 の物)。"""
    import candidates as C, data, run
    bars = data.load_bars()
    o = pd.read_csv(RESEARCH / "triple2_draft/round42/owner24_points.csv")
    got = {int(n): [] for n in o.number}
    for name in C.ladders():
        if C.ladders()[name][1] != "M5":
            continue
        rows = run.candidates_of(bars, name, {})
        for r in o.itertuples():
            got[int(r.number)] += [f"{name}:{x['form']}:{x['etype']}" for x in rows if x["time"] == r.time and x["side"] == r.side]
    Path(out).write_bytes(pickle.dumps(got))


def main():
    import candidates as C, data, values as V
    from runall import S_OFF
    bars = data.load_bars()
    M5 = bars["M5"].reset_index(drop=True)
    o = pd.read_csv(RESEARCH / "triple2_draft/round42/owner24_points.csv")
    assert len(o) == 24
    D = {s: C.Side(M5, s) for s in (1, -1)}
    k_ = V.num("A17")
    res = []
    for r in o.itertuples():
        s = 1 if r.side == "long" else -1
        d = D[s]
        t = int(np.searchsorted(M5.end.values, np.datetime64(pd.Timestamp(r.time))))
        assert pd.Timestamp(M5.end.iat[t]) == pd.Timestamp(r.time)
        off = t - r.brk
        pts = [int(x) + off for x in r.pts.split(";")]
        necks = [int(float(x)) + off for x in str(r.necks).split(";")]
        if r.form == "hs":
            n1, n2 = necks
            line = lambda i: d.h[n1] + (d.h[n2] - d.h[n1]) / (n2 - n1) * (i - n1)
            start = n2 + 1
        else:
            n2 = max(necks, key=lambda n: d.h[n])
            line = lambda i: d.h[n2] + 0.0 * i
            start = n2 + 1
        k = np.arange(start, t)
        over = k[d.c[k] > line(k) + k_ * d.a[k]]
        x = dict(number=r.number, form=r.form, side=r.side,
                 break_bar_beyond=bool(d.c[t] > line(t) + k_ * d.a[t]),
                 crossed=bool(d.c[t - 1] <= line(t - 1) + k_ * d.a[t - 1]),
                 crossed_strict=bool(d.c[t - 1] <= line(t - 1)),
                 earlier_valid_breaks=len(C.valid_breaks(d, over, t)),
                 shoulder_closed_through=bool(r.form == "hs" and (d.c[pts[-1] + 1:t + 1] < d.l[pts[-1]]).any()),
                 neck_extreme_gap_atr=np.nan, break_of_real_extreme=True)
        if r.form != "hs":
            top = float(d.h[min(pts) + 1:max(pts)].max())
            x["neck_extreme_gap_atr"] = round(float((top - d.h[n2]) / d.a[t]), 2)
            x["break_of_real_extreme"] = bool(d.c[t] > top + k_ * d.a[t] and d.c[t - 1] <= top + k_ * d.a[t - 1])
        res.append(x)
    res = pd.DataFrame(res)
    cache = Path(os.environ["SW_CACHE"])
    got = {}
    for name, ov in (("old", S_OFF), ("new", {})):
        out = cache.parent / f"owner24_{name}.pkl"
        env = dict(os.environ)
        env.pop("SW_OVERRIDE", None)
        if ov:
            env["SW_OVERRIDE"] = json.dumps(ov)
        subprocess.run([sys.executable, str(HERE / "owner24.py"), "found", str(out)], env=env, check=True)
        got[name] = pickle.loads(out.read_bytes())
    for name in got:
        res[f"candidate_{name}"] = [" ".join(sorted(set(got[name][int(n)]))) for n in res.number]
    res.to_csv(HERE.parent / "owner24_check.csv", index=False, encoding="utf-8-sig")
    print(res.to_string(index=False))
    print("当たる候補がある数 前", int((res.candidate_old != "").sum()), "今", int((res.candidate_new != "").sum()),
          "前にあって今は無い", list(res.number[(res.candidate_old != "") & (res.candidate_new == "")]))


if __name__ == "__main__":
    if sys.argv[1:2] == ["found"]:
        found(sys.argv[2])
    else:
        main()
