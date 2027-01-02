"""実験。観測専用 / READY通知不可 / 売買未使用。手順FA: 資料の文と合わなかった 6 項目の付け直し。勝ち負けは読まない。
python -B step_fa_cols.py part DIR i n 秒 | merge DIR n | cut DIR i n 秒"""
import gzip
import importlib.util
import pickle
import re
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


BD = _load("fa_bd", "step_bd_table.py"); IN3 = _load("fa_in3", "step_bm3_inputs.py")
S, read, np, pd, CACHE = BD.S, BD.read, BD.np, BD.pd, BD.CACHE
BR = IN3.BR
OK, NG, MADA, NA = "○", "×", "まだ", "対象外"
HEAD = ("# 実験。観測専用 / 売買未使用。手順FA。主の新しい答え(K.._new)と前の答え(K.._old)。入る時刻・入る値段。勝ち負けは計算していない。決め方 ../notes/step_fa.md\n")


def rd(f):
    return pd.read_csv(TAB / f, comment="#", dtype=str, keep_default_na=False)


def base():
    M = rd("step_dw6_main.csv.gz")[["id", "形", "向き", "入る時刻_utc", "入る値段", "組_合わせ"]]
    assert M.id.is_unique and M["入る時刻_utc"].max() < "2024-02-01"
    I = rd("step_ck_items.csv.gz").set_index("id"); TR = rd("step_cx2_trirows5.csv.gz").set_index("id")
    RS = rd("step_ck_reasons.csv.gz"); WHY = {(r.id, r.item): r.numbers for r in RS.itertuples() if r.item in ("K01", "K06", "K14", "K25", "K31")}
    B2 = rd("step_bn_items2.csv.gz").set_index("id"); CL = rd("step_cl_items_tri.csv.gz").set_index("id")
    BL = rd("step_bl_tri.csv.gz").set_index("id"); DN = rd("step_dn_cols.csv.gz").set_index("id"); CX = rd("step_cx2b_cols.csv.gz").set_index("id")
    tf = pd.concat([rd(f"items45_{p}.csv.gz") for p in ("halfyear", "2y_extra")]).set_index("id").tf.to_dict()
    rows = []
    for r in M.to_dict("records"):
        i, form = r["id"], r["形"]
        src = TR if form == "c_cf" else I
        o = dict(id=i, 形=form, side=r["向き"], T=r["入る時刻_utc"], px=float(r["入る値段"]), group=r["組_合わせ"])
        tid = TR.at[i, "元のid"] if form == "c_cf" else i
        o["tid"] = tid; o["tf"] = tf[i] if form == "e2" else CL.at[tid, "tf"] if tid in CL.index else BL.at[tid, "tf"]
        o["name_b"] = "" if form == "e2" else B2.at[tid, "name_b"] if tid in B2.index else BL.at[tid, "name"]
        for k in ("K01", "K06", "K14", "K17", "K18", "K31"):
            o[k] = src.at[i, k] if i in src.index else ""
        o["K01_why"] = WHY.get((i, "K01"), "") if form != "c_cf" else (str(B2.at[tid, "K01_why"]) if tid in B2.index else "")
        fix = CX.at[i, "K25_fix"] if i in CX.index else ""
        line = DN.at[i, "K25_line"] if i in DN.index else ""; st = DN.at[i, "K25_line_state"] if i in DN.index else ""
        if form == "c_cf": o.update(K25=TR.at[i, "K25"], K25_from="三角の表", K25_state="")
        elif fix and fix != NA: o.update(K25=fix, K25_from="K25_fix", K25_state=st)
        else: o.update(K25=line, K25_from="K25_line" if line else "", K25_state=st)
        o["K25_brk"] = [DN.at[i, f"K25_{k}_brk_t"] for k in ("main", "upper") if i in DN.index and DN.at[i, f"K25_{k}_state"] == "同じ向きへ抜けた"]
        rows.append(o)
    return rows


def k06_state(H1, H4, T):
    """step_ck_build の印の式(直近24時間の1時間足の急な動き)。作り方は変えない。-> (印, 下げATR, 上げATR)"""
    n = BR.n_at(H1, T); last = H1["end"][n - 1]; a = int(np.searchsorted(H1["end"], last - np.timedelta64(24, "h"), "right"))
    Aw = H4["w"][BR.n_at(H4, last - np.timedelta64(24, "h")) - 1]; hh, ll = H1["h"][a:n], H1["l"][a:n]
    df = np.maximum.accumulate(hh) - ll; ri = hh - np.minimum.accumulate(ll)
    fall, rise = float(df.max()), float(ri.max()); jf, jr = int(df.argmax()), int(ri.argmax())
    state = "なし" if max(fall, rise) < 3 * Aw else "急落" if fall >= rise else "急騰"
    i_f, i_r = int(hh[:jf + 1].argmax()), int(ll[:jr + 1].argmin())
    if state != "なし" and jf == i_f == i_r == jr: state = "急落" if H1["c"][a + jf] < H1["o"][a + jf] else "急騰"
    return state, round(fall / Aw, 2), round(rise / Aw, 2)


def swing(d, T, tf, sg):
    """step_bi_table.pull_tf と同じ取り方で、値段の足の番号も返す。-> (値段, 番号) か None"""
    n = d.n_at(tf, T); _, h, l, c = d.arr[tf]
    hi, lo, cl = (h, l, c) if sg > 0 else (-l, -h, -c)
    P = sorted(q for q in read.pivots(d, tf)[0 if sg > 0 else 1] if q + read.WING[tf] <= n - 1 and q >= n - 500)
    got = None
    if P and n - 1 - P[-1] >= 2 and cl[n - 1] > hi[P[-1]] + 1e-9: got = (P[-1], n - 1)
    else:
        for i in range(len(P) - 1, 0, -1):
            p, t = P[i - 1], P[i]
            if hi[t] > hi[p] + 1e-9 and t - p >= 2: got = (p, t); break
    if got is None or got[1] - got[0] < 2: return None
    p, t = got; j = p + 1 + int(np.argmin(lo[p + 1:t]))
    return sg * float(lo[j]), j


def one(d, H1, H4, r):
    T = np.datetime64(r["T"], "ns"); sg = 1 if r["side"] == "買い" else -1; px = r["px"]; o = dict(id=r["id"])
    # K31: k31_h の決まりのまま。今の値段=入る値段(比べる列は時刻の5分足の終値)
    orig = BD.now_px
    close = orig(d, T); x0 = BD.a_axis(d, T, sg, "H4")
    BD.now_px = lambda d_, T_: px
    try: x = BD.a_axis(d, T, sg, "H4")
    finally: BD.now_px = orig
    o.update(K31_new=x["h"], K31_old=r["K31"], K31_why=x["why"] if x["h"] == NG else "今の値段が帯の中か、帯に触れて返した",
             K31_k31h_終値=x0["h"], K31_帯下=x["lo"] if x["lo"] is not None else "", K31_帯上=x["hi"] if x["hi"] is not None else "",
             K31_帯からの距離pips=x["dist"], K31_波の始点=x["f_px"], K31_波の始点t=str(x["f_t"])[:16], K31_波の終点=x["t_px"], K31_波の終点t=str(x["t_t"])[:16], 終値=round(close, 3))
    # K06
    st, fa, ri = k06_state(H1, H4, T)
    new = NG if st == "急落" else r["K06"]
    o.update(K06_new=new, K06_old=r["K06"], K06_買いだけ=r["K06"], K06_印=st, K06_下げATR=fa, K06_上げATR=ri,
             K06_why="急落の印が立つ間(買いも売りも ×)" if st == "急落" else "急落の印は立っていない(前の答えのまま)")
    # K25
    nobrk = r["K25_from"] == "K25_line" and r["K25_state"] == "同じ向きへ抜けた" and not any(r["K25_brk"])
    o.update(K25_new=MADA if nobrk else r["K25"], K25_old=r["K25"], K25_from=r["K25_from"], K25_state=r["K25_state"], K25_抜けの時刻=" / ".join(t for t in r["K25_brk"] if t),
             K25_why="入る値段は線の外だが、終値の抜けの時刻が無い → まだ" if nobrk else "")
    # K17・K18
    flat = (r["name_b"].startswith("上昇三角") and sg > 0) or (r["name_b"].startswith("下降三角") and sg < 0)
    for k in ("K17", "K18"):
        o[f"{k}_new"] = NA if flat else r[k]; o[f"{k}_old"] = r[k]  # K17
    o.update(K17_18_型=r["name_b"], K17_18_why="抜けた辺が平ら(水平の線)。斜めの線の決まりは当てない" if flat else "")
    # K01
    why = r["K01_why"]
    why = why.replace("集めていない: ", "集めていない: ドル指数(DXY)・", 1) if "集めていない: " in why else (why + " / " if why else "") + "集めていない: ドル指数(DXY)"
    o.update(K01_new=r["K01"], K01_old=r["K01"], K01_why=why)
    # K14 と K13(答えは変えない)。場面の足
    _v, br = read.shape_info(d, T, r["tf"]); s = swing(d, T, r["tf"], sg)
    o.update(K14_old=r["K14"], tf=r["tf"], K13_崩れ向き="", K13_崩れ値段="", K13_崩れ足="", K14_値段="", K14_山谷の足="", K14_入る値段との差pips="", K14_K13違い="")
    if br is not None: o.update(K13_崩れ向き="上げ" if br["dir"] > 0 else "下げ", K13_崩れ値段=round(br["px"], 3), K13_崩れ足=br["t"])
    if s:
        v, j = s
        o.update(K14_値段=round(v, 3), K14_山谷の足=str(d.end[r["tf"]][j])[:16], K14_入る値段との差pips=round(100 * abs(px - v), 1))
        n = d.n_at(r["tf"], T)
        later = [q for q in read.pivots(d, r["tf"])[1 if sg > 0 else 0] if j < q and q + read.WING[r["tf"]] <= n - 1]     # 買い=後の谷、売り=後の山
        o["K14_後の山谷の数"] = len(later)
        if later:
            q = max(later); a = d.arr[r["tf"]][2 if sg > 0 else 1]
            o.update(K14_一番新しい山谷=round(float(a[q]), 3), K14_一番新しい山谷の足=str(d.end[r["tf"]][q])[:16])
    if r["K14"] == OK and br is not None and br["dir"] == sg: o["K14_K13違い"] = "○"
    return o


if __name__ == "__main__":
    mode, folder = sys.argv[1], Path(sys.argv[2]); folder.mkdir(parents=True, exist_ok=True)
    if mode == "merge":
        rows = base(); got = {}
        for p in folder.glob("part*.pkl"): got.update(pickle.loads(p.read_bytes()))
        T = pd.DataFrame([got[r["id"]] for r in rows]); B = pd.DataFrame(rows)[["id", "形", "group"]]
        T = B.merge(T, on="id"); assert len(T) == len(rows)
        (TAB / "step_fa_cols.csv.gz").write_bytes(gzip.compress((HEAD + T.to_csv(index=False)).encode(), mtime=0))
        print(len(T))
    else:
        i, n, budget = int(sys.argv[3]), int(sys.argv[4]), float(sys.argv[5]); start = time.time()
        p = folder / f"{mode}{i}.pkl"; got = pickle.loads(p.read_bytes()) if p.exists() else {}
        rows = base(); m1, c = S.load(CACHE); assert str(m1.t.max()) < "2024-02-01"; d = read.prep(c); H1, H4, _m = IN3.load()
        if mode == "cut":
            minutes = BR.minutes()
            rows = [rows[k] for k in np.sort(np.random.RandomState(300).choice(len(rows), 30, replace=False))]
        for r in rows[i::n]:
            if r["id"] in got: continue
            if time.time() - start > budget: break
            if mode == "cut":
                t0 = time.time(); T = pd.Timestamp(r["T"]); m2 = m1[m1.t < T].reset_index(drop=True)
                mm = minutes[minutes.t < T]; h1, h4 = BR.bars(mm, "H1"), BR.bars(mm, "H4"); h4["w"] = BR.wilder(h4)      # IN3.load(m1_cut=T) と同じ中身(分足の読み込みは1回)
                a = one(d, H1, H4, r); t1 = time.time(); dc = read.prep(read.v5.C(m2, T)); t2 = time.time(); b = one(dc, h1, h4, r); print(r["id"], f"bars {t1-t0:.0f} prep {t2-t1:.0f} one {time.time()-t2:.0f}s", flush=True)
                got[r["id"]] = sorted(k for k in set(a) | set(b) if str(a.get(k)) != str(b.get(k)))
            else: got[r["id"]] = one(d, H1, H4, r)
            if mode == "cut" or len(got) % 20 == 0: p.write_bytes(pickle.dumps(got))
        p.write_bytes(pickle.dumps(got))
        print(mode, i, sum(r["id"] in got for r in rows[i::n]), "/", len(rows[i::n]), f"{time.time()-start:.0f}s", flush=True)
        if mode == "cut": print("違う行", {k: v for k, v in got.items() if v})
