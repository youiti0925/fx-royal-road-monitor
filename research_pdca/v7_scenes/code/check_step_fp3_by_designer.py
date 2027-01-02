"""実験。観測専用 / READY通知不可 / 売買未使用。AI(設計者)の別計算: 三角 195 行の K24(帯の外で閉じた後に帯へ戻り、反転の足が出たか)と K41(足の型)を、係の部品を使わず 5 分足から数える。勝ち負けは読まない。
辺の線は三角の表の 2 点から自分で引く。python -B check_step_fp3_by_designer.py"""
import importlib.util, sys
from pathlib import Path
sys.dont_write_bytecode = True
import numpy as np, pandas as pd
H = Path(__file__).resolve().parents[1]; T = H / "tables"
def L(n, f):
    sp = importlib.util.spec_from_file_location(n, H / "code" / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m
A = L("ba", "step_ba_table.py"); d = (A.A if hasattr(A, "A") else A).load()[2]
rd = lambda f: pd.read_csv(T / f, comment="#", dtype=str, keep_default_na=False).set_index("id")
P = rd("step_fp3_tri.csv.gz"); K = rd("step_fg_k40.csv.gz")
R = lambda x: int(round(float(x) * 1000))
def form(tf, j, sg):
    o, h, l, c = (np.asarray(a) for a in d.arr[tf]); O, Hh, Lo, C = (R(a[j]) for a in (o, h, l, c)); po, pc = R(o[j - 1]), R(c[j - 1]); body = abs(C - O); atr = float(d.X["atr"][tf][j]) * 1000
    near = (min(O, C) - Lo) if sg > 0 else (Hh - max(O, C)); col, pcol = np.sign(C - O), np.sign(pc - po)
    return near > body, col == sg and pcol == -sg and min(O, C) <= min(po, pc) and max(O, C) >= max(po, pc) and body > abs(pc - po) and body >= .5 * atr - 1e-6, col == sg and Hh <= max(po, pc) and Lo >= min(po, pc), col == sg and body >= 2 * atr
TRI = rd("step_bl_tri.csv.gz")
def k24(i, r):
    """帯 = 線 ± 場面の足の普段の幅の 4 分の 1。抜けた足の後に、外へ 0.3ATR 以上で閉じ次の足も同じ向き(確かめ)→ 帯の外の終値 → 帯へ戻った最後のかたまり → 反転の足。"""
    sg = 1 if r["向き"] == "買い" else -1; y = TRI.loc[i.replace("_cf", "")]; tag = "upper" if sg > 0 else "lower"; tf = y.tf; end = np.asarray(d.end[tf], "datetime64[ns]"); e5 = np.asarray(d.end["M5"], "datetime64[ns]")
    ia, ib = (int(np.searchsorted(end, np.datetime64(y[f"{tag}_{k}_t"], "ns"))) for k in "ab"); pa, pb = float(y[f"{tag}_a_px"]), float(y[f"{tag}_b_px"]); o, h, l, c = (np.asarray(x, float) for x in d.arr["M5"]); A = np.asarray(d.X["atr"]["M5"], float)
    Te = np.datetime64(r["入る時刻_utc"][:16], "ns"); n = int(np.searchsorted(e5, Te, "right")); brk = int(np.searchsorted(e5, np.datetime64(r["抜けた足"], "ns")))
    line = lambda j: pa + (pb - pa) * (int(np.searchsorted(end, e5[j - 1], "right")) - SHIFT - ia) / (ib - ia)
    w = max(.25 * float(d.X["atr"][tf][int(np.searchsorted(end, Te, "right")) - 1]), .01); J = range(brk, n); ln = {j: line(j) for j in J}
    dec = next((j for j in range(brk, n - 1) if sg * (c[j] - ln[j]) >= .3 * A[j] - 1e-9 and sg * (c[j + 1] - c[j]) > 1e-9), None)
    if dec is None: return "まだ", "", w
    out = next((j for j in J if sg * (c[j] - ln[j]) > w + 1e-9), None); t = [] if out is None else [j for j in range(max(dec, out) + 1, n) if l[j] <= ln[j] + w + 1e-9 and h[j] >= ln[j] - w - 1e-9]
    if not t: return "まだ", "", w
    st = t[-1]
    while st - 1 in t: st -= 1
    for j in range(st, n):
        O, H_, L_, C = (R(a[j]) for a in (o, h, l, c)); body = abs(C - O); near = (min(O, C) - L_) if sg > 0 else (H_ - max(O, C)); far = (H_ - max(O, C)) if sg > 0 else (min(O, C) - L_); edge = L_ if sg > 0 else H_; lw = R(ln[j]), 1000 * w
        a = sg * (edge / 1000 - ln[j]) <= w + 1e-9 and sg * (C / 1000 - ln[j]) > w + 1e-9 and near > 0 and near >= .5 * body
        p = j in t and near > body and near > far
        f = form("M5", j, sg)
        if a or p or f[1] or f[3]: return "○", str(e5[j])[:16], w
    return "×", "", w
SHIFT = 0
def main():
    out = []
    for i, r in P.iterrows():
        sg = 1 if r["向き"] == "買い" else -1; Te = np.datetime64(r["入る時刻_utc"][:16], "ns")
        if r.K41_source == "K40の足":
            k = K.loc[i]; tf = {"5分足": "M5", "15分足": "M15"}[k["足の分足"]]; js = [int(np.searchsorted(d.end[tf], np.datetime64(k["足の時刻"][:16], "ns")))]
        else:
            tf = "M5"; n = int(np.searchsorted(d.end[tf], Te, "right")); js = list(range(int(np.searchsorted(d.end[tf], np.datetime64(r.K24_start_t, "ns"))), n)) if r.K41_source == "K24の戻りの足" else [n - 1]
        q = [form(tf, j, sg) for j in js]; out.append((i, r["形"], r["組"], "○" if any(any(x) for x in q) else "×", r.K41_main, r.K41_source, r.K41_name, [sum(map(int, [x[z] for x in q])) for z in range(4)]))
    X = pd.DataFrame(out, columns=["id", "形", "組", "mine", "K41", "src", "name", "parts"]); print("K41", len(X), "違い", int((X.mine != X.K41).sum())); print(X[X.mine != X.K41].head(20).to_string())
    Y = [(i, r["形"], r["組"], *k24(i, r), r.K24_main, r.K24_bar_t, r["帯の幅_pips"]) for i, r in P.iterrows()]
    Y = pd.DataFrame(Y, columns=["id", "形", "組", "mine", "mine_t", "w", "K24", "bar_t", "帯"]); bad = Y[(Y.mine != Y.K24) | (Y.mine_t != Y.bar_t)]
    print("K24", len(Y), "違い", len(bad), "帯の幅の違い", int((abs(Y.w * 100 - Y["帯"].astype(float)) > .06).sum())); print(bad.head(20).to_string())
if __name__ == "__main__": main()
