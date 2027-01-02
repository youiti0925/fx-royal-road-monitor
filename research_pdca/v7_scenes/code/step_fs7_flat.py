"""実験。観測専用 / READY通知不可 / 売買未使用。手順FS7: 三角・ウェッジの名前の「平ら」を、2本がそろった時から抜けた足(無ければ入る時)までの動き ÷ そろった時の幅 で測り直す(10%)。
答えの列は変えない(数えるだけ)。勝ち負けは読まない。  python -B step_fs7_flat.py run(途中から続き) | table | pics"""
import collections
import gzip
import pickle
import sys
import time
import step_fs4 as S4
C, S2, F7, np, pd, read = S4.C, S4.S2, S4.F7, S4.np, S4.pd, S4.read
OK, NG, NA, WAIT = S4.OK, S4.NG, S4.NA, S4.WAIT
WD = C.WORK.parent / "fs7"
UP = {"上昇三角", "下降ウェッジ", "上昇フラッグ"}; DOWN = {"下降三角", "上昇ウェッジ", "下降フラッグ"}


def rows():
    c = S2.ctx(); F7.TRI["v"] = c["TRI"]; M = c["M"]; G = c["G"]
    return c, [r for r in M.to_dict("records") if G.at[r["id"], "組_合わせ"] in ("主", "重ね") or r["形"] == "c"]


def one(d, r, c):
    T, s = C.when(r); i = r["id"]
    if r["形"] == "e2":
        tf = c["TF"][i]; tf = tf if tf in ("M15", "M5") else "M15"
        old, u, l = C.pattern_lines(d, T, tf)
        if u is None: return None
        U, Dn = u["ln"], l["ln"]
    else:
        D, bl, _cf = c["TRI"]; y = bl.loc[i[:-3] if r["形"] == "c_cf" else i]; tf, old = y.tf, y["name"]
        U, Dn = D.line(d, y, "upper"), D.line(d, y, "lower")
    o = dict(id=i, 形=r["形"], tf=tf, 前の名前=old, U=U, Dn=Dn)
    t0 = int(max(U[0], Dn[0])); n = d.n_at(tf, T); t1, why = n, "入る時"
    if S4.C.isline(old):
        q = F7.line(d, r, s, tf)
        if q["brk"]: t1, why = int(d.n_at(tf, read.prev5(d, int(np.searchsorted(d.end["M5"], np.datetime64(q["brk"], "ns")))))), "抜けた足"
    H = float(read.v6h.at(U, t0) - read.v6h.at(Dn, t0)); mu, md = (float(ln[3]) * (t1 - t0) for ln in (U, Dn))
    if "フラッグ" in old: new = old
    elif not H > 0: new = "高さが出ない"
    else:
        a, b = (0 if abs(m) <= .1 * H + 1e-9 else 1 if m > 0 else -1 for m in (mu, md))
        new = {(0, 1): "上昇三角", (-1, 0): "下降三角", (-1, 1): "対称三角", (1, 1): "上昇ウェッジ", (-1, -1): "下降ウェッジ",
               (0, 0): "両方平ら(三角でない)", (0, -1): "広がる(型でない)", (1, 0): "広がる(型でない)", (1, -1): "広がる(型でない)"}[(a, b)]
    o.update(新しい名前=new, t0=t0, t1=t1, 終わり=why, H=H, mu=mu, md=md)
    return o


def run(budget=45):
    t0 = time.time(); c, R = rows(); d = c["d"]; p = WD / "run.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}
    for r in R:
        if r["id"] in done: continue
        done[r["id"]] = one(d, r, c)
        if time.time() - t0 > budget: break
    WD.mkdir(parents=True, exist_ok=True); p.write_bytes(pickle.dumps(done)); print(len(done), "/", len(R), f"{time.time() - t0:.0f}秒")


def table():
    c, R = rows(); d = c["d"]; done = pickle.loads((WD / "run.pkl").read_bytes()); assert len(done) == len(R)
    G = c["G"]; fs = C.tab("step_fs6_cols").set_index("id"); fl = pd.read_csv(C.TAB / "step_fl_items.csv.gz", dtype=str, keep_default_na=False).set_index("id")
    gy = C.tab("step_fb7_gyaku").set_index("id"); rec = []
    for i, o in done.items():
        if o is None: continue
        T = C.when(G.loc[i].to_dict())[0]; tm = lambda k: str(d.end[o["tf"]][min(int(k), len(d.end[o["tf"]])) - 1 if k == o["t1"] else int(k)])[:16]
        rec.append(dict(id=i, 形=o["形"], 組_合わせ=G.at[i, "組_合わせ"], 足=o["tf"], 前の名前=o["前の名前"], 新しい名前=o["新しい名前"], 変わる=OK if o["前の名前"] != o["新しい名前"] else NG,
                        そろった時=tm(o["t0"]), 終わり=o["終わり"], 終わりの時=tm(o["t1"]), そろった時の幅pips=f"{100 * o['H']:.1f}", 上の動きpips=f"{100 * o['mu']:.1f}", 下の動きpips=f"{100 * o['md']:.1f}",
                        K33_fs6=fs.K33_main[i], K38_fs6=fs.K38_main[i], 見る型がこの線=OK if fs.K33_理由[i].startswith(f"見る型={o['前の名前']}(") else NG))
    Z = pd.DataFrame(rec)
    (C.TAB / "step_fs7_flat.csv.gz").write_bytes(gzip.compress(("# 実験。観測専用 / 売買未使用。手順FS7(code/step_fs7_flat.py)。平らを測り直した名前。答えの列は変えていない。\n" + Z.to_csv(index=False)).encode(), mtime=0))
    ch = Z[Z.変わる == OK]
    print("対象の行", len(done), "2本の線がある", len(Z), "名前が変わる", len(ch), "主", int((ch.組_合わせ == "主").sum()), "重ね", int((ch.組_合わせ == "重ね").sum()), "ほか(c)", int((~ch.組_合わせ.isin(["主", "重ね"])).sum()), ch.形.value_counts().to_dict())
    print("変わり方", collections.Counter(zip(ch.前の名前, ch.新しい名前)).most_common(10))
    print("変わる行の K33(fs6)", ch.K33_fs6.value_counts().to_dict(), "見る型がこの線の K33", ch[ch.見る型がこの線 == OK].K33_fs6.value_counts().to_dict())
    line = C.isline
    gone = {r.id for r in ch.itertuples() if line(r.前の名前) and not line(r.新しい名前)}
    born = {r.id for r in ch.itertuples() if not line(r.前の名前) and line(r.新しい名前)}
    print("型でなくなる行", len(gone), "型でなかったのに型になる行", len(born))
    seen = set(Z.id[(Z.見る型がこの線 == OK)])
    k33 = [i for i in gone & seen if fs.K33_main[i] in (OK, WAIT)]; k38 = [i for i in gone & seen if fs.K38_main[i] == OK]
    pb = [i for i in gone if fl.型の抜け[i] in (OK, WAIT)]; k25 = [i for i in gone if fl.K25[i] == OK]
    rv = [i for i in gone if gy.K33_逆向きの型の抜け.get(i) in (OK, WAIT) and G.at[i, "形"] and gy.型の名前.get(i, "") and done[i]["前の名前"] in gy.型の名前[i]]
    n47 = n48 = 0
    for i in set(k33) | set(pb) | set(rv):
        x = fl.loc[i]; k = NG if i in k33 else x.K33; p = NG if i in pb else x.型の抜け; a = NG if i in rv else x.逆の型
        pro = OK in (k, p); con = a == OK; new = OK if pro and not con else NG if con and not pro else "分からない"
        if new != x.K47_型:
            n47 += 1; e = [x[f"K47_{n}"] for n in ("上の足の向き", "ダウの形", "支え・抵抗")] + [new] + [x[f"K47_{n}"] for n in ("ローソク足", "指標", "ファンダ", "損切りの位置")]
            n48 += (NG if NG in e else "分からない" if "分からない" in e else OK) != x.K48
    ax = sum(fl.ax_pat_m162[i] == OK for i in k33)
    dr = lambda nm: 1 if nm in UP else -1 if nm in DOWN else 0
    side = [r.id for r in ch.itertuples() if dr(r.前の名前) != dr(r.新しい名前)]
    nb = []
    for r in ch[ch.形 != "e2"].itertuples():
        x = fl.loc[r.id]; s = 1 if G.at[r.id, "向き"] == "買い" else -1
        flat_new = (r.新しい名前 == "上昇三角" and s > 0) or (r.新しい名前 == "下降三角" and s < 0)
        flat_old = str(C.tab("step_fa_cols").set_index("id").K17_18_why.get(r.id, "")) != ""
        if flat_new != flat_old: nb.append(r.id)
    print("答えが変わる行(下限。型が無くなる分): K33", len(k33), "K38", len(k38), "型の抜け", len(pb), "K25", len(k25), "逆の型", len(rv), "軸B", ax, "K47_型", n47, "K48", n48, "K34・K39 0(名前を使わない)")
    print("向きの扱いが変わる(名前から向き)", len(side), "c の K17・K18 の平らの辺の扱いが変わる", len(nb))
    print("K33○の行で型がなくなる", [i for i in k33][:5], "抜けた足が無い(入る時まで)", int((ch.終わり == "入る時").sum()))


def pics():
    import importlib.util
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    from PIL import Image
    have = {f.name for f in font_manager.fontManager.ttflist}
    plt.rcParams["font.family"] = [f for f in ("Noto Sans CJK JP", "IPAGothic", "IPAexGothic", "WenQuanYi Zen Hei") if f in have] or ["sans-serif"]
    root = C.HERE.parents[1]
    sp = importlib.util.spec_from_file_location("picture_gate", root / "scripts/picture_gate.py"); gate = importlib.util.module_from_spec(sp); sp.loader.exec_module(gate)
    c, _R = rows(); d, G = c["d"], c["G"]; done = pickle.loads((WD / "run.pkl").read_bytes()); Z = C.tab("step_fs7_flat")
    z = Z[(Z.変わる == OK) & (Z.K33_fs6 != NG) & (Z.見る型がこの線 == OK) & (Z.組_合わせ == "主")]
    rng = np.random.RandomState(1014); ids = []; seen = set()
    order = list(rng.permutation(len(z)))
    for k in order:
        r = z.iloc[k]; key = (r.前の名前, r.新しい名前)
        if key not in seen and len(ids) < 4: seen.add(key); ids.append(r.id)
    for k in order:
        if len(ids) < 4 and z.iloc[k].id not in ids: ids.append(z.iloc[k].id)
    fig = plt.figure(figsize=(14, 16), dpi=80)
    for k, i in enumerate(ids):
        r = G.loc[i].to_dict(); T, s = C.when(r); E, sl, tp = (float(r[x]) for x in ("入る値段", "損切り", "利確")); o = done[i]; tf, U, Dn = o["tf"], o["U"], o["Dn"]
        n = d.n_at(tf, T); first = int(min(U[0], Dn[0])); lo = max(0, min(first - 10, n - 70)); bottom = .745 - .24 * k; ax = fig.add_axes([.05, bottom, .84, .15])
        op, h, l, cl = (v[lo:n] for v in d.arr[tf]); ends = d.end[tf][lo:n]; N = n - lo; xs = np.arange(lo, n); assert ends[-1] <= T
        for j, (oo, hh, ll, cc) in enumerate(zip(op, h, l, cl)):
            col = "#e0524a" if cc >= oo else "#3b6fd1"
            ax.plot([j, j], [ll, hh], color=col, lw=.8); ax.add_patch(plt.Rectangle((j - .32, min(oo, cc)), .64, max(abs(cc - oo), .002), color=col))
        for ln, px in ((U, d.arr[tf][1]), (Dn, d.arr[tf][2])):
            ax.plot(range(N), np.where(xs >= int(ln[0]), read.v6h.at(ln, xs), np.nan), color="#b26b00", lw=1.3)
            ax.plot([p - lo for p in (int(ln[0]), int(ln[2])) if p >= lo], [px[p] for p in (int(ln[0]), int(ln[2])) if p >= lo], "o", mfc="none", mec="#222", ms=10, mew=1.5)
        t0, t1 = o["t0"], min(o["t1"], n - 1)
        for x_ in (t0, t1): ax.axvline(x_ - lo, color="#555", lw=1, ls=":")
        for ln in (U, Dn):
            y0_ = float(read.v6h.at(ln, t0)); ax.plot([t0 - lo, t1 - lo], [y0_, y0_], color="#2e7d32", lw=1, ls="-")
        ys = list(l) + list(h) + [E]; pad = .14 * (max(ys) - min(ys)); y0, y1 = min(ys) - pad, max(ys) + pad
        for val, label_, col in ((E, gate.entry_label(s, E, sl, tp), "black"), (sl, "損切り", "#c62828"), (tp, "利確", "#2e7d32")):
            if y0 <= val <= y1: ax.axhline(val, color=col, lw=.8, ls="--"); ax.text(N + 2, val, f"{label_} {val:.3f}", color=col, va="bottom", fontsize=8)
            else: ax.text(N + 2, y1 if val > y1 else y0, f"{label_} {val:.3f}(枠の外)", color=col, va="top" if val > y1 else "bottom", fontsize=8)
        ax.set_ylim(y0, y1); ax.set_xlim(-1, N * 1.18 + 3)
        ticks = sorted({int(v) for v in np.linspace(0, N - 1, 7)}); ax.set_xticks(ticks); ax.set_xticklabels([str(ends[v])[5:16].replace("T", " ") for v in ticks], fontsize=8)
        top = bottom + .15; H = o["H"]
        fig.text(.01, top + .048, f"{i} {r['向き']} ({tf}足)  名前 {o['前の名前']} → {o['新しい名前']}   K33(今) {Z.set_index('id').K33_fs6[i]}", fontsize=11)
        fig.text(.01, top + .030, f"点線の間(そろった時→{o['終わり']})で: そろった時の幅 {100 * H:.1f} pips・上の線の動き {100 * o['mu']:+.1f}({abs(o['mu']) / H:.0%})・下の線の動き {100 * o['md']:+.1f}({abs(o['md']) / H:.0%})  10%以内=平ら。緑=水平の目安", fontsize=9)
        fig.text(.01, top + .012, gate.headline(s, E, sl, tp) + f"   入る時刻 {str(T)[5:16].replace('T', ' ')}UTC(先は描かない)", fontsize=9)
    fig.text(.01, .99, "手順FS7 絵 9  茶=型の上下の線 丸=線の2点  実験・観測専用・入ってよいではない", fontsize=11)
    path = root / "docs/research/v7_scenes/step_fs/FS_09.png"; assert not path.exists(), path
    fig.savefig(path); plt.close(fig); Image.open(path).convert("RGB").quantize(96).save(path, optimize=True)
    print(path.name, path.stat().st_size // 1000, "KB", ids, "候補", len(z))


if __name__ == "__main__":
    {"run": run, "table": table, "pics": pics}[sys.argv[1]]()
