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
METHODS = {"reversal": "(1)反転の型", "cont": "(2)継続の型", "line_htf": "(3)抜けた線に戻る(線は上の足)",
           "line_ltf": "(3)比べる用: 線は入る足"}
MAIN = ("reversal", "cont", "line_htf")  # 重なりを除く表に入れる3つ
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


def count(d, span, size, **label):
    days, weeks = span
    n, o = len(d), opps(d)
    return dict(**label, entries=n, opportunities=o, opp_linked=opps_linked(d) if n else 0,
                entries_per_week=round(n / weeks, 2), opp_per_week=round(o / weeks, 2),
                entries_per_day=round(n / days, 3), opp_per_day=round(o / days, 3), owner_goal=GOAL[size])


def etypes(d, method):
    if method.startswith("line"):
        names = (("touch1", "1回目の戻り"), ("touch2", "2回目の戻り"))
    else:
        names = (("break", "抜けで入る"), ("return", "戻りで入る"))
    return [(label, d[d.etype == key] if len(d) else d) for key, label in names] + [("両方", d)]


def pick(cache, pair, ladders, method, name="base", **sw):
    d = cache.get(pair, ladders, name)
    d = d[d.method == method] if len(d) else d
    return once(gate(d, **dict(BASE, **sw)))


def method_tables(cache, span, frames, pair="USDJPY", **label):
    rows = []
    for method, mname in METHODS.items():
        for fname, (ladders, size) in frames.items():
            d = pick(cache, pair, ladders, method)
            for ename, x in etypes(d, method):
                rows.append(count(x, span, size, **label, method=mname, frame=fname, entry=ename))
    return pd.DataFrame(rows)


def overlap_table(cache, span, frames, pair="USDJPY", **label):
    rows = []
    for fname, (ladders, size) in frames.items():
        each = {m: pick(cache, pair, ladders, m) for m in MAIN}
        all3 = once_bar(pd.concat(each.values(), ignore_index=True))
        r = count(all3, span, size, **label, frame=fname, set="3つの方法の重なりを除く")
        keys = {m: set(zip(x.side, x.opp)) if len(x) else set() for m, x in each.items()}
        r.update(opp_in_2_methods=sum(sum(k in s for s in keys.values()) >= 2 for k in set().union(*keys.values())))
        rows.append(r)
        more = once_bar(pd.concat([*each.values(), pick(cache, pair, ladders, "line_ltf")], ignore_index=True))
        rows.append(count(more, span, size, **label, frame=fname, set="参考: (3)の入る足の線も足す"))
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
    """決まりを1つずつ足した時の数。上から順に足していく。"""
    seq = [("0 前の作り(型の一番安い所・右肩の山谷を求める)。直し無し、利益2倍", "old", dict(pull=False), False),
           ("1 同じ注文は1回(足の組でしぼってから)", "old", dict(pull=False), True),
           ("2 押しが終わった後の入りを外す", "old", {}, True),
           ("3 AIの決まり2つ(atlow・rswing)を外す", "base", {}, True),
           ("4 指標の発表の前後60分は入らない(K03)", "base", dict(news="news"), True),
           ("5 急な値動き(ATR×3)の逆向きは入らない(K06)", "base", dict(news="news", fall="fall"), True),
           ("6 158〜162円のドル円の買いをしない(K05)", "base", dict(news="news", fall="fall", band=True), True)]
    off = dict(rr="rr_top", pull=True, news=None, fall=None, band=False)
    rows = []
    for method, mname in METHODS.items():
        for fname, (ladders, size) in FRAMES.items():
            for label, name, sw, dedupe in seq:
                nm = name if method in R.SHAPE else "base"
                d = cache.get("USDJPY", ladders, nm)
                d = gate(d[d.method == method], **dict(off, **sw))
                if dedupe:
                    d = once(d)
                rows.append(count(d, span, size, method=mname, frame=fname, step=label))
    return pd.DataFrame(rows)


def switches(cache, span):
    """1つだけ変えた時(ほかは基準)。"""
    cases = [("基準", "base", {}), ("atlow・rswing を入れる(前の作り)", "old", {}),
             ("M176 の例外を入れる(大きい波だけ)", "m176", {}), ("利益2倍を近い主要な線で測る", "base", dict(rr="rr_near")),
             ("利益2倍を型の高さで測る(スライド8。反転の型だけ)", "base", dict(rr="rr_height")), ("利益2倍でしぼらない", "base", dict(rr=None)),
             ("指標の時刻を外さない", "base", dict(news=None)), ("指標の前後30分", "base", dict(news="news30")),
             ("急な値動きを外さない", "base", dict(fall=None)), ("急な値動き: 入る足だけ見る", "base", dict(fall="fall_entry_only")),
             ("急な値動き: 入る足1本", "base", dict(fall="fall_n1")), ("急な値動き: 入る足16本", "base", dict(fall="fall_n16")),
             ("急な値動き: 向きを問わない", "base", dict(fall="fall_both_ways")), ("158〜162円を外さない", "base", dict(band=False))]
    rows = []
    for label, name, sw in cases:
        for fname, (ladders, size) in FRAMES.items():
            each = []
            for method, mname in METHODS.items():
                if name == "m176" and size != "big":
                    continue
                if sw.get("rr") == "rr_height" and method != "reversal":
                    continue  # 型の高さは反転の型にしか無い
                if name == "old" and method not in R.SHAPE:
                    nm = "base"
                else:
                    nm = name
                d = pick(cache, "USDJPY", ladders, method, nm, **sw)
                rows.append(count(d, span, size, case=label, frame=fname, method=mname))
                if method in MAIN:
                    each.append(d)
            if each:
                rows.append(count(once_bar(pd.concat(each, ignore_index=True)), span, size, case=label, frame=fname,
                                  method="3つの重なりを除く"))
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
            for g in ("g_dow", "g_line", "g_ema", "g_macd", "g_pin"):
                r[g] = int(d[g].sum())
            for k in range(1, 6):
                r[f"grounds_{k}"] = int((d.grounds == k).sum())
            for c in ("ピンバー", "包み足", "大陽線"):
                r["candle_" + c] = int((d.candle == c).sum())
            r.update(ltf_dow_same=int(d.ltf_dow_same.sum()), daily_against=int(((d.dir_D == "下") & (d.side == "long") |
                     (d.dir_D == "上") & (d.side == "short")).sum()), news_day_unknown=int(d.news_day_unknown.sum()))
            rows.append(r)
    return pd.DataFrame(rows)


def rise(cache):
    """急に増えた所を疑う: atlow・rswing を外して増えた入りの中身(反転の型、利益2倍、直し済み)。"""
    rows = []
    for fname, (ladders, _) in FRAMES.items():
        off = dict(news=None, fall=None, band=False)
        old = pick(cache, "USDJPY", ladders, "reversal", "old", **off)
        new = pick(cache, "USDJPY", ladders, "reversal", **off)
        k0 = set(zip(old.side, old.time, old.entry, old.stop))
        o0 = set(zip(old.side, old.opp))
        added = new[[k not in k0 for k in zip(new.side, new.time, new.entry, new.stop)]]
        rows.append(dict(frame=fname, old=len(old), new=len(new), added=len(added),
                         added_in_old_opportunity=sum(k in o0 for k in zip(added.side, added.opp)),
                         added_right_shoulder_not_swing=int(added.r_not_swing.sum()),
                         added_pattern_above_pullback_low=int(added.bottom_above_low.sum()),
                         added_DB=int((added.pattern == "DB").sum()), added_IHS=int((added.pattern == "IHS").sum()),
                         added_break=int((added.etype == "break").sum()), added_return=int((added.etype == "return").sum()),
                         added_stop_under_10pips=int((added.stop_pips < 10).sum()),
                         old_stop_median=old.stop_pips.median(), added_stop_median=added.stop_pips.median(),
                         max_entries_in_one_opportunity=int(new.groupby(["side", "opp"]).size().max()),
                         opp_with_2_or_more=int((new.groupby(["side", "opp"]).size() >= 2).sum())))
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
                              frame=fname, method="3つの重なりを除く"))
    return pd.DataFrame(rows)


def main(folder):
    cache, T_ = Cache(folder), T
    T_.mkdir(exist_ok=True)
    mk = D.Market()
    span = mk.span()
    save = lambda d, n: d.to_csv(T_ / n, index=False, encoding="utf-8-sig")
    save(method_tables(cache, span, FRAMES), "by_method.csv")
    ref = {"大: 2組を合わせて(参考)": (("H4>M15", "H1>M15"), "big")}
    save(pd.concat([overlap_table(cache, span, FRAMES), overlap_table(cache, span, ref)]), "overlap_removed.csv")
    save(big_small(cache), "big_small_overlap.csv")
    save(steps(cache, span), "steps.csv")
    save(switches(cache, span), "switches.csv")
    save(records(cache), "records.csv")
    save(rise(cache), "rise_check.csv")
    if (Path(folder) / "USDJPY_M5-M1_base.pkl").exists() and (Path(folder) / "USDJPY_M15-M1_base.pkl").exists():
        save(pd.concat([method_tables(cache, span, M1FRAMES).assign(table="方法ごと"),
                        overlap_table(cache, span, M1FRAMES).assign(table="重なりを除く")]), "m1_frames.csv")
    other = []
    for pair in D.OTHERS:
        sp = D.Market(pair).span()
        other.append(method_tables(cache, sp, FRAMES, pair, note=D.NOTE_OTHER).assign(pair=pair, table="方法ごと"))
        other.append(overlap_table(cache, sp, FRAMES, pair, note=D.NOTE_OTHER).assign(pair=pair, table="重なりを除く"))
    save(pd.concat(other), "other_pairs.csv")
    cols = [c for c in base_rows(cache, ("H4>M15",)).columns]
    lst = pd.concat([base_rows(cache, lad, (*MAIN, "line_ltf")).assign(frame=f) for f, (lad, _) in FRAMES.items()
                     if len(lad) == 1], ignore_index=True)
    save(lst[["frame", *cols]], "entries_usdjpy.csv")
    if (Path(folder) / "USDJPY_H4-M15_kp=2.pkl").exists():
        save(sensitivity(cache, span), "sensitivity.csv")
    print("span(days, weeks)", span)


if __name__ == "__main__":
    main(sys.argv[1])
