"""実験。観測専用 / 売買未使用。手順IX: 案の列 M9・M10・M16〜M22(主の場面、入る時刻まで)。勝ち負けは読まない・出さない。
決め IDEA_SPEC_BY_DESIGNER.csv。文に無くて読み方を決めた所(AI の読み):
 ・足は閉じた物だけ(閉じた時刻 <= 入る時刻)。1・5・15分・1時間・4時間・日足の区切りは read.py の部品のまま。
 ・線の値段: e2 は step_bj_e2 の e2_line_px。三角(c_cf)は step_bl_tri の、確かめた向き(step_cx2_tri_confirmed の確かめ_向き)の側の線を入る時刻の足まで延ばす(直し 2 の 20)。
 ・M9: 横ばい = 流れが様子見 か 形がレンジ・崩れ(items の k08「様子見かレンジ」と同じ)。主は (b): 日足が横ばいなら4時間足の流れ、ほかは (a)。
   (c) はどちらか横ばいなら ×、ほかは (a)。
 ・M10: 山 = 左の k 本より高く右の k 本以上(read.pivots と同じ式)、右の k 本が閉じて確定。2つずつ無ければ分からない。
 ・M17: 距離 <= 0.25×1時間足ATR。平均は単純平均の終値。
 ・M18: 直近3本。毛抜き=となり合う2本の安値(売りは高値)の差 <= 0.1×ATR。はらみ足・長いひげの長さは missing_items の candle。
   はらみ足の入る向き = 足の色が入る向き(K40・K41 の決め36と同じ)。長いひげ = 入る向き側(買いは下)のひげ > 実体 かつ >= 0.5×ATR。
 ・M19: 波は step_gb_k31.answer(K31 の部品)。前の山 = 波の始まりの足より前の、一番新しい4時間足の山(左右5本)。
   波の足(始まりの足〜終わりの足、閉じた物)の終値が越えれば ○。波が入る向きに無い行は対象外(K31 の決め72のとおり、4時間足の流れが逆の行も)。
 ・M20: 直近250本の1時間足で、入る向きの色で実体 >= 1.5×ATR(その足の ATR)の足の、1本前が逆の色ならその高安が帯。
   大きい足より後の終値が帯の向こう(買いは下)に出た帯は外す。線の値段が帯の中(端を含む)なら ○。
 ・M21: step_fa2_cols.level(5分足・両端の足の中は1分足の順番)と k14_pack。
 ・M22: 最後に閉じた1分・5分・15分足のどれかが step_gb2.is_rev36(K40・K41 の決め36の一覧)なら ○。
 ・M16: 同じ値で、間に反対側の山(谷)が無いとなり合う谷(山)は 1 つにまとめる(古い方を残す)。まとめてから直近の 2 つ(IDEA_PLAN 直し 1 の 7・直し 2 の 18)。
 ・M19: 波の始まりの値段が 45 項目の表(step_gb5_cols の K31_波の始まりの値段)と違う行は「分からない」(直し 2 の 21・直し 3 の 29。2021 年の足が要るので作れない)。
   値段が同じで足の区切りの時刻だけ違う行は、同じ波なので ○× を出す。
 ・データの穴(step_ix_base.HOLES の 1 つだけ。直し 1 の 1)が計算に使う窓に入る行は分からない(M9 は表の流れのまま)。市場の休みは分からないにしない。
   ATR のならしの初めは窓に数えない。
 ・足は data/ohlc/fxcm_m1 の 2022〜2024-01 だけから作る(v4.prepare。2021 年以前の足は開かない)。
 ・直し 1 の前の値は M番号_前、直し 2 の前の値は M番号_前2、直し 3 の前の値は M番号_前3 の列に残す。
python3 -B step_ix_m2.py test [秒] / build [秒] / out / cut [秒] / mirror [秒] / m16 / corr は step_ix_count.py
"""
import gzip
import importlib.util
import pickle
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
T0 = time.time()
CODE = Path(__file__).resolve().parent; HERE = CODE.parent; TAB = HERE / "tables"; ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE.parent / "v7_reading" / "code"))
import read                                                  # noqa: E402
from read import np, pd                                      # noqa: E402


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, CODE / f); m = importlib.util.module_from_spec(sp); sys.modules[n] = m; sp.loader.exec_module(m); return m


GB2 = _load("ix_gb2", "step_gb2.py"); GK = GB2.G                    # K31(gb_k31.answer)と決め36
FA2 = _load("ix_fa2", "step_fa2_cols.py")                           # K14(level・k14_pack)
BH = _load("ix_bh", "step_bh_table.py")                             # M9 の作り直し(確かめ)
CANDLE = read.v5.items
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/ix3/col2829")
B = _load("ix_base", "step_ix_base.py")


def _no_old(*a, **k):
    raise SystemExit("止まる: 2021 年以前の足は開かない")


read.v6c.warm.read_old = _no_old; read.v6c.warm.old_h1 = _no_old
OUT = TAB / "step_ix_m2.csv.gz"
UNK, NA, OK, NG = "分からない", "対象外", "○", "×"
EPS = 1e-9
LEN = dict(M1=1, M5=5, M15=15, H1=60, H4=240)
MARU = ["M9", "M16", "M18", "M19", "M20", "M21", "M22"]
NUM = ["M10", "M17"]
ORDER = ["M9", "M10", "M16", "M17", "M18", "M19", "M20", "M21", "M22"]
MAT = {"M9": ["a", "b", "c", "b_流れだけ", "日の流れ", "日の形", "4時間の流れ", "4時間の形"],
       "M10": ["左右2", "左右5", "左右10", "山谷"],
       "M16": ["前の時刻", "前の値段", "後の時刻", "後の値段"],
       "M17": ["線の値段", "ATR_pips", "H1_20", "H1_75", "H4_20", "H4_75", "重なった名前"],
       "M18": ["毛抜き", "はらみ足", "長いひげ", "はらみ足_色を見ない", "ATR_pips"],
       "M19": ["波の始まりの時刻", "波の始まりの値段", "波の終わりの時刻", "前の山谷の時刻", "前の山谷の値段", "一番先の終値"],
       "M20": ["線の値段", "帯の本数", "入った帯の下", "入った帯の上", "入った帯の時刻"],
       "M21": ["値段", "値段の足", "割った足"],
       "M22": ["M1", "M5", "M15"]}
COLS = ["id", "形", "向き", "入る時刻_utc"] + [c for m in ORDER for c in [m] + [f"{m}_{x}" for x in MAT[m]] + [f"{m}_理由"]]


def rd(f):
    return pd.read_csv(TAB / f, comment="#", dtype=str, keep_default_na=False)


def main_rows():
    M = rd("step_dw7_main.csv.gz"); M = M[M["組_合わせ"] == "主"]
    assert len(M) == 1693 and M["入る時刻_utc"].max() < "2024-02-01"
    return M.to_dict("records")


def tables():
    e2 = rd("step_bj_e2.csv.gz").set_index("id")
    return dict(e2=e2, tri=rd("step_cx2_trirows5.csv.gz").set_index("id"), bl=rd("step_bl_tri.csv.gz").set_index("id"), k47=rd("step_k47_facts.csv.gz").set_index("id"),
                tc=rd("step_cx2_tri_confirmed.csv.gz").set_index("id"), k31=rd("step_gb5_cols.csv.gz").set_index("id"))


def read_m1():
    """Bid と Ask の 1 分足。2022〜2024 の 3 つだけ。2024-02-01 以後は読んだらすぐ捨てる。"""
    f = WORK / "m1_ba.pkl"
    if f.exists(): return pd.read_pickle(f)
    parts = []
    for y in (2022, 2023, 2024):
        for ch in pd.read_csv(ROOT / f"data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz", chunksize=20000):
            t = pd.to_datetime(ch.pop("DateTime"), format="%m/%d/%Y %H:%M:%S.%f"); k = (t < B.END).values
            x = ch.loc[k].copy(); x["t"] = t[k].values; parts.append(x)
            if not k.all(): break
    m = pd.concat(parts).sort_values("t").drop_duplicates("t").reset_index(drop=True)
    assert m.t.max() < B.END
    f.parent.mkdir(parents=True, exist_ok=True); m.to_pickle(f)
    return m


def make_d(m):
    """read.prep と同じ形の D を、渡した 1 分足だけから作る(前の足を足さない)。"""
    read.v5.v4.gen.T0 = pd.Timestamp("2022-01-01")        # 既定は 2022-02-11 から。2022-01-02 からの足を全部使う
    X = read.v5.v4.prepare(m, m.t.iat[-1] + pd.Timedelta("1min"))
    arr, end = {}, {}
    for tf in read.TFS:
        arr[tf] = tuple(np.asarray(X[tf][k].values, float) for k in "ohlc"); end[tf] = np.asarray(X[tf].end, "datetime64[ns]")
    arr["M1"] = tuple(np.asarray(m[k], float) for k in ("BidOpen", "BidHigh", "BidLow", "BidClose"))
    end["M1"] = np.asarray(m.t, "datetime64[ns]") + np.timedelta64(1, "m")
    d = read.D(arr, end, {tf: np.asarray(X["atr"][tf], float) for tf in ("H4", "H1", "M15", "M5")})
    d.off = {"H4": 0, "H1": 0}
    return d


def base():
    f = WORK / "d.pkl"
    if f.exists(): return None, pickle.loads(f.read_bytes())
    d = make_d(read_m1()); f.write_bytes(pickle.dumps(d))
    return None, d


def ns(s):
    return np.datetime64(str(s)[:16], "ns")


def st(t):
    return str(t)[:16]


def crosses(t0, T):
    """t0 = 使う一番古い足の始まり、T = 入る時刻。決めは step_ix_base.穴にかかる。"""
    return B.穴にかかる(t0, T)


def bstart(d, tf, j):
    return d.end[tf][j] - np.timedelta64(LEN[tf], "m")


def memo(d, key, fn):
    m = d.__dict__.setdefault("_ix", {})
    if key not in m: m[key] = fn()
    return m[key]


def atr_own(d, tf):
    def f():
        _o, h, l, c = d.arr[tf]; pc = np.r_[c[0], c[:-1]]
        tr = np.maximum(h, pc) - np.minimum(l, pc)
        return pd.Series(tr).ewm(alpha=1 / 14, adjust=False).mean().values
    return memo(d, ("atr", tf), f)


def piv_k(d, tf, k):
    def f():
        _o, h, l, _c = d.arr[tf]
        def side(a):
            s = pd.Series(a)
            left = s.rolling(k).max().shift(1).values; right = s[::-1].rolling(k).max().shift(1).values[::-1]
            return np.flatnonzero((a > left) & (a >= right))
        return side(h), side(-l)
    return memo(d, ("piv", tf, k), f)


def line_px(d, r, T, tab):
    if r["形"] == "e2": return float(tab["e2"].at[r["id"], "e2_line_px"])
    i = tab["tri"].at[r["id"], "元のid"]; b = tab["bl"].loc[i]
    side = "upper" if tab["tc"].at[i, "確かめ_向き"] == "上" else "lower"
    slope = float(b[f"{side}_slope_pips_per_bar"]) / 100
    return float(b[f"{side}_b_px"]) + slope * (d.n_at(b["tf"], T) - d.n_at(b["tf"], ns(b[f"{side}_b_t"])))


# ---------------- 列 ----------------
def m9(vals, sg):
    """vals = (日の流れ, 日の形, 4時間の流れ, 4時間の形)"""
    df, ds, hf, hs = vals; want = "上" if sg > 0 else "下"
    flat = lambda f, s: f == "様子見" or s == "レンジ・崩れ"
    yn = lambda b: OK if b else NG
    a = df == want and hf == want
    b = hf == want if flat(df, ds) else a
    c = False if flat(df, ds) or flat(hf, hs) else a
    b2 = hf == want if df == "様子見" else a
    return yn(b), dict(a=yn(a), b=yn(b), c=yn(c), **{"b_流れだけ": yn(b2)}, 日の流れ=df, 日の形=ds, **{"4時間の流れ": hf, "4時間の形": hs})


def m10(d, T, sg):
    n = d.n_at("H4", T); _o, h, l, _c = d.arr["H4"]; got = {}; used = []; txt = []
    for k in (2, 5, 10):
        H, L = piv_k(d, "H4", k); H = H[H + k <= n - 1][-2:]; L = L[L + k <= n - 1][-2:]
        if len(H) < 2 or len(L) < 2: return "", {}, "山谷が2つ無い(左右%d)" % k
        used += [H[0], L[0]]
        up = sg * (h[H[1]] - h[H[0]]) > EPS and sg * (l[L[1]] - l[L[0]]) > EPS
        got[f"左右{k}"] = OK if up else NG
        txt.append(f"{k}:山{h[H[0]]:.3f}→{h[H[1]]:.3f} 谷{l[L[0]]:.3f}→{l[L[1]]:.3f}")
    if crosses(bstart(d, "H4", min(used)), T): return "", got, "データの穴をまたぐ"
    got["山谷"] = " / ".join(txt)
    return sum(got[f"左右{k}"] == OK for k in (2, 5, 10)), got, ""


def merge_same(P, a, 反対):
    """山谷の番号の並び P(古い順)で、同じ値がとなり合い、間(両端の足は含めない)に反対側の山谷(反対)が無い物は 1 つにする(古い方を残す)。"""
    Q = []
    for p in P:
        if Q and abs(a[p] - a[Q[-1]]) <= EPS and not any(Q[-1] < j < p for j in 反対): continue
        Q.append(p)
    return Q


def m16(d, T, sg, merge=True):
    n = d.n_at("M5", T)
    P = memo(d, ("m5p", sg), lambda: np.array(sorted(read.pivots(d, "M5")[1 if sg > 0 else 0])))
    P = P[P + read.WING["M5"] <= n - 1]
    a = d.arr["M5"][2 if sg > 0 else 1]
    if merge:
        O = memo(d, ("m5p", -sg), lambda: np.array(sorted(read.pivots(d, "M5")[1 if -sg > 0 else 0])))
        O = O[O + read.WING["M5"] <= n - 1]
        P = merge_same(P[-200:], a, O[-400:])
    P = P[-2:]
    if len(P) < 2: return UNK, {}, "谷が2つ無い"
    o = dict(前の時刻=st(d.end["M5"][P[0]]), 前の値段=round(float(a[P[0]]), 3), 後の時刻=st(d.end["M5"][P[1]]), 後の値段=round(float(a[P[1]]), 3))
    if crosses(bstart(d, "M5", P[0]), T): return UNK, o, "データの穴をまたぐ"
    return (OK if sg * (a[P[1]] - a[P[0]]) > EPS else NG), o, ""


def m17(d, T, lp):
    n1 = d.n_at("H1", T); atr = float(atr_own(d, "H1")[n1 - 1]); o = dict(線の値段=round(lp, 3), ATR_pips=round(100 * atr, 1)); hit = []; holes = False
    for tf in ("H1", "H4"):
        n = d.n_at(tf, T)
        for p in (20, 75):
            if n < p: return "", o, "足が足りない"
            v = float(d.arr[tf][3][n - p:n].mean()); o[f"{tf}_{p}"] = round(v, 3)
            holes |= crosses(bstart(d, tf, n - p), T)
            if abs(v - lp) <= .25 * atr + EPS: hit.append(f"{tf}_{p}")
    o["重なった名前"] = "・".join(hit)
    if holes: return "", o, "データの穴をまたぐ"
    return len(hit), o, ""


def candle_at(d, tf, i, atr):
    ob, hb, lb, cb = d.arr[tf]; s = i - 1
    X = pd.DataFrame(dict(o=ob[s:i + 1], h=hb[s:i + 1], l=lb[s:i + 1], c=cb[s:i + 1], t=d.end[tf][s:i + 1]))
    return CANDLE.candle(X, 1, atr[s:i + 1])


def m18(d, T, sg):
    n = d.n_at("H1", T); A = atr_own(d, "H1"); _o, h, l, _c = d.arr["H1"]
    tip = l if sg > 0 else h
    tw = any(abs(tip[i] - tip[i - 1]) <= .1 * A[i] + EPS for i in (n - 2, n - 1))
    K = [candle_at(d, "H1", i, A) for i in (n - 3, n - 2, n - 1)]
    harami = any("はらみ足" in k["names"] and k["colour"] == sg for k in K)
    wick = any((k["lw"] if sg > 0 else k["uw"]) > k["body"] + EPS and (k["lw"] if sg > 0 else k["uw"]) >= .5 - EPS for k in K)
    yn = lambda b: OK if b else NG
    o = dict(毛抜き=yn(tw), はらみ足=yn(harami), 長いひげ=yn(wick), はらみ足_色を見ない=yn(any("はらみ足" in k["names"] for k in K)), ATR_pips=round(100 * float(A[n - 1]), 1))
    if crosses(bstart(d, "H1", n - 4), T): return UNK, o, "データの穴をまたぐ"
    return yn(tw or harami or wick), o, ""


def m19(d, T, sg, px, h4flow, k31_px):
    a = GK.answer(d, T, sg, px)
    if not a["ok"]: return NA, {}, "4時間足の波が読めない"
    w = a["w"]
    if w["dir"] != sg: return NA, {}, "4時間足の波の向きが入る向きと逆"
    if h4flow == ("下" if sg > 0 else "上"): return NA, {}, "K08 の 4時間足の向きが逆(決め72)"
    e4 = d.end["H4"]; n = d.n_at("H4", T); _o, h, l, c = d.arr["H4"]
    s = int(np.searchsorted(e4, ns(w["start_t"]), "left")); z = min(int(np.searchsorted(e4, ns(w["end_t"]), "left")), n - 1)
    o = dict(波の始まりの時刻=w["start_t"], 波の始まりの値段=round(float(w["start_px"]), 3), 波の終わりの時刻=w["end_t"])
    H, L = piv_k(d, "H4", read.WING["H4"]); P = H if sg > 0 else L; P = P[(P < s) & (P + read.WING["H4"] <= n - 1)]
    if not len(P): return UNK, o, "前の山谷が無い"
    j = int(P[-1]); v = float((h if sg > 0 else l)[j]); seg = c[s:z + 1]
    far = float(seg.max() if sg > 0 else seg.min()) if len(seg) else float("nan")
    o.update(前の山谷の時刻=st(e4[j]), 前の山谷の値段=round(v, 3), 一番先の終値="" if not len(seg) else round(far, 3))
    if k31_px == "" or abs(float(w["start_px"]) - float(k31_px)) > 5e-4: return UNK, o, "波の始まりの値段が45項目の表(K31)と違う(2021年の足が要る)"
    if crosses(bstart(d, "H4", j), T): return UNK, o, "データの穴をまたぐ"
    return (OK if len(seg) and sg * (far - v) > EPS else NG), o, ""


def m20(d, T, sg, lp):
    n = d.n_at("H1", T); A = atr_own(d, "H1"); op, h, l, c = d.arr["H1"]
    o = dict(線の値段=round(lp, 3)); a = max(n - 250, 1)
    i = np.arange(a, n)
    big = i[(sg * (c[i] - op[i]) >= 1.5 * A[i] - EPS) & (sg * (c[i - 1] - op[i - 1]) < -EPS)]
    live = []
    for k in big:
        lo, hi = float(l[k - 1]), float(h[k - 1]); far = lo if sg > 0 else hi
        if not (sg * (c[k:n] - far) < -EPS).any(): live.append((lo, hi, int(k - 1)))
    inz = [z for z in live if z[0] - EPS <= lp <= z[1] + EPS]
    o["帯の本数"] = len(live)
    if inz:
        lo, hi, k = inz[-1]; o.update(入った帯の下=round(lo, 3), 入った帯の上=round(hi, 3), 入った帯の時刻=st(d.end["H1"][k]))
    if n < 250: return UNK, o, "足が足りない"
    if crosses(bstart(d, "H1", a - 1), T): return UNK, o, "データの穴をまたぐ"
    return (OK if inz else NG), o, ""


def m21(d, T, sg):
    q = FA2.level(d, T, "M5", sg, True); p = FA2.k14_pack(d, "M5", q)
    o = dict(値段=p["px"], 値段の足=p["t"], 割った足=p["brk"])
    if q is None: return UNK, o, "5分足の押し安値/戻り高値が見つからない"
    if crosses(bstart(d, "M5", q[1]), T): return UNK, o, "データの穴をまたぐ"
    return p["ans"], o, ""


def m22(d, T, sg):
    o = {}; got = False; hole = False
    for tf in ("M1", "M5", "M15"):
        n = d.n_at(tf, T); i = n - 1
        if tf == "M1": A = atr_own(d, "M1")
        else: A = d.X["atr"][tf]; assert len(A) == len(d.arr[tf][0])
        k = candle_at(d, tf, i, A); rev = GB2.is_rev36(k, sg); got |= rev
        hole |= crosses(bstart(d, tf, i - 1), T)
        name = "・".join(k["names"]) or ("片側のひげ" if rev else "名前なし")
        o[tf] = f"{st(d.end[tf][i])} {name} {OK if rev else NG}"
    stale = (T - d.end["M1"][d.n_at("M1", T) - 1]) > np.timedelta64(3, "m")
    if hole: return UNK, o, "データの穴をまたぐ"
    if stale: return UNK, o, "直前の1分足が3分より古い"
    return (OK if got else NG), o, ""


def one(d, r, tab, m9_vals=None, lp=None, k31_px=None):
    T = ns(r["入る時刻_utc"]); sg = 1 if r["向き"] == "買い" else -1; px = float(r["入る値段"])
    if lp is None: lp = line_px(d, r, T, tab)
    o = dict(id=r["id"], 形=r["形"], 向き=r["向き"], 入る時刻_utc=r["入る時刻_utc"])
    if m9_vals is None:
        k = tab["k47"].loc[r["id"]]; m9_vals = (k["日_流れ"], k["日_形"], k["4時間_流れ"], k["4時間_形"])
    v, mat = m9(m9_vals, sg)
    res = dict(M9=(v, mat, ""), M10=m10(d, T, sg), M16=m16(d, T, sg), M17=m17(d, T, lp), M18=m18(d, T, sg),
               M19=m19(d, T, sg, px, m9_vals[2], tab["k31"].at[r["id"], "K31_波の始まりの値段"] if k31_px is None else k31_px), M20=m20(d, T, sg, lp), M21=m21(d, T, sg), M22=m22(d, T, sg))
    for m in ORDER:
        v, mat, why = res[m]
        o[m] = v; o[f"{m}_理由"] = why
        for x in MAT[m]: o[f"{m}_{x}"] = mat.get(x, "")
    return {c: str(o[c]) for c in COLS}


def build(budget):
    p = WORK / "build2.pkl"; got = pickle.loads(p.read_bytes()) if p.exists() else {}
    R = main_rows(); tab = tables(); _m1, d = base()
    for r in R:
        if r["id"] in got: continue
        if time.time() - T0 > budget: break
        got[r["id"]] = one(d, r, tab)
    p.write_bytes(pickle.dumps(got)); print("済み", len(got), "/", len(R), f"{time.time() - T0:.0f}秒")
    return len(got) == len(R)


HEAD = ("# 実験。観測専用 / 売買未使用。手順IX(M9・M10・M16〜M22)。勝ち負けは無い。作り方 code/step_ix_m2.py。"
        "使った表と列: step_dw7_main(id,形,向き,入る時刻_utc,入る値段,組_合わせ) step_bj_e2(e2_line_px) "
        "step_cx2_trirows5(元のid) step_bl_tri(tf,c_side,upper/lower の b_t・b_px・slope) step_k47_facts(日_流れ,日_形,4時間_流れ,4時間_形) "
        "部品: step_gb_k31.answer(M19) step_fa2_cols.level・k14_pack(M21) step_gb2.is_rev36(M22) missing_items.candle(M18,M22)。"
        "足は data/ohlc/fxcm_m1 2022〜2024(2024-02-01 より前)だけ。穴の決め = code/step_ix_base.py。M番号_前 = 直し 1 の前の値、M番号_前2 = 直し 2 の前の値、M番号_前3 = 直し 3 の前の値。"
        "直し 2: M16 は間に反対側の山谷が無い同じ値だけまとめる・M17 と M20 の三角の線は step_cx2_tri_confirmed の確かめ_向きの側・M19 は波の始まりの値段が step_gb5_cols の K31_波の始まりの値段と違えば分からない(直し 3 の 29。時刻だけの違いは数える)。\n")


def read_out():
    return pd.read_csv(OUT, comment="#", dtype=str, keep_default_na=False)


def out():
    got = pickle.loads((WORK / "build2.pkl").read_bytes()); R = main_rows()
    X = pd.DataFrame([got[r["id"]] for r in R], columns=COLS)
    old = read_out().set_index("id")
    for m in ORDER:
        X[f"{m}_前"] = X.id.map(old[f"{m}_前"] if f"{m}_前" in old.columns else old[m]).values
        now = old[m].reindex(X.id).values
        if f"{m}_前2" in old.columns: X[f"{m}_前2"] = X.id.map(old[f"{m}_前2"]).values
        if f"{m}_前3" in old.columns: X[f"{m}_前3"] = X.id.map(old[f"{m}_前3"]).values
        elif (X[m].values != now).any(): X[f"{m}_前3"] = now
    OUT.write_bytes(gzip.compress((HEAD + X.to_csv(index=False)).encode(), mtime=0))
    for m in ORDER:
        s = X[m]
        if m in NUM: print(m, "分かれ", pd.to_numeric(s[s != ""]).value_counts().sort_index().to_dict(), "空", int((s == "").sum()))
        else: print(m, s.value_counts().to_dict())
        ch = X[X[m] != X[f"{m}_前"]]
        if len(ch): print("   前と違う", len(ch), ch.groupby([f"{m}_前", m]).size().to_dict(), "理由", ch[f"{m}_理由"].value_counts().to_dict())


# ---------------- 後の足を消す ----------------
def pick60():
    R = main_rows()
    return [R[i] for i in np.sort(np.random.RandomState(20270102).choice(len(R), 60, replace=False))]


def flows(d, T, sg):
    b = BH.bar_cols(d, T, sg)
    return (b["k08_d_flow"], b["k08_d_shape"], b["k08_h4_flow"], b["k08_h4_shape"])


def cut(budget):
    """入る時刻以後に始まった1分足を全部消して作り直し、60行を比べる。M9 の値は表の流れなので、流れの計算は全部の足と切った足で別に比べる。"""
    t0 = time.time(); p = WORK / "cut2.pkl"; got = pickle.loads(p.read_bytes()) if p.exists() else {}
    full = pickle.loads((WORK / "build2.pkl").read_bytes()); tab = tables(); m = read_m1(); _x, d = base()
    for r in pick60():
        if r["id"] in got: continue
        if time.time() - t0 > budget: break
        T = pd.Timestamp(r["入る時刻_utc"]); m2 = m[m.t < T].reset_index(drop=True); assert m2.t.max() < T
        d2 = make_d(m2); tn = ns(r["入る時刻_utc"]); sg = 1 if r["向き"] == "買い" else -1
        new = one(d2, r, tab)
        bad = [(c, full[r["id"]][c], new[c]) for c in COLS if full[r["id"]][c] != new[c]]
        if flows(d, tn, sg) != flows(d2, tn, sg): bad.append(("M9の流れ", flows(d, tn, sg), flows(d2, tn, sg)))
        got[r["id"]] = bad
        p.write_bytes(pickle.dumps(got))
    bad = {k: v for k, v in got.items() if v}
    print("後の足を消す", len(got), "/ 60 行 違う行", len(bad), list(bad.items())[:4])
    return len(got) == 60, len(bad)


# ---------------- 鏡の試し(本物の場面。値段だけ。勝ち負けは無い)----------------
FLIPW = {"上": "下", "下": "上"}
PRICE = {"M16_前の値段", "M16_後の値段", "M17_線の値段", "M17_H1_20", "M17_H1_75", "M17_H4_20", "M17_H4_75", "M19_波の始まりの値段",
         "M19_前の山谷の値段", "M19_一番先の終値", "M20_線の値段", "M21_値段"}
FLIPTEXT = {"M9_日の流れ", "M9_4時間の流れ"}


def same_cell(col, a, b):
    """a = 元、b = 逆の世界。値段は符号を戻す。帯の下と上は入れ替わる(呼ぶ側で入れ替え済み)。"""
    if col in FLIPTEXT: return FLIPW.get(b, b) == a
    if col in PRICE or col in ("M20_入った帯の下", "M20_入った帯の上"):
        if a == "" or b == "": return a == b
        return abs(float(a) + float(b)) <= 2e-3
    if col == "M10_山谷": return True                      # 値段の文。左右2・5・10 の ○× で比べる
    if col.startswith("M22_") and col[4:] in ("M1", "M5", "M15"):
        x, y = a.split(), b.split(); sw = str.maketrans("上下陽陰", "下上陰陽")      # 型の名前は上下で呼び名が入れ替わる(下ヒゲ↔上ヒゲ、陽↔陰)
        return x[0] == y[0] and x[-1] == y[-1] and sorted(x[1].split("・")) == sorted(y[1].translate(sw).split("・"))
    return a == b


def mirror(budget):
    t0 = time.time(); p = WORK / "mirror2.pkl"; got = pickle.loads(p.read_bytes()) if p.exists() else {}
    full = pickle.loads((WORK / "build2.pkl").read_bytes()); tab = tables(); _x, d = base(); d2 = d.mirror(); d2.off = d.off
    R = main_rows()
    for r in R:
        if r["id"] in got: continue
        if time.time() - t0 > budget: break
        # 線の値段(三角は足の番号から出すので、逆の世界でも同じ番号になる)
        lp = line_px(d, r, ns(r["入る時刻_utc"]), tab)
        flip = {"買い": "売り", "売り": "買い"}
        r2 = dict(r, 向き=flip[r["向き"]]); r2["入る値段"] = str(-float(r["入る値段"]))
        k = tab["k47"].loc[r["id"]]
        vals = (FLIPW.get(k["日_流れ"], k["日_流れ"]), k["日_形"], FLIPW.get(k["4時間_流れ"], k["4時間_流れ"]), k["4時間_形"])
        k31 = tab["k31"].at[r["id"], "K31_波の始まりの値段"]
        new = one(d2, r2, tab, m9_vals=vals, lp=-lp, k31_px="" if k31 == "" else str(-float(k31)))
        new["M20_入った帯の下"], new["M20_入った帯の上"] = new["M20_入った帯の上"], new["M20_入った帯の下"]
        row = full[r["id"]]
        got[r["id"]] = [(c, row[c], new[c]) for c in COLS if c != "向き" and not same_cell(c, row[c], new[c])]
    p.write_bytes(pickle.dumps(got))
    bad = [(k, v) for k, v in got.items() if v]
    cols = pd.Series([c for _k, v in bad for c, _a, _b in v], dtype=str).value_counts().to_dict()
    print("M9〜M22 鏡の試し", len(got), "/", len(R), "行 違う行", len(bad), cols, bad[:3])
    return len(got) == len(R), len(bad)


def synthetic():
    """手で作った山谷で、M16 のまとめ方を確かめる。-> 違いの数"""
    a = np.array([10.0, 9.0, 9.0, 9.0, 8.0, 8.5, 8.5])
    cases = [(merge_same([0, 1, 2, 3], a, []), [0, 1]), (merge_same([0, 1, 4, 5, 6], a, []), [0, 1, 4, 5]),
             (merge_same([1, 4, 2], a, []), [1, 4, 2]), (merge_same([], a, []), []),
             (merge_same([1, 3], a, [2]), [1, 3]), (merge_same([1, 2, 3], a, [0]), [1]), (merge_same([1, 3], a, [3]), [1]),     # 間に反対側があれば残す・外や端なら 1 つ
             (merge_same([1, 2, 3], a, [2.5]), [1, 3])]
    bad = [(i, x, y) for i, (x, y) in enumerate(cases) if list(x) != y]
    return len(bad), bad


def test(budget=45.0):
    t0 = time.time()
    n, bad = synthetic(); print("M16 のまとめ方(手で作った例) 違い", n, bad)
    if not build(budget): print("test 途中(同じ命令で続き)"); return
    d1, n1 = cut(max(budget - (time.time() - t0) - (0 if (WORK / "cut2.pkl").exists() else 0), 0) * .6)
    left = budget - (time.time() - t0)
    d2, n2 = mirror(left) if left > 5 else (False, 0)
    print("test 終わり" if d1 and d2 else "test 途中(同じ命令で続き)", "違いの合計", n + n1 + n2)


def m16_stats():
    """M16 を、まとめる前とまとめた後で数える(全 1,693 行)。"""
    R = main_rows(); _x, d = base(); rows = []
    for r in R:
        T = ns(r["入る時刻_utc"]); sg = 1 if r["向き"] == "買い" else -1
        a, oa, _ = m16(d, T, sg, merge=False); b, ob, _ = m16(d, T, sg)
        near = bool(oa) and oa["前の値段"] == oa["後の値段"]
        gap = (ns(oa["後の時刻"]) - ns(oa["前の時刻"])) / np.timedelta64(1, "m") if near else None
        rows.append((r["id"], r["向き"], a, b, near, gap))
    X = pd.DataFrame(rows, columns=["id", "向き", "前", "後", "同じ値", "分"])
    g = X[X["同じ値"]]
    print("同じ値の2つを比べていた行", len(g), "間の分 10以内", int((g["分"] <= 10).sum()), "60超", int((g["分"] > 60).sum()), "最大", g["分"].max(),
          "まとめて変わった行", X[X["前"] != X["後"]].groupby(["前", "後"]).size().to_dict())


if __name__ == "__main__":
    WORK.mkdir(parents=True, exist_ok=True)
    mode = sys.argv[1]; sec = float(sys.argv[2]) if len(sys.argv) > 2 else 45
    {"build": lambda: build(sec), "out": out, "cut": lambda: cut(sec), "mirror": lambda: mirror(sec), "test": lambda: test(sec), "m16": m16_stats}[mode]()
