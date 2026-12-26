"""round6 の写し(元は triple2/code/rules_off.py。AI_OFF と SOFT を読み込むだけに使う)。

決まりを1つずつ外して、場面の「数」だけを比べる。AI が足した決まりを全部外した設定も数える。

勝ち負け・その後の値動きは計算しない。利確と損切りは、入る時点の距離だけ。
出力: triple2_draft/round4/(rules_table.csv, ai_off_scenes.csv, rr_dist.csv, counts.json)
使い方: python rules_off.py
"""
import json
from multiprocessing import Pool

import numpy as np
import pandas as pd

from common import OUT, REPO, Params
from find_scenes import find, prepare

STREAMS = ("big", "small")
INF = 10 ** 9
LONG_WAIT = 1440  # E09 を外す: 5分足1440本(約5日)まで。無制限は型がたまり続けて計算が終わらない

SOURCES = {
    "M162": "research_pdca/materials/owner_messages.txt",
    "doctrine": "docs/doctrine_v7.md",
    "10段階": "research_pdca/materials/drive/owner_10steps_テキスト.txt",
}

# (id, 決まり(普通の日本語), 決めた人, 出どころの名前, 引用(原文のまま。AI は空), 外し方(None=外せない), 注)
RULES = [
    ("D05/D06", "ドル円の2022-01〜2025-06、FXCMの1分足だけを見る", "AI", "", "", None, "期間とデータは作業の指示。外して数えていない"),
    ("D07", "4時間足と日足はニューヨーク17時で区切る", "AI", "", "", {"utc_bars": True}, "外す=世界標準時で区切る(別の決め方)"),
    ("D10", "ATRと山谷がそろうまでの最初の部分は数えない", "AI", "", "", None, "計算できないので外せない"),
    ("W10", "4時間足の向きは、押し安値を終値で割るまで同じ。その向きにだけ入る", "owner", "M166", "あってる", None,
     "外すと買いと売りの定義がなくなる。M166 は絵1枚の色分けへの答え。「その向きにだけ入る」は10段階の「上位足に逆らわない」(CORE K08)"),
    ("S01/W11", "4時間足の向きがまだ不明な間は見ない", "AI", "", "", None, "データの最初だけ。外せない"),
    ("X06", "日足の向きが不明な間は見ない", "AI", "", "", {"d_unknown_ok": True},
     "資料はあいまい(「一致の時に進める」と「判定不能なら HOLD ではなく UNKNOWN」の両方がある)。AI外しでも残した"),
    ("H05", "日足が4時間足と逆向きなら見送る", "material", "doctrine",
     "両方向が一致(またはd1がレンジで h4が一方向)のとき以降の手順を進める", {"d_opposite_ok": True}, "ASSUMPTIONSでは未決扱い(CORE K12)"),
    ("S01b/W02", "日足の向きは左右5本の山2つ・谷2つで決める", "AI", "", "", {"d_push": True}, "外す=4時間足と同じ決め方(別の決め方)"),
    ("B06/B08", "値段が波の50%まで戻っていないと、フィボの根拠にしない", "material", "doctrine",
     "フィボナッチ 50-61.8% プライムゾーン", {"fib_any": True}, ""),
    ("B14", "大きい波の始点は、4時間足250本の中で探す", "AI", "", "", {"lookback": 500}, "数字は外せない。500本にした場合"),
    ("B02c", "小さい波の始点は直近の4時間足の谷(山)", "AI", "", "", None, "波の定義。外せない"),
    ("B09", "78.6%を終値で越えた波は使わない", "material", "doctrine", "最終ライン. その先 = トレンド失効", {"no_dead": True}, ""),
    ("X08", "一度終わった波は、同じ始点の間は戻さない", "AI", "", "", {"dead_revive": True}, ""),
    ("X10", "波の端が更新されたら(見ない条件に入ったら)、追っていた型を捨てる", "AI", "", "", {"keep_pending": True}, ""),
    ("P03", "型は、帯か転換ラインに着いた後にだけ探す", "material", "doctrine",
     "上位足のフィボゾーン到達 → 下位足にズームしてダブルトップ等のネック割れを発火点に使う", {"search_anywhere": True}, ""),
    ("P13", "型の点は全部、帯や線に着いた後の山谷でないといけない", "AI", "", "", {"pts_before_ok": True}, ""),
    ("S02", "5分足の山谷は左右5本で決める", "AI", "", "", {"k_m5": 3}, "数字は外せない。左右3本にした場合"),
    ("P01/P14", "フラッグ・三角・ウェッジは探していない(所有者は「数える」と決めた)", "AI", "", "", None,
     "AI の抜け。所有者(M162 Q4)と資料(CORE K38)は数えると言っている。入れると場面は増えるはず。数は測っていない"),
    ("X17", "追う型は最新の1つだけ(前の型は消す)", "AI", "", "", {"multi_pending": True}, ""),
    ("P04", "ダブルの2つの谷の差はATRの0.5倍以内", "material", "doctrine", "2山の高値差はATRの0.5倍以内が目安。", {"dbl_atr": 1e9},
     "資料の言葉は「目安」。どの足のATRかはAI"),
    ("P07", "トリプルの3つの谷の差はATRの0.5倍以内", "AI", "", "", {"tri_atr": 1.0}, "数字はダブルから借りた。1倍にした場合"),
    ("P12/X20", "三尊の頭は肩よりATRの0.5倍より大きく出る", "AI", "", "", {"hs_atr": 0.0}, ""),
    ("X18", "型の一番安い所を下に抜けたら、その型は捨てる", "material", "doctrine",
     "反転を根拠にしているなら抜けた時点で根拠崩壊 = 即損切り。", {"no_die": True},
     "点検で AI → 資料に直した(資料の「根拠崩壊」の読み)。AI外しでも残してある"),
    ("X19", "形が確定する前にネックを抜けていた型は捨てる", "AI", "", "", {"keep_late": True}, "使えるのは戻りの入りだけ"),
    ("N01/N02", "ネックは終値でATRの0.3倍以上抜ける", "material", "doctrine", "実体抜けの幅は ATR×0.3 以上を目安。", {"brk_atr": 0.0}, "外す=終値で少しでも越えればよい。資料の言葉は「目安」"),
    ("N04", "抜けの次の足が同じ向きに続かないと入らない", "material", "doctrine", "次足の方向継続(フェイク除外)", {"no_cont": True}, ""),
    ("N05", "「続いた」は、次の足が抜けた足の終値より先で閉じること", "AI", "", "", {"cont_loose": True}, "外す=ネックの先で閉じればよい"),
    ("X21", "次の足が続かなかった型は、戻りの入りにも使わない", "material", "doctrine",
     "ネックラインを実体クローズで抜けたか + ビルドアップ前提があるか + 次足の方向継続(フェイク除外)。", {"failed_ok_b": True},
     "点検で AI → 資料に直した。次の足が続かない抜けは抜けと認めない(CORE K28)、戻りの入りは「ブレイク後」(K43)。"
     "ただし「その型を二度と使わない(もう一度抜けても見ない)」所は AI"),
    ("N06", "確認足の実体はATRの1.0倍以上", "material", "doctrine",
     "ブレイク方向への中型実体足(ATR×1.0以上)が出現したか。", {"need_confirm": False, "wick_only": True},
     "数字は資料の文。ただし手順は「出現したか」、用語集は「望ましい」。無いと入らない、とは書いていない。必須にしたのは AI の読み"),
    ("E02", "確認足は「抜けた足の次の足」でないといけない", "material", "doctrine", "ブレイク方向を支持する次足。",
     {"conf_either": True}, "点検で AI → 資料に直した(用語集の「確認足」)。外す=抜けた足か次の足のどちらかでよい"),
    ("N08", "逆向きの長いヒゲの足は確認足にしない", "material", "doctrine", "逆方向の長ヒゲは確認足とは扱わない。", {"wick_rule": False}, "「長い=実体より長い」はAI"),
    ("E03", "戻りの入りは、ネックまで戻ること", "material", "doctrine", "ブレイク後、ネックラインまで戻って反発したか", {"touch_atr": 0.3}, "外す=手前(ATR0.3倍)でよい"),
    ("E04", "戻りの深さはATRの0.3〜1.0倍", "material", "doctrine", "深さ ATR×0.3〜1.0、戻り回数は1〜2回が理想。", {"depth_off": True}, "資料の言葉は「理想」。必須とは書いていない。どこから測るかは書いていない(E06)"),
    ("E05", "戻りは2回目まで", "material", "doctrine", "戻り回数は1〜2回が理想。", {"retest_max": INF}, "資料の言葉は「理想」"),
    ("E06", "戻りの深さは抜けた後の端から測る", "AI", "", "", {"depth_either": True},
     "外す=ネックから測ってもよい。資料は「深さ」「戻り」とだけ書いてあり、どこから測るかは書いていない"),
    ("E07", "戻りの反発の足はピンバー・包み足・大きい足だけ", "material", "10段階", "上位足の根拠ゾーンで下位足の反転が出ているか",
     {"rev_any": True}, "点検で AI → 資料に直した(10段階の6、CORE K40 K41: 反転の足が要る)。外す=入る向きの色の足なら何でもよい。"
     "どの足を数えるか(はらみ足は入れていない、大きい足=ATR1.0倍)は AI"),
    ("E09", "戻りは抜けてから24本(2時間)まで", "AI", "", "", {"retest_wait": LONG_WAIT}, "外す=約5日まで(無制限は計算していない)"),
    ("E10", "終値がネックの内側に戻ったら、戻りの入りは終わり", "AI", "", "", {"keep_after_fail": True},
     "資料に文はない(「ネックまで戻って反発」とだけ)。あいまい"),
    ("X30", "同じ足に型が2つ重なったら1つだけ数える", "AI", "", "", {"keep_dups": True}, "数え方"),
    ("L01/L03/X12", "転換ラインの2つの山の間で、終値が帯の上に出ていたら使わない", "material", "doctrine", "①天井に2度抑えられる", {"flip_mid_ok": True}, "資料の「2度抑えられる」を AI が形にした物"),
    ("L04", "転換ラインの2つの山の差はATRの0.5倍以内", "AI", "", "", {"flip_same": 1.0}, "数字は外せない。1倍にした場合"),
    ("L06", "転換ラインの突破は、ATRの0.3倍以上+次の足も同じ向き", "AI", "", "", {"flip_brk": 0.0, "flip_nonext": True}, "資料は「力強く」だけ"),
    ("L07", "突破の後、終値が帯を逆に越えた線は使わない", "material", "doctrine", "③かつての天井が床に変わる。", {"flip_broken_ok": True}, "資料の「床に変わる」を AI が形にした物"),
    ("L08", "転換ラインは4時間足250本前までの山で引く", "AI", "", "", {"flip_back": 500}, "数字は外せない。500本にした場合"),
    ("X14", "波の端より向こうの転換ラインは使わない", "AI", "", "", {"flip_any_price": True}, ""),
    ("X16/X11", "転換ラインは、今の押しが届いていないと根拠にしない", "AI", "", "", {"flip_no_arrive": True}, ""),
    ("V01/V02", "重なりは帯の中だけ(外れ0pips)。所有者は「少し外でもよい」", "AI", "", "", {"gap_pips": 10.0}, "外す=10pipsまで外でもよい(幅はまだ未決)"),
    ("V04", "根拠が2つ以上ないと入らない", "material", "doctrine", "3軸=スナイパーエントリー、2軸=候補、1軸以下=見送り。", {"min_count": 1}, ""),
    ("V05", "フィボ+転換ラインの2つ(型が帯の外)は入らない", "AI", "", "", {"pair_ok": True}, ""),
    ("F11/X27", "急な値動きは過去60分をさかのぼって見る", "AI", "", "", {"crisis_min": 5}, "外す=判断の足だけ見る"),
    ("F09", "ATRの3倍以上の急な値動きの時は入らない", "material", "doctrine", "ATR×3以上の急落/急騰検出", {"crisis_block": False}, "資料の言葉は「見送り推奨」"),
    ("F06", "158円より上では買わない", "material", "doctrine", "介入リスク帯(USD/JPY 158超)では新規ロング(円売り)を控え", {"interv_block": False}, ""),
    ("H06/H07", "日足・週足の線がATRの3倍以内にあれば入らない", "material", "doctrine",
     "D1/W1 の主要ライン(レジサポ・キリ番)が直上/直下 ATR×3 以内なら強制 HOLD", {"wall_block": False}, ""),
    ("R05", "利確は直近の主要な線(反対側の直近の高値・安値)", "owner", "M162", "Q7 利確の目標: 直近の主要な線",
     {"target_mode": "far"}, "外す=前の決め方(波の端)"),
    ("R06", "利確の線は、損切りの幅より先の物を選ぶ(手前すぎる山谷は飛ばす)", "AI", "", "", {"target_mode": "nearest"},
     "外す=一番手前の4時間足の山谷。資料(CORE K57)は「2.0に届かせるためだけに置かない」。飛ばしてよいかは所有者に聞く"),
    ("R01", "損切りは型の端の外、ATRの0.5倍", "owner", "M162", "", None, "外せない(損切りは必要)"),
    ("T04", "損切りのATRは5分足", "AI", "", "", {"stop_h4atr": True}, "外す=4時間足(別の決め方)"),
    ("R02", "ダブルの損切りは一番外の谷", "AI", "", "", {"edge_second": True}, "外す=二番目の谷"),
    ("R08", "利確までが損切りまでの2.0倍以上ないと入らない", "material", "doctrine", "**rr_minimum:** 2.0", {"rr_min": -INF}, "10段階にも「RR 1:2以上」(所有者の資料)"),
]

# AI が足した「落とす決まり」を全部外す(または一番ゆるい素直な読みにする)。資料・所有者の決まりは残す。
AI_OFF = dict(
    d_unknown_ok=False,                                    # X06 は資料の「一致の時に進める」の内として残す
    dead_revive=True, keep_pending=True, pts_before_ok=True, multi_pending=True, hs_atr=0.0,
    keep_late=True, cont_loose=True,
    depth_either=True, retest_wait=LONG_WAIT, keep_after_fail=True,
    flip_brk=0.0, flip_nonext=True, flip_any_price=True, flip_no_arrive=True, pair_ok=True, crisis_min=5,
)

# 点検(2026-12-24)で外した3つ: failed_ok_b(X21)、conf_either(E02)、rev_any(E07)。資料にある決まりなので残す。
# 作った本人の元の設定(この3つも外す)は比べるために残す。
AI_OFF_BUILDER = {**AI_OFF, "failed_ok_b": True, "conf_either": True, "rev_any": True}
SOFT = {"need_confirm": False, "wick_only": True, "depth_off": True, "retest_max": INF}   # 資料が「望ましい」「理想」と書く3つ(N06 E04 E05)

VARIANTS = {
    "base": {},
    "base_far": {"target_mode": "far"},
    "aioff_0": AI_OFF,
    "aioff_10": {**AI_OFF, "gap_pips": 10.0},
    "aioff_inf": {**AI_OFF, "gap_pips": INF},
    "aioff_0_far": {**AI_OFF, "target_mode": "far"},
    "aioff_0_nearest": {**AI_OFF, "target_mode": "nearest"},
    "aioff_0_nosize": {**AI_OFF, "need_confirm": False, "wick_only": True},
    "aioff_10_nosize": {**AI_OFF, "gap_pips": 10.0, "need_confirm": False, "wick_only": True},
    "aioff_0_buildup": {**AI_OFF, "need_buildup": True},
    "aioff_10_buildup": {**AI_OFF, "gap_pips": 10.0, "need_buildup": True},
    "aioff_inf_buildup": {**AI_OFF, "gap_pips": INF, "need_buildup": True},
    "aioff_0_soft": {**AI_OFF, **SOFT},
    "aioff_0_soft_buildup": {**AI_OFF, **SOFT, "need_buildup": True},
    "aioff_0_nearest_buildup": {**AI_OFF, "target_mode": "nearest", "need_buildup": True},
    "base_buildup": {"need_buildup": True},
    "builder_aioff_0": AI_OFF_BUILDER,
    "builder_aioff_0_buildup": {**AI_OFF_BUILDER, "need_buildup": True},
    "aioff_0_x21off": {**AI_OFF, "failed_ok_b": True},
    "aioff_0_e02off": {**AI_OFF, "conf_either": True},
    "aioff_0_e07off": {**AI_OFF, "rev_any": True},
}


def run(job):
    name, over = job
    P = Params()
    for k, v in over.items():
        assert hasattr(P, k), k
        setattr(P, k, v)
    df, _ = find(P, *prepare(P))
    return name, df


def keys(d):
    return set(zip(d.side, d.decision_i, d.entry_kind, d.pattern_id))


def bars(d):
    return set(zip(d.side, d.decision_i, d.entry_kind))


def summary(df):
    out = {}
    for s in STREAMS:
        d = df[df.stream == s]
        e = d[d.enter]
        year = e.decision_close_utc.str[:4]
        out[s] = dict(
            decisions=len(d), passed=len(e), patterns=int(e.pattern_id.nunique()),
            year={y: int((year == y).sum()) for y in ("2022", "2023", "2024", "2025")},
            side={k: int((e.side == k).sum()) for k in ("long", "short")},
            reasons={n: int((e.reason_count == n).sum()) for n in (3, 2)},
            entry={k: int((e.entry_kind == k).sum()) for k in ("A", "B")},
            sole={k: int(v) for k, v in d[~d.enter & ~d.skip.str.contains("・(?!ロ)", regex=True)].skip.value_counts().items()},
        )
    return out


def dist(df, name):
    rows = []
    for s in STREAMS:
        d = df[df.stream == s]
        others = d[d.skip.isin(["", "リスクリワードが2.0未満"])]
        for pop, x in (("判断の足の全部", d), ("RR以外は通った場面", others)):
            for col, label in (("rr_far", "前: 波の端"), ("rr", "今: 損切り幅より先の手前の山谷"),
                               ("rr_nearest", "参考: 一番手前の山谷")):
                v = x[col].dropna().astype(float)
                q = v.quantile([0, .25, .5, .75, 1]).round(2).tolist() if len(v) else [None] * 5
                rows.append(dict(setting=name, stream=s, population=pop, target=label, n=len(v), min=q[0], p25=q[1],
                                 median=q[2], p75=q[3], max=q[4], below_2=int((v < 2.0).sum()),
                                 fallback_far=int(x.target_src.str.startswith("波の端").sum()) if col == "rr" else None))
    return rows


def main():
    for rid, _, who, src, quote, _, _ in RULES:          # 引用が原文にあるかを確かめる
        if quote:
            text = (REPO / SOURCES[src if src in SOURCES else "M162"]).read_text(encoding="utf-8")
            assert quote in text, (rid, quote)
        assert (who == "AI") == (not quote) or rid == "R01", rid
    jobs = list(VARIANTS.items()) + [(f"rule{i}", r[5]) for i, r in enumerate(RULES) if r[5] is not None]
    # AI の決まりを全部外した設定から、1つだけ元に戻す(組み合わせで効く決まりを見る)
    default = Params()
    jobs += [(f"back_{k}", {**AI_OFF, k: getattr(default, k)}) for k, v in AI_OFF.items() if v != getattr(default, k)]
    with Pool(4) as pool:
        res = dict(pool.map(run, jobs, chunksize=1))
    base = res["base"]
    rows = []
    for i, (rid, text, who, src, quote, over, note) in enumerate(RULES):
        if rid == "R01":                                   # 所有者の言葉(M164)は行の中身をそのまま
            src, quote = "M164", "Q6 損切りは型の端(三尊なら右肩、ダブルなら山・谷)の少し外"
            assert quote in (REPO / SOURCES["M162"]).read_text(encoding="utf-8")
        row = dict(id=rid, rule=text, decided_by=who, source=src, source_quote=quote,
                   switch="" if over is None else json.dumps(over, ensure_ascii=False), note=note)
        for s in STREAMS:
            b = base[(base.stream == s) & base.enter]
            if over is None:
                row.update({f"{s}_if_off": -1, f"{s}_removes_alone": -1, f"{s}_lost_when_off": -1,
                            f"{s}_decisions_if_off": -1})
                continue
            d = res[f"rule{i}"]
            d = d[d.stream == s]
            e = d[d.enter]
            row.update({f"{s}_if_off": len(e), f"{s}_removes_alone": len(bars(e) - bars(b)),
                        f"{s}_lost_when_off": len(bars(b) - bars(e)), f"{s}_decisions_if_off": len(d)})
        rows.append(row)
    full = {s: int(((res["aioff_0"].stream == s) & res["aioff_0"].enter).sum()) for s in STREAMS}
    back = []
    for name, over in jobs:
        if not name.startswith("back_"):
            continue
        k = name[5:]
        d = res[name]
        back.append(dict(switch=k, **{f"{s}_all_ai_off": full[s] for s in STREAMS},
                         **{f"{s}_if_this_back": int(((d.stream == s) & d.enter).sum()) for s in STREAMS}))
    OUT.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(back).sort_values("big_if_this_back").to_csv(OUT / "ai_off_restore_one.csv", index=False, encoding="utf-8-sig")
    print(pd.DataFrame(back).sort_values("big_if_this_back").to_string(index=False))
    ja = dict(id="番号", rule="決まり", decided_by="決めた人(owner=所有者 material=資料 AI)", source="出どころ",
              source_quote="原文", switch="外し方(切り替え)", note="注")
    for s, n in (("big", "大きい波"), ("small", "小さい波")):
        ja.update({f"{s}_if_off": f"{n}:これだけ外した時に全部通る数", f"{s}_removes_alone": f"{n}:この決まりだけで落ちていた数",
                   f"{s}_lost_when_off": f"{n}:外すと通らなくなる数", f"{s}_decisions_if_off": f"{n}:外した時の判断の足の数"})
    pd.DataFrame(rows).rename(columns=ja).to_csv(OUT / "rules_table.csv", index=False, encoding="utf-8-sig")
    res["aioff_0"].to_csv(OUT / "ai_off_scenes.csv", index=False)
    res["aioff_10"].to_csv(OUT / "ai_off_10pips_scenes.csv", index=False)
    res["aioff_0_buildup"].to_csv(OUT / "ai_off_buildup_scenes.csv", index=False)
    pd.DataFrame(dist(base, "今の全部の決まり") + dist(res["aioff_0"], "AIの決まりを外した(幅0)")).to_csv(
        OUT / "rr_dist.csv", index=False, encoding="utf-8-sig")
    counts = {n: summary(res[n]) for n in VARIANTS}
    (OUT / "counts.json").write_text(json.dumps(counts, ensure_ascii=False, indent=1), encoding="utf-8")
    t = pd.DataFrame(rows)
    print(t[["id", "decided_by", "big_if_off", "big_removes_alone", "big_lost_when_off", "big_decisions_if_off",
             "small_if_off", "small_removes_alone"]].to_string(index=False))
    for n, c in counts.items():
        print(n, json.dumps(c, ensure_ascii=False))
    print(pd.DataFrame(dist(base, "base") + dist(res["aioff_0"], "aioff")).to_string(index=False))


if __name__ == "__main__":
    main()
