"""実験。観測専用 / READY通知不可 / 売買未使用。手順CE(K39): 型の名前ごとにくじで選んだ24場面の型の点を1点ずつ印した絵。入る時刻までに閉じた足だけ。出口の線は描かない。勝ち負けは計算しない。
python -B step_ce_pics.py sample / draw [枚の番号 ...] / cut i n"""
import importlib.util
import re
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]; OUT = ROOT / "docs/research/v7_scenes/step_ce"
_sp = importlib.util.spec_from_file_location("v7cebu", HERE / "code/step_bu_neck.py"); BU = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(BU)
BI, F, read, np, pd, S, TAB = BU.BI, BU.F, BU.read, BU.np, BU.pd, BU.S, BU.TAB
R = lambda f: pd.read_csv(TAB / f, comment="#", dtype=str, keep_default_na=False)
SEED = 20270120
WANT = [("二つの底", 2), ("二つの山", 2), ("三尊", 2), ("逆三尊", 2), ("対称三角", 2), ("上昇ウェッジ", 2), ("下降ウェッジ", 2), ("上昇三角", 2), ("下降三角", 2),
        ("上昇フラッグ", 2), ("下降フラッグ", 1), ("二つの底(底を割った)", 1), ("二つの山(山を超えた)", 1), ("三尊(山を超えた)", 1)]
NECK = BU.NECK


def sample():
    der = R("step_bm3_derived.csv.gz")[["id", "K38_name"]]; bi = R("step_bi_table.csv.gz")[["id", "time_utc", "side", "tf"]]
    A = der.merge(bi, on="id"); A["src"] = "線"
    t = R("step_bm3_items_tri.csv.gz")[["id", "pattern_name"]].merge(R("step_bl_tri.csv.gz")[["id", "tf", "c_entry_t", "c_side"]], on="id")
    t = pd.DataFrame(dict(id=t.id, K38_name=t.pattern_name, time_utc=t.c_entry_t, side=t.c_side.map({"上": "買い", "下": "売り"}), tf=t.tf, src="三角"))
    A = pd.concat([A, t]); assert A.time_utc.max() < "2024-02-01" and A.time_utc.min() >= "2022-02-11"
    ban = set(re.findall(r"\b(?:BL|R|X)\d{4}\b", (HERE / "FINAL32.md").read_text()))
    rng = np.random.RandomState(SEED); got = []; used = []
    for name, k in WANT:
        pool = A[(A.K38_name == name) & ~A.id.isin(ban)].sort_values("id").to_dict("records"); n = 0
        for j in rng.permutation(len(pool)):
            r = pool[j]; T = pd.Timestamp(r["time_utc"])
            if any(abs(T - u) < pd.Timedelta("48h") for u in used): continue
            used.append(T); got.append(dict(r, pool=len(pool))); n += 1
            if n == k: break
        assert n == k, (name, n)
    X = pd.DataFrame(got); X = X.iloc[rng.permutation(len(X))].reset_index(drop=True)
    X.insert(0, "no", range(1, len(X) + 1)); X.insert(1, "sheet", [f"CE_{(i // 2) + 1:02d}.png" for i in range(len(X))])
    head = f"# 手順CE の絵の選び方(描く前に書いた)。種 {SEED}。型の名前ごとにくじ。FINAL32.md の番号は外す。48時間より近い場面は引き直し。pool=その名前の行の数。\n"
    (TAB / "step_ce_sample.csv").write_text(head + X.to_csv(index=False))
    print(X.to_string(index=False))


def facts(d, r):
    """型の点(足の番号)・線・首・抜けた足。場面の時刻までに閉じた足だけ。"""
    T = np.datetime64(r["time_utc"], "ns"); tf = r["tf"]; n = d.n_at(tf, T); name = r["K38_name"]; o = dict(tf=tf, n=n, name=name, lines=[], neck=None, brk=None, note="")
    o_, h, l, c = d.arr[tf]
    if name.split("(")[0] in NECK:
        bi = dict(id=r["id"], time_utc=r["time_utc"], tf=tf, k38_name=name); s = BU.neck_shape(d, bi); top = s["top"]; sg = 1 if top else -1
        P = [(int(p), float((h if top else l)[p]), "山" if top else "谷") for p in s["pts"]]
        for u, v in zip(s["pts"], s["pts"][1:]):
            p = u + 1 + int((np.argmin if top else np.argmax)((l if top else h)[u + 1:v])); P.append((p, float((l if top else h)[p]), "首を決める谷" if top else "首を決める山"))
        P = sorted(P); o["points"] = P; o["neck"] = (s["pts"][0], s["neck_px"])
        over = np.flatnonzero(sg * (s["neck_px"] - c[s["pts"][-1] + 1:n]) > .01 - 1e-9)
        if len(over): i = s["pts"][-1] + 1 + int(over[0]); o["brk"] = (i, "首を終値で" + ("下へ" if top else "上へ"))
    else:
        if r["src"] == "三角":
            g = R_TRI[r["id"]]; q = read.pattern(d, np.datetime64(g["found_t"], "ns"), tf); U, Dn = q["U"], q["Dn"]
            for ln, k in ((U, "upper"), (Dn, "lower")):
                assert str(d.end[tf][ln[0]])[:16] == g[k + "_a_t"] and str(d.end[tf][ln[2]])[:16] == g[k + "_b_t"], (r["id"], k)
            brk = d.n_at(tf, np.datetime64(g["c_break_t"], "ns")) - 1
            o["note"] = "三角を見つけた時の2本"
        else:
            kind = KIND[r["id"]]; q = read.pattern(d, T, tf)
            L = dict(upper=[], lower=[]) if kind.startswith("型の2本") else read.slants(d, T, tf)
            read.add_pattern_lines(d, T, tf, L, q); U, Dn = L["upper"][0]["ln"], L["lower"][0]["ln"]
            o["note"] = kind or "型の2本"; brk = None
        P = []
        for ln, up in ((U, True), (Dn, False)):
            for p in sorted({int(ln[0]), int(ln[2]), *map(int, ln[4])}):
                P.append((p, float((h if up else l)[p]), "上の線" if up else "下の線"))
        o["points"] = sorted(P); o["lines"] = [tuple(U[:4]), tuple(Dn[:4])]
        at = lambda ln, i: ln[1] + ln[3] * (i - ln[0])
        if brk is None:
            for i in range(max(U[2], Dn[2]) + 1, n):
                if c[i] > at(U, i) + .01: o["brk"] = (i, "上の線の上へ"); break
                if c[i] < at(Dn, i) - .01: o["brk"] = (i, "下の線の下へ"); break
        else: o["brk"] = (brk, "上の線の上へ" if g["c_side"] == "上" else "下の線の下へ")
    assert d.end[tf][n - 1] <= T and all(p < n for p, _v, _k in o["points"])
    return o


def key(d, o):
    """切って作り直した時に比べる形(番号でなく時刻)。"""
    tf = o["tf"]; t = lambda i: str(d.end[tf][i])[:16]
    return (o["name"], [(t(p), round(v, 3), k) for p, v, k in o["points"]], [(t(a), round(va, 3), t(b), round(float(s), 6)) for a, va, b, s in o["lines"]],
            None if o["neck"] is None else (t(o["neck"][0]), round(o["neck"][1], 3)), None if o["brk"] is None else (t(o["brk"][0]), o["brk"][1]))


def setup_tables():
    global R_TRI, KIND
    R_TRI = R("step_bl_tri.csv.gz").set_index("id").to_dict("index")
    KIND = dict(zip(*[R("step_bi2_table.csv.gz")[c] for c in ("id", "k38_lines")]))


def draw(d, sheets):
    F.setup(); plt = F.plt
    X = R("step_ce_sample.csv"); C = R("step_ce_cols.csv.gz").set_index("id"); OUT.mkdir(parents=True, exist_ok=True)
    for sheet, g in X.groupby("sheet"):
        if sheets and int(sheet[3:5]) not in sheets: continue
        fig, axes = plt.subplots(2, 1, figsize=(14, 11), dpi=80)
        for ax in axes[len(g):]: ax.axis("off")
        for ax, r in zip(axes, g.to_dict("records")):
            o = facts(d, r); tf, n, P = o["tf"], o["n"], o["points"]
            first = min([p for p, _v, _k in P]); a = max(0, min(first - max(15, (n - first) // 5), n - 60))
            op, h, l, c = (x[a:n] for x in d.arr[tf]); t = np.arange(len(c))
            col = np.where(c >= op, "#d62728", "#1f77b4"); w = 3.2 if len(c) < 110 else 2.2 if len(c) < 200 else 1.2
            ax.vlines(t, l, h, color=col, lw=.7); ax.vlines(t, np.minimum(op, c), np.maximum(op, c) + 5e-4, color=col, lw=w)
            lo, hi = float(l.min()), float(h.max()); pad = (hi - lo) * .12; ax.set_ylim(lo - pad, hi + pad); ax.set_xlim(-1, len(c) + max(6, len(c) // 14))
            for (la, va, _b, s), nm in zip(o["lines"], ("上の線", "下の線")):
                xs = np.array([la, n - 1]); ys = va + s * (xs - la); ax.plot(xs - a, ys, color="#9467bd", lw=1.3); ax.text(len(c), ys[1], nm, color="#9467bd", fontsize=10, va="center")
            if o["neck"]:
                i0, px = o["neck"]; ax.hlines(px, i0 - a, len(c), color="#9467bd", ls="--", lw=1.4); ax.text(len(c), px, "首", color="#9467bd", fontsize=11, va="center")
            for no, (p, v, kind) in enumerate(P, 1):
                up = kind in ("山", "上の線", "首を決める山")
                ax.plot(p - a, v, "s" if kind.startswith("首を") else "o", ms=9, mfc="none", mec="#9467bd" if kind.startswith("首を") else "black", mew=1.6)
                ax.annotate(str(no), (p - a, v), textcoords="offset points", xytext=(0, 9 if up else -18), ha="center", fontsize=11, fontweight="bold")
            if o["brk"]:
                i, how = o["brk"]; ax.axvline(i - a, color="#2ca02c", lw=1, ls=":"); ax.text(i - a, hi + pad * .45, f"抜けた足({how})", color="#2ca02c", fontsize=10, ha="center")
            ticks = list(range(0, len(c), max(1, len(c) // 6))); ax.set_xticks(ticks); ax.set_xticklabels([F.jst(d.end[tf][a + i]) for i in ticks], fontsize=8)
            kd = C.at[r["id"], "K38_dir"]; pd_ = dict(**{"○": r["side"], "×": "売り" if r["side"] == "買い" else "買い", "対象外": "向き無し"})[kd]
            brk = "" if o["brk"] else "  まだ抜けていない"
            ax.set_title(f"番号 {r['no']}  {r['id']}  {'15分足' if tf == 'M15' else '5分足'}   型の名前: {o['name']}   型の向き: {pd_}   入る向き: {r['side']}{brk}" + (f"   ({o['note']})" if o["note"] else ""), fontsize=12, loc="left")
        fig.suptitle("実験・観測専用・入ってよいではない   ○=山谷(線や型に使った点)  □=首を決めた点  番号は時間の順。日本時間。入る時刻より後の足は描いていない", fontsize=12)
        fig.tight_layout(); fig.savefig(OUT / sheet, dpi=80); plt.close(fig)
        if (OUT / sheet).stat().st_size > 300_000: F.Image.open(OUT / sheet).convert("RGB").quantize(colors=64).save(OUT / sheet, optimize=True)
        print(sheet, (OUT / sheet).stat().st_size)


if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "sample": sample()
    elif mode == "draw":
        setup_tables(); draw(F.load(BI.CACHE), [int(x) for x in sys.argv[2:]])
    elif mode == "cut":
        setup_tables(); i, n = int(sys.argv[2]), int(sys.argv[3]); m1, c = S.load(BI.CACHE); d = read.prep(c)
        A = R("step_ce_sample.csv").to_dict("records")
        bi = R("step_bi_table.csv.gz"); der = R("step_bm3_derived.csv.gz")[["id", "K38_name"]].merge(bi[["id", "time_utc", "side", "tf"]], on="id")
        der = der[(der.K38_name != "なし") & ~der.id.isin([r["id"] for r in A])]
        A += [dict(r, src="線") for r in der.sample(6, random_state=SEED).to_dict("records")]
        bad = []
        for r in A[i::n]:
            T = pd.Timestamp(r["time_utc"]); full = key(d, facts(d, r))
            d2 = read.prep(read.v5.C(m1[m1.t < T].reset_index(drop=True), T)); got = key(d2, facts(d2, r))
            if full != got: bad.append(r["id"])
        print("分け", i, "確かめた", len(A[i::n]), "行 違う", bad)
