"""round34: 入りの種類を足す(抜け+戻り、下の足)。round32 の部品を読んで使う。
どの値も判断の足まで。勝ち負け、利確や損切りに届いたかは計算しない(判断の足より後の足は読まない)。
戻りの入りは「入る足を1本ずつ前に進めて、その足までで決める」。"""
import os
import sys
from pathlib import Path
from types import SimpleNamespace

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
REPO = HERE.parents[2]
SCR = Path(os.environ.get("R34_SCR", "/tmp/claude-0/s/297670254253/scratchpad/r34"))
os.environ.setdefault("TRIPLE2_CACHE", str(SCR / "cache"))
sys.path.insert(0, str(ROOT / "code_round32"))
import s32 as Z
import rules32 as R

import numpy as np
import pandas as pd

W, G, S, E, B = Z.W, Z.G, Z.S, Z.E, Z.B
OUT = ROOT / "round34"
MAIN = ("S1", "S6")                       # 1時間足の波 → 5分足 / 15分足(round32 の 108 と同じ)
NAMES = {"S1": "1時間足の波→5分足", "S6": "1時間足の波→15分足", "S4": "1時間足の波→1分足", "S2": "30分足の波→5分足"}
TOUCH = 0.3       # 線に戻ったとみなす幅 ATR×0.3(AIの仮定。資料「線でなくゾーンで待つ」に幅は無い)
BACK = 0.3        # 線の向こうへ終値で ATR×0.3 戻ったら失敗(資料K28の抜けの幅を当てたのは AIの仮定)


class Lite(Z.Lad):
    """s32.Lad の c3 / c2 / recs をそのまま使う。25回目の Ladder のうち要る物だけ作る(1分足でも軽い)。"""

    def __init__(self, P, bars, name):
        self.name, self.cache = name, {}
        C = W.context(P, bars, name)
        X = SimpleNamespace(C=C, D={}, sl3b={}, sh3b={})
        for s in (1, -1):
            D = W.side_data(C, s)
            D.o = (C.E if s > 0 else W.mirror(C.E)).o.values
            hi, lo = W.pivot_flags(D.h, D.l, 3)
            X.D[s], X.sh3b[s], X.sl3b[s] = D, np.nonzero(hi)[0], np.nonzero(lo)[0]
        self.X = X
        self.wave, self.entry = B.LADDERS[name][0], B.LADDERS[name][1]


class Book:
    def __init__(self, names, P=None, bars=None):
        if bars is None:
            P, bars = Z.load()
        self.P, self.bars = P, bars
        self.lad = {n: Lite(P, bars, n) for n in names}


def breaks(Ld):
    """抜けの足(線ごとの最初の抜け)の行。round32 の BASE32+形(3点) と同じ条件。2倍の決まりはまだ掛けない。"""
    X, rows = Ld.X, []
    for s in (1, -1):
        D, recs = X.D[s], Ld.recs(s, True, True)
        h, l, c, a = (np.asarray(x, float) for x in (D.h, D.l, D.c, D.a))
        sh, sl = S.pivots(h, l)
        for t in sorted(recs):
            r = recs[t]
            j, p, i0, e5, L, ret, start, end, share = r
            if not (G.LO <= ret <= G.HI):
                continue
            for form in ("C3", "C2"):
                x = Ld.c3(s, t, r, False, 0.3) if form == "C3" else Ld.c2(s, t, r, False, 0.3)
                if x:
                    row = Z.make_row(Ld, s, t, r, L, x["level"], form, low3_i=x["a2"], a1=x["a1"], etype="抜け")
                    if row:
                        rows.append(row)
            _, hit = S.detect(h, l, c, a, sh, sl, t, e5, end - start, G.MINBARS, 136, npts=3)
            if hit:
                line = h[hit["s"]] + (h[hit["b"]] - h[hit["s"]]) / (hit["b"] - hit["s"]) * (t - hit["s"])
                row = Z.make_row(Ld, s, t, r, hit["low_bar"], line, "SH", low3_i=-1, a1=-1, shape=hit["shape"],
                                 s_i=hit["s"], b_i=hit["b"], c1_i=hit["c1"], c2_i=hit["c2"], etype="抜け")
                if row:
                    rows.append(row)
    return rows


def retests(Ld, brk, touch=TOUCH, turn="close"):
    """抜けた線まで戻って、入る向きに返した足。波の端を超えた・線の向こうへ戻った・別の押しになった、で打ち切り。
    損切りの値段に一度でも届いた物は dead=True(使わない。数だけ残す)。"""
    X, rows = Ld.X, []
    for b in brk:
        s = 1 if b["side"] == "long" else -1
        D, recs = X.D[s], Ld.recs(s, True, True)
        t0, ref, e5 = b["i"], b["ref_i"], b["end_i"]
        r0 = (b["j"], b["start_p"], b["start_i"], e5, b["low_i"], b["retrace"], s * b["wave_start"], s * b["wave_end"], 0.0)
        if b["form"] == "SH":
            si, bi = b["s_i"], b["b_i"]
            line = lambda i: D.h[si] + (D.h[bi] - D.h[si]) / (bi - si) * (i - si)
            c1, c2 = b["c1_i"], b["c2_i"]
            other = lambda i: D.l[c1] + (D.l[c2] - D.l[c1]) / (c2 - c1) * (i - c1)
            # 形の線は、抜けを探す時と同じく「形の長さより先へ伸ばさない」「2本の線が交わったら形は無い」(shapes28 の決まり)
            x1 = max(bi, c2)
            alive = lambda i: i - x1 <= x1 - si and line(i) > other(i)
        else:
            alive = lambda i: True
            lv0 = D.h[b["a1"]]
            line = lambda i: lv0
        end = D.h[e5]
        inside, pending, n, first, peak = False, False, 0, -1, D.h[t0]
        for u in range(t0 + 1, len(D.c)):
            lv, a = line(u), D.a[u]
            if not alive(u) or D.h[u] > end or D.c[u] < lv - BACK * a:
                break
            rec = recs.get(u)
            if rec is not None and (rec[1], rec[3]) != (b["start_p"], e5):
                break
            if D.l[u] <= lv + touch * a:
                if not inside:
                    n += 1
                    inside = True
                    if not pending:
                        first, pending, before = u, True, peak
            else:
                inside = False
            peak = max(peak, D.h[u])
            if not pending:
                continue
            ok = D.c[u] > lv and D.c[u] > D.o[u] and D.c[u] > (D.c[u - 1] if turn == "close" else D.h[u - 1])
            if not ok:
                continue
            pending = False
            if rec is None or not (G.LO <= rec[5] <= G.HI):
                continue
            low = D.l[first:u + 1].min()
            row = Z.make_row(Ld, s, u, r0, ref, lv, b["form"], low3_i=b["low3_i"], a1=b["a1"], etype="戻り",
                             break_i=t0, touch_i=first, ret_no=n, depth_atr=round(float((before - low) / a), 2),
                             **{k: b[k] for k in ("shape", "s_i", "b_i", "c1_i", "c2_i") if k in b and b["form"] == "SH"})
            if row:
                rows.append(row)
                if row["dead"]:
                    break
    return rows


def once(rows):
    """形ごと・押しごとに最初の1回 → 同じ向き1時間以内は1つ(round32 と同じ選び方)。"""
    if not len(rows):
        return pd.DataFrame(columns=["time", "side", "start_p", "pull_end", "ladder", "etype"])
    d = pd.DataFrame(rows)
    parts = [E.once(d[(d.ladder == n) & (d.form == f)]) for n in d.ladder.unique() for f in ("C3", "C2", "SH")]
    return G.union([x for x in parts if len(x)])


def both(rows):
    """抜けと戻りは別々に選んで並べる(所有者 M162「両方を別々に記録」)。"""
    parts = [once([r for r in rows if r["etype"] == k]) for k in ("抜け", "戻り")]
    parts = [p for p in parts if len(p)]
    if not parts:
        return once([])
    d = pd.concat(parts).sort_values(["time", "side", "etype"]).reset_index(drop=True)
    d.insert(0, "number", range(1, len(d) + 1))
    return d


# ---------------------------------------------------------------- 決まり(点検役の「言葉どおりの読み」を写した物)
class Ctx(R.Ctx):
    def __init__(self, K):
        super().__init__(K)
        for tf in ("M1",):
            c = K.bars[tf].c
            ma = c.rolling(20).mean()
            macd = c.ewm(span=12, adjust=False).mean() - c.ewm(span=26, adjust=False).mean()
            hist = macd - macd.ewm(span=9, adjust=False).mean()
            self.ind[tf] = (np.sign(ma.diff().values), np.sign(macd.values), np.sign(hist.diff().values))

    def flips_of(self, s, tf, T):
        x = self.lines(s, tf, T)
        if "flip" not in x:
            x["flip"] = R.flips(x["d"])
        return x

    def fair(self, r):
        f = self.features(r)
        s = 1 if r["side"] == "long" else -1
        Ld = self.K.lad[r["ladder"]]
        D = Ld.X.D[s]
        t, T = r["i"], np.datetime64(pd.Timestamp(r["time"]))
        a, e = D.a[t], D.c[t]
        if getattr(Ld, "wave", "H1") != "H1":     # 30分足の波の段は、波の向きを30分足で見る
            n = self.closed(Ld.wave, T)
            h = s * W.trend_of(Ld.X.C.zw[n - 1])[0] if n else 0
            f["five"] += int(h == 1) - int(f["h1"] == 1)
            f["h1"] = h
        L = D.l[r["low_i"]]
        ref = min(L, D.l[r["ref_i"]])
        lev = s * r["level"]
        axc = {"H1": f["axis_c"]}
        ln = {"H1": f["line"]}
        for tf in ("H4", "M15"):
            x = self.flips_of(s, tf, T)
            c = any(lo <= lev + .5 * a and hi >= ref - .5 * a for lo, hi in x["flip"])
            axc[tf] = c
            ln[tf] = c or bool(x["sup"] and x["sup"][1] <= e) or bool((np.abs(x["prices"] - s * r["stop"]) <= .5 * x["atr"]).sum() >= 3)
        for key, tfs in (("h1", ("H1",)), ("h14", ("H1", "H4")), ("h115", ("H1", "M15")), ("all", ("H1", "H4", "M15"))):
            c = any(axc[k] for k in tfs)
            line = any(ln[k] for k in tfs) or r["form"] == "SH"
            f[f"axes_{key}"] = int(f["axis_a"]) + int(f["axis_b"]) + int(c)
            f[f"line_{key}"] = line
            f[f"pa_{key}"] = f["reversal"] or f["confirm"] or c
            f[f"five_{key}"] = f["five"] - int(f["line"] and not f["wall"]) + int(line and not f["wall"])
        f["bu"] = True if r["form"] in ("SH", "C3") else f["buildup"]
        return f


OTHERS = ["K03", "K05", "K06", "K08", "K10", "K25", "K40"]


def required(r, f, h4same, lines="all", k27_retest=False):
    """必須を全部(K28 は呼ぶ側で次の足を使う)。K27 は抜けの入りだけ。"""
    if not all(R.REQUIRED[k][1](f) for k in OTHERS):
        return False
    h4 = f["h4"] == 1 if h4same else f["h4"] != -1
    if (r["etype"] == "抜け" or k27_retest) and not (f["bu"] and (f["h4"] == 1 or not h4same)):
        return False
    return bool(f[f"five_{lines}"] >= 3 and f[f"axes_{lines}"] >= 2 and f[f"line_{lines}"] and f[f"pa_{lines}"] and f["h1"] == 1 and h4)


def retarget(ctx, r, kind):
    """利確の置き場所。wave=波の端、swing=手前の1時間足の山(谷)。2倍に足りなければ None(資料K56のまま)。"""
    s = 1 if r["side"] == "long" else -1
    entry, stop = s * r["entry"], s * r["stop"]
    if kind == "wave":
        tgt, tol = s * r["wave_end"], 1e-9
    else:
        tgt, tol = ctx.nearest_high(s, "H1", np.datetime64(pd.Timestamp(r["time"])), entry), 1e-3
    if not np.isfinite(tgt) or (tgt - entry) / (entry - stop) < 2 - tol:
        return None
    return dict(r, target=round(float(s * tgt), 3), target_pips=round(float((tgt - entry) * 100), 1),
                rr=round(float((tgt - entry) / (entry - stop)), 6))


def next_bar(K, r):
    """K28(抜けの入りだけ): 次の足が入る向きの色で、抜けた足の終値より先で閉じたら、その足の終わりで入る。"""
    s = 1 if r["side"] == "long" else -1
    Ld = K.lad[r["ladder"]]
    D = Ld.X.D[s]
    t, n = r["i"], r["i"] + 1
    if n >= len(D.c) or not (D.c[n] > D.c[t] and D.c[n] > D.o[n]):
        return None
    entry, stop = D.c[n], D.l[r["ref_i"]] - B.STOP * D.a[n]
    if not entry > stop or (D.l[r["ref_i"] + 1:n + 1] <= stop).any():
        return None
    rv = lambda v: round(float(s * v), 3)
    return dict(r, i=n, time=str(pd.Timestamp(D.tend[n])), entry=rv(entry), stop=rv(stop),
                stop_pips=round(float((entry - stop) * 100), 1), data_hole=Z.spans_hole(Ld, r["start_i"], n))


# ---------------------------------------------------------------- 1段ぶんの全部(gen34 と打ち切り試験が同じ物を使う)
def make(K, C, name, variants=True):
    Ld = K.lad[name]
    brk = breaks(Ld)
    ret = retests(Ld, brk)
    var = {f"t{t}_{k}": retests(Ld, brk, t, k) for t, k in ((0.0, "close"), (0.5, "close"), (0.3, "high"))} if variants else {}
    nxt = [next_bar(K, r) for r in brk]
    cache = {}

    def usable(r):
        return not r["dead"] and (retarget(C, r, "wave") is not None or retarget(C, r, "swing") is not None)

    def feat(r):
        k = (r["side"], r["i"], r["form"], r["etype"], r["low_i"], r["ref_i"], r["level"], r["stop"])
        if k not in cache:
            f = C.fair(r)
            cache[k] = (f, {kind: retarget(C, r, kind) for kind in ("wave", "swing")})
        f, tg = cache[k]
        return dict(r, f=f, tg={kind: (None if v is None else (v["target"], v["target_pips"], v["rr"])) for kind, v in tg.items()})

    pack = lambda rows: [feat(r) for r in rows if usable(r)]
    return dict(brk=pack(brk), nxt=pack([x for x in nxt if x]), ret=pack(ret), dead=[r for r in ret if r["dead"]],
                var={k: pack(v) for k, v in var.items()}, n_break_events=len(brk), n_retest_events=len(ret))


def at_target(rows, kind):
    """利確の置き場所を当てた行(2倍に足りない物は落ちる)。"""
    return [dict(r, target=r["tg"][kind][0], target_pips=r["tg"][kind][1], rr=r["tg"][kind][2]) for r in rows if r["tg"][kind]]


def select(data, lads, kind="wave", req=None, wait=False, retest=True, var=None):
    """data[段] = make の結果。req = None(必須を掛けない) / dict(h4same, lines)。"""
    rows = []
    for n in lads:
        rows += at_target(data[n]["nxt" if wait else "brk"], kind)
        if retest:
            rows += at_target(data[n]["var"][var] if var else data[n]["ret"], kind)
    if req is not None:
        rows = [r for r in rows if required(r, r["f"], **req)]
    return both(rows)


def table_out(d):
    """保存する形(中身の印と理想の点を足す)。理想の点は入りを消さない。"""
    if not len(d):
        return d
    f = list(d.f)
    d = d.drop(columns=["f", "tg"]).copy()
    d["axes"] = [x["axes_all"] for x in f]
    d["h4"] = [x["h4"] for x in f]
    d["score_triple"] = [x["axes_all"] == 3 for x in f]
    d["score_fib50"] = [x["axis_a"] for x in f]
    d["score_confirm"] = [x["confirm"] for x in f]
    ret = d.etype == "戻り"
    d["score_depth"] = ret & d.get("depth_atr", pd.Series(np.nan, index=d.index)).between(0.3, 1.0)
    d["score_first_two"] = ret & (d.get("ret_no", pd.Series(np.nan, index=d.index)) <= 2)
    d["score"] = d[["score_triple", "score_fib50", "score_confirm", "score_depth", "score_first_two"]].sum(axis=1)
    return d
