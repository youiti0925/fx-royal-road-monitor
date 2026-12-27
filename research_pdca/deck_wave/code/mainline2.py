"""本筋(mainline.py)に、最後の波の戻しの深さと型の大きさを記録の列として足し、読みごとの回数を出す。
どの読みも決めていない。判断の足より後は見ない。勝ち負けは計算しない。元の一覧と scan.py は変えない。

- 最後の波 = 足の組の上の足の向きを決めている線(押し安値/戻り高値)から波の端まで(against.py と同じ)。
  深さは3通り: ひげ / 上の足の閉じた足の終値 / 入る足の終値。K53 の波が大きい波か最後の波かは未決。
- 型の高さ: 反転の型・旗は scan.py の shape_over_pull と同じ高さ、三角は形の始まりの幅。
  押しの高さ = 押しが始まった所から押しの底まで。型の長さ = 型の始まりから抜けまで、押しの長さ = 押しの始まりから抜けまで(入る足の本数)。
- 線を越えた回数 = 終値が線の反対側へ移った回数(押しの始まりから判断の足まで。直近200本の版も)。

使い方: python mainline2.py 5分→1分の出力(mainline_lists.pkl がある所) 元の一覧"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import numpy as np
import pandas as pd

import against as A
import data as D
import mainline as ML
import scan as S
import tables as T

FLAG = "参考: 旗・三角(本筋に入れていない)"
PATTERN = (ML.METHODS[0], ML.METHODS[2], ML.METHODS[3], FLAG)
CUTS = (0.618, 0.786, 0.9)
BASES = (("depth_wick", "ひげ"), ("depth_close_htf", "上の足の終値"), ("depth_close_entry", "入る足の終値"))
SIZES = (0.1, 0.2, 0.3)
LAST_N = 200                       # 線を越えた回数を見る本数(AI)


class Measure:
    def __init__(self, mk):
        self.mk, self.fr, self.mem = mk, A.Frames(mk), {}
        self.pip = D.pip_size(mk.pair)

    def bars(self, tf, s):
        if (tf, s) not in self.mem:
            self.mem[tf, s] = D.mirror(self.mk.bars(tf), s)
        return self.mem[tf, s]

    def depth(self, r):
        htf, ltf = r.ladder.split(">")
        s = 1 if r.side == "long" else -1
        L, H = self.bars(ltf, s), self.bars(htf, s)
        e = int(r.i)
        rec = A.record(self.fr, r)
        out = dict(depth_wick=rec["depth"], depth_close_htf=np.nan, depth_close_entry=np.nan)
        if rec["depth"] != rec["depth"]:
            return out
        start, end = s * rec["leg_start"], s * rec["leg_end"]
        height = end - start
        ext = int(np.searchsorted(H.t, np.datetime64(pd.Timestamp(rec["leg_end_time"]))))
        n = int(np.searchsorted(H.end, L.end[e], side="right"))
        x, y = np.searchsorted(L.t, [H.t[ext], H.end[ext]])
        top = x + int(np.argmax(L.h[x:y]))
        for name, closes in (("depth_close_htf", H.c[ext + 1:n]), ("depth_close_entry", L.c[top + 1:e + 1])):
            out[name] = float(max(0.0, (end - closes.min()) / height)) if len(closes) else 0.0
        return out

    def shape(self, r):
        htf, ltf = r.ladder.split(">")
        s = 1 if r.side == "long" else -1
        L, H = self.bars(ltf, s), self.bars(htf, s)
        e, top, low = int(r.i), int(r.top_i), int(r.low_i)
        pull = L.h[top] - L.l[low]
        out = dict(shape_ratio=np.nan, shape_bars_ratio=np.nan, shape_atr_htf=np.nan,
                   crosses_since_pull=np.nan, crosses_200=np.nan)
        line = None                                                   # 鏡の向きの 線(入る足の位置)
        if r.source in PATTERN and r.method != "line_htf":
            tri = r.source in ML.METHODS[2:]
            brk = int(r.brk_i if tri else r.break_i)
            start = int(min(r.q_h1, r.q_l1)) if tri else int(r.p_A)
            height = r.height_pips * self.pip if tri else r.shape_over_pull * pull
            if pull > 0:
                out["shape_ratio"] = float(height / pull)
            out["shape_bars_ratio"] = float((brk - start) / max(brk - top, 1))
            j = int(np.searchsorted(H.end, L.end[e], side="right")) - 1
            out["shape_atr_htf"] = float(height / H.a[j])
            if tri:
                x1, x2 = int(r.q_h1), int(r.q_h2)
            else:
                x1 = int(r.p_N)
                x2 = int(r.p_N2) if r.pattern == "IHS" else x1
            y1 = L.h[x1]
            g = (L.h[x2] - y1) / (x2 - x1) if x2 != x1 else 0.0
            line = lambda i: y1 + g * (i - x1)
        elif r.method == "line_htf":
            line = lambda i: s * r.line + 0.0 * i
        else:                                                         # 斜めの線(入る足か上の足の線)
            F = L if r.frame == "ltf" else H
            a_i = int(r.a_i)
            y0, g = s * r.y0, s * r.slope
            if r.frame == "ltf":
                line = lambda i: y0 + g * (i - a_i)
            else:
                line = lambda i: y0 + g * (np.searchsorted(F.t, L.t[i], side="right") - 1 - a_i)
        for name, first in (("crosses_since_pull", top), ("crosses_200", max(0, e - LAST_N))):
            i = np.arange(first, e + 1)
            over = L.c[i] > line(i)
            out[name] = float((over[1:] != over[:-1]).sum())
        return out


def add(mk, got):
    m = Measure(mk)
    for name, d in got.items():
        extra = pd.DataFrame([dict(m.depth(r), **m.shape(r)) for r in d.itertuples()], index=d.index)
        wick = extra.depth_wick - d.last_depth                        # mainline.py の最後の波の深さと同じ値
        assert not len(d) or not np.nanmax(np.abs(wick)) > 1e-9, name
        got[name] = d.join(extra)
    return got


def flags(mk, cache_dir):
    """旗・三角(押しの終わり)。本筋には入れていないが、寄与を並べる。"""
    parts = []
    for lad in ML.LADDERS:
        h, l = lad.split(">")
        x = pd.read_pickle(Path(cache_dir) / f"USDJPY_{h}-{l}_base.pkl").assign(ladder=lad)
        parts.append(x[x.method == "cont_pull"])
    d = T.gate(pd.concat([x for x in parts if len(x)], ignore_index=True), **T.BASE).reset_index(drop=True)
    anti = np.where(d.side == "long", "下", "上")
    d = d.assign(source=FLAG, opp_ret=d.opp, daily_anti=d.dir_D == anti)
    d["leg_end"] = ML.legs(mk, d)
    d = d.join(ML.depths(mk, d))
    return d


def table(got, span, readings, names=ML.METHODS, keep_flag=False):
    """readings = [(名前, 行を残す関数(d, 方法))]。全部 = 本筋の4つの方法を合わせて同じ場面は1回。"""
    rows = []
    for fname, lads, size in ML.FRAMES:
        for rname, keep in readings:
            parts = []
            for name in (*names, *((FLAG,) if keep_flag else ()), ML.ALL):
                if name == ML.ALL:
                    x = pd.concat(parts, ignore_index=True)
                else:
                    x = ML.main_line(got[name])
                    x = x[x.ladder.isin(lads)]
                    x = x[np.asarray(keep(x, name), bool)] if len(x) else x
                    if name != FLAG:
                        parts.append(x)
                v = ML.count(x, span, size)
                rows.append(dict(frame=fname, reading=rname, method=name, owner_goal=ML.GOAL[size], **v))
    return pd.DataFrame(rows)


def depth_readings():
    out = [("本筋のまま", lambda d, n: np.ones(len(d), bool))]
    for col, tag in BASES:
        for c in CUTS:
            out.append((f"最後の波の戻し {c * 100:g}%以下({tag})", lambda d, n, col=col, c=c: d[col] <= c))
    return out


def size_keep(c, lines_stay):
    def keep(d, name):
        line = (d.method == "line_htf") | (d.method == "slant_ret")
        return ((d.shape_ratio >= c) & ~line) | (line & lines_stay)
    return keep


def size_readings():
    out = [("本筋のまま", lambda d, n: np.ones(len(d), bool))]
    for c in SIZES:
        out.append((f"型の高さが押しの{c * 100:g}%以上(線の入りは残す)", size_keep(c, True)))
        out.append((f"型の高さが押しの{c * 100:g}%以上(型の入りだけ)", size_keep(c, False)))
    return out


def both_readings():
    deep = lambda d: d.depth_close_htf <= 0.786
    out = [("本筋 + 戻し78.6%以下(上の足の終値)", lambda d, n: deep(d))]
    for name, keep in size_readings()[1:]:
        out.append(("本筋 + 戻し78.6%以下 + " + name, lambda d, n, keep=keep: deep(d) & keep(d, n)))
    return out


def distributions(got):
    rows = []
    for fname, lads, _ in ML.FRAMES:
        for name, d in got.items():
            x = ML.main_line(d)
            x = x[x.ladder.isin(lads)].drop_duplicates(["side", "time"])
            if not len(x):
                continue
            kind = np.where(x.method == "line_htf", "抜けた線", np.where(x.method == "slant_ret", "斜めの線", "型"))
            for k, y in x.groupby(kind):
                for col in ("shape_ratio", "shape_bars_ratio", "shape_atr_htf", "crosses_since_pull", "crosses_200",
                            "depth_wick", "depth_close_htf", "depth_close_entry"):
                    v = y[col].dropna()
                    if not len(v):
                        continue
                    q = v.quantile([0.1, 0.25, 0.5, 0.75, 0.9]).round(3).values
                    rows.append(dict(frame=fname, method=name, kind=k, column=col, n=len(v), unknown=len(y) - len(v),
                                     p10=q[0], p25=q[1], median=q[2], p75=q[3], p90=q[4]))
    return pd.DataFrame(rows)


def contributions(got, span):
    """大2組: 読みごとに、方法ごとの場面と、その方法にしか無い場面(外すと減る数)。"""
    lads = ("H4>M15", "H1>M15")
    picked = [("本筋のまま", lambda d, n: np.ones(len(d), bool))] + both_readings()
    rows = []
    for rname, keep in picked:
        part = {}
        for name in (*ML.METHODS, FLAG):
            x = ML.main_line(got[name])
            x = x[x.ladder.isin(lads)]
            part[name] = x[np.asarray(keep(x, name), bool)]
        n_of = lambda names: ML.count(pd.concat([part[k] for k in names], ignore_index=True), span, "big")["scenes"]
        total, with_flag, running = n_of(ML.METHODS), n_of((*ML.METHODS, FLAG)), []
        for name in (*ML.METHODS, FLAG):
            running.append(name)
            alone = n_of((name,))
            others = [k for k in ML.METHODS if k != name]
            rows.append(dict(reading=rname, method=name, scenes_alone=alone, per_week_alone=round(alone / span[1], 2),
                             lost_if_removed=total - n_of(others) if name != FLAG else np.nan,
                             added_on_top=with_flag - total if name == FLAG else np.nan,
                             running_total=n_of(running), running_per_week=round(n_of(running) / span[1], 2),
                             all_four=total, all_four_per_week=round(total / span[1], 2),
                             needed_for_once_a_week=span[1]))
    return pd.DataFrame(rows)


def build(m51, cache_dir):
    mk = D.Market()
    got = pd.read_pickle(Path(m51) / "mainline_lists.pkl")
    got[FLAG] = flags(mk, cache_dir)
    return mk, add(mk, got)


def main(m51, cache_dir):
    mk, got = build(m51, cache_dir)
    span = mk.span()
    save = lambda t, n: t.to_csv(D.STUDY / "tables" / n, index=False, encoding="utf-8-sig")
    save(table(got, span, depth_readings()), "mainline2_depth.csv")
    save(table(got, span, size_readings()), "mainline2_size.csv")
    save(table(got, span, both_readings(), keep_flag=True), "mainline2_combined.csv")
    save(distributions(got), "mainline2_distribution.csv")
    save(contributions(got, span), "mainline2_contribution.csv")
    cols = ["source", "ladder", "side", "time", "etype", "pattern", "depth_wick", "depth_close_htf",
            "depth_close_entry", "big_depth", "shape_ratio", "shape_bars_ratio", "shape_atr_htf",
            "crosses_since_pull", "crosses_200"]
    big = pd.concat([ML.main_line(d[d.ladder.str.endswith("M15")]) for d in got.values()], ignore_index=True)
    save(big[cols], "mainline2_entries_big.csv")
    pd.to_pickle(got, Path(m51) / "mainline2_lists.pkl")


if __name__ == "__main__":
    main(*sys.argv[1:3])
