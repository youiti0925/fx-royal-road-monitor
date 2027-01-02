"""実験。観測専用 / READY通知不可 / 売買未使用。手順FS5: FS4(形を先に見る直し後)に、K34 の実体の条件を全部の二つの型に同じに掛け、軸B の近さを見る型の値段で測り直す。
fs4 は変えない。入る時刻までの足だけ。勝ち負けは読まない。  python -B step_fs5.py run(途中から続き) | table | pics"""
import collections
import gzip
import pickle
import re
import sys
import time
import step_fs4 as S4
C, S2, F7, np, pd, read = S4.C, S4.S2, S4.F7, S4.np, S4.pd, S4.read
OK, NG, NA, WAIT, hm = S4.OK, S4.NG, S4.NA, S4.WAIT, S4.hm
WD = C.WORK.parent / "fs5"
AX = ["軸_型の値段", "軸_型_距離pips", "軸_型の近さ"]


def extra(d, r, c, old, o):
    """二つの型の K34 の数字と、K33○ の型の値段。"""
    t, _rule = S4.pick(d, r, c, old); T, s = C.when(r); out = dict(k34=None, px=None)
    if t is None: return out
    tf = t["tf"]
    if t["name"] in S2.DOUBLE and not (t["side"] and t["side"] != s):
        A = float(d.X["atr"][tf][d.n_at(tf, T) - 1 - d.off.get(tf, 0)]); top = "山" in t["name"]; sg = 1 if top else -1
        K = "H" if top else "L"; tp = [(i, p) for i, p, k in t["pts"] if k == K]; neck = [p for _i, p, k in t["pts"] if k != K][0]
        ia, ib = tp[0][0], tp[-1][0]; O, _h, _l, Cl = d.arr[tf]; assert ia < ib < d.n_at(tf, T)
        body = [max(O[i], Cl[i]) if top else min(O[i], Cl[i]) for i in (ia, ib)]
        near = min(body) if top else max(body); mid = Cl[ia + 1:ib]
        far = (mid.min() if top else mid.max()) if len(mid) else None
        inner = None if far is None else float(near - far if top else far - near) / A
        if t.get("scene"): diff, depth = t["scene"]["diff"], t["scene"]["depth"]
        else: diff, depth = abs(tp[0][1] - tp[-1][1]) / A, sg * ((min if top else max)(p for _i, p in tp) - neck) / A
        out["k34"] = (float(diff), float(depth), inner)
    if o["new"]["K33"] == OK:
        key = o["key"]
        if key[0] == "線": out["px"] = (float(read.v6h.at(key[2], d.n_at(key[1], T))), "抜けた線の入る時刻の値")
        else: out["px"] = (float(key[2]), "首の値段")
    return out


def run(budget=45):
    t0 = time.time(); c, old, _Y = S4.inputs(); d = c["d"]; F = pickle.loads((S4.WD / "run.pkl").read_bytes()); p = WD / "run.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}
    for r in c["M"].to_dict("records"):
        i = r["id"]
        if i in done: continue
        o = F[i]
        done[i] = extra(d, r, c, old[i], o) if o["new"]["K33"] == OK or o["name"] in S2.DOUBLE else dict(k34=None, px=None)
        if time.time() - t0 > budget: break
    WD.mkdir(parents=True, exist_ok=True); p.write_bytes(pickle.dumps(done)); print(len(done), "/", len(c["M"]), f"{time.time() - t0:.0f}秒")


def table():
    done = pickle.loads((WD / "run.pkl").read_bytes()); F = pickle.loads((S4.WD / "run.pkl").read_bytes()); P = C.tab("step_fs4_cols"); assert len(done) == 2892
    c = S2.ctx(); G = c["G"].reindex(P.id); lab = G["組_合わせ"].to_numpy()
    old = pd.read_csv(C.WORK.parent / "fl_before_fs5.csv.gz", dtype=str, keep_default_na=False).set_index("id").reindex(P.id)
    Z = P.copy(); Z["K33_前"] = P.K33_main
    for k in S2.ITEMS:
        Z[f"{k}_main"] = [F[i]["new"][k] for i in Z.id]; Z[f"{k}_理由"] = [F[i]["why"][k] for i in Z.id]
    Z["K33_根拠"] = [F[i]["t"] if F[i]["new"]["K33"] == OK else "" for i in Z.id]
    Z["K38_根拠"] = [F[i]["t"] if F[i]["new"]["K38"] == OK else "" for i in Z.id]
    k34, why = list(Z.K34_main), list(Z.K34_理由); diffs = []
    for n, i in enumerate(Z.id):
        v = done[i]["k34"]
        if v is None: continue
        diff, depth, inner = v; a = diff <= .5 + 1e-9; b = depth >= 1.5 - 1e-9; e = inner is not None and inner >= .5
        new = OK if a and b and e else NG
        head = F[i]["why"]["K34"].split("。", 1)[0]
        why[n] = f"{head}。高さの差 {diff:.2f}ATR(0.5以内={'○' if a else '×'})・間の深さ {depth:.2f}ATR(1.5以上={'○' if b else '×'})・間の足の実体が首の内側へ {'—' if inner is None else f'{inner:.2f}'}ATR(0.5以上={'○' if e else '×'})"
        if new != k34[n]: diffs.append((i, k34[n], new, i in c["N"]))
        k34[n] = new
    Z["K34_main"], Z["K34_理由"] = k34, why
    px, dist, near = [], [], []
    for i in Z.id:
        o = done[i]
        if F[i]["new"]["K33"] != OK: px.append(NA); dist.append(NA); near.append(NA); continue
        E = float(G.at[i, "入る値段"]); v = o["px"][0]; ds = abs(v - E) * 100; A = float(old.at[i, "軸_ATRpips"])
        px.append(f"{v:.3f}"); dist.append(f"{ds:.1f}"); near.append(OK if ds <= A + 1e-9 else NG)
    Z["軸_型の値段"], Z["軸_型_距離pips"], Z["軸_型の近さ"] = px, dist, near
    (C.TAB / "step_fs5_cols.csv.gz").write_bytes(gzip.compress(("# 実験。観測専用 / 売買未使用。手順FS5(code/step_fs5.py)。K34 の条件をそろえ、軸B の近さを見る型の値段で測り直した版。勝ち負けは無い。\n" + Z.to_csv(index=False)).encode(), mtime=0))
    for k in S2.ITEMS:
        a, b = P[f"{k}_main"], Z[f"{k}_main"]
        for g in ("主", "重ね", "全部"):
            m = (a != b) & ((lab == g) if g != "全部" else True); print(k, g, int(m.sum()), (a[m] + "→" + b[m]).value_counts().to_dict())
    print("K34 の計算し直しで変わった", len(diffs), "首の線の場面", sum(x[3] for x in diffs), collections.Counter((x[1], x[2], x[3]) for x in diffs))
    print("首の線でない行の変わり", [(x[0], x[1], x[2], why[list(Z.id).index(x[0])].split("。", 1)[1]) for x in diffs if not x[3]][:6])
    for i in ("BL0283", "BL0407"): n = list(Z.id).index(i); print(i, k34[n], why[n].split("。", 1)[1])
    a, b = old["軸_型の近さ"].to_numpy(), Z["軸_型の近さ"].to_numpy()
    ok = Z.K33_main.to_numpy() == OK
    print("軸_型の近さ 前と違う(全行)", int((a != b).sum()), "K33○の行で", int((a[ok] != b[ok]).sum()), collections.Counter(zip(a[ok], b[ok])))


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
    c, old, _Y = S4.inputs(); d, G = c["d"], c["G"]; F = pickle.loads((S4.WD / "run.pkl").read_bytes())
    Z = C.tab("step_fs5_cols").set_index("id"); B = pd.read_csv(C.WORK.parent / "fl_before_fs5.csv.gz", dtype=str, keep_default_na=False).set_index("id")
    rng = np.random.RandomState(1012); main = [str(i) for i in rng.permutation([i for i in Z.index if G.at[i, "組_合わせ"] == "主"])]
    ok = [i for i in main if Z.K33_main[i] == OK]
    ids = [i for i in ok if B.at[i, "軸_型の近さ"] == NG and Z.軸_型の近さ[i] == OK][:2] + [i for i in ok if B.at[i, "軸_型の近さ"] == OK and Z.軸_型の近さ[i] == NG][:1] \
        + [i for i in main if Z.K33_前[i] == WAIT and Z.K33_main[i] == NG and "形がはっきりしない" in Z.K33_理由[i]][:1]
    fig = plt.figure(figsize=(14, 16), dpi=80)
    for k, i in enumerate(ids):
        r = G.loc[i].to_dict(); T, s = C.when(r); E, sl, tp = (float(r[x]) for x in ("入る値段", "損切り", "利確")); o = F[i]; t, _rule = S4.pick(d, r, c, old[i])
        tf, pts = t["tf"], t["pts"]; n = d.n_at(tf, T); lo = max(0, min(min(p[0] for p in pts) - 20, n - 70)); bottom = .745 - .24 * k
        ax = fig.add_axes([.05, bottom, .84, .145]); op, h, l, cl = (v[lo:n] for v in d.arr[tf]); ends = d.end[tf][lo:n]; N = n - lo; xs = np.arange(lo, n); assert ends[-1] <= T
        for j, (oo, hh, ll, cc) in enumerate(zip(op, h, l, cl)):
            col = "#e0524a" if cc >= oo else "#3b6fd1"
            ax.plot([j, j], [ll, hh], color=col, lw=.8); ax.add_patch(plt.Rectangle((j - .32, min(oo, cc)), .64, max(abs(cc - oo), .002), color=col))
        ax.plot([p - lo for p, _v, _k in pts if p >= lo], [v for p, v, _k in pts if p >= lo], "o", mfc="none", mec="#222", ms=11, mew=1.6)
        A = float(B.at[i, "軸_ATRpips"]) / 100; ax.axhspan(E - A, E + A, color="#999", alpha=.15)
        if t["kind"] == "線":
            if r["形"] == "e2":
                _n, u, w = C.pattern_lines(d, T, tf); lines = [u["ln"], w["ln"]]
            else:
                D, bl, _cf = F7.TRI["v"]; y = bl.loc[i[:-3] if r["形"] == "c_cf" else i]; lines = [D.line(d, y, "upper"), D.line(d, y, "lower")]
            for ln in lines: ax.plot(range(N), np.where(xs >= int(ln[0]), read.v6h.at(ln, xs), np.nan), color="#b26b00", lw=1.3)
        else:
            if o["key"]: v = o["key"][2]
            else: v = t["q"]["neck_px"] if "q" in t else t["scene"]["neck"] if t.get("scene") else t["te"]["neck_px"]
            ax.axhline(v, color="#7b2fbf", lw=1.4); ax.text(0, v, f"首 {v:.3f}", color="#7b2fbf", fontsize=9, va="bottom")
        ys = list(l) + list(h) + [E - A, E + A]; pad = .06 * (max(ys) - min(ys)); y0, y1 = min(ys) - pad, max(ys) + pad
        for val, label_, col in ((E, gate.entry_label(s, E, sl, tp), "black"), (sl, "損切り", "#c62828"), (tp, "利確", "#2e7d32")):
            if y0 <= val <= y1: ax.axhline(val, color=col, lw=.8, ls="--"); ax.text(N + 2, val, f"{label_} {val:.3f}", color=col, va="bottom", fontsize=8)
            else: ax.text(N + 2, y1 if val > y1 else y0, f"{label_} {val:.3f}(枠の外)", color=col, va="top" if val > y1 else "bottom", fontsize=8)
        ax.set_ylim(y0, y1); ax.set_xlim(-1, N * 1.18 + 3)
        ticks = sorted({int(v) for v in np.linspace(0, N - 1, 7)}); ax.set_xticks(ticks); ax.set_xticklabels([str(ends[v])[5:16].replace("T", " ") for v in ticks], fontsize=8)
        top = bottom + .145
        line2 = (f"軸B の近さ {B.at[i, '軸_型の近さ']}→{Z.軸_型の近さ[i]}: 型の値段 {Z.軸_型の値段[i]}・入る値段から {Z['軸_型_距離pips'][i]} pips(1時間足の幅 {100 * A:.1f} pips = {float(Z['軸_型_距離pips'][i]) / (100 * A):.2f} 本)"
                 if Z.K33_main[i] == OK else f"K33 {Z.K33_前[i]}→{Z.K33_main[i]}(軸B は対象外)")
        fig.text(.01, top + .056, f"{i} {r['向き']}  K33 {Z.K33_main[i]}  {line2}", fontsize=10)
        head, tail = Z.K33_理由[i].split("。", 1)
        fig.text(.01, top + .040, head, fontsize=8); fig.text(.01, top + .025, tail, fontsize=9)
        fig.text(.01, top + .010, gate.headline(s, E, sl, tp) + f"   入る時刻 {str(T)[5:16].replace('T', ' ')}UTC(先は描かない)", fontsize=9)
    fig.text(.01, .99, "手順FS5 絵 7  丸=型の点 紫=首 茶=型の線 灰の帯=入る値段±1時間足の幅1本  実験・観測専用・入ってよいではない", fontsize=11)
    path = root / "docs/research/v7_scenes/step_fs/FS_07b.png"; assert not path.exists(), path
    fig.savefig(path); plt.close(fig); Image.open(path).convert("RGB").quantize(96).save(path, optimize=True)
    print(path.name, path.stat().st_size // 1000, "KB", ids)


if __name__ == "__main__":
    {"run": run, "table": table, "pics": pics}[sys.argv[1]]()
