"""本筋の一覧(組A・利益が損の2倍以上・日足も4時間足も逆でない)の回数、K27 の3つ、両側の予約の回数。
数え始めは 2022-02-11(それより前は日足の向きがまだ無い。不明を「逆でない」で通さない)。始まりの時期の入りは別の一覧。
本筋の決まりは materials/owner_decisions.md の末尾(AI の決定。資料 K08・K11、doctrine 264 行、M164)。
「日足だけ」と、外した入りは別の行で数える。週足は見ない。
戻しの深さでは切らない。大きい波(M167・M168。fib_big と同じ測り方)を先に出し、最後の波(against.py)も残す。
K53「78.6% を実体で抜けた」は数える行だけ(当てていない)。判断の足より後は見ない。勝ち負けは計算しない。元の一覧と scan.py は変えない。

使い方: python mainline.py 元の一覧 slantの出力 triの出力 long2の出力 bothの出力 5分→1分の出力"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import numpy as np
import pandas as pd

import against as A
import both as B
import data as D
import long2 as N
import scan as S
import signs as G
import slant as SL
import tables as T
import tri_slant as TS

LADDERS = ("H4>M15", "H1>M15", "H1>M5", "M15>M5", "M15>M1", "M5>M1")
FRAMES = (("大: 4時間→15分", ("H4>M15",), "big"), ("大: 1時間→15分", ("H1>M15",), "big"),
          ("大: 上の2組を合わせて", ("H4>M15", "H1>M15"), "big"),
          ("小: 5分で入る2組", ("H1>M5", "M15>M5"), "small"), ("小: 15分→1分", ("M15>M1",), "small"),
          ("小: 5分→1分", ("M5>M1",), "small"), ("小: 1分で入る2組", ("M15>M1", "M5>M1"), "small"))
METHODS = ("元の一覧(反転の型+抜けた線)", "斜めの線(first)", "三角 near", "三角 long2 両側")
ALL = "全部(同じ場面は1回)"
GOAL = dict(big="週1回(M202)", small="1日数回(M200)")
MIN_SPREADS = 10                 # 両側の注文の間。調整役の指定(資料に無い)
LAPSE = 0.786                    # CORE K53
START = pd.Timestamp("2022-02-11")  # 日足と4時間足の向きがそろって決まった後


def span(mk):
    """START からの (平日の日数, 週の数)。数え方は data.Market.span と同じ。"""
    d = pd.DatetimeIndex(mk.bars("M15").t)
    d = d[d >= START]
    day = pd.Series(days_of(d)).drop_duplicates()
    day = day[day.dt.weekday < 5]
    return len(day), int((day - pd.to_timedelta(day.dt.weekday, unit="D")).nunique())


def counted(d):
    return d[pd.to_datetime(d.time) >= START]


def lists(dirs):
    """{方法: 組A・利益2倍などの決まりを通った行}。日足の逆もまだ入っている(列 daily で分ける)。"""
    cache_dir, slant_dir, tri_dir, long_dir, _, m51 = map(Path, dirs)
    ok = lambda d: T.gate(d, **T.BASE)
    read = lambda p, lad: pd.read_pickle(p).assign(ladder=lad)
    base, sl, tri, lg = [], [], [], []
    for lad in LADDERS:
        h, l = lad.split(">")
        stem = f"USDJPY_{h}-{l}"
        x = read(cache_dir / f"{stem}_base.pkl", lad)
        base.append(x[x.method.isin(("reversal", "line_htf"))])
        mine = lad == "M5>M1"
        folder = m51 if mine else slant_dir
        sl += [read(folder / f"{stem}_{f}.pkl", lad) for f in ("htf", "ltf")]
        tri.append(read(m51 / f"{stem}_tri.pkl" if mine else tri_dir / f"{stem}_base.pkl", lad))
        lg.append(read(m51 / f"{stem}_long2.pkl" if mine else long_dir / f"{stem}_{N.variant('both', 'm039', '07')}.pkl", lad))
    cat = lambda parts: pd.concat([x for x in parts if len(x)], ignore_index=True)
    sl, tri, lg = cat(sl), cat(tri), cat(lg)
    out = [cat(base), sl[(sl.period == SL.G.USE) & (sl.reading == "first") & (sl.group == "A")],
           tri[(tri.group == "A") & (tri.first_plain == 1)], lg[lg.group == "A"]]
    res = {}
    for name, d in zip(METHODS, out):
        d = ok(d).reset_index(drop=True)
        d["opp_ret"] = d["opp_ret"].fillna(d.opp) if "opp_ret" in d else d.opp
        d["source"] = name
        anti = np.where(d.side == "long", "下", "上")
        res[name] = d.assign(daily_anti=d.dir_D == anti, daily_same=(d.dir_D != anti) & (d.dir_D != "不明"))
    return res


class Big:
    """大きい波の深さ。scan.py の fib_big と同じ値(底 = 上の足の直近 wave 本の一番安い所。本数は AI)。"""

    def __init__(self, mk):
        self.mk, self.mem = mk, {}

    def bars(self, tf, s):
        if (tf, s) not in self.mem:
            self.mem[tf, s] = D.mirror(self.mk.bars(tf), s)
        return self.mem[tf, s]

    def record(self, r):
        htf, ltf = r.ladder.split(">")
        s = 1 if r.side == "long" else -1
        H, L = self.bars(htf, s), self.bars(ltf, s)
        e, top, low = int(r.i), int(r.top_i), int(r.low_i)
        own = int(np.searchsorted(H.t, L.t[top], side="right")) - 1
        closed = int(np.searchsorted(H.end, L.end[e], side="right")) - 1
        x = int(np.searchsorted(L.t, H.end[closed]))
        tail = L.l[x:top + 1].min() if own > closed and x <= top else np.inf
        bottom = min(H.l[max(0, own - S.P["wave"] + 1):min(own, closed) + 1].min(), tail)
        peak = L.h[top]
        if not peak > bottom:
            return dict(big_depth=np.nan, big_lapsed=0, big_lapsed_entry_frame=0)
        line = peak - LAPSE * (peak - bottom)
        after = H.c[own + 1:closed + 1]                       # 押しが始まった後に閉じた上の足の終値
        return dict(big_depth=round(float((peak - L.l[low]) / (peak - bottom)), 3),
                    big_lapsed=int((after < line).any()), big_lapsed_entry_frame=int((L.c[top + 1:e + 1] < line).any()))


def depths(mk, d):
    big, fr = Big(mk), A.Frames(mk)
    return pd.DataFrame([dict(big.record(r), last_depth=A.record(fr, r)["depth"]) for r in d.itertuples()], index=d.index)


def against(d, col):
    return d[col] == np.where(d.side == "long", "下", "上")


def legs(mk, d):
    """上の足の波(向きを決めている線と端。against.py と同じ)の端の時刻。上の足の波が無い行は行ごとに別。"""
    fr = A.Frames(mk)
    out = []
    for k, r in enumerate(d.itertuples()):
        rec = A.record(fr, r)
        out.append(rec["leg_end_time"] or f"none{k}")
    return out


def days_of(times):
    ny = pd.DatetimeIndex(pd.to_datetime(times)).tz_localize("UTC").tz_convert("America/New_York").tz_localize(None)
    return (ny + pd.Timedelta(hours=7)).floor("1D")


def count(d, span, size):
    days, weeks = span
    per, unit = (weeks, "week") if size == "big" else (days, "day")
    if not len(d):
        return dict(entries=0, scenes=0, per_unit=0.0, unit=unit, first_per_pullback=0, first_per_unit=0.0,
                    one_per_leg=0, leg_per_unit=0.0, weeks_none=weeks, days_none=days)
    u = d.sort_values("time", kind="stable").drop_duplicates(["side", "time"])
    htf = u.ladder.str.split(">").str[0]
    first = u.assign(_h=htf).drop_duplicates(["side", "_h", "top_time"])
    leg = u.assign(_h=htf).drop_duplicates(["side", "_h", "leg_end"])
    n = N.linked(u)
    return dict(entries=len(u), scenes=n, per_unit=round(n / per, 2), unit=unit, first_per_pullback=len(first),
                first_per_unit=round(len(first) / per, 2), one_per_leg=len(leg), leg_per_unit=round(len(leg) / per, 2),
                weeks_none=T.weeks_none(u, span),
                days_none=days - len({x for x in days_of(u.time) if x.weekday() < 5}))


def main_line(d):
    """START 以後で、日足も4時間足も入る向きと同じ。"""
    d = counted(d)
    return d[d.daily_same & (d.dir_H4 == np.where(d.side == "long", "上", "下"))]


def frame_rows(got, span, keep, **label):
    rows = []
    for fname, lads, size in FRAMES:
        parts = []
        for name in (*METHODS, ALL):
            if name == ALL:
                x = pd.concat(parts, ignore_index=True)
            else:
                x = keep(counted(got[name]))
                x = x[x.ladder.isin(lads)]
                parts.append(x)
            rows.append(dict(label, frame=fname, method=name, owner_goal=GOAL[size], **count(x, span, size)))
    return rows


# ---------------------------------------------------------------- K27

def sign_count(c, r, name):
    """抜けで入る1行の3つのサイン。signs.py と同じ測り方。「上の足と同じ向き」は日足と足の組の上の足の両方。"""
    s = 1 if r.side == "long" else -1
    ltf = r.ladder.split(">")[1]
    Ab = c.bars(ltf, s)[0]
    lower = None
    if name == METHODS[0]:
        start, brk = int(r.p_A), int(r.break_i)
        if r.pattern == "IHS":
            line = G.through(r.p_N, Ab.h[int(r.p_N)], r.p_N2, Ab.h[int(r.p_N2)])
        else:
            line = G.flat(Ab.h[int(r.p_N)])
    else:
        start, brk = int(min(r.q_h1, r.q_l1)), int(r.brk_i)
        line = G.through(r.q_h1, Ab.h[int(r.q_h1)], r.q_h2, Ab.h[int(r.q_h2)])
        lower = G.through(r.q_l1, Ab.l[int(r.q_l1)], r.q_l2, Ab.l[int(r.q_l2)])
    m = G.measure(c, r.ladder, s, ltf, int(r.i), brk, start, line, lower, etype="break")
    same = bool(r.daily_same) and m["k27_same_way_htf"] == "yes"
    return (m["k27_buildup"] == "yes", same, m["k27_stop_pool"] == "yes")


def add_signs(got):
    c = G.Ctx()
    for name, d in got.items():
        d["signs"] = np.nan
        for col in ("sign_build", "sign_same", "sign_pool"):
            d[col] = np.nan
        for k in d.index[(d.etype == "break") & ~d.daily_anti]:
            v = sign_count(c, d.loc[k], name)
            d.loc[k, ["sign_build", "sign_same", "sign_pool", "signs"]] = [*map(float, v), float(sum(v))]


def k27_tables(got, span):
    rows = []
    for fname, lads, size in FRAMES:
        parts = []
        for name in (*METHODS, ALL):
            if name == ALL:
                x = pd.concat(parts, ignore_index=True)
            else:
                x = got[name]
                x = main_line(x[x.ladder.isin(lads)])
                parts.append(x)
            br = x[x.etype == "break"].sort_values("signs", ascending=False, kind="stable") \
                .drop_duplicates(["side", "time"])                       # 同じ足は、そろった数が多い方で1回
            split = (("3つそろう", br.signs == 3), ("2つ", br.signs == 2), ("1つ以下", br.signs <= 1))
            r = dict(frame=fname, method=name, owner_goal=GOAL[size], break_entries=len(br.drop_duplicates(["side", "time"])))
            for tag, m in split:
                r[f"break_{tag}"] = len(br[m].drop_duplicates(["side", "time"]))
            for col, tag in (("sign_build", "ため"), ("sign_same", "日足も上の足も同じ向き"), ("sign_pool", "線の先の予約(代わり)")):
                r[f"yes_{tag}"] = len(br[br[col] == 1].drop_duplicates(["side", "time"]))
            cut = x[(x.etype != "break") | (x.signs == 3)]
            for tag, y in (("今のまま", x), ("3つ未満の抜けは入らない(戻りだけ)", cut)):
                v = count(y, span, size)
                r.update({f"{tag}: 場面": v["scenes"], f"{tag}: 週か日": v["per_unit"], f"{tag}: 週の空き": v["weeks_none"],
                          f"{tag}: 日の空き": v["days_none"]})
            r["unit"] = "週" if size == "big" else "日"
            rows.append(r)
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- 両側の予約

def both_tables(mk, both_dir, m51, span):
    days, weeks = span
    d = pd.concat([B.load(both_dir), pd.read_pickle(Path(m51) / "USDJPY_M5-M1_both.pkl")], ignore_index=True)
    pip = D.pip_size(mk.pair)
    rows = []
    for fname, lads in (("入る足15分", ("H4>M15", "H1>M15")), ("入る足5分", ("H1>M5", "M15>M5")),
                        ("入る足1分", ("M15>M1", "M5>M1"))):
        for sname, kinds in (("三角とウェッジ", B.TRIANGLES), ("もみ合い(値幅が小さい)", ("SQUEEZE",)),
                             ("両方の形", (*B.TRIANGLES, "SQUEEZE"))):
            x = counted(B.pick(d, lads, kinds))
            either = (x.buildup_buy == "yes") | (x.buildup_sell == "yes")
            both = (x.buildup_buy == "yes") & (x.buildup_sell == "yes")
            for trig, tname in B.READINGS.items():
                gap = (x[f"{trig}_buy_trigger"] - x[f"{trig}_sell_trigger"]) / pip
                far = gap >= MIN_SPREADS * x.spread_pips - 1e-9
                for label, m in (("形だけ(ため・間隔を見ない)", x.b >= 0), ("ためが片側以上+間隔10倍以上", either & far),
                                 ("ためが両側+間隔10倍以上", both & far)):
                    for news, mm in (("指標の前後も含む", m), ("指標の前後60分を除く(K03)", m & (x.news == 0))):
                        y = x[mm]
                        n = len(y)
                        rows.append(dict(frame=fname, shape=sname, order_line=tname, filter=label, news=news, scenes=n,
                                         contractions=B.episodes(y) if n else 0, per_week=round(n / weeks, 2),
                                         per_day=round(n / days, 3),
                                         weeks_none=T.weeks_none(y, span),
                                         days_none=days - len({t for t in days_of(y.time) if t.weekday() < 5}) if n else days,
                                         gap_pips_median=round(float(gap[mm].median()), 1) if n else np.nan,
                                         spread_pips_zero=int((y.spread_pips <= 0).sum())))
    return pd.DataFrame(rows)


def warmup(mk):
    """数える期間の初めは、長い足の向きがまだ決まらない(データの始まりのため。レンジではない)。"""
    out = []
    for tf, name in (("W", "週足"), ("D", "日足"), ("H4", "4時間足")):
        st, b = mk.state(tf, A.KD)[0], mk.bars(tf)
        first = pd.Timestamp(b.end[int(np.argmax(st != 0))])
        if first > D.COUNT_FROM:
            out.append(f"{name}は{first:%Y-%m-%d}まで向きが決まらない")
    return "。".join(out)


def depth_table(got):
    rows = []
    for fname, lads, _ in FRAMES:
        parts = []
        for name in (*METHODS, ALL):
            if name == ALL:
                x = pd.concat(parts, ignore_index=True)
            else:
                x = main_line(got[name])
                x = x[x.ladder.isin(lads)]
                parts.append(x)
            u = x.drop_duplicates(["side", "time"])
            share = lambda m: round(float(np.mean(m)), 3) if len(u) else np.nan
            rows.append(dict(frame=fname, method=name, entries=len(u),
                             big_wave_depth_median=round(float(u.big_depth.median()), 3),
                             big_wave_over_618=share(u.big_depth > 0.618), big_wave_over_786=share(u.big_depth > LAPSE),
                             big_wave_786_broken_by_close_higher_frame=share(u.big_lapsed == 1),
                             big_wave_786_broken_by_close_entry_frame=share(u.big_lapsed_entry_frame == 1),
                             last_wave_depth_median=round(float(u.last_depth.median()), 3),
                             last_wave_over_786=share(u.last_depth > LAPSE), last_wave_over_100=share(u.last_depth > 1)))
    return pd.DataFrame(rows)


def build(dirs):
    mk = D.Market()
    got = lists(dirs)
    for name, d in got.items():
        d["leg_end"] = legs(mk, d)
        got[name] = d.join(depths(mk, d))
        same = got[name].big_depth - got[name].fib_big          # scan.py の列と同じ値になること
        assert np.nanmax(np.abs(same)) < 0.0015, (name, float(np.nanmax(np.abs(same))))
    return mk, got


def main(*dirs):
    mk, got = build(dirs)
    days_weeks = span(mk)
    save = lambda t, n: t.to_csv(D.STUDY / "tables" / n, index=False, encoding="utf-8-sig")
    rows = frame_rows(got, days_weeks, main_line, row="本筋(日足も4時間足も同じ向き)")
    rows += frame_rows(got, days_weeks, lambda d: d[d.daily_same], row="参考: 日足だけ同じ向き")
    rows += frame_rows(got, days_weeks, lambda d: d[d.daily_anti], row="別の行: 日足が逆(入らない)")
    rows += frame_rows(got, days_weeks, lambda d: d[d.daily_same & against(d, "dir_H4")], row="別の行: 4時間足が逆(入らない)")
    rows += frame_rows(got, days_weeks, lambda d: main_line(d)[main_line(d).big_lapsed == 0],
                       row="当てていない読み: 本筋から、大きい波の78.6%を実体で抜けた物を外す(K53)")
    counts = pd.DataFrame(rows)
    counts["counted_from"] = str(START.date())
    counts["warmup"] = warmup(mk)
    save(counts, "mainline_counts.csv")
    save(depth_table(got), "mainline_depth.csv")
    add_signs(got)
    save(k27_tables(got, days_weeks), "mainline_k27.csv")
    save(both_tables(mk, dirs[4], dirs[5], days_weeks), "mainline_both_sides.csv")
    early = pd.concat([d[~d.daily_anti & ~against(d, "dir_H4") & (pd.to_datetime(d.time) < START)] for d in got.values()],
                      ignore_index=True)
    save(early[["source", "ladder", "side", "time", "etype", "pattern", "dir_D", "dir_H4"]], "mainline_warmup_entries.csv")
    cols = ["source", "ladder", "side", "time", "etype", "pattern", "entry", "stop", "target", "opp", "top_time",
            "leg_end", "dir_W", "dir_D", "dir_H4", "dir_H1", "big_depth", "big_lapsed", "big_lapsed_entry_frame",
            "last_depth", "signs", "sign_build", "sign_same", "sign_pool"]
    big = pd.concat([main_line(d[d.ladder.str.endswith("M15")]) for d in got.values()], ignore_index=True)
    save(big[cols], "mainline_entries_big.csv")
    pd.to_pickle(got, Path(dirs[5]) / "mainline_lists.pkl")
    print("span", days_weeks, {k: (len(v), int(v.daily_anti.sum())) for k, v in got.items()})


if __name__ == "__main__":
    main(*sys.argv[1:7])
