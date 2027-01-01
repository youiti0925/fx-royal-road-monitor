"""実験。観測専用 / READY通知不可 / 売買未使用。手順BI2(D64 の残り): K31・K25/K38・K22・K27 に比べる列を足す。
元の列・表・共有コードは変えない。止める条件ではない。勝ち負けは計算しない。行の時刻までに閉じた足だけ。
python -B step_bi2_table.py part DIR i n / merge DIR n / cut DIR i n / cmp"""
import gzip
import importlib.util
import pickle
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
TAB = HERE / "tables"


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


B = _load("v7bi2B", HERE / "code/step_bi_table.py")
F, S, read, np, pd, I = B.F, B.S, B.read, B.np, B.pd, B.I
OK, NG, NA, CACHE, EPS = B.OK, B.NG, B.NA, B.CACHE, 1e-9
OVER = .0011                                   # 端より先と数える幅(円)。0.11pips。AIの仮(点検役と同じ)
KS = (1, 2, 4)                                 # 近い=5分足ATRの何倍以内か。AIの仮
HEAD = ("# 実験。観測専用 / READY通知不可 / 売買未使用。手順BI2。比べる列で、止める条件ではない。勝ち負けは計算していない。決め方 ../notes/step_bi2.md\n")
yn = B.yn


def base():
    return pd.read_csv(TAB / "step_bi_table.csv.gz", comment="#", dtype=str, keep_default_na=False,
                       usecols=["id", "time_utc", "side", "tf", "k27_line_tf", "k27_brk", "k25a_pattern", "k31B_depth", "k22_slant", "k22_neck"])


# ---------------- (1) K31 ----------------
def span(d, T, w):
    """始点の5分足の次から端の5分足の手前まで。5分足が始まる前は4時間足。-> (時刻, 上, 下) と、端を含む5分足までの物"""
    st_t, end_t = np.datetime64(w["start_t"], "ns"), np.datetime64(w["end_t"], "ns"); e5 = d.end["M5"]; e4 = d.end["H4"]
    _, h5, l5, _ = d.arr["M5"]; _, h4, l4, _ = d.arr["H4"]; n5 = d.n_at("M5", T)
    old = (e4 > st_t) & (e4 < end_t) & (e4 <= e5[0]); new = (e5[:n5] > st_t) & (e5[:n5] <= end_t)
    t = np.concatenate([e4[old], e5[:n5][new]]); hi = np.concatenate([h4[old], h5[:n5][new]]); lo = np.concatenate([l4[old], l5[:n5][new]])
    return t, hi, lo, int((t < end_t).sum())


def pull_back(d, T, w):
    """端の後の一番深い値段(read.wave_big と同じ数え方)。"""
    st = w["dir"]; Ft = np.datetime64(w["end_t"], "ns"); n5 = d.n_at("M5", T); _, h5, l5, c5 = d.arr["M5"]
    s5 = int(np.searchsorted(d.end["M5"], Ft))
    if s5 < n5 and d.end["M5"][s5] == Ft and Ft > d.end["M5"][0] - np.timedelta64(1, "ns"):
        pb, after = float(c5[s5]), (l5 if st > 0 else h5)[s5 + 1:n5]
    else:
        e = int(np.searchsorted(d.end["H4"], Ft)); n = d.n_at("H4", T); _, h, l, c = d.arr["H4"]
        pb, after = float(c[e]), (l if st > 0 else h)[e + 1:n]
    if len(after): pb = float(min(pb, after.min()) if st > 0 else max(pb, after.max()))
    return pb


def k31(d, T, sg, want_depth):
    w = read.wave_big(d, "H4", T); x = dict(d=d, sg=sg, R=dict(T=str(T)[:19]))
    o = dict(k31B_over_pips="", k31B_over=NA, k31B_onebar=NA, k31C_start_px="", k31C_end_px="")
    wc = w
    if w["dir"] != 0 and w["ok"]:
        assert f"{w['depth']:.3f}" == want_depth
        st, Fp = w["dir"], w["end_px"]; t, hi, lo, k = span(d, T, w); far, near = (hi, lo) if st > 0 else (lo, hi)
        past = np.flatnonzero(st * (far[:k] - Fp) > OVER)
        over = float((st * (far[past] - Fp)).max()) if len(past) else 0.0
        o.update(k31B_over_pips=round(100 * over, 1), k31B_over=yn(over > 0), k31B_onebar=yn(bool(w["one_bar"])))
        if len(past):
            seg = near[past[-1] + 1:]; j = past[-1] + 1 + int(np.argmin(st * seg)); start = float(near[j]); size = st * (Fp - start)
            pb = pull_back(d, T, w)
            assert abs(st * (Fp - pb) / (st * (Fp - w["start_px"])) - w["depth"]) < .002, (w["depth"], pb)
            if size > 0:
                band = sorted([Fp - st * .5 * size, Fp - st * .618 * size])
                wc = dict(w, start_px=start, start_t=str(t[j])[:16], depth=round(float(st * (Fp - pb) / size), 3), band_lo_px=band[0], band_hi_px=band[1])
            else: wc = dict(dir=st, ok=0)
        if wc["ok"]: o.update(k31C_start_px=round(wc["start_px"], 3), k31C_end_px=round(wc["end_px"], 3))
    o.update(B.k31_split(x, wc, "k31C"))
    return o


# ---------------- (2) K38 の名前を線の傾きで ----------------
def slope_name(d, tf, U, Dn, born):
    """step_bn の name_b と同じ付け方(2点の差が ATR×0.25 以内なら平ら)。呼び名の「くさび」は元の表の「ウェッジ」にそろえる。"""
    atr = float(d.X["atr"][tf][born - 1 - d.off.get(tf, 0)])
    u, l = (0 if abs(v) <= .25 * atr + EPS else 1 if v > 0 else -1 for v in (ln[3] * (ln[2] - ln[0]) for ln in (U, Dn)))
    return {(0, 1): "上昇三角", (-1, 0): "下降三角", (-1, 1): "対称三角", (1, 1): "上昇ウェッジ", (-1, -1): "下降ウェッジ",
            (0, 0): "両方平ら(三角でない)", (0, -1): "広がる(型でない)", (1, 0): "広がる(型でない)", (1, -1): "広がる(型でない)"}[(u, l)]


def k38(d, T, tf, q, L, orig):
    o = dict(k38_name_slope="", k38_lines="", k38_slope_differs=NA)
    n = d.n_at(tf, T)
    if "フラッグ" in orig: o.update(k38_name_slope=orig, k38_lines="型の2本(旗は付け直さない)"); return o
    if q["name"] != "なし":
        o.update(k38_name_slope=slope_name(d, tf, q["U"], q["Dn"], n - q["ago"]), k38_lines="型の2本")
        if "三角" in orig or "ウェッジ" in orig: o["k38_slope_differs"] = yn(o["k38_name_slope"] != orig)
        return o
    U, D = L["upper"], L["lower"]
    if U and D:
        a, b = U[0]["ln"], D[0]["ln"]; left = max(a[0], b[0]); w0 = I.v6h.at(a, left) - I.v6h.at(b, left); wn = I.v6h.at(a, n) - I.v6h.at(b, n)
        if w0 > 0 and wn <= .75 * w0 + EPS:
            o.update(k38_name_slope=slope_name(d, tf, a, b, max(U[0]["born"], D[0]["born"])), k38_lines="型なしの上下1本ずつ(狭くなる組)")
    return o


# ---------------- (3) K22 近いか ----------------
def level_px(d, T):
    """read.levels(raw=True) の線の値段だけ(H4・H1・M15 の確定した山谷)。触れ方などは数えないので速い。"""
    out = []
    for tf in ("H4", "H1", "M15"):
        off = d.off.get(tf, 0); n = d.n_at(tf, T); _, h, l, c = d.arr[tf]; m = n - off; a = max(0, m - read.LEVEL_LOOK[tf])
        for P, px in zip(read.pivots(d, tf), (h, l)):
            out += [float(px[q]) for q in P if a <= q - off and q - off + read.WING[tf] <= m - 1]
    return out


def k22(d, T, tf, L, N):
    n = d.n_at(tf, T); n5 = d.n_at("M5", T); now = float(d.arr["M5"][3][n5 - 1]); A = float(d.X["atr"]["M5"][n5 - 1])
    got = dict(slant=[I.v6h.at(e["ln"], n) for e in L["upper"] + L["lower"]], horizontal=level_px(d, T),
               neck=[x["neck_px"] for x in (N["tops"], N["bottoms"]) if x["name"] != "なし"])
    o = dict(k22_atr5_pips=round(100 * A, 2))
    for kind, P in got.items():
        dist = min((abs(p - now) / A for p in P), default=None)
        o[f"k22_{kind}_dist_atr5"] = "" if dist is None else round(float(dist), 2)
        for k in KS: o[f"k22_{kind}_near_{k}"] = yn(dist is not None and dist <= k + EPS)
    return o


# ---------------- (4) K27 値幅の平均 ----------------
def k27(d, ltf, brk):
    ref = d.n_at(ltf, np.datetime64(brk, "ns") - np.timedelta64(5, "m")); _, h, l, _ = d.arr[ltf]
    ratio = float((h[ref - 10:ref] - l[ref - 10:ref]).mean() / (h[ref - 20:ref - 10] - l[ref - 20:ref - 10]).mean())
    return dict(k27_squeeze_body_10_ratio=round(ratio, 3), k27_squeeze_body_10=yn(ratio < 1))


def row(d, r):
    T = np.datetime64(r["time_utc"], "ns"); sg = 1 if r["side"] == "買い" else -1; tf = r["tf"]
    q = read.pattern(d, T, tf); assert q["name"] == r["k25a_pattern"]
    L = read.slants(d, T, tf); read.add_pattern_lines(d, T, tf, L, q); assert yn(bool(L["upper"] or L["lower"])) == r["k22_slant"]
    N = read.necks(d, T, tf); assert yn(any(N[k]["name"] != "なし" for k in ("tops", "bottoms"))) == r["k22_neck"]
    o = dict(id=r["id"])
    o.update(k31(d, T, sg, r["k31B_depth"])); o.update(k38(d, T, tf, q, L, r["k25a_pattern"])); o.update(k22(d, T, tf, L, N)); o.update(k27(d, r["k27_line_tf"], r["k27_brk"]))
    return o


def part(folder, i, n):
    d = F.load(CACHE); rows = [row(d, r) for r in base().to_dict("records")[i::n]]
    (Path(folder) / f"p{i}.pkl").write_bytes(pickle.dumps(rows)); print("part", i, len(rows))


def merge(folder, n):
    rows = [x for i in range(n) for x in pickle.loads((Path(folder) / f"p{i}.pkl").read_bytes())]
    order = {v: k for k, v in enumerate(base().id)}; rows.sort(key=lambda x: order[x["id"]])
    T = pd.DataFrame(rows); assert len(T) == 9585 and T.id.is_unique
    (TAB / "step_bi2_table.csv.gz").write_bytes(gzip.compress((HEAD + T.to_csv(index=False)).encode(), mtime=0))
    cols = [c for c in T.columns[1:] if not c.endswith(("_px", "_pips", "_depth", "_atr5", "_ratio"))]
    out = [dict(column=c, value=v if v != "" else "(空)", rows=int(k)) for c in cols for v, k in T[c].astype(str).value_counts().sort_index().items()]
    pd.DataFrame(out).to_csv(TAB / "step_bi2_counts.csv", index=False)
    for c in cols: print(c, T[c].astype(str).value_counts().to_dict())


def cut(folder, i, n):
    m1, c = S.load(CACHE); d = read.prep(c); A = base(); pick = A.iloc[np.sort(np.random.RandomState(20270109).choice(len(A), 30, replace=False))]
    bad = []
    for r in pick.to_dict("records")[i::n]:
        T = pd.Timestamp(r["time_utc"]); full = row(d, r)
        m2 = m1[m1.t < T].reset_index(drop=True); got = row(read.prep(read.v5.C(m2, T)), r)
        diff = {k: (full[k], got[k]) for k in full if str(full[k]) != str(got[k])}
        if diff: bad.append((r["id"], diff))
    print("分け", i, "確かめた", len(pick.iloc[i::n]), "行。違う行", len(bad), bad[:3])


def cmp():
    D = pd.read_csv(TAB / "step_bi_wave_over_by_designer.csv", dtype={"id": str})
    T = pd.read_csv(TAB / "step_bi2_table.csv.gz", comment="#", dtype=str, keep_default_na=False)
    m = D.merge(T, on="id"); m["mine"] = m.k31B_over; m["p"] = pd.to_numeric(m.k31B_over_pips, errors="coerce")
    print("点検役 w × 私の k31B_over"); print(m.groupby(["w", "mine"]).size())
    a = m[(m.w == "越えている")]; diff = a[(a.mine != OK) | ((a.p - a.pips).abs() > .15)]
    print("越えている 277 のうち 違う行", len(diff)); print(diff[["id", "pips", "mine", "p"]].head(20).to_string())
    b = m[(m.w == "よい") & (m.mine == OK)]; print("よい→越えあり", len(b)); print(b[["id", "p"]].head(20).to_string())
    e = m[(m.w == "見つからない")]; print("見つからない 498", e.mine.value_counts().to_dict(), "越え幅", e.p[e.mine == OK].describe().round(1).to_dict())
    print("表全体 越え", (T.k31B_over == OK).sum(), "点検役の表に無い行の越え", ((T.k31B_over == OK) & ~T.id.isin(D.id)).sum())
    same = T[T.k31B_over == NG]; S_ = pd.read_csv(TAB / "step_bi_table.csv.gz", comment="#", dtype=str, keep_default_na=False).set_index("id")
    bad = sum((same[f"k31C_{k}"].values != S_.loc[same.id, f"k31B_{k}"].values).sum() for k in ("depth", "state", "reach50", "in_zone", "past618", "past786"))
    print("越えが無い行", len(same), "の C と B の違い", bad)


if __name__ == "__main__":
    a = sys.argv
    if a[1] == "part": part(a[2], int(a[3]), int(a[4]))
    elif a[1] == "merge": merge(a[2], int(a[3]))
    elif a[1] == "cut": cut(a[2], int(a[3]), int(a[4]))
    else: cmp()
