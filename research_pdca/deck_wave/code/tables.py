"""一覧(run.py の出力)から回数の表を作る。勝ち負けは計算しない。
使い方: python tables.py 作業フォルダ"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
import pandas as pd

import data as D
import run as R

T = D.STUDY / "tables"
FRAMES = {  # 名前: (足の組, 大小, 目標)
    "大: 4時間足→15分足": (("H4>M15",), "big"), "大: 1時間足→15分足": (("H1>M15",), "big"),
    "小: 1時間足→5分足": (("H1>M5",), "small"), "小: 15分足→5分足": (("M15>M5",), "small"),
    "小: 上の2組を合わせて": (("H1>M5", "M15>M5"), "small")}
M1FRAMES = {"15分足→1分足": (("M15>M1",), "small"), "5分足→1分足": (("M5>M1",), "small"),
            "1分足の2組を合わせて": (("M15>M1", "M5>M1"), "small")}
GOAL = dict(big="週1回くらい(所有者 M202)", small="1日数回(所有者 M200)")
METHODS = {"reversal": "(1)反転の型", "cont": "(2)継続の型(利確は未決。利益の決まり無し)",
           "cont_pull": "押しの終わりの旗・三角", "line_htf": "(3)抜けた線に戻る(線は上の足)", "line_ltf": "(3)比べる用: 線は入る足"}
MAIN = ("reversal", "line_htf", "cont_pull")  # 重なりを除く表に入れる物。継続は利確が未決なので入れない
NOFLAG = ("reversal", "line_htf")
SETS = {"旗・三角(押しの終わり)を入れない": NOFLAG, "旗・三角(押しの終わり)を入れる": MAIN}
ATLOW = dict(base="atlow", before="before_atlow", s1="s1_atlow", s2="s2_atlow", s3="s3_atlow", s4="s4_atlow", m176="m176atlow")
ETYPES = dict(break_="抜けで入る", return_="戻りで入る", touch1="1回目の戻り", touch2="2回目の戻り")
BASE = dict(rr="rr_top", pull=True, news="news", fall="fall", band=True)


class Cache:
    def __init__(self, folder):
        self.folder, self.mem = Path(folder), {}

    def get(self, pair, ladders, name="base"):
        """足の組の一覧。無い組は base を使わず、エラーにする。"""
        out = []
        for lad in ladders:
            key = f"{pair}_{lad.replace('>', '-')}_{name}"
            if key not in self.mem:
                self.mem[key] = pd.read_pickle(self.folder / f"{key}.pkl")
            out.append(self.mem[key])
        return pd.concat(out, ignore_index=True)


def gate(d, rr="rr_top", pull=True, news="news", fall="fall", band=True):
    """入らない決まりを順に当てる。d は足の組でしぼった後の物。"""
    # CORE K56: 利益が損の2倍未満は入らない
    if not len(d):
        return d
    m = np.ones(len(d), bool)
    if pull:
        m &= d.pull_over.values == 0
    if rr:
        m &= d[rr].values >= 2
    for col in (news, fall):
        if col:
            m &= d[col].values == 0
    if band:
        m &= d.band.values == 0
    return d[m]


def once(d):
    """同じ注文は1回(足の組でしぼった後に当てる)。"""
    return d.drop_duplicates(["side", "time", "entry", "stop"]) if len(d) else d


def once_bar(d):
    """方法をまたいで重なりを除く: 同じ向き・同じ時刻の入りは1回。"""
    return d.sort_values(["time", "ladder", "method"], kind="stable").drop_duplicates(["side", "time"]) if len(d) else d


def opps(d):
    """同じ向き・同じ押しの底(底を付けた1分足)は1つの機会。"""
    return len(d[["side", "opp"]].drop_duplicates()) if len(d) else 0


def opps_linked(d):
    """点検役の数え方: 同じ底、または同じ入りの時刻でつながる物を1つにする。"""
    par = {}

    def find(z):
        par.setdefault(z, z)
        while par[z] != z:
            par[z] = par[par[z]]
            z = par[z]
        return z

    for r in d.itertuples():
        par[find(("o", r.side, r.opp))] = find(("t", r.side, r.time))
    return len({find(("o", r.side, r.opp)) for r in d.itertuples()})


def firsts(d):
    """上の足の押し1回(向きと押しが始まった足の時刻)につき、最初の入りだけ。"""
    return d.sort_values("time", kind="stable").drop_duplicates(["side", "top_time"]) if len(d) else d


def week_of(times):
    ny = pd.DatetimeIndex(pd.to_datetime(times)).tz_localize("UTC").tz_convert("America/New_York").tz_localize(None) \
        + pd.Timedelta(hours=7)
    return ny.floor("1D") - pd.to_timedelta(ny.weekday, unit="D")


def weeks_none(d, span):
    return span[1] - (week_of(d.time).nunique() if len(d) else 0)


def count(d, span, size, low=None, **label):
    """low: 「型に押しの一番安い所を含む」を求めた時の行(あれば並べて書く)。"""
    days, weeks = span
    n, o = len(d), opps(d)
    f = firsts(d)
    out = dict(**label, entries=n, opportunities=o, first_per_pullback=len(f), opp_linked=opps_linked(d) if n else 0,
               entries_per_week=round(n / weeks, 2), opp_per_week=round(o / weeks, 2), first_per_week=round(len(f) / weeks, 2),
               entries_per_day=round(n / days, 3), opp_per_day=round(o / days, 3), first_per_day=round(len(f) / days, 3),
               weeks_none=weeks_none(d, span), owner_goal=GOAL[size])
    if low is not None:
        x = firsts(low)
        out.update(atlow_entries=len(low), atlow_opportunities=opps(low), atlow_first_per_pullback=len(x),
                   atlow_weeks_none=weeks_none(low, span))
    return out


def etypes(method):
    if method.startswith("line"):
        names = (("touch1", "1回目の戻り"), ("touch2", "2回目の戻り"))
    else:
        names = (("break", "抜けで入る"), ("return", "戻りで入る"))
    return [(label, key) for key, label in names] + [("両方", None)]


def only(d, etype):
    return d if etype is None or not len(d) else d[d.etype == etype]


def pick(cache, pair, ladders, method, name="base", **sw):
    d = cache.get(pair, ladders, name)
    d = d[d.method == method] if len(d) else d
    if name.endswith("atlow") and method == "cont_pull" and len(d):  # 旗・三角は探した後にしぼる
        d = d[d.bottom_above_low == 0]
    sw = dict(BASE, **sw)
    if method == "cont":
        sw["rr"] = None  # 継続の型の利確は資料に決まりが無い(未決)。利益の決まりでしぼらない
    return once(gate(d, **sw))


def method_tables(cache, span, frames, pair="USDJPY", **label):
    rows = []
    for method, mname in METHODS.items():
        for fname, (ladders, size) in frames.items():
            d, low = pick(cache, pair, ladders, method), pick(cache, pair, ladders, method, "atlow")
            for ename, key in etypes(method):
                rows.append(count(only(d, key), span, size, only(low, key), **label, method=mname, frame=fname, entry=ename))
    return pd.DataFrame(rows)


def union(cache, pair, ladders, methods, name="base", **sw):
    return once_bar(pd.concat([pick(cache, pair, ladders, m, name, **sw) for m in methods], ignore_index=True))


def overlap_table(cache, span, frames, pair="USDJPY", **label):
    rows = []
    for fname, (ladders, size) in frames.items():
        for sname, methods in SETS.items():
            rows.append(count(union(cache, pair, ladders, methods), span, size,
                              union(cache, pair, ladders, methods, "atlow"), **label, frame=fname, set=sname))
        rows.append(count(union(cache, pair, ladders, (*MAIN, "line_ltf")), span, size,
                          union(cache, pair, ladders, (*MAIN, "line_ltf"), "atlow"), **label, frame=fname,
                          set="参考: 旗・三角と、(3)の入る足の線も足す"))
    return pd.DataFrame(rows)


HEAD_FRAMES = {"大: 4時間足→15分足": (("H4>M15",), "big"), "大: 1時間足→15分足": (("H1>M15",), "big"),
               "大: 上の2組を合わせて": (("H4>M15", "H1>M15"), "big"), **{k: v for k, v in FRAMES.items() if v[1] == "small"}}
TARGETS = {"押しが始まった所(損の2倍以上)": "rr_top", "一番近い主要な線(損の2倍以上。M162 Q7)": "rr_near"}


def headline(cache, span, frames, pair="USDJPY"):
    rows = []
    for fname, (ladders, size) in frames.items():
        for tname, rr in TARGETS.items():
            for sname, methods in SETS.items():
                rows.append(count(union(cache, pair, ladders, methods, rr=rr), span, size,
                                  union(cache, pair, ladders, methods, "atlow", rr=rr), frame=fname, target=tname, set=sname))
        rows.append(count(pick(cache, pair, ladders, "cont"), span, size, pick(cache, pair, ladders, "cont", "atlow"),
                          frame=fname, target="未決(利益の決まりの前)", set="継続の型だけ"))
    return pd.DataFrame(rows)


def big_small(cache):
    """大きい波と小さい波で同じ機会がどれだけあるか(足してはいけない分)。"""
    rows = []
    small = once_bar(base_rows(cache, ("H1>M5", "M15>M5")))
    ks = set(zip(small.side, small.opp))
    for lad in ("H4>M15", "H1>M15"):
        d = once_bar(base_rows(cache, (lad,)))
        k = set(zip(d.side, d.opp))
        rows.append(dict(big=lad, big_opportunities=len(k), also_in_small=len(k & ks),
                         entries_rr_over_5=int((d.rr_top > 5).sum()), entries_rr_over_10=int((d.rr_top > 10).sum()),
                         entries=len(d)))
    return pd.DataFrame(rows)


def steps(cache, span):
    """決まりを1つずつ足した時の数(反転の型と全部)。直しは全部入った後。"""
    seq = [("1 同じ注文は1回、利益2倍(押しが始まった所)", dict(pull=False)), ("2 押しが終わった後の入りを外す", {}),
           ("3 指標の発表の前後60分は入らない(K03)", dict(news="news")),
           ("4 急な値動き(ATR×3)の逆向きは入らない(K06)", dict(news="news", fall="fall")),
           ("5 158〜162円のドル円の買いをしない(K05)", dict(news="news", fall="fall", band=True))]
    off = dict(rr="rr_top", pull=True, news=None, fall=None, band=False)
    rows = []
    for method, mname in METHODS.items():
        for fname, (ladders, size) in FRAMES.items():
            for label, sw in seq:
                d = pick(cache, "USDJPY", ladders, method, **dict(off, **sw))
                low = pick(cache, "USDJPY", ladders, method, "atlow", **dict(off, **sw))
                rows.append(count(d, span, size, low, method=mname, frame=fname, step=label))
    return pd.DataFrame(rows)


def repair_steps(cache, span):
    """点検の後の直しを1つずつ足した時の、直す前と後の数。"""
    seq = [("0 直す前", "before", ("reversal", "cont", "line_htf")),
           ("1 型の前が逆の動きの旗・三角を、継続から別の組へ", "s1", ("reversal", "cont", "line_htf")),
           ("2 右肩・後の底は、入る足までに確定した左右2本の谷", "s2", ("reversal", "cont", "line_htf")),
           ("3 抜けた線は2回の接触でよい(3回以上は強いと記録)", "s3", ("reversal", "cont", "line_htf")),
           ("4 押しの底は判断の足まで見る(機会の数え方の直し)", "s4", ("reversal", "cont", "line_htf")),
           ("5 三尊の頭は、2つの首の間で一番先の所", "base", ("reversal", "cont", "line_htf")),
           ("6 継続の型は利確が未決なので合計から外す", "base", NOFLAG)]
    rows = []
    for label, name, methods in seq:
        for fname, (ladders, size) in HEAD_FRAMES.items():
            for sname, flags in (("旗・三角(押しの終わり)を入れない", False), ("旗・三角(押しの終わり)を入れる", True)):
                def take(nm):
                    out = []
                    for m in (*methods, *(("cont_pull",) if flags else ())):
                        d = cache.get("USDJPY", ladders, nm)
                        d = d[d.method == m]
                        if nm.endswith("atlow") and m in ("cont", "cont_pull"):
                            d = d[d.bottom_above_low == 0]
                        kw = dict(BASE, rr=None) if m == "cont" and label.startswith("6") else BASE
                        out.append(once(gate(d, **kw)))
                    return once_bar(pd.concat(out, ignore_index=True))
                rows.append(count(take(name), span, size, take(ATLOW[name]), step=label, frame=fname, set=sname))
    return pd.DataFrame(rows)


def switches(cache, span):
    """1つだけ変えた時(ほかは基準)。"""
    cases = [("基準", "base", {}), ("型に押しの一番安い所を含む(絵の形)", "atlow", {}),
             ("M176 の例外を入れる(大きい波だけ)", "m176", {}), ("利益2倍を近い主要な線で測る", "base", dict(rr="rr_near")),
             ("利益2倍を型の高さで測る(スライド8。反転の型だけ)", "base", dict(rr="rr_height")), ("利益2倍でしぼらない", "base", dict(rr=None)),
             ("指標の時刻を外さない", "base", dict(news=None)), ("指標の前後30分", "base", dict(news="news30")),
             ("急な値動きを外さない", "base", dict(fall=None)), ("急な値動き: 入る足だけ見る", "base", dict(fall="fall_entry_only")),
             ("急な値動き: 入る足1本", "base", dict(fall="fall_n1")), ("急な値動き: 入る足16本", "base", dict(fall="fall_n16")),
             ("急な値動き: 急落も急騰も両方止める(K06)", "base", dict(fall="fall_both_ways")),
             ("158〜162円を外さない", "base", dict(band=False))]
    rows = []
    for label, name, sw in cases:
        for fname, (ladders, size) in FRAMES.items():
            each = []
            for method, mname in METHODS.items():
                if name == "m176" and size != "big":
                    continue
                if sw.get("rr") == "rr_height" and method != "reversal":
                    continue  # 型の高さは反転の型にしか無い
                d = pick(cache, "USDJPY", ladders, method, name, **sw)
                rows.append(count(d, span, size, case=label, frame=fname, method=mname))
                if method in MAIN:
                    each.append(d)
            if each:
                rows.append(count(once_bar(pd.concat(each, ignore_index=True)), span, size, case=label, frame=fname,
                                  method="重なりを除く合計(継続は入れない)"))
    return pd.DataFrame(rows)


def hidden_db(cache, span):
    """逆三尊を先に見て同じ足は1件、にしたため隠れた二番底。"""
    rows = []
    for fname, (ladders, size) in FRAMES.items():
        a = pick(cache, "USDJPY", ladders, "reversal")
        b = pick(cache, "USDJPY", ladders, "reversal", "dbonly")
        k = set(zip(a.side, a.time, a.etype, a.pattern))
        same = set(zip(a.side, a.time, a.etype))
        h = b[[(r.side, r.time, r.etype, "DB") not in k and (r.side, r.time, r.etype) in same for r in b.itertuples()]]
        rows.append(dict(frame=fname, db_rows_counted=int((a.pattern == "DB").sum()), db_rows_if_alone=len(b),
                         db_hidden_behind_head_and_shoulders=len(h)))
    return pd.DataFrame(rows)


def base_rows(cache, ladders, methods=MAIN):
    return pd.concat([pick(cache, "USDJPY", ladders, m) for m in methods], ignore_index=True)


def records(cache):
    rows = []
    for fname, (ladders, _) in FRAMES.items():
        for method, mname in METHODS.items():
            d = pick(cache, "USDJPY", ladders, method)
            if not len(d):
                continue
            r = dict(frame=fname, method=mname, entries=len(d))
            for col in ("stop_pips", "spread_pips", "stop_over_spread", "shoulder_ratio", "gone_to_top", "gone_to_height",
                        "retest_depth_atr", "fib_big", "fib_last"):
                x = d[col].dropna() if col in d else pd.Series(dtype=float)
                for q, tag in ((0.1, "p10"), (0.5, "median"), (0.9, "p90")):
                    r[f"{col}_{tag}"] = round(float(x.quantile(q)), 3) if len(x) else np.nan
            r.update(stop_under_10pips=int((d.stop_pips < 10).sum()), spread_zero=int((d.spread_pips <= 0).sum()),
                     stop_under_5_spreads=int((d.stop_over_spread < 5).sum()),
                     fib_big_38_62=int(d.fib_big.between(0.382, 0.618).sum()), fib_last_38_62=int(d.fib_last.between(0.382, 0.618).sum()),
                     fib_big_50_62=int(d.fib_big.between(0.5, 0.618).sum()))
            for col, q in (("break_over_neck2", "mean"), ("neck_slope_over_head", "median"), ("shape_over_pull", "median"),
                           ("rs_over_head", "median")):
                x = d[col].dropna() if col in d else pd.Series(dtype=float)
                r[f"{col}_{q}"] = round(float(getattr(x, q)()), 3) if len(x) else np.nan
            r["break_not_over_neck2"] = int((d.break_over_neck2 == 0).sum()) if "break_over_neck2" in d else 0
            if "strong_line" in d:
                r["strong_line_3_touches"] = int((d.strong_line == 1).sum())
            for g in ("g_dow", "g_line", "g_ema", "g_macd", "g_pin"):
                r[g] = int(d[g].sum())
            for k in range(1, 6):
                r[f"grounds_{k}"] = int((d.grounds == k).sum())
            for c in ("ピンバー", "包み足", "大陽線"):
                r["candle_" + c] = int((d.candle == c).sum())
            r.update(ltf_dow_same=int(d.ltf_dow_same.sum()), daily_against=int(d.daily_against.sum()), news_day_unknown=int(d.news_day_unknown.sum()))
            rows.append(r)
    return pd.DataFrame(rows)


def sensitivity(cache, span):
    rows = []
    names = [("基準", "", "base")] + [(k, v, f"{k}={v}") for k, vs in R.VARY.items() for v in vs] + \
        [("m176の" + k, v, f"m176+{k}={v}") for k, v in (("wave_limit", 0.618), ("wave_limit", 1.0), ("wave", 150), ("wave", 400))]
    for param, value, name in names:
        m176 = name.startswith("m176+")
        for fname, (ladders, size) in FRAMES.items():
            if m176 and size != "big":
                continue
            each = []
            for method in METHODS:
                shapes_only = param in R.ONLY_SHAPE and method not in R.SHAPE
                lines_only = param in R.ONLY_LINE and method not in R.LINE
                if shapes_only or lines_only:
                    d = pick(cache, "USDJPY", ladders, method)
                else:
                    d = pick(cache, "USDJPY", ladders, method, name)
                    rows.append(count(d, span, size, param=param, value=value, frame=fname, method=METHODS[method]))
                if method in MAIN:
                    each.append(d)
            rows.append(count(once_bar(pd.concat(each, ignore_index=True)), span, size, param=param, value=value,
                              frame=fname, method="重なりを除く合計(継続は入れない)"))
    return pd.DataFrame(rows)


def main(folder):
    cache, T_ = Cache(folder), T
    T_.mkdir(exist_ok=True)
    mk = D.Market()
    span = mk.span()
    save = lambda d, n: d.to_csv(T_ / n, index=False, encoding="utf-8-sig")
    save(method_tables(cache, span, FRAMES), "by_method.csv")
    save(overlap_table(cache, span, HEAD_FRAMES), "overlap_removed.csv")
    save(headline(cache, span, HEAD_FRAMES), "headline.csv")
    save(repair_steps(cache, span), "repair_steps.csv")
    save(hidden_db(cache, span), "hidden_double_bottom.csv")
    save(big_small(cache), "big_small_overlap.csv")
    save(steps(cache, span), "steps.csv")
    save(switches(cache, span), "switches.csv")
    save(records(cache), "records.csv")
    if (Path(folder) / "USDJPY_M5-M1_base.pkl").exists() and (Path(folder) / "USDJPY_M15-M1_base.pkl").exists():
        save(pd.concat([method_tables(cache, span, M1FRAMES).assign(table="方法ごと"),
                        overlap_table(cache, span, M1FRAMES).assign(table="重なりを除く"),
                        headline(cache, span, M1FRAMES).assign(table="見出し")]), "m1_frames.csv")
    other = []
    for pair in D.OTHERS:
        sp = D.Market(pair).span()
        other.append(method_tables(cache, sp, FRAMES, pair, note=D.NOTE_OTHER).assign(pair=pair, table="方法ごと"))
        other.append(overlap_table(cache, sp, FRAMES, pair, note=D.NOTE_OTHER).assign(pair=pair, table="重なりを除く"))
    save(pd.concat(other), "other_pairs.csv")
    cols = [c for c in base_rows(cache, ("H4>M15",)).columns]
    lst = pd.concat([base_rows(cache, lad, (*MAIN, "cont", "line_ltf")).assign(frame=f) for f, (lad, _) in FRAMES.items()
                     if len(lad) == 1], ignore_index=True)
    cols = [c for c in lst.columns if c != "frame"]
    save(lst[["frame", *cols]], "entries_usdjpy.csv")
    if (Path(folder) / "USDJPY_H4-M15_kp=2.pkl").exists():
        save(sensitivity(cache, span), "sensitivity.csv")
    print("span(days, weeks)", span)


if __name__ == "__main__":
    main(sys.argv[1])
