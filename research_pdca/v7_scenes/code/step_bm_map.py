"""手順BM の対応表を書く(1回だけ)。後から差し替える時は tables/step_bm_map.csv の行の file・column を書き換えて step_bm_build.py を回し直す。"""
import csv
from pathlib import Path
T = Path(__file__).resolve().parents[1] / "tables"
I = "items45_{p}.csv.gz"; BE = "step_be_{p}.csv.gz"; D = "step_bm_derived.csv.gz"; BI = "step_bi_table.csv.gz"
# 項目, 主ファイル, 列, 直し方(空=そのまま), 根拠, 比べる列(ファイル:列 を ; で並べる), まだ直っていない所, 迷う
M = [
 ("K01", "step_bh_table.csv.gz", "K01_agree", "", "FIX_HISTORY 154(D63)", I + ":K01", "中立は分からないに数える(AIの仮)", ""),
 ("K02", "step_bg2_table.csv.gz", "K02_2y", "", "FIX_HISTORY 163・コーディネーターの指定", I + ":K02;" + BE + ":K02_a_calendar", "金融庁のページが無い日・地区連銀などは未収集(列 K05_page_missing_24h は下の表に別に持つ)", ""),
 ("K03", I, "K03", "", "直しの列なし(FIX_HISTORY 150 で残り)", "", "ISM・小売を強い指標に入れるか(朝の質問 l)", ""),
 ("K05", "step_bg2_table.csv.gz", "K05_2y", "", "FIX_HISTORY 163・コーディネーターの指定", "step_bg2_table.csv.gz:K05_announced;step_bg2_table.csv.gz:K05_2y_yuryo;step_bg3_page_missing.csv:K05_page_missing_24h;" + I + ":K05", "介入を言った日の買い9行は K05_2y が ○ のまま(K05_announced が ×)", "K05_announced を主にするか"),
 ("K06", "step_bf2_table.csv.gz", "K06_now", "", "FIX_HISTORY 145(D55)", "step_bh_table.csv.gz:k06_crash_mark;step_bh_table.csv.gz:k06_big3d_x2;" + I + ":K06", "急落の ATR 3倍は AI の仮。数日の大下げは別の列", ""),
 ("K07", I, "K07", "", "req45(全部 yes)", "", "記録の項目なので ○ だけ", ""),
 ("K08", "step_bh_table.csv.gz", "K08_strict_fs", "", "FIX_HISTORY 154(D62)", "step_bh_table.csv.gz:K08_strict_flow;step_bh_table.csv.gz:K08_w_fs;step_bh_table.csv.gz:K08_w_flow;" + I + ":K08", "日足がレンジなら4時間足に従う(M162・M164)と strict の関係", "strict_fs と strict_flow のどちらか"),
 ("K09", "recompute", "K09", "", "手順BE の g1(今の決まり)を新しい K31 で計算し直し", BE + ":K09_g1;" + BE + ":K09_g2", "戻りの先が割れた時(朝の質問 g)", "g1 か g2"),
 ("K10", "step_ba2_{p}.csv.gz", "K10s_tf", "", "FIX_HISTORY 146(ATR の足は資料に無い。4列とも残す)", "step_ba2_{p}.csv.gz:K10s_h1;step_ba2_{p}.csv.gz:K10s_h4;step_ba2_{p}.csv.gz:K10s_d;step_ba_{p}.csv.gz:K10_tf", "ATR の足が未決", "場面の足・1時間・4時間・日足のどれか"),
 ('K13', 'step_bi_table.csv.gz', 'k13_w|k13_d|k13_h4|k13_h1|k13_m15|k13_m5', 'k13', '手順BI。6つの足が全部 上げ/下げ/レンジ なら ○、決まらないがあれば分からない', 'items45_{p}.csv.gz:K13', '記録の項目。× は出ない', 'この○の決め方は BM(AI)'),
 ('K14', 'step_bi_table.csv.gz', 'k14_scene_held', '', '手順BI。場面の足の押し安値・戻り高値を実体で崩していないか。直し中(BI の係が step_bi3)', 'step_bi_table.csv.gz:k14_m5_held;step_bi_table.csv.gz:k14_h4_held;step_bi_table.csv.gz:k14_d_held;items45_{p}.csv.gz:K14', '直し中(step_bi3)', 'どの足の崩れを答えにするか(場面の足にした)'),
 ("K15", "step_bf3_table.csv.gz", "K15_big", "", "FIX_HISTORY 149(D56)", "step_bf3_table.csv.gz:K15_shape;" + I + ":K15", "3つの絵で目と合わない(BF3_02・03・22)", ""),
 ("K17", "step_bf2_table.csv.gz", "K17_both", "", "FIX_HISTORY 145(D53)", "step_bf3_table.csv.gz:K17_spread;step_bf3_table.csv.gz:K17_spread10;" + I + ":K17", "触れが端に固まる(×が出ない)", ""),
 ("K18", BE, "K18_j1_either", "", "今の決まり(FIX_HISTORY 166)", BE + ":K18_j2_both", "朝の質問 j", "どちらか/両方"),
 ('K20', 'step_bi_table.csv.gz', 'k20_no_loss', '', '手順BI。直し中(BI の係が step_bi3)', 'step_bi_table.csv.gz:k20_left;step_bi_table.csv.gz:k20_keep_line;items45_{p}.csv.gz:K20', '直し中(step_bi3)。× が多い(足した条件で線が消える)', ''),
 ('K22', 'step_bi2_table.csv.gz', 'k22_slant_near_2|k22_horizontal_near_2|k22_neck_near_2', 'all', '手順BI2(確認済み)。斜め・水平・首が全部 5分足ATR×2 以内なら ○。FIX_HISTORY 173(BI_11)', 'step_bi2_table.csv.gz:k22_slant_near_1;step_bi2_table.csv.gz:k22_slant_near_4;step_bi2_table.csv.gz:k22_horizontal_near_1;step_bi2_table.csv.gz:k22_horizontal_near_4;step_bi2_table.csv.gz:k22_neck_near_1;step_bi2_table.csv.gz:k22_neck_near_4;step_bi_table.csv.gz:k22_found_n;step_bi_table.csv.gz:k22_support;step_bi_table.csv.gz:k22_resistance;items45_{p}.csv.gz:K22', '支え・抵抗の近さの列は無いので主の答えに入れていない。水平の近さはほぼ必ず ○', '倍率2(AI の仮)と「3種類そろえば ○」(AI)'),
 ("K23", "step_bc5_{p}.csv.gz", "bc5_K23_any4_1_k05", "", "FIX_HISTORY 161(D41)。数は 387 を引いた版", "step_bc5_{p}.csv.gz:bc5_K23_any4_1_k10;step_bc5_{p}.csv.gz:bc5_K23_a3_1_k05;step_bc5_{p}.csv.gz:bc5_K23_v_1_k05;step_bc5_{p}.csv.gz:bc5_K23_any4_05_k05;" + I + ":K23", "どの線・どの k を答えにするか所有者も AI も決めていない", "any4 / a3 / v、k=0.5/1.0"),
 ("K24", "step_bb6_rows.csv.gz", "k24_reject3_wick05", "", "FIX_HISTORY 157(D59)・159(前の列を主に残す)", "step_bb6_rows.csv.gz:k24_reject3c_wick05;step_bb6_rows.csv.gz:k24_reject3_wick10;" + I + ":K24", "帯の幅を測る足の案が2つ。ひげ0.5倍は AI の仮", "4回目の列か6回目の列か"),
 ('K25', 'step_bi_table.csv.gz', 'k25a_dir', '', '手順BI。名前は手順BI2の k38_name_slope。三角の行は直し中(BN の係が step_bn3_own)', 'step_bi_table.csv.gz:k25b_outside;step_bi_table.csv.gz:k25a_pattern;step_bi_table.csv.gz:k25a_state;step_bi2_table.csv.gz:k38_name_slope;step_bf3_table.csv.gz:K25_clean;items45_{p}.csv.gz:K25', '三角の行は直し中(step_bn3_own)。k25a_dir は前の名前の型の2本で見ている', '名前の付く型(a)か名前に関係ない2本(b)か'),
 ('K27', 'step_bi_table.csv.gz', 'K27_strict_10', '', '手順BI。コーディネーターの指定。元の比と実体の比(BI2)を並べる', 'step_bi_table.csv.gz:k27_squeeze_ratio_10;step_bi_table.csv.gz:k27_squeeze_10;step_bi_table.csv.gz:K27_strict_20;step_bi_table.csv.gz:K27_orig;step_bi2_table.csv.gz:k27_squeeze_body_10_ratio;step_bi2_table.csv.gz:k27_squeeze_body_10;items45_{p}.csv.gz:K27', '急落が前の箱に入ると ○(BI2 の比でも直らない)', '元の比か実体の比か(主の答えは元の比のまま)'),
 ("K28", I, "K28", "", "FIX_HISTORY 143", "", "場面の作り方で必ず ○", ""),
 ("K29", "step_bd3_table.csv.gz", "k29_now_h4", "", "FIX_HISTORY 140(D50・D52)", "step_bd3_table.csv.gz:k29_now_h1;step_bd3_table.csv.gz:k29_now_tol_h4;" + I + ":K29", "近さの ATR1つは AI の仮。○ が 5 行", "4時間の波か1時間の波か"),
 ('K30', 'step_bi_table.csv.gz', 'k30B_n', 'count2', '手順BI(流れ全部B=M162)。2個以上=○', 'step_bi_table.csv.gz:k30A_n;step_bi_table.csv.gz:k30B_small_lot;step_bi_table.csv.gz:k30B_main;step_bd3_table.csv.gz:k30_now_h4;items45_{p}.csv.gz:K30', 'K31 が直し中なので一緒に変わる', 'BかAか、BD の近さの版か'),
 ('K31', 'step_bi2_table.csv.gz', 'k31C_in_zone', '', '手順BI2(確認済み)。流れの途中の先の値段を直した C。FIX_HISTORY 173(BI_09)', 'step_bi_table.csv.gz:k31B_in_zone;step_bi_table.csv.gz:k31B_reach50;step_bi_table.csv.gz:k31A_in_zone;step_bi_table.csv.gz:k31A_reach50;step_bi2_table.csv.gz:k31C_reach50;step_bi2_table.csv.gz:k31C_state;step_bi2_table.csv.gz:k31B_over;step_bd_table.csv.gz:K31;items45_{p}.csv.gz:K31', 'K30 はまだ B の流れで数えている。対象外は recompute には × で渡す', '帯の中か届いたか、C か A か'),
 ('K33', 'step_bd3_table.csv.gz', 'k33_now', '', 'FIX_HISTORY 140(D52)。三角の行は直し中(BN の係が step_bn3_own)', 'step_bd3_table.csv.gz:k33_now_tol;items45_{p}.csv.gz:K33', '三角の行は直し中(step_bn3_own)', ''),
 ("K34", "step_bf5_table.csv.gz", "K34_body05", "", "FIX_HISTORY 153(D58。終値と実体の両方を残す)", "step_bf5_table.csv.gz:K34_close05;step_bf5_table.csv.gz:K34_body10;" + I + ":K34", "下げの後の横ばいが ○(BF5_14・17)", "body05 か close05 か"),
 ("K36", "step_bd_table.csv.gz", "K36", "k36", "FIX_HISTORY 136。○(離れた)は ○ に数えない(recompute と同じ)", I + ":K36", "割れた・広い・もみ合い・候補なしは × にまとめた(元の値は raw の列)", "○(離れた)の扱い"),
 ('K38', 'step_bm_derived.csv.gz', 'K38_name_main', 'k38', '手順BI の名前。三角・ウェッジは BI2 の k38_name_slope に差し替え', 'step_bi_table.csv.gz:k38_name;step_bi_table.csv.gz:k38_with_flow_h4;step_bi_table.csv.gz:k38_with_flow_h1;step_bi_table.csv.gz:k38_pattern_dir;step_bi2_table.csv.gz:k38_name_slope;step_bi2_table.csv.gz:k38_lines;step_bi2_table.csv.gz:k38_slope_differs;items45_{p}.csv.gz:K38', '三角の行は step_bn_items2 の名前(表は別)', '山の型と三角の両方がある行は山の型(AI)'),
 ("K39", I, "K39", "", "FIX_HISTORY 166(並べたが答えは付けない)", BE + ":K39_v1_half;" + BE + ":K39_v2_last;" + BE + ":K39_v3_name", "どの線引きで答えにするか未決。型の名前は9割違う", "付けられないのままにした"),
 ('K40', 'step_bi_table.csv.gz', 'k40_up_b', '', '手順BI(上の足だけの帯)。コーディネーターの指定', 'step_bi_table.csv.gz:k40_up_a;step_bm_derived.csv.gz:K40_h56;step_bm_derived.csv.gz:K40_h5;step_bm_derived.csv.gz:K40_h6;step_be_{p}.csv.gz:K40_h3_no_break;step_be_{p}.csv.gz:K40_h4_no_break_near', '帯は上の足だけ。場面の線の帯の版は比べる列', ''),
 ("K41", BE, "K41_k1_named", "", "今の決まり(朝の質問 k は未決)", BE + ":K41_k2_same_side", "K40 の足が h56 で変わっても K41 の足は作り直していない", "k1 か k2"),
 ('K42', 'step_bi_table.csv.gz', 'k42_from_break_1atr', '', '手順BI', 'step_bi_table.csv.gz:k42_after_break_1atr;step_bi_table.csv.gz:k42_from_break_2atr;step_bi_table.csv.gz:k42_max_body_atr;items45_{p}.csv.gz:K42', '', '抜けた足を含むか'),
 ("K43", I, "K43", "", "直しの列は深さと回数(答えは作り直していない)", "step_bb6_rows.csv.gz:k43_returns_ok;step_bb6_rows.csv.gz:k43_depth_ok_movepre_scene;step_bb6_rows.csv.gz:k43_depth_ok_pierce_scene;step_bb6_rows.csv.gz:k43_depth_ok_movepre_m5;step_bb6_rows.csv.gz:k43_depth_ok_pierce_m5", "深さ・回数が答えに入らず全部 ○", "深さの測り方(朝の質問 n)"),
 ("K44", BE, "K44", "", "FIX_HISTORY 166", "", "指標なしで同じ場面が出る事だけ。K49 の点は指標で変わる", ""),
 ('K45', 'step_bi_table.csv.gz', 'k45_state_verdict', 'k45', '手順BI。待ち→まだ、決まらない→分からない', 'step_bi_table.csv.gz:k45_wait;step_bi_table.csv.gz:k45_macd_zero;step_bi_table.csv.gz:k45_macd_cross;step_bi_table.csv.gz:k45_macd_hist;step_be_{p}.csv.gz:K45_v2_range_walk;items45_{p}.csv.gz:K45', 'K47 の指標の軸は前の K45(事実の表)のまま', ''),
 ("K47", "recompute", "K47", "", "手順BE の recompute", BE + ":K47", "記録の項目なので ○ だけ。ファンダは金利差だけ(K01_agree を使っていない)", "ファンダを K01_agree にするか"),
 ("K48", "recompute", "K48", "", "手順BE の recompute", BE + ":K48", "", ""),
 ("K49", "recompute", "K49", "", "手順BM の m3(場面の線を線の軸に数える)", BE + ":K49_m1;" + BE + ":K49_m2_supporting_line", "線の軸が全行 ○ になる。指標の2軸で候補に上がる", "m3 を主にした(指示)"),
 ("K50", "recompute", "K50", "", "手順BE の recompute", BE + ":K50_m1;" + BE + ":K50_m2_q1_same", "問2 は全行 ○", "問1 の m"),
 ("K52", D, "K52_s6t10", "", "損切り s6・利確 t10 が行の時刻までで決まる(FIX_HISTORY 166 の主な組)", "", "封(freeze)は s6×t10 では作っていない", "値段が両方あれば ○ とした"),
 ("K53", D, "K53_s6", "", "FIX_HISTORY 166。判定の式は step_ba_table と同じ", "step_ba_{p}.csv.gz:K53_s2;step_ba2_{p}.csv.gz:K53_s5;step_bi_table.csv.gz:s786_pips;step_bi_table.csv.gz:s786A_pips;step_bi_table.csv.gz:s786S_pips;step_bi_table.csv.gz:sshoulder_pips;step_bi_table.csv.gz:cline_pips;step_bi_table.csv.gz:cline03_pips", "78.6%・右の肩・実体で切る形は BI の数字の列を並べただけ(○×なし)", ""),
 ("K54", D, "K54_s6", "", "step_ba の K54(構造で置いた損切り=○)を s6 に当てた", "step_ba_{p}.csv.gz:K54_s2", "構造で置くので必ず ○か置けない", ""),
 ("K56", "step_ba5_t10.csv.gz", "K56_s6_t10", "", "FIX_HISTORY 160・166", "step_ba3_{p}.csv.gz:K56_s6_t7;step_ba4_{p}.csv.gz:K56_s6_t9;step_ba4_{p}.csv.gz:K56_s7_t9", "", ""),
 ("K57", D, "K57_t10", "", "t10 はチャートの線か 1 円(距離を伸ばして作らない)", D + ":K57_t10_major", "小さい1時間足の山谷を「主な線」と言えるか", "小さい山谷も ○ とした"),
 ("K59", I, "K59", "", "結果を見ていない", "", "数えた後に書く(M703)", ""),
]
with open(T / "step_bm_map.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow("item file column convert basis compare open_issue unsure".split()); w.writerows(M)
print(len(M))
