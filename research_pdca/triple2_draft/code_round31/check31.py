"""round31 の切って作り直す確かめ。1分足を判断の時で切り、最初から作り直して、同じ入り・同じ決まりの答え・同じ点になるか。
python check31.py <0〜7>  /  python check31.py report"""
import json
import sys

import lib31 as B
from lib31 import F, np, pd
import common
import build31 as Bd
import versions31 as V

WORK = B.SCR / "cut"
V1, V2 = "req", "shapes"


def picks():
    """8件: 抜けてすぐ・戻ってから・形の抜け、指標や次の足の決まりを通った版、直しで入れ替わった物を混ぜる。"""
    req = pd.read_csv(B.OUT / "scenes_req.csv", encoding="utf-8-sig")
    sh = pd.read_csv(B.OUT / "scenes_shapes.csv", encoding="utf-8-sig")
    out = []
    for d, tag, kinds in ((req, V1, ("A", "B", "S", "B", "S")), (sh, V2, ("A", "B", "S"))):
        for n, k in enumerate(kinds):
            c = d[d.kind == k]
            used = {t for _, t in out}
            c = c[~c.time.isin(used)]
            out.append((tag, c.iloc[(len(c) * (2 * n + 1)) // 10 % len(c)].time))
    return out


def dump(ctx, r):
    x = ctx.x(r)
    keep = {k: x[k] for k in ("calendar", "favour", "crisis", "big_fall", "conv_all", "wall_dist", "buildup", "axis_count",
                              "reversal", "ind", "dirs", "eight", "line_below", "drawable", "band", "confirm", "zone")}
    return json.dumps(dict(keep=keep, score=V.score(r, x)), sort_keys=True, default=str)


def run(tag, end=None):
    if end:
        cache = WORK / end.replace(" ", "_").replace(":", "")
        common.CACHE = F.CACHE = cache
    P, bars = B.load(end)
    Bd.switch("base")
    book = V.Rc.Book(P, bars)
    ctx = V.Ctx(book)
    d = pd.concat([Bd.pattern_rows("base", P, bars), Bd.shape_rows(P, bars, 3)], ignore_index=True)
    return book, ctx, V.choose(ctx, d, V.REQUIRED if tag == V1 else ())


if __name__ == "__main__":
    WORK.mkdir(parents=True, exist_ok=True)
    if sys.argv[1] == "report":
        t = pd.DataFrame([json.loads((WORK / f"r{n}.json").read_text()) for n in range(8)])
        t.to_csv(B.OUT / "check_cut.csv", index=False, encoding="utf-8-sig")
        print(t.to_string(index=False))
        sys.exit(0)
    n = int(sys.argv[1])
    tag, when = picks()[n]
    cols = ["time", "side", "kind", "entry", "stop", "g1", "neck", "retrace", "rr"]
    _, ctx, full = run(tag)
    a = next(r for r in full.itertuples() if r.time == when)
    want, want_x = [getattr(a, c) for c in cols], dump(ctx, a)
    book, ctx2, cut = run(tag, when)
    assert book.bars["M15"].end.max() <= np.datetime64(pd.Timestamp(when)) and book.bars["M1"].t.max() < pd.Timestamp(when)
    got = [r for r in cut.itertuples() if (r.time, r.side, r.kind) == (a.time, a.side, a.kind)]
    res = dict(version=tag, time=when, side=a.side, kind=a.kind,
               row_same=bool(got) and [getattr(got[0], c) for c in cols] == want, record_same=bool(got) and dump(ctx2, got[0]) == want_x,
               entries_before_same=int(sum(full.time <= when)) == len(cut))
    (WORK / f"r{n}.json").write_text(json.dumps(res))
    print(res)
