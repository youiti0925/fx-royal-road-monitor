"""実験。観測専用 / READY通知不可 / 売買未使用。
v6g: 入りの集め方と向きは v6f のまま。足すのは記録の列(5分足のダウ・落ち方のまっすぐさ)と、項目 K15 K25 K47〜K50 の中身の直し。どれも入りを止めない。
勝ち負け・出方は計算しない。入る判断の足より後は使わない。
python -B v6g.py scan A B DIR   /   python -B v6g.py cut CSV A B OUT"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import v6f                                                  # noqa: E402
from v6f import v6, v6b, v6e, v6d, np, pd, mir, EPS         # noqa: E402

v4 = v6d.v4
O, X_, U = "○", "×", "？"
WING = 2                                                    # score/score_c.py と同じ左右2本(2本後に確定)


# ---------------- A: 記録の列 ----------------
def swings(c, sg):
    """-> (山の足, 谷の足)。左右2本より厳しく高い/安い。売りは上下を返して読む。足 p の山谷は p+2 が閉じて確定。"""
    def f():
        lo, hi, _, _ = mir(c.d, sg)
        def side(a):
            s = pd.Series(a); left = s.rolling(WING).max().shift(1); right = s[::-1].rolling(WING).max().shift(1)[::-1]
            return np.flatnonzero((a > left.values + EPS) & (a > right.values + EPS))
        return side(hi), side(-lo)
    return c.m(("sw2", sg), f)


def m5_dow(c, sg, k, L):
    lo, hi, cl, _ = mir(c.d, sg); T, B = swings(c, sg)
    none = dict(m5_holds=U, lower_highs=None, fall_eff=None, m5_fall_pips=None)
    T = T[(T < L) & (T + WING <= k)]
    if not len(T): return none
    H = int(T[-1]); n = 0
    while n + 1 < len(T) and hi[T[-1 - n]] < hi[T[-2 - n]] - EPS: n += 1
    path = float(np.abs(np.diff(cl[H:L + 1])).sum()); fall = float(hi[H] - lo[L])
    B = B[(B < H) & (B + WING <= k)]
    return dict(m5_holds=U if not len(B) else O if lo[L] > lo[B[-1]] + EPS else X_, lower_highs=int(n),
                fall_eff=None if path <= 0 else round(fall / path, 2), m5_fall_pips=round(100 * fall, 1))


_extras = v6e.extras


def extras(c, size, r, v, k, iL):
    o = _extras(c, size, r, v, k, iL)
    o.update(m5_dow(c, r["sg"], k, int(iL) if iL is not None and iL >= 0 else int(v["stop_bar"])))
    return o


v6e.extras = extras
v6e.COLS += ["m5_holds", "lower_highs", "fall_eff", "m5_fall_pips"]


# ---------------- B: 項目の直し ----------------
_eval = v6b.evaluate


def evaluate(c, size, r, k, strategy, iL, s, q, st, pats):
    out = _eval(c, size, r, k, strategy, iL, s, q, st, pats)
    if out is None: return None
    km, f, v = out; sg = r["sg"]
    g = c.flow(size, sg, k)                                  # K15: 入りと同じ波(流れの始点→一番新しい端)
    v["k15"] = dict(value=O, why="", S=None, F=None) if not isinstance(g, str) else dict(value=X_ if g == "legdir" else U, why=g, S=None, F=None)
    if not isinstance(g, str): v["k15"].update(S=float(g["S"]), F=float(g["F"]), s=int(g["leg"]["s"]), e=int(g["leg"]["e"]))
    f["K15"] = v["k15"]["value"] == O
    cv = c.converge(v4.DTF[size], c.d.end["M5"][k]); n = cv["n"]          # K25: 右端の幅が左端より4分の1以上せまい
    if "幅pips_今" in n:
        w0, w1 = float(n["幅pips_始め"]), float(n["幅pips_今"])
        conv = bool(w0 > 0 and 0 < w1 <= .75 * w0 + EPS)
        inside = bool(conv and n["線の中"] and not n["どちらか抜けた"])
        v["k25g"] = dict(value=X_ if inside else O, w0=w0, w1=w1, conv=conv, between=bool(n["線の中"]), broke=bool(n["どちらか抜けた"]))
    else:
        v["k25g"] = dict(value=U, w0=None, w1=None, conv=None, between=None, broke=None)
    f["K25"] = v["k25g"]["value"] == O
    return km, f, v


v6b.evaluate = evaluate
_ans = v6b.answers


def answers(f, v, r, size, s):
    out = _ans(f, v, r, size, s)
    sg = r["sg"]; yn = lambda b: O if b else X_
    day = v["dirs"]
    way = lambda tf: U if not day[tf]["leg"] else yn(day[tf]["leg"] == sg)
    upper, wave, lower = v4.KTF[size], v4.DTF[size], "H4" if size == "BIG" else "H1"
    k45 = v["k45"]; ma = v["k45"]["ma"]
    line = yn(O in (out["K23"], out["K36"]))
    candle = yn(O in (out["K41"], out["K42"]))
    eight = {"上位足": way(upper), "ダウ": way(wave), "支え抵抗": line, "型": yn(O in (out["K33"], out["K38"])), "ローソク": candle,
             "指標": dict(yes=O, no=X_, unknown=U)[k45["value"]], "金利": out["K01"], "壁": out["K10"]}
    against, unknown = sum(x == X_ for x in eight.values()), sum(x == U for x in eight.values())
    osc = k45["osc"]
    five = {"ダウ": way(wave), "ライン": line, "平均線": U if ma is None else yn(ma), "オシレーター": U if osc is None else yn(osc), "値動き": candle}
    n5, u5 = sum(x == O for x in five.values()), sum(x == U for x in five.values())
    against_bb = "下へバンドウォーク" if sg > 0 else "上へバンドウォーク"
    six = dict(q1=way(wave), q2=line, q3=U if U in (way(upper), way(lower)) else yn(way(upper) == way(lower) == O),
               q4=U if ma is None or k45["state"] == "スクイーズ" else yn(ma and k45["bb"] != against_bb), q5=candle, q6=yn(v["stop_pips"] > 0))
    five_q = [six[x] for x in ("q1", "q2", "q3", "q5", "q6")]
    v["k47"] = eight; v["k48"] = dict(signs=eight, against=against, unknown=unknown); v["k49"] = dict(axes=five, n=n5, unknown=u5); v["k50"] = six
    out.update(K15=v["k15"]["value"], K25=v["k25g"]["value"], K47=O if unknown == 0 else U,
               K48=X_ if against >= 2 else O if against + unknown <= 1 else U,
               K49=O if n5 >= 3 else X_ if n5 + u5 < 3 else U,
               K50=X_ if X_ in five_q else O if all(x == O for x in five_q) else U)
    assert len(out) == 45
    return out


v6b.answers = answers
v6.answers = answers

if __name__ == "__main__":
    if sys.argv[1] == "cut": v6e.cut_check(sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), sys.argv[5])
    else: v6b.main(sys.argv[1:])
