"""実験。観測専用 / READY通知不可 / 売買未使用。手順CD: 数える時に使う表(1行=1回の入る形。主の線2,377+三角106)と点検の表を作る。勝ち負け・合計は計算しない。
元の表を読み直すだけで作り直せる。python -B step_cd_final.py -> tables/step_cd_trades.csv.gz, step_cd_check.csv, step_cd_sources.csv
三角の行の45項目は step_bm3_items_tri.csv.gz(code/step_bm3_build.py)。下の「線の行は」の元は三角には当てはまらない。"""
import gzip
import hashlib
import re
from pathlib import Path
import pandas as pd

HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"
USED = []


def read(f):
    p = TAB / f; USED.append(p)
    return pd.read_csv(p, comment="#", dtype=str, keep_default_na=False)


# ---- 45項目の主の答え(列ごとの元。対応表は tables/step_bm3_map.csv)----
# K01 大きい向き(金利ほか)を記録 : step_bm3_items(_tri).K01 ← 線の行は step_bh_table.csv.gz の K01_agree / code/step_bh_table.py
# K02 指標と発言の予定表がある : step_bm3_items(_tri).K02 ← 線の行は step_bg2_table.csv.gz の K02_2y / code/step_bg2_table.py
# K03 前後60分に強い指標がない : step_bm3_items(_tri).K03 ← 線の行は items45_{p}.csv.gz の K03 / code/items45.py
# K05 口先介入の言葉・介入帯 : step_bm3_items(_tri).K05 ← 線の行は step_bg2_table.csv.gz の K05_2y / code/step_bg2_table.py
# K06 急落・急騰の逆張りをしない : step_bm3_items(_tri).K06 ← 線の行は step_bs_k06.csv.gz の K06_fix_after_rise_only / code/step_bs_k06.py
# K07 週・日・4時間・1時間の向き : step_bm3_items(_tri).K07 ← 線の行は items45_{p}.csv.gz の K07 / code/items45.py
# K08 上の足に逆らわない : step_bm3_items(_tri).K08 ← 線の行は step_bh_table.csv.gz の K08_strict_fs / code/step_bh_table.py
# K09 上の足の帯か線に届いた : step_bm3_items(_tri).K09 ← 線の行は step_by_k09.csv.gz の K09_fix_wide / code/step_by_k09.py
# K10 先の壁が遠い : step_bm3_items(_tri).K10 ← 線の行は step_ba2_{p}.csv.gz の K10s_tf / code/step_ba2_table.py
# K13 ダウの形を分類 : step_bm3_items(_tri).K13 ← 線の行は step_bx_fix.csv.gz の K13_fix / code/step_bx_fix.py
# K14 押し安値・戻り高値が生きている : step_bm3_items(_tri).K14 ← 線の行は step_bt_k14.csv.gz の k14_scene_held_fix / code/step_bt_k14.py
# K15 入る足の流れと同じ向き : step_bm3_items(_tri).K15 ← 線の行は step_bf3_table.csv.gz の K15_big / code/step_bf3_table.py
# K17 斜めの線が所有者の引き方 : step_bm3_items(_tri).K17 ← 線の行は step_bf2_table.csv.gz の K17_both / code/step_bf2_table.py
# K18 一番急か一番外の線 : step_bm3_items(_tri).K18 ← 線の行は step_be_{p}.csv.gz の K18_j1_either / code/step_be_table.py
# K20 足した条件で線が消えない : step_bm3_items(_tri).K20 ← 線の行は step_bi3_table.csv.gz の k20_no_loss_true / code/step_bi3_table.py
# K22 斜めの線を使っている : step_bm3_items(_tri).K22 ← 線の行は step_bm3_items.csv.gz の K22 / code/step_bm3_build.py
# K23 水平の線の4条件 : step_bm3_items(_tri).K23 ← 線の行は step_bc5_{p}.csv.gz の bc5_K23_any4_1_k05 / code/step_bc5_table.py
# K24 帯に戻って反転 : step_bm3_items(_tri).K24 ← 線の行は step_bb6_rows.csv.gz の k24_reject3_wick05 / code/step_bb6_table.py
# K25 狭まる型の中ではない : step_bm3_items(_tri).K25 ← 線の行は step_bm3_items.csv.gz の K25 / code/step_bm3_build.py
# K27 抜けの3つのしるし : step_bm3_items(_tri).K27 ← 線の行は step_bi_table.csv.gz の K27_strict_10 / code/step_bi_table.py
# K28 終値の実体で抜けた : step_bm3_items(_tri).K28 ← 線の行は items45_{p}.csv.gz の K28 / code/items45.py
# K29 3つの根拠がそろう : step_bm3_items(_tri).K29 ← 線の行は step_bm3_items.csv.gz の K29 / code/step_bm3_k29.py → step_bm3_build.py
# K30 根拠が2つ以上 : step_bm3_items(_tri).K30 ← 線の行は step_bm3_items.csv.gz の K30 / code/step_bm3_build.py
# K31 50〜61.8%の戻りの帯 : step_bm3_items(_tri).K31 ← 線の行は step_bi3_table.csv.gz の k31C_in_zone_fix / code/step_bi3_table.py
# K33 下の足の反転の型 : step_bm3_items(_tri).K33 ← 線の行は step_bm3_items.csv.gz の K33 / code/step_bm3_build.py
# K34 二つの山(底)の高さがそろう : step_bm3_items(_tri).K34 ← 線の行は step_bf5_table.csv.gz の K34_body05 / code/step_bf5_table.py
# K36 役割が変わった線 : step_bm3_items(_tri).K36 ← 線の行は step_bd_table.csv.gz の K36 / code/step_bd_table.py
# K38 どの型か認識した : step_bm3_items(_tri).K38 ← 線の行は step_bm3_items.csv.gz の K38 / code/step_bm3_build.py
# K39 波形を形として認識 : step_bm3_items(_tri).K39 ← 線の行は items45_{p}.csv.gz の K39 / code/items45.py
# K40 帯の中の反転の足 : step_bm3_items(_tri).K40 ← 線の行は step_bs_k40.csv.gz の K40_harami / code/step_bs_k40.py
# K41 確認の足の名前 : step_bm3_items(_tri).K41 ← 線の行は step_bm2_derived.csv.gz の K41_main / code/step_bm2_build.py
# K42 実体がATR1倍以上 : step_bm3_items(_tri).K42 ← 線の行は step_bi_table.csv.gz の k42_from_break_1atr / code/step_bi_table.py
# K43 戻って返した(2つ目の波) : step_bm3_items(_tri).K43 ← 線の行は step_bm3_items.csv.gz の K43 / code/step_bm3_build.py
# K44 指標だけで入らない : step_bm3_items(_tri).K44 ← 線の行は step_be_{p}.csv.gz の K44 / code/step_be_table.py
# K45 指標を状態に合わせて読む : step_bm3_items(_tri).K45 ← 線の行は step_bi_table.csv.gz の k45_state_verdict / code/step_bi_table.py
# K47 8項目を記録 : step_bm3_items(_tri).K47 ← 線の行は 作り直し(step_bm3_build.py の中で、ほかの項目から) / code/step_bm3_build.py
# K48 割れていない : step_bm3_items(_tri).K48 ← 線の行は 作り直し(step_bm3_build.py の中で、ほかの項目から) / code/step_bm3_build.py
# K49 5軸の数 : step_bm3_items(_tri).K49 ← 線の行は 作り直し(step_bm3_build.py の中で、ほかの項目から) / code/step_bm3_build.py
# K50 6つの問い : step_bm3_items(_tri).K50 ← 線の行は 作り直し(step_bm3_build.py の中で、ほかの項目から) / code/step_bm3_build.py
# K52 決めた値を後で動かさない : step_bm3_items(_tri).K52 ← 線の行は step_bm_derived.csv.gz の K52_s6t10 / code/step_bm_build.py
# K53 損切りは根拠が崩れる所 : step_bm3_items(_tri).K53 ← 線の行は step_bm3_items.csv.gz の K53 / code/step_bm3_build.py
# K54 損切りが固定幅だけでない : step_bm3_items(_tri).K54 ← 線の行は step_bm_derived.csv.gz の K54_s6 / code/step_bm_build.py
# K56 利確が損切りの2倍以上 : step_bm3_items(_tri).K56 ← 線の行は step_ba5_t10.csv.gz の K56_s6_t10 / code/check_step_ba4_by_designer.py
# K57 利確が目に見える目標 : step_bm3_items(_tri).K57 ← 線の行は step_bm_derived.csv.gz の K57_t10 / code/step_bm_build.py
# K59 結果の後の振り返り : step_bm3_items(_tri).K59 ← 線の行は items45_{p}.csv.gz の K59 / code/items45.py

ITEMS = [l for l in pd.read_csv(HERE / "items45.csv", comment="#", dtype=str).id]
COMPARE = ("K22_by K43_returned K43_bv entry_strategy_bv K53_second K28_bv K29_bm2 K36_bz K36_flip_only K56_spread K33_name_only pattern_name K38_name_prev "
           "stop_inside_recent stop_recent_ext K54_swing_px K06_text K17_text").split()               # step_bm3_items(_tri)。code/step_bm3_build.py
FLAGS = "risk rr t7_rr late stop_inside stop_in_push e2_status t10_src".split()                        # step_bp_main_flags(線だけ。code/check_step_bp_by_designer.py)
# 勢い: step_ca_entry(code/step_ca_build.py)。主の j5 は j5b_fix(FIX_HISTORY 188)。入った後の列(ext_*・xBCD・xD・exit_window・reentry)は持ってこない
CA = "j1 j2 j3 j4 j4r j5b_fix j5b_ca j5_fix j2_strict j6 ok_count brk_fix".split()
VOCAB = {"○", "×", "まだ", "対象外", "分からない", "付けられない", "数えた後"}
AFTER = re.compile(r"出た|出る時|伸び|勝|負け|損益|結果|exit|ext_|after_entry|reentry|xB|xC|xD|result|(?<![a-z])win(?![a-z])|loss|pnl|t_new|first_cond|held_from|event_n$|_out$", re.I)
STAMP = re.compile(r"20\d\d-\d\d-\d\d[T ]\d\d:\d\d")


def build():
    P = read("step_bp_main.csv")
    R = P.rename(columns={"side": "向き", "線": "線の種類"})[["id", "形", "向き", "入る時刻_utc", "入る値段", "損切り", "利確", "倍率", "スプレッド", "線の種類"]].copy()
    ids = list(R.id)
    ev = read("step_bn_events.csv.gz").set_index("id").loc[ids]                                          # code/step_bn_events.py
    assert (ev.event_id.values == P.event_id.values).all()
    R["event_id"] = ev.event_id.values; R["held_same_side_with_tri"] = ev.held_same_side_with_tri.values
    R["held_main"] = read("step_cf_held.csv").set_index("id").held_main.loc[ids].values                    # code/step_cf_held.py(数える表の行だけで作った)
    R["数える組"] = ["主" if v == "×" else "重ね" for v in R.held_main]     # held_same_side_with_tri は前の列(比べるだけ)
    line, tri = read("step_bm3_items.csv.gz").set_index("id"), read("step_bm3_items_tri.csv.gz").set_index("id")
    is_tri = P["形"].values == "c"
    assert set(P.id[~is_tri]) <= set(line.index) and set(P.id[is_tri]) <= set(tri.index)
    for c in ITEMS + COMPARE:
        assert c in line.columns and c in tri.columns, c
        R[c] = [(tri if t else line).at[i, c] for i, t in zip(ids, is_tri)]
    fl = read("step_bp_main_flags.csv").set_index("id")
    for c in FLAGS: R[c] = [fl.at[i, c] if i in fl.index else "" for i in ids]
    z = read("step_bz_k56.csv").set_index("id").loc[ids]                                                 # code/step_bz_check.py
    for c, k in (("spread_rr", "bz_倍率_スプレッド込み"), ("spread_K56", "bz_K56_スプレッド込み")): R[c] = z[k].values
    sg = R["向き"].map({"買い": 1, "売り": -1})
    R["利確_pips"] = (100 * sg * (R["利確"].astype(float) - R["入る値段"].astype(float))).round(1)
    R["利確100pips超"] = ["○" if v > 100 else "×" for v in R["利確_pips"]]
    R["足の穴_日"] = P.hole.values; R["足の穴"] = ["○" if v else "×" for v in P.hole]
    used12 = set(read("step_bj_used_for_check.csv").id)                                                  # code/step_bj_out.py
    R["確かめに使った12行"] = ["○" if i in used12 else "×" for i in ids]
    ca = read("step_ca_entry.csv.gz"); ca = ca[ca["主"] == "○"].set_index("id").loc[ids]
    for c in CA: R[c] = ca[c].values
    R["線からの離れ_pips"] = ca.line_dist_pips.values; R["線からの離れ_ATR"] = ca.line_dist_atr.values
    return R


def check(R):
    rows = []
    def add(check, column, group, value, n): rows.append(dict(check=check, column=column, group=group, value=value, rows=n))
    add("行数", "", "全部", "2483であること", len(R)); add("idの重なり", "id", "全部", "", int(R.id.duplicated().sum()))
    add("45項目の列の数", "", "", "45であること", sum(c in R.columns for c in ITEMS))
    for c in R.columns:
        e = R[c].astype(str) == ""
        if e.any():
            for g, q in (("線", R["形"] == "e2"), ("三角", R["形"] == "c")):
                if (e & q).any(): add("空の値", c, g, "全部空" if (e & q).sum() == q.sum() else "一部空", int((e & q).sum()))
    bad = {c: sorted(set(R[c]) - VOCAB) for c in ITEMS if set(R[c]) - VOCAB}
    add("決まった字でない答え", ";".join(f"{k}={v}" for k, v in bad.items()), "全部", "", int(sum((~R[c].isin(VOCAB)).sum() for c in ITEMS)))
    for c in ITEMS:
        for (form, kind), q in R.groupby(["形", "数える組"]):
            for v, n in q[c].value_counts().items(): add("答えの数", c, f"{'線' if form == 'e2' else '三角'}・{kind}", v, int(n))
    names = [c for c in R.columns if AFTER.search(c)]
    add("入った後の列(名前)", ";".join(names), "全部", "", len(names))
    t = pd.to_datetime(R["入る時刻_utc"]); late = {}
    for c in R.columns:
        if c == "入る時刻_utc": continue
        for i, v in enumerate(R[c].astype(str)):
            if any(pd.Timestamp(s) > t.iat[i] for s in STAMP.findall(v)): late[c] = late.get(c, 0) + 1
    add("入る時刻より後の日時が入った値(中身)", ";".join(f"{k}:{v}" for k, v in late.items()), "全部", "", sum(late.values()))
    return pd.DataFrame(rows)


def main():
    R = build(); assert len(R) == 2483 and R.id.is_unique
    head = "# 実験。観測専用 / READY通知不可 / 売買未使用。手順CD: 1行=1回の入る形。勝ち負けは入っていない。作り方 code/step_cd_final.py。元の表の sha256 は step_cd_sources.csv。\n"
    (TAB / "step_cd_trades.csv.gz").write_bytes(gzip.compress((head + R.to_csv(index=False)).encode(), mtime=0))
    C = check(R); C.to_csv(TAB / "step_cd_check.csv", index=False)
    S = [dict(file=p.name, sha256=hashlib.sha256(p.read_bytes()).hexdigest()) for p in USED + [HERE / "items45.csv"]]
    pd.DataFrame(S).to_csv(TAB / "step_cd_sources.csv", index=False)
    print("行", len(R), "列", len(R.columns), R["数える組"].value_counts().to_dict(), R["形"].value_counts().to_dict())
    print(C[C.check != "答えの数"].to_string(index=False))


if __name__ == "__main__":
    main()
