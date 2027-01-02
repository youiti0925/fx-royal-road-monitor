"""57回目: 所有者に聞く絵の例を、固定の種で引く。引き直さない。成績は計算しない。判断の足より後は絵に使わない。
    python pick.py <collect.py の USDJPY の pickle のフォルダ>      -> ../picks.json
問1: 小さい波(利確=波の端の一覧)で、帯の深い側を 78.6% にした時に増える入りのうち、戻りが 61.8% より深く 78.6% 以内の物。
問2: 大きい波 版1で、底が新しくなったらまた入る時に増える入りのうち、同じ波で前に形(入り)があり、その判断の後に
     もっと深い底を付けて、そこで新しい形ができた物。1回目 = その波の前の入り(あれば一番早い物)、無ければ
     資料の決まりを全部通った一番早い形。
     最初の引き(2026-12-26)は「形」に決まりを通らない候補まで入れていて、波の 4% しか戻っていない形が1回目になった。
     絵を描く前に直して、同じ種 57 で引き直した(1回だけ)。"""
import json
import os
import pickle
import random
import sys
from pathlib import Path

sys.dont_write_bytecode = True
assert not os.environ.get("SW_CUT")
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE.parents[1] / "round56/code"))
import pandas as pd

import effects as E

SEED = 57
RES = Path(sys.argv[1])
load = lambda n: pickle.loads((RES / f"{n}_USDJPY.pkl").read_bytes())


def q1():
    sys.path.insert(0, str(ROOT / "small_wave/code"))
    import data
    bars = data.load_bars()
    key = ["ladder", "time", "side", "etype", "form"]
    base, got = load("small_base")["far"], load("small_deep786")["far"]
    old = set(map(tuple, base[key].values.tolist()))
    new = got[[tuple(r) not in old for r in got[key].values.tolist()]]
    brk = new.brk_retrace.fillna(new.retrace) if "brk_retrace" in new else new.retrace
    pool = new[(new.retrace > 0.618) & (brk > 0.618) & (new.retrace <= 0.786)].sort_values(["time", "ladder", "side"]).reset_index(drop=True)
    info = dict(added=len(new), lost=len(old - set(map(tuple, got[key].values.tolist()))), pool=len(pool))
    out = []
    for i in random.Random(SEED).sample(range(len(pool)), 2):
        r = pool.iloc[i]
        e = bars[r.bar_tf]
        s, a, b = int(r.s), float(r.wave_start), float(r.wave_end)
        low = float(e.l.iat[int(r.low_i)] if s > 0 else e.h.iat[int(r.low_i)])
        depth = (b - low) / (b - a)
        assert 0.618 < depth <= 0.786 + 1e-6 and abs(depth - r.retrace) < 1e-3, (depth, r.retrace)
        out.append(dict(q=1, pool_no=int(i), ladder=r.ladder, side=r.side, etype=r.etype, form=r.form, time=r.time, entry=float(r.entry), stop=float(r.stop),
                        start_time=str(e.t.iat[int(r.start_i)]), wave_start=a, end_time=str(e.t.iat[int(r.end_i)]), wave_end=b,
                        l618=b - 0.618 * (b - a), l786=b - 0.786 * (b - a), retrace=float(r.retrace), bottom=r.bottom))
    return info, out


def passed_shapes(Q, J):
    """資料の決まりを全部通った形の行(版1)。「1つの押しに1回」と利確2倍で落とす前の物。入りにならなかった形もここに入る。
    決まりを通らない形(波の浅い所の小さい形など)は「形」と数えない。"""
    import inspect
    import textwrap
    src = textwrap.dedent(inspect.getsource(Q.Judge.choose))
    for a, b in (('.drop_duplicates(["side", "end_i", "kind"])', ""), ("d = rr_filter(d)", "d = d")):
        assert src.count(a) == 1, a
        src = src.replace(a, b)
    ns = dict(Q.__dict__)
    exec(src, ns)
    return ns["choose"](J, False, limits=())


def q2():
    for m in ("values", "rules", "shapes", "data", "candidates"):
        sys.modules.pop(m, None)
    sys.path[0:0] = [str(ROOT / "big_wave/code")]
    import finder as F
    import rules as Q
    P, bars, _, rows = F.load()
    passed = passed_shapes(Q, Q.Judge(P, bars, rows))
    e, m1 = bars["E"], bars["M1"]
    key = ["time", "side", "kind"]
    base, got = load("big_base")["ver1"], load("big_per_low")["ver1"]
    old = set(map(tuple, base[key].values.tolist()))
    new = got[[tuple(r) not in old for r in got[key].values.tolist()]].sort_values(["i", "side"])

    def low_of(r):
        k = int(r.low_i)
        return float(e.l.iat[k]) if r.side == "long" else float(e.h.iat[k])

    def first_of(r):
        """同じ波(向き・端の足・始まり)の、前の入り(無ければ前の形)で、その判断の後にもっと深い底が付いた物。"""
        s = 1 if r.side == "long" else -1
        for what, d in (("entry", got), ("shape", passed)):
            x = d[(d.side == r.side) & (d.end_i == r.end_i) & (d.wave_start_h4 == r.wave_start_h4) & (d.i < r.low_i)]
            x = x[[s * (low_of(y) - low_of(r)) > 1e-9 for y in x.itertuples()]]
            if len(x):
                return what, x.sort_values("i").iloc[0]
        return None

    pool = [(r, f) for r in new.itertuples() for f in [first_of(r)] if f]
    info = dict(added=len(new), lost=len(old - set(map(tuple, got[key].values.tolist()))), pool=len(pool),
                pool_first_entry=sum(f[0] == "entry" for _, f in pool), pool_first_shape_only=sum(f[0] == "shape" for _, f in pool))
    bt = lambda k, up: E.bottom(m1, e.t.values[k], e.end.values[k], up)
    out = []
    for i in random.Random(SEED).sample(range(len(pool)), 2):
        r, (what, f) = pool[i]
        up = r.side == "long"
        # 新しい底 = 1回目の判断の後、2回目の判断の足までの本当の一番端(2つ目の形の中の底はこれより内側のことがある)
        z = m1[(m1.t >= e.end.iat[int(f.i)]) & (m1.t < pd.Timestamp(r.time))]
        k = z.l.idxmin() if up else z.h.idxmax()
        new = (str(z.t.loc[k]), float(z.l.loc[k] if up else z.h.loc[k]))
        assert (low_of(f) - new[1] if up else new[1] - low_of(f)) > 1e-9
        out.append(dict(q=2, pool_no=int(i), side=r.side, etype=r.kind, time=r.time, entry=float(r.entry), stop=float(r.stop),
                        wave_start=float(r.wave_start), wave_end=float(r.wave_end), start_time=str(e.t.iat[int(r.end_i)]),
                        first_what=what, first_time=str(pd.Timestamp(e.end.iat[int(f.i)])), first_entry=float(f.entry),
                        first_low_time=bt(int(f.low_i), up), first_low=low_of(f),
                        new_low_time=new[0], new_low=new[1], shape_low=low_of(r)))
    return info, out


if __name__ == "__main__":
    i1, a = q1()
    i2, b = q2()
    json.dump(dict(seed=SEED, q1=i1, q2=i2, picks=a + b), open(HERE.parent / "picks.json", "w"), ensure_ascii=False, indent=1)
    print(json.dumps(dict(q1=i1, q2=i2)))
    for p in a + b:
        print(json.dumps(p, ensure_ascii=False))
