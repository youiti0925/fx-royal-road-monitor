"""AI 本人の別計算(係のコードを読まずに状態を作り直す)。step_fs4_cols の K33・K34・K38・K39。勝ち負けは読まない。
首の型(理由に「首 値段:」がある行): 最後の山(底)の足から、型の足の終値だけで 抜け→確かめ→戻り→失敗 を自分でたどり、K33 の ○/まだ/× と照らす。
K34: 理由の点と首の値段から 差・深さ を作り直す。K38・K39: 文と答えの食い違いを数える。"""
import importlib.util, re, sys, collections
from pathlib import Path
import numpy as np, pandas as pd
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]; T = H / "tables"
sp = importlib.util.spec_from_file_location("ba", H / "code/step_ba_table.py"); A = importlib.util.module_from_spec(sp); sp.loader.exec_module(A)
d = (A.A if hasattr(A, "A") else A).load()[2]
rd = lambda f: pd.read_csv(T / f, comment="#", dtype=str, keep_default_na=False).set_index("id")
R, M = rd("step_fs4_cols.csv.gz"), rd("step_dw7_main.csv.gz")
E = {t: np.asarray(d.end[t], "datetime64[ns]") for t in ("M5", "M15")}; B = {t: [np.asarray(x, float) for x in d.arr[t]] for t in E}; V = {t: np.asarray(d.X["atr"][t], float) for t in E}


def state(tf, b_end, neck, sg, t):
    """sg=+1 上抜け。型の足(tf)の終値で読む(係の judge と同じ足)。最後の山(底)の足から t まで。"""
    i = int(np.searchsorted(E[tf], b_end)); n = int(np.searchsorted(E[tf], t, "right")); o, h, l, c = B[tf]; a = V[tf]
    out, res, bt = False, "抜けていない", ""; conf = False; reached = -1; fail = False
    for j in range(i, n):
        x = sg * (c[j] - neck)
        if conf:
            if x <= -.3 * a[j] + 1e-9: conf = out = False; fail = True; reached = -1
            continue
        if x > 0:
            if not out: out, bt, reached = True, str(E[tf][j])[:16], -1
            if reached == j - 1 and sg * (c[j] - c[j - 1]) > 1e-9: conf = True; continue
            reached = j if x >= .3 * a[j] - 1e-9 else -1
        elif out: out = False; fail = True; reached = -1
    return ("確かめ済み" if conf else "確かめ前" if out else "抜け失敗" if fail else "抜けていない"), bt


def main():
    bad = collections.defaultdict(list); cnt = collections.Counter()
    for i, r in R.iterrows():
        w = r["K33_理由"]; t = np.datetime64(M.at[i, "入る時刻_utc"], "ns"); sg = 1 if M.at[i, "向き"] == "買い" else -1; y = M.at[i, "入る時刻_utc"][:4]
        m = re.search(r"見る型=(\S+)\((M15|M5)足\) (山|底) ((?:\d\d-\d\d \d\d:\d\d [\d.]+・?)+)", w); q = re.search(r"首 ([\d.]+): ", w)
        if m:
            pts = [(p[:11], float(p[12:])) for p in m[4].strip("・").split("・")]
            def full(s):
                z = np.datetime64(f"{y}-{s[:5]}T{s[6:]}", "ns"); return z if z <= t else np.datetime64(f"{int(y) - 1}-{s[:5]}T{s[6:]}", "ns")
            tf = m[2]; a0 = V[tf][int(np.searchsorted(E[tf], t, "right")) - 1]
            for s, p in pts:                                                       # 点は本当にその足の高値・安値か
                k = int(np.searchsorted(E[tf], full(s))); v = B[tf][1 if m[3] == "山" else 2][k]; cnt["点"] += 1
                if E[tf][k] != full(s) or abs(v - p) > 6e-4: bad["点が足と違う"].append((i, s, p, v))
            if (m[3] == "底") != (sg > 0) and r["K33_main"] != "×": bad["向きが逆なのに×でない"].append(i)
            if q:
                st, bt = state(tf, full(pts[-1][0]), float(q[1]), sg, t); want = {"確かめ済み": "○", "確かめ前": "まだ", "抜けていない": "まだ", "抜け失敗": "×"}[st]; cnt["首 " + st] += 1
                if want != r["K33_main"] or (st == "抜けていない") != ("まだ抜けていない" in w): bad["K33"].append((i, M.at[i, "組_合わせ"], r["K33_main"], st, bt, w[w.index("首 "):][:70]))
        g = re.search(r"高さの差 ([\d.]+)ATR\(0.5以内\)・間の深さ (-?[\d.]+)ATR\(1.5以上\)(?:・間の足の実体が首の内側へ (-?[\d.]+)ATR)?", r["K34_理由"])
        if g:
            cnt["K34"] += 1; ok = float(g[1]) <= .5 and float(g[2]) >= 1.5 and (g[3] is None or float(g[3]) >= .5)
            if (r["K34_main"] == "○") != ok: bad["K34 文と答え"].append((i, r["K34_main"], g[0]))
            if m and len(pts) == 2 and abs(abs(pts[0][1] - pts[1][1]) / a0 - float(g[1])) > .02: bad["K34 差"].append((i, abs(pts[0][1] - pts[1][1]) / a0, g[1]))
        if ("形の決まり:" in r["K38_理由"] or "見る型が無い" in r["K38_理由"] or "逆の型" in r["K38_理由"] or "崩れた型" in r["K38_理由"]) != (r["K38_main"] == "×"): bad["K38 文と答え"].append((i, r["K38_main"], r["K38_理由"][-60:]))
        g = re.search(r"(\d+)/(\d+)\(4分の3以上で○\)", r["K39_理由"])
        if g:
            cnt["K39"] += 1
            if (int(g[1]) * 4 >= int(g[2]) * 3) != (r["K39_main"] == "○"): bad["K39 文と答え"].append((i, r["K39_main"], g[0]))
    print(dict(cnt)); print({k: len(v) for k, v in bad.items()} or "違い 0")
    for k, v in bad.items(): print(k); [print("  ", x) for x in v[:12]]


if __name__ == "__main__": main()
