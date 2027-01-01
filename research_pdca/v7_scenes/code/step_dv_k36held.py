"""実験。観測専用 / READY通知不可 / 売買未使用。手順DV-K36。列 K36_held を足すだけ(前の答えは K36_kept に残す。ほかの表は書き換えない)。勝ち負けは読まない。
資料 CORE K36 "Horizontal support/resistance held twice or more"。今の止めの数え方(step_aq_table.answer の止め / step_cx2_k36.stop_bars)に 2 つだけ足す。新しい数字は無い:
 (ア) その足の前の1時間足の終値も帯の手前(買いなら帯の下、売りなら帯の上)= 下(上)から来た
 (イ) 次の1時間足の終値も帯の手前 = 通り抜けていない。次の足が入る時刻までに閉じていない止めは数えない
足りない足を外してから、今と同じ「3本以上あいたら別の1回」で数える(この順は AI の読み)。2回に足りなければ ×。帯の選び方は変えない。
組は tables/step_dy_group.csv.gz の 組_合わせ=主。1回は仕事40秒まで(途中から続く)。python -B step_dv_k36held.py  -> tables/step_dv_k36held.csv.gz, step_dv_k36held_band.csv"""
import gzip
import importlib.util
import pickle
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"
W = Path("/tmp/claude-0/s/297670254253/scratchpad/dv_k36held.pkl")


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


K = _load("dvh_k36", "step_cx2_k36.py"); A3 = _load("dvh_a3", "step_ba3_table.py")
np, pd, AS, EPS, read = K.np, K.pd, K.AS, K.EPS, K.read


def rd(f):
    return pd.read_csv(TAB / f, comment="#", dtype=str, keep_default_na=False)


def dedupe(ix):
    return [int(j) for k, j in enumerate(ix) if k == 0 or j - ix[k - 1] >= 3]


def held(d, T, sg):
    """-> dict(kept, held, now=今の止めの足, ok=数える止めの足, raw=今の数え方に当たる全部の足, rp, reason)"""
    o = K.kept(d, T, sg); rp = o["rp"]; kept = K.table_word(o["kept"])
    out = dict(kept=kept, held=kept, now=[], ok=[], raw=[], rp=rp, reason=o["reason"])
    if rp is None: return out
    v = rp["v6"]; tf, lo, hi = rp["tf"], rp["lo"], rp["hi"]; _o, h, l, c = d.arr["H1"]; n1 = d.n_at("H1", T)
    if o["reason"] == "抜け返された後、もう一度そろった":
        i0, end = o["rev"][0], min(o["again"]["bi"], n1)
    else:
        i0 = max(1, int(np.searchsorted(d.end["H1"], d.end[tf][rp["a"]], "left"))); end = n1 if v["bi"] is None else min(v["bi"], n1)
    near = lambda q: (q >= lo - K.Z - EPS) & (q <= hi + K.Z + EPS)
    q = (near(h[i0:end]) & (c[i0:end] < lo - EPS)) if sg > 0 else (near(l[i0:end]) & (c[i0:end] > hi + EPS))
    raw = [int(j) for j in np.flatnonzero(q) + i0]
    before = (lambda j: c[j] < lo - EPS) if sg > 0 else (lambda j: c[j] > hi + EPS)
    good = [j for j in raw if j >= 1 and j + 1 < n1 and before(j - 1) and before(j + 1)]
    out.update(raw=raw, now=dedupe(raw), ok=dedupe(good))
    if o["reason"] == "": assert len(out["now"]) == v["stops"], ("今の止めの数が合わない", len(out["now"]), v["stops"])
    if o["reason"] == "抜け返された後、もう一度そろった": assert out["now"] == o["again"]["stops"]
    if kept != "×" and len(out["ok"]) < 2: out["held"] = "×"
    return out


def rows():
    g = rd("step_dy_group.csv.gz"); g = g[g["組_合わせ"] == "主"]
    cy = rd("step_cy_trades.csv.gz").set_index("id"); tr = rd("step_cx2_trirows.csv.gz").set_index("id")
    out = []
    for r in g.itertuples():
        s = cy if r.id in cy.index else tr
        out.append((r.id, r.形, s.at[r.id, "入る時刻_utc"], s.at[r.id, "向き"]))
    return out


def main():
    ids = rows(); S = pickle.loads(W.read_bytes()) if W.exists() else {}
    todo = [x for x in ids if x[0] not in S]
    m1, _c, d = A3.A.load(); assert str(m1.t.max()) < "2024-02-01"
    if todo:
        t0 = time.time()
        for i, form, ts, side in todo:
            if time.time() - t0 > 40: break
            T = np.datetime64(ts, "ns"); sg = 1 if side == "買い" else -1; o = held(d, T, sg); rp = o["rp"]; P = d.arr["H1"][1 if sg > 0 else 2]
            diff = lambda ks: round(100 * abs(float(P[ks[-1]]) - float(P[ks[-2]])), 1) if len(ks) >= 2 else ""
            t = lambda ks: " ".join(str(d.end["H1"][k])[:16] for k in ks)
            S[i] = dict(id=i, 形=form, 向き=side, 入る時刻_utc=ts, K36_kept=o["kept"], K36_held=o["held"], reason=o["reason"],
                        帯の幅_pips="" if rp is None else round(100 * (rp["hi"] - rp["lo"]), 1), 帯の幅_ATR本="" if rp is None else round((rp["hi"] - rp["lo"]) / rp["v6"]["atr1"], 2),
                        止め_今=len(o["now"]), 止め_held=len(o["ok"]), 直近2点の差_今=diff(o["now"]), 直近2点の差_held=diff(o["ok"]), 足の終わり_今=t(o["now"][-6:]), 足の終わり_held=t(o["ok"][-6:]))
        W.write_bytes(pickle.dumps(S))
    print("済", len(S), "残り", len(ids) - len(S))
    if len(S) < len(ids): return
    R = pd.DataFrame([S[x[0]] for x in ids])
    it = rd("step_ck_items.csv.gz").set_index("id"); both = R[R.id.isin(it.index)]
    print("行", len(R), "項目の表に行がある", len(both), "その K36 と違う", int((both.K36_kept.values != it.K36.reindex(both.id).values).sum()))
    # 後の足を消す試し 20 行(○・まだを中心に)
    live = [x for x in ids if S[x[0]]["K36_kept"] != "×"]; rest = [x for x in ids if S[x[0]]["K36_kept"] == "×"]
    rng = np.random.RandomState(71); pick = [live[k] for k in rng.permutation(len(live))[:16]] + [rest[k] for k in rng.permutation(len(rest))[:4]]
    bad = 0
    for i, _f, ts, side in pick:
        T = np.datetime64(ts, "ns"); sg = 1 if side == "買い" else -1; a = held(d, T, sg); b = held(K.AU.O.cut(d, T), T, sg)
        bad += any(a[k] != b[k] for k in ("kept", "held", "ok", "now"))
    print("後の足を消す試し", len(pick), "行。違い", bad)
    head = "# 実験。観測専用 / READY通知不可 / 売買未使用。手順DV-K36。K36_held(下から来て押し返された足だけ数える。前の答えは K36_kept)。作り方 code/step_dv_k36held.py。勝ち負けは書いていない。\n"
    (TAB / "step_dv_k36held.csv.gz").write_bytes(gzip.compress((head + R.to_csv(index=False)).encode(), mtime=0))
    print(pd.crosstab(R.K36_kept, R.K36_held, margins=True).to_string())
    out = []
    for col, group in (("K36_kept", "今(K36_kept)"), ("K36_held", "直し(K36_held)")):
        suf = "今" if col == "K36_kept" else "held"
        for a in ("○", "まだ", "×"):
            q = R[R[col] == a]
            for c, word in (("帯の幅_pips", "帯の幅pips"), ("帯の幅_ATR本", "帯の幅(1時間足ATRの本数)"), (f"直近2点の差_{suf}", "直近2点の差pips")):
                x = pd.to_numeric(q[c], errors="coerce").dropna()
                out.append(dict(列=group, 答え=a, 数=word, 行=len(q), 値のある行=len(x), 真ん中=round(float(x.median()), 2), 上から1割=round(float(x.quantile(.9)), 2)))
    O = pd.DataFrame(out); O.to_csv(TAB / "step_dv_k36held_band.csv", index=False); print(O.to_string(index=False))


if __name__ == "__main__":
    main()
