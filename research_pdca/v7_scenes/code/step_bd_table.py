"""実験。観測専用 / READY通知不可 / 売買未使用。手順BD(D50): 3つの根拠(K29 K30 K31 K33 K36)を1つの表に並べる。記録だけ。止める条件は足さない。行は減らさない。勝ち負けは数えない。
A=k31_h(4時間足の波)。別の列に1時間足の波で同じ決まりを当てた h1_h。B=今のK29の根拠B(K33=首の抜け、またはM162の型の抜け)。C=k36_v8(○ と ○(離れた) を分ける)。
数字と決め方は全部 AI の仮の決め方。使うのはその時刻より前の足だけ。
python -B step_bd_table.py [行数の上限(時間を測る時)]"""
import gzip
import importlib.util
import itertools
import re
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


G = _load("v7stepbdg", HERE / "code/step_ag_table.py")
S, read, np, pd, I, END, CACHE, TAB = G.S, G.read, G.np, G.pd, G.AF.I, G.END, G.CACHE, G.TAB
EPS = 1e-9
PLANS = ("m15", "h1", "w")          # 今の値段から15分足ATR1つ以内 / 1時間足ATR1つ以内 / 3つの値段の幅が1時間足ATR1つ以内
yn = G.yn


def atr(d, tf, T):
    return 100 * float(read.atr_i(d, tf, d.n_at(tf, T) - 1 - d.off.get(tf, 0)))


def now_px(d, T):
    return float(d.arr["M5"][3][d.n_at("M5", T) - 1])


def wave_of(d, T, tf):
    if tf == "H4": return read.wave_big(d, "H4", T)
    return read.wave(d, "H1", T, read.flow_series(d, "H1"))          # 1時間足の流れの始点から端まで(所有者の決まり23)


def a_axis(d, T, sg, tf):
    """k31_h と同じ決まりを tf の波に当てる(手順 AG・AK・AL・AM の式)。tf=H4 は表の k31_h と全行で一致する事を確かめる。"""
    out = dict(base="×", h="×", lo=None, hi=None, f_t="", f_px="", t_t="", t_px="", dist="", why="波が読めない")
    w = wave_of(d, T, tf)
    if not w.get("ok") or w.get("dir", 0) == 0: return out
    p0, p1 = round(w["start_px"], 3), round(w["end_px"], 3); lo, hi = round(w["band_lo_px"], 3), round(w["band_hi_px"], 3)
    t0, t1 = np.datetime64(w["start_t"], "ns"), np.datetime64(w["end_t"], "ns")
    void = I.void_at(dict(d=d, R=dict(T=str(T)[:19])), w, tf)
    now = now_px(d, T); dist = round(100 * max(lo - now, now - hi, 0.0), 1)
    out.update(lo=lo, hi=hi, f_t=w["start_t"], f_px=p0, t_t=w["end_t"], t_px=p1, dist=dist)
    if w["dir"] != sg: out["why"] = "波の向きが入る向きと逆"; return out
    if void is not None: out["why"] = "失効(終値で78.6%より深く戻した)"; return out
    if w["depth"] < .5 - EPS: out["why"] = "帯(50%)に届いていない"; return out
    out["base"] = "○"
    # 波がきれい・本数・戻りすぎ・帯の近さ・触れの新しさ
    n5 = d.n_at("M5", T); _, h5, l5, c5 = (v[:n5] for v in d.arr["M5"]); e5 = d.end["M5"][:n5]
    n4 = d.n_at("H4", T); old = np.flatnonzero(d.end["H4"][:n4] <= e5[0])
    E = np.concatenate([d.end["H4"][:n4][old], e5]); H = np.concatenate([d.arr["H4"][1][:n4][old], h5]); Lw = np.concatenate([d.arr["H4"][2][:n4][old], l5])
    Cl = np.concatenate([d.arr["H4"][3][:n4][old], c5]); unit = dict(H4=48, H1=12)[tf]
    wt = np.concatenate([np.full(len(old), 48 / unit), np.full(n5, 1 / unit)])
    i = int(np.searchsorted(E, t0, "left")); j = int(np.searchsorted(E, t1, "right"))
    st = 1 if p1 > p0 else -1; size = st * (p1 - p0)
    over = max(0.0, float(H[i:j].max()) - max(p0, p1), min(p0, p1) - float(Lw[i:j].min())) * 100
    bars = float(wt[i + 1:j].sum())
    after = (Lw if st > 0 else H)[j:]; pb = float(Cl[j - 1])
    if len(after): pb = float(min(pb, after.min()) if st > 0 else max(pb, after.max()))
    depth = st * (p1 - pb) / size
    _o, h, l, c, e = G.bars(d, "M15", T); k = np.flatnonzero((l <= hi + 1e-9) & (h >= lo - 1e-9) & (e > t1))
    touched = len(k) > 0; fresh = touched and len(c) - 1 - int(k[-1]) <= 24
    inside = lo - 1e-9 <= now <= hi + 1e-9; turned = touched and (now > hi if st > 0 else now < lo)
    tfatr = round(atr(d, tf, T), 1)
    bad = [x for x, ok in (("波の途中に始点・終点を越える所がある", over <= 1e-7), (f"波が{G.I.TFJ[tf]}足1本より短い", bars >= 1 - EPS), ("ひげで78.6%以上戻した", not depth >= .786 - 1e-9),
                           (f"帯まで{G.I.TFJ[tf]}足ATRの半分より遠い", float(f"{dist / tfatr:.2f}") <= .5 + 1e-9), ("帯に触れたのが15分足24本より前", fresh), ("帯の向こう側に抜けたまま", inside or turned)) if not ok]
    out.update(h=yn(not bad), why=" / ".join(bad))
    return out


def past_neck(d, T, sg, tf):
    """記録の列: 一番新しい山2つだけでなく、直近210本の続きの山2つ(3つ)で、首を終値で抜けて壊れていない型。首が今の値段に一番近い物。-> (首, 型, 抜けた時刻) か None"""
    n = d.n_at(tf, T); _, h, l, c = d.arr[tf]; A = float(d.X["atr"][tf][n - 1]); s = 1 if sg < 0 else -1      # 売り=山の型、買い=底の型(上下を返す)
    hi, lo, cl = (h, l, c) if s > 0 else (-l, -h, -c)
    P = d.m(("bdpiv", tf, s), lambda: np.array(sorted(read.pivots(d, tf)[0 if s > 0 else 1]), int))
    q = P[np.searchsorted(P, n - 210):np.searchsorted(P, n - 1 - read.WING[tf], "right")]
    now = now_px(d, T); best = None
    for idx in range(1, len(q)):
        cand = []
        a, e = int(q[idx - 1]), int(q[idx])
        if e - a >= 4 and abs(hi[a] - hi[e]) <= read.DOUBLE_ATR * A + EPS: cand.append(("二つの" + ("山" if s > 0 else "底"), e, float(max(hi[a], hi[e])), float(lo[a + 1:e].min())))
        if idx >= 2:
            z, b = int(q[idx - 2]), int(q[idx - 1])
            if e - b >= 2 and b - z >= 2 and hi[b] > hi[z] and hi[b] > hi[e] and abs(hi[z] - hi[e]) <= read.DOUBLE_ATR * A + EPS:
                cand.append(("三尊" if s > 0 else "逆三尊", e, float(hi[b]), float(min(lo[z + 1:b].min(), lo[b + 1:e].min()))))
        for name, last, ext, neck in cand:
            after = cl[last + 1:n]; thru = np.flatnonzero(after < neck - EPS)
            if not len(thru) or (after > ext + read.TOUCH + EPS).any(): continue
            px = s * neck; item = (abs(px - now), -last, px, name, str(d.end[tf][last + 1 + int(thru[0])])[:16])
            if best is None or item < best: best = item
    return None if best is None else best[2:]


def gap(iv):
    return 100 * max(0.0, max(a for a, _ in iv) - min(b for _, b in iv))


def count(axes, now, a15, a1):
    """axes=[(○か, (下,上))] A,B,C の順。-> {案: (K30の数, K29の○×, 数えた根拠)}"""
    on = [(n, iv) for n, (ok, iv) in zip("ABC", axes) if ok]
    out = {}
    for plan, lim in (("m15", a15), ("h1", a1)):
        got = [n for n, (x, y) in on if 100 * max(x - now, now - y, 0.0) <= lim + EPS]
        out[plan] = (len(got), yn(len(got) == 3), "".join(got))
    best = ""
    for k in (3, 2, 1):
        q = [c for c in itertools.combinations(on, k) if k == 1 or gap([iv for _, iv in c]) <= a1 + EPS]
        if q:
            best = "".join(n for n, _ in min(q, key=lambda c: sum(100 * max(x - now, now - y, 0.0) for _, (x, y) in c))); break
    out["w"] = (len(best), yn(len(best) == 3), best)
    return out


# K36 の答え
def row(d, r, w, a):
    """r=step_au の行、w=step_af の行(前の答えと文)、a=step_ag の k29_pxB がある行は r に入っている。"""
    T = np.datetime64(r.time_utc, "ns"); sg = 1 if r.side == "買い" else -1; now = now_px(d, T); a15, a1 = atr(d, "M15", T), atr(d, "H1", T)
    o = dict(id=r.id, src=r.src, time_utc=r.time_utc, side=r.side, tf=r.tf, now=f"{now:.3f}", atr15_pips=f"{a15:.1f}", atr1h_pips=f"{a1:.1f}")
    o.update(K29_old=w.K29, K30_old=w.K30, K31_old=w.K31, K33_old=w.K33, K36_old=w.K36, k29_h_old=r.k29_h)
    m = re.search(r"根拠の○は(\d)個", w.K30_why); o["K30_old_n"] = m[1] if m else ""
    x4 = a_axis(d, T, sg, "H4"); x1 = a_axis(d, T, sg, "H1")
    assert x4["h"] == r.k31_h, ("k31_h と合わない", r.id, x4, r.k31_h, r.K31)
    o.update(K31=r.k31_h, K31_why_no=x4["why"], K33=w.K33, B=r.k29_pattern, K36=r.k36_v8)
    ivA = (x4["lo"], x4["hi"]) if x4["lo"] is not None else None
    ivB = None if r.k29_pxB == "" else (float(r.k29_pxB),) * 2
    ivC = None if r.k36v7_lo == "" else (float(r.k36v7_lo), float(r.k36v7_hi))
    for n, iv in (("A", ivA), ("B", ivB), ("C", ivC)):
        o[f"{n}_lo"] = "" if iv is None else f"{iv[0]:.3f}"; o[f"{n}_hi"] = "" if iv is None else f"{iv[1]:.3f}"
        o[f"{n}_pips"] = "" if iv is None else f"{100 * max(iv[0] - now, now - iv[1], 0.0):.1f}"
    o.update(A_from_t=x4["f_t"], A_from_px=x4["f_px"], A_to_t=x4["t_t"], A_to_px=x4["t_px"])
    nk = re.search(r"首([\d.]+)", w.K33_why.split(" / 型の抜け")[0]); o["K33_neck_px"] = nk[1] if nk else ""
    o["K33_why"] = w.K33_why; o["C_tf"] = r.k36v7_tf; o["C_brk_t"] = r.k36v7_brk_t
    ivA1 = (x1["lo"], x1["hi"]) if x1["lo"] is not None else None
    o.update(h1_K31_base=x1["base"], h1_h=x1["h"], h1_why_no=x1["why"], h1_lo="" if ivA1 is None else f"{ivA1[0]:.3f}", h1_hi="" if ivA1 is None else f"{ivA1[1]:.3f}",
             h1_pips=x1["dist"], h1_from_t=x1["f_t"], h1_from_px=x1["f_px"], h1_to_t=x1["t_t"], h1_to_px=x1["t_px"])
    b_ok = r.k29_pattern == "○"; c_ok = r.k36_v8.startswith("○")
    assert (not b_ok or ivB) and (not c_ok or ivC), (r.id, r.k29_pattern, r.k29_pxB, r.k36_v8)
    for pre, aok, aiv, bok in (("h4", r.k31_h == "○", ivA, b_ok), ("h1", x1["h"] == "○", ivA1, b_ok), ("h4_neckonly", r.k31_h == "○", ivA, w.K33 == "○")):
        res = count([(aok, aiv), (bok, ivB), (c_ok, ivC)], now, a15, a1)
        for p in PLANS:
            n, k29, who = res[p]; o[f"K30_{pre}_{p}"] = n; o[f"K29_{pre}_{p}"] = k29; o[f"who_{pre}_{p}"] = who
    for tf in ("M5", "M15"):
        q = past_neck(d, T, sg, tf); k = tf.lower()
        o[f"past_{k}_px"] = "" if q is None else f"{q[0]:.3f}"; o[f"past_{k}_name"] = "" if q is None else q[1]; o[f"past_{k}_brk_t"] = "" if q is None else q[2]
        o[f"past_{k}_near"] = yn(q is not None and 100 * abs(q[0] - now) <= a1 + EPS)
    return o


def cut(d, T):
    """先の足を見ていない事の確かめ用: T までの足だけの写し。"""
    arr = {t: tuple(v[:d.n_at(t, T)] for v in d.arr[t]) for t in d.arr}; end = {t: d.end[t][:d.n_at(t, T)] for t in d.arr}
    a = {t: d.X["atr"][t][:len(arr[t][0]) - d.off.get(t, 0)] for t in d.X["atr"]}
    x = read.D(arr, end, a); x.off = d.off; return x


def sources():
    R, W = [], {}
    for name, label in (("halfyear", "半年分"), ("2y_extra", "追加2年分")):
        q = G.read_tab(TAB / f"step_au_{name}.csv.gz"); q = q[q.time_utc < END].assign(src=label); R.append(q)
        w = G.read_tab(TAB / f"step_af_{name}.csv.gz").set_index("id"); W[label] = w
    return pd.concat(R, ignore_index=True), W


HEAD = ("# 実験。観測専用 / READY通知不可 / 売買未使用。手順BD(D50): 3つの根拠を並べた記録の表。止める条件は無い。行は減らしていない。勝ち負けは計算していない。数字と決め方は全部 AI の仮の決め方。\n"
        "# *_old=前の答え(step_af の K29〜K36、step_au の k29_h)。K31=k31_h(4時間足の波)。K33=今の首の型の答え。B=今のK29の根拠B(K33○ または M162の型の抜け)。K36=k36_v8(○ と ○(離れた) は別の値)。\n"
        "# A/B/C_lo・hi・pips=根拠の値段と今の値段(時刻の5分足の終値)からの pips(帯の中は0)。h1_*=1時間足の流れの始点→端の波に k31_h と同じ決まりを当てた物(本数とATRは1時間足)。\n"
        "# K30_<A>_<案>=数えた根拠 0〜3、K29_<A>_<案>=3つそろう○×、who_*=数えた根拠。<A>= h4 / h1(Aを1時間足の波に) / h4_neckonly(Bを首の型だけに)。\n"
        "# <案>= m15: ○の根拠のうち今の値段から15分足ATR1つ以内だけ数える / h1: 1時間足ATR1つ以内 / w: ○の根拠どうしの値段の幅が1時間足ATR1つ以内の一番大きい組(1つだけなら1。今の値段からの近さは見ない)。\n"
        "# past_m5/m15_*=記録だけ: 一番新しい山2つより前の組も含めて、首を抜けて壊れていない二つの山(底)・三尊で首が今の値段に一番近い物。near=首が1時間足ATR1つ以内。答えには使っていない。\n")


if __name__ == "__main__":
    m1, c = S.load(CACHE); assert str(m1.t.max()) < END; d = read.prep(c)
    R, W = sources(); assert R.time_utc.max() < END and R.time_utc.min() >= "2022-02-11"
    rows = list(R.itertuples()); start = time.time()
    if len(sys.argv) > 1:
        for r in rows[::len(rows) // int(sys.argv[1])]: row(d, r, W[r.src].loc[r.id], None)
        print(time.time() - start, "秒"); sys.exit()
    out = [row(d, r, W[r.src].loc[r.id], None) for r in rows]
    X = pd.DataFrame(out); assert len(X) == len(R) == 9585
    (TAB / "step_bd_table.csv.gz").write_bytes(gzip.compress((HEAD + X.to_csv(index=False)).encode(), mtime=0))
    pick = np.random.default_rng(7).choice(len(rows), 30, replace=False)
    for i in pick:
        r = rows[i]; T = np.datetime64(r.time_utc, "ns")
        assert row(cut(d, T), r, W[r.src].loc[r.id], None) == out[i], ("先の足を使っている", r.id)
    print("rows", len(X), "cut 30 一致", round(time.time() - start), "秒")
