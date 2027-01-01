"""実験。観測専用 / READY通知不可 / 売買未使用。手順CZ の K23_entry を、CY で増えた行(tables/step_db_k23_ids.csv、全部 e2)にも付ける。
式は step_cz_k23.py の one() そのまま。勝ち負けは計算しない。python -B step_cz_k23_add.py -> tables/step_cz_k23_add.csv.gz"""
import importlib.util
from pathlib import Path
import sys
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sp = importlib.util.spec_from_file_location("czka", HERE / "code/step_cz_k23.py"); K = importlib.util.module_from_spec(sp); sp.loader.exec_module(K)

B5, AU = K.mods(); pd = B5.pd
rd = lambda f: pd.read_csv(HERE / "tables" / f, comment="#", dtype=str, keep_default_na=False)
q = rd("step_db_k23_ids.csv"); assert (q["形"] == "e2").all()
cy = rd("step_cy_trades.csv.gz").set_index("id"); recs = K.scene_rows(B5); d = B5.B.load(); out = []
for r in q.itertuples():
    o = K.one(B5, AU, d, recs[r.id], r.入る時刻_utc[:16], float(r.入る値段), 1 if cy.at[r.id, "向き"] == "買い" else -1)
    out.append(dict(id=r.id, 数える組=r.数える組, 形=r.形, K23=cy.at[r.id, "K23"], **o))
X = pd.DataFrame(out)[rd("step_cz_k23.csv.gz").columns.tolist()]
X.to_csv(HERE / "tables/step_cz_k23_add.csv.gz", index=False, compression=dict(method="gzip", mtime=0))
for nm, z in (("全部", X), ("主", X[X.数える組 == "主"])):
    print(nm, len(z), "前", z.K23.value_counts().to_dict(), "後", z.K23_entry.value_counts().to_dict(), "違う", int((z.K23 != z.K23_entry).sum()))
