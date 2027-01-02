"""round9 の数を数える。勝ち負け・判断の足より後の値動きは計算しない。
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
SPIKE = 2.0                                   # 波の端のひげが ATR(4h) のこの倍より長い(今回の指示)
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


def spikes(ctx, tf, d):
    """波の端がある4時間足のひげ(波の向きの先)が、その前の足の ATR(4h) の何倍か。判断の足までの値だけ。"""
    bars = ctx[0]
    T, H = bars[tf], bars["H4"]
    hend = H.end.values
    out = []
    for r in d.itertuples():
        t, e = int(r.i), int(r.wave_end_h4)
        closed = int(np.searchsorted(hend, T.end.values[t], side="right"))
        if e < closed:
            o, h, l, c = (H[x].iloc[e] for x in "ohlc")
        else:                                     # できかけの4時間足
            assert e == closed
            part = T.iloc[:t + 1]
            part = part[part.t >= H.end.iloc[closed - 1]]
            o, h, l, c = part.o.iloc[0], part.h.max(), part.l.min(), part.c.iloc[-1]
        wick = h - max(o, c) if r.side == "long" else min(o, c) - l
        out.append(round(float(wick / H.atr.iloc[e - 1]), 3))
    d = d.reset_index(drop=True).copy()
    d["spike_wick_atr"] = out
    d["spike"] = d.spike_wick_atr > SPIKE
    return d


def pullbacks(d):
    return d.drop_duplicates(["side", "end_i"])


def base_set(P, ctx, ev):
    """基本の組: 15分足・山谷5本・帯38.2〜78.6%・利確G1・2倍未満は見送り。"""
    d = F.pick(ev, "Z3")
    d = spikes(ctx, "M15", extras(P, ctx, "M15", d))
    assert not d[d.kind == "B"].below_neck.any()          # 戻ってからは必ずネックの外で閉じる
    return d, d[d.rr1 >= 2].reset_index(drop=True)


def runs_with(P, ctx, neck, need_neck, keys=KEYS):
    F.NECK, F.NEED_NECK = neck, need_neck
    out = {}
    for tf, k in keys:
        necked = set()
        out[(tf, k)] = F.run(P, ctx, tf, k, necked) + (necked,)
    F.NECK, F.NEED_NECK = "new", True
    return out


def stat(d, rr_col):
    n = len(d)
    pb = pullbacks(d)
    r = dict(n=n, A=int((d.kind == "A").sum()), B=int((d.kind == "B").sum()), pull=len(pb),
             per_month=round(n / MONTHS, 2), pull_per_month=round(len(pb) / MONTHS, 2))
    for y in YEARS:
        r[y] = int((d.time.str[:4] == y).sum())
        r["pull_" + y] = int((pb.time.str[:4] == y).sum())
    r["buy"] = int((d.side == "long").sum())
    r["sell"] = int((d.side == "short").sum())
    r["pull_buy"] = int((pb.side == "long").sum())
    r["pull_sell"] = int((pb.side == "short").sum())
    for name, col in (("hours", "hours"), ("stop_pips", "stop_pips"), ("rr", rr_col)):
        r[name] = round(float(d[col].median()), 2) if n else None
    return r


def table(ctx, new, old):
    rows = []
    for (tf, k) in KEYS:
        for z in F.ZONES:
            pn = spikes(ctx, tf, F.pick(new[(tf, k)][0], z))
            po = F.pick(old[(tf, k)][0], z)
            for g, col in (("G1", "rr1"), ("G2", "rr2")):
                for skip in (True, False):
                    d = pn[pn[col] >= 2] if skip else pn
                    o = po[po[col] >= 2] if skip else po
                    ns = d[~d.spike]
                    rows.append(dict(tf=tf, k=k, zone=z, target=g, rr_skip="on" if skip else "off", **stat(d, col),
                                     nospike_n=len(ns), nospike_pull=len(pullbacks(ns)),
                                     oldneck_n=len(o), oldneck_A=int((o.kind == "A").sum()),
                                     oldneck_B=int((o.kind == "B").sum()), oldneck_pull=len(pullbacks(o))))
    return pd.DataFrame(rows)


def md_table(t):
    head = ("| 足 | 帯 | 利確 | 2倍未満を捨てる | 入る数(抜けてすぐ/戻ってから) | 押しの数 | 月平均(入る/押し) | 2022 | 2023 | 2024 | 2025 | "
            "買/売 | 底から入るまで(時間) | 損切りpips | 利確÷損切り | ひげ端を除く(入る/押し) | 前のネック: 入る(抜/戻) | 前のネック: 押し |")
    lines = [head, "|" + "---|" * 18]
    show = lambda x: "-" if x is None or pd.isna(x) else f"{x:g}"
    for r in t.to_dict("records"):
        years = " | ".join(str(r[y]) for y in YEARS)
        lines.append(f"| {TF_JA[r['tf']]} | {r['zone']} | {r['target']} | {'する' if r['rr_skip'] == 'on' else 'しない'} | "
                     f"{r['n']} ({r['A']}/{r['B']}) | {r['pull']} | {r['per_month']}/{r['pull_per_month']} | {years} | "
                     f"{r['buy']}/{r['sell']} | {show(r['hours'])} | {show(r['stop_pips'])} | {show(r['rr'])} | "
                     f"{r['nospike_n']}/{r['nospike_pull']} | {r['oldneck_n']} ({r['oldneck_A']}/{r['oldneck_B']}) | {r['oldneck_pull']} |")
    return "\n".join(lines)


def two_breaks(base):
    """同じ押しの2つの入り方が、別々の抜け(間で底を更新した)から出ている押しの数。"""
    g = base.groupby(["side", "end_i"])
    return int(sum(len(x) == 2 and x.brk_i.nunique() == 2 for _, x in g))


def counts_md(P, ctx, new, old, r8, t, full, base):
    ev, waves, pulls, necked = new[("M15", 5)]
    z3 = {key for key, z in pulls.items() if "Z3" in z}
    late = F.pick(ev, "Z3", ("late",))
    _, b_old = base_set_any(P, ctx, old)
    b_r8 = base_set_any(P, ctx, r8)[1]
    b_ns = base[~base.spike]

    def line(name, d):
        s = stat(d, "rr1")
        return (f"| {name} | {s['n']} | {s['A']} | {s['B']} | {s['pull']} | {s['per_month']} / {s['pull_per_month']} | "
                + " | ".join(f"{s[y]} / {s['pull_' + y]}" for y in YEARS)
                + f" | {s['buy']}/{s['sell']} | {s['pull_buy']}/{s['pull_sell']} | {s['stop_pips']:g} | {s['rr']:g} |")

    L = ["# 9回目の数(2026-12-24)", "",
         "数えたのは場面の数だけ。勝ち負け、利確や損切りに届いたかは計算していない。",
         "ドル円、2022-01 から 2025-06(3年半=42か月)、大きい波だけ、買いも売りも。所有者は未確認。",
         "「入る数」は入り方ごと、「押しの数」は同じ押し・戻りを1つと数えたもの。", "",
         "## 基本の組(15分足 / 帯38.2〜78.6% / 利確=波の端 / 利確÷損切り2未満は見送り / 山谷は左右5本)", "",
         "| 組 | 入る数 | 抜けてすぐ | 戻ってから | 押しの数 | 月平均(入る/押し) | 2022(入る/押し) | 2023 | 2024 | 2025(6月まで) | 買/売(入る) | 買/売(押し) | 損切りpips(中央) | 利確÷損切り(中央) |",
         "|" + "---|" * 14,
         line("**9回目**", base), line("9回目から「波の端が1本の長いひげ」を除く", b_ns),
         line("9回目の直しのうちネックだけ前のまま(戻ってからの直しは入れる)", b_old), line("8回目のまま", b_r8), "",
         f"- 波の端が1本の長いひげ(ひげが前の4時間足の ATR の2倍超)の押し: {len(pullbacks(base[base.spike]))}個(入る数 {int(base.spike.sum())})。",
         f"- 同じ押しで2つの入り方が、別々の抜け(間で底を更新した)から出た押し: {two_breaks(base)}個。", "",
         "## 段ごとの残り(基本の組)", "", "| 段 | 数 |", "|---|---|",
         f"| 大きい波(始点ごとに1つ) | {len(waves)} |",
         f"| そのうち日足が逆でない時がある波 | {sum(waves.values())} |",
         f"| 押しが帯(38.2〜78.6%)に届いた(波の端ごとに1つ。日足が逆の時も含む) | {len(pulls)} |",
         f"| そのうち日足が逆でない | {len(z3)} |",
         f"| そのうちネックが分かった時がある(帯の外にいる時を含む) | {len(z3 & necked)} |",
         f"| 抜けた(抜けてすぐ。帯の中・日足が逆でない・週末の隣でない) | {int((full.kind == 'A').sum())} |",
         f"| 戻ってから(同じ条件) | {int((full.kind == 'B').sum())} |",
         f"| 抜けてすぐか戻ってからの、どちらかがある押し | {len(pullbacks(full))} |",
         f"| 2倍未満を捨てた後: 抜けてすぐ / 戻ってから / 押しの数 | {int((base.kind == 'A').sum())} / {int((base.kind == 'B').sum())} / {len(pullbacks(base))} |", "",
         f"- ネックが分かった時にはもう抜けていた(入らない。数えるだけ): {len(late)}件。", "",
         "## まだ入れていない資料の決まり(基本の組に1つだけ足したら何個消えるか)", "",
         "| 決まり(資料の番号) | 消える(抜けてすぐ/戻ってから) | 残り(入る数) |", "|---|---|---|"]
    for name, col in (("日足・週足の線か切りのいい数字が損切り足の値幅3倍以内(K10)", "x_wall"),
                      (" うち日足・週足の線だけ", "x_wall_dw"), (" うち切りのいい数字(1円)だけ", "x_wall_round"),
                      ("158円より上の買いはしない(K05)", "x_158"), ("急な値動きの後はしない(K06)", "x_spike"),
                      ("入る足の実体が値幅の1倍未満・逆の長いヒゲ(K42。抜けてすぐだけ)", "x_small_body"),
                      ("抜ける前の溜め(切り上げ)が無い(K27)", "x_no_buildup")):
        x = base[base[col]]
        L.append(f"| {name} | {int((x.kind == 'A').sum())}/{int((x.kind == 'B').sum())} | {len(base) - len(x)} |")
    L += ["| 指標の発表の前後はしない(K02・K03) | 数えられない(この期間の発表の日程表がリポジトリに無い) | - |", "",
          "- 抜けた次の足も同じ向き(K28)は入れていない(入る足が1本後ろにずれる)。ほかに入れていない物: K01、K07・K08、K29・K36、K31の帯だけ、K38、K44。", "",
          "## 全部の組み合わせ(山谷は左右5本)", "",
          "帯: Z1=50〜61.8% / Z2=38.2〜61.8% / Z3=38.2〜78.6%。利確: G1=波の端 / G2=越えていない一番近い4時間足の山(谷)。"
          "時間・損切り・倍率はまん中の値。年ごとは入る数。「前のネック」は8回目のネックの決め方(戻ってからの直しは入れてある)。", "",
          md_table(t[t.k == 5]), "", "## 山谷を左右3本にした時", "", md_table(t[t.k == 3]), "",
          "## AIの読み(資料に細かい数字や決まりが無い所。所有者は未確認)", "",
          "- ネック(売り。買いは上下が逆): 戻りの上を付ける前の、最後の確定した谷。波の端より後の谷に限る。そういう谷が無い押しは入らない。",
          "- 戻りの上を2回以上試した(上の後の確定した山が、上から ATR×0.5 以内で、超えていない)時は、上と最後の試しの間の一番安い所。ATR は上の足の値。「確定した山」でなければ試しと数えない。",
          "- 「戻ってから」: ネックから ATR×0.3 以内に戻った後、前の足の安値を終値で割り、かつネックより下で閉じた足。戻りは2回まで、抜けた足から24本まで。",
          "- 抜けた = 終値がネックを ATR×0.3 以上越えた。",
          "- 長いひげの印: 波の端がある4時間足の、波の向きの先のひげ ÷ その1本前の足の ATR(4h) が2を超える。印だけで、消していない。",
          "- 大きい波の向きと端は今まで通り(4時間足の向き=M166)。同じ押しで型ごとに最初の1回。週末・休みの隣の足をネックや底にした物は捨てる。",
          "- G2の山が無い時は波の端を使う。", ""]
    (F.OUT / "counts.md").write_text("\n".join(L), encoding="utf-8")


def base_set_any(P, ctx, runs):
    d = F.pick(runs[("M15", 5)][0], "Z3")
    d = spikes(ctx, "M15", d)
    return d, d[d.rr1 >= 2].reset_index(drop=True)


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
        x = spikes(short, "M15", extras(P, short, "M15", F.pick(ev2, "Z3")))
        y = spikes(ctx, "M15", extras(P, ctx, "M15", F.pick(ev, "Z3")))
        same2 = y[y.i <= r.i].reset_index(drop=True).equals(x)
        ok &= same and same2
        print(r.time, r.side, r.kind, "rows", len(want), len(ev2), "same", same, "base+flags", same2)
    print("ALL SAME" if ok else "DIFFERENT")


def main():
    F.OUT.mkdir(parents=True, exist_ok=True)
    P, bars, ctx = setup()
    new = runs_with(P, ctx, "new", True)
    old = runs_with(P, ctx, "old", True)
    r8 = runs_with(P, ctx, "old", False, [("M15", 5)])
    full, base = base_set(P, ctx, new[("M15", 5)][0])
    t = table(ctx, new, old)
    t.to_csv(F.OUT / "counts.csv", index=False, encoding="utf-8-sig")
    pd.concat([v[0].sort_values(["i", "side", "kind"]) for v in new.values()]).to_csv(F.OUT / "events_all.csv", index=False)
    base.insert(0, "scene", base.groupby(["side", "end_i"], sort=False).ngroup() + 1)   # 押しの番号(時刻順)
    base.to_csv(F.OUT / "scenes.csv", index=False, encoding="utf-8-sig")
    counts_md(P, ctx, new, old, r8, t, full, base)
    print((F.OUT / "counts.md").read_text(encoding="utf-8")[:5000])


if __name__ == "__main__":
    cut() if sys.argv[1:] == ["cut"] else main()
