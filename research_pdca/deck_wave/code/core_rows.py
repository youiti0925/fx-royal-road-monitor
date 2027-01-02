"""資料の決まりのうち足りなかった物を、本筋の一覧(元の反転の型+抜けた線、斜めの線、三角 near、三角 long2)に
「記録の列」として足し、当てた時の回数を数える。入る一覧は変えない(scan.py はそのまま)。勝ち負けは計算しない。
どの列も、判断の足まで(と、その時までに閉じた上の足)だけで作る。区分と質問は ../MISSING_PLAN.md。
数え始めは 2022-02-11。日足と4時間足が同じ向きの入りだけ(mainline.main_line)。

使い方: python core_rows.py 5分→1分の出力(mainline2_lists.pkl がある所)"""
import sys
from multiprocessing import Pool
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import numpy as np
import pandas as pd

import data as D
import filters as F
import ground as G
import mainline as ML
import scan as S

PATTERNS = ("DB", "IHS")          # CORE K33 が軸Bに数える形(三尊・逆三尊、二番底・天井。三尊底の型は triple の列)
SAME_LOW = 0.5                    # doctrine「2山の安値差はATRの0.5倍以内が目安」(トリプルは「3山版」)
BODY = 1.0                        # CORE K42
RET_LO, RET_HI = 0.3, 1.0         # CORE K43
SMALL5, SMALL1, BIG = ("H1>M5", "M15>M5"), ("M15>M1", "M5>M1"), ("H4>M15", "H1>M15")


def side_of(r):
    return 1 if r.side == "long" else -1


# ---------------------------------------------------------------- 行ごとの列(1行=1つの入り)

def higher(mk, r, L, H, f):
    # CORE K08
    ltf_end = mk.bars(r.ladder.split(">")[1]).end[int(r.i)]
    htf = r.ladder.split(">")[0]
    n = int(np.searchsorted(mk.bars(htf).end, ltf_end, side="right"))
    pair_dir = int(mk.state(htf, G.KD)[0][n - 1]) * side_of(r)
    against = [t for t, v in (("D", f["dir_D_now"]), ("H4", f["dir_H4_now"])) if v == ("下" if side_of(r) > 0 else "上")]
    if pair_dir < 0 and htf not in against:
        against.append(htf)
    return dict(pair_htf_dir=pair_dir, against_higher=int(bool(against)), against_which="/".join(against))


def line_type(mk, r, L, H, f):
    # CORE K22
    if r.pattern == "SLANT":
        return dict(line_type="斜めの線")
    if r.pattern == "LINE":
        return dict(line_type="水平の転換の線")
    if r.pattern == "IHS":
        return dict(line_type="首の線(斜め)")
    if r.pattern == "DB":
        return dict(line_type="首の線(水平)")
    return dict(line_type="三角の辺(斜め)")


def reached(mk, r, L, H, f):
    # CORE K09
    what = [n for n, ok in (("フィボ50%以上", f["axis_a_reached"]), ("転換の線", f["axis_c"])) if ok]
    return dict(htf_reached="/".join(what), htf_reached_any=int(bool(what)))


def zone(mk, r, L, H, f):
    # CORE K24
    a, z = f["fib_start"], f["fib_end"]
    band = sorted((z - (z - a) * G.FIB_LO, z - (z - a) * G.FIB_HI))
    return dict(fib_zone_lo=float(band[0]), fib_zone_hi=float(band[1]),
                zone_then_candle=int(bool(f["htf_reached_any"] and f["candle_now"])))


def axes(mk, r, L, H, f):
    # CORE K29
    b = int(f["shape"])
    return dict(axis_b=b, axes=f["axis_a"] + b + f["axis_c"])


def neck_close(mk, r, L, H, f):
    # CORE K33
    """反転の型: 抜けの足の終値が首の線の外か。三尊底(天井): 型の底と同じ水準(ATR×0.5以内)の底がもう1つ
    手前にあり、その間の高値(3山の首)も終値で越えているか。"""
    if r.pattern not in PATTERNS or r.method != "reversal":
        return dict(neck_close=np.nan, triple=0, triple_first=-1)
    brk, n = int(r.break_i), int(r.p_N)
    if r.pattern == "IHS":
        n2 = int(r.p_N2)
        line = L.h[n] + (L.h[n2] - L.h[n]) / (n2 - n) * (brk - n)
        return dict(neck_close=int(L.c[brk] > line), triple=0, triple_first=-1)
    a, rr = int(r.p_A), int(r.p_R)
    low = min(L.l[a], L.l[rr])
    ltf = r.ladder.split(">")[1]
    pl = f["pl"][ltf, side_of(r)]
    first = -1
    for x in pl[np.searchsorted(pl, a) - 1::-1][:10] if np.searchsorted(pl, a) else []:
        x = int(x)
        if L.l[x:a + 1].min() < low - SAME_LOW * L.a[rr]:
            break                                                 # 手前にもっと深い所があれば3山ではない
        if abs(L.l[x] - low) <= SAME_LOW * L.a[rr] and L.c[brk] > L.h[x:brk].max():
            first = x
            break
    return dict(neck_close=int(L.c[brk] > L.h[n]), triple=int(first >= 0), triple_first=first)


def setup(mk, r, L, H, f):
    # CORE K38
    name = dict(DB="二番底・二番天井", IHS="三尊・逆三尊", LINE="抜けた線", SLANT="斜めの線", WEDGE="ウェッジ",
                SYM="対称の三角", FLAT="片側が平らな三角", FLATBREAK="片側が平らな三角", FLAG="旗", TRI="三角")[r.pattern]
    if r.pattern == "DB" and f["triple"]:
        name = "トリプル"
    return dict(setup=name, second_wave=int(r.etype != "break"))


def candle_types(L, i):
    # CORE K41
    """買いの向きに直した足 i に当てはまる形(全部)。ヒゲの比 2倍は AI(資料は「明確に長い」だけ)。"""
    o, h, l, c, po, pc = L.o[i], L.h[i], L.l[i], L.c[i], L.o[i - 1], L.c[i - 1]
    body, up, dn = abs(c - o), h - max(o, c), min(o, c) - l
    out = []
    if c > o and dn >= 2 * body and up <= body:
        out.append("ピンバー")
    if c > o and pc < po and c >= po and o <= pc:
        out.append("包み足")
    if body < abs(pc - po) and max(o, c) <= max(po, pc) and min(o, c) >= min(po, pc):
        out.append("はらみ足")
    if body >= 1.0 * L.a[i - 1]:
        out.append("大陽線" if c > o else "大陰線")
    if dn > body:
        out.append("下ヒゲ")
    if up > body:
        out.append("上ヒゲ")
    return out


def confirm(mk, r, L, H, f):
    # CORE K40
    e = int(r.i)
    name = F.candle(L, e)
    end = mk.bars(r.ladder.split(">")[1]).end[e]
    types = candle_types(L, e)
    if side_of(r) < 0:                                            # 売りは上下を逆にして読んだので名前を戻す
        swap = dict(大陽線="大陰線", 大陰線="大陽線", 下ヒゲ="上ヒゲ", 上ヒゲ="下ヒゲ")
        types = [swap.get(t, t) for t in types]
        name = swap.get(name, name)
    return dict(candle_types="/".join(types), confirm_type=name, confirm_time=str(pd.Timestamp(end)) if name else "",
                confirm_in_zone=int(bool(name and f["htf_reached_any"])))


def body_test(mk, r, L, H, f):
    # CORE K42
    e = int(r.i)
    body = (L.c[e] - L.o[e]) / L.a[e - 1]
    return dict(confirm_body_atr=round(float(body), 3), confirm_body_ok=int(body >= BODY),
                confirm_power=int(body >= 2.0))


def calendar_cover(mk, r, L, H, f):
    # CORE K02
    lo, hi = f["cal"]
    return dict(calendar_covered=int(lo <= str(r.time)[:10] <= hi))


def fundamentals(mk, r, L, H, f):
    # CORE K01
    return dict(fundamental="未収集")


COLUMNS = (higher, line_type, reached, zone, axes, neck_close, setup, confirm, body_test, calendar_cover, fundamentals)


def calendar_range():
    c = pd.read_csv(D.STUDY / "data/calendar.csv", encoding="utf-8-sig")
    return str(c.date_utc.min()), str(c.date_utc.max())


def add(mk, d, shapes):
    """d(本筋の行)に、ground.py の列と上の列を足す。"""
    g = G.Ground(mk)
    base = g.table(d, shapes)
    cal, bars, piv, out = calendar_range(), {}, {}, []
    for r, (_, row) in zip(d.itertuples(), base.iterrows()):
        s = side_of(r)
        htf, ltf = r.ladder.split(">")
        for tf in (htf, ltf):
            if (tf, s) not in bars:
                bars[tf, s] = D.mirror(mk.bars(tf), s)
        if (ltf, s) not in piv:
            b = bars[ltf, s]
            piv[ltf, s] = D.pivots(b.h, b.l, S.P["kp"])[1]
        L, H = bars[ltf, s], bars[htf, s]
        f = {k: row[k] for k in ("dir_D_now", "dir_H4_now", "axis_a", "axis_a_reached", "axis_c", "fib_start",
                                 "fib_end", "candle_now")}
        f.update(shape=(r.side, r.time) in shapes, cal=cal, pl=piv)
        new = {}
        for fn in COLUMNS:
            got = fn(mk, r, L, H, f)
            new.update(got)
            f.update(got)
        out.append(new)
    extra = pd.DataFrame(out)
    base = base.drop(columns=[c for c in extra if c in base])
    return pd.concat([base, extra], axis=1)


def _work(job):
    d, shapes = job
    return add(D.Market(), d, shapes)


def shapes_of(lists):
    x = lists[ML.METHODS[0]]
    x = x[x.pattern.isin(PATTERNS)]
    return set(zip(x.side, x.time))


# ---------------------------------------------------------------- 決まりを当てた時の回数

def line_ok(d, col):
    return (d.etype != "break") | (d[col] >= 1)


READINGS = (  # (id, 状態, 読み, 残す行)
    ("K08", "partial", "上の足(日足・4時間・組の上の足)のどれにも逆らわない", lambda d: d.against_higher == 0),
    ("K09", "partial", "上の足の帯(フィボ50%以上か転換の線)に着いた", lambda d: d.htf_reached_any == 1),
    ("K10", "partial", "日足・週足の線かキリ番(1円)が ATR×3 以内に無い(ATRは入る足)", lambda d: d.wall_r1_atrE == 0),
    ("K10", "partial", "同じ(ATRは日足)", lambda d: d.wall_r1_atrD == 0),
    ("K10", "partial", "キリ番を見ず、日足・週足の線だけ ATR×3(ATRは入る足)", lambda d: d.wall_line_atrE == 0),
    ("K10", "partial", "キリ番を見ず、日足・週足の線だけ ATR×3(ATRは日足)", lambda d: d.wall_line_atrD == 0),
    ("K24", "partial", "帯に着いてから反転の足", lambda d: d.zone_then_candle == 1),
    ("K25", "partial", "2本の線がせばまる中(上の足・入る足)では入らない",
     lambda d: (d.converging_htf == 0) & (d.converging_ltf == 0)),
    ("K27", "partial", "抜けの入りは3つのサインがそろう時だけ(戻りはそのまま)", lambda d: (d.etype != "break") | (d.signs == 3)),
    ("K30", "partial", "3つの根拠が2つ以上", lambda d: d["axes"] >= 2),
    ("K30", "partial", "3つの根拠が3つ", lambda d: d["axes"] >= 3),
    ("K33", "partial", "反転の型は首を終値で越えた物だけ", lambda d: d.neck_close.fillna(1) == 1),
    ("K40", "partial", "反転の足(ピンバー・包み足・大陽線)が帯の中で出た", lambda d: d.confirm_in_zone == 1),
    ("K42", "partial", "入る向きの実体が ATR×1.0 以上の足", lambda d: d.confirm_body_ok == 1),
    ("K43", "partial", "戻りの入りは深さ ATR×0.3〜1.0(首を越えた深さで読む。抜けはそのまま)",
     lambda d: (d.etype == "break") | d.ret_past_neck_atr.between(RET_LO, RET_HI)),
    ("K43", "partial", "同じ(戻りの高値からの深さで読む)",
     lambda d: (d.etype == "break") | d.ret_from_high_atr.between(RET_LO, RET_HI)),
    ("K48", "partial", "8項目に反対が1つも無い", lambda d: d.e_disagree == 0),
    ("K49", "partial", "5つの根拠が3つ以上", lambda d: d.five >= 3),
    ("K50", "partial", "6つの質問(4番以外)が全部はい", lambda d: d.six_block == 0),
)
# まとめて当てる時は、同じ番号の読みは最初の1つだけ(3つの根拠は「2つ以上」)
TOGETHER = [next(x for x in READINGS if x[0] == k) for k in dict.fromkeys(x[0] for x in READINGS)]


def counts(got, span):
    all_ = pd.concat(got.values(), ignore_index=True)

    def row(rule, status, name, keep):
        x = all_[np.asarray(keep, bool)]
        c = {n: ML.count(x[x.ladder.isin(l)], span, size) for n, l, size in
             (("big", BIG, "big"), ("s5", SMALL5, "small"), ("s1", SMALL1, "small"))}
        return dict(id=rule, status=status, reading=name, entries=len(x), removed=len(all_) - len(x),
                    big_per_week=c["big"]["per_unit"], small5_per_day=c["s5"]["per_unit"],
                    small1_per_day=c["s1"]["per_unit"], goal_big="週1回(M202)", goal_small="1日数回(M200)")

    rows = [row("", "", "本筋のまま", np.ones(len(all_), bool))]
    rows += [row(k, s, n, f(all_)) for k, s, n, f in READINGS]
    keep = np.ones(len(all_), bool)
    for *_, f in TOGETHER:
        keep &= np.asarray(f(all_), bool)
    rows.append(row("全部", "", "上を全部まとめて(同じ番号は最初の読み)", keep))
    return pd.DataFrame(rows)


SETUPS = pd.DataFrame(  # CORE K38
    [("二番底・二番天井", "作った", "scan.py:double_bottoms", "数える"),
     ("三尊・逆三尊", "作った", "scan.py:inverse_hs", "数える"),
     ("トリプルトップ・ボトム", "列だけ(二番の型の中で3つ目がある物)", "core_rows.py:neck_close", "数える"),
     ("上昇・下降の旗", "作った(本筋の一覧には入れていない)", "scan.py:continuation", "数えない"),
     ("対称の三角・ウェッジ・片側が平らな三角", "作った", "tri_slant.py, long.py, long2.py", "数えない"),
     ("抜けて戻る(第2波)", "作った", "scan.py:returns", "数えない"),
     ("抜けた水平の線", "作った", "scan.py:setups", "数えない(軸C)"),
     ("斜めの線(支え・抵抗・トレンドの線)", "作った", "slant.py", "数えない"),
     ("首の線(水平・斜め)", "作った", "scan.py:inverse_hs", "数える"),
     ("チャネル(平行な2本)", "作っていない", "", "-")],
    columns=["name", "state", "code", "axis_b"])


def main(m51, only_tables=False):
    lists = pd.read_pickle(Path(m51) / "mainline2_lists.pkl")
    if only_tables:
        got = pd.read_pickle(Path(m51) / "core_rows_lists.pkl")
    else:
        shapes = shapes_of(lists)
        jobs, names = [], []
        for name in ML.METHODS:
            d = ML.main_line(lists[name])
            for lads in (BIG + SMALL5, ("M15>M1",), ("M5>M1",)):
                x = d[d.ladder.isin(lads)]
                if len(x):
                    jobs.append((x.reset_index(drop=True), shapes))
                    names.append(name)
        with Pool(3) as p:
            out = p.map(_work, jobs, chunksize=1)
        got = {n: pd.concat([o for o, m in zip(out, names) if m == n], ignore_index=True) for n in ML.METHODS}
        pd.to_pickle(got, Path(m51) / "core_rows_lists.pkl")
    mk = D.Market()
    T = D.STUDY / "tables"
    save = lambda t, n: t.to_csv(T / n, index=False, encoding="utf-8-sig")
    save(counts(got, ML.span(mk)), "core_rows_counts.csv")
    save(SETUPS, "core_setups.csv")
    all_ = pd.concat(got.values(), ignore_index=True)
    cols = ["source", "ladder", "side", "time", "etype", "pattern", "setup", "line_type", "against_higher", "against_which",
            "htf_reached", "fib_zone_lo", "fib_zone_hi", "axis_a", "axis_b", "axis_c", "axes", "neck_close", "triple",
            "candle_types", "confirm_type", "confirm_time", "confirm_body_atr", "wall_r1_atrE", "wall_r1_atrD",
            "converging_htf", "converging_ltf", "signs", "e_disagree", "five", "six_block", "struct_W", "struct_D",
            "struct_H4", "struct_H1", "struct_ltf", "swing_D", "swing_H4", "calendar_covered", "fundamental"]
    save(all_[all_.ladder.isin(BIG)][cols], "core_rows_entries_big.csv")
    n = len(all_)
    save(pd.DataFrame([("本筋の入りの数", n),
                       ("K08 上の足(日足・4時間・組の上の足)に逆らう入り", int(all_.against_higher.sum())),
                       ("K01 ファンダ未収集の割合", round(float((all_.fundamental == "未収集").mean()), 3)),
                       ("K02 予定表の期間の外の入り", int((all_.calendar_covered == 0).sum())),
                       ("K02 予定表の最初と最後", " - ".join(calendar_range())),
                       ("K33 反転の型で首を終値で越えていない入り", int((all_.neck_close == 0).sum())),
                       ("K38 トリプルに当たる二番の型の入り", int(all_.triple.sum())),
                       *[(f"K20 所有者の決まりだけの線が減った入り({tf}・期間60本){tag}", int((all_[f"ln60_{tf}_lost_{k}"] > 0).sum()))
                         for tf in ("htf", "ltf") for k, tag in (("filter", "足した条件で"), ("top3", "片側3本までで"))]], columns=["item", "value"]),
         "core_rows_summary.csv")
    print(pd.read_csv(T / "core_rows_counts.csv").iloc[:, :8].to_string(index=False))
    print(pd.read_csv(T / "core_rows_summary.csv").to_string(index=False))


if __name__ == "__main__":
    main(sys.argv[1], "--tables" in sys.argv)
