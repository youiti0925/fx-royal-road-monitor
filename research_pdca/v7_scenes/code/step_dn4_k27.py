"""実験・観測専用。DN4 (1) K27 の「ためる」の (b) 足の幅の平均の比(抜ける前10本÷その前の10本。1未満で○)を 2,888 行に。主は変えない。勝ち負けは読まない。
使い方: python3 -B step_dn4_k27.py table   (scratchpad/trirows/s2_cf.pkl も読む)"""
import sys, re, gzip, pickle, importlib.util
from pathlib import Path
import numpy as np, pandas as pd
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]; T = H / "tables"
def L(n, f):
    s = importlib.util.spec_from_file_location(n, H / "code" / f); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
def rd(f): return pd.read_csv(T / f, comment="#", dtype=str, keep_default_na=False)
def put(df, f, head): (T / f).write_bytes(gzip.compress(("# 実験・観測専用。勝ち負けは読んでいない。" + head + "\n" + df.to_csv(index=False)).encode(), mtime=0))
OX = lambda b: "○" if b else "×"

def ratios(d, tf, brk):
    ref = d.n_at(tf, np.datetime64(brk, "ns") - np.timedelta64(5, "m")); _, h, l, _ = d.arr[tf]
    a = h[ref - 10:ref] - l[ref - 10:ref]; b = h[ref - 20:ref - 10] - l[ref - 20:ref - 10]
    rng = (h[ref - 10:ref].max() - l[ref - 10:ref].min()) / (h[ref - 20:ref - 10].max() - l[ref - 20:ref - 10].min())
    return ref, round(float(rng), 3), round(float(a.mean() / b.mean()), 3), float(rng), float(a.mean() / b.mean())

def sources():
    bi = rd("step_bi_table.csv.gz").set_index("id"); bn = rd("step_bn_items2.csv.gz").set_index("id")
    s2 = pickle.loads(Path("/tmp/claude-0/s/297670254253/scratchpad/trirows/s2_cf.pkl").read_bytes())
    def get(i, form):
        if form == "e2": return bi.at[i, "k27_line_tf"], bi.at[i, "k27_brk"]
        w, tf = (s2[i.replace("_cf", "")]["K27_why"], s2[i.replace("_cf", "")]["line_tf"]) if form == "c_cf" else (bn.at[i, "K27_why"], bn.at[i, "line_tf"])
        g = re.search(r"抜けた足(\d{4}-\d\d-\d\dT\d\d:\d\d)", w); return tf, g[1] if g else ""
    return get

def table():
    d = L("u", "step_du_build.py").load_all()[2]
    m = rd("step_dw5_main.csv.gz"); D = rd("step_dl2_detail.csv.gz").set_index("id"); bi2 = rd("step_bi2_table.csv.gz").set_index("id"); get = sources(); out = []
    for r in m.to_dict("records"):
        i, form = r["id"], r["形"]; tf, brk = get(i, form)
        o = dict(id=i, 形=form, 組=r["組_合わせ"], 足=tf, 抜けた足=brk, ためる_a_今の内訳=D.at[i, "K27_ため"], a_の測り方="値幅の比(10本)" if form == "e2" else "山が下がる/谷が上がる(三角の理由の文)")
        if brk:
            ref, ra, rb, xa, xb = ratios(d, tf, brk)
            o.update(比_値幅=ra, 比_足の幅の平均=rb, ためる_値幅で計算=OX(xa < 1), ためる_b_足の幅=OX(xb < 1), 前の10本の最後=str(d.end[tf][ref - 1])[:16])
            o["a_と_b_が違う"] = OX(o["ためる_a_今の内訳"] != o["ためる_b_足の幅"])
        else: o.update(ためる_b_足の幅="分からない", a_と_b_が違う="分からない")
        if i in bi2.index and form == "e2": o["BI2の列_b"] = bi2.at[i, "k27_squeeze_body_10"]
        out.append(o)
    X = pd.DataFrame(out).fillna(""); put(X, "step_dn4_k27.csv.gz", "K27 ためる の (b) 足の幅の比。主は変えない。")
    print(len(X), "行")
    for f, Y in X.groupby("形"):
        e = Y[Y.ためる_値幅で計算 != ""]
        print(f, "行", len(Y), "違う", int((Y["a_と_b_が違う"] == "○").sum()), "分からない", int((Y.ためる_b_足の幅 == "分からない").sum()),
              "| 値幅の再計算と(a)の違い", int((e.ためる_値幅で計算 != e.ためる_a_今の内訳).sum()), "| BI2の列と(b)の違い", int(((Y.get("BI2の列_b", "") != "") & (Y.get("BI2の列_b") != Y.ためる_b_足の幅)).sum()) if f == "e2" else "-")
    d_ = X[X["a_と_b_が違う"] == "○"]; print("違う行の組", d_.組.value_counts().to_dict()); print(d_.groupby(["組", "ためる_a_今の内訳", "ためる_b_足の幅"]).size().to_string())

if __name__ == "__main__":
    table()
