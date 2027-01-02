"""実験。観測専用 / 売買未使用。つなぎ(step_ck_join3)と step_ck_extra が読む「後から作り直した表」の名前は、このファイル 1 か所だけで決める。勝ち負けは読まない。
表が作り直しになったら、ここの名前を替えるだけ。python3 -B code/step_ck_swap.py  今の名前と、表があるかを出す"""
from pathlib import Path

GB = "step_gb4_cols"          # K09・K31・K40・K36・K29・K30・ax_fib・ax_flip
FS = "step_fs12_cols"         # K25・K33・K34・K38・K39・逆の型
FR = "step_fr7_cols"          # K24・K28・K41・K43
TR3 = "step_tr3_cols"         # K20・K23・K57
TR4 = "step_tr4_k06k01"       # K06・K01
EXTRA = "step_ck_extra"       # K40_先からの距離・K24 の離れた幅(GB と FR から作る: python3 -B code/step_ck_extra.py)
# TR3 の _前 の列と照らす、前の段の表と列
TR3_BEFORE = {"K23": ("step_tr_k23k22", "K23_新"), "K57": ("step_tr_k57", "K57"), "K20": ("step_fr6_cols", "K20")}
NEW = (GB, FS, FR, TR3, TR4, EXTRA)        # つなぐ前に、AI 本人が照らした指紋(docs/research/VERIFIED_TABLES.csv)が要る表
PREV = "step_ck_items2"    # --check が比べる「前につないだ表」(tables/。--prev 道 で替えられる)
NEED_MARKS = {GB: (FR, FS), FR: (GB,), EXTRA: (GB, FR)}      # 1 行目の「使った列の印」に必ず入る元の表


if __name__ == "__main__":
    tab = Path(__file__).resolve().parents[1] / "tables"
    for n in NEW: print(n, "ある" if (tab / f"{n}.csv.gz").exists() else "まだ無い")
