"""AI 本人の別計算(係の step_fr5_brk.py は答えの部分を読まずに書いた)。「今の抜けの始まり」と K42(確かめの足の大きさ)。勝ち負けは読まない。
決まり: K27_抜けた足 から後ろへたどり、5分足の終値が線の反対側へ 帯の幅(普段の幅の 1/4 と 1 pip の広い方)より深く入った最後の足を見つける。その後で、終値が線の外になった最初の足 = 始まり。
首・斜め・水平は線の 2 つ目の点の足、三角は線が引けた足より前へ行かない。K42 = 始まりから入る時刻までに、入る向きの実体が その足までの普段の幅の 1.0 倍以上で、逆の長いひげが実体より長くない足があるか。
python3 -B check_step_fr5_by_designer.py [--old]   --old = 今の始まりで K42_main が出るか(この計算の答え合わせ)"""
import importlib.util, sys, collections
from pathlib import Path
import numpy as np, pandas as pd
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]; T = H / "tables"
sp = importlib.util.spec_from_file_location("ba", H / "code/step_ba_table.py"); A = importlib.util.module_from_spec(sp); sp.loader.exec_module(A)
d = (A.A if hasattr(A, "A") else A).load()[2]
rd = lambda f, **k: pd.read_csv(T / f, comment="#", dtype=str, keep_default_na=False, **k)
F, M, TR = rd("step_fo_cols.csv.gz").set_index("id"), rd("step_dw7_main.csv.gz").set_index("id"), rd("step_bl_tri.csv.gz").set_index("id")
I = pd.concat([rd(f, usecols=["id", "time_utc", "side", "rep_line_id"]).assign(p=p) for f, p in (("items45_halfyear.csv.gz", "R"), ("items45_2y_extra.csv.gz", "X"))]).set_index("id")
L = {(p, r.after_back_t[:16], r.side, r.line_id): r for f, p in (("scene_lines_halfyear.csv", "R"), ("scene_lines_2y_extra.csv", "X")) for r in rd(f).itertuples()}
E = {k: np.asarray(d.end[k], "datetime64[ns]") for k in d.end}; ns = lambda s: np.datetime64(s, "ns")
o, h, l, c = (np.asarray(x, float) for x in d.arr["M5"]); at = np.asarray(d.X["atr"]["M5"], float); e5 = E["M5"]


def line_fn(i, sg):
    """-> (5分足の番号 → 線の値段, 一番前の足, 種類)"""
    if i.startswith("BL"):
        r = TR.loc[i[:6]]; tf = r.tf; s = "upper" if sg > 0 else "lower"; at_, bt_, px0, px1, kind = r[f"{s}_a_t"], r[f"{s}_b_t"], r[f"{s}_a_px"], r[f"{s}_b_px"], "三角"; floor = r.found_t
    else:
        it = I.loc[i]; r = L[(it.p, it.time_utc[:16], it.side, it.rep_line_id)]; kind = r.kind; tf, at_, bt_, floor = r.tf, r.a_t, r.b_t, r.b_t
        if "斜め" not in kind: v = float(r.line_px); return (lambda j: v), int(np.searchsorted(e5, ns(floor))), kind
    ia, ib = (int(np.searchsorted(E[tf], ns(x))) for x in (at_, bt_)); q = np.asarray(d.arr[tf][1 if sg > 0 else 2], float); sl = (q[ib] - q[ia]) / (ib - ia)
    return (lambda j: q[ia] + sl * (int(np.searchsorted(E[tf], e5[j - 1], "right")) - ia)), int(np.searchsorted(e5, ns(floor))), kind


def k42(b, eb, sg):
    x = [(0 if (h[j] - max(o[j], c[j]) if sg > 0 else min(o[j], c[j]) - l[j]) > sg * (c[j] - o[j]) + 1e-9 else sg * (c[j] - o[j]) / at[j], j) for j in range(b, eb + 1)]; m = max(x); return ("○" if m[0] >= 1 - 1e-9 else "×"), round(m[0], 3), str(e5[m[1]])[:16]


def main():
    out = []
    for i, f in F.iterrows():
        sg = 1 if M.at[i, "向き"] == "買い" else -1; eb = int(np.searchsorted(e5, ns(M.at[i, "入る時刻_utc"]), "right")) - 1
        s0 = f["K27_抜けた足"]
        if not s0: out.append((i, M.at[i, "形"], M.at[i, "組_合わせ"], "", "", "", "", "", "", f["K42_main"])); continue
        b = int(np.searchsorted(e5, ns(s0))); v, fl, kind = line_fn(i, sg); w = lambda j: max(.25 * at[j], .01); dist = lambda j: sg * (c[j] - v(j))
        lo = min(fl, b); j = b
        while j - 1 >= lo and dist(j - 1) > -w(j - 1) - 1e-9: j -= 1                       # j = 深く戻った足の次
        st = next((k for k in range(j, b + 1) if dist(k) > 1e-9), b); j0 = b
        while j0 - 1 >= lo and dist(j0 - 1) > 1e-9: j0 -= 1                                # 幅なし
        bo = int(np.searchsorted(e5, ns(f["K42_数え始めの足"]))) if f["K42_数え始めの足"] else b
        a0, a1, an = k42(bo, eb, sg), k42(st, eb, sg), k42(j0, eb, sg)
        out.append((i, M.at[i, "形"], M.at[i, "組_合わせ"], kind, s0, str(e5[st])[:16], str(e5[j0])[:16], a1[0], a1[1], a0[0]))
    X = pd.DataFrame(out, columns="id 形 組 線 今の足 始まり 始まり_幅なし K42 K42_倍 K42_今の始まりで".split()).set_index("id")
    print("答え合わせ: 今の始まりで K42_main と違う行", int((X.K42_今の始まりで != F.K42_main.reindex(X.index)).sum()))
    u = X[X.組.isin(["主", "重ね"])]
    print("始まりが早くなる", u.groupby(["形", "組"]).apply(lambda g: pd.Series(dict(行=len(g), 早い=int((g.始まり != g.今の足).sum()), 幅で違う=int((g.始まり != g.始まり_幅なし).sum()), K42変わる=int((g.K42 != F.K42_main.reindex(g.index)).sum()))), include_groups=False).to_string())
    X.to_csv("/tmp/claude-0/s/297670254253/scratchpad/fr5_mine.csv")
    p = T / "step_fr5_brk.csv.gz"
    if p.exists(): print("係の表の列", rd(p.name).columns.tolist())


if __name__ == "__main__": main()
