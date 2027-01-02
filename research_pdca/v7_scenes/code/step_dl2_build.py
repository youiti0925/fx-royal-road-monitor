"""実験。観測専用 / READY通知不可 / 売買未使用。手順DL2: 保存されていない内訳を、数える表の入る時刻で、まとめ(手順CK)と同じ関数を呼んで作る。勝ち負けは読まない・計算しない。
python -B code/step_dl2_build.py          1本で最後まで。20行ごとに保存し、止めても続きから。DL2_SEC=秒 で区切れる(終了コード3=残り)。
途中の保存は /tmp/claude-0/s/297670254253/scratchpad/dl2/(入る時刻・値段・損切り・利確が変わった行だけ走り直す)。"""
import ast, importlib.util, io, os, pickle, sys, time, traceback
from pathlib import Path
sys.dont_write_bytecode = True
T0 = time.time()
HERE = Path(__file__).resolve().parents[1]
SCR = Path("/tmp/claude-0/s/297670254253/scratchpad"); WORK = SCR / "dl2"; CK = SCR / "ckcv"; TRIW = SCR / "trirows"
LIMIT = float(os.environ.get("DL2_SEC", "1e9"))        # 読み込みだけで1分を超える時があるので、ふだんは区切らず1本で走り、20行ごとに保存
os.environ.pop("CK_ROWS", None)


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


ph = lambda s_: print(f"{s_} {time.time() - T0:.0f}秒", flush=True)
B = _load("dlckb", "step_ck_build.py"); ph("関数の読み込み")
np, pd, rd, OK, NG, NA, UNK = B.np, B.pd, B.rd, B.OK, B.NG, B.NA, B.UNK
M3, B2, TB, N2, M, BI, BI2, BT, read = B.M3, B.B2, B.TB, B.N2, B.M, B.BI, B.BI2, B.BT, B.read
EIGHT = ("上の足の向き", "ダウの形", "支え・抵抗", "型", "ローソク足", "指標", "ファンダ", "損切りの位置")
UP = dict(M5="M15", M15="H1", H1="H4", H4="D", D="W", W="W")
strs = lambda rows: pd.read_csv(io.StringIO(pd.DataFrame(rows).to_csv(index=False)), dtype=str, keep_default_na=False)
pk = lambda p: pickle.loads(p.read_bytes())

ROWS = rd("step_cy_trades.csv.gz").set_index("id", drop=False)
CF = rd("step_cx2_trirows.csv.gz").set_index("id", drop=False)
jobs = [("line", i) for i in ROWS.index[ROWS["形"] != "c"]] + [("tri", i) for i in ROWS.index[ROWS["形"] == "c"]] + [("cf", i) for i in CF.index]
def sig(m, i):
    r = CF.loc[i] if m == "cf" else ROWS.loc[i]
    return (r["入る時刻_utc"][:16], r["入る値段"], r["損切り"], r["利確"])
WORK.mkdir(parents=True, exist_ok=True)
done = {}
for p in sorted(WORK.glob("c_*.pkl"), key=lambda p: p.stat().st_mtime): done.update(pk(p))
todo = [(m, i) for m, i in jobs if (m, i) not in done or done[(m, i)]["_sig"] != sig(m, i)]

# ---- 足りない分を作る ----
def rss():
    return int([l for l in open("/proc/self/status") if l.startswith("VmRSS")][0].split()[1]) // 1024


def light():
    """step_ck_build.context() のうち、price_stage・_k09・三角の式が読むものだけ(2GB の上限のため。B・dow・BR・der・own・ba・t10 は読まない)。"""
    F, BI_ = B.F, B.BI; C = {}
    C["d"] = F.load(BI_.CACHE); F.targets_all(); C["c"] = F.context.c; ph(f"足 {rss()}MB")
    C["src"] = dict(zip(F.both().id, F.both().src))
    C["old"] = rd(B.IN_LINE).set_index("id")
    C["it"] = pd.concat([rd(f"items45_{p}.csv.gz") for p in ("halfyear", "2y_extra")]).set_index("id")
    C["rows"] = rd(B.IN_ROWS).set_index("id")
    C["news"] = B.N1.news(); C["ev"] = B.BB3.N.load(); ph(f"線と指標 {rss()}MB")
    C["yB"], C["yP"] = B.BY.load()[:2]; ph(f"K09 の足 {rss()}MB")
    C["ba3"] = pd.concat([rd(f"step_ba3_{p}.csv.gz") for p in ("halfyear", "2y_extra")]).set_index("id")
    C["override"], C["override_mat"] = {}, {}
    C["swing"] = {r.id: r.swing_px for r in rd("step_cv_stops.csv.gz").itertuples()} if B.IN_ROWS.startswith(("step_cv", "step_cy")) else None
    return C


if todo:
    C = light(); ph("表の読み込み"); B.prepare(C); d = C["d"]; ph("準備")
    C["override"] = {"K36": rd("step_cx2_k36.csv.gz").set_index("id").K36_kept}          # step_ck_ov.py と同じ差し替え
    FA = _load("dlcgfa", "step_cg_facts.py"); CZ = _load("dlczk", "step_cz_k23.py")
    got = {}                                                                             # まとめが使う関数の途中の値を控える(中身は変えない)
    def keep(obj, name, key):
        f = getattr(obj, name)
        def w(*a, **k):
            r = f(*a, **k); got[key] = (a, r); return r
        setattr(obj, name, w); return f
    keep(B.BY, "answer", "k09"); keep(M3, "recompute", "re"); keep(N2, "money", "money"); keep(M, "flat", "old"); keep(B, "_k09", "k09f")

    def feet(o, T, T_s, sg, tf, stf, src_id):
        """K14(4つの足)・K22(線の種類ごと)・三つの山底・K13 の言葉(step_ck_build.run_line と同じ呼び方)。"""
        rec = dict(id=src_id, time_utc=T_s, side="買い" if sg > 0 else "売り", tf=tf)
        for k, f in (("m5", "M5"), ("scene", stf), ("h4", "H4"), ("d", "D")):
            g = BI.pull_tf(d, T, f, sg); rec[f"k14_{k}_px"] = "" if g is None else str(round(g[0], 3)); rec[f"k14_{k}_held"] = UNK if g is None else BI.yn(not g[1])
        z = BT.row(d, rec)
        for k, jp in (("scene", "場面の足"), ("h4", "4時間"), ("d", "日")): o[f"K14_{jp}_崩れていない"] = z[f"k14_{k}_held_fix"]; o[f"K14_{jp}_値段"] = rec[f"k14_{k}_px"]
        q = read.pattern(d, T, stf); L = read.slants(d, T, stf); read.add_pattern_lines(d, T, stf, L, q); Nk = read.necks(d, T, stf)
        z = BI2.k22(d, T, stf, L, Nk)
        for k, jp in (("slant", "斜めの線"), ("horizontal", "水平の線"), ("neck", "首の線")): o[f"K22_{jp}_近い"] = z[f"k22_{k}_near_2"]; o[f"K22_{jp}_距離_5分ATR"] = str(z[f"k22_{k}_dist_atr5"])
        te = FA.triple(d, T, tf, -sg)
        o["K38_三つの型"] = te["name"] if te else ""
        o["K38_三つの型_はっきり"] = "" if not te else M3.yn(te["extreme"] == OK and te["broke"])
        o["K13_場の足"], o["K13_上の足"] = BI.k13(d, T, tf)[0], BI.k13(d, T, UP[tf])[0]; o["足_場"], o["足_上"] = tf, UP[tf]

    def nine(o):
        a, (v, items) = got["k09"]; c = a[0]
        o["K09_再"] = v; o["K09_届いた物"] = "|".join(g[0] for g in items); o["K09_値段"] = "|".join("" if g[1] is None else f"{g[1]:.3f}" for g in items)
        dw = c["f"].get("dwave")
        o["K09_日足の帯の中身"] = "" if not dw else " ".join(f"{k}={v}" for k, v in dw.items())

    def forty7(o):
        R = got["re"][1].iloc[0]
        for e in EIGHT: o[f"K47_{e}"] = str(R[f"K47_{e}"])
        for k in ("K47", "K48", "K49", "K50"): o[f"{k}_再"] = str(R[k])

    def tried(o, name, f):
        try: f()
        except Exception: o["_err"] = o.get("_err", "") + f"{name}: {traceback.format_exc().strip().splitlines()[-1][:160]};"

    # 線の行
    full, price, sp, ov = (B.load_done(CK, m) for m in ("all", "price", "sigprice", "ov"))
    B5, AU = CZ.mods(); recs = CZ.scene_rows(B5)
    c5 = B5.count5; calls = []
    def count5(*a):
        r = c5(*a); calls.append((a, r)); return r
    B5.count5 = count5

    @B.keyed(2)
    def line(C, i, T_s, o):
        row = C["rows"].loc[i]; px, stop, tp = float(row["入る値段"]), B.num(row["損切り"]), B.num(row["利確"])
        A = dict(full[i][0])
        if A.get("_sig") != B.sig(row): assert sp.get(i) == B.sig(row), "price の保存が古い"; A.update(price[i][0])
        side = C["it"].loc[i].side; sg = 1 if side == "買い" else -1; T = np.datetime64(T_s, "ns"); src = C["src"][i]
        B.price_stage(C, i, A, T_s, px, stop, tp, row.to_dict() if row["倍率"] else None)      # まとめと同じ計算(K09・K10・K47〜K50)
        tf = got["old"][1].iloc[0].to_dict()["tf"]
        nine(o); forty7(o); o["K10_足"] = tf
        s = BI.setup(d, dict(src=src, time_utc=T_s, side=side)); x, xl, srep, stf = s["x"], s["xl"], s["rep"], s["tf"]
        o["線の種類_番号"] = str(srep.type)
        mm = got["money"][1]; o["K53_今の線"], o["K53_5分ATR_pips"] = str(mm["line_now"]), str(mm["atr_m5_pips"])
        tried(o, "feet", lambda: feet(o, T, T_s, sg, tf, stf, i))
        def k31band():                                                                   # K09 の戻りの帯(K31 C)の値段。step_ck_build.run_line の K31 と同じ呼び方
            bb = BI.k31_split(x, x["R"]["wave"]["H4"], "k31B"); z = BI2.k31(d, T, sg, str(bb["k31B_depth"]))
            if z["k31C_start_px"] != "":
                a_, e_ = float(z["k31C_start_px"]), float(z["k31C_end_px"]); o["K31C_帯"] = "{:.3f}〜{:.3f}".format(*sorted((e_ + .5 * (a_ - e_), e_ + .618 * (a_ - e_))))
        tried(o, "k31band", k31band)
        def k23():
            calls.clear(); z = CZ.one(B5, AU, d, recs[i], T_s, px, sg)
            o["K23_再"] = z["K23_entry"]; L = [(a, r) for a, r in calls]
            keys = [k for k in ("a", "d") if z[f"{k}_n"] != ""]
            assert len(keys) == len(L)
            for k, (a, (oo, info)) in zip(keys, L):
                _d, TT, tf_, lv, lt, sg_, stf_ = a
                s4 = B5.I.score4(d, TT, tf_, lv); m = B5.N.measure(d, TT, tf_, lv, sg_, lt); ball, _ = B5.T3.breaks_all(d, tf_, lv, m["C"])
                four = [bool(s4["f"][0]), len(info[("1", "k05")][0]) >= 3, bool(s4["f"][2]), bool(ball < 3)]
                assert sum(four) == oo["n_1_k05"]
                jp = "場面の線" if k == "a" else "役割の帯"
                for nm, v in zip(("上の足で引ける", "止め3回以上", "キリ番", "抜け3回未満"), four): o[f"K23_{jp}_{nm}"] = M3.yn(v)
                o[f"K23_{jp}_数"] = str(oo["n_1_k05"])
            o["K23_役割の帯が近い"] = str(bool(z["near"]))
        tried(o, "K23", k23)
        def k27():
            z = BI.k27_cols(d, s, srep.time_utc)
            o["K27_ため"], o["K27_損切りがたまる"], o["K27_上の足と同じ向き"] = z["k27_squeeze_10"], z["k27_stops_other"], z["k27_dir_brk"]
        tried(o, "K27", k27)
        def k42():
            z = BI.k42_since(xl, srep.time_utc); o["K42_実体_ATR"] = str(z["k42_max_body_atr"]); o["K42_再"] = z["k42_from_break_1atr"]; o["K42_ATR2以上"] = z["k42_from_break_2atr"]
        tried(o, "K42", k42)
        def k43():
            R_, ev = C["ev"]; br = C["bbr"][i]; key = ev[(br.lk, br.side, br.brk_t)]
            a2 = B.BB3.N.columns(d, key, T_s, tf)[0]; a3 = B.BB3.columns(d, key, T_s, tf)[0]
            o.update(K43_入り方=a2["entry_strategy"], K43_回数=str(a2["k43_returns"]), K43_回数が1か2=a2["k43_returns_ok"], K43_深さ_ATR=str(a3["k43_depth_atr_movepre_scene"]), K43_深さが範囲内=a3["k43_depth_ok_movepre_scene"])
        tried(o, "K43", k43)

    # 三角の行(今の106)と、確かめ後の89
    src_ct = (HERE / "code/step_ck_tri.py").read_text()
    run_src = ast.get_source_segment(src_ct, next(n for n in ast.parse(src_ct).body if isinstance(n, ast.FunctionDef) and n.name == "run"))

    def tri_env(mode):
        if mode == "tri":
            bn, bn2 = rd("step_bn_items.csv.gz").set_index("id"), rd("step_bn_items2.csv.gz").set_index("id"); tfm = rd("step_bm3_items_tri.csv.gz").set_index("id").tf
        else:
            o5 = pk(TRIW / "s5_cf.pkl")
            bn, bn2 = strs(list(pk(TRIW / "s1_cf.pkl").values())).set_index("id"), strs(list(pk(TRIW / "s2_cf.pkl").values())).set_index("id")
            tfm = pd.Series({i: v["tf"] for i, v in o5.items()})
        g = dict(B=B, C=C, d=d, np=np, pd=pd, OK=OK, NG=NG, NA=NA, M3=M3, B2=B2, TB=TB, N2=N2, bn=bn, bn2=bn2, tfm=tfm)
        exec(run_src, g); return g
    ENV = {}
    K24 = rd("step_cz_k24_tri.csv.gz"); K24 = K24[K24["組"] == "確かめ後"]; brk = dict(zip(K24.id.str.replace("_cf", "", regex=False), K24.brk_t))

    def tri(mode, i, o):
        g = ENV.setdefault(mode, None) or ENV.__setitem__(mode, tri_env(mode)) or ENV[mode]
        r = (CF if mode == "cf" else ROWS).loc[i].to_dict(); base = i.replace("_cf", "")
        key = i if i in g["tfm"].index else base; T_s = r["入る時刻_utc"][:16]; T = np.datetime64(T_s, "ns"); sg = 1 if r["向き"] == "買い" else -1; tf = g["tfm"][key]
        g["run"](key, r, OK, r["K33"], r["K36"]); nine(o); forty7(o); o["K10_足"] = tf
        tried(o, "feet", lambda: feet(o, T, T_s, sg, tf, tf, key))
        b = g["bn2"].loc[key].to_dict(); o["K43_入り方"] = b.get("entry_strategy", "")
        o["_why"] = {k: b.get(k + "_why", "") for k in ("K10", "K27", "K42")}
        if mode == "cf":
            def k42():
                z = BI.k42_since(dict(d=d, sg=sg, R=dict(T=T_s + ":00")), brk[base]); o["K42_実体_ATR"] = str(z["k42_max_body_atr"]); o["K42_再"] = z["k42_from_break_1atr"]; o["K42_ATR2以上"] = z["k42_from_break_2atr"]
            tried(o, "K42", k42)

    if os.environ.get("DL2_TEST"): todo = [j for j in todo if j[0] == "line"][:3] + [j for j in todo if j[0] == "tri"][:2] + [j for j in todo if j[0] == "cf"][:2]
    ph(f"行を始める {rss()}MB")
    new = {}; run_id = time.time_ns(); n0 = time.time()
    for m, i in todo:
        if time.time() - T0 > LIMIT or (new and rss() > 1980): break          # 2GB の手前で止め、呼び直して続ける
        o = {"_sig": sig(m, i)}
        try:
            if m == "line": line(C, i, sig(m, i)[0], o)
            else: tri(m, i, o)
        except Exception: o["_err"] = o.get("_err", "") + "行: " + traceback.format_exc()[-500:]
        new[(m, i)] = o
        if len(new) % 20 == 0 or os.environ.get("DL2_TEST"): (WORK / f"c_{run_id}.pkl").write_bytes(pickle.dumps(new)); print(f"{len(new)}/{len(todo)} {time.time() - n0:.0f}秒", flush=True)
    (WORK / f"c_{run_id}.pkl").write_bytes(pickle.dumps(new))
    left = len(todo) - len(new)
    mem = [l for l in open("/proc/self/status") if l.startswith("VmHWM")][0].split()[1]
    print(f"済み {len(jobs) - left}/{len(jobs)} 今回 {len(new)}行 読み込み {n0 - T0:.0f}秒 全体 {time.time() - T0:.0f}秒 最大 {int(mem) // 1024}MB 失敗 {sum('_err' in o for o in new.values())}", flush=True)
    for k, o in new.items():
        if "_err" in o: print(" ", k, o["_err"][-300:]); break
    sys.exit(3 if left else 0)
print("全部済み。表は step_dl2_write.py")
