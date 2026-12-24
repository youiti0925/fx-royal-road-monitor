"""round8 の数を数える。勝ち負け・判断の足より後の値動きは計算しない。
使い方: python run.py        -> events_all.csv, scenes.csv, counts.csv, counts.md
        python run.py cut    -> 判断の足でデータを切っても同じ行になるかの確かめ
"""
import sys
from functools import lru_cache

import numpy as np
import pandas as pd

sys.dont_write_bytecode = True
import finder as F
from common import dow_states, pivot_flags, push_states
from find_scenes import Side, build_index

KEYS = [("M15", 5), ("M15", 3), ("M5", 5), ("M5", 3)]
MONTHS = 42                                   # 2022-01 から 2025-06
YEARS = ("2022", "2023", "2024", "2025")
TF_JA = {"M15": "15分足", "M5": "5分足"}
KIND_JA = {"A": "抜けてすぐ", "B": "戻ってから"}


def extras(P, ctx, tf, d):
    """まだ入れていない資料の決まりが、この場面に当たるか(1つずつ)。入る判断の足までの値だけ。"""
    bars, st4, _, _ = ctx
    T = bars[tf]
    five = {"M5": T, "H1": bars["H1"], "H4": bars["H4"], "D": bars["D"], "W": bars["W"]}
    states = {k: dow_states(bars[k], P.k_htf) for k in ("H1", "D", "W")}
    states["H4"] = push_states(bars["H4"], P.k_h4)[:2]
    ix = build_index(five)
    sides = {s: Side(five, 1 if s == "long" else -1, P, states) for s in ("long", "short")}
    rows = []
    for r in d.itertuples():
        S, t, m = sides[r.side], r.i, r.brk_i
        sign = S.sign
        o, h, l, c, a = S.M5_o, S.M5_h, S.M5_l, S.M5_c, S.M5_atr
        entry = c[t]
        assert abs(sign * entry - r.entry) < 0.002
        P.wall_round = False
        dw = S.walls(ix["D"][t], ix["W"][t], entry)[0]
        P.wall_round = True
        rn = (np.floor(entry / P.round_step) + 1) * P.round_step - entry
        lim = P.wall_atr * a[t]
        nbar = max(1, P.crisis_min // F.MIN[tf])
        rng = h[t - nbar + 1:t + 1] - l[t - nbar + 1:t + 1]
        body, upper = abs(c[t] - o[t]), h[t] - max(o[t], c[t])
        small = r.kind == "A" and not (c[t] > o[t] and body >= P.conf_atr * a[t] and not upper > body)
        bl = [i for i in range(max(0, m - 120), m - P.bu_k + 1) if S.bul[i]][-2:]
        rows.append(dict(
            x_wall=bool(min(dw, rn) <= lim), x_wall_dw=bool(dw <= lim), x_wall_round=bool(rn <= lim),
            x_158=bool(sign > 0 and sign * entry > P.interv),
            x_spike=bool((rng >= P.crisis_atr * a[t - nbar + 1:t + 1]).any()),
            x_small_body=bool(small),
            x_no_buildup=not (len(bl) == 2 and l[bl[1]] > l[bl[0]])))
    return pd.concat([d.reset_index(drop=True), pd.DataFrame(rows)], axis=1)


def setup():
    P = F.params()
    bars = F.all_bars(P)
    return P, bars, F.context(P, bars)


def all_runs(P, ctx):
    return {(tf, k): F.run(P, ctx, tf, k) for tf, k in KEYS}


def base_set(P, ctx, ev):
    """基本の組: 15分足・山谷5本・帯38.2〜78.6%・利確G1・2倍未満は見送り。"""
    d = F.pick(ev, "Z3")
    d = extras(P, ctx, "M15", d)
    return d, d[d.rr1 >= 2].reset_index(drop=True)


def stat(d, rr_col):
    n = len(d)
    r = dict(n=n, per_month=round(n / MONTHS, 2))
    for y in YEARS:
        r[y] = int((d.time.str[:4] == y).sum())
    r["buy"] = int((d.side == "long").sum())
    r["sell"] = int((d.side == "short").sum())
    for name, col in (("hours", "hours"), ("stop_pips", "stop_pips"), ("rr", rr_col)):
        r[name] = round(float(d[col].median()), 2) if n else None
    return r


def table(runs):
    rows = []
    for (tf, k), (ev, _, _) in runs.items():
        for z in F.ZONES:
            picked = F.pick(ev, z)
            for g, col in (("G1", "rr1"), ("G2", "rr2")):
                for skip in (True, False):
                    d = picked[picked[col] >= 2] if skip else picked
                    for kind in ("A", "B"):
                        rows.append(dict(tf=tf, k=k, zone=z, target=g, rr_skip="on" if skip else "off",
                                         entry=kind, **stat(d[d.kind == kind], col)))
    return pd.DataFrame(rows)


def md_table(t):
    head = "| 足 | 帯 | 利確 | 2倍未満を捨てる | 入り方 | 数 | 月平均 | 2022 | 2023 | 2024 | 2025 | 買/売 | 底から入るまで(時間) | 損切りpips | 利確÷損切り |"
    lines = [head, "|" + "---|" * 15]
    for r in t.itertuples(index=False):
        r = r._asdict() if hasattr(r, "_asdict") else r
        v = list(r.values())
        tf, k, z, g, skip, kind, n, pm, y1, y2, y3, y4, buy, sell, hours, stop, rr = v
        show = lambda x: "-" if x is None or pd.isna(x) else f"{x:g}"
        lines.append(f"| {TF_JA[tf]} | {z} | {g} | {'する' if skip == 'on' else 'しない'} | {KIND_JA[kind]} | {n} | {pm} | "
                     f"{y1} | {y2} | {y3} | {y4} | {buy}/{sell} | {show(hours)} | {show(stop)} | {show(rr)} |")
    return "\n".join(lines)


def counts_md(P, ctx, runs, t, full, base):
    ev, waves, pulls = runs[("M15", 5)]
    ab = lambda d: (int((d.kind == "A").sum()), int((d.kind == "B").sum()))
    a0, b0 = ab(full)
    a1, b1 = ab(base)
    z3 = [z for z in pulls.values() if "Z3" in z]
    late = F.pick(ev, "Z3", ("late",))
    either = full.drop_duplicates(["side", "end_i"])
    either_rr = base.drop_duplicates(["side", "end_i"])
    L = ["# 8回目の数(2026-12-24)", "",
         "数えたのは場面の数だけ。勝ち負け、利確や損切りに届いたかは計算していない。",
         "ドル円、2022-01 から 2025-06(3年半=42か月)、大きい波だけ、買いも売りも。所有者は未確認。", "",
         "## 基本の組", "",
         "15分足 / 帯 38.2〜78.6%(Z3) / 利確=波の端(G1) / 利確÷損切りが2未満は見送り / 山谷は左右5本。",
         f"**{len(base)}個(月 {len(base) / MONTHS:.2f}個)。抜けてすぐ {a1}、戻ってから {b1}。買い {int((base.side == 'long').sum())}、売り {int((base.side == 'short').sum())}。**",
         "年ごと: " + "、".join(f"{y}年 {int((base.time.str[:4] == y).sum())}" for y in YEARS) + "(2025年は6月まで)",
         "", "## 段ごとの残り(基本の組)", "",
         "| 段 | 数 |", "|---|---|",
         f"| 大きい波(始点ごとに1つ) | {len(waves)} |",
         f"| そのうち日足が逆でない時がある波 | {sum(waves.values())} |",
         f"| 押しが帯(38.2〜78.6%)に届いた(波の端ごとに1つ。日足が逆の時も含む) | {len(pulls)} |",
         f"| そのうち日足が逆でない | {len(z3)} |",
         f"| 向きが変わった = ネックを抜けた(抜けてすぐ) | {a0} |",
         f"| 戻ってから | {b0} |",
         f"| 抜けてすぐか戻ってからの、どちらかがある押し | {len(either)} |",
         f"| 2倍未満を捨てた後: 抜けてすぐ / 戻ってから | {a1} / {b1} (押しの数 {len(either_rr)}) |", "",
         f"- ネックが分かった時にはもう抜けていた(入らない。数えるだけ): {len(late)}件。",
         f"- 「戻ってから」で、入る値段がネックの内側(買いならネックより下)になる物: 帯Z3全体 {int(full[full.kind == 'B'].below_neck.sum())}件、"
         f"基本の組 {int(base[base.kind == 'B'].below_neck.sum())}件。指示の文どおり(前の足の高値を終値で越えた)だと入る。"
         "資料K43は「反発したか(レジサポ転換成立)」と書くので、ネックの外で閉じる条件を足すと、この分が減るか、後の足にずれる。所有者に確認が要る。", ""]
    F.NEED_NECK = True
    alt = F.pick(F.run(P, ctx, "M15", 5)[0], "Z3")
    F.NEED_NECK = False
    alt = alt[alt.rr1 >= 2]
    L[-1:-1] = [f"- その条件(ネックの外で閉じる)を足して数え直すと、基本の組は {len(alt)}個(抜けてすぐ {ab(alt)[0]}、戻ってから {ab(alt)[1]})。"]
    # まだ入れていない資料の決まり
    L += ["## まだ入れていない資料の決まり(基本の組に1つだけ足したら何個消えるか)", "",
          "| 決まり(資料の番号) | 消える(抜けてすぐ/戻ってから) | 残り |", "|---|---|---|"]
    for name, col in (("日足・週足の線か切りのいい数字が損切り足の値幅3倍以内(K10)", "x_wall"),
                      (" うち日足・週足の線だけ", "x_wall_dw"), (" うち切りのいい数字(1円)だけ", "x_wall_round"),
                      ("158円より上の買いはしない(K05)", "x_158"), ("急な値動きの後はしない(K06)", "x_spike"),
                      ("入る足の実体が値幅の1倍未満・逆の長いヒゲ(K42。抜けてすぐだけ)", "x_small_body"),
                      ("抜ける前の溜め(切り上げ)が無い(K27)", "x_no_buildup")):
        x = base[base[col]]
        L.append(f"| {name} | {ab(x)[0]}/{ab(x)[1]} | {len(base) - len(x)} |")
    L += ["| 指標の発表の前後はしない(K02・K03) | 数えられない(この期間の発表の日程表がリポジトリに無い) | - |", "",
          "- 上の「残り」は、1つずつ足した時の数。全部を一度に足した数ではない。",
          "- ほかに入れていない物: 抜けた次の足も同じ向き(K28。判断の足の次を見るので、入る足が1本後ろにずれる。数えていない)、"
          "フィボ50〜61.8%だけに限る(K31は帯Z1の行を見る)、転換の線(K29・K36)、週足・1時間足の向き(K07・K08)、ファンダ(K01)、"
          "指標(移動平均など。K44)、フラッグ・三角などの形の名前分け(K38)。", ""]
    main = t[t.k == 5]
    L += ["## 全部の組み合わせ(山谷は左右5本)", "",
          "帯: Z1=50〜61.8% / Z2=38.2〜61.8% / Z3=38.2〜78.6%。利確: G1=波の端 / G2=越えていない一番近い4時間足の山(谷)。"
          "時間・損切り・倍率はまん中の値。週末をまたぐ時間も入る。", "", md_table(main.drop(columns="k")
          .assign(k=5)[main.columns]), "",
          "## 山谷を左右3本にした時", "", md_table(t[t.k == 3]), "",
          "## AIの読み(指示や資料に細かい決まりが無い所)", "",
          "- 大きい波の向きと端は、今までの作り(4時間足の向き=M166、端は78.6%を終値で越えるまで残す)を使った。始点は端までの250本の一番安い足。",
          "- ネック: 底の後に山谷の谷ができたら、底とその谷の間の一番高い所。まだなら底の手前の一番新しい山。その谷が底と近いかは見ていない。",
          "- 「戻ってから」は、ネックから値幅の0.3倍以内に安値が来た回数が2回まで。抜けた足から24本まで。",
          "- 同じ押しで型ごとに最初の1回。週末・休み(3時間超の空き)の隣の足をネックや底にした物は捨てる。",
          "- G2の山が無い時は波の端を使う。", ""]
    (F.OUT / "counts.md").write_text("\n".join(L), encoding="utf-8")


def cut():
    """判断の足でデータを切って走らせ直し、そこまでの行が全部同じか。"""
    P, bars, ctx = setup()
    ev = F.run(P, ctx, "M15", 5)[0]
    _, base = base_set(P, ctx, ev)
    ok = True
    for r in base.iloc[[int((j + .5) * len(base) / 6) for j in range(6)]].itertuples():
        short = F.context(P, bars, until=r.time)
        assert short[0]["M15"].end.iloc[-1] == pd.Timestamp(r.time)
        ev2 = F.run(P, short, "M15", 5)[0]
        want = ev[ev.i <= r.i].reset_index(drop=True)
        same = want.equals(ev2)
        x = extras(P, short, "M15", F.pick(ev2, "Z3"))
        y = extras(P, ctx, "M15", F.pick(ev, "Z3"))
        same2 = y[y.i <= r.i].reset_index(drop=True).equals(x)
        ok &= same and same2
        print(r.time, r.side, r.kind, "rows", len(want), len(ev2), "same", same, "base+flags", same2)
    print("ALL SAME" if ok else "DIFFERENT")


def main():
    F.OUT.mkdir(parents=True, exist_ok=True)
    P, bars, ctx = setup()
    runs = all_runs(P, ctx)
    full, base = base_set(P, ctx, runs[("M15", 5)][0])
    t = table(runs)
    t.to_csv(F.OUT / "counts.csv", index=False, encoding="utf-8-sig")
    pd.concat([ev.sort_values(["i", "side", "kind"]) for ev, _, _ in runs.values()]).to_csv(
        F.OUT / "events_all.csv", index=False)
    base.to_csv(F.OUT / "scenes.csv", index=False, encoding="utf-8-sig")
    counts_md(P, ctx, runs, t, full, base)
    print((F.OUT / "counts.md").read_text(encoding="utf-8")[:4500])


if __name__ == "__main__":
    cut() if sys.argv[1:] == ["cut"] else main()
