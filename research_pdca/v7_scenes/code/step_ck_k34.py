"""実験。観測専用 / 売買未使用。手順CK: K34 の答えと理由を step_dn3_k34(K34_mid15 = 間の深さ ATR1.5 以上)から行ぜんぶに広げる。勝ち負けは読まない。
二つの山・底でない行: 今の答えが対象外ならそのまま。今の答えが ○× なら深さを見ていないので空(つなぐ所で止まる)。
python -B step_ck_k34.py   -> tables/step_ck_k34.csv.gz"""
import gzip
from pathlib import Path
import pandas as pd
TAB = Path(__file__).resolve().parents[1] / "tables"
rd = lambda f: pd.read_csv(TAB / f, comment="#", dtype=str, keep_default_na=False)
M = rd("step_dw6_main.csv.gz"); D = rd("step_dn3_k34.csv.gz").set_index("id")
IT = rd("step_ck_items.csv.gz").set_index("id").K34; CF = rd("step_cx2_trirows5.csv.gz").set_index("id").K34
B2 = rd("step_fb2_cols.csv.gz").set_index("id")          # 型が二つの山・底でないのに ○× の行は、K38 の型の点で測り直した値(その行だけ)
out = []
for i, shape in zip(M.id, M["形"]):
    now = (CF if shape == "c_cf" else IT).get(i)
    if i in D.index:
        r = D.loc[i]; assert now is None or r.K34_main == now, (i, r.K34_main, now)
        why = f"{r['型']}({r['型の足']})。間の振れ {r.depth_atr}ATR・{r.depth_pips}pips(首 {r['首']}。1.5ATR 以上で深い)。深さを足す前 {r.K34_main}"
        out.append(dict(id=i, K34=r.K34_mid15, K34_main=r.K34_main, 理由=why))
    elif now == "対象外": out.append(dict(id=i, K34=now, K34_main=now, 理由="二つの山・底の型でない(間の深さは見ない)"))
    elif now is not None:
        v, w = B2.at[i, "K34_fb2"], B2.at[i, "K34_理由_fb2"]
        out.append(dict(id=i, K34=v if w else "", K34_main=now, 理由=w))
head = "# 実験。観測専用 / 売買未使用。手順CK。K34=step_dn3_k34 の K34_mid15 を全行に。作り方 code/step_ck_k34.py。勝ち負けは無い。\n"
(TAB / "step_ck_k34.csv.gz").write_bytes(gzip.compress((head + pd.DataFrame(out).to_csv(index=False)).encode(), mtime=0))
print("行", len(out), "空(深さを見ていない ○×)", [o["id"] for o in out if o["K34"] == ""])
