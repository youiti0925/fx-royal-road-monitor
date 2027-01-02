"""手順Q2(文だけ)。問2_理由の「斜めの線を抜けて戻って反発した」を、入る根拠の線の種類(step_fr5_brk の 線の種類)で書き分ける。
○× は替えない。全 2,892 行の id・問2・問2_理由・線の種類を tables/step_q2_text.csv.gz に出す(列は id・項目・答え・理由・線の種類)。K22 の文の直し 2 行も同じ表に足す。v7_checks は触らない。勝ち負けは読まない。
python3 -B code/step_q2_text.py"""
from pathlib import Path
import pandas as pd
T = Path(__file__).resolve().parents[1] / "tables"
rd = lambda p: pd.read_csv(T / p, comment="#", dtype=str, keep_default_na=False)
OLD = "。斜めの線を抜けて戻って反発した"
SAY = {"水平": "。水平の線を抜けて戻って反発した", "首": "。型の首の線を抜けて戻って反発した", "斜め": OLD, "三角": "。三角の辺の線を抜けて戻って反発した"}
I = rd("step_ck_items3.csv.gz"); kind = rd("step_fr5_brk.csv.gz").set_index("id")["線の種類"].reindex(I["id"]).values
out = I[["id"]].copy(); out["項目"] = "問2"; out["答え"] = I["問2"]
assert pd.Series(kind).isin(SAY).all(); out["理由"] = [t.replace(OLD, SAY[k]) for t, k in zip(I["問2_理由"], kind)]; out["線の種類"] = kind
ch = out["理由"] != I["問2_理由"]
# K22: 線は水平・首なのに「場面の線が斜めか三角の線→○」の行。中身は step_tr_k23k22.shape_ok の「三角と同じ組」(step_bm2_derived の tri_ids)
WAS = "場面の線が斜めか三角の線→○"
k22 = I[I["K22_理由"].str.contains(WAS) & pd.Series(kind, index=I.index).isin(["水平", "首"])]
der = rd("step_bm2_derived.csv.gz").set_index("id").tri_ids; tri = rd("step_bn_items2.csv.gz").set_index("id")
rows = []
for r in k22.itertuples():
    b = der[r.id]; assert b and all(x in tri.index for x in b.split()), ("三角の組が無い", r.id, b)
    names = "・".join(f"{x} {tri.at[x, 'name']}" for x in b.split())
    rows.append((r.id, "K22", r.K22, r.K22_理由.replace(WAS, f"同じ所に三角({names})があり、その斜めの辺を使う→○"), kind[r.Index]))
# K17: 首の線と三角の平らな辺の行も「場面の線が水平の線なので」になっていた。線の種類で言い分ける
W17 = "場面の線が水平の線なので当てない"; M = rd("step_dw7_main.csv.gz").set_index("id"); n17 = {}
for i, ans, t, k in zip(I["id"], I["K17"], I["K17_理由"], kind):
    if W17 not in t or k == "水平": continue
    if k == "首": say = "場面の線が首の線(水平)なので当てない"
    else:                      # 三角: 抜けた辺が平ら(上昇三角の上の辺を上へ・下降三角の下の辺を下へ)。型の名前と向きで確かめる
        name = tri.at[i.replace("_cf", ""), "name"]; side = M.at[i, "向き"]; assert k == "三角" and (name, side) in (("上昇三角", "買い"), ("下降三角", "売り")), (i, k, name, side)
        say = f"抜けた辺({name}の{'上' if side == '買い' else '下'}の辺)が水平なので当てない"
    rows.append((i, "K17", ans, t.replace(W17, say), k)); n17[k] = n17.get(k, 0) + 1
print("K17 の行", n17)
pd.concat([out, pd.DataFrame(rows, columns=out.columns)]).to_csv(T / "step_q2_text.csv.gz", index=False, compression={"method": "gzip", "mtime": 0})
print("問2 の行", len(out), "文が替わる", int(ch.sum()), out["線の種類"][ch].value_counts().to_dict(), "斜めのまま", int(out["理由"].str.contains(OLD[1:]).sum()))
print("K22 の行", [(x[0], x[4], x[3]) for x in rows if x[1] == "K22"])
