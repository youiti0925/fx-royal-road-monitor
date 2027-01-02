"""実験。観測専用 / READY通知不可 / 売買未使用。手順BN: 三角の終値の抜け(まとめて397)に、今の items45 の関数と、後で直した列のうち呼ぶだけで付く物を付ける。
項目の決まりは変えない。時刻は終値で抜けた足の終わり。行は消さない。勝ち負けは計算しない。
python -B step_bn_items.py part i n / merge / cut i n"""
import gzip
import importlib.util
import pickle
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


E = _load("v7bne", HERE / "code/step_bn_events.py")
T, A, read, np, pd, TAB = E.T, E.A, E.read, E.np, E.pd, E.TAB
BI = _load("v7bnbi", HERE / "code/step_bi_table.py")          # BH・BF2 の道具もここから
BH, F = BI.BH, BI.F
M, I = BI.M, BI.I
BF2 = _load("v7bnbf2", HERE / "code/step_bf2_table.py")
BF3 = _load("v7bnbf3", HERE / "code/step_bf3_table.py")
BF4 = _load("v7bnbf4", HERE / "code/step_bf4_table.py")
BF5 = _load("v7bnbf5", HERE / "code/step_bf5_table.py")
BG = _load("v7bnbg", HERE / "code/step_bg2_table.py")
BD = _load("v7bnbd", HERE / "code/step_bd_table.py")
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/step_bn")
WHY_NA = dict(K24="対象外: 抜けた足の時刻で、帯に戻る前(戻りを待たない三角の形)。", K43="対象外: 抜けた足の時刻で、戻って返す前(戻りを待たない三角の形)。")
NA_KEYS = ("K24", "K43", "K24_v2", "K24_v3")
LINES = {}
M.after_cols = lambda d, xl, t: {k: ("", "対象外(戻りが無い)") for k in ("K43_left_pips", "K43_left_bars", "K43_back_bars", "K43_run_pips", "K43_wrong_side_closes")}
M.row_line = lambda d, T_, r, sg: (LINES[r.line_id], "型の線", r.tf)
M.touch_gap = lambda *a: 0.0


def tri_rows():
    R = T.read_tab("step_bl_tri.csv.gz")
    return R[(R.id == R.c_break_key_first) & (R.c_status == "抜けた")].reset_index(drop=True)


def tris(d):
    got = T.merged()
    return sorted(got.items(), key=lambda kv: (d.end[kv[0][0]][kv[1]["n_found"] - 1], kv[0]))


def line_entry(d, Tm, g, sg):
    """三角の抜けた側の線を、読みの型の線と同じ形(read.add_pattern_lines と同じ born・N)にする。"""
    tf = g["tf"]; ln = g["U"] if sg > 0 else g["Dn"]; born = g["n_found"] - g["ago"]
    N = next((N for N in read.v6h.WINDOWS if born >= N and read.v6h.line_of_side(d, tf, sg > 0, born, N, True) == ln), None)
    a_t, b_t = (str(d.end[tf][int(ln[k])])[:16] for k in (0, 2))
    return I.given_line(d, Tm, tf, ln, sg, born, pat=1, N=N or max(read.v6h.WINDOWS), a_t=a_t, b_t=b_t), N


def k02_k05(T_, side, px, new):  # K02
    """step_bg2_table.main の1行分と同じ呼び方"""
    r, w, e, iv, ann, gap = new; G = BG.G; T_ = pd.Timestamp(T_)
    a = G.d05(T_, r, e); b = G.d06(T_, side, px, w, iv)
    k02 = a["k02"]
    if k02 != "×" and any(gap(G.local_date(t, o)) for t in (T_ - G.H1, T_ + G.H1) for o in G.TZ): k02 = "×"
    k05, why = b["k05"], b["k05_why"].split("。財務官の発言")[0]
    if any(gap(x) for x in {G.local_date(T_ - G.H24, "MOF"), G.local_date(T_, "MOF")}) and k05 == "○" and side != "売り": k05, why = "分からない", "大臣の会見を集めていない日が直近24時間にかかる"
    return dict(K02_2y=k02, K05_2y=k05, K05_announced=BG.announced_at(T_, side, k05, why, ann)[0])


def news():
    r, w, e, iv, ann = BG.new_data(); BG.G.FIRST, BG.G.LAST = BG.A, BG.B
    return r, w, e, iv, ann, BG.T1.mof_gap(pd.read_csv(TAB / "step_bg2_coverage.csv", comment="#", dtype=str))


def one(d, c, y, g, new):
    Tm = np.datetime64(y["c_break_t"], "ns"); side = "買い" if y["c_side"] == "上" else "売り"; sg = 1 if side == "買い" else -1
    tid = y["id"]; e, N = line_entry(d, Tm, g, sg); LINES[tid] = e
    k = "upper" if sg > 0 else "lower"; t = y["c_break_t"]
    cr = M.S.crisis(c, Tm, sg)
    row = dict(time_utc=t, side=side, line_id=tid, type="1", tf=y["tf"], name="型の線:" + y["name"], a_t=y[f"{k}_a_t"], a_px=y[f"{k}_a_px"], b_t=y[f"{k}_b_t"],
               b_px=y[f"{k}_b_px"], line_px=float(y["c_line_px"]), id=tid, K06_state=cr["K06_state"], K06_buy_only=cr["K06_buy_only"])
    r = M.one(d, t, side, pd.DataFrame([row]))
    for key in NA_KEYS:
        box = r["A"] if key in r["A"] else r["X"]; box[key] = ("対象外", WHY_NA.get(key[:3], ""))
    o = M.flat([r]).iloc[0].to_dict(); o["id"] = tid
    o.update(found_N="" if N is None else N, line_brk_t_read=e["brk_t"], line_state_read=e["state"])
    errs = []
    def add(tag, f):
        try: o.update(f())
        except Exception as ex: errs.append(f"{tag}:{type(ex).__name__}")
    # ---- BF 2〜5回目 ----
    str_o = {k_: str(v) for k_, v in o.items()}
    add("bf2", lambda: BF2.derive(str_o, t, d, c))
    yb = {**{k_: str(v) for k_, v in o.items()}}
    add("bf3", lambda: BF3.derive(yb, d, lambda: dict(e=e)))
    yc = {k_: str(v) for k_, v in o.items()}
    add("bf4", lambda: BF4.derive(yc, d))
    add("bf5", lambda: BF5.derive(yc, d))
    # ---- BG ----
    px = float(read.read_data(d, Tm)["close_px"])
    add("bg", lambda: k02_k05(Tm, side, px, new))
    # ---- BH ----
    add("bh_bars", lambda: BH.bar_cols(d, Tm, sg))
    add("bh_text", lambda: BH.text_cols(dict(id=tid, K01_why=o["K01_why"], K05_2y=o["K05_2y"], K06_now_state=o["K06_now_state"])))
    # ---- BD(K31を流れの波で) ----
    for lab, tf in (("K31_h4", "H4"), ("K31_h1", "H1")):
        add(lab, lambda lab=lab, tf=tf: {lab: BD.a_axis(d, Tm, sg, tf)["h"]})
    # ---- BI ----
    rep = next(pd.DataFrame([row]).itertuples(index=False))
    x = dict(R=read.read_data(d, Tm), d=d, tf=o["tf"], sg=sg); xl = dict(R=x["R"], d=d, tf=y["tf"], sg=sg, given=(e, "型の線"), flat=None)
    s = dict(T=Tm, sg=sg, R=x["R"], tf=o["tf"], x=x, xl=xl, rep=rep, line_tf=y["tf"], e=e)
    def bi():
        q = {}
        for k_, tf in BI.TF6: q[f"k13_{k_}"], q[f"k13_{k_}_swings"] = BI.k13(d, Tm, tf)
        for k_, tf in (("m5", "M5"), ("scene", s["tf"]), ("h4", "H4"), ("d", "D")):
            got = BI.pull_tf(d, Tm, tf, sg)
            q[f"k14_{k_}_px"] = "" if got is None else round(got[0], 3); q[f"k14_{k_}_held"] = BI.UNK if got is None else BI.yn(not got[1])
        return q
    add("bi_k13_14", bi)
    add("bi_k20", lambda: BI.k20_all(d, Tm, s["tf"], sg, d.n_at(s["tf"], Tm - np.timedelta64(5, "m"))))
    add("bi_k22", lambda: BI.k22_all(x)); add("bi_k25", lambda: BI.k25_all(x))
    add("bi_k31B", lambda: BI.k31_split(x, x["R"]["wave"]["H4"], "k31B")); add("bi_k31A", lambda: BI.k31_split(x, I.wave_a(x), "k31A"))
    add("bi_k30", lambda: BI.k30_counts(x)); add("bi_k38", lambda: BI.k38_cols(x)); add("bi_k40", lambda: BI.k40_upper(x, xl))
    add("bi_k42", lambda: BI.k42_since(xl, t)); add("bi_k45", lambda: BI.k45_cols(x))
    add("bi_k53", lambda: BI.stops(x, xl, rep, float(y["c_line_px"]), float(y["c_entry_px"]), float(y["c_t7_pips"]) if y["c_t7_pips"] else float("nan")))
    def k27():
        q = BI.k27_cols(d, s, t); q["K27_orig"] = o["K27"]; q["k27_dir_bhrow"] = o["K08_strict_fs"]; BI.k27_sum(q); return q
    add("bi_k27", k27)
    # ---- BL の入る値段・損切り・利確(写し) ----
    for k_ in ("c_entry_px", "c_stop_px", "c_stop_ok", "c_K53", "c_t7_px", "c_rr_t7", "c_K56_t7", "c_t10_px", "c_rr_t10", "c_K56_t10"): o["BL_" + k_[2:]] = y[k_]
    o["errors"] = ";".join(errs)
    return o


def run(ids):
    m1, c, d = A.load(); R = tri_rows(); order = tris(d); new = news()
    return [one(d, c, R.iloc[i].to_dict(), order[int(R.id.iat[i][2:]) - 1][1], new) for i in ids]


if __name__ == "__main__":
    WORK.mkdir(parents=True, exist_ok=True); mode = sys.argv[1]; n_all = len(tri_rows())
    if mode == "part":
        i, n = int(sys.argv[2]), int(sys.argv[3]); start = time.time(); ids = range(n_all)[i::n]
        if len(sys.argv) > 4: ids = ids[:int(sys.argv[4])]
        out = run(ids); (WORK / f"items_{i}_{n}.pkl").write_bytes(pickle.dumps(out)); print(len(out), f"{time.time() - start:.0f}秒", sorted({o["errors"] for o in out}))
    elif mode == "merge":
        n = int(sys.argv[2]); rows = [o for i in range(n) for o in pickle.loads((WORK / f"items_{i}_{n}.pkl").read_bytes())]
        X = pd.DataFrame(rows).sort_values("id"); assert len(X) == n_all and X.id.is_unique
        (TAB / "step_bn_items.csv.gz").write_bytes(gzip.compress(("# 実験。観測専用 / READY通知不可 / 売買未使用。手順BN: 三角の終値の抜けの45項目。列の名前は items45 と同じ。勝ち負けは計算していない。決め方 ../notes/step_bn.md\n" + X.to_csv(index=False)).encode(), mtime=0))
        s = []
        for k in M.ORDER:
            v = X[k].value_counts().to_dict(); s.append(dict(item=k, **{a: v.get(a, 0) for a in ("○", "×", "まだ", "分からない", "対象外", "付けられない")}))
        S_ = pd.DataFrame(s); S_.to_csv(TAB / "step_bn_items_summary.csv", index=False); print(S_.to_string(index=False)); print("行", len(X), "列", len(X.columns), X.errors.value_counts().to_dict())
    else:
        # 抜けた足より後の1分足を消して作り直し、全部の列が同じか(ニュースの記録は時刻で選ぶのでそのまま)
        i, n = int(sys.argv[2]), int(sys.argv[3]); m1, c, d = A.load(); R = tri_rows(); order = tris(d); new = news()
        X = pd.read_csv(TAB / "step_bn_items.csv.gz", comment="#", dtype=str, keep_default_na=False).set_index("id"); bad = []; done = 0
        for idx in [int((j + .5) * n_all / 30) for j in range(30)][i::n]:
            y = R.iloc[idx].to_dict(); last = pd.Timestamp(y["c_break_t"])
            m2 = m1[m1.t < last].reset_index(drop=True); c2 = read.v5.C(m2, last); d2 = read.prep(c2)
            got = one(d2, c2, y, order[int(y["id"][2:]) - 1][1], new); done += 1
            a = pd.DataFrame([got]).to_csv(index=False); a = pd.read_csv(__import__("io").StringIO(a), dtype=str, keep_default_na=False).iloc[0]
            def same(p, q):
                if p == q: return True
                try: return abs(float(p) - float(q)) < 1e-9
                except ValueError: return False
            diff = [(k, X.loc[y["id"]][k], a[k]) for k in X.columns if k in a and not same(X.loc[y["id"]][k], a[k])]
            if diff: bad.append((y["id"], diff[:4]))
        print("後の足を消して作り直し", done, "違う行", len(bad), bad[:5])
