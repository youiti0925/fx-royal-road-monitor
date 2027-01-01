"""実験。観測専用 / READY通知不可 / 売買未使用。手順BU: 首の型(二つの山・二つの底・三尊・逆三尊)の見方の列と、線の型の「平ら」を型の高さの10%にした名前。
どれも止める条件ではない。場面の時刻までに閉じた足だけ。数字(20本・0.5ATR・半分・10%・1倍)は指示された AI の仮と前のアプリの値。
python -B step_bu_neck.py part i n / merge n / cut i n / pics"""
import gzip
import importlib.util
import pickle
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"; OUT = HERE.parents[1] / "docs/research/v7_scenes/step_bu"
_sp = importlib.util.spec_from_file_location("v7bubi", HERE / "code/step_bi_table.py")
BI = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(BI)
F, read, np, pd, S = BI.F, BI.read, BI.np, BI.pd, BI.S
EPS = BI.EPS
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/step_bu")
NECK = ["二つの山", "二つの底", "三尊", "逆三尊"]
SIDE_BARS, HEAD_ATR, WICK_PART, FLAT_PART, TREND_MULT, BACK = 20, .5, .5, .10, 1.0, 210
COLS = ["neck_trend_ratio", "neck_trend_bars", "neck_trend_before", "neck_extreme_excess_atr", "neck_is_extreme", "neck_head_out_atr", "neck_head_out", "neck_height_atr", "neck_wick_ratio", "neck_wick_only"]
yn = lambda b: "○" if b else "×"


def rows_in():
    r = lambda p, c: pd.read_csv(TAB / p, comment="#", dtype=str, keep_default_na=False, usecols=c)
    X = r("step_bi_table.csv.gz", ["id", "time_utc", "side", "tf", "k38_name"]).merge(r("step_bi2_table.csv.gz", ["id", "k38_name_slope", "k38_lines"]), on="id", validate="one_to_one")
    assert len(X) == 9585 and X.time_utc.max() < "2024-02-01"
    return X.to_dict("records")


def neck_shape(d, r):
    """首の型を読み直して、印の足(山谷)・首・高さを返す。"""
    T = np.datetime64(r["time_utc"], "ns"); tf = r["tf"]; base = r["k38_name"].split("(")[0]
    top = base in ("二つの山", "三尊"); q = read.necks(d, T, tf)["tops" if top else "bottoms"]
    assert q["name"] == r["k38_name"], (r["id"], q["name"], r["k38_name"])
    P = [int(p) for p in read.pivots(d, tf)[0 if top else 1]]; t = lambda p: str(d.end[tf][p])[:16]
    a = next(p for p in P if t(p) == q["a_t"]); b = next(p for p in P if t(p) == q["b_t"]); pts = sorted(p for p in P if a <= p <= b)
    return dict(base=base, top=top, tf=tf, n=d.n_at(tf, T), a=a, b=b, pts=pts, neck_px=float(q["neck_px"]))


def neck_cols(d, r):
    s = neck_shape(d, r); tf, a, b, pts, n = s["tf"], s["a"], s["b"], s["pts"], s["n"]; sg = 1 if s["top"] else -1
    o_, h, l, c = d.arr[tf]; atr = float(d.X["atr"][tf][n - 1])
    hi, lo = (h, l) if sg > 0 else (-l, -h); body = np.maximum(sg * o_, sg * c); neck = sg * s["neck_px"]
    ext = float(max(hi[p] for p in pts)); H = ext - neck
    # a: 型の最初の山谷から後ろへ、型の一番高い所(底の型は一番安い所)を超える足の手前まで(最大210本)の、首の側の端まで
    start = max(0, a - BACK); over = np.flatnonzero(hi[start:a] > ext + EPS)
    left = start + int(over[-1]) + 1 if len(over) else start
    move = float(hi[a] - lo[left:a].min()) if left < a else 0.0
    excess = float(hi[max(0, a - SIDE_BARS):b + 1].max()) - ext
    wick = max(float(hi[p] - body[p]) for p in pts) / H
    o = dict(neck_trend_ratio=round(move / H, 2), neck_trend_bars=a - left, neck_trend_before=yn(move >= TREND_MULT * H - EPS),
             neck_extreme_excess_atr=round(excess / atr, 2), neck_is_extreme=yn(excess <= EPS), neck_height_atr=round(H / atr, 2),
             neck_wick_ratio=round(wick, 2), neck_wick_only=yn(wick >= WICK_PART - EPS))
    if s["base"] in ("三尊", "逆三尊"):
        assert len(pts) == 3
        out = float(min(hi[pts[1]] - hi[pts[0]], hi[pts[1]] - hi[pts[2]])) / atr
        o.update(neck_head_out_atr=round(out, 2), neck_head_out=yn(out >= HEAD_ATR - EPS))
    else: o.update(neck_head_out_atr="", neck_head_out="対象外")
    return o


def flat_name(d, r):
    """step_bi2 の線と同じ2本で、平らの決まりだけ「線の2点の差が型の高さ(左端の幅)の10%以内」にした名前。"""
    if "フラッグ" in r["k38_name_slope"]: return r["k38_name_slope"]
    T = np.datetime64(r["time_utc"], "ns"); tf = r["tf"]; q = read.pattern(d, T, tf)
    if r["k38_lines"].startswith("型の2本"): U, Dn = q["U"], q["Dn"]
    else:
        L = read.slants(d, T, tf); read.add_pattern_lines(d, T, tf, L, q); U, Dn = L["upper"][0]["ln"], L["lower"][0]["ln"]
    left = max(U[0], Dn[0]); H = read.v6h.at(U, left) - read.v6h.at(Dn, left)
    if not H > 0: return "高さが出ない"
    u, v = (0 if abs(ln[3] * (ln[2] - ln[0])) <= FLAT_PART * H + EPS else 1 if ln[3] > 0 else -1 for ln in (U, Dn))
    return {(0, 1): "上昇三角", (-1, 0): "下降三角", (-1, 1): "対称三角", (1, 1): "上昇ウェッジ", (-1, -1): "下降ウェッジ",
            (0, 0): "両方平ら(三角でない)", (0, -1): "広がる(型でない)", (1, 0): "広がる(型でない)", (1, -1): "広がる(型でない)"}[(u, v)]


def row(d, r):
    o = dict(id=r["id"], time_utc=r["time_utc"], side=r["side"], tf=r["tf"], k38_name=r["k38_name"], k38_name_slope=r["k38_name_slope"])
    o.update(neck_cols(d, r) if r["k38_name"].split("(")[0] in NECK else {k: "対象外" for k in COLS})
    o["k38_name_flat_height"] = flat_name(d, r) if r["k38_name_slope"] else ""
    return o


# ---------------- 絵 ----------------
def pics(d):
    F.setup(); plt = F.plt
    X = pd.DataFrame(rows_in()); used = pd.read_csv(TAB / "step_bs_answers.csv", dtype=str)
    used = used[used.type.isin(NECK)]; by = {x["id"]: x for x in X.to_dict("records")}
    seen = [neck_shape(d, by[i]) for i in used.id]; rng = np.random.RandomState(20270113); got = []
    for kind in NECK:
        pool = X[X.k38_name == kind].to_dict("records"); k = 0
        for i in rng.permutation(len(pool)):
            s = neck_shape(d, pool[i])
            if any(q["tf"] == s["tf"] and abs(q["a"] - s["a"]) < 60 for q in seen): continue
            seen.append(s); got.append((pool[i], s)); k += 1
            if k == 3: break
    got = [got[i] for i in rng.permutation(len(got))]
    OUT.mkdir(parents=True, exist_ok=True); rows = []
    for f in OUT.glob("BU_sheet_*.png"): f.unlink()
    for s0 in range(0, len(got), 6):
        name = f"BU_sheet_{s0 // 6 + 1:02d}.png"; fig, axes = plt.subplots(3, 2, figsize=(15, 12), dpi=80)
        for k, ax in enumerate(axes.flat):
            if s0 + k >= len(got): ax.axis("off"); continue
            r, s = got[s0 + k]; no = s0 + k + 1; tf = s["tf"]; n = s["n"]; top = s["top"]
            a = max(0, min(s["a"] - 60, n - 90)); o, h, l, c = (v[a:n] for v in d.arr[tf]); t = np.arange(len(c))
            assert d.end[tf][n - 1] <= np.datetime64(r["time_utc"], "ns")
            col = np.where(c >= o, "#d62728", "#1f77b4"); ax.vlines(t, l, h, color=col, lw=.7); ax.vlines(t, np.minimum(o, c), np.maximum(o, c) + 1e-4, color=col, lw=2.4 if len(c) < 130 else 1.4)
            ext = d.arr[tf][1 if top else 2]; opp = d.arr[tf][2 if top else 1]
            ax.hlines(s["neck_px"], s["a"] - a, len(c), color="#9467bd", ls="--", lw=1.2); ax.text(len(c), s["neck_px"], "首", color="#9467bd", fontsize=10, va="center")
            for p in s["pts"]: ax.plot(p - a, ext[p], "o", ms=9, mfc="none", mec="black", mew=1.6)
            for u, v in zip(s["pts"], s["pts"][1:]):
                p = u + 1 + int((np.argmin if top else np.argmax)(opp[u + 1:v])); ax.plot(p - a, opp[p], "s", ms=8, mfc="none", mec="#9467bd", mew=1.6)
            lo, hi = float(l.min()), float(h.max()); ax.set_ylim(lo - (hi - lo) * .05, hi + (hi - lo) * .05); ax.set_xlim(-1, len(c) + 4)
            ticks = list(range(0, len(c), max(1, len(c) // 4))); ax.set_xticks(ticks); ax.set_xticklabels([F.jst(d.end[tf][a + i]) for i in ticks], fontsize=8); ax.tick_params(axis="y", labelsize=8)
            ax.set_title(f"番号 {no}   {'15分足' if tf == 'M15' else '5分足'}", fontsize=12, loc="left")
            rows.append(dict(no=no, sheet=name, type=r["k38_name"], id=r["id"], time_utc=r["time_utc"], side=r["side"], tf=tf, **neck_cols(d, r)))
        fig.suptitle("実験・観測専用・入ってよいではない   ○=山谷 / □=首を決めた点 / 時刻は日本時間。場面の時刻より後は描いていない", fontsize=13)
        fig.tight_layout(); fig.savefig(OUT / name, dpi=80); plt.close(fig)
        if (OUT / name).stat().st_size > 300_000: F.Image.open(OUT / name).convert("RGB").quantize(colors=64).save(OUT / name, optimize=True)
    pd.DataFrame(rows).to_csv(TAB / "step_bu_answers.csv", index=False)
    print("絵", len(rows), "枠 / シート大きさ", [p.stat().st_size for p in sorted(OUT.glob("*.png"))])


HEAD = "# 実験。観測専用 / READY通知不可 / 売買未使用。手順BU。首の型の列と、平ら=型の高さの10%以内の名前。止める条件ではない。決め方は ../notes/step_bu.md。\n"

if __name__ == "__main__":
    a = sys.argv; WORK.mkdir(parents=True, exist_ok=True)
    if a[1] == "part":
        i, n = int(a[2]), int(a[3]); d = F.load(BI.CACHE); out = [row(d, r) for r in rows_in()[i::n]]
        (WORK / f"p{i}_{n}.pkl").write_bytes(pickle.dumps(out)); print("part", i, len(out), flush=True)
    elif a[1] == "merge":
        n = int(a[2]); order = {r["id"]: k for k, r in enumerate(rows_in())}
        X = pd.DataFrame(sorted((o for i in range(n) for o in pickle.loads((WORK / f"p{i}_{n}.pkl").read_bytes())), key=lambda o: order[o["id"]]))
        assert len(X) == 9585 and X.id.is_unique
        (TAB / "step_bu_neck.csv.gz").write_bytes(gzip.compress((HEAD + X.to_csv(index=False)).encode(), mtime=0))
        N = X[X.neck_height_atr != "対象外"]; print("首の型の行", len(N), N.k38_name.value_counts().to_dict())
        base = N.k38_name.str.split("(").str[0]
        for c in ("neck_trend_before", "neck_is_extreme", "neck_head_out", "neck_wick_only"): print(c, {k: v[c].value_counts().to_dict() for k, v in N.groupby(base)})
        print("neck_height_atr 四分位", N.neck_height_atr.astype(float).quantile([.25, .5, .75]).round(2).tolist())
        Y = X[X.k38_name_slope != ""]; diff = Y[Y.k38_name_slope != Y.k38_name_flat_height]
        print("線の型の行", len(Y), "名前が違う", len(diff)); print(pd.crosstab(Y.k38_name_slope, Y.k38_name_flat_height).to_string())
        bs = pd.read_csv(TAB / "step_bs_answers.csv", dtype=str); print(bs[bs.no.isin(["1", "3"])][["no", "id"]].merge(X[["id", "k38_name_slope", "k38_name_flat_height"]], on="id").to_string(index=False))
    elif a[1] == "cut":
        i, n = int(a[2]), int(a[3]); m1, c = S.load(BI.CACHE); d = read.prep(c); A = rows_in()
        pool = [r for r in A if r["k38_name"].split("(")[0] in NECK or r["k38_name_slope"]]
        pick = [pool[j] for j in np.sort(np.random.RandomState(20270114).choice(len(pool), 30, replace=False))][i::n]; bad = []
        for r in pick:
            T = pd.Timestamp(r["time_utc"]); full = row(d, r); m2 = m1[m1.t < T].reset_index(drop=True); got = row(read.prep(read.v5.C(m2, T)), r)
            diff = {k: (full[k], got[k]) for k in full if str(full[k]) != str(got[k])}
            if diff: bad.append((r["id"], diff))
        print("分け", i, "確かめた", len(pick), "行 (首", sum(r["k38_name"].split("(")[0] in NECK for r in pick), "線", sum(bool(r["k38_name_slope"]) for r in pick), ") 違う行", len(bad), bad[:3])
    elif a[1] == "pics": pics(F.load(BI.CACHE))
