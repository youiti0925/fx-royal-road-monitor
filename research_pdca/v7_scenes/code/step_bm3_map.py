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
put("K29", "K33 の首が前の根拠で、はっきりした形でなく型の線の抜けも無ければ×", "step_bm2_items.csv.gz:K29", "手順BZ の照らし待ち")
put("K30", "B = (首の答え○かつはっきりした形) か 型の抜け○。A は K31 の C の50%到達、C は前のまま", "step_bm2_items.csv.gz:K30")
put("K33", "首の型は K38 と同じはっきりした形(一番高い/安い・頭の出)で、首を終値(実体)で抜けた時だけ○。線の型の抜け(三角の行)は今のまま", "step_bm3_items.csv.gz:K33_name_only", "「実体で抜けた」=終値が首の外")
put("K38", "首の型は前と同じ。線の型は k38_name_flat_height", "step_bm3_items.csv.gz:K38_name_prev;step_bm3_derived.csv.gz:K38_name")
for k in ("K47", "K48", "K49", "K50"): M.at[k, "basis"] = "手順BM3 で作り直し(K33・型の名前)。" + M.at[k, "basis"]; M.at[k, "compare"] = "step_bm2_items.csv.gz:" + k
M.to_csv(T / "step_bm3_map.csv", index=False); print(len(M))
