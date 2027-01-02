"""round11: 資料の決まりを1つずつ / 全部足した時の場面の数。数えるだけ(成績なし)。
使い方: python gates.py bars
        python gates.py walk L0 L0m5 L1     -> 入り方が変わる切り替えの組ごとに events を作る
        python gates.py report              -> round11/material_map.csv
        python gates.py cut L1              -> 判断の足でデータを切っても同じ行になるかの確かめ
"""
import sys

import pandas as pd

sys.dont_write_bytecode = True
import finder as F
sys.path.insert(0, str(F.HERE))          # finder が code_round7 を先頭に足すので、round11 の run を先に
from run import spikes

YEARS = ("2022", "2023", "2024", "2025")
MODE = ("pattern", "next_bar", "depth", "candle_b")
ALL = frozenset(MODE)
COMBOS = [frozenset()] + [frozenset([m]) for m in MODE + ("pattern_low",)] + [ALL] + [ALL - {m} for m in MODE] \
    + [frozenset(["next_bar", "depth", "candle_b"])]


def key(mode):
    return "+".join(sorted(mode)) or "base"


def walk(P, bars, name, mode, ctx=None):
    for m in F.SW:
        F.SW[m] = m in mode
    ctx = ctx or F.context(P, bars, name)
    return F.run(P, ctx, F.LADDERS[name][1], 5)[0]


# ふるい(入る前の行に掛けてから、1つの押しに付き型ごとに最初の1回を取る)
GATES = {
    "f": lambda d: (d.kind == "B") | d.conf,        # 「戻ってから」側は walk の candle_b
    "g": lambda d: d.buildup,
    "h": lambda d: ~d.wall,
    "i": lambda d: ~d.crisis,
    "d05": lambda d: d.flip05,
    "d10": lambda d: d.flip10,
    "d05at": lambda d: d.flip05_at,
    "d10at": lambda d: d.flip10_at,
    "l": lambda d: ~d.ban158,
}


def scenes(ev, gates=(), zone="Z3", wick=None):
    """ev に gates を掛けて、場面の行(利確が損切りの2倍以上)を返す。wick=(ctx,tf) なら波の端の長いひげを除く。"""
    d = ev
    for g in gates:
        d = d[GATES[g](d)]
    d = F.pick(d, zone)
    d = d[d.rr1 >= 2].reset_index(drop=True)
    if wick and len(d):
        d = spikes(wick[0], wick[1], d)
        d = d[~d.spike]
    return d


def count(d):
    pb = d.sort_values("i").drop_duplicates(["side", "end_i"])
    r = dict(scenes=len(pb), entries=len(d))
    for y in YEARS:
        r["y" + y] = int((pb.time.str[:4] == y).sum())
    return r


def two_of_three(E, mode_other, gates, flip):
    """(帯50〜61.8%, 型, 転換の線)のうち2つ以上。型は「型のネックを抜けて入る」作りの行で数える。"""
    turn = E[key(mode_other)]
    pat = E[key(mode_other | {"pattern"})]
    parts = [scenes(turn, gates + (flip,), "Z1"), scenes(pat, gates, "Z1"), scenes(pat, gates + (flip,), "Z3")]
    d = pd.concat(parts)
    return d.sort_values(["i", "side", "kind"]).drop_duplicates(["side", "end_i", "kind"])


def rows_for(P, bars, ladder, E, E5, ctx, ctx5):
    """ladder = L0 / L1。E は入る足そのまま、E5 は L0 を5分足にしたもの(L1 は None)。"""
    tf, rows = F.LADDERS[ladder][1], []
    base = E["base"]

    now = set(map(tuple, scenes(base)[["side", "end_i"]].values.tolist()))

    def add(rid, label, d, group):
        # 同じ押し = 今の作りの場面と同じ波の端(5分足の行は波の端の番号が違うので、時刻の波で比べられないため空)
        same = "" if (rid == "a" or (E5 and group in ("all", "drop") and rid != "-a")) else \
            len(now & set(map(tuple, d[["side", "end_i"]].values.tolist())))
        rows.append(dict(ladder=ladder, group=group, id=rid, rule=label, **count(d), same_as_now=same))

    add("0", "今の作り(10回目)", scenes(base), "one")
    if E5:
        add("a", "4時間足の波でも5分足で入る", scenes(E5["base"]), "one")
    add("b", "型(ダブル・三尊など)の完成が必要", scenes(E["pattern"]), "one")
    add("b2", "型の完成が必要(戻りの一番端を含む型だけ)", scenes(E["pattern_low"]), "ref")
    add("c", "戻りは50〜61.8%だけ", scenes(base, zone="Z1"), "one")
    add("d05", "昔の天井が床に変わった線が必要(幅ATR0.5)", scenes(base, ("d05",)), "one")
    add("d10", "同上(幅ATR1.0)", scenes(base, ("d10",)), "one")
    add("d05at", "同上、入る値段の所だけ(幅ATR0.5)", scenes(base, ("d05at",)), "ref")
    add("d10at", "同上、入る値段の所だけ(幅ATR1.0)", scenes(base, ("d10at",)), "ref")
    add("e", "抜けた次の足で入る(続かなければ見送り)", scenes(E["next_bar"]), "one")
    add("f", "確認の足(実体がATR1.0以上など)", scenes(E["candle_b"], ("f",)), "one")
    add("g", "抜ける前のため(安値の切り上げ)", scenes(base, ("g",)), "one")
    add("h", "日足・週足の線かキリ番が近ければ見送り", scenes(base, ("h",)), "one")
    add("i", "急な値動き(1本がATR3倍)の後は見送り", scenes(base, ("i",)), "one")
    add("i2", "波の端が長いひげなら除く(資料ではなく9回目の印)", scenes(base, wick=(ctx, tf)), "ref")
    add("j", "戻ってからの深さはATR0.3〜1.0", scenes(E["depth"]), "one")
    add("k2", "根拠2つ以上(帯・型・線)幅0.5", two_of_three(E, frozenset(), (), "d05"), "one")
    add("k2w", "根拠2つ以上 幅1.0", two_of_three(E, frozenset(), (), "d10"), "one")
    add("k3", "根拠3つ全部 幅0.5", scenes(E["pattern"], ("d05",), "Z1"), "one")
    add("k3w", "根拠3つ全部 幅1.0", scenes(E["pattern"], ("d10",), "Z1"), "one")
    add("l", "158円より上は買わない(頼まれた一覧の外)", scenes(base, ("l",)), "ref")

    # 全部入れ(L0 は5分足で入る)
    A, cA, atf = (E5, ctx5, "M5") if E5 else (E, ctx, tf)
    rest = ("f", "g", "h", "i")
    other = frozenset(["next_bar", "depth", "candle_b"])
    for suf, flip, w in (("", "d05", "幅0.5"), ("w", "d10", "幅1.0")):
        add("ALL3" + suf, f"全部入れ(根拠3つそろい、{w})", scenes(A[key(ALL)], rest + (flip,), "Z1"), "all")
        add("ALL2" + suf, f"全部入れ(根拠は2つ以上でよい、{w})", two_of_three(A, other, rest, flip), "all")
    # 全部入れから1つだけ外す(根拠3つそろい、幅0.5)
    full = rest + ("d05",)
    for rid, label, mode, gates, z in (
            ("b", "型", ALL - {"pattern"}, full, "Z1"), ("c", "帯50〜61.8%(38.2〜78.6%に戻す)", ALL, full, "Z3"),
            ("d", "線", ALL, rest, "Z1"), ("e", "次の足", ALL - {"next_bar"}, full, "Z1"),
            ("f", "確認の足", ALL - {"candle_b"}, ("g", "h", "i", "d05"), "Z1"),
            ("g", "ため", ALL, ("f", "h", "i", "d05"), "Z1"), ("h", "壁", ALL, ("f", "g", "i", "d05"), "Z1"),
            ("i", "急な値動き", ALL, ("f", "g", "h", "d05"), "Z1"), ("j", "戻りの深さ", ALL - {"depth"}, full, "Z1")):
        add("-" + rid, f"全部入れから「{label}」だけ外す", scenes(A[key(mode)], gates, z), "drop")
    if E5:
        add("-a", "全部入れから「5分足」だけ外す(15分足)", scenes(E[key(ALL)], full, "Z1"), "drop")
    return rows


def flip_stats(E, ladder):
    pb = scenes(E["base"]).sort_values("i").drop_duplicates(["side", "end_i"])
    return dict(ladder=ladder, scenes=len(pb), **{c: int(pb[c].sum()) for c in
                ("flip20p", "flip20r", "flip05", "flip10", "flip05_at", "flip10_at")})


def load(name):
    return pd.read_pickle(F.CACHE / f"r11_{name}.pkl")


def report():
    P = F.params()
    bars = F.all_bars(P)
    E = {n: load(n) for n in ("L0", "L0m5", "L1")}
    ctx = {n: F.context(P, bars, n) for n in E}
    rows = rows_for(P, bars, "L0", E["L0"], E["L0m5"], ctx["L0"], ctx["L0m5"]) \
        + rows_for(P, bars, "L1", E["L1"], None, ctx["L1"], None)
    t = pd.DataFrame(rows)
    F.OUT.mkdir(parents=True, exist_ok=True)
    t.to_csv(F.OUT / "material_map.csv", index=False, encoding="utf-8-sig")
    print(t.to_string(index=False))
    for n in ("L0", "L1"):
        print(flip_stats(E[n], n))
        base = scenes(E[n]["base"])
        walls = scenes(E[n]["base"])
        d = F.pick(E[n]["base"], "Z3")
        d = d[d.rr1 >= 2]
        print("wall labels", d[d.wall].drop_duplicates(["side", "end_i"]).wall_label.value_counts().to_dict())
        print("kinds", base.kind.value_counts().to_dict())


def main(a):
    P = F.params()
    bars = F.all_bars(P)
    if a[0] == "walk":
        for name in a[1:]:
            ctx = F.context(P, bars, name)
            E = {key(m): walk(P, bars, name, m, ctx) for m in COMBOS}
            pd.to_pickle(E, F.CACHE / f"r11_{name}.pkl")
            print(name, {k: len(v) for k, v in E.items()}, flush=True)
    elif a[0] == "cut":
        for name in a[1:]:
            E = load(name)
            for mode in (frozenset(), ALL):
                ev = E[key(mode)]
                ok = True
                for frac in (.25, .75):
                    r = ev.iloc[int(frac * len(ev))]
                    short = F.context(P, bars, name, until=r.time)
                    ev2 = walk(P, bars, name, mode, short)
                    want = ev[ev.i <= r.i].reset_index(drop=True)
                    same = want.equals(ev2)
                    ok &= same
                    print(name, key(mode), r.time, "rows", len(want), len(ev2), "same", same, flush=True)
                print(name, key(mode), "ALL SAME" if ok else "DIFFERENT")


if __name__ == "__main__":
    if sys.argv[1] == "report":
        report()
    elif sys.argv[1] == "bars":
        P = F.params()
        print({k: len(v) for k, v in F.all_bars(P).items()})
    else:
        main(sys.argv[1:])
