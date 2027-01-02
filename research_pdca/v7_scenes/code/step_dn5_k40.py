"""実験・観測専用。DN5 B: K40_z09 = 反転の足の種類と見る範囲は今の主(step_bs_k40.one の K40_harami)のまま、帯だけ K09(step_by_k09 の K09_fix_wide=
step_ck_build._k09)が使う線・戻りの帯と近さ。線=4時間足の線・日足の線(入る時の終値の支える側の物だけ)。近さ=足の高安の間に線、または足の先(買い=安値・売り=高値)が
線から 4時間足ATR×0.25 以内。戻りの帯=K31(C)が○ならその帯、日足の戻りの帯が○ならその帯(足が帯に重なる)。1時間足の線は入れない。勝ち負けは読まない。
python3 -B step_dn5_k40.py part i n 秒 | table | check | cut i n | pics"""
import sys, gzip, pickle, time, importlib.util
from pathlib import Path
T0 = time.time()
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]; T = H / "tables"; ROOT = H.parents[1]; W = Path("/tmp/claude-0/s/297670254253/scratchpad/dn5")
def L(n, f):
    s = importlib.util.spec_from_file_location(n, H / "code" / f); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
BY = L("d5by", "step_by_k09.py"); K40 = L("d5k40", "step_bs_k40.py")
np, pd, read, I, BI, F = K40.np, K40.pd, K40.read, K40.I, K40.BI, K40.F
def rd(f): return pd.read_csv(T / f, comment="#", dtype=str, keep_default_na=False)
def put(df, f, head): (T / f).write_bytes(gzip.compress(("# 実験・観測専用。勝ち負けは読んでいない。" + head + "\n" + df.to_csv(index=False)).encode(), mtime=0))
OK, NG, EPS = "○", "×", 1e-6
JT = {"5分足": "M5", "15分足": "M15"}
BI2 = BI3 = CK = None

def more():
    global BI2, BI3, CK
    if BI2 is None:
        BI2 = L("d5bi2", "step_bi2_table.py"); BI3 = L("d5bi3", "step_bi3_table.py")
        s = importlib.util.spec_from_file_location("d5chk", H.parent / "v7_checks/code/checks.py"); CK = importlib.util.module_from_spec(s); s.loader.exec_module(CK)

def main_rows():
    m = rd("step_dw6_main.csv.gz"); return m[m.形 == "e2"].to_dict("records")

def setup_targets():
    F.targets_all()
    src = dict(zip(F.both().id, F.both().src))
    it = pd.concat([rd(f"items45_{p}.csv.gz") for p in ("halfyear", "2y_extra")]).set_index("id")
    return src, it

def k31_of(d, Te, sg):
    """step_ck_build と同じ呼び方。-> (K31 の○×, K31C の帯 or None)"""
    x = dict(d=d, sg=sg, R=dict(T=str(Te)[:19], wave=dict(H4=read.wave_big(d, "H4", Te))))
    bb = BI.k31_split(x, x["R"]["wave"]["H4"], "k31B"); b = BI2.k31(d, Te, sg, str(bb["k31B_depth"]))
    k = BI3.k31(d, Te, sg, dict(k31B_depth=str(bb["k31B_depth"]), k31B_state=str(bb.get("k31B_state", "")), k31C_depth=str(b.get("k31C_depth", "")),
                                  k31C_state=str(b.get("k31C_state", "")), k31C_start_px=str(b["k31C_start_px"])))
    band = None
    if b["k31C_start_px"] != "" and b["k31C_end_px"] != "":
        s_, e_ = float(b["k31C_start_px"]), float(b["k31C_end_px"]); band = tuple(sorted((e_ + .5 * (s_ - e_), e_ + .618 * (s_ - e_))))
    return k["k31C_in_zone_fix"], band

def facts(d, Te, sg, k31, band31):
    """K09 が読む物だけ。線の選び方は step_by_k09.answer と同じ。"""
    n5 = d.n_at("M5", Te); close = float(d.arr["M5"][3][n5 - 1]); n4 = d.n_at("H4", Te)
    atr4 = float(d.X["atr"]["H4"][n4 - 1 - d.off.get("H4", 0)]); tol = .25 * atr4
    h4 = sorted({round(float(v["px"]), 3) for v in K40.h4_px(d, Te)}); dl = sorted({round(float(v), 3) for v in read.upper_swings(d, Te, "H4")[0]})
    lines = [(lv, nm) for nm, ls in (("4時間足の線", h4), ("日足の線", dl)) for lv in ls if not sg * (close - lv) < -EPS]
    wv = read.wave_big(d, "D", Te); x = dict(d=d, sg=sg, tf="M5", R=dict(T=str(Te)[:19], wave=dict(D=wv)))
    dz = CK.daily_zone(d, x["R"], "M5", sg)
    bands = []
    if k31 == OK and band31: bands.append((band31[0], band31[1], "戻りの帯(K31 C)"))
    if dz["ans"] == OK: bands.append((float(min(wv["band_lo_px"], wv["band_hi_px"])), float(max(wv["band_lo_px"], wv["band_hi_px"])), "日足の戻りの帯"))
    return dict(close=close, atr4=atr4, tol=tol, h4_lines=h4, d_lines=dl, lines=lines, bands=bands, dwave=dict(ans=dz["ans"]))


def bars_of(d, i, T_s, side, src, it):
    """K40.one と同じ足の列(入る時刻の鍵を一時的に足す: step_ck_build.keyed と同じ)。"""
    tg = F.context.targets[src[i]]; key = (T_s, side); prev = tg.get(key); o = it.loc[i]
    if T_s != o.time_utc: tg[key] = tg[(o.time_utc, side)]
    try:
        Te = np.datetime64(T_s, "ns"); sg = 1 if side == "買い" else -1
        main = K40.one(d, dict(id=i, src=src[i], time_utc=T_s, side=side))
        g = tg[key]; rep = K40.M.ranked(d, Te, g, sg, K40.M.RANK)[0]; e, word, line_tf = K40.M.row_line(d, Te, rep, sg)
        R = dict(T=str(Te)[:19], wave=dict(H4=read.wave_big(d, "H4", Te)), levels_raw=K40.h4_px(d, Te))
        xl = dict(R=R, d=d, tf=line_tf, sg=sg, given=(e, word), flat=None if rep.type == "1" else K40.M.CLS[rep.type])
        bars = sorted([(np.datetime64(k["time"], "ns"), mins, tfj, k) for mins, tfj, k, skip in I._k40_bars(xl) if not skip], key=lambda q: (q[0], q[1]))
    finally:
        if T_s != o.time_utc:
            if prev is None: del tg[key]
            else: tg[key] = prev
    return main, [q for q in bars if is_rev(q[3], sg)], len(bars)

def is_rev(k, sg):
    return I.rev_candle(k, sg) or ("はらみ足" in k["names"] and k["colour"] == sg)

def name(k, sg):
    return "・".join(k["names"]) or "入る向きの片側のひげ"

def z09(bars, f, sg):
    """-> (○×, 一番新しい当たり(足, 線か帯)) 近さの順は先から線まで。"""
    hits = []
    for end, mins, tfj, k in bars:
        tip = k["l"] if sg > 0 else k["h"]
        for lv, nm in f["lines"]:
            if (k["l"] <= lv + EPS and k["h"] >= lv - EPS) or abs(tip - lv) <= f["tol"] + EPS: hits.append((end, mins, tfj, k, nm, lv, lv, abs(tip - lv)))
        for lo, hi, nm in f["bands"]:
            if k["l"] <= hi + EPS and k["h"] >= lo - EPS: hits.append((end, mins, tfj, k, nm, lo, hi, 0.0 if lo <= tip <= hi else min(abs(tip - lo), abs(tip - hi))))
    if not hits: return NG, None
    last = max(h[0] for h in hits)
    return OK, min((h for h in hits if h[0] == last), key=lambda h: (h[7], h[4], h[5]))

def one(d, r, src, it):
    i, T_s = r["id"], r["入る時刻_utc"][:16]; side = r["向き"]; sg = 1 if side == "買い" else -1; Te = np.datetime64(T_s, "ns")
    main, bars, n_all = bars_of(d, i, T_s, side, src, it)
    k31, b31 = k31_of(d, Te, sg); f = facts(d, Te, sg, k31, b31); v, h = z09(bars, f, sg)
    o = dict(id=i, 組=r["組_合わせ"], 向き=side, 入る時刻_utc=T_s, K40_今_作り直し=main["K40_harami"], K40_z09=v, 見た足の数=n_all, 反転の足の数=len(bars),
             近さtol_pips=round(100 * f["tol"], 2), 終値=f["close"], 線の数=len(f["lines"]), 帯の数=len(f["bands"]), K31=k31)
    if h:
        end, mins, tfj, k, nm, lo, hi, dist = h
        o.update(当たった線=nm, 値段=round(lo, 3) if lo == hi else f"{lo:.3f}〜{hi:.3f}", 足の先から_pips=round(100 * dist, 1), 足の時刻=str(end)[:16], 足の分足=tfj, 足の種類=name(k, sg))
    return o

def part(i, n, budget):
    more(); src, it = setup_targets(); d = F.load(BI.CACHE); W.mkdir(parents=True, exist_ok=True)
    p = W / f"k40_{i}.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}
    for r in main_rows()[i::n]:
        if r["id"] in done: continue
        if time.time() - T0 > budget: break
        done[r["id"]] = one(d, r, src, it)
    p.write_bytes(pickle.dumps(done)); print("part", i, len(done), "/", len(main_rows()[i::n]))

def table():
    got = {}
    for p in W.glob("k40_*.pkl"): got.update(pickle.loads(p.read_bytes()))
    R = main_rows(); X = pd.DataFrame([got[r["id"]] for r in R]).fillna(""); ck = rd("step_ck_items.csv.gz").set_index("id")
    X["K40_今"] = [ck.K40.get(i, "") or v for i, v in zip(X.id, X.K40_今_作り直し)]; X["K09"] = [ck.K09.get(i, "表に無い") for i in X.id]
    put(X, "step_dn5_k40.csv.gz", "線の行。K40_z09=足と範囲は今の主、帯は K09 の線・戻りの帯と近さ。")
    old = X[X.id.isin(ck.index)]; print("行", len(X), "items に無い", len(X) - len(old), "| K40 作り直しと items の違い", int((old.K40_今 != old.K40_今_作り直し).sum()))
    print("items の K31 と作り直しの違い", int(((ck.K31.reindex(old.id).values == OK) != (old.K31.values == OK)).sum()))
    for g in ("主", "重ね"):
        Y = X[X.組 == g]; print(g, len(Y), "今○", int((Y.K40_今 == OK).sum()), "z09○", int((Y.K40_z09 == OK).sum()), "K09○", int((Y.K09 == OK).sum()))
        print(" 今×z09 ", pd.crosstab(Y.K40_今, Y.K40_z09).to_dict()); print(" K09×z09 ", pd.crosstab(Y.K09, Y.K40_z09).to_dict())
    Y = X[X.組 == "主"]; q = Y.近さtol_pips.astype(float); print("主の近さ pips まん中", round(q.median(), 2), "下1割", round(q.quantile(.1), 2), "上1割", round(q.quantile(.9), 2))
    print("主の z09○ の当たった線", Y[Y.K40_z09 == OK].当たった線.value_counts().to_dict())

if __name__ == "__main__":
    a = sys.argv
    if a[1] == "part": part(int(a[2]), int(a[3]), float(a[4]))
    elif a[1] == "table": table()
    else:
        ex = L("d5x", "step_dn5_k40x.py"); getattr(ex, a[1])(sys.modules[__name__], a[2:])
