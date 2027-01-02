"""実験。観測専用 / READY通知不可 / 売買未使用。手順BD の3回目(D52): 今の値段が首・型の線の内側へ戻った行を別の列で × にする。
元の items.py と前の列は変えない。数字と決め方は AI の仮。その時刻より前の足だけ。勝ち負けは数えない。
python -B step_bd3_table.py [行数(時間を測る時)] -> tables/step_bd3_table.csv.gz"""
import gzip
import importlib.util
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


BM = _load("v7stepbdm3", HERE / "code/step_bd_more.py")
BD, G, S, read, np, pd, END, CACHE, TAB = BM.BD, BM.G, BM.S, BM.read, BM.np, BM.pd, BM.END, BM.CACHE, BM.TAB
EPS, TOL = 1e-9, 0.25
COLS = ("id time_utc side k33_now k33_now_why k33_now_tol b_now b_now_tol k30_now_h4 k29_now_h4 k30_now_h1 k29_now_h1 "
        "k30_now_tol_h4 k29_now_tol_h4 k30_now_tol_h1 k29_now_tol_h1").split()


def one(d, r):
    T = np.datetime64(r.time_utc, "ns"); sg = 1 if r.side == "買い" else -1
    now = BD.now_px(d, T); a15, a1 = BD.atr(d, "M15", T), BD.atr(d, "H1", T)
    assert f"{now:.3f}" == r.now
    o = dict(id=r.id, time_utc=r.time_utc, side=r.side, k33_now=r.K33, k33_now_why="", k33_now_tol=r.K33)
    ok = lambda beyond, tol: beyond >= -(TOL * a15 if tol else 0.0) - EPS      # beyond = 線より入る向きに何pips先か(負=内側)
    b = {False: None, True: None}                                               # 残る B の線の値段
    neck = line = None
    if r.K33 == "○":
        n = read.necks(d, T, r.tf)["bottoms" if sg > 0 else "tops"]; neck = n["neck_px"]; assert abs(neck - float(r.B_lo)) < 6e-4
        beyond = 100 * sg * (now - neck)
        for tol in (False, True):
            if ok(beyond, tol): b[tol] = neck
        if not ok(beyond, False): o.update(k33_now="×", k33_now_why=f"首の内側へ {-beyond:.1f} pips 戻った")
        if not ok(beyond, True): o["k33_now_tol"] = "×"
    if r.B == "○" and (r.K33 != "○" or b[False] is None or b[True] is None):
        e, _name = BM.pattern_line(d, T, sg, r.tf)
        if r.K33 != "○": assert e is not None and abs(e["now_px"] - float(r.B_lo)) < 6e-4
        if e is not None:
            line = e["now_px"]
            for tol in (False, True):
                if b[tol] is None and ok(100 * sg * (now - line), tol): b[tol] = line
    for tol, suf in ((False, ""), (True, "_tol")):
        o["b_now" + suf] = "○" if b[tol] is not None else (r.B if r.B != "○" else "×")
        for w in ("h4", "h1"):
            who = set(getattr(r, f"who_{w}_h1")) - {"B"}
            if b[tol] is not None:
                px = round(b[tol], 3) if r.K33 == "○" and b[tol] != neck else float(r.B_lo)     # 前の表と同じ値(3桁)で近さを測る
                if 100 * abs(now - px) <= a1 + EPS: who.add("B")
            o[f"k30_now{suf}_{w}"] = len(who); o[f"k29_now{suf}_{w}"] = "○" if len(who) == 3 else "×"
    return o


HEAD = ("# 実験。観測専用 / READY通知不可 / 売買未使用。手順BD 3回目(D52)。前の表の列は変えていない。決め方は全部 AI の仮。\n"
        "# k33_now=K33○のうち直前の5分足の終値が首の内側なら×。ほかは前の答え。_tol=内側でも15分足ATRの0.25倍以内なら○のまま、の案。\n"
        "# b_now=B(首か型の線)を同じ決まりで。首が×でも型の線の抜けが○で今が線の外側なら○(距離はその線まで)。\n"
        "# k30_now/k29_now=その B で数え直し(A・C は前の数え方のまま。近さは1時間足ATR1つ以内)。h4=4時間足の波、h1=1時間足の波。\n")


if __name__ == "__main__":
    m1, c = S.load(CACHE); assert str(m1.t.max()) < END; d = read.prep(c)
    X = G.read_tab(TAB / "step_bd_table2.csv.gz"); assert X.time_utc.max() < END and X.id.is_unique
    rows = list(X.itertuples()); start = time.time()
    if len(sys.argv) > 1:
        for r in rows[::len(rows) // int(sys.argv[1])]: one(d, r)
        print(time.time() - start, "秒"); sys.exit()
    out = [one(d, r) for r in rows]
    R = pd.DataFrame(out)[COLS]; assert len(R) == 9585
    (TAB / "step_bd3_table.csv.gz").write_bytes(gzip.compress((HEAD + R.to_csv(index=False)).encode(), mtime=0))
    same = ~((X.K33 == "○") & (R.k33_now == "×"))                                      # 首が×にならない行は、前の数と同じはず
    for w in ("h4", "h1"): assert (R[f"k30_now_{w}"][same] == X[f"K30_{w}_h1"][same].astype(int)).all() and (R[f"k29_now_{w}"][same] == X[f"K29_{w}_h1"][same]).all(), w
    chg = np.flatnonzero((X.K33 == "○") & (R.k33_now == "×")); ln = np.flatnonzero((X.B == "○") & (X.K33 != "○"))
    pick = [int(i) for s, pool, k in ((31, np.arange(len(rows)), 10), (32, chg, 10), (33, ln, 10)) for i in np.random.default_rng(s).choice(pool, k, replace=False)]
    for i in pick:
        T = np.datetime64(rows[i].time_utc, "ns"); assert one(BD.cut(d, T), rows[i]) == out[i], ("先の足を使っている", rows[i].id)
    print("cut", len(pick), "一致", round(time.time() - start), "秒")
    k33 = X.K33 == "○"
    print("K33○", int(k33.sum()), "-> k33_now○", int((R.k33_now == "○").sum()), "×に", len(chg), "tol ○", int((R.k33_now_tol == "○").sum()), "tol ×に", int((k33 & (R.k33_now_tol == "×")).sum()))
    for s in ("", "_tol"):
        v = R["b_now" + s]; print("B○", int((X.B == "○").sum()), "-> b_now" + s, int((v == "○").sum()), "首×だが線で○", int((k33 & (R["k33_now" + s] == "×") & (v == "○")).sum()), "線の行で×に", int(((X.B == "○") & ~k33 & (v != "○")).sum()))
        for w in ("h4", "h1"):
            old29 = X[f"K29_{w}_h1"] == "○"; new29 = R[f"k29_now{s}_{w}"] == "○"
            print(w + s, "K29", int(old29.sum()), "->", int(new29.sum()), "K30>=2", int((X[f"K30_{w}_h1"].astype(int) >= 2).sum()), "->", int((R[f"k30_now{s}_{w}"] >= 2).sum()),
                  "消えた", list(X.id[old29 & ~new29]), "増えた", list(X.id[~old29 & new29]))
