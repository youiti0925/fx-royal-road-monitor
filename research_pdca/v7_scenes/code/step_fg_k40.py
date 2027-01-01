"""実験・観測専用。FG: K40_side = 反転の足の種類・見る範囲・帯の幅は今の主のまま。線(4時間足の線・日足の山谷)は入る時の5分足の終値の支える側だけ、
戻りの帯は終値が反対側へ抜けていない物だけ。当たった足の終値も同じ側。勝ち負けは読まない。
帯は全部の形で step_bs_k40.one の 3 種類。見る範囲は e2=今の主、c=今の列(step_bm2_inputs)と同じ三角の線の範囲、c_cf=step_cx2_trirows5。
python3 -B step_fg_k40.py part e2|c|c_cf 秒 | table | check i n | cut i n | pics"""
import sys, pickle, time, gzip, importlib.util
from pathlib import Path
T0 = time.time(); sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]; T = H / "tables"; ROOT = H.parents[1]; W = Path("/tmp/claude-0/s/297670254253/scratchpad/fg")
sys.path.insert(0, str(ROOT / "scripts"))
import picture_gate
def L(n, f):
    s = importlib.util.spec_from_file_location(n, H / "code" / f); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
N = L("fgd5", "step_dn5_k40.py")                 # 足の列(bars_of)は DN5 と同じ。このファイルは読むだけ
K40, np, pd, read, I, BI, F = N.K40, N.np, N.pd, N.read, N.I, N.BI, N.F
OK, NG, EPS = "○", "×", 1e-6
def rd(f): return N.rd(f)
R5 = None; CTX = {}

def main_rows(): return rd("step_dw7_main.csv.gz").to_dict("records")

def zones(d, Te, sg):
    """今の主の帯。-> [(下, 上, 名前, 線の値段 or None=戻りの帯)]"""
    w = read.wave_big(d, "H4", Te)
    Z = [(float(w["band_lo_px"]), float(w["band_hi_px"]), "4時間足の戻りの帯", None)] if w["ok"] and w["dir"] == sg else []
    for nm, ls in (("4時間足の線", [v["px"] for v in K40.h4_px(d, Te)]), ("日足の山谷", read.upper_swings(d, Te, "H4")[0])):
        Z += [(float(v) - read.Z, float(v) + read.Z, nm, float(v)) for v in ls]
    return Z

def edge(z, sg):
    """終値がここより反対側なら使わない: 線は線の値段、帯は支える側と逆の端(買いは下の端)。"""
    return z[3] if z[3] is not None else z[0] if sg > 0 else z[1]

def side_ok(z, close, sg): return sg * (close - edge(z, sg)) >= -EPS

def close_at(d, tf, end):
    j = int(np.searchsorted(d.end[tf], end, "left")); assert d.end[tf][j] == end
    return float(d.arr[tf][3][j])

def is_rev(k, sg): return I.rev_candle(k, sg) or ("はらみ足" in k["names"] and k["colour"] == sg)

def bars_for(d, r, env):
    """-> (今の主の足の列 [(閉じた時刻, 足の分足, 足)](種類で絞る前), 時刻・向き)。三角の確かめ後は trirows5 の範囲。"""
    i, T_s, side = r["id"], r["入る時刻_utc"][:16], r["向き"]; sg = 1 if side == "買い" else -1
    if r["形"] == "c_cf":
        C, X, dec = env["C"], env["X"], env["dec"]; x = X[i]; brk = C.k24(x)["brk"]
        _a, _h, bars = R5.main_k40(C, x, dec[i], brk, R5.zones(C, x))
        return bars
    if r["形"] == "c":                           # 三角の確かめ前: 今の列(step_bm2_inputs)と同じ。step_bs_k40.one に三角の抜けた側の線を渡した形
        N1 = env["N1"]; y = env["tri"].loc[i].to_dict(); Te = np.datetime64(T_s, "ns")
        e, _n = N1.line_entry(d, Te, env["order"][int(i[2:]) - 1][1], sg)
        xl = dict(R=dict(T=str(Te)[:19], wave=dict(H4=read.wave_big(d, "H4", Te))), d=d, tf=y["tf"], sg=sg, given=(e, "型の線"), flat=None)
        got = sorted([(np.datetime64(k["time"], "ns"), mins, tfj, k) for mins, tfj, k, skip in I._k40_bars(xl) if not skip], key=lambda q: (q[0], q[1]))
        return [(e_, tfj, k) for e_, _m, tfj, k in got]
    src, it = env["src"], env["it"]; tg = F.context.targets[src[i]]; key = (T_s, side); prev = tg.get(key); o = it.loc[i]
    if T_s != o.time_utc: tg[key] = tg[(o.time_utc, side)]
    try:
        Te = np.datetime64(T_s, "ns"); g = tg[key]; rep = K40.M.ranked(d, Te, g, sg, K40.M.RANK)[0]; e, word, line_tf = K40.M.row_line(d, Te, rep, sg)
        R = dict(T=str(Te)[:19], wave=dict(H4=read.wave_big(d, "H4", Te)), levels_raw=K40.h4_px(d, Te))
        xl = dict(R=R, d=d, tf=line_tf, sg=sg, given=(e, word), flat=None if rep.type == "1" else K40.M.CLS[rep.type])
        bars = sorted([(np.datetime64(k["time"], "ns"), mins, tfj, k) for mins, tfj, k, skip in I._k40_bars(xl) if not skip], key=lambda q: (q[0], q[1]))
    finally:
        if T_s != o.time_utc:
            if prev is None: del tg[key]
            else: tg[key] = prev
    return [(e_, tfj, k) for e_, _m, tfj, k in bars]

def env_of(forms):
    global R5
    e = {}
    if set(forms) - {"c_cf"}: e["d"] = F.load(BI.CACHE)
    if "e2" in forms: e["src"], e["it"] = N.setup_targets()
    if "c" in forms:
        N1 = e["N1"] = L("fgn1", "step_bn_items.py"); e["tri"] = N1.tri_rows().set_index("id"); e["order"] = N1.tris(e["d"])
    if "c_cf" in forms:
        R5 = L("fgr5", "step_cx2_trirows5.py"); e["C"] = R5.R3.Ctx(); e["dec"] = R5.decisions()
        e["X"] = rd("step_cx2_trirows5.csv.gz").set_index("id", drop=False).to_dict("index")
    return e

def pick(hits, sg):
    last = max(h[0] for h in hits); tip = lambda k: k["l"] if sg > 0 else k["h"]
    return min((h for h in hits if h[0] == last), key=lambda h: (abs(tip(h[2]) - (h[3][0] + h[3][1]) / 2), h[3][2]))

def one(d, r, env):
    sg = 1 if r["向き"] == "買い" else -1; Te = np.datetime64(r["入る時刻_utc"][:16], "ns")
    bars = bars_for(d, r, env); Z = zones(d, Te, sg)
    close = float(d.arr["M5"][3][d.n_at("M5", Te) - 1]); n4 = d.n_at("H4", Te); atr4 = float(d.X["atr"]["H4"][n4 - 1 - d.off.get("H4", 0)])
    rev = [(e, tf, k) for e, tf, k in bars if is_rev(k, sg)]
    old = [(e, tf, k, z) for e, tf, k in rev for z in Z if k["l"] <= z[1] + EPS and k["h"] >= z[0] - EPS]
    new = [h for h in old if side_ok(h[3], close, sg) and side_ok(h[3], close_at(d, N.JT[h[1]], h[0]), sg)]
    unk = "まだ" if r["形"] == "c_cf" and not bars else "分からない" if not Z else ""
    o = dict(id=r["id"], 形=r["形"], 組=r["組_合わせ"], 向き=r["向き"], 入る時刻_utc=r["入る時刻_utc"][:16], 入る時の5分足の終値=f"{close:.3f}",
             K40_side=unk or (OK if new else NG), K40_前の作り直し=unk or (OK if old else NG), 見た足の数=len(bars), 反転の足の数=len(rev))
    o["理由_×"] = "" if o["K40_side"] != NG else "足が無い" if not rev else "足はあるが線に触れない" if not old else "触れたが反対側"
    for pre, hits in (("", new), ("前_", old)):
        if not hits or unk: continue
        e, tf, k, z = pick(hits, sg); tip = k["l"] if sg > 0 else k["h"]
        dist = abs(tip - z[3]) if z[3] is not None else max(z[0] - tip, tip - z[1], 0.0)
        o.update({pre + "足の時刻": str(e)[:16], pre + "足の分足": tf, pre + "足の種類": "・".join(k["names"]) or "入る向きの片側のひげ", pre + "足の終値": f"{close_at(d, N.JT[tf], e):.3f}",
                  pre + "帯の名前": z[2], pre + "線の値段": "" if z[3] is None else f"{z[3]:.3f}", pre + "帯_下": f"{z[0]:.3f}", pre + "帯_上": f"{z[1]:.3f}",
                  pre + "先からの距離_pips": f"{100 * dist:.1f}", pre + "先からの距離_ATR4h": f"{dist / atr4:.3f}"})
    return o

def part(form, budget):
    env = env_of([form]); d = env["C"].d if form == "c_cf" else env["d"]; W.mkdir(parents=True, exist_ok=True)
    p = W / f"{form}.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}; R = [r for r in main_rows() if r["形"] == form]
    for r in R:
        if r["id"] in done: continue
        if time.time() - T0 > budget: break
        done[r["id"]] = one(d, r, env)
    p.write_bytes(pickle.dumps(done)); print(form, len(done), "/", len(R), round(time.time() - T0), "秒")

def table():
    got = {}
    for f in ("e2", "c", "c_cf"): got.update(pickle.loads((W / f"{f}.pkl").read_bytes()))
    X = pd.DataFrame([got[r["id"]] for r in main_rows()]).fillna("")
    a = rd("step_dn5_k40.csv.gz").set_index("id").K40_今; b = rd("step_ck_items.csv.gz").set_index("id").K40; c = rd("step_cx2_trirows5.csv.gz").set_index("id").K40
    X.insert(5, "K40_前の主", [{"e2": a, "c": b, "c_cf": c}[f][i] for i, f in zip(X.id, X.形)])
    (T / "step_fg_k40.csv.gz").write_bytes(gzip.compress(("# 実験・観測専用。勝ち負けは読んでいない。K40_side=反転の足。線は入る時の5分足の終値の支える側だけ・戻りの帯は終値が反対側へ抜けていない物だけ・当たった足の終値も同じ側。前_=側で絞らない時の足。作り方 code/step_fg_k40.py\n" + X.to_csv(index=False)).encode(), mtime=0))
    d = X[X.K40_前の主 != X.K40_前の作り直し]; print("行", len(X), "| 前の主と作り直しの違い", len(d), d.groupby("形").size().to_dict())
    for nm, Y in (("主", X[X.組 == "主"]), ("主以外", X[X.組 != "主"])):
        print(nm, len(Y), "前○", int((Y.K40_前の主 == OK).sum()), "今○", int((Y.K40_side == OK).sum()), "変わり方", Y.groupby(["K40_前の主", "K40_side"]).size().to_dict())
        print(" ×の理由", Y[Y.K40_side == NG]["理由_×"].value_counts().to_dict())
    for i in ("X4988", "X4702"):
        print(i, {k: v for k, v in X.set_index("id").loc[i].to_dict().items() if v != ""})

def sample(n, seed):
    X = rd("step_fg_k40.csv.gz"); return X.iloc[np.sort(np.random.RandomState(seed).choice(len(X), n, replace=False))]

def load_done(nm):
    p = W / nm; return p, (pickle.loads(p.read_bytes()) if p.exists() else {})

def check(i, n):
    """別の書き方: 線・日足の山谷・側・足の終値を生の足から書き直す(足の列と型、4時間足の戻りの帯の値段は同じ部品)。"""
    S = sample(200, 20270201).iloc[i::n]; M = {r["id"]: r for r in main_rows()}
    env = env_of(set(S.形)); p, D = load_done(f"check_{i}.pkl")
    for x in S.to_dict("records"):
        if x["id"] in D: continue
        if time.time() - T0 > 500: break
        r = M[x["id"]]; d = env["C"].d if r["形"] == "c_cf" else env["d"]; sg = 1 if r["向き"] == "買い" else -1; Te = np.datetime64(r["入る時刻_utc"][:16], "ns")
        bars = bars_for(d, r, env)
        nm5 = int((d.end["M5"] <= Te).sum()); close = float(d.arr["M5"][3][nm5 - 1])
        n4 = int((d.end["H4"] <= Te).sum()); off = d.off.get("H4", 0); _, h, l, _ = d.arr["H4"]; h4 = set()
        for q in range(off + max(0, n4 - off - 60), n4 - 5):
            if q - 5 >= 0 and h[q] > max(h[q - 5:q]) and h[q] >= max(h[q + 1:q + 6]): h4.add(float(h[q]))
            if q - 5 >= 0 and l[q] < min(l[q - 5:q]) and l[q] <= min(l[q + 1:q + 6]): h4.add(float(l[q]))
        nd = int((d.end["D"] <= Te).sum()); _, dh, dl, _ = (v[max(0, nd - 800):nd] for v in d.arr["D"]); dd = set()
        for q in range(5, len(dh) - 5):
            if dh[q] >= max(dh[q - 5:q + 6]): dd.add(float(dh[q]))
            if dl[q] <= min(dl[q - 5:q + 6]): dd.add(float(dl[q]))
        Z = [(v - .03, v + .03, v) for v in list(h4) + list(dd)]                                   # (下, 上, 側を見る値段)
        w = read.wave_big(d, "H4", Te)
        if w["ok"] and w["dir"] == sg: Z.append((w["band_lo_px"], w["band_hi_px"], w["band_lo_px"] if sg > 0 else w["band_hi_px"]))
        best = None
        for e, tf, k in bars:
            if not is_rev(k, sg): continue
            cl = float(d.arr[N.JT[tf]][3][int((d.end[N.JT[tf]] <= e).sum()) - 1])
            for lo, hi, v in Z:
                above = (lambda q: q >= v - 1e-6) if sg > 0 else (lambda q: q <= v + 1e-6)
                if not (k["h"] < lo - 1e-6 or k["l"] > hi + 1e-6) and above(close) and above(cl): best = e if best is None else max(best, e)
        v = OK if best is not None else "まだ" if r["形"] == "c_cf" and not bars else NG
        same = v == x["K40_side"] and ("" if best is None else str(best)[:16]) == x["足の時刻"]
        D[x["id"]] = same; p.write_bytes(pickle.dumps(D))
        if not same: print("違う", x["id"], v, x["K40_side"], str(best)[:16], x["足の時刻"])
    print("別の書き方 分け", i, len(D), "/", len(S), "違い", sum(not q for q in D.values()))

def cut(i, n):
    S = sample(30, 20270202).iloc[i::n]; M = {r["id"]: r for r in main_rows()}; env = env_of(set(S.形)); p, D = load_done(f"cut_{i}.pkl")
    if set(S.形) - {"c_cf"}:
        B2 = L("fgb2", "step_bi2_table.py"); m1, _c = B2.S.load(B2.CACHE)
    for x in S.to_dict("records"):
        if x["id"] in D: continue
        if time.time() - T0 > 500: break
        r = M[x["id"]]; Ts = pd.Timestamp(r["入る時刻_utc"][:16])
        if r["形"] == "c_cf":
            C2 = env["C"].cut(r["入る時刻_utc"][:16]); a, b = one(env["C"].d, r, env), one(C2.d, r, dict(env, C=C2))
        else:
            d2 = read.prep(read.v5.C(m1[m1.t < Ts].reset_index(drop=True), Ts)); a, b = one(env["d"], r, env), one(d2, r, env)
        diff = {k: (a.get(k), b.get(k)) for k in set(a) | set(b) if str(a.get(k)) != str(b.get(k))}
        same = not diff and a["K40_side"] == x["K40_side"]; D[x["id"]] = same; p.write_bytes(pickle.dumps(D))
        if not same: print("違う", x["id"], diff)
    print("後を消す試し 分け", i, len(D), "/", len(S), "違い", sum(not q for q in D.values()))

def pics():
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager as fm
    from matplotlib.patches import Rectangle
    for f in fm.findSystemFonts():
        if "ipag" in f.lower() or "NotoSansCJK" in f:
            fm.fontManager.addfont(f); plt.rcParams["font.family"] = fm.FontProperties(fname=f).get_name(); break
    X = rd("step_fg_k40.csv.gz"); M = {r["id"]: r for r in main_rows()}; env = env_of(["e2"]); d = env["d"]
    Y = X[(X.組 == "主") & (X.形 == "e2")]; rs = np.random.RandomState(304)
    keep = list(rs.choice(Y[(Y.K40_前の主 == OK) & (Y.K40_side == OK)].id.values, 3, replace=False))
    lost = ["X4988"] + list(rs.choice(Y[(Y.K40_前の主 == OK) & (Y.K40_side == NG) & (Y.id != "X4988")].id.values, 2, replace=False))
    out = ROOT / "docs/research/v7_scenes/step_fg"; out.mkdir(parents=True, exist_ok=True); x_ = X.set_index("id")
    for stem, ids, ttl in (("FG_K40_01", keep, "○のまま(支える側の線・帯で反転の足)"), ("FG_K40_02", lost, "前は○ → 今は×(触れた線・帯が反対側)")):
        fig, axs = plt.subplots(3, 1, figsize=(13, 16))
        for ax, i in zip(axs, ids):
            r, q = M[i], x_.loc[i]; sg = 1 if r["向き"] == "買い" else -1; Te = np.datetime64(r["入る時刻_utc"][:16], "ns")
            pre = "" if q.K40_side == OK else "前_"; tf = N.JT[q[pre + "足の分足"]]; end = np.datetime64(q[pre + "足の時刻"], "ns")
            n = d.n_at("M5", Te); jh = int(np.searchsorted(d.end["M5"], end, "left")); w3 = 3 if tf == "M15" else 1
            a = max(0, min(n - 60, jh - w3 - 12)); o, h, l, c = (v[a:n] for v in d.arr["M5"]); m = n - a
            for j in range(m):
                col = "#d32f2f" if c[j] >= o[j] else "#1565c0"; ax.plot([j, j], [l[j], h[j]], color=col, lw=.8)
                ax.add_patch(Rectangle((j - .35, min(o[j], c[j])), .7, max(abs(c[j] - o[j]), .001), color=col))
            lo, hi = float(q[pre + "帯_下"]), float(q[pre + "帯_上"]); ax.axhspan(lo, hi, color="#ffb300", alpha=.3)
            if q[pre + "線の値段"]: ax.axhline(float(q[pre + "線の値段"]), color="#e65100", lw=1.6)
            ax.axvspan(jh - a - w3 + .5, jh - a + .5, color="#43a047", alpha=.25)
            entry, stop, tp = float(r["入る値段"]), float(r["損切り"]), float(r["利確"])
            ax.axhline(entry, color="black", lw=1, ls="--"); ax.axhline(stop, color="#6a1b9a", lw=1, ls=":")
            ax.plot([m - 1], [entry], marker="^" if sg > 0 else "v", ms=11, color="black")
            ok, risk, gain, rr = picture_gate.check(sg, entry, stop, tp)
            ys = [l.min(), h.max(), lo, hi, entry, stop]; pad = (max(ys) - min(ys)) * .06; ax.set_ylim(min(ys) - pad, max(ys) + pad); ax.set_xlim(-1, m + 1)
            ax.set_xticks(range(0, m, max(1, m // 8))); ax.set_xticklabels([str(d.end["M5"][a + j])[5:16].replace("T", " ") for j in range(0, m, max(1, m // 8))], fontsize=8)
            line = f"線 {float(q[pre + '線の値段']):.3f}" if q[pre + "線の値段"] else f"帯 {lo:.3f}〜{hi:.3f}"
            ax.set_title(f"{i} {r['向き']}  {'' if ok else '【見送り】'}K40 {q.K40_前の主} → {q.K40_side}   {q[pre + '帯の名前']} {line}\n"
                         f"反転の足(緑) {q[pre + '足の分足']} {q[pre + '足の時刻'][5:].replace('T', ' ')}(UTC) 終値 {q[pre + '足の終値']} {q[pre + '足の種類']}\n"
                         f"入る値段(黒の破線) {entry:.3f} その時の5分足の終値 {q['入る時の5分足の終値']}  損切り(紫の点線) {stop:.3f}  利確 {tp:.3f}(線は描いていない) {rr:.1f}倍", fontsize=10, loc="left")
        fig.suptitle(f"実験・観測専用・入ってよいではない  K40 反転の足  {ttl}\nオレンジ=線、黄=その帯。右端が入る時(後の足は描いていない)", fontsize=12)
        fig.tight_layout(rect=(0, 0, 1, .955)); fig.savefig(out / f"{stem}.png", dpi=75); plt.close(fig); print(stem, ids)

if __name__ == "__main__":
    a = sys.argv
    if a[1] == "part": part(a[2], float(a[3]))
    elif a[1] in ("check", "cut"): globals()[a[1]](int(a[2]), int(a[3]))
    else: globals()[a[1]]()
