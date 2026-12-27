"""ground.py の列から表を作る。勝ち負けは計算しない。「落とすとしたら」の数は比べるためで、元の一覧は変えない。
使い方: python ground_tables.py cols 一覧のフォルダ 出力フォルダ 大4h|大1h|小|15m1m [番号 分ける数]   (同時に3まで)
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
    for p in G.PERIODS:
        for tail, how in (("keep", "割れた線を残す"), ("drop", "割れた線を外す")):
            add(f"支える斜めの線が無い(どちらの足も。{p}本、{how})", "K17・K22",
                lambda d, p=p, t=tail: (d[f"ln{p}_htf_sup_{t}"] == 0) & (d[f"ln{p}_ltf_sup_{t}"] == 0),
                "資料は線が無ければ入らないとは言っていない")
            add(f"2本の線が狭まる中(どちらかの足。{p}本、{how})", "K25",
                lambda d, p=p, t=tail: (d[f"ln{p}_htf_conv_{t}"] == 1) | (d[f"ln{p}_ltf_conv_{t}"] == 1))
        add(f"斜めの線が実体を横切る(どちらかの足。{p}本)", "K21",
            lambda d, p=p: (d[f"ln{p}_htf_body"] + d[f"ln{p}_ltf_body"]) > 0, "記録だけ。所有者は未決")
    out = lambda x: x.notna() & ~x.between(G.RET_LO, G.RET_HI)
    add("戻りの深さ(抜けた後の先から戻った幅)が ATR×0.3〜1.0 の外", "K43", lambda d: out(d.ret_from_high_atr), "戻りの入りだけ")
    add("戻りの深さ(首との差)が ATR×0.3〜1.0 の外", "K43", lambda d: out(d.ret_past_neck_atr), "戻りの入りだけ。別の読み")
    add("上の足の HH/HL の形が入る向きでない", "K13", lambda d: d.htf_struct_side != 1, "向きの決まりは M166")
    return r


def measure(d, span):
    days, weeks = span
    o = T.opps(d)
    return dict(entries=len(d), opportunities=o, opp_per_week=round(o / weeks, 2), opp_per_day=round(o / days, 3))


HI = dict(hi_up_entry="入る足の1つ上だけ", hi_up_pair="組の上の足の1つ上だけ", hi_D="日足だけ", hi_WD="週足と日足")
WALL = {"wall_r1_atrE": "入る足の ATR(線+1円)", "wall_line_atrD": "日足の ATR(線だけ)"}
KEEP = dict(keep="割れた線を残す", drop="割れた線を外す")


def load(folder, key):
    one = Path(folder) / f"ground_{key}.pkl"
    if one.exists():
        return pd.read_pickle(one)
    parts = sorted(Path(folder).glob(f"ground_{key}_part*.pkl"))
    return pd.concat([pd.read_pickle(p) for p in parts], ignore_index=True)


def eight2(d, hi, wall, line):
    """直した8項目: いつも同じになる3つ(型・ファンダ・リスク位置)を外した5つ。同じ根拠は1回だけ。"""
    sr = np.where(d[wall] == 1, -1, np.where(d[line] == 1, 1, 0))
    return pd.DataFrame({"上位足方向": d[hi], "ダウ構造": d["item_ダウ構造"], "サポレジ": sr,
                         "ローソク足反応": d["item_ローソク足反応"], "インジケーター": d["item_インジケーター"]})


def tables2(name, d, span):
    agree, items = [], []
    days, weeks = span
    for hi, hn in HI.items():
        for wall, wn in WALL.items():
            for p in G.PERIODS:
                for tail, kn in KEEP.items():
                    v = eight2(d, hi, wall, f"line_{p}_{tail}")
                    for ind, cols in (("入れる(5項目)", list(v.columns)), ("入れない(4項目)", list(v.columns[:-1]))):
                        a, x = (v[cols] == 1).sum(axis=1), (v[cols] == -1).sum(axis=1)
                        for k in range(len(cols) + 1):
                            row = dict(frame=name, higher=hn, wall=wn, line_period=p, broken_line=kn, indicator=ind, n=k,
                                       agree_entries=int((a == k).sum()), disagree_entries=int((x == k).sum()))
                            for tag, sub in (("agree_at_least", d[a >= k]), ("disagree_at_most", d[x <= k])):
                                row.update({f"{tag}_{m}": z for m, z in measure(sub, span).items()})
                            agree.append(row)
    one = [("上位足方向: " + hn, d[hi]) for hi, hn in HI.items()]
    one += [("ダウ構造", d["item_ダウ構造"])]
    one += [(f"サポレジ: 壁は{wn}、線は{p}本・{kn}", pd.Series(eight2(d, "hi_D", wall, f"line_{p}_{tail}")["サポレジ"]))
            for wall, wn in WALL.items() for p in G.PERIODS for tail, kn in KEEP.items()]
    one += [(k, d["item_" + k]) for k in ("ローソク足反応", "インジケーター")]
    for item, v in one:
        items.append(dict(frame=name, item=item, entries=len(d), disagree=int((v == -1).sum()), agree=int((v == 1).sum()),
                          unknown=int((v == 0).sum()), disagree_opportunities=T.opps(d[v == -1])))
    return agree, items


def line_rows(name, d):
    """前の作り(一番急な1本・250本)と、受け取った作り(3本まで)を並べる。入りの数。"""
    rows = []
    for tag, tn in (("htf", "上の足"), ("ltf", "入る足")):
        has = d[f"slant_{tag}_value"].notna()
        rows.append(dict(frame=name, tf=tn, version="前の作り(1本)", period=250, entries=len(d), with_line=int(has.sum()),
                         lines=int(has.sum()), lines_beyond_now=int((has & (d[f"slant_{tag}"] == 0)).sum()), lines_broken=int(d[f"slant_{tag}_broken"].sum()),
                         lines_broken_before_2nd=int(d[f"slant_{tag}_before2"].sum()),
                         entries_all_broken=int(d[f"slant_{tag}_broken"].sum()), support_keep=int(d[f"slant_{tag}"].sum()),
                         support_drop=int(((d[f"slant_{tag}"] == 1) & (d[f"slant_{tag}_broken"] == 0)).sum()),
                         lines_body=int(d[f"slant_{tag}_body"].sum()), lines_anchor_not_lowest=0))
        for p in G.PERIODS:
            k = f"ln{p}_{tag}"
            n = d[k + "_n"]
            rows.append(dict(frame=name, tf=tn, version="受け取った作り(3本まで)", period=p, entries=len(d),
                             with_line=int((n > 0).sum()), lines=int(n.sum()), lines_beyond_now=int(d[k + "_beyond"].sum()), lines_broken=int(d[k + "_broken"].sum()),
                             lines_broken_before_2nd=int(d[k + "_before2"].sum()),
                             entries_all_broken=int(((n > 0) & (n == d[k + "_broken"])).sum()),
                             support_keep=int(d[k + "_sup_keep"].sum()), support_drop=int(d[k + "_sup_drop"].sum()),
                             lines_body=int(d[k + "_body"].sum()), lines_anchor_not_lowest=int(d[k + "_not_edge"].sum())))
    either = dict(frame=name, tf="どちらかの足", entries=len(d))
    rows.append(dict(either, version="前の作り(1本)", period=250, support_keep=int(((d.slant_htf + d.slant_ltf) > 0).sum())))
    for p in G.PERIODS:
        rows.append(dict(either, version="受け取った作り(3本まで)", period=p,
                         support_keep=int(((d[f"ln{p}_htf_sup_keep"] + d[f"ln{p}_ltf_sup_keep"]) > 0).sum()),
                         support_drop=int(((d[f"ln{p}_htf_sup_drop"] + d[f"ln{p}_ltf_sup_drop"]) > 0).sum())))
    return rows


def lost_rows(name, d):
    """K20: 所有者の決まり(M039)だけなら引ける線が、残した線に無い場面。"""
    cols = [f"ln{p}_{tag}_{c}" for p in G.PERIODS for tag in ("htf", "ltf") for c in ("alone", "final", "lost_filter", "lost_top3")]
    bad = d[[c for c in cols if "_lost_" in c]].sum(axis=1) > 0
    return d.loc[bad, ["time", "ladder", "side", "method", *cols]].assign(frame=name)


def make_tables(folder, out):
    span = D.Market().span()
    agree, rule_rows, counts, agree2, items2, lines, lost = [], [], [], [], [], [], []
    for key, (name, _, _) in FRAMES.items():
        d = load(folder, key)
        a2, i2 = tables2(name, d, span)
        agree2 += a2
        items2 += i2
        lines += line_rows(name, d)
        lost.append(lost_rows(name, d))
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
    save(agree2, "grounds_eight5.csv")
    save(items2, "grounds_eight5_items.csv")
    save(lines, "grounds_lines.csv")
    save(pd.concat(lost), "grounds_lines_lost.csv")
    keep = ["time", "ladder", "side", "method", "etype", "pattern"]
    per = []
    for key, (name, _, _) in FRAMES.items():
        d = load(folder, key)
        cols = keep + [c for c in d.columns if c.startswith(("item", "q", "five", "e_", "axis", "axes", "swing_", "struct_"))
                       and not c.endswith("_side")] + ["entry_strategy_now", "ret_from_high_atr", "ret_past_neck_atr",
                                                       "wall_r1_dist_atrD", "wall_r1_dist_atrE", "fib_big_now", "fib_last_now"]
        cols += [c for c in d.columns if c.startswith(("hi_", "line_")) and c not in ("line", "line_break", "line_first")]
        cols += [f"ln{p}_{t}_{c}" for p in G.PERIODS for t in ("htf", "ltf") for c in ("n", "broken", "before2", "sup_keep",
                                                                                      "sup_drop")]
        cols = list(dict.fromkeys(cols))
        per.append(d[cols].assign(frame=name).round(3))
    pd.concat(per).to_csv(D.STUDY / "tables/grounds_entries.csv", index=False, encoding="utf-8-sig")
    print("span", span)


def main():
    if sys.argv[1] == "cols":
        folder, out, key = sys.argv[2], Path(sys.argv[3]), sys.argv[4]
        out.mkdir(parents=True, exist_ok=True)
        rows, shapes = base(T.Cache(folder), key)
        name = f"ground_{key}.pkl"
        if len(sys.argv) > 5:           # 長い足の組は分けて作る
            i, k = int(sys.argv[5]), int(sys.argv[6])
            rows = rows.iloc[len(rows) * i // k:len(rows) * (i + 1) // k]
            name = f"ground_{key}_part{i}.pkl"
        mk = D.Market()
        d = G.Ground(mk).table(rows, shapes)
        d.to_pickle(out / name)
        print(key, len(d), T.opps(d))
    else:
        make_tables(sys.argv[2], sys.argv[2])


if __name__ == "__main__":
    main()
