"""点検(52回目): 小さい波の入りで「根拠の線」に数えた線を1本ずつ見る。判断の足まで。成績は計算しない。
どの線も、その足(M15・H1・H4)の、判断の時までに閉じた足だけで見る(調査のコードの ctx.lines と同じ配列)。"""
import os, sys, pickle
from pathlib import Path
from multiprocessing import get_context
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
OUT = HERE.parent
CODE = HERE.parents[2] / "small_wave/code"
sys.path.insert(0, str(CODE))
import numpy as np, pandas as pd
import candidates as C, choose, data, rules, run, structure as S, values as V

BRK = 0.3            # K28 の抜けの幅
orig_support = rules.line_support


def opens(ctx, s, tf, T):
    n = ctx.closed(tf, T)
    return s * ctx.bars[tf].o.values[max(0, n - V.whole("A54")):n]


def crossings(c, level, a):
    """終値が線を ATR×0.3 以上越えて反対側へ移った回数と、最後の側(+1 上 / -1 下)。"""
    st, n = 0, 0
    for x, y, z in zip(c, np.broadcast_to(level, len(c)), a):
        now = 1 if x > y + BRK * z else (-1 if x < y - BRK * z else 0)
        if now and st and now != st:
            n += 1
        if now:
            st = now
    return n, st


def slanted(ctx, s, tf, T, entry, low):
    x = ctx.lines(s, tf, T)
    best = rules.steepest(rules.slanted_all(x["h"], x["l"], x["a"], x["hs"], x["ls"], "support"))
    if best is None:
        return None
    o, c, a, n = opens(ctx, s, tf, T), x["c"], x["a"], len(x["c"])
    i = np.arange(n)
    y = best["ya"] + best["slope"] * (i - best["a"])
    body = (np.minimum(o, c) < y) & (y < np.maximum(o, c))
    under = c < y - BRK * a
    ia, ib = best["a"], best["b"]
    last_pt = max([ib] + best["touches"])
    after = under[ib + 1:]
    cont = [k for k in range(ib + 1, n - 1) if under[k] and c[k + 1] < c[k] and c[k + 1] < o[k + 1]]
    return dict(tf=tf, value=float(y[-1]), counted=bool(y[-1] <= entry), wrong_side=bool(y[-1] > entry),
                bodies_between=int(body[ia + 1:ib].sum()), closed_under_between=int(under[ia + 1:ib].sum()),
                closed_under_after=int(after.sum()), k28_break_after=len(cont),
                still_broken=bool(crossings(c[ib:], y[ib:], a[ib:])[1] == -1),
                worn=int(crossings(c[ia + 1:], y[ia + 1:], a[ia + 1:])[0]),
                inner=int(sum(ia < j < last_pt for j in set(best["touches"] + [ib])) ), span=int(last_pt - ia),
                dist_entry_atr=float((entry - y[-1]) / a[-1]), dist_low_atr=float((low - y[-1]) / a[-1]), age=int(n - 1 - last_pt))


def strong(ctx, s, tf, T, entry, stop):
    x = ctx.lines(s, tf, T)
    near = np.abs(x["prices"] - stop) <= V.num("A63") * x["atr"]
    if near.sum() < V.whole("A62"):
        return None
    lv = float(np.median(x["prices"][near]))
    n, side = crossings(x["c"], stop, x["a"])
    raw = np.sign(x["c"] - stop); raw = raw[raw != 0]
    return dict(tf=tf, touches=int(near.sum()), median=lv, wrong_side=bool(lv > entry), breaks=n, breaks_any=int((np.diff(raw) != 0).sum()),
                still_broken=bool(side == -1), higher=tf == "H4", round_=bool(abs(stop - round(stop)) <= 0.5 * x["atr"]))


def flip_list(ctx, s, tf, T, entry, lev, ref, a0):
    x = ctx.lines(s, tf, T)
    band, out = V.num("A61"), []
    for z in rules.flip_moments(x["h"], x["l"], x["c"], x["a"], x["hs"]):
        if z["lo"] <= lev + band * a0 and z["hi"] >= ref - band * a0:
            mid = (z["lo"] + z["hi"]) / 2
            n, side = crossings(x["c"], mid, x["a"])
            t = int((np.abs(x["prices"] - mid) <= 0.5 * x["atr"]).sum())
            out.append(dict(tf=tf, lo=z["lo"], hi=z["hi"], wrong_side=bool(entry < z["lo"]), inside=bool(z["lo"] <= entry < z["hi"]),
                            touches=t, breaks=n, still_broken=bool(side == -1)))
    return out


def sources(ctx, D, r, T):
    s, t = r["s"], r["i"]
    entry, lev = D.c[t], s * r["level"]
    ref = min(D.l[r["low_i"]], D.l[r["ref_i"]])
    out = dict(slant=[], strong=[], flip=[])
    for tf in V.words("A64"):
        q = slanted(ctx, s, tf, T, entry, D.l[r["low_i"]]);  out["slant"] += [q] if q else []
        q = strong(ctx, s, tf, T, entry, s * r["stop"]);     out["strong"] += [q] if q else []
        out["flip"] += flip_list(ctx, s, tf, T, entry, lev, ref, D.a[t])
    return out


# 数え直しの読み(どれも調査の決まりではなく、点検で数えるだけ)
#  word     : 値段の逆側にある線・割れたまま(終値で ATR×0.3 以上)の線を外す
#  worn     : word + 3回以上割れた線も外す(資料は「信頼度大幅低下」。外せとは書いていない)
#  anybreak : word + 一度でも割れた線も外す(資料には無い、いちばん厳しい読み)
#  body     : word + 端の2点の間で実体を横切る斜め線も外す(K21 所有者未決)
#  near     : word + 押しの底から足の ATR×0.5 より離れた斜め線も外す(近さは K19・K37 所有者未決)
MODES = ("word", "worn", "anybreak", "body", "near")


def ok_slant(q, mode):
    good = q["counted"] and not q["still_broken"]
    if mode == "worn":
        good = good and q["worn"] < 3
    if mode == "anybreak":
        good = good and q["closed_under_after"] == 0
    if mode == "body":
        good = good and q["bodies_between"] == 0
    if mode == "near":
        good = good and abs(q["dist_low_atr"]) <= 0.5
    return good


def ok_strong(q, mode):
    good = not q["wrong_side"] and not q["still_broken"]
    if mode == "worn":
        good = good and q["breaks"] < 3
    if mode == "anybreak":
        good = good and q["breaks"] == 0
    return good


def ok_flip(q, mode):
    return not q["wrong_side"] and not q["still_broken"] and not (mode == "worn" and q["breaks"] >= 3)


def support_with(mode):
    def f(ctx, D, r, T):
        z = sources(ctx, D, r, T)
        flip = any(ok_flip(q, mode) for q in z["flip"])
        return flip, bool(flip or any(ok_slant(q, mode) for q in z["slant"]) or any(ok_strong(q, mode) for q in z["strong"]))
    return f


def hs_neck(D, r):
    """三尊の首(2点の線)が、右の肩より前に終値で抜けていたか(首2の後〜右肩まで)。"""
    n1, n2, p2 = r["hs_n1"], r["hs_n2"], r["hs_p2"]
    i = np.arange(n2 + 1, p2 + 1)
    y = D.h[n1] + (D.h[n2] - D.h[n1]) / (n2 - n1) * (i - n1)
    k = np.arange(n1 + 1, n2)
    yk = D.h[n1] + (D.h[n2] - D.h[n1]) / (n2 - n1) * (k - n1)
    return int((D.c[i] >= y + BRK * D.a[i]).sum()), int(((np.minimum(D.o[k], D.c[k]) < yk) & (yk < np.maximum(D.o[k], D.c[k]))).sum())



def one(name):
    bars = data.load_bars(); ctx, pairs = rules.Ctx(bars), {}
    base, _ = run.evaluate(bars, ctx, name, pairs)
    P = pairs[name]; rows = []
    for tg, rr in base.items():
        for r in rr:
            D, T = P.D[r["s"]], np.datetime64(pd.Timestamp(r["time"]))
            z = sources(ctx, D, r, T)
            f0, l0 = orig_support(ctx, D, r, T)
            assert f0 == bool(z["flip"]) and l0 == bool(z["flip"] or z["strong"] or any(q["counted"] for q in z["slant"]))
            info = rules.judge(ctx, P, r, explain=True)[1]
            x = dict(target=tg, ladder=name, side=r["side"], time=r["time"], etype=r["etype"], form=r["form"], axes=info["axes"], five=info["five"],
                     axis_a=info["axis_a"], axis_b=info["axis_b"], axis_c=info["axis_c"], z=z, rr_entry=r["entry"])
            for m in MODES:
                rules.line_support = support_with(m); x[f"keep_{m}"] = rules.judge(ctx, P, r) or "ok"; rules.line_support = orig_support
            if r["form"] == "HS":
                x["neck_broken_early"], x["neck_bodies"] = hs_neck(D, r)
            rows.append(x)
    alt = {}
    for m in MODES:
        rules.line_support = support_with(m)
        got, _ = run.evaluate(bars, ctx, name, pairs)
        rules.line_support = orig_support
        alt[m] = {k: pd.DataFrame(v) for k, v in got.items()}
    return name, {k: pd.DataFrame(v) for k, v in base.items()}, rows, alt


if __name__ == "__main__":
    data.load_bars()
    with get_context("fork").Pool(4) as p:
        got = p.map(one, ["P05", "S3", "S4", "P15", "S2", "S1", "S6"], chunksize=1)
    pickle.dump(got, open(sys.argv[1], "wb"))
