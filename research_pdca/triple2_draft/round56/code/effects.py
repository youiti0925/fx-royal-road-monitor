"""56回目 点検役: AI の仮定を1つずつ、資料の言葉が許す一番ゆるい読みに替えて、入りの数と別々の押しの数だけを数える。
成績は計算しない。判断の足より後の足は読まない。元のコードは変えない(値の差し替えと、読み込んだ後の関数の差し替えだけ)。
    python effects.py small <名前> <出力フォルダ>   /   python effects.py big <名前> <出力フォルダ>"""
import json, os, pickle, sys
from multiprocessing import get_context
from pathlib import Path

sys.dont_write_bytecode = True
import numpy as np
import pandas as pd

R = Path(__file__).resolve().parents[3]
LADDERS = ["P05", "S3", "S4", "P15", "S2", "S1", "S6"]
# 名前: (小さい波の値の差し替え, 小さい波の関数の差し替え) / (大きい波 ...)。None = その版には無い仮定
SMALL = {
    "base": ({}, None),
    "deep786": (dict(A34="0.786", A35="0.786"), None),
    "pattern_band_off": (dict(A35="off"), None),
    "candle_anywhere": ({}, "candle"),
    "next_colour": (dict(A97="color"), None),
    "own_lows": ({}, "lows"),
    "crisis_against": ({}, "crisis"),
    "line_tfs": (dict(A64="H1,H4,M15,M30,D,W"), None),
    "higher_h1": (dict(A96="H1"), None),
    "per_push_off": (dict(A80="off"), None),
    "neck_once_off": (dict(A81="off"), None),
    "hour_gap_off": (dict(A77="-1", A82="-1"), None),
    "per_low": ({}, "low"),
    "size_limits": (dict(A30="400", A46="400", A27="99"), None),
    "pivot2": (dict(A19="2", A20="2"), None),
    "return_depth1": (dict(A38="1.0"), None),
    "return_fail_k28": (dict(A133="on"), None),
    "bc_k28": (dict(A129="valid"), None),
    # 下の2つは逆に「きびしく」した物(FIDELITY を見るため。提案ではない)
    "flag_line_not_counted": (dict(A100="off"), None),
    "wall_k28": ({}, "wall"),
}
BIG = {
    "base": ({}, None),
    "candle_anywhere": ({}, "candle"),
    "next_colour": ({}, "colour"),
    "own_lows": ({}, "lows"),
    "crisis_against": ({}, "crisis"),
    "line_tfs": ({}, "tfs"),
    "per_push_off": ({}, "push"),
    "per_low": ({}, "low"),
    "size_limits": (dict(P05="400本"), None),
    "pivot2": (dict(P02="左右2本", SH1="左右2本"), None),
    "same_day_off": ({}, "day"),
    "return_no_end": (dict(N64="off"), None),
    "wall_k28": ({}, "wall"),
    "wait_return": (dict(E07="抜けてから 100000 本まで"), None),
}


def bottom(m1, a, b, up):
    i, j = np.searchsorted(m1.t.values, [a, b])
    v = m1.l.values[i:j] if up else m1.h.values[i:j]
    return str(pd.Timestamp(m1.t.values[i + int(np.argmin(v) if up else np.argmax(v))]))


def walls(o, c, a, s, snap, entry):
    """まだ越えていない日足・週足の山谷。越えた = 終値で ATR×0.3 以上先、次の足も同じ向き(K28)。"""
    out = []
    for kind, i, price in snap:
        p, high = s * price, (kind == "H") == (s > 0)
        if p <= entry:
            continue
        k = 1 if high else -1
        j = np.arange(i + 1, len(c) - 1)
        if not ((k * (c[j] - p) > 0.3 * a[j]) & (k * c[j + 1] > k * c[j]) & (k * c[j + 1] > k * o[j + 1])).any():
            out.append(p)
    return out


def patch_small(kind):
    import candidates as C, rules as Q, values as V
    if kind == "low":                          # 1つの押しに1回: 押し = 波の端ではなく、底ごと
        import choose, inspect
        src = inspect.getsource(choose.select)
        new = src.replace('["side", "start_p", "end_i"]', '["side", "start_p", "end_i", "low_i"]')
        assert new != src
        exec(new, choose.__dict__)
    if kind == "candle":                       # 「ゾーンで反転が出ているか」: 押しの底から判断の足までの、帯の中のどの足でもよい
        def reversal_bar(D, r):
            lo, hi, s = V.num("A33"), V.num("A34"), r["s"]
            end, start = s * r["wave_end"], s * r["wave_start"]
            x, y = end - hi * (end - start), end - lo * (end - start)
            for i in sorted({r["ref_i"], r["ref_i"] + 1} | set(range(r["low_i"], r["i"] + 1))):
                if i > r["i"]:
                    continue
                if x <= D.l[i] <= y:
                    k = Q.candle_kind(D, i)
                    if k:
                        return i, k
            return None
        Q.reversal_bar = reversal_bar
    if kind == "lows":                         # 「安値切り上げ」: 形そのものの最後の谷が前の谷より高ければよい(旗・くさびは今のまま)
        old = Q.buildup_ok
        def buildup_ok(D, r):
            if r["form"] in ("HS", "C3") or (r["form"] == "SH" and r["shape"].startswith("tri")):
                return True
            return old(D, r)
        Q.buildup_ok = buildup_ok
    if kind == "wall":                         # K10 の壁を「越えた」とみなすのも K28(終値で ATR×0.3 以上、次の足が続く)
        def wall_price(self, s, T, entry):
            step = V.num("A50")
            found = [(np.floor(entry / step) + 1) * step]
            for tf in ("D", "W"):
                n = self.closed(tf, T)
                if n:
                    b = self.bars[tf]
                    found += walls(s * b.o.values[:n], s * b.c.values[:n], b.atr.values[:n], s, self.dow[tf][1][n - 1], entry)
            return min(found)
        Q.Ctx.wall_price = wall_price
    if kind == "crisis":                       # 「急落中の…買い」: 入る向きと逆の急な足だけ
        def crisis(self, entry_tf, T, s=None):
            s = self._s
            def sharp(tf, k):
                n, d = self.closed(tf, T), self.bars[tf]
                sl = slice(n - k, n)
                rng = d.h.values[sl] - d.l.values[sl]
                return bool(((rng >= V.num("A43") * d.atr.values[n - k - 1:n - 1]) & (s * (d.c.values[sl] - d.o.values[sl]) < 0)).any())
            return any(sharp(tf, k) for tf, k in zip((entry_tf, "H1", "H4"), [int(x) for x in V.nums("A52")]))
        old_dir = Q.Ctx.h4_direction
        def h4_direction(self, s, T):
            self._s = s
            return old_dir(self, s, T)
        Q.Ctx.h4_direction, Q.Ctx.crisis = h4_direction, crisis


def small_one(name):
    import data, rules, run
    bars = data.load_bars()
    ctx, pairs = rules.Ctx(bars), {}
    got, fun = run.evaluate(bars, ctx, name, pairs)
    e = bars[pairs[name].entry]
    for rows in got.values():
        for r in rows:
            r["bar_tf"] = pairs[name].entry
            r["bottom"] = bottom(bars["M1"], e.t.values[r["low_i"]], e.end.values[r["low_i"]], r["s"] > 0)
    return name, got, fun


def small(name):
    os.environ["SW_OVERRIDE"] = json.dumps(SMALL[name][0])
    sys.path.insert(0, str(R / "small_wave/code"))
    import choose, data
    data.load_bars()
    patch_small(SMALL[name][1])
    with get_context("fork").Pool(4) as p:
        got = p.map(small_one, LADDERS, chunksize=1)
    return {k: choose.pool({n: pd.DataFrame(d[k]) for n, d, _ in got}) for k in ("near", "far")}, {n: f for n, _, f in got}


def patch_big(kind):
    import finder as F, lines as L, record as Rc, rules as Q, candles as C
    choose = {}
    if kind == "candle":
        old = C.reversal_in_zone
        Rc.C.reversal_in_zone = lambda m15, points, lo, hi: old(m15, points + list(range(min(points[1:] or points), len(m15) - 1)), lo, hi)
    if kind == "colour":
        def goes_on(o, c, j, down=False):
            k = -1 if down else 1
            return bool(j + 1 < len(c) and k * c[j + 1] > k * o[j + 1])
        L.goes_on = F.goes_on = goes_on
        def continues(book, r):
            d = book.side[1 if r.side == "long" else -1]["E"]
            m = int(r.brk_i)
            return m + 1 < len(d) and bool(d.c.iat[m + 1] > d.o.iat[m + 1])
        Q.continues = continues
        import inspect
        src = inspect.getsource(Q.next_bar).replace("m15.c.iat[n] > m15.c.iat[m] and m15.c.iat[n] > m15.o.iat[n]", "m15.c.iat[n] > m15.o.iat[n]")
        assert src != inspect.getsource(Q.next_bar)
        exec(src, Q.__dict__)
    if kind == "lows":
        old = Q.RULES["K27"]
        def k27(r, x, ind):
            if old(r, x, ind) or r.form == "hs":
                return True
            if r.kind == "S":
                return str(r.shape).startswith("tri")
            s = 1 if r.side == "long" else -1
            v = BOOK[0].side[s]["E"].l.values
            return bool(v[int(r.low2_i)] > v[int(r.test1_i)])
        Q.RULES["K27"] = k27
    if kind == "crisis":
        Q.RULES["K06"] = lambda r, x, ind: not (x["crisis_fall"] or x["big_fall"])
    if kind == "wall":
        def wall_ahead(book, T, sign, entry, atr):
            found = [((np.floor(entry / Rc.ROUND_STEP) + 1) * Rc.ROUND_STEP, "キリ番")]
            for tf, nm in (("D", "日足の線"), ("W", "週足の線")):
                n = book.closed(tf, T)
                if n:
                    b = book.side[sign][tf]
                    found += [(p, nm) for p in walls(b.o.values[:n], b.c.values[:n], b.atr.values[:n], sign, book.states[tf][1][n - 1], entry)]
            p, nm = min(found)
            return float((p - entry) / atr), float(p), nm
        Rc.wall_ahead = wall_ahead
    if kind == "tfs":
        old = Rc.one
        def one(book, r):
            x = old(book, r)
            s = 1 if r.side == "long" else -1
            T = np.datetime64(pd.Timestamp(r.time))
            atr = float(book.view(s, "E", T).atr.values[-1])
            entry, stop, target, neck, low = s * r.entry, s * r.stop3, s * r.g1, s * r.neck, s * r.low
            for tf in ("D", "H1"):
                d = book.view(s, tf, T)
                if len(d) < 30:
                    continue
                fl = [z for z in L.flip_lines(d) if z["hi"] >= low - Rc.OVERLAP * atr and z["lo"] <= neck + Rc.OVERLAP * atr]
                sl = L.slanted(d)
                hz = {n: L.four_filters(d, [], p) for n, p in (("ネック", neck), ("損切り", stop))}
                ok, fl, lv = Rc.good_lines(d, entry, target, sl, fl, hz, neck, stop)
                x["axis_c"] |= bool(fl)
                x["line_below"] |= bool(ok or fl or "損切り" in lv)
                x["drawable"] |= bool(ok or fl or lv)
            x["eight"] = Rc.eight_items(x); x["five"] = Rc.five_axes(x); x["six"] = Rc.six_questions(x)
            return x
        Rc.one = one
    if kind == "low":                          # 1つの押しに1回: 押し = 波の端ではなく、底ごと(C01 と C06)
        import inspect, textwrap
        src = inspect.getsource(Q.one_line)
        new = src.replace('["side", "end_i"]', '["side", "end_i", "low_i"]')
        assert new != src
        exec(new, Q.__dict__)
        src = textwrap.dedent(inspect.getsource(Q.Judge.choose))
        new = src.replace('["side", "end_i", "kind"]', '["side", "end_i", "low_i", "kind"]')
        assert new != src
        exec(new, Q.__dict__)
        Q.Judge.choose = Q.__dict__.pop("choose")
    if kind == "push":
        choose["limits"] = ("direction",)
    if kind == "day":
        choose["limits"] = ("neckline",)
    return choose


BOOK = []


def big(name):
    os.environ["BW_OVERRIDE"] = json.dumps(BIG[name][0], ensure_ascii=False)
    sys.path.insert(0, str(R / "big_wave/code"))
    kw = patch_big(BIG[name][1])
    import finder as F, rules as Q
    P, bars, _, rows = F.load()
    J = Q.Judge(P, bars, rows)
    BOOK.append(J.book)
    e, m1, out = J.book.bars["E"], J.book.bars["M1"], {}
    for v, sell, tg in (("ver1", False, "wave"), ("ver2", True, "wave"), ("ver1_near", False, "h4last"), ("ver2_near", True, "h4last")):
        d = J.choose(sell, target=tg, **kw)
        out[v] = d.assign(bottom=[bottom(m1, e.t.values[int(r.low_i)], e.end.values[int(r.low_i)], r.side == "long") for r in d.itertuples()])
    return out, {}


if __name__ == "__main__":
    kind, name, res = sys.argv[1:4]
    got = small(name) if kind == "small" else big(name)
    Path(res, f"{kind}_{name}.pkl").write_bytes(pickle.dumps(got))
    for k, d in got[0].items():
        back = (d.etype == "戻り") if kind == "small" else d.kind.isin(("B", "T"))
        print(kind, name, k, "抜け", int((~back).sum()), "戻り", int(back.sum()), "入り", len(d), "別々の押し", len(set(zip(d.side, d.bottom))), flush=True)
