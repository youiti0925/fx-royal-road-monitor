"""実験。観測専用 / READY通知不可 / 売買未使用。手順DV-K36 の 2 つ目。列 K36_turn を足すだけ(K36_kept・K36_held は残す)。勝ち負けは読まない。
止めを足 1 本ずつでなく「帯への 1 回の出入り」で数える。新しい数字は無い:
 (1) 帯に触れた1時間足(高安が帯±Z に重なる。終値はどこでも)。3本以上あいたら別の回
 (2) 買い: (a) 回の前で最後に帯の外で閉じた足が下側 (b) 回の中に帯の上で閉じた足が無い (c) 回の後で最初に帯の外で閉じた足が下側。売りは上下を返す。
     (c) が抜けの足より前に決まらない回は数えない
 (3) 2回に足りなければ ×。帯・抜け・戻り・抜け返しの決まりは K36_kept と同じ(同じ関数の中の「止めの数」だけを入れ替える)。
     そのため、前は止めが足りず × だった行が ○・まだ になることもある。
組は step_dy_group の 組_合わせ=主。1回は仕事40秒まで(途中から続く)。python -B step_dv_k36turn.py  -> tables/step_dv_k36turn.csv.gz"""
import gzip
import importlib.util
import pickle
import sys
import time
from types import SimpleNamespace
from pathlib import Path
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parent; TAB = H.parent / "tables"
W = Path("/tmp/claude-0/s/297670254253/scratchpad/dv_k36turn.pkl")
sp = importlib.util.spec_from_file_location("dvt_held", H / "step_dv_k36held.py"); M = importlib.util.module_from_spec(sp); sp.loader.exec_module(M)
K, np, pd, EPS = M.K, M.np, M.pd, M.EPS
Q = K.AU.A.P.Q                                                                  # 表の答えを作る関数が使っている止めの数え方
OLD_ANSWER, OLD_BARS = Q.answer, K.stop_bars


def visits(d, T, sg, lo, hi, i0, bi):
    """-> 帯への出入りの一覧 dict(a, b, ok, why, at=一番奥まで入った足)。bi=抜けの足(数える回の (c) はこれより前)。"""
    _o, h, l, c = d.arr["H1"]; n1 = d.n_at("H1", T); lim = n1 if bi is None else min(bi, n1)
    ix = np.flatnonzero((h[i0:n1] >= lo - K.Z - EPS) & (l[i0:n1] <= hi + K.Z + EPS)) + i0
    groups = []
    for k, j in enumerate(ix):
        if k and j - ix[k - 1] < 3: groups[-1][1] = int(j)
        else: groups.append([int(j), int(j)])
    side = np.where(c[:n1] > hi + EPS, 1, np.where(c[:n1] < lo - EPS, -1, 0)); outside = np.flatnonzero(side != 0); out = []
    for a, b in groups:
        if a >= lim: break
        p = outside[outside < a]; q = outside[outside > b]
        before = None if not len(p) else int(side[p[-1]]); after = None if not len(q) or q[0] >= lim else int(side[q[0]])
        why = ("来た側が逆" if before != -sg else "通り抜けた" if (side[a:b + 1] == sg).any() or after == sg else "決まっていない" if after is None else "")
        at = a + int(np.argmax(h[a:b + 1]) if sg > 0 else np.argmin(l[a:b + 1]))
        out.append(dict(a=a, b=b, ok=not why, why=why, at=at))
    return out


def turned(d, T, sg):
    """-> (K.kept と同じ中身(止めの数だけ入れ替え), 出入りの一覧)"""
    def answer(d_, T_, tf, lo, hi, a, s, bi, need):
        ans, _n, kr = OLD_ANSWER(d_, T_, tf, lo, hi, a, s, bi, need)
        i0 = max(1, int(np.searchsorted(d_.end["H1"], d_.end[tf][a], "left")))
        return ans, sum(v["ok"] for v in visits(d_, T_, s, lo, hi, i0, bi)), kr

    def bars(d_, T_, s, rp, i0, end):
        return [v["at"] for v in visits(d_, T_, s, rp["lo"], rp["hi"], i0, end) if v["ok"]]

    P = K.AU.A.P; proxy = SimpleNamespace(**vars(Q)); proxy.answer = answer                  # v6 の帯を作る所(step_as_table)だけを入れ替える
    P.Q, K.stop_bars = proxy, bars
    try: o = K.kept(d, T, sg)
    finally: P.Q, K.stop_bars = Q, OLD_BARS
    rp = o["rp"]; V = []
    if rp is not None:
        v = rp["v6"]
        if o["again"] is not None: i0, bi = o["rev"][0], o["again"]["bi"]
        else: i0, bi = max(1, int(np.searchsorted(d.end["H1"], d.end[rp["tf"]][rp["a"]], "left"))), v["bi"]
        V = visits(d, T, sg, rp["lo"], rp["hi"], i0, bi)
        if o["again"] is None: assert sum(x["ok"] for x in V) == v["stops"], ("出入りの数が合わない", v["stops"])
    return o, V


def main():
    ids = M.rows(); S = pickle.loads(W.read_bytes()) if W.exists() else {}
    m1, _c, d = M.A3.A.load(); assert str(m1.t.max()) < "2024-02-01"
    t0 = time.time()
    for i, form, ts, side in ids:
        if i in S: continue
        if time.time() - t0 > 40: break
        T = np.datetime64(ts, "ns"); sg = 1 if side == "買い" else -1; o, V = turned(d, T, sg)
        S[i] = dict(id=i, K36_turn=K.table_word(o["kept"]), reason_turn=o["reason"], 出入り_全部=len(V), 出入り_数えた=sum(x["ok"] for x in V),
                    通り抜けた=sum(x["why"] == "通り抜けた" for x in V), 来た側が逆=sum(x["why"] == "来た側が逆" for x in V), 決まっていない=sum(x["why"] == "決まっていない" for x in V),
                    数えた足の終わり=" ".join(str(d.end["H1"][x["at"]])[:16] for x in V if x["ok"])[-102:])
    W.write_bytes(pickle.dumps(S))
    print("済", len(S), "残り", len(ids) - len(S))
    if len(S) < len(ids): return
    old = M.rd("step_dv_k36held.csv.gz")
    R = old[["id", "形", "向き", "入る時刻_utc", "K36_kept", "K36_held"]].merge(pd.DataFrame(S.values()), on="id", how="left", validate="1:1")
    assert len(R) == len(ids) and R.K36_turn.notna().all()
    rng = np.random.RandomState(72); live = [x for x in ids if S[x[0]]["K36_turn"] != "×"]; rest = [x for x in ids if S[x[0]]["K36_turn"] == "×"]
    pick = [live[k] for k in rng.permutation(len(live))[:16]] + [rest[k] for k in rng.permutation(len(rest))[:4]]; bad = 0
    for i, _f, ts, side in pick:
        T = np.datetime64(ts, "ns"); sg = 1 if side == "買い" else -1; a, va = turned(d, T, sg); b, vb = turned(K.AU.O.cut(d, T), T, sg)
        bad += (a["kept"] != b["kept"]) or va != vb
    print("後の足を消す試し", len(pick), "行。違い", bad)
    head = "# 実験。観測専用 / READY通知不可 / 売買未使用。手順DV-K36。K36_turn(帯への1回の出入りで数える)。作り方 code/step_dv_k36turn.py。勝ち負けは書いていない。\n"
    (TAB / "step_dv_k36turn.csv.gz").write_bytes(gzip.compress((head + R.to_csv(index=False)).encode(), mtime=0))
    print(pd.crosstab([R.K36_kept, R.K36_held], R.K36_turn, margins=True).to_string())


if __name__ == "__main__":
    main()
