"""手順V6K23(作る側の直し)。ASSUMPTIONS_v6.csv の K23 の 2 行の出どころと「変えると変わる主の行」を、今の表(TABLE_SOURCES.csv・step_sl_k23)から作り直して書く。
v6 は step_os8_v6 が 1 回だけ作る表で作り直せないので、K23 の行はこの道具で書く。他の行は触らない。勝ち負けは読まない。
python3 -B code/step_v6_k23.py"""
import importlib.util, re, sys
from pathlib import Path
import numpy as np, pandas as pd
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]; T = H / "tables"; V6 = H / "draft_count/ASSUMPTIONS_v6.csv"; sys.path.insert(0, str(H / "code"))
def load(n, f):
    s = importlib.util.spec_from_file_location(n, H / "code" / f); m = importlib.util.module_from_spec(s); sys.modules[n] = m; s.loader.exec_module(m); return m
rd = lambda p: pd.read_csv(p, comment="#", dtype=str, keep_default_na=False)
FN = load("fnk", "step_fn_docs.py"); T5 = load("t5k", "step_tr5_k23.py")
S = rd(T / "step_sl_k23.csv.gz").set_index("id"); I = rd(T / "step_ck_items3.csv.gz").set_index("id"); M = rd(T / "step_dw7_main.csv.gz").set_index("id")
main = [i for i in M.index if M.at[i, "組_合わせ"] == "主" and M.at[i, "形"] == "e2"]
assert (S.loc[main, "K23"] == I.loc[main, "K23"]).all()
d = load("g6k", "step_gb2.py").G.data()
def scene(i):
    t = np.datetime64(M.at[i, "入る時刻_utc"][:16], "ns"); A1 = float(d.X["atr"]["H1"][d.n_at("H1", t) - 1 - d.off.get("H1", 0)]); E = float(M.at[i, "入る値段"]); out = []
    for z in ([] if not S.at[i, "K23_役割の帯_全部"] else S.at[i, "K23_役割の帯_全部"].split(" / ")):
        tf, rng, rest = z.split(" ", 2); lo, hi = map(float, rng.split("〜")); b = re.search(r"条件([○×]{4}) 近い=([○×])", rest)
        out.append(dict(edge=max(lo - E, E - hi, 0) / A1, n=b[1].count("○"), near=b[2] == "○"))
    return out
B = {i: scene(i) for i in main}
def answer(i, m, table=False):
    a = None if not S.at[i, "場面の線_値段"] else dict(bits=(None, int(S.at[i, "場面の線_条件数"])))
    return T5.answer("e2", "", a, [dict(near=b["near"] if table else b["edge"] <= m + 1e-9, bits=(None, b["n"])) for b in B[i]])
base = {i: answer(i, 1) for i in main}; bad = [i for i in main if base[i] != S.at[i, "K23"]]
assert not [i for i in main if answer(i, 1, True) != S.at[i, "K23"]] and not bad, ("1 倍の作り直しが今の表と違う", bad[:6])
seg = []
for m, name in ((.5, "0.5倍"), (2, "2倍")):
    v = {i: answer(i, m) for i in main}
    up = sum(base[i] != "○" and v[i] == "○" for i in main); down = sum(base[i] == "○" and v[i] != "○" for i in main); other = sum(v[i] != base[i] for i in main) - up - down
    seg.append(f"{name}: {up + down + other}行(○が増える {up}、○が減る {down}、×と対象外の入れ替わり {other}、比べた線の場面の主 {len(main)})")
plan = FN.W
lines = V6.read_text(encoding="utf-8").split("\n"); head = next(l for l in lines if not l.startswith("#"))
import csv, io
def row(l): return next(csv.reader([l]))
cols = row(head); n = 0
for j, l in enumerate(lines):
    if not (l.startswith("K23,役割の線の近さ") or l.startswith("K23 役割が変わった帯の近さ")): continue
    r = dict(zip(cols, row(l)))
    r["where_used"] = FN.where(None, "K23", ["research_pdca/v7_scenes/code/step_tr5_k23.py:1"])
    if l.startswith("K23,"): r["変えると変わる主の行"] = " / ".join(seg)
    out = io.StringIO(); csv.writer(out, lineterminator="").writerow([r[c] for c in cols]); lines[j] = out.getvalue(); n += 1
assert n == 2, n
V6.write_text("\n".join(lines), encoding="utf-8")
print(" / ".join(seg))
