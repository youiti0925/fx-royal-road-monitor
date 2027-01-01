"""手順BM2 の対応表を作る: step_bm_map.csv を読み、直した行だけ差し替えて tables/step_bm2_map.csv に書く(前の表は残す)。"""
from pathlib import Path
import pandas as pd
T = Path(__file__).resolve().parents[1] / "tables"
M = pd.read_csv(T / "step_bm_map.csv", dtype=str, keep_default_na=False).set_index("item", drop=False)
D, D2, I = "step_bm_derived.csv.gz", "step_bm2_derived.csv.gz", "items45_{p}.csv.gz"
BI, B2, B3 = "step_bi_table.csv.gz", "step_bi2_table.csv.gz", "step_bi3_table.csv.gz"
C = lambda f, *a: ";".join(f"{f}:{c}" for c in a)


def put(item, file, column, convert, basis, compare, issue="", unsure=""):
    M.loc[item] = [item, file, column, convert, basis, compare, issue, unsure]


put("K06", "step_bs_k06.csv.gz", "K06_fix_after_rise_only", "", "FIX_HISTORY 180・184。上げた後の急落 11 行を×", C("step_bs_k06.csv.gz", "K06_fix") + ";step_bf2_table.csv.gz:K06_now", "急落の ATR 3倍は AI の仮")
put("K14", "step_bt_k14.csv.gz", "k14_scene_held_fix", "", "FIX_HISTORY 181・184", C("step_bt_k14.csv.gz", "k14_m5_held_fix", "k14_h4_held_fix", "k14_d_held_fix", "k14_item_held_fix") + ";" + C(BI, "k14_scene_held"), "", "どの足の崩れを答えにするか(場面の足)")
put("K20", B3, "k20_no_loss_true", "", "FIX_HISTORY 179・184。本当に消えた線", C(B3, "k20_lost_true", "k20_broken_not_lost") + ";" + C(BI, "k20_no_loss"), "× が多い(条件で線が消える)")
put("K22", B2, "k22_slant_near_2", "", "FIX_HISTORY 184(CORE K22 は斜めの線を水平と同じに使う項目)", D2 + ":K22_all3;" + C(B2, "k22_slant_near_1", "k22_slant_near_4", "k22_horizontal_near_2", "k22_neck_near_2"), "", "倍率2は AI の仮")
put("K25", D2, "K25_main", "", "FIX_HISTORY 177・184。三角の抜けと同じ組の行だけ K25_own、他は k25a_dir", C(BI, "k25a_dir", "k25b_outside") + ";" + D2 + ":K25_src", "三角以外の行は前の決め", "名前の付く型か2本か")
put("K30", D2, "k30C_n", "count2", "FIX_HISTORY 184。A を K31 の C の流れ(50%に届いた)にして数え直し。B・C の軸は前のまま", C(BI, "k30B_n", "k30A_n") + ";" + D2 + ":k30C_inzone_n;" + I + ":K30", "", "A は「届いた」(前の数え方)。帯の中で数えた版は比べる列")
put("K31", B3, "k31C_in_zone_fix", "", "FIX_HISTORY 176・179・184", C(B3, "k31C_reach50_fix", "k31B_in_zone_fix", "k31_fix") + ";" + C(B2, "k31C_in_zone") + ";" + I + ":K31", "対象外は recompute には × で渡す", "帯の中か届いたか")
put("K33", D2, "K33_main", "", "FIX_HISTORY 177・184。三角の抜けと同じ組の行だけ K33_own、他は k33_now", "step_bd3_table.csv.gz:k33_now;" + D2 + ":K33_src", "三角以外の行は前の決め")
put("K38", D2, "K38_main", "", "FIX_HISTORY 183・184。首の型は neck_is_extreme=○ かつ neck_head_out が×でない時だけ○。線の型は今のまま", D2 + ":K38_name_only;" + D2 + ":K38_with_line;" + C("step_bu_neck.csv.gz", "neck_is_extreme", "neck_head_out"), "首の型の「はっきりした形」は新しい絵でまだ確かめていない(183)", "首の型が×でも線の型もある行(K38_with_line は○)")
put("K40", "step_bs_k40.csv.gz", "K40_harami", "", "FIX_HISTORY 180・184。はらみ足も数える(所有者の手順6)", C(BI, "k40_up_b") + ";" + D + ":K40_h56;" + D2 + ":K40_candle_name;" + D2 + ":K40_zone_kind", "この列の違い0は設計者がまだ別に確かめていない(180)")
put("K41", D2, "K41_main", "", "FIX_HISTORY 184。K40 が○の行は K40 の足の名前、×の行は今の5分足(前の決まり)", D2 + ":K41_source;" + D2 + ":K41_name;step_be_{p}.csv.gz:K41_k1_named", "", "")
for k, t in (("K47", "ファンダ=K01_agree、指標=直した K45(k45_state_verdict)"), ("K48", ""), ("K49", ""), ("K50", "")):
    M.at[k, "basis"] = "手順BM2 で作り直し(K31・K33・K40 の新しい答え)。" + t; M.at[k, "compare"] = "step_bm_items.csv.gz:" + k
    M.at[k, "open_issue"] = "記録の項目なので ○ だけ" if k == "K47" else M.at[k, "open_issue"]
M.at["K47", "unsure"] = ""
put("K13", "step_bx_fix.csv.gz", "K13_fix", "", "FIX_HISTORY 185。崩れも分類の1つ", C(BI, "k13_w", "k13_d", "k13_h4", "k13_h1", "k13_m15", "k13_m5"), "記録の項目で全部○。見分けに使うのは足ごとの向きの列", "")
M.at["K47", "basis"] += "。リスク位置=K53 ○かつ利確2倍以上(FIX_HISTORY 185。step_bp_main にある行は e2 の値段)"
M.at["K48", "basis"] += "。ファンダ=K01_agree(FIX_HISTORY 185)"
M.at["K49", "compare"] += ";step_bx_fix.csv.gz:K49_line2"
put("K09", "step_by_k09.csv.gz", "K09_fix_wide", "", "FIX_HISTORY(手順BY)。届いた=戻りの先から場面の時刻までの5分足が線をまたぐか近い。届いた線は K47 の支え・抵抗にも渡す", C("step_by_k09.csv.gz", "K09_now", "K09_fix", "K09_fix24") + ";step_bm_items.csv.gz:K09", "", "戻りの先の後に初めて線を通り抜けた形も届いたに入る(資料では決まらない)")
for k in ("K24", "K28", "K43", "K53", "K54"): M.at[k, "open_issue"] = "照らし中(手順BV)。" + M.at[k, "open_issue"]
M.to_csv(T / "step_bm2_map.csv", index=False); print(len(M))
