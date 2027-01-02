"""実験・観測専用。手順BI27(決め92・94): K27 の問 3「線の向こうの山谷」を、首を作った山谷(首の値段とちょうど同じ)を除き、消えた同値の山谷を足して数え直す。勝ち負けは読まない。
python -B code/step_bi27.py part i n 秒 / write   控え: scratchpad/bi_tie/"""
import contextlib, gzip, hashlib, importlib.util, io, pickle, sys, time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"; sys.path.insert(0, str(HERE / "code"))
W = Path("/tmp/claude-0/s/297670254253/scratchpad/bi_tie"); T0 = time.time()
import step_bi_tie_hook as HK
import numpy as np, pandas as pd
rd = lambda n: pd.read_csv(TAB / n, comment="#", dtype=str, keep_default_na=False)


def load():
    sp = importlib.util.spec_from_file_location("bi27_fr5", HERE / "code/step_fr5_brk.py"); F = importlib.util.module_from_spec(sp); sys.modules["bi27_fr5"] = F; sp.loader.exec_module(F)
    with contextlib.redirect_stdout(io.StringIO()):          # F.setup() のうち使う物だけ(足の幅の表などは読まない)
        F.D5.more(); src, it = F.D5.setup_targets(); C = dict(d=F.F.load(F.BI.CACHE), src=src, it=it, M=F.rd("step_dw7_main.csv.gz"), TR=F.FO.load_rows())
    assert max(str(e[-1])[:10] for e in C["d"].end.values()) <= "2024-02-01", "後のデータ"
    return F, C


# K27(この下の関数がこの項目を決める所か部品)
def one(F, C, x, M):
    """x = step_fr5_brk の行。-> 元の数え直し(base)・首の点なし・山谷を足した版。"""
    d = C["d"]; i = x["id"]; r = M[i]; sg = 1 if r["向き"] == "買い" else -1; brk = np.datetime64(x["抜けの始まり"][:16], "ns"); o = {"id": i}
    if x["形"] == "e2":
        y = C["it"].loc[i]; s = F.BI.setup(d, dict(src=C["src"][i], time_utc=y.time_utc, side=y.side)); tf = s["line_tf"]; typ = s["rep"].type
        ref = d.n_at(tf, brk - np.timedelta64(5, "m")); px = d.arr[tf][1 if sg > 0 else 2]
        for tie in (False, True):
            HK.ON["tie"] = tie
            lv, _A, near, other = F.BI.I.k27_cluster(s["xl"], s["e"], ref)
            if typ == "4":
                k = F.BI.S.pivot_i(d, s["rep"].tf, s["rep"].a_t); end = d.end[s["rep"].tf][k]; start = d.end[s["rep"].tf][k - 1]
                other = [q for q in near if not (start < d.end[tf][q] <= end)]
            rest = [q for q in other if abs(float(px[q]) - lv) > 5e-4] if typ in ("2", "3") else other
            o["t" if tie else "b"] = dict(old=len(other), new=len(rest))
        HK.ON["tie"] = False; o.update(typ=typ, tf=tf, lv=round(lv, 3))
    else:
        for tie in (False, True):
            HK.ON["tie"] = tie; dn = C["TR"]["dn4"]; now = dn.at[i, "抜けた足"]; dn.at[i, "抜けた足"] = x["抜けの始まり"]
            try: m = F.FO.k27_tri(d, C["TR"], r)
            finally: dn.at[i, "抜けた足"] = now
            n = int(m["K27_注文の山谷の数"]); o["t" if tie else "b"] = dict(old=n, new=n, order=m["K27_線の向こうに注文"], main=m["K27_main"])
        # 両端の点が除かれているか: 残った山谷に、端の足そのもの・端と同じ値段の山谷が無いか
        HK.ON["tie"] = True
        q = C["TR"]["bl"].loc[i.replace("_cf", "")]; tf = q.tf; k = "upper" if sg > 0 else "lower"; end = d.end[tf]
        ia, ib = (int(np.searchsorted(end, np.datetime64(q[f"{k}_{e}_t"], "ns"))) for e in "ab"); va, vb = float(q[f"{k}_a_px"]), float(q[f"{k}_b_px"])
        ln = (ia, va, ib, (vb - va) / (ib - ia), []); ref = d.n_at(tf, brk - np.timedelta64(5, "m")); px = d.arr[tf][1 if sg > 0 else 2]
        _lv, _A, near, other = F.BI.I.k27_cluster(dict(d=d, tf=tf, sg=sg), dict(ln=ln), ref)
        o.update(typ="三角", tf=tf, ends_in_other=len({ia, ib} & set(other)), same_px_end=sum(abs(float(px[j]) - v) < 5e-4 and abs(j - e) <= F.BI.read.WING[tf] for j in other for e, v in ((ia, va), (ib, vb))))
        HK.ON["tie"] = False
    return o


def wanted(x):
    """問 3 が変わり得る行だけ: 首の線(首の点を除く)・線の足が 1/4 時間(足した山谷)・三角。ほかの線の行は 5/15 分足の山谷だけを読むので変わらない(確かめに id の sha256 が 00〜07 の行も測る)。"""
    return x["形"] != "e2" or x["線の種類"] == "首" or x["K27の足"] in ("H1", "H4") or hashlib.sha256(x["id"].encode()).hexdigest()[:2] < "08"


def part(i, n, sec):
    F, C = load(); X = rd("step_fr5_brk.csv.gz"); M = {r["id"]: r for r in C["M"].to_dict("records")}
    p = W / f"k27_{i}.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}; R = [x for x in X.to_dict("records") if wanted(x)][i::n]; t0 = time.time()
    for k, x in enumerate(R):
        if x["id"] in done: continue
        if time.time() - t0 > sec: break
        done[x["id"]] = one(F, C, x, M)
        if len(done) % 25 == 0: p.write_bytes(pickle.dumps(done))
    p.write_bytes(pickle.dumps(done)); print("part", i, len(done), "/", len(R), f"{time.time() - T0:.0f}秒")


def write():
    X = rd("step_fr5_brk.csv.gz"); done = {}
    for p in W.glob("k27_*.pkl"): done.update(pickle.loads(p.read_bytes()))
    need = [x["id"] for x in X.to_dict("records") if wanted(x)]; assert set(need) <= set(done), ("まだ", len(need), len(done))
    cols = ["id", "形", "組", "線の種類", "K27の足", "K27_値幅の比", "K27_値幅が縮んだ", "K27_step10", "K27_線の向こうに注文", "K27_上の足と同じ向き", "K27_main", "K27_main_箱だけ動かす"]
    Y = X[cols].copy(); ox = lambda b: "○" if b else "×"; bad = []; tie = []; ends = []
    three = lambda r, q: ox((r["K27_step10"], r["K27_値幅が縮んだ"], q, r["K27_上の足と同じ向き"]) == ("○",) * 4)
    Y["前の_K27_線の向こうに注文"] = X["K27_線の向こうに注文"]; Y["前の_fr5_K27_main"] = X["K27_main"]
    assert all(three(r, r["K27_線の向こうに注文"]) == r["K27_main"] for r in X.to_dict("records")), "K27 の式が合わない"
    for k, r in X.iterrows():
        o = done.get(r["id"]); q = r["K27_線の向こうに注文"]; new = q
        if o is None: continue
        if r["形"] == "e2":
            assert o["b"]["old"] >= 0 and o["tf"] == r["K27の足"], (r["id"], o["tf"], r["K27の足"])
            if ox(o["b"]["old"]) != q: bad.append(r["id"])
            if o["b"] != o["t"]: tie.append(r["id"])
            new = ox(o["t"]["new"]); assert (r["線の種類"] == "首") == (o["typ"] in ("2", "3")), (r["id"], r["線の種類"], o["typ"])
        else:
            if o["b"]["order"] != q or o["b"]["main"] != r["K27_main"]: bad.append(r["id"])
            if o["b"] != o["t"]: tie.append(r["id"]); new = o["t"]["order"]
            ends.append((r["id"], o["ends_in_other"], o["same_px_end"]))
        Y.at[k, "K27_線の向こうに注文"] = new; Y.at[k, "K27_main"] = three(r, new)
    print("測った", len(done), "今の表を作り直せない", len(bad), bad[:8], "山谷を足して数が変わる", len(tie), tie[:8])
    print("三角", len(ends), "端の足が残る", sum(e[1] > 0 for e in ends), "端と同じ値段の近い足が残る", [e[0] for e in ends if e[2]])
    assert not bad
    Y["K27_注文_首の点なし"] = Y["K27_線の向こうに注文"]; Y["K27_main_首の点なし"] = Y["K27_main"]
    out = TAB / "step_bi27_cols.csv.gz"; assert not out.exists() and len(Y) == 2892
    head = "# 実験・観測専用 / 売買未使用。手順BI27(決め92・94)。step_fr5_brk の K27 の列の作り直し: 首の線の場面は首を作った山谷(首の値段と同じ)を問 3 から除く。前の値は 前の_ の列。_首の点なし は主の列と同じ物。code/step_bi27.py。勝ち負けは無い。\n"
    out.write_bytes(gzip.compress((head + Y.to_csv(index=False)).encode(), mtime=0))
    for nm, a, b in (("問3", "前の_K27_線の向こうに注文", "K27_線の向こうに注文"), ("K27", "前の_fr5_K27_main", "K27_main")):
        ch = Y[Y[a] != Y[b]]; print(nm, "変わる", len(ch), ch.groupby(["組", a, b]).size().to_dict())
        if nm == "K27": print(" 主", list(ch.id[ch["組"] == "主"]))
    D = Y[(Y["前の_K27_線の向こうに注文"] != Y["K27_線の向こうに注文"]) | (Y["前の_fr5_K27_main"] != Y.K27_main)]
    rows = [dict(id=r.id, 組=r.組, 項目="K27", 前=f"問3{r['前の_K27_線の向こうに注文']}・K27{r['前の_fr5_K27_main']}", 後=f"問3{r.K27_線の向こうに注文}・K27{r.K27_main}",
                 理由の数字=f"近い山谷 {done[r.id]['b']['old']} 個のうち首の値段 {done[r.id].get('lv')} でない物 {done[r.id]['t']['new']} 個") for _, r in D.iterrows()]
    pd.DataFrame(rows).to_csv(TAB / "step_bi27_diff.csv", index=False)
    me = pd.concat([pd.read_csv(f, dtype=str) for f in Path("/tmp/claude-0/s/297670254253/scratchpad/me20").glob("k27own_[0-3].csv")]).set_index("id")
    Z = Y.set_index("id"); mine = set(D.id[D["前の_K27_線の向こうに注文"] != D.K27_線の向こうに注文]); his = set(me.index[(me.q3 == "○") & (me.rest.astype(int) == 0)])
    mm = set(D.id[D["前の_fr5_K27_main"] != D.K27_main]); hm = {i for i in his if me.at[i, "K27"] == "○"}
    print("指示役の計算と照らす: 行", len(me), "問3 私", len(mine), "指示役", len(his), "違い", sorted(mine ^ his)[:10], "| K27 私", len(mm), "指示役", len(hm), "違い", sorted(mm ^ hm)[:10])


if __name__ == "__main__":
    if sys.argv[1] == "part": part(int(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4]))
    else: write()
