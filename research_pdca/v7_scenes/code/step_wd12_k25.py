"""実験。観測専用。K25 の「状態=収束なし」で型がある行の、入る時刻の 2 本の線の値段を出す。code/ で python3 -B - < step_wd12_k25.py。勝ち負けは読まない。
step_fs11.conv と同じ線(read.pattern)。上の線 − 下の線 ≦ 0 なら交わった後、型が一覧(CONV)に無ければすぼまる型でない。"""
import sys, re
sys.dont_write_bytecode = True; sys.path.insert(0, ".")
import numpy as np, pandas as pd
import step_fs11 as F
import step_ck_swap as SW

c, old, Y, d, d2, X = F.context(); read = F.read
rd = lambda n: pd.read_csv(f"../tables/{n}.csv.gz", comment="#", dtype=str, keep_default_na=False)
main = rd("step_dw7_main").set_index("id"); f = rd(SW.FS); out = []
for i, t in zip(f.id, f.K25_理由):
    for m in re.finditer(r"(?:収束の線|上の足の収束)=(?:○|×|まだ)\(足=(M5|M15|H1)、形=(.+?)、状態=収束なし\)", t):
        tf, name = m[1], m[2]
        if name == "なし" or name.startswith("線の抜けだけ"): continue
        T = np.datetime64(main.at[i, "入る時刻_utc"], "ns"); xd = d2 if tf == "H1" else d; q = read.pattern(xd, T, tf)
        assert q["name"] == name, (i, q["name"], name)
        n = xd.n_at(tf, T); u, l = (float(read.v6h.at(x, n)) for x in (q["U"], q["Dn"]))
        kind = "型でない" if name not in X["CONV"] else "交わった後" if u - l <= 0 else "まだ間が広い"
        out.append(dict(id=i, 足=tf, 形=name, 分け=kind, 上=f"{u:.3f}", 下=f"{l:.3f}"))
o = pd.DataFrame(out); o.to_csv("../tables/step_wd12_k25.csv", index=False); print(len(o), o.分け.value_counts().to_dict())
