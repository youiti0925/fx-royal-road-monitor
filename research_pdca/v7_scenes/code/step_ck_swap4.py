"""実験。観測専用 / 売買未使用。決め 92〜97 のつなぎ直し(step_ck_join4)の表の名前。step_ck_swap の写しに、新しい表の名前を足した物。勝ち負けは読まない。
新しい表が無い間は、写しの稽古(repo の根に REHEARSAL_COPY)だけ今の表のまま通る。本番は新しい名前のままなので「まだ無い」で止まる。
表が作り直しになったら、ここの名前を替えるだけ。python3 -B code/step_ck_swap.py  今の名前と、表があるかを出す"""
from pathlib import Path

_V7 = Path(__file__).resolve().parents[1]


import importlib.util as _iu
_sp = _iu.spec_from_file_location("ck_gbname", Path(__file__).resolve().parent / "step_ck_gbname.py"); _GN = _iu.module_from_spec(_sp); _sp.loader.exec_module(_GN)

def _use(new, old):
    """稽古で新しい表がまだ無い時だけ、今の表の名前(old)を返す。"""
    return old if (_V7.parents[1] / "REHEARSAL_COPY").exists() and not (_V7 / "tables" / f"{new}.csv.gz").exists() else new

GB = _use(_GN.GB, "step_gb5_cols")   # 決め 92・93・97・98・99(読み先は step_ck_gbname)。 K09・K31・K40・K36・K29・K30・K08・ax_fib・ax_flip
FS = "step_fs13_cols"         # K25・K33・K34・K38・K39・逆の型
FR = _GN.FR          # K24・K28・K41
K43T = _GN.K43T        # K43(決め 87)。比べる列 K43_1回目の戻り・K43_前の戻りの後から と深さもこの表から
K38S = "step_sd_strict"       # K38_strict(型の触れの幅 ±0.25 の答え。比べる列。○ の数に入れない)
TR3 = "step_tr3_cols"         # K20・K23・K57
TR4 = "step_tr4_k06k01"       # K06・K01
K14T = "step_fa4_k14"         # K14(決め 68)。列は step_fa2_cols と同じで、K14 を読む所だけ替える
K45T = "step_it4_k45"         # K45(決め 68)。列は step_it3_cols と同じ+K45 の内訳。K18・K44・平均線・問4 もこの表から
WK = _GN.WK          # K24・K41・逆向きの足・比べる列 K42_戻りの後(決め 69)。K28・戻りの始まりは FR のまま(K43 は K43T)
K23T = "step_sl_k23b" if (_V7 / "tables/step_sl_k23b.csv.gz").exists() else "step_sl_k23"   # K36 が替わった時の作り直し(step_k23_gb6)があればそれ。 K23(決め 91)。TR3 の後に当てる。K23_前 は step_tr5_k23 の K23
LA = "step_la_k31a"           # 記録の列 K32_A50・K32_A38
K57T = _use("step_bi57_cols", None)   # K57(決め 92)。TR3 の後に当てる。列は step_tr3_cols の K57* と同じ
K27T = _use("step_bi27_cols", None)   # K27(決め 92・94)。fr5 の後に当てる。表の形は step_fr5_brk の K27* と同じと仮定(違えば止まる)
K25T = _use("step_bi25_cols", None)   # K25(決め 92・96)。FS の後に当てる。表の形は step_fs13_cols の K25* と同じと仮定(違えば止まる)
K39T = _use("step_bi39_cols", None)   # K39(決め 100)。FS の後に当てる
PENDING = tuple(x for x in (K14T, K45T, WK, K23T, K38S, K57T, K27T, K25T, K39T) if x)    # 無い間は本番のつなぎが止まる。写しの稽古だけは repo の根に REHEARSAL_COPY という印を置けば今の表で通る
WORDS = _use("step_wd_words_v10", "step_wd_words_v9")   # 理由の言葉の表(step_ck_plainwhy が読む)。作り直したら名前をここで替える
# 決め 72〜77 で名前が替わったら、上の GB・FS・WK・K23T の字を替えるだけ。PRIOR = 印が前の版を読んでいる表を通してよいかを、使った列の中身を数えて見る相手
K31D = _GN.K31D   # K31 の内訳の列(読み先は step_ck_gbname)
PRIOR = {"step_gb5_cols": "step_gb4_cols", "step_gb6_cols": "step_gb4_cols", "step_gb7_cols": "step_gb4_cols", "step_fs13_cols": "step_fs12_cols", "step_wk2_cols": "step_wk1_cols", "step_wk2g7_cols": "step_wk1_cols"}
ALSO = {"step_fr7g7_cols": ("step_fr7_cols",), "step_gb6_cols": ("step_gb5_cols",), "step_gb7_cols": ("step_gb6_cols", "step_gb5_cols")}   # 印が PRIOR でなくこちらの版を読んでいる表(step_fr7_cols は gb5)。使った列が同じかは同じ数え方で見る
EXTRA = "step_ck_extra4" if GB in ("step_gb6_cols", "step_gb7_cols") else "step_ck_extra"   # K40_先からの距離・K24 の離れた幅(GB と FR から作る: python3 -B code/step_ck_extra.py)
# TR3 の _前 の列と照らす、前の段の表と列
TR3_BEFORE = {"K23": ("step_tr_k23k22", "K23_新"), "K57": ("step_tr_k57", "K57"), "K20": ("step_fr6_cols", "K20")}
K23_BEFORE = {"K23": ("step_tr6_k23" if K23T == "step_sl_k23b" else "step_tr5_k23", "K23")}     # step_sl_k23 の K23_前 と照らす表と列
WK_BEFORE = {"K24": (FR, "K24"), "K41": (FR, "K41")}   # step_wk1_cols の _前 と照らす表と列(表が来たら列の名前を確かめる)
K43_BEFORE = {"K43": (FR, "K43")}     # step_fr8_cols の K43_1回目の戻り と照らす表と列
NEW = (GB, FS, FR, TR3, TR4, EXTRA, K14T, K45T, WK, K23T, K43T, K38S, LA) + tuple(x for x in (K57T, K27T, K25T, K39T) if x)        # つなぐ前に、AI 本人が照らした指紋(docs/research/VERIFIED_TABLES.csv)が要る表
PREV = "step_ck_items2"    # --check が比べる「前につないだ表」(tables/。--prev 道 で替えられる)
FIXED = ("K56", "K49_line2", "K49_line2_前", "問1")    # 6 表の外で、元や決まりを直した列。--check の違いの分け方では別に数える
NEED_MARKS = {GB: (FR, FS), FR: (GB,), EXTRA: (GB, FR), K14T: ("step_fa2_cols",), K45T: ("step_it3_cols", K14T), K23T: (GB,), K43T: (FR,)}      # 1 行目の「使った列の印」に必ず入る元の表


if __name__ == "__main__":
    tab = Path(__file__).resolve().parents[1] / "tables"
    for n in NEW: print(n, "ある" if (tab / f"{n}.csv.gz").exists() else "まだ無い")
