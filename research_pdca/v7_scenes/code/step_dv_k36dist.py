"""実験。観測専用 / READY通知不可 / 売買未使用。手順DV(4): K36 の帯の幅と、抑えられた直近2点の値段の差の分布(主の行)。列は変えない。勝ち負けは読まない。
1回は仕事40秒まで(途中から続く)。python -B step_dv_k36dist.py"""
import importlib.util
import pickle
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
W = Path("/tmp/claude-0/s/297670254253/scratchpad/dv_k36.pkl")
sp = importlib.util.spec_from_file_location("dvk36d", HERE / "code/step_cx2_k36.py"); K = importlib.util.module_from_spec(sp); sp.loader.exec_module(K)
sp = importlib.util.spec_from_file_location("dvk36a", HERE / "code/step_ba3_table.py"); A3 = importlib.util.module_from_spec(sp); sp.loader.exec_module(A3)
np, pd = K.np, K.pd
rd = lambda f: pd.read_csv(HERE / "tables" / f, comment="#", dtype=str, keep_default_na=False)


def main():
    X = rd("step_ck_items.csv.gz"); X = X[(X["数える組"] == "主") & (X.CY != "落ちた")]; assert len(X) == 1729
    side = rd("step_cy_trades.csv.gz").set_index("id")["向き"]
    S = pickle.loads(W.read_bytes()) if W.exists() else {}
    todo = [r for r in X.to_dict("records") if r["id"] not in S]
    if todo:
        m1, _c, d = A3.A.load(); assert str(m1.t.max()) < "2024-02-01"; t0 = time.time()
        for r in todo:
            if time.time() - t0 > 40: break
            i = r["id"]; T = np.datetime64(r["入る時刻_utc"], "ns"); sg = 1 if side[i] == "買い" else -1
            rp = K.kept(d, T, sg)["rp"]; o = dict(ans=r["K36"])
            if rp:
                v = rp["v6"]; o.update(width=100 * (rp["hi"] - rp["lo"]), w_atr=(rp["hi"] - rp["lo"]) / v["atr1"])
                ks = [k for k in rp["stops_i"] if v["bi"] is None or k < v["bi"]]
                if len(ks) >= 2:
                    P = d.arr["H1"][1 if sg > 0 else 2]; o["diff"] = 100 * abs(float(P[ks[-1]]) - float(P[ks[-2]]))
                    o["diff_w"] = o["diff"] / o["width"] if o["width"] else 0
            S[i] = o
        W.write_bytes(pickle.dumps(S))
    print("済", len(S), "残り", len(X) - len(S))
    if len(S) < len(X): return
    R = pd.DataFrame([dict(id=i, **v) for i, v in S.items()])
    out = []
    for group, q in [("主の全部", R)] + [(f"K36={a}", R[R.ans == a]) for a in ("○", "×", "まだ")]:
        for col, word in (("width", "帯の幅pips"), ("w_atr", "帯の幅(1時間足ATRの本数)"), ("diff", "直近2点の差pips")):
            v = q[col].dropna() if col in q else q.iloc[:0, 0]
            out.append(dict(group=group, 数=word, 行=len(q), 値のある行=len(v), 真ん中=round(float(v.median()), 2), 上から1割=round(float(v.quantile(.9)), 2), 最大=round(float(v.max()), 2)))
    O = pd.DataFrame(out); O.to_csv(HERE / "tables/step_dv_k36_band.csv", index=False); print(O.to_string(index=False))


if __name__ == "__main__":
    main()
