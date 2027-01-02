"""実験。観測専用 / READY通知不可 / 売買未使用。手順BM2 の材料。勝ち負けは計算しない。時刻より後の足は使わない。
python -B step_bm2_inputs.py tri DIR i n   … 三角の抜け 397 に、直した列を同じ決まりで付ける -> DIR/tri_{i}of{n}.pkl
python -B step_bm2_inputs.py cut DIR i n   … 三角30行で後の足を消して作り直し
python -B step_bm2_inputs.py k41 DIR i n   … 9,585 行の「今の5分足」の名前(K41 の前の決まり) -> DIR/k41_{i}of{n}.pkl"""
import gzip
import importlib.util
import pickle
import sys
import time
from pathlib import Path
from types import SimpleNamespace
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
TAB = HERE / "tables"


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


def k41_part(folder, i, n):
    BI = _load("bm2bi", HERE / "code/step_bi_table.py")
    d = BI.F.load(BI.CACHE); I = BI.I; np = BI.np; out = {}; t0 = time.time()
    rows = BI.pd.read_csv(TAB / "step_bi_table.csv.gz", comment="#", dtype=str, keep_default_na=False, usecols=["id", "time_utc", "side"]).to_dict("records")[i::n]
    for r in rows:
        sg = 1 if r["side"] == "買い" else -1
        x = dict(d=d, sg=sg, tf="M5", R=dict(T=r["time_utc"] + ":00"))
        k = I._last5(x)
        out[r["id"]] = dict(K41_now5=I.yn(bool(k["names"])), name=I.cname(k) if k["names"] else "どれでもない", t=str(np.datetime64(k["time"], "m")))
    (Path(folder) / f"k41_{i}of{n}.pkl").write_bytes(pickle.dumps(out)); print(len(out), f"{time.time() - t0:.0f}秒")


def tri_part(folder, i, n, cut=False):
    T2 = _load("bm2items2", HERE / "code/step_bn_items2.py"); N1 = T2.N1
    Q3 = _load("bm2bi3", HERE / "code/step_bi3_table.py"); Q2, BI = Q3.Q, Q3.B
    K14 = _load("bm2bt", HERE / "code/step_bt_k14.py")
    KB = _load("bm2bs", HERE / "code/step_bs_k40.py")
    BR = _load("bm2br", HERE / "code/step_br_check.py")
    read, np, pd, I = BI.read, BI.np, BI.pd, BI.I
    m1, c, d = N1.A.load(); R = N1.tri_rows(); order = N1.tris(d)
    run1 = pd.read_csv(TAB / "step_bn_items.csv.gz", comment="#", dtype=str, keep_default_na=False).set_index("id")
    LINES = {}
    for M in (Q3.M, KB.M):
        orig = M.row_line
        M.row_line = lambda d_, T_, r, sg, orig=orig: (LINES[r.line_id], "型の線", r.tf) if getattr(r, "line_id", None) in LINES else orig(d_, T_, r, sg)
    minutes = BR.minutes(); H1, H4 = BR.bars(minutes, "H1"), BR.bars(minutes, "H4"); H4["w"] = BR.wilder(H4)

    def one(d, H1, H4, idx):
        y = R.iloc[idx].to_dict(); tid = y["id"]
        t = y["c_break_t"]; Tm = np.datetime64(t, "ns"); side = "買い" if y["c_side"] == "上" else "売り"; sg = 1 if side == "買い" else -1
        g = order[int(tid[2:]) - 1][1]; e, _N = N1.line_entry(d, Tm, g, sg); LINES[tid] = e
        b = run1.loc[tid].to_dict(); tf = b["tf"]; ltf = y["tf"]; o = dict(id=tid, time_utc=t, side=side, tf=tf)
        # K06: step_br_check.diagnose と同じ式
        nh = BR.n_at(H1, Tm); last = H1["end"][nh - 1]; a = int(np.searchsorted(H1["end"], last - np.timedelta64(24, "h"), "right"))
        A = H4["w"][BR.n_at(H4, last - np.timedelta64(24, "h")) - 1]; hh, ll = H1["h"][a:nh], H1["l"][a:nh]
        df = np.maximum.accumulate(hh) - ll; ri = hh - np.minimum.accumulate(ll); fall, rise = float(df.max()), float(ri.max())
        jf, jr = int(df.argmax()), int(ri.argmax()); state = "なし" if max(fall, rise) < 3 * A else "急落" if fall >= rise else "急騰"
        if state != "なし" and jf == int(hh[:jf + 1].argmax()) == int(ll[:jr + 1].argmin()) == jr: state = "急落" if H1["c"][a + jf] < H1["o"][a + jf] else "急騰"
        hit = sg > 0 and state == "急騰" and fall >= 3 * A and jf > jr
        o["K06_fix_after_rise_only"] = "×" if hit else b["K06_now"]
        o.update(K14.row(d, dict(id=tid, time_utc=t, side=side, tf=tf, **{f"k14_{k}_held": b[f"k14_{k}_held"] for k in ("m5", "scene", "h4", "d")})))
        rep = next(pd.DataFrame([dict(time_utc=t, side=side, line_id=tid, type="1", tf=ltf, line_px=float(y["c_line_px"]))]).itertuples(index=False))
        ranked = Q3.M.ranked
        Q3.M.ranked = lambda *a_, **k_: [rep]
        o.update(Q3.k20(d, Tm, tf, sg, "1", None))
        Q3.M.ranked = ranked
        L = read.slants(d, Tm, tf); q = read.pattern(d, Tm, tf); read.add_pattern_lines(d, Tm, tf, L, q); Nk = read.necks(d, Tm, tf)
        o.update(Q2.k22(d, Tm, tf, L, Nk))
        s31 = Q2.k31(d, Tm, sg, b["k31B_depth"]); o.update(s31)
        o.update(Q3.k31(d, Tm, sg, dict(b, **{k: str(v) for k, v in s31.items()})))
        # K40: step_bs_k40.one に三角の線を渡す
        fake_f, fake_m = KB.F, KB.M
        KB.F = SimpleNamespace(context=SimpleNamespace(targets=dict(tri={(t, side): None})))
        KB.M = SimpleNamespace(ranked=lambda *a_, **k_: [rep], row_line=fake_m.row_line, CLS=fake_m.CLS, RANK=fake_m.RANK)
        o.update({k: v for k, v in KB.one(d, dict(id=tid, src="tri", time_utc=t, side=side)).items() if k.startswith("K40_")})
        KB.F, KB.M = fake_f, fake_m
        x = dict(d=d, sg=sg, tf="M5", R=dict(T=t + ":00")); k5 = I._last5(x)
        o.update(K41_now5=I.yn(bool(k5["names"])), k41_name=I.cname(k5) if k5["names"] else "どれでもない", k41_t=str(np.datetime64(k5["time"], "m")))
        o["facts"] = T2.facts_of(d, t, sg, tf)
        o["run1"] = {k: b[k] for k in ("k30B_n", "k30A_n", "k31B_reach50", "k31A_reach50", "k45_state_verdict", "K01_agree", "k38_name")}
        return o
    t0 = time.time()
    if cut:                                                   # 後の1分足を消して作り直し30行
        full = {}
        for f in Path(folder).glob("tri_*of2.pkl"): full.update(pickle.loads(f.read_bytes()))
        bad = []; todo = [int((j + .5) * len(R) / 30) for j in range(30)][i::n]
        for idx in todo:
            y = R.iloc[idx].to_dict(); t = pd.Timestamp(y["c_break_t"])
            c2 = read.v5.C(m1[m1.t < t].reset_index(drop=True), t); d2 = read.prep(c2)
            mm = minutes[minutes.t < t]; h1, h4 = BR.bars(mm, "H1"), BR.bars(mm, "H4"); h4["w"] = BR.wilder(h4)
            got = one(d2, h1, h4, idx); want = full[y["id"]]
            diff = [k for k in want if pickle.dumps(want[k]) != pickle.dumps(got[k]) and str(want[k]) != str(got[k])]
            if diff: bad.append((y["id"], diff))
            print(y["id"], "違い" if diff else "同じ", diff, flush=True)
        print("確かめた", len(todo), "違う行", len(bad), flush=True); return
    path = Path(folder) / f"tri_{i}of{n}.pkl"; out = pickle.loads(path.read_bytes()) if path.exists() else {}
    for idx in range(len(R))[i::n]:
        tid = R.id.iat[idx]
        if tid in out: continue
        out[tid] = one(d, H1, H4, idx); path.write_bytes(pickle.dumps(out))
    print(len(out), f"{time.time() - t0:.0f}秒", flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "cut": tri_part(sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), cut=True)
    else: (k41_part if sys.argv[1] == "k41" else tri_part)(sys.argv[2], int(sys.argv[3]), int(sys.argv[4]))
