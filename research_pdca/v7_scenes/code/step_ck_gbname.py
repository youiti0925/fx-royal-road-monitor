"""実験。観測専用。戻りの帯の表(K31・K09・K40・K29・K30・K36・K08)の読み先を 1 か所に。新しい版が tables/ に出来れば名前が自動で替わる。
つなぐ側(step_ck_swap4)・別の書き方(step_bb_join3)・K23 の作り直し(step_k23_gb6)がここを読む。"""
from pathlib import Path

TAB = Path(__file__).resolve().parents[1] / "tables"


def pick(*names):
    return next((n for n in names if (TAB / f"{n}.csv.gz").exists()), None)


GB = pick("step_gb7_cols", "step_gb6_cols") or "step_gb6_cols"          # 決め 92・93・97(gb6)+ 決め 98・99(gb7)
K31D = pick("step_gb7_k31d", "step_gb6_k31d", "step_gb_k31")            # K31 の内訳の列(端・始点・帯・深さ)

# 決め 98 で K40 が替わった後の鎖(code/step_k40chain_g7.py)。3 つとも揃った時だけ新しい名前
_NEW = all(pick(n) for n in ("step_fr7g7_cols", "step_fr8g7_cols", "step_wk2g7_cols"))
FR = "step_fr7g7_cols" if _NEW else "step_fr7_cols"          # K24・K28・K41
K43T = "step_fr8g7_cols" if _NEW else "step_fr8_cols"        # K43
WK = "step_wk2g7_cols" if _NEW else "step_wk2_cols"          # K24・K41・逆向きの足
