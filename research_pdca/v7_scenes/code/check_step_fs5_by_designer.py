"""AI 本人の別計算。step_fs5_cols の K33(形が先)・K34・軸_型の近さ。勝ち負けは読まない。
K33: 変わった行は全部「形がはっきりしない」で、K38 が ○(形がはっきり)の行は変わっていない。K34: 変わった行を全部出す。軸: 型の値段と入る値段の差を、入る時に終わっている 1 時間足の ATR で割る。"""
import importlib.util, re, sys, collections
from pathlib import Path
import numpy as np, pandas as pd
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]; T = H / "tables"
sp = importlib.util.spec_from_file_location("ba", H / "code/step_ba_table.py"); A = importlib.util.module_from_spec(sp); sp.loader.exec_module(A)
d = (A.A if hasattr(A, "A") else A).load()[2]
rd = lambda f: pd.read_csv(T / f, comment="#", dtype=str, keep_default_na=False).set_index("id")
R, F, M = rd(sys.argv[1] if len(sys.argv) > 1 else "step_fs5_cols.csv.gz"), rd("step_fs4_cols.csv.gz"), rd("step_dw7_main.csv.gz")
assert list(R.index) == list(M.index) and set(F.index) == set(R.index); F = F.reindex(R.index)
ch = R.index[R.K33_main != F.K33_main]; print("K33 変わった", len(ch), "うち理由に『はっきりしない/崩れ/逆』が無い", [i for i in ch if not re.search("はっきりしない|逆の型|崩れ", R.at[i, "K33_理由"])][:9])
un = R.index[R.K33_理由.str.contains("はっきりしない")]; print("はっきりしない行", len(un), R.K33_main[un].value_counts().to_dict(), "K38", R.K38_main[un].value_counts().to_dict())
q = R.index[(R.K33_main != "×") & (R.K38_main == "×")]; print("K33 が ○/まだ なのに K38×", len(q), collections.Counter(re.sub(r"[\d.:-]+", "#", R.at[i, "K38_理由"])[:40] for i in q).most_common(6)); [print("  例", i, R.at[i, "K33_main"], "|", R.at[i, "K33_理由"][-170:], "|", R.at[i, "K38_理由"][-200:]) for i in q[:9]]
for i in R.index[R.K34_main != F.K34_main]: print("K34", i, M.at[i, "形"], M.at[i, "組_合わせ"], F.at[i, "K34_main"], "→", R.at[i, "K34_main"], R.at[i, "K34_理由"][:170])
e1 = np.asarray(d.end["H1"], "datetime64[ns]"); a1 = np.asarray(d.X["atr"]["H1"], float); bad = []; n = 0; mg = []
for i, r in R.iterrows():
    if r["軸_型の近さ"] == "対象外":
        if r.K33_main == "○": bad.append((i, "○なのに対象外"))
        continue
    n += 1; t = np.datetime64(M.at[i, "入る時刻_utc"], "ns"); k = int(np.searchsorted(e1, t, "right")) - 1; w = 100 * a1[k - d.off.get("H1", 0)]; g = round(100 * abs(float(M.at[i, "入る値段"]) - float(r["軸_型の値段"])), 1)
    if abs(g - float(r["軸_型_距離pips"])) > .05001 or (g <= round(w, 1) + 1e-6) != (r["軸_型の近さ"] == "○"): bad.append((i, g, r["軸_型_距離pips"], round(w, 2), r["軸_型の近さ"]))
    m = re.search(r"首 ([\d.]+): ", r.K33_理由)
    if m and abs(float(m[1]) - float(r["軸_型の値段"])) > 6e-4: mg.append((i, m[1], r["軸_型の値段"]))
print("軸", n, "違い", len(bad), bad[:12], "首と型の値段が違う", len(mg), mg[:5])
