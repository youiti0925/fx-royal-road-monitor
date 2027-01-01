"""実験。観測専用 / 売買未使用。手順CK の点検: 入る時刻より後の足を消して30行作り直し、45項目の答えが同じか。勝ち負けは計算しない。
python -B step_ck_check.py DIR  (DIR = step_ck_build.py part の出力)"""
import importlib.util
import pickle
import sys
import time
import queue
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sp = importlib.util.spec_from_file_location("ckb", HERE / "code/step_ck_build.py"); B = importlib.util.module_from_spec(sp); sp.loader.exec_module(B)
np, pd = B.np, B.pd
SEED = 20270115
NP = 1

# ---- 主の列の一覧(項目 -> 表, 列, 当てる行)。FIX_HISTORY の「主にする」と設計者の指示から。当てる行: all / line(線) / tri(三角)
MAIN = dict(K02=("step_cx2b_cols", "K02_fix", "all"), K03=("step_cx2b_cols", "K03_fix", "all"), K23=("step_cz_k23+step_cz_k23_add", "K23_entry", "all"),   # FIX 233
            K24=("step_cz_k24t", "K24_sign2", "line"), K25=("step_cx2b_cols", "K25_fix", "all"), K30=("step_dc2_cols", "K30_fix", "line"),          # FIX 248・指示, 244
            K33=("step_cx2_k33tri", "K33_tri", "tri"), K36=("step_cx2_k36", "K36_kept", "all"), K41=("step_cz_k41_entry", "K41_entry", "line"),      # FIX 238, 236
            K48=("step_dc2_cols", "K48_fix", "all"), K57=("step_dc_cols", "K57_fix", "all"))                                                  # FIX 248, 243
PRICE = "K05 K09 K10 K47 K49 K50 K52 K53 K54 K56".split()        # 入る値段・損切り・利確でも変わる項目


def check_main():
    rd = B.rd; X = rd("step_ck_items.csv.gz").set_index("id"); bad = {}
    cd = rd(B.IN_ROWS).set_index("id")
    sc = pd.concat([rd(f"items45_{p}.csv.gz")[["id", "time_utc"]] for p in ("halfyear", "2y_extra")] + [rd("step_bm3_items_tri.csv.gz")[["id", "time_utc"]]]).set_index("id").time_utc
    gap = {i for i in X.index if X.at[i, "入る時刻_utc"][:16] != sc[i][:16]}
    assert len(X) == len(cd) and set(X.index) == set(cd.index) and X.index.is_unique
    for k in B.ITEMS:
        ids = list(X.index)
        if k in MAIN:
            f, col, scope = MAIN[k]
            src = pd.concat([rd(x + ".csv.gz") for x in f.split("+")]).set_index("id")[col]
            ids = [i for i in X.index if scope == "all" or (scope == "tri") == (X.at[i, "形"] == "c")]
            d = [i for i in ids if X.at[i, k] != src.get(i, "")]
            if k == "K41": d = [i for i in d if i in src.index]       # 表に無い55行は CK の名前で判定
            # 説明できる違い: 表に無い・内訳が無い行で「まだ作っていない」
            d = [i for i in d if not (src.get(i, "") in ("", "内訳の表が無い") and (X.at[i, k] == "まだ作っていない" or (k in ("K30", "K48") and (TAB / "step_dc3_cols.csv.gz").exists())))]
            if k == "K24":                  # 三角: step_cz_k24_tri の今の形
                t3 = rd("step_cz_k24_tri.csv.gz"); t3 = t3[t3["組"] == "今の形"].set_index("id"); v = t3["K24_tri_main" if "K24_tri_main" in t3 else "K24_tri"]
                d += [i for i in X.index if X.at[i, "形"] == "c" and X.at[i, k] != v[i]]
            ids = [i for i in X.index if i not in set(ids)]
        else: d = []
        if k in ("K33", "K47", "K49", "K50"):     # 三角と同じ組の線の5行は入る時刻で作り直した(step_ck_k33pair.py)
            ids = [i for i in ids if i not in ("R0023", "R1745", "X1580", "X2743", "X5012")]
        if k == "K41":                          # 三角: 前の表の答えを「逆向きの名前だけなら×」に通した物(○→×だけが起きる)
            d += [i for i in ids if cd.at[i, "形"] == "c" and not (X.at[i, k] == cd.at[i, k] or (cd.at[i, k] == "○" and X.at[i, k] == "×"))]
            ids = [i for i in ids if cd.at[i, "形"] != "c"]
        if k not in PRICE and k != "K24":       # 一覧の外の行: 前の表と違ってよいのは、入る時刻が場面とずれる行だけ
            d += [i for i in ids if i not in gap and X.at[i, k] != cd.at[i, k]]
        if d: bad[k] = (len(d), d[:5])
    print("主の列の点検: 説明できない違い", bad if bad else "なし")
    assert not bad, bad


TAB = HERE / "tables"

# ---- 項目ごとの「まとめの決まり」と「決めた主の決まり」の表(rules DIR)----
REPL = dict(K02="CX-2B K02_fix", K03="CX-2B K03_fix", K05="BG2 K05_announced(発表後版)", K23="CZ K23_entry", K24="CZ K24_sign2(三角は K24_tri_main)", K25="CX-2B K25_fix",
            K30="DC2 K30_fix(三角は作り直しのまま)", K36="CX-2 K36_kept", K41="CZ K41_entry(逆向きの名前だけは×)", K48="DC2 K48_fix", K57="DC K57_fix")
LINES_ = dict(K02=120, K05=120, K06=132, K08=134, K01=135, K17=139, K15=140, K34=144, K13=154, K14=158, K20=159, K27=160, K42=161, K45=162, K22=168, K25=175, K36=190, K33=192, K38=198,
              K31=205, K30=208, K29=208, K40=210, K41=212, K23=217, K24=221, K43=225, K44=226, K10=352, K53=357, K54=352, K56=352, K57=352, K52=353, K09=364, K47=375, K48=375, K49=375, K50=375)


def rules(folder):
    rd = B.rd; full = B.load_done(folder, "all"); X = rd("step_ck_items.csv.gz").set_index("id")
    cd = rd(B.IN_ROWS).set_index("id"); cm = rd("step_cm_trades.csv.gz").set_index("id")
    sc = pd.concat([rd(f"items45_{p}.csv.gz")[["id", "time_utc"]] for p in ("halfyear", "2y_extra")]).set_index("id").time_utc
    gap0 = [i for i in cd.index if cd.at[i, "形"] != "c" and cd.at[i, "入る時刻_utc"][:16] == sc[i][:16] and i in cm.index]
    src = (HERE / "code/step_ck_build.py").read_text(encoding="utf-8").splitlines(); out = []
    for k in B.ITEMS:
        n = LINES_.get(k); n = n if n else 116
        if n != 116: assert f'"{k}"' in " ".join(src[n - 2:n + 1]) or k in ("K53", "K54", "K56", "K57", "K10", "K47", "K48", "K49", "K50"), (k, n)
        d = sum(str(full[i][0][k]) != cm.at[i, k] for i in gap0)
        d2 = sum(X.at[i, k] != cm.at[i, k] for i in gap0)
        if k in REPL: func, rule, same = f"step_ck_merge.py の差し替え(作り直しは step_ck_build.py:{n})", REPL[k], "同じ(決めた列をそのまま)"
        else:
            func, rule = f"step_ck_build.py:{n}", "CM(step_cm_trades)" + ("。K33・K38 は CL" if k in ("K33", "K38") else "")
            same = "同じ(ずれ0の行で差0)" if d == 0 else "違う"
        if k == "K38": rule, same = "CL K38_both2(次は BB の K38_entry)", "違う(isline(name) だけ。both2 を見ない)"
        if k == "K33": rule = "CL の K33(step_cl_build.py:130-139)。三角は K33_tri"; same = "違う可能性が高い(式が BM3 のまま。三角は K33_tri で同じ)"
        out.append(dict(項目=k, まとめで使った関数と行=func, 主の決まりの手順=rule, 同じか=same, ずれ0の行数=len(gap0), 作り直しと主の表の違う行=d, まとめと旧主の表CMの違う行=d2))
    T = pd.DataFrame(out); T.to_csv(TAB / "step_ck_rules.csv", index=False)
    print(T[["項目", "同じか", "作り直しと主の表の違う行", "まとめと旧主の表CMの違う行"]][(T["作り直しと主の表の違う行"] > 0) | (T["まとめと旧主の表CMの違う行"] > 0)].to_string(index=False))


if __name__ == "__main__" and sys.argv[1] == "rules":
    rules(sys.argv[2]); sys.exit()

if __name__ == "__main__" and sys.argv[1] == "main":
    check_main(); sys.exit()

if __name__ == "__main__":
    full = B.load_done(sys.argv[1], "all")
    for i, v in B.load_done(sys.argv[1], "price").items(): full[i][0].update(v[0])
    C = B.context(); B.prepare(C)
    m1, c = B.BI.S.load(B.BI.CACHE); mins = B.BX.R.minutes()
    lines = [i for i, f in zip(C["rows"].index, C["rows"]["形"]) if f != "c"]
    # 場面の時刻より後に入る行から選ぶ(同じ時刻の行だけでは点検にならない)
    late = [i for i in lines if C["rows"].at[i, "入る時刻_utc"][:16] != C["it"].at[i, "time_utc"]]
    pick = list(np.random.RandomState(SEED).choice(late, 30, replace=False))

    def work(k, n, q):
        bad, done = [], 0
        for i in pick[k::n]:
            T = pd.Timestamp(C["rows"].at[i, "入る時刻_utc"][:16])
            m2 = m1[m1.t < T].reset_index(drop=True); c2 = B.read.v5.C(m2, T); d2 = B.read.prep(c2)
            mm = mins[mins.t < T]; Bx = {tf: B.BX.R.bars(mm, tf) for tf in ("M5", "M15", "H1", "H4", "D")}
            X = dict(C, d=d2, c=c2, BR=B.IN3.load(T), B=Bx, dow={tf: B.BX.dow_series(Bx[tf], B.BX.WING[tf]) for tf in B.BX.WING},
                     yB=Bx, yP={tf: B.BY.C.pivots(Bx[tf], B.BY.C.WING[tf]) for tf in C["yP"]})
            B.F.context.c = c2
            t0 = time.time(); got = B.one_row(X, i, True)[0]; done += 1
            diff = [(k_, str(full[i][0][k_]), str(got.get(k_))) for k_ in B.ITEMS if k_ in full[i][0] and str(full[i][0][k_]) != str(got.get(k_))]
            if diff or len(got) != len(full[i][0]): bad.append((i, diff))
            print("行", k, done, i, "違う" if diff else "同じ", diff[:3], f"{time.time() - t0:.0f}秒", flush=True)
        q.put((done, bad))
    import multiprocessing as mp
    ctx = mp.get_context("fork"); q = ctx.Queue()
    P = [ctx.Process(target=work, args=(k, NP, q)) for k in range(NP)]
    for p in P: p.start()
    got = []
    while len(got) < len(P):
        try: got.append(q.get(timeout=30))
        except queue.Empty: assert any(p.is_alive() for p in P) or not q.empty(), ("子が落ちた", [p.exitcode for p in P])
    for p in P: p.join()
    print("後の足を消して作り直し", sum(g[0] for g in got), "違う行", sum(len(g[1]) for g in got), [b for g in got for b in g[1]])
