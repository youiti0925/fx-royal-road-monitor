"""実験。観測専用 / READY通知不可 / 売買未使用。手順EA(1)(5): K36_turn を全 2,888 行に広げる(主の列)。K36_kept は比べる列。勝ち負けは読まない。
行は step_dt_axes と同じ 2,888(step_cy_trades の 2,799 + 確かめ後の三角 89)。数え方は step_dv_k36turn.turned。
1回は仕事40秒まで(途中から続く)。python -B step_ea_k36.py  -> tables/step_ea_k36.csv.gz"""
import gzip
import importlib.util
import pickle
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parent; TAB = H.parent / "tables"
W = Path("/tmp/claude-0/s/297670254253/scratchpad/ea_k36.pkl")
sp = importlib.util.spec_from_file_location("ea_turn", H / "step_dv_k36turn.py"); N = importlib.util.module_from_spec(sp); sp.loader.exec_module(N)
M, K, np, pd = N.M, N.K, N.np, N.pd
rd = M.rd


def rows():
    """-> [(id, 形, 入る時刻, 向き, 前の K36)]"""
    A = rd("step_dt_axes.csv.gz"); cy = rd("step_cy_trades.csv.gz").set_index("id"); tr = rd("step_cx2_trirows.csv.gz").set_index("id"); out = []
    for r in A.itertuples():
        s = cy if r.id in cy.index else tr
        assert s.at[r.id, "入る時刻_utc"][:16] == r.入る時刻_utc[:16], ("時刻が違う", r.id)
        out.append((r.id, r.形, s.at[r.id, "入る時刻_utc"], s.at[r.id, "向き"], r.K36))
    return out


def one(d, ts, side):
    T = np.datetime64(ts, "ns"); sg = 1 if side == "買い" else -1; o, V = N.turned(d, T, sg); rp = o["rp"]
    return dict(K36_turn=K.table_word(o["kept"]), reason=o["reason"], band_tf="" if rp is None else rp["tf"],
                band_lo="" if rp is None else round(float(rp["lo"]), 3), band_hi="" if rp is None else round(float(rp["hi"]), 3),
                出入り_全部=len(V), 回_数えた=sum(x["ok"] for x in V), 数えた回の足の終わり=" ".join(str(d.end["H1"][x["at"]])[:16] for x in V if x["ok"]))


def main():
    ids = rows(); assert len(ids) == 2888
    S = pickle.loads(W.read_bytes()) if W.exists() else {}
    m1, _c, d = M.A3.A.load(); assert str(m1.t.max()) < "2024-02-01"
    t0 = time.time()
    for i, _f, ts, side, _k in ids:
        if i in S: continue
        if time.time() - t0 > 40: break
        S[i] = one(d, ts, side)
    W.write_bytes(pickle.dumps(S))
    print("済", len(S), "残り", len(ids) - len(S))
    if len(S) < len(ids): return
    R = pd.DataFrame([dict(id=i, 形=f, 向き=side, 入る時刻_utc=ts, K36_kept=K.table_word(k), K36_kept_前の表の言葉=k, **S[i]) for i, f, ts, side, k in ids])
    old = rd("step_dv_k36turn.csv.gz").set_index("id"); q = R.set_index("id").loc[old.index]
    print("前の 1,717 行と答えが違う", int((q.K36_turn != old.K36_turn).sum()), "前の K36 が K36_kept と違う", int((q.K36_kept != old.K36_kept).sum()))
    cy2 = rd("step_cx2_k36.csv.gz").set_index("id"); z = R[R.id.isin(cy2.index)]
    print("線などの行で K36_kept が step_cx2_k36 と違う", int((cy2.K36_kept.reindex(z.id).values != z.K36_kept.values).sum()))
    new = [x for x in ids if x[0] not in old.index]; rng = np.random.RandomState(73); live = [x for x in new if S[x[0]]["K36_turn"] != "×"]; rest = [x for x in new if S[x[0]]["K36_turn"] == "×"]
    pick = [live[k] for k in rng.permutation(len(live))[:14]] + [rest[k] for k in rng.permutation(len(rest))[:6]]; bad = 0
    for i, _f, ts, side, _k in pick:
        bad += one(K.AU.O.cut(d, np.datetime64(ts, "ns")), ts, side) != S[i]
    print("足した行", len(new), "後の足を消す試し", len(pick), "行(○まだ 14・× 6)違い", bad)
    head = "# 実験。観測専用 / READY通知不可 / 売買未使用。手順EA。K36_turn(主の列)と K36_kept(比べる列)。作り方 code/step_ea_k36.py。勝ち負けは書いていない。\n"
    (TAB / "step_ea_k36.csv.gz").write_bytes(gzip.compress((head + R.to_csv(index=False)).encode(), mtime=0))
    print(pd.crosstab(R.K36_kept, R.K36_turn, margins=True).to_string())


if __name__ == "__main__":
    main()
