"""実験。観測専用 / READY通知不可 / 売買未使用。手順CL の絵(CE・CG と同じ形)。入る時刻までに閉じた足だけ。出口の線は描かない。勝ち負けは計算しない。
python -B step_cl_pics.py sample / draw CG_DIR [枚の名前 ...]"""
import importlib.util
import pickle
import re
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]; OUT = ROOT / "docs/research/v7_scenes/step_cl"
sp = importlib.util.spec_from_file_location("v7cgce", HERE / "code/step_ce_pics.py"); CE = importlib.util.module_from_spec(sp); sp.loader.exec_module(CE)
BI, F, read, np, pd, TAB, R = CE.BI, CE.F, CE.read, CE.np, CE.pd, CE.TAB, CE.R
SEED = 20270123
isline = lambda n: n.endswith(("ウェッジ", "三角", "フラッグ")) and n != "両方平ら(三角でない)"


def table():
    bi = R("step_bi_table.csv.gz")[["id", "time_utc", "side", "tf"]]
    a = R("step_cl_items.csv.gz").drop(columns=["time_utc", "side", "tf"]).merge(bi, on="id"); a["src"] = "線"
    t = R("step_cl_items_tri.csv.gz").drop(columns=["time_utc", "side", "tf"], errors="ignore")
    bl = R("step_bl_tri.csv.gz")[["id", "tf", "c_entry_t", "c_side"]]; t = t.merge(bl, on="id")
    t["time_utc"] = t.c_entry_t; t["side"] = t.c_side.map({"上": "買い", "下": "売り"}); t["src"] = "三角"
    A = pd.concat([a, t], ignore_index=True).fillna("")
    assert A.time_utc.max() < "2024-02-01" and A.time_utc.min() >= "2022-02-11"
    return A


def sample():
    A = table(); ban = set(re.findall(r"\b(?:BL|R|X)\d{4}\b", (HERE / "FINAL32.md").read_text())); ce = R("step_ce_sample.csv")
    cg = R("step_cg_sample.csv"); ban |= set(ce.id) | set(cg.id); rng = np.random.RandomState(SEED); got = []; used = []
    line = A.K38_name.map(isline) & (A.K38_both2 != "")
    groups = [("both2○でCGは×", 6, line & (A.K38 == "○") & (A.K38_cg == "×")), ("both2×", 6, line & (A.K38 == "×")),
              ("両方○", 4, line & (A.K38 == "○") & (A.K38_cg == "○")), ("K23○", 4, A.K23 == "○")]
    for group, k, mask in groups:
        pool = A[mask & ~A.id.isin(ban)].sort_values("id").to_dict("records"); n = 0
        for j in rng.permutation(len(pool)):
            r = pool[j]; T = pd.Timestamp(r["time_utc"])
            if any(abs(T - u) < pd.Timedelta("48h") for u in used): continue
            used.append(T); got.append(dict(group=group, pool=len(pool), **{x: r[x] for x in ("id", "src", "side", "tf", "time_utc", "K38_name")})); n += 1
            if n == k: break
        assert n == k, (group, n)
    X = pd.DataFrame(got)
    X.insert(0, "no", range(1, len(X) + 1)); X.insert(1, "sheet", [f"CL_{(i // 2) + 1:02d}.png" for i in range(len(X))])
    ix = A.set_index("id"); old = []; seen = set()
    for tag, S_ in (("CE", ce), ("CG", cg[~cg.no.astype(str).str.startswith("CE")])):
        for r in S_.to_dict("records"):
            v = ix.loc[r["id"]]
            before = v["K38_cg"] if tag == "CG" else v["K38_cg"]
            if r["id"] not in seen and (v["K38"] != before or v["K23"] != v["K23_cg"]): old.append(dict(r, no=f"{tag}{r['no']}")); seen.add(r["id"])
    Y = pd.DataFrame([dict(no=r["no"], sheet=f"CL_OLD_{(i // 2) + 1:02d}.png", group="CE・CGから変わった物", pool="", id=r["id"], src=r["src"], side=r["side"], tf=r["tf"], time_utc=r["time_utc"], K38_name=ix.at[r["id"], "K38_name"]) for i, r in enumerate(old)])
    Z = pd.concat([X, Y]); head = f"# 手順CL の絵の選び方(描く前に書いた)。種 {SEED}。FINAL32・CE・CG の番号は外す。48時間より近い場面は引き直し。CE・CG の行は答え(K38・K23)が CG の表と変わった物の全部。\n"
    (TAB / "step_cl_sample.csv").write_text(head + Z.to_csv(index=False))
    print(Z[["no", "sheet", "group", "pool", "id", "K38_name"]].to_string(index=False))


def scene(d, r, v, facts):
    """1場面の絵の中身。CE の facts を使い、三つの山・底と型の無い行だけ足す。"""
    T = np.datetime64(r["time_utc"], "ns"); tf = r["tf"]; name = v["K38_name"]; sg = 1 if v["side"] == "買い" else -1
    o_, h, l, c = d.arr[tf]; n = d.n_at(tf, T)
    if name.startswith("三つ"):
        top = name.startswith("三つの山"); m = 1 if top else -1; s = facts["tri_e"] if (sg < 0) == top else facts["tri_o"]; p = list(s["pts"])
        P = [(i, float((h if top else l)[i]), "山" if top else "谷") for i in p]
        for a, b in zip(p, p[1:]):
            i = a + 1 + int((np.argmin if top else np.argmax)((l if top else h)[a + 1:b])); P.append((i, float((l if top else h)[i]), "首を決める谷" if top else "首を決める山"))
        o = dict(tf=tf, n=n, points=sorted(P), lines=[], neck=(p[0], s["neck_px"]), brk=None)
        over = np.flatnonzero(m * (s["neck_px"] - c[p[-1] + 1:n]) > 1e-9)
        if len(over): o["brk"] = (p[-1] + 1 + int(over[0]), "首を終値で" + ("下へ" if top else "上へ"))
        return o
    if name.split("(")[0] in CE.NECK or isline(name):
        return CE.facts(d, dict(r, K38_name=name))
    return dict(tf=tf, n=n, points=[], lines=[], neck=None, brk=None)


def draw(d, cg, sheets):
    F.setup(); plt = F.plt
    X = R("step_cl_sample.csv"); A = table().set_index("id"); OUT.mkdir(parents=True, exist_ok=True)
    bc = pd.concat([R(f"step_bc_{p}.csv.gz") for p in ("halfyear", "2y_extra")]).set_index("id")
    bc5 = pd.concat([R(f"step_bc5_{p}.csv.gz") for p in ("halfyear", "2y_extra")]).set_index("id")
    FX = {}
    for f in Path(cg).glob("cg_*of4.pkl"): FX.update(pickle.loads(f.read_bytes()))
    CE.setup_tables()
    for sheet, g in X.groupby("sheet"):
        if sheets and sheet not in sheets: continue
        fig, axes = plt.subplots(2, 1, figsize=(14, 11), dpi=80)
        for ax in axes[len(g):]: ax.axis("off")
        for ax, r in zip(axes, g.to_dict("records")):
            v = A.loc[r["id"]]; o = scene(d, r, v, FX[r["id"]]); tf, n, P = o["tf"], o["n"], o["points"]
            first = min([p for p, _v, _k in P], default=n - 120); a = max(0, min(first - max(15, (n - first) // 5), n - 60))
            k23 = []
            if r["group"] == "K23○" or (not r["id"].startswith("BL") and str(r["no"]).startswith(("CE", "CG")) and v.get("K23", "") != v.get("K23_cg", v.get("K23", ""))):
                for k, nm in (("a", "場面の線"), ("d", "役割が変わった線")):
                    cnt = bc5.at[r["id"], f"bc5_{k}_n_1_k05"]
                    far = k == "d" and v["K23_role_dist_atr"] != "" and float(v["K23_role_dist_atr"]) >= 1
                    if cnt != "": k23.append((float(bc.at[r["id"], f"bc_{k}_px"]), f"{nm} {float(bc.at[r['id'], f'bc_{k}_px']):.3f} {cnt}/4" + (f"(入る値段からATR{float(v['K23_role_dist_atr']):.1f}本。数えない)" if far else f"(ATR{float(v['K23_role_dist_atr']):.1f}本)" if k == "d" else ""), cnt == "4" and not far))
                a = min(a, max(0, n - 200))
            op, h, l, c = (x[a:n] for x in d.arr[tf]); t = np.arange(len(c))
            col = np.where(c >= op, "#d62728", "#1f77b4"); w = 3.2 if len(c) < 110 else 2.2 if len(c) < 200 else 1.2
            ax.vlines(t, l, h, color=col, lw=.7); ax.vlines(t, np.minimum(op, c), np.maximum(op, c) + 5e-4, color=col, lw=w)
            lo, hi = float(l.min()), float(h.max())
            for px, _nm, _ok in k23: lo, hi = min(lo, px), max(hi, px)
            pad = (hi - lo) * .12; ax.set_ylim(lo - pad, hi + pad); ax.set_xlim(-1, len(c) + max(6, len(c) // 14))
            for px, nm, ok in k23:
                ax.axhline(px, color="#ff7f0e" if ok else "#999999", lw=1.6 if ok else 1); ax.text(0, px, nm, color="#b35900" if ok else "#555555", fontsize=11, va="bottom")
            for (la, va, _b, s), nm in zip(o["lines"], ("上の線", "下の線")):
                xs = np.array([la, n - 1]); ys = va + s * (xs - la); ax.plot(xs - a, ys, color="#9467bd", lw=1.3); ax.text(len(c), ys[1], nm, color="#9467bd", fontsize=10, va="center")
            if o["lines"] and v["K38_both2"] != "":
                st = max(FX[r["id"]]["shape"]["up_t"][0], FX[r["id"]]["shape"]["dn_t"][0]); j = int(np.searchsorted(d.end[tf], np.datetime64(st, "ns"), "left")) - a
                ax.axvline(j, color="#888888", lw=1.2, ls="--"); ax.text(j, lo - pad * .8, "ここから2本がそろう", color="#555555", fontsize=10)
            if o["neck"]:
                i0, px = o["neck"]; ax.hlines(px, i0 - a, len(c), color="#9467bd", ls="--", lw=1.4); ax.text(len(c), px, "首", color="#9467bd", fontsize=11, va="center")
            for no, (p, val, kind) in enumerate(P, 1):
                up = kind in ("山", "上の線", "首を決める山")
                ax.plot(p - a, val, "s" if kind.startswith("首を") else "o", ms=9, mfc="none", mec="#9467bd" if kind.startswith("首を") else "black", mew=1.6)
                ax.annotate(str(no), (p - a, val), textcoords="offset points", xytext=(0, 9 if up else -18), ha="center", fontsize=11, fontweight="bold")
            if o["brk"]:
                i, how = o["brk"]; ax.axvline(i - a, color="#2ca02c", lw=1, ls=":"); ax.text(i - a, hi + pad * .45, f"抜けた足({how})", color="#2ca02c", fontsize=10, ha="center")
            ticks = list(range(0, len(c), max(1, len(c) // 6))); ax.set_xticks(ticks); ax.set_xticklabels([F.jst(d.end[tf][a + i]) for i in ticks], fontsize=8)
            name = v["K38_name"]; change = "" if name == v["K38_name_before"] else f"(前の名前 {v['K38_name_before']})"
            shape = f"  そろった後の点 上{int(float(v['both_up_n']))}・下{int(float(v['both_dn_n']))}" if isline(name) and v["both_up_n"] != "" else ""
            extra = f"  K23={v['K23']}(CG {v['K23_cg']})" if k23 else ""
            ax.set_title(f"番号 {r['no']}  {r['id']}  {'15分足' if tf == 'M15' else '5分足' if tf == 'M5' else tf}  名前: {name}{change}  型が見つかった={v['K38']}(CG {v['K38_cg']}){shape}  入る向き: {v['side']}{extra}", fontsize=11.5, loc="left")
        fig.suptitle("実験・観測専用・入ってよいではない   ○=山谷  □=首を決めた点  番号は時間の順。日本時間。入る時刻より後の足は描いていない", fontsize=12)
        fig.tight_layout(); fig.savefig(OUT / sheet, dpi=80); plt.close(fig)
        if (OUT / sheet).stat().st_size > 300_000: F.Image.open(OUT / sheet).convert("RGB").quantize(colors=64).save(OUT / sheet, optimize=True)
        print(sheet, (OUT / sheet).stat().st_size)


if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "sample": sample()
    else: draw(F.load(BI.CACHE), sys.argv[2], sys.argv[3:])
