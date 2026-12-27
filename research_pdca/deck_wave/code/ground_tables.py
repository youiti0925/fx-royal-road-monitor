"""ground.py の列から表を作る。勝ち負けは計算しない。「落とすとしたら」の数は比べるためで、元の一覧は変えない。
使い方: python ground_tables.py cols 一覧のフォルダ 出力フォルダ 大4h|大1h|小|15m1m   (足の組ごと。同時に3まで)
        python ground_tables.py tables 出力フォルダ"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
import pandas as pd

import data as D
import ground as G
import tables as T

FRAMES = {  # 鍵: (名前, 足の組, 入れる方法)
    "大4h": ("大: 4時間足→15分足", ("H4>M15",), T.NOFLAG), "大1h": ("大: 1時間足→15分足", ("H1>M15",), T.NOFLAG),
    "小": ("小: 2組を合わせて", ("H1>M5", "M15>M5"), T.NOFLAG),
    "15m1m": ("小: 15分足→1分足(旗・三角も)", ("M15>M1",), T.MAIN)}


def base(cache, key):
    """元の一覧と、型がある (向き, 時刻)。"""
    _, lads, methods = FRAMES[key]
    rows = T.union(cache, "USDJPY", lads, methods)
    shp = pd.concat([T.pick(cache, "USDJPY", lads, m) for m in ("reversal", "cont_pull")], ignore_index=True)
    return rows, set(zip(shp.side, shp.time))


def rules():
    """名前: (CORE, 落とすとしたら True になる列の式, 補足)。どれも1つだけ当てる。"""
    r = {}

    def add(name, core, fn, note=""):
        r[name] = (core, fn, note)

    add("8項目に反対が1つでもある", "K48", lambda d: d.e_disagree > 0, "壁の ATR は入る足")
    add("8項目に反対が1つでもある(壁の ATR は日足)", "K48", lambda d: d.e_D_disagree > 0)
    add("指標を除く7項目に反対が1つでもある", "K48・K44", lambda d: d.e_disagree_noind > 0, "壁の ATR は入る足")
    for k in G.EIGHT:
        add(f"8項目の「{k}」が反対", "K47", lambda d, k=k: d[f"item_{k}"] == -1)
    add("6つの質問(1・2・3・5・6)に いいえ がある", "K50", lambda d: d.six_block == 1)
    for q in ("q1_trend", "q2_line", "q3_agree", "q5_action", "q6_stop"):
        add(f"質問 {q} が いいえ", "K50", lambda d, q=q: d[q] == 0)
    add("質問1を HH/HL の形で読むと いいえ", "K50", lambda d: d.q1_trend_struct == 0, "別の読み")
    add("質問4(指標)が いいえ", "K50", lambda d: d.q4_indicator == 0, "記録だけ。K44")
    add("5軸が2以下", "K49", lambda d: d.five <= 2, "指標の2軸を含む")
    add("5軸: 指標を除く3軸が2以下(=3軸全部が要る)", "K49・K44", lambda d: d.five_noind <= 2, "参考")
    add("3軸が1以下", "K30", lambda d: d["axes"] <= 1)
    add("3軸が2以下(=トリプルだけ残す)", "K29", lambda d: d["axes"] <= 2)
    add("軸A: 押しが大きい波の 50〜61.8% に無い", "K31", lambda d: d.axis_a == 0, "帯の外は数えない")
    add("軸A: 50% まで届いていない", "K31", lambda d: d.axis_a_reached == 0, "別の読み")
    add("軸B: 首抜けの型が無い", "K33", lambda d: d.axis_b == 0)
    add("軸C: 転換の線が重ならない(上の足 ATR×0.5)", "K36・K37", lambda d: d.axis_c == 0)
    add("軸C: 転換の線が重ならない(入る足 ATR×0.5)", "K36・K37", lambda d: d.axis_c_narrow == 0, "別の幅")
    for tag, name in (("line", "日足・週足の線だけ"), ("r1", "線とキリ番1円"), ("r10", "線とキリ番10円")):
        for a, an in (("atrD", "日足の ATR"), ("atrE", "入る足の ATR")):
            add(f"手前の壁が {an}×3 以内({name})", "K10", lambda d, c=f"wall_{tag}_{a}": d[c] == 1)
    add("支える斜めの線が無い(上の足)", "K17・K22", lambda d: d.slant_htf == 0, "資料は線が無ければ入らないとは言っていない")
    add("支える斜めの線が無い(入る足)", "K17・K22", lambda d: d.slant_ltf == 0, "同上")
    add("支える斜めの線が無い(どちらの足も)", "K17・K22", lambda d: (d.slant_htf == 0) & (d.slant_ltf == 0), "同上")
    add("支える線が実体を横切る(どちらかの足)", "K21", lambda d: (d.slant_htf & d.slant_htf_body) | (d.slant_ltf & d.slant_ltf_body) == 1,
        "記録だけ。所有者は未決")
    add("2本の線が狭まる中(上の足)", "K25", lambda d: d.converging_htf == 1)
    add("2本の線が狭まる中(入る足)", "K25", lambda d: d.converging_ltf == 1)
    add("2本の線が狭まる中(どちらかの足)", "K25", lambda d: (d.converging_htf == 1) | (d.converging_ltf == 1))
    out = lambda x: x.notna() & ~x.between(G.RET_LO, G.RET_HI)
    add("戻りの深さ(抜けた後の先から戻った幅)が ATR×0.3〜1.0 の外", "K43", lambda d: out(d.ret_from_high_atr), "戻りの入りだけ")
    add("戻りの深さ(首との差)が ATR×0.3〜1.0 の外", "K43", lambda d: out(d.ret_past_neck_atr), "戻りの入りだけ。別の読み")
    add("上の足の HH/HL の形が入る向きでない", "K13", lambda d: d.htf_struct_side != 1, "向きの決まりは M166")
    return r


def measure(d, span):
    days, weeks = span
    o = T.opps(d)
    return dict(entries=len(d), opportunities=o, opp_per_week=round(o / weeks, 2), opp_per_day=round(o / days, 3))


def make_tables(folder, out):
    span = D.Market().span()
    agree, rule_rows, counts = [], [], []
    for key, (name, _, _) in FRAMES.items():
        d = pd.read_pickle(Path(folder) / f"ground_{key}.pkl")
        all_ = measure(d, span)
        rule_rows.append(dict(frame=name, rule="何も落とさない(元の一覧)", core="", note="", **all_,
                              lost_entries=0, lost_opportunities=0))
        for rn, (core, fn, note) in rules().items():
            bad = fn(d).astype(bool)
            m = measure(d[~bad], span)
            rule_rows.append(dict(frame=name, rule=rn, core=core, note=note, **m, lost_entries=int(bad.sum()),
                                  lost_opportunities=all_["opportunities"] - m["opportunities"]))
        for col, wall, items in (("e_agree", "入る足の ATR", "8項目"), ("e_D_agree", "日足の ATR", "8項目"),
                                 ("e_agree_noind", "入る足の ATR", "指標を除く7項目"),
                                 ("e_D_agree_noind", "日足の ATR", "指標を除く7項目")):
            for k in range(9):
                x, y = d[d[col] == k], d[d[col] >= k]
                agree.append(dict(frame=name, items=items, wall_atr=wall, agree=k, entries_exact=len(x),
                                  **{f"at_least_{a}": b for a, b in measure(y, span).items()}))
        for col, what in (("axes", "3軸"), ("five", "5軸"), ("five_noind", "5軸のうち指標以外")):
            for k in range(6 if col != "five_noind" else 4):
                if col == "axes" and k > 3:
                    break
                x, y = d[d[col] == k], d[d[col] >= k]
                counts.append(dict(frame=name, count=what, value=k, entries_exact=len(x),
                                   **{f"at_least_{a}": b for a, b in measure(y, span).items()}))
    save = lambda rows, n: pd.DataFrame(rows).to_csv(D.STUDY / "tables" / n, index=False, encoding="utf-8-sig")
    save(agree, "grounds_agree.csv")
    save(rule_rows, "grounds_rules.csv")
    save(counts, "grounds_axes.csv")
    keep = ["time", "ladder", "side", "method", "etype", "pattern"]
    per = []
    for key, (name, _, _) in FRAMES.items():
        d = pd.read_pickle(Path(folder) / f"ground_{key}.pkl")
        cols = keep + [c for c in d.columns if c.startswith(("item", "q", "five", "e_", "axis", "axes", "swing_", "struct_"))
                       and not c.endswith("_side")] + ["entry_strategy_now", "ret_from_high_atr", "ret_past_neck_atr",
                                                       "slant_htf", "slant_ltf", "slant_htf_body", "slant_ltf_body",
                                                       "converging_htf", "converging_ltf", "wall_r1_dist_atrD",
                                                       "wall_r1_dist_atrE", "fib_big_now", "fib_last_now",
                                                       "slant_htf_rule_n", "slant_htf_kept_n", "slant_ltf_rule_n",
                                                       "slant_ltf_kept_n"]
        per.append(d[cols].assign(frame=name).round(3))
    pd.concat(per).to_csv(D.STUDY / "tables/grounds_entries.csv", index=False, encoding="utf-8-sig")
    print("span", span)


def main():
    if sys.argv[1] == "cols":
        folder, out, key = sys.argv[2], Path(sys.argv[3]), sys.argv[4]
        out.mkdir(parents=True, exist_ok=True)
        rows, shapes = base(T.Cache(folder), key)
        mk = D.Market()
        d = G.Ground(mk).table(rows, shapes)
        d.to_pickle(out / f"ground_{key}.pkl")
        print(key, len(d), T.opps(d))
    else:
        make_tables(sys.argv[2], sys.argv[2])


if __name__ == "__main__":
    main()
