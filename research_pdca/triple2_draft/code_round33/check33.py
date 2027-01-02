"""round33 の切って作り直す確かめ。1分足を判断の時で切り、最初から作り直して、同じ入り・同じ決まりの答えになるか。
python check33.py <入り番号> / python check33.py report。成績は計算しない。"""
import json
import sys

import lib33 as B
from lib33 import F, np, pd
import common
import build33 as Bd
import rules33 as Q
import steps33 as St
import records33 as Rec

WORK = B.SCR / "cut"
PICKS = (1, 5, 9, 12, 14, 18, 22, 23)
RULES_3B = St.add(Q.OLD, "K27_H4", "K23")
COLS = ["time", "side", "kind", "entry", "stop", "g1", "neck", "retrace", "rr", "wave_start", "wave_end", "near_high", "near_low", "stop_pips"]


def answers(ctx, r):
    x = ctx.x(r)
    keep = {k: x[k] for k in ("calendar", "favour", "crisis", "big_fall", "conv_all", "wall_dist", "buildup", "reversal", "eight", "line_below",
                              "drawable", "band", "in_zone", "zone", "k23", "m15_favour", "contraction")}
    rules = [name for name, ks in Rec.NEW_RULES if not all(Q.passes(k, r, x) for k in ks)]
    return json.dumps(dict(keep=keep, fails=rules), sort_keys=True, default=str)


def build(entry, P, bars):
    rules = RULES_3B if entry.steps == entry.steps and str(entry.steps).startswith("3b") else Q.OLD
    lines = "o_end" if (entry.in_owner and entry.kind == "S") else "s_end"
    Bd.switch()
    ctx = Q.Ctx(Q.Rc.Book(P, bars), rows={n: Bd.make(n, P, bars) for n in ("end", lines)})
    return ctx, Q.choose(ctx, St.cfg(rules, ("end", lines)))


if __name__ == "__main__":
    WORK.mkdir(parents=True, exist_ok=True)
    if sys.argv[1] == "report":
        t = pd.DataFrame([json.loads((WORK / f"r{n}.json").read_text()) for n in PICKS])
        t.to_csv(B.OUT / "check_cut.csv", index=False, encoding="utf-8-sig")
        print(t.to_string(index=False))
        sys.exit(0)
    n = int(sys.argv[1])
    e = pd.read_csv(B.OUT / "entries.csv", encoding="utf-8-sig")
    entry = next(e[e.entry_no == n].itertuples())
    when = entry.time

    def run(end=None):
        if end:
            common.CACHE = F.CACHE = WORK / end.replace(" ", "_").replace(":", "")
        P, bars = B.load(end)
        ctx, d = build(entry, P, bars)
        hit = [r for r in d.itertuples() if (r.time, r.side, r.kind) == (entry.time, entry.side, entry.kind)]
        assert hit, "入りが出ない"
        return ctx, d, hit[0]

    ctx, full, a = run()
    want, want_x = [str(getattr(a, c)) for c in COLS], answers(ctx, a)
    ctx2, cut, b = run(when)
    book = ctx2.book
    assert book.bars["M15"].end.max() <= np.datetime64(pd.Timestamp(when)) and book.bars["M1"].t.max() < pd.Timestamp(when)
    res = dict(entry_no=n, time=when, side=entry.side, kind=entry.kind, row_same=[str(getattr(b, c)) for c in COLS] == want,
               rules_same=answers(ctx2, b) == want_x, entries_before_same=int((full.time <= when).sum()) == len(cut))
    (WORK / f"r{n}.json").write_text(json.dumps(res))
    print(res)
