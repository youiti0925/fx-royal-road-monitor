"""手順BM3 の対応表: step_bm2_map.csv の直した行だけ差し替えて tables/step_bm3_map.csv に書く(前の表は残す)。"""
from pathlib import Path
import pandas as pd
T = Path(__file__).resolve().parents[1] / "tables"
M = pd.read_csv(T / "step_bm2_map.csv", dtype=str, keep_default_na=False).set_index("item", drop=False)
F = "step_bm3_items.csv.gz"


def put(k, basis, compare, unsure=""):
    M.loc[k, ["file", "column", "convert", "basis", "compare", "unsure"]] = [F, k, "", "FIX_HISTORY 187。" + basis, compare, unsure]


put("K22", "場面の線が斜め(rep_type 1)か三角の線なら○、他は斜めが2ATR以内", "step_bm3_items.csv.gz:K22_by;step_bm2_items.csv.gz:K22", "倍率2は AI の仮")
put("K25", "型の名前は k38_name_flat_height(高さの10%以内だけ平ら)。その2本の入る向きの線が抜けていれば○。三角の抜けと同じ組の行は K25_own", "step_bm2_items.csv.gz:K25", "10%は AI の仮")
put("K29", "step_bz の K29_fix と同じ。A=今の主の K31 で帯が1時間足ATR1つ以内、B=首(はっきりした形)か型の線、C=役割の帯が近い(FIX_HISTORY 189)", "step_bm3_items.csv.gz:K29_bm2;step_bz_check.csv.gz:K29_fix", "○が少な過ぎて勝率は当てにできない")
M.at["K36", "compare"] = "step_bm3_items.csv.gz:K36_bz;step_bm3_items.csv.gz:K36_flip_only"; M.at["K36", "basis"] = "FIX_HISTORY 189(別の計算で確かめられず半分のまま)。" + M.at["K36", "basis"]
M.at["K56", "compare"] = "step_bm3_items.csv.gz:K56_spread"; M.at["K56", "basis"] = "FIX_HISTORY 189(印の列。主の行だけ)。" + M.at["K56", "basis"]
put("K30", "B = (首の答え○かつはっきりした形) か 型の抜け○。A は K31 の C の50%到達、C は前のまま", "step_bm2_items.csv.gz:K30")
put("K33", "首の型は K38 と同じはっきりした形(一番高い/安い・頭の出)で、首を終値(実体)で抜けた時だけ○。線の型の抜け(三角の行)は今のまま", "step_bm3_items.csv.gz:K33_name_only", "「実体で抜けた」=終値が首の外")
put("K38", "首の型は前と同じ。線の型は k38_name_flat_height", "step_bm3_items.csv.gz:K38_name_prev;step_bm3_derived.csv.gz:K38_name")
for k in ("K47", "K48", "K49", "K50"): M.at[k, "basis"] = "手順BM3 で作り直し(K33・型の名前)。" + M.at[k, "basis"]; M.at[k, "compare"] = "step_bm2_items.csv.gz:" + k
put("K43", "戻り1〜2回(k43_returns_ok)かつ深さが場面の足のATRの0.3〜1.0倍(k43_depth_ok_movepre_scene)。FIX_HISTORY 190", "step_bm3_items.csv.gz:K43_returned;step_bm3_items.csv.gz:K43_bv;step_bm3_items.csv.gz:entry_strategy_bv", "深さをどこから測るかは AI の読み")
put("K53", "step_bm の K53_s6。ただし二つの山・底の首は直近の5分足の山谷の外なら○(FIX_HISTORY 190)", "step_bm3_items.csv.gz:K53_second;" + M.at["K53", "compare"])
M.at["K28", "compare"] = "step_bm3_items.csv.gz:K28_bv"; M.at["K28", "basis"] = "FIX_HISTORY 190(今のまま)。" + M.at["K28", "basis"]
for k in ("K24", "K28", "K43", "K53", "K54"): M.at[k, "open_issue"] = "手順CCで照らし中" if k == "K24" else ""
M.to_csv(T / "step_bm3_map.csv", index=False); print(len(M))
