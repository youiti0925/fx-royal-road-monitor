"""実験。観測専用 / 売買未使用。FZ13: K24・K43・K28 を文(items_text_break と決め 8・9・39・64)だけから作り直して step_fr7_cols と照らす。勝ち負けは読まない。
借りる入力: 場面の線(items45_* の rep_line_id → scene_lines_*、三角は step_bl_tri の 2 点)、場面の足(step_bi_table の tf、三角は step_bl_tri の tf)。
step_fr6/fr7 のコードは読まない。VAR(環境変数 FZ13_VAR)は読みの分かれ。"""
import os, sys
sys.dont_write_bytecode = True
from step_fz10_common import *

VAR = set(os.environ.get("FZ13_VAR", "").split())
W3 = S / "fz13"; W3.mkdir(exist_ok=True)
B = bars(); EPS = 1e-9
A = {tf: atr(B[tf], "2022-02-11") for tf in ("M5", "M15", "H1", "H4")}
m5 = B["M5"]; O, Hi, Lo, C, E5 = (m5[k] for k in ("o", "h", "l", "c", "end")); A5 = A["M5"]
TFM = dict(M5=5, M15=15, H1=60, H4=240); MIN = np.timedelta64(1, "m")
csv = lambda f: pd.read_csv(H / f"tables/{f}.csv", comment="#", dtype=str, keep_default_na=False)
ns = lambda t: np.datetime64(t[:16], "ns")


def load_lines():
    I = pd.concat([rd(f"items45_{p}")[["id", "time_utc", "side", "rep_line_id"]].assign(p=p) for p in ("halfyear", "2y_extra")]).set_index("id")
    L = {}
    for p in ("halfyear", "2y_extra"):
        for r in csv(f"scene_lines_{p}").sort_values(["after_touch_t", "time_utc"], kind="stable").itertuples(): L.setdefault((p, r.after_back_t[:16], r.side, r.line_id), r)
    return I, L


def line_of(i, r, I, L, tri):
    """-> dict(kind, tf(線の足), val(j), floor(たどる下限の5分足), brk(抜けた足), s)"""
    s = 1 if r.向き == "買い" else -1; T = ns(r.入る時刻_utc)
    if r.形 == "e2":
        it = I.loc[i]; q = L[(it.p, it.time_utc[:16], it.side, it.rep_line_id)]
        name = q.name; tf = q.tf
        kind = "首" if "首" in name else "水平" if "水平" in name else "斜め"
        at_, bt_ = ns(q.a_t), ns(q.b_t); apx, bpx = float(q.a_px), float(q.b_px)
        brk = int(np.searchsorted(E5, ns(q.time_utc), "right")) - 1
    else:
        q = tri.loc[i.replace("_cf", "")]; tf = q.tf; kind = "三角"; p = "upper" if s > 0 else "lower"
        at_, bt_ = ns(q[f"{p}_a_t"]), ns(q[f"{p}_b_t"]); apx, bpx = float(q[f"{p}_a_px"]), float(q[f"{p}_b_px"])
        bt = T if r.形 == "c_cf" else ns(q.c_break_t)
        brk = int(np.searchsorted(E5, bt, "right")) - 1
    e = B[tf]["end"]; side_ = "right" if "open" in VAR else "left"
    ia = int(np.searchsorted(e, at_, side_)); ib = int(np.searchsorted(e, bt_, side_))
    if kind == "水平":
        val = lambda j, v=apx: v
    elif kind == "首":
        v = float(q.line_px); val = lambda j, v=v: v
    else:
        k = (bpx - apx) / (ib - ia); val = lambda j, k=k: apx + k * (int(np.searchsorted(e, E5[j - 1], "right")) - ia)
    # 下限: その足(時刻 bt_)の中の最初の5分足
    span = TFM[tf] * MIN; ref = at_ if kind == "水平" else bt_
    floor = int(np.searchsorted(E5, ref - span, "right")) if "open" not in VAR else int(np.searchsorted(E5, ref, "right"))
    return dict(kind=kind, tf=tf, val=val, floor=min(floor, brk), brk=brk, s=s, T=T, q=q)


def one(i, r, D, foot):
    s, T, val = D["s"], D["T"], D["val"]
    n = n_at(m5, T)                                    # 閉じた 5 分足の本数
    wtf = "M5" if D["kind"] == "水平" else D["tf"]
    w = max(0.25 * A[wtf][n_at(B[wtf], T) - 1], 0.01)
    o = dict(id=i, w=w / 0.01, kind=D["kind"], tf=D["tf"], K24="まだ", K43="まだ", K28="まだ", start="", conf="", away="", ret="", cnt=0, depth=None, why="")
    dist = lambda j: s * (C[j] - val(j))
    lo_ = D["floor"]; j = D["brk"]
    while j >= lo_ and not dist(j) < -w - EPS: j -= 1
    lo_ = j + 1 if j >= lo_ else D["floor"]
    st = next((k for k in range(lo_, D["brk"] + 1) if dist(k) > EPS), None)
    if st is None: o["why"] = "始まり無し"; return o
    o["start"] = str(E5[st])[:16]; o["pxs"] = round(float(val(st)), 3)
    conf = None
    for k in range(st, n - 1):
        if dist(k) >= 0.3 * A5[k] - EPS and s * (C[k + 1] - C[k]) > EPS: conf = k + 1; break
    if conf is None: o["why"] = "確かめ無し"; return o
    o["conf"] = str(E5[conf])[:16]; o["K28"] = "○"
    away = next((k for k in range(conf, n) if dist(k) > w + EPS), None)
    if away is None: o["why"] = "離れた足無し"; return o
    o["away"] = str(E5[away])[:16]
    V = np.array([val(k) for k in range(away + 1, n)])
    idx = np.arange(away + 1, n)
    touch = idx[(Lo[idx] <= V + w + EPS) & (Hi[idx] >= V - w - EPS)] if len(idx) else idx
    if not len(touch): o["why"] = "戻り無し"; return o
    groups = np.split(touch, np.flatnonzero(np.diff(touch) > 1) + 1)
    o["cnt"] = len(groups); f0 = int(groups[0][0]); g0 = int(groups[-1][0]); o["ret"] = str(E5[g0])[:16]
    # K24
    names = []
    for k in range(g0, n):
        v = val(k); tch = Lo[k] <= v + w + EPS and Hi[k] >= v - w - EPS
        o_, h, l, c = O[k], Hi[k], Lo[k], C[k]; po, pc = O[k - 1], C[k - 1]
        body = abs(c - o_); wick = (min(o_, c) - l) if s > 0 else (h - max(o_, c)); other = (h - max(o_, c)) if s > 0 else (min(o_, c) - l)
        out = s * (c - v) > w + EPS; col = s * (c - o_) > EPS
        if tch and out and wick > EPS and wick >= 0.5 * body - EPS: names.append("ひげ")
        if tch and wick > body + EPS and wick > other + EPS: names.append("ピン")
        if col and s * (pc - po) < -EPS and max(o_, c) >= max(po, pc) - EPS and min(o_, c) <= min(po, pc) + EPS and body > abs(pc - po) + EPS and body >= 0.5 * A5[k] - EPS: names.append("包み")
        if tch and out and col and h <= max(po, pc) + EPS and l >= min(po, pc) - EPS: names.append("はらみ")
        if col and body >= 2 * A5[k] - EPS: names.append("大")
    o["K24"] = "○" if names else "×"; o["names"] = "・".join(sorted(set(names)))
    # K43
    top = max(s * (Hi[k] if s > 0 else Lo[k]) for k in range(st, f0))
    end = next((k for k in range(f0 + 1, n) if s * (C[k] - (Hi[k - 1] if s > 0 else Lo[k - 1])) > EPS), n - 1)
    bot = min(s * (Lo[k] if s > 0 else Hi[k]) for k in range(f0, end + 1))
    a = A[foot][n_at(B[foot], E5[end]) - 1]
    dp = round(float((top - bot) / a), 2); o["depth"] = dp; o["end"] = str(E5[end])[:16]
    o["K43"] = "○" if 1 <= len(groups) <= 2 and 0.3 - EPS <= dp <= 1.0 + EPS else "×"
    return o


def main():
    t = rd("step_fr7_cols").set_index("id"); M = rd("step_dw7_main").set_index("id")
    I, L = load_lines(); tri = rd("step_bl_tri").set_index("id"); bi = dict(rd("step_bi_table").set_index("id")["tf"])
    out = []; err = []
    for i, r in M.iterrows():
        D = line_of(i, r, I, L, tri)
        foot = D["tf"] if r.形 != "e2" else ({"rep": D["tf"]}.get("rep") if "repfoot" in VAR else bi[i])
        out.append(one(i, r, D, foot))
    X = pd.DataFrame(out).set_index("id"); t = t.loc[X.index]; main_ = t.組 == "主"
    print("行", len(X), X.kind.value_counts().to_dict())
    b = rd("step_fr5_brk").set_index("id").loc[X.index]
    d0 = X.start != b.抜けの始まり.str[:16]; dw = (X.w - b["帯の幅_pips"].astype(float)).abs() > 0.051
    print("参考(fr5): 始まり違い", int(d0.sum()), "帯の幅違い", int(dw.sum()), "| fr7: 始まり違い", int((X.start != t.抜けの始まり.str[:16]).sum()), "確かめた足違い", int((X.conf != t.確かめた足.str[:16]).sum()),
          "離れた足違い", int((X.away != t.離れた足.str[:16]).sum()), "戻りの始まり違い", int((X.ret != t.戻りの始まり.str[:16]).sum()))
    for k in ("K24", "K43", "K28"):
        d = X[k] != t[k]
        print(k, "違い", int(d.sum()), "主", int((d & main_).sum()), {f"表{a}/文{c}": int(v) for (a, c), v in pd.crosstab(t[k][d], X[k][d]).stack().items() if v} if d.any() else "", list(X.index[d][:6]))
    e = (X.K43 != "まだ") & (t.K43 != "まだ")
    print("回数違い", int((X.cnt[e] != pd.to_numeric(t.K43_回数[e])).sum()), "深さ違い(>0.011)", int(((pd.to_numeric(X.depth[e]) - pd.to_numeric(t.K43_深さ[e], errors='coerce')).abs() > 0.011).sum()))
    X.to_csv(W3 / "x.csv")


if __name__ == "__main__": main()
