"""実験。観測専用 / READY通知不可 / 売買未使用。手順FB6: K38 の旗の柱(step_ds_cols.flag_parts → DR.skeleton)を、FB5 の「隣どうしの間の一番高い山(低い谷)を通る」骨組みに替える。勝ち負けは読まない。
step_dl2d_k38 は書き換えない。旗の名前は v6h.classify(線の傾き・幅・その前の値幅)で決まり、骨組みは使わない。
python -B step_fb6.py run(途中で止まっても続きから) | table | cut | pics"""
import gzip
import pickle
import sys
import time
from pathlib import Path
import step_fb_common as C
import step_fb2 as F
import step_fb5 as F5
from step_fb_check import cut_d, spread
np, pd, read = C.np, C.pd, C.read
OK, NG, NA = C.OK, C.NG, C.NA
ROOT = C.HERE.parents[1]; OUT = ROOT / "docs/research/v7_scenes/step_fb"
WD = C.WORK.parent / "fb6"
NEW = F.NEW


def ds():
    DS = C.load("fb6ds", "step_ds_cols.py"); calls = []; old = DS.DR.skeleton

    def make(k):
        """k=None: 前の骨組み。k=3,2: 直した骨組み(左右 k 本)。"""
        def f(d, tf, n, first):
            calls.append(1)
            if k is None: return old(d, tf, n, first)
            new, _o, _sw, atr = F5.skel(DS.DR, d, tf, n, first, k)
            return new, atr
        return f
    return DS, calls, make


def one(DS, d, r):
    """dl2d と同じ組み方。-> (K38_kind, K38_name, K38_main, flag_back)"""
    o = DS.k38(d, r); q = DS.loose(d, r)
    main = (OK if q["ok"] else NG) if q else (NG if o["K38_kind"] in ("線の型", "三角の行") else "") or o["K38_entry"]
    return dict(kind=o["K38_kind"], name=o["K38_name"], main=main, strict=o["K38_entry"], back=o["flag_back"])


def pole(DS, d, r, name):
    """旗の柱の始点・終点(時刻と値段)と戻り%。"""
    tf = r["tf"]; T = np.datetime64(r["入る時刻_utc"][:16], "ns"); _n, U, Dn = DS.entry_lines(d, r); s = DS.CG.shape_of(d, tf, U, Dn, name)
    lo, top, deep, up_, back = DS.flag_parts(d, tf, s, name, T); up = name.startswith("上昇"); _o, h, l, _c = d.arr[tf]
    t = lambda j: str(d.end[tf][j])[:16]
    return dict(a=lo, b=top, deep=deep, a_t=t(lo), b_t=t(top), a_px=float(l[lo] if up else h[lo]), b_px=float(h[top] if up else l[top]), pole=up_, back=back, pct=100 * back / up_ if up_ > 0 else 999.0, U=U, Dn=Dn, tf=tf)


def run(budget=45):
    t0 = time.time(); DS, calls, make = ds(); d, _ = C.DN.load(); R = DS.rows(); p = WD / "all.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}
    for r in R:
        i = r["id"]
        if i in done: continue
        calls.clear(); DS.DR.skeleton = make(None); o = dict(old=one(DS, d, r), used=bool(calls))
        if o["used"]:
            for k in (3, 2): DS.DR.skeleton = make(k); o[f"r{k}"] = one(DS, d, r)
            for tag, k in (("old", None), ("r3", 3), ("r2", 2)): DS.DR.skeleton = make(k); o["pole_" + tag] = pole(DS, d, r, o["old"]["name"])
        done[i] = o
        if time.time() - t0 > budget: break
    WD.mkdir(parents=True, exist_ok=True); p.write_bytes(pickle.dumps(done))
    print(len(done), "/", len(R), f"{time.time() - t0:.0f}秒")


def answer(main, side):
    return OK if main == OK and side not in ("逆", "崩れた") else NG


def table():
    done = F.got("all", WD); Y, K = C.main_rows(), C.tab("step_dl2d_k38").set_index("id"); side = C.tab("step_dl2c_k38side").set_index("id"); N38 = F.got("k38", F.WD / "add4")
    X = F.base().set_index("id")
    bad = []
    for i, o in done.items():
        a = o["old"]; k = K.loc[i]
        got = (answer(a["main"], side.K38_side[i]), a["kind"], a["name"], a["main"])
        if got != (k.K38, k.K38_kind, k.K38_name, k.K38_main): bad.append((i, got, (k.K38, k.K38_kind, k.K38_name, k.K38_main)))
    print("前の骨組みで step_dl2d_k38 と違う行", len(bad), "/", len(done), bad[:5])
    flags = [i for i, o in done.items() if "フラッグ" in o["old"]["name"]]
    print("骨組みを呼んだ行", [i for i, o in done.items() if o["used"]], "旗の名前の行", flags)
    out = []; changed = []
    for i in X.index:
        o = {"id": i, "柱の始点_utc": "", "柱の始点_値段": "", "柱の終点_utc": "", "柱の終点_値段": "", "戻り_前%": "", "戻り_後%": "", "K38_左右2本の骨組み": "", "変わったか": NG, "理由": "旗でないので骨組みを使わない"}
        if i in NEW:
            k = N38[i]; assert "フラッグ" not in k["K38_name"]
            o.update(K38=k["K38"], K38_side=k["K38_side"], K38_kind=k["K38_kind"], K38_name=k["K38_name"], 理由="増えた行(step_dl2d_k38 に無い)を材料から作成。旗でないので骨組みを使わない")
        else:
            q = done[i]; k = K.loc[i]; new = q["r3"] if q["used"] else q["old"]
            o.update(K38=answer(new["main"], side.K38_side[i]), K38_side=side.K38_side[i], K38_kind=new["kind"], K38_name=new["name"])
            if q["used"]:
                p0, p1 = q["pole_old"], q["pole_r3"]; two = answer(q["r2"]["main"], side.K38_side[i])
                o.update({"柱の始点_utc": p1["a_t"], "柱の始点_値段": round(p1["a_px"], 3), "柱の終点_utc": p1["b_t"], "柱の終点_値段": round(p1["b_px"], 3), "戻り_前%": f"{p0['pct']:.0f}", "戻り_後%": f"{p1['pct']:.0f}", "K38_左右2本の骨組み": two})
                o["理由"] = f"旗。柱の始点 前 {p0['a_t']} {p0['a_px']:.3f} → 後 {p1['a_t']} {p1['a_px']:.3f}。戻り {p0['pct']:.0f}% → {p1['pct']:.0f}%(100%超は×)"
            if (o["K38"], o["K38_name"]) != (k.K38, k.K38_name) or (q["used"] and q["pole_old"]["a"] != q["pole_r3"]["a"]): o["変わったか"] = OK; changed.append(i)
        out.append(o)
    W = pd.DataFrame(out); assert len(W) == 2892
    W = W[["id", "K38", "K38_side", "K38_kind", "K38_name", "柱の始点_utc", "柱の始点_値段", "柱の終点_utc", "柱の終点_値段", "戻り_前%", "戻り_後%", "K38_左右2本の骨組み", "変わったか", "理由"]]
    head = "# 実験。観測専用 / 売買未使用。手順FB6。旗の柱を直した骨組み(左右3本)で作り直した K38。止める条件ではない。勝ち負けは無い。作り方 code/step_fb6.py。\n"
    (C.TAB / "step_fb6_k38.csv.gz").write_bytes(gzip.compress((head + W.to_csv(index=False)).encode(), mtime=0))
    old38 = W.id.map(K.K38)
    print("K38 が変わる行", W.id[old38.notna() & (W.K38 != old38)].tolist(), "柱の始点が変わる行", changed)
    z = pd.read_csv(C.TAB / "step_fb5_k39.csv.gz", comment="#", dtype=str, keep_default_na=False).set_index("id")
    for i in flags:
        q = done[i]
        print(i, X.at[i, "組_合わせ"], q["old"]["name"], "前", {k: q["pole_old"][k] for k in ("a_t", "pct")}, "3本", {k: q["pole_r3"][k] for k in ("a_t", "pct")}, q["r3"]["main"], "2本", {k: q["pole_r2"][k] for k in ("a_t", "pct")}, q["r2"]["main"],
              "K38", K.K38[i], "→", W.set_index("id").K38[i], "K39", z.at[i, "K39_左右2本_山谷"], z.at[i, "K39_左右2本_山谷_合った点"])


def cut():
    t0 = time.time(); done = F.got("all", WD); DS, calls, make = ds(); d, _ = C.DN.load(); R = {r["id"]: r for r in DS.rows()}
    fl = [i for i, o in done.items() if o["used"]]; S = fl + spread(sorted(i for i, o in done.items() if not o["used"]), 30 - len(fl)); bad = []
    for i in S:
        r = R[i]; x = cut_d(d, np.datetime64(r["入る時刻_utc"][:16], "ns")); q = done[i]
        DS.DR.skeleton = make(3 if q["used"] else None)
        if one(DS, x, r) != q["r3" if q["used"] else "old"]: bad.append(i)
        if q["used"]:
            p = pole(DS, x, r, q["old"]["name"])
            if any(p[k] != q["pole_r3"][k] for k in ("a_t", "b_t", "a_px", "b_px", "pct")): bad.append((i, "柱"))
    print("後の足を消して作り直し", len(S), "行 違い", len(bad), bad[:6], f"{time.time() - t0:.0f}秒")


def pics():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    from PIL import Image
    sys.path.insert(0, str(ROOT / "scripts"))
    import picture_gate as gate
    have = {f.name for f in font_manager.fontManager.ttflist}
    plt.rcParams["font.family"] = [f for f in ("Noto Sans CJK JP", "IPAGothic", "IPAexGothic", "WenQuanYi Zen Hei") if f in have] or ["sans-serif"]
    done = F.got("all", WD); DS, calls, make = ds(); d, _ = C.DN.load(); M = C.main_rows().set_index("id", drop=False)
    W = pd.read_csv(C.TAB / "step_fb6_k38.csv.gz", comment="#", dtype=str, keep_default_na=False).set_index("id")
    S = sorted(i for i, o in done.items() if o["used"])[:6]
    for page in range((len(S) + 2) // 3):
        fig = plt.figure(figsize=(14, 14), dpi=80)
        for k, i in enumerate(S[3 * page:3 * page + 3]):
            r = M.loc[i].to_dict(); T, s = C.when(r); E, sl, tp = (float(r[c]) for c in ("入る値段", "損切り", "利確"))
            p0, p1 = done[i]["pole_old"], done[i]["pole_r3"]; tf = p1["tf"]; n = d.n_at(tf, T); a = max(0, min(p0["a"] - 12, p1["a"] - 12, n - 50)); N = n - a
            ax = fig.add_axes([.05, .685 - .32 * k, .84, .21]); op, h, l, c = (v[a:n] for v in d.arr[tf]); ends = d.end[tf][a:n]; assert ends[-1] <= T
            for j, (oo, hh, ll, cc) in enumerate(zip(op, h, l, c)):
                col = "#f0908a" if cc >= oo else "#8fb0ea"
                ax.plot([j, j], [ll, hh], color=col, lw=.8); ax.add_patch(plt.Rectangle((j - .32, min(oo, cc)), .64, max(abs(cc - oo), .002), color=col))
            for ln, col in ((p1["U"], "#7b2fbf"), (p1["Dn"], "#b26b00")):
                j0 = max(int(ln[0]), a); ax.plot(range(j0 - a, N), read.v6h.at(ln, np.arange(j0, n)), color=col, lw=1.2)
            new, old, _sw, _atr = F5.skel(DS.DR, d, tf, n, p1["b"] - 150, 3)
            ax.plot([j - a for j, _p, _k in new if j >= a], [p for j, p, _k in new if j >= a], color="#0b3fd6", lw=1.1)
            ax.plot([j - a for j, _p, _k in old if j >= a], [p for j, p, _k in old if j >= a], color="#333", lw=1.4, ls=":")
            ax.plot([p1["a"] - a, p1["b"] - a], [p1["a_px"], p1["b_px"]], color="#0a7d2c", lw=3, alpha=.6)
            ax.plot([p0["a"] - a], [p0["a_px"]], "s", mfc="none", mec="black", ms=12, mew=1.8)
            ax.plot([p1["a"] - a, p1["b"] - a], [p1["a_px"], p1["b_px"]], "o", mfc="none", mec="#0a7d2c", ms=11, mew=2)
            ax.plot([p1["deep"] - a], [d.arr[tf][2 if done[i]["old"]["name"].startswith("上昇") else 1][p1["deep"]]], "D", mfc="none", mec="#c62828", ms=10, mew=1.8)
            ys = list(l) + list(h) + [E]; pad = .1 * (max(ys) - min(ys)); y0, y1 = min(ys) - pad, max(ys) + pad
            for val, label, col in ((E, gate.entry_label(s, E, sl, tp), "black"), (sl, "損切り", "#c62828"), (tp, "利確", "#2e7d32")):
                if y0 <= val <= y1: ax.axhline(val, color=col, lw=.7, ls="--"); ax.text(N + 2, val, f"{label} {val:.3f}", color=col, va="bottom", fontsize=8)
                else: ax.text(N + 2, y1 if val > y1 else y0, f"{label} {val:.3f}(枠の外)", color=col, va="top" if val > y1 else "bottom", fontsize=8)
            ax.set_ylim(y0, y1); ax.set_xlim(-1, N * 1.18 + 3)
            ticks = sorted({int(x) for x in np.linspace(0, N - 1, 7)}); ax.set_xticks(ticks); ax.set_xticklabels([str(ends[x])[5:16].replace("T", " ") for x in ticks], fontsize=8)
            y = .685 - .32 * k
            fig.text(.01, y + .267, f"{i} {r['向き']}  {done[i]['old']['name']}({tf}足)  柱の後の戻り 前 {p0['pct']:.0f}% → 後 {p1['pct']:.0f}%(100%超は×)  K38 → {W.K38[i]}", fontsize=11)
            fig.text(.01, y + .247, f"入る時刻 {str(T)[:10]} {str(T)[11:16]}UTC(その先は描かない)  緑=直した柱  黒四角=前の柱の始点  赤ひし形=一番深い戻り  黒点線=前の骨組み  青=直した骨組み", fontsize=9)
            fig.text(.01, y + .227, gate.headline(s, E, sl, tp), fontsize=9)
        fig.text(.01, .985, "手順FB6 旗の柱  実験・観測専用・入ってよいではない", fontsize=12)
        path = OUT / f"FB6_K38_0{page + 1}.png"; assert not path.exists(), path
        fig.savefig(path); plt.close(fig); Image.open(path).convert("RGB").quantize(128).save(path, optimize=True)
        print(path.name, path.stat().st_size // 1000, "KB", S[3 * page:3 * page + 3])


if __name__ == "__main__":
    {"run": run, "table": table, "cut": cut, "pics": pics}[sys.argv[1]]()
