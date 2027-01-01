"""実験。観測専用 / 売買未使用。手順FO2。勝ち負けは読まない。入る時刻より後の足は使わない。
k42 = step_fo_cols に K42_main(K27_抜けた足から数える)を足し、三角の K42 の記録の列を数え直す。d1 = 決めた足の後に線の中へ戻ってまた抜けた三角。
k20 i n / k24 = 抜けた足を K27 にそろえた時の答え(直さない。数えるだけ)。table = tables/step_fo2_brk.csv。"""
import importlib.util, pickle, sys, time, shutil, re
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
S = Path("/tmp/claude-0/s/297670254253/scratchpad/fo2"); S.mkdir(parents=True, exist_ok=True)


def load(n, f):
    sp = importlib.util.spec_from_file_location(n, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


def k42():
    F = load("fo", "step_fo_cols.py"); old = S / "step_fo_cols_old.csv.gz"; tab = HERE / "tables/step_fo_cols.csv.gz"
    if not old.exists(): shutil.copy(tab, old)
    rd, pd = F.rd, F.pd
    X = pd.read_csv(old, comment="#", dtype=str, keep_default_na=False); Y = X.copy()
    assert (X[X.形 == "e2"].K42_数え始めの足.str[:16] == X[X.形 == "e2"].K27_抜けた足.str[:16]).all()
    d = F.F.load(F.BI.CACHE); M = rd("step_dw7_main.csv.gz")
    C = dict(tri=rd("step_cx2_trirows5.csv.gz").set_index("id"), dn4=rd("step_dn4_k27.csv.gz").set_index("id"), ck=rd("step_ck_items.csv.gz").set_index("id"))
    backs = pickle.loads((F.W / "back.pkl").read_bytes()); R = {r["id"]: r for r in M[M.形 != "e2"].to_dict("records")}
    for n, i in enumerate(X.id):
        if i not in R: continue
        o = F.k42(d, C, R[i], backs)
        for k, v in o.items(): Y.at[n, k] = str(v)
    Y["K42_main"] = Y.K42_作り直し
    F.put(Y, "step_fo_cols.csv.gz", "手順FO・FO2。K27_main(三角も線と同じ4つの材料)と、記録の列 K01・K42・K09。K42_main = K27_抜けた足から入るまでの確認の足(全行)。")
    Z = pd.read_csv(tab, comment="#", dtype=str, keep_default_na=False)
    print("行", len(Z), "| 変わった列と行数", {c: int((X[c] != Z[c]).sum()) for c in X.columns if (X[c] != Z[c]).any()}, "| 三角以外で変わった行", int(((X != Z[X.columns]).any(axis=1) & (X.形 == "e2")).sum()))
    for c in X.columns:
        if (X[c] != Z[c]).any(): print("  ", c, list(Z.id[X[c] != Z[c]]))
    t = Z[(Z.K42_今の答え != "") & (Z.K42_今の答え != Z.K42_main)]
    print("K42_今の答え→K42_main が違う行", len(t), [(r.id, r.組, r.K42_今の答え, r.K42_main) for r in t.itertuples()], "| 今の答えが空", int((Z.K42_今の答え == "").sum()))
    # 今の c の答えはどの足から数えた物か
    bl = rd("step_bl_tri.csv.gz").set_index("id")
    for head, col in (("c_break_t", bl.c_break_t),):
        bad = []
        for r in M[M.形 == "c"].to_dict("records"):
            T = F.ns(r["入る時刻_utc"][:16]); sg = 1 if r["向き"] == "買い" else -1; n5 = d.n_at("M5", T); i0 = d.n_at("M5", F.ns(col[r["id"]])) - 1
            got = any(F.BI.MI.confirm(b, sg) for b in F.I._m5(dict(d=d), i0, n5)) if i0 < n5 else False
            if (F.OK if got else F.NG) != C["ck"].at[r["id"], "K42"]: bad.append(r["id"])
        print("c の今の K42 と、", head, "から数えた答えの違い", len(bad), bad[:8])


def d1():
    D = load("fo2db", "step_db_tri.py"); read, A = D.CY.read, D.CY.A; rd = D.rd; np = D.np
    F = load("fo", "step_fo_cols.py"); d = F.F.load(F.BI.CACHE)
    bl = rd("step_bl_tri.csv.gz").set_index("id", drop=False); cf = rd("step_cx2_tri_confirmed.csv.gz").set_index("id"); M = rd("step_dw7_main.csv.gz").set_index("id")
    fd = rd("step_fd_cols.csv.gz").set_index("id"); t5 = rd("step_cx2_trirows5.csv.gz").set_index("id"); fo = rd("step_fo_cols.csv.gz").set_index("id")
    e5 = d.end["M5"]; Cl = d.arr["M5"][3]; a5 = d.X["atr"]["M5"]; got = []; jt = lambda i: str(e5[i])[5:16]
    for i in M.index[M.形 == "c_cf"]:
        y = bl.loc[i[:-3]]; sg = 1 if M.at[i, "向き"] == "買い" else -1; ln = D.line(d, y, "upper" if sg > 0 else "lower")
        ti = lambda k: d.n_at(y.tf, read.prev5(d, k)); over = lambda k: sg * (Cl[k] - float(D.at(ln, ti(k))))
        out = np.datetime64(fo.at[i, "K27_抜けた足"][:16], "ns"); T = np.datetime64(M.at[i, "入る時刻_utc"][:16], "ns")
        for k in range(int(np.searchsorted(e5, D.NS(y.found_t), "right")), int(np.searchsorted(e5, T, "right"))):
            if over(k) > 0 and over(k) >= read.BREAK_ATR * a5[k] - read.EPS: break
        else: continue
        if e5[k] >= out: continue
        io = int(np.searchsorted(e5, out)); inside = [q for q in range(k + 1, io) if over(q) <= 0]
        w28 = t5.at[i, "K28_why"]; m = re.search(r"外へ出た足(\d{4}-\d\d-\d\dT\d\d:\d\d)", w28)
        got.append(dict(id=i, 組=M.at[i, "組_合わせ"], 決めた足=jt(k), 中へ戻った本数=len(inside), また抜けた足=str(out)[5:16], 入る=str(T)[5:16], K28の文の外へ出た足=(m[1][5:] if m else fd.at[i, "k28_out_t"][5:16]),
                        K28の文の出どころ="trirows5" if m else "fd_cols の時刻", fd_決めた足=fd.at[i, "k28_dec_t"][5:16], K24の主=fd.at[i, "K24_main"], K24の文=fd.at[i, "K24_理由"][:25]))
    import pandas as pd
    G = pd.DataFrame(got); G.to_csv(S / "d1.csv", index=False)
    print(G.to_string(index=False))
    print("件数", len(G), G.組.value_counts().to_dict(), "| 中へ戻った足0本", int((G.中へ戻った本数 == 0).sum()), "| K28の文=また抜けた足", int((G.K28の文の外へ出た足 == G.また抜けた足).sum()), "| fd の決めた足>=また抜けた足", int((G.fd_決めた足 >= G.また抜けた足).sum()))


def k20(i_, n_):
    A = load("fo2k20t", "step_dq2_k20_tri.py"); T2 = A.T2; np = A.np; rd = A.rd; X = A.C(); M = rd("step_dw7_main.csv.gz").set_index("id")
    d4 = rd("step_dn4_k27.csv.gz").set_index("id"); p = S / f"k20_{i_}.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}; base = X.scene; t0 = time.time()
    ids = [i for i in M.index[M.形 != "e2"] if np.datetime64(d4.at[i, "抜けた足"][:16], "ns") != base(i)[2]]
    for i in ids[i_::n_]:
        if i in done: continue
        if time.time() - t0 > 40: break
        r = {}
        for key, brk in (("今", None), ("K27", np.datetime64(d4.at[i, "抜けた足"][:16], "ns"))):
            X.scene = base if brk is None else (lambda j, brk=brk: (*base(j)[:2], brk))
            try:
                q, _m = X.cands(i); got = T2.pick(q, "tf", ("ア", "イ", "両方")) or T2.pick(q, "tf", ("端の後だけ浅い",)); r[key] = "対象外" if not q else A.NG if got else A.OK
            except (KeyError, AssertionError, ValueError, IndexError) as e: r[key] = "分からない"
        done[i] = r; p.write_bytes(pickle.dumps(done))
    print("part", i_, len(done), "/", len(ids[i_::n_]))


def k24():
    Q = load("fo2k24", "step_cx2_trirows3.py"); C = Q.Ctx(); rd = Q.rd; M = rd("step_dw7_main.csv.gz"); bl = rd("step_bl_tri.csv.gz").set_index("id"); d4 = rd("step_dn4_k27.csv.gz").set_index("id")
    ck = rd("step_cz_k24_tri.csv.gz"); now = ck[ck.組 == "今の形"].set_index("id").K24_tri_main; got = {}
    R = [r for r in M[M.形 == "c"].to_dict("records") if r["入る時刻_utc"][:16] != d4.at[r["id"], "抜けた足"][:16]]
    for r in R:
        i = r["id"]; x = dict(id=i, 元のid=i, 向き=r["向き"], 入る時刻_utc=r["入る時刻_utc"])
        try: got[i] = C.k24(x, d4.at[i, "抜けた足"])["K24_sign2"]
        except Exception as e: got[i] = "作れない:" + type(e).__name__
    (S / "k24.pkl").write_bytes(pickle.dumps((now.to_dict(), got)))
    print("c で抜けた足が入る時刻より前", len(R), "| K27 から数えた K24", {v: list(got.values()).count(v) for v in set(got.values())}, "| 今と違う", [(i, now[i], v) for i, v in got.items() if now[i] != v])


if __name__ == "__main__":
    a = sys.argv[1:]
    dict(k42=k42, d1=d1, k24=k24, k20=lambda: k20(int(a[1]), int(a[2])))[a[0]]()
