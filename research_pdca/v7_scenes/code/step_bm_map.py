"""手順BM の対応表を書く(1回だけ)。後から差し替える時は tables/step_bm_map.csv の行の file・column を書き換えて step_bm_build.py を回し直す。"""
import csv
from pathlib import Path
T = Path(__file__).resolve().parents[1] / "tables"
I = "items45_{p}.csv.gz"; BE = "step_be_{p}.csv.gz"; D = "step_bm_derived.csv.gz"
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
 ("K13", I, "K13", "", "BI 待ち", "", "足ごとの分類が無い(D64)", ""),
 ("K14", I, "K14", "", "BI 待ち", "", "押し安値を実体で崩すまでの列が無い(D64)", ""),
 ("K15", "step_bf3_table.csv.gz", "K15_big", "", "FIX_HISTORY 149(D56)", "step_bf3_table.csv.gz:K15_shape;" + I + ":K15", "3つの絵で目と合わない(BF3_02・03・22)", ""),
 ("K17", "step_bf2_table.csv.gz", "K17_both", "", "FIX_HISTORY 145(D53)", "step_bf3_table.csv.gz:K17_spread;step_bf3_table.csv.gz:K17_spread10;" + I + ":K17", "触れが端に固まる(×が出ない)", ""),
 ("K18", BE, "K18_j1_either", "", "今の決まり(FIX_HISTORY 166)", BE + ":K18_j2_both", "朝の質問 j", "どちらか/両方"),
 ("K20", I, "K20", "", "BI 待ち", "", "消えた線の列が無い(D64)", ""),
 ("K22", I, "K22", "", "BI 待ち", "", "線の種類の列が無い(D64)", ""),
 ("K23", "step_bc5_{p}.csv.gz", "bc5_K23_any4_1_k05", "", "FIX_HISTORY 161(D41)。数は 387 を引いた版", "step_bc5_{p}.csv.gz:bc5_K23_any4_1_k10;step_bc5_{p}.csv.gz:bc5_K23_a3_1_k05;step_bc5_{p}.csv.gz:bc5_K23_v_1_k05;step_bc5_{p}.csv.gz:bc5_K23_any4_05_k05;" + I + ":K23", "どの線・どの k を答えにするか所有者も AI も決めていない", "any4 / a3 / v、k=0.5/1.0"),
 ("K24", "step_bb6_rows.csv.gz", "k24_reject3_wick05", "", "FIX_HISTORY 157(D59)・159(前の列を主に残す)", "step_bb6_rows.csv.gz:k24_reject3c_wick05;step_bb6_rows.csv.gz:k24_reject3_wick10;" + I + ":K24", "帯の幅を測る足の案が2つ。ひげ0.5倍は AI の仮", "4回目の列か6回目の列か"),
 ("K25", "step_bf3_table.csv.gz", "K25_clean", "", "FIX_HISTORY 149(D54)。BI 待ち", "step_bf2_table.csv.gz:K25_side;" + I + ":K25", "三角の先の一点は ○ のまま", ""),
 ("K27", I, "K27", "", "BI 待ち", "", "抜ける前の縮み・損切りのたまる所の列が無い", ""),
 ("K28", I, "K28", "", "FIX_HISTORY 143", "", "場面の作り方で必ず ○", ""),
 ("K29", "step_bd3_table.csv.gz", "k29_now_h4", "", "FIX_HISTORY 140(D50・D52)", "step_bd3_table.csv.gz:k29_now_h1;step_bd3_table.csv.gz:k29_now_tol_h4;" + I + ":K29", "近さの ATR1つは AI の仮。○ が 5 行", "4時間の波か1時間の波か"),
 ("K30", "step_bd3_table.csv.gz", "k30_now_h4", "count2", "FIX_HISTORY 140。2個以上=○ は items45 の形に合わせた。BI 待ち", "step_bd3_table.csv.gz:k30_now_h1;" + I + ":K30", "0〜3 の数は raw の列にある", "4時間の波か1時間の波か"),
 ("K31", "step_bd_table.csv.gz", "K31", "", "FIX_HISTORY 136(D50)。BI 待ち", "step_bd_table.csv.gz:h1_h;" + I + ":K31", "直近の一区切りの戻りは BI", "波の足"),
 ("K33", "step_bd3_table.csv.gz", "k33_now", "", "FIX_HISTORY 140(D52)", "step_bd3_table.csv.gz:k33_now_tol;" + I + ":K33", "", ""),
 ("K34", "step_bf5_table.csv.gz", "K34_body05", "", "FIX_HISTORY 153(D58。終値と実体の両方を残す)", "step_bf5_table.csv.gz:K34_close05;step_bf5_table.csv.gz:K34_body10;" + I + ":K34", "下げの後の横ばいが ○(BF5_14・17)", "body05 か close05 か"),
 ("K36", "step_bd_table.csv.gz", "K36", "k36", "FIX_HISTORY 136。○(離れた)は ○ に数えない(recompute と同じ)", I + ":K36", "割れた・広い・もみ合い・候補なしは × にまとめた(元の値は raw の列)", "○(離れた)の扱い"),
 ("K38", I, "K38", "", "BI 待ち", "", "型の一覧が無い(D64)", ""),
 ("K39", I, "K39", "", "FIX_HISTORY 166(並べたが答えは付けない)", BE + ":K39_v1_half;" + BE + ":K39_v2_last;" + BE + ":K39_v3_name", "どの線引きで答えにするか未決。型の名前は9割違う", "付けられないのままにした"),
 ("K40", D, "K40_h56", "", "手順BM(場面の足の帯+失効した戻りの帯を使わない)", D + ":K40_h5;" + D + ":K40_h6;" + BE + ":K40_h3_no_break;" + BE + ":K40_h4_no_break_near", "朝の質問 h", "h56 を主にした(AI)"),
 ("K41", BE, "K41_k1_named", "", "今の決まり(朝の質問 k は未決)", BE + ":K41_k2_same_side", "K40 の足が h56 で変わっても K41 の足は作り直していない", "k1 か k2"),
 ("K42", I, "K42", "", "BI 待ち", "", "2ATR の足の列が無い", ""),
 ("K43", I, "K43", "", "直しの列は深さと回数(答えは作り直していない)", "step_bb6_rows.csv.gz:k43_returns_ok;step_bb6_rows.csv.gz:k43_depth_ok_movepre_scene;step_bb6_rows.csv.gz:k43_depth_ok_pierce_scene;step_bb6_rows.csv.gz:k43_depth_ok_movepre_m5;step_bb6_rows.csv.gz:k43_depth_ok_pierce_m5", "深さ・回数が答えに入らず全部 ○", "深さの測り方(朝の質問 n)"),
 ("K44", BE, "K44", "", "FIX_HISTORY 166", "", "指標なしで同じ場面が出る事だけ。K49 の点は指標で変わる", ""),
 ("K45", I, "K45", "", "BI 待ち", BE + ":K45_v2_range_walk", "スクイーズの待ち・MACD の列は BI", ""),
 ("K47", "recompute", "K47", "", "手順BE の recompute", BE + ":K47", "記録の項目なので ○ だけ。ファンダは金利差だけ(K01_agree を使っていない)", "ファンダを K01_agree にするか"),
 ("K48", "recompute", "K48", "", "手順BE の recompute", BE + ":K48", "", ""),
 ("K49", "recompute", "K49", "", "手順BM の m3(場面の線を線の軸に数える)", BE + ":K49_m1;" + BE + ":K49_m2_supporting_line", "線の軸が全行 ○ になる。指標の2軸で候補に上がる", "m3 を主にした(指示)"),
 ("K50", "recompute", "K50", "", "手順BE の recompute", BE + ":K50_m1;" + BE + ":K50_m2_q1_same", "問2 は全行 ○", "問1 の m"),
 ("K52", D, "K52_s6t10", "", "損切り s6・利確 t10 が行の時刻までで決まる(FIX_HISTORY 166 の主な組)", "", "封(freeze)は s6×t10 では作っていない", "値段が両方あれば ○ とした"),
 ("K53", D, "K53_s6", "", "FIX_HISTORY 166。判定の式は step_ba_table と同じ", "step_ba_{p}.csv.gz:K53_s2;step_ba2_{p}.csv.gz:K53_s5", "78.6%・右の肩だけ・実体で切る形は BI(D66)", ""),
 ("K54", D, "K54_s6", "", "step_ba の K54(構造で置いた損切り=○)を s6 に当てた", "step_ba_{p}.csv.gz:K54_s2", "構造で置くので必ず ○か置けない", ""),
 ("K56", "step_ba5_t10.csv.gz", "K56_s6_t10", "", "FIX_HISTORY 160・166", "step_ba3_{p}.csv.gz:K56_s6_t7;step_ba4_{p}.csv.gz:K56_s6_t9;step_ba4_{p}.csv.gz:K56_s7_t9", "", ""),
 ("K57", D, "K57_t10", "", "t10 はチャートの線か 1 円(距離を伸ばして作らない)", D + ":K57_t10_major", "小さい1時間足の山谷を「主な線」と言えるか", "小さい山谷も ○ とした"),
 ("K59", I, "K59", "", "結果を見ていない", "", "数えた後に書く(M703)", ""),
]
with open(T / "step_bm_map.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow("item file column convert basis compare open_issue unsure".split()); w.writerows(M)
print(len(M))
