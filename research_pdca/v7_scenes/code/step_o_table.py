"""実験。観測専用 / READY通知不可 / 売買未使用。手順O: 抜けを固まりで数える列・K31 の波の長さの列・それで K29 を見直す列(元の列はそのまま。止める条件ではない)。
python -B step_o_table.py DIR 何本目 本数 秒   (控え DIR/o_parts。途中で止まっても続きから) / python -B step_o_table.py DIR join"""
import importlib.util
import pickle
import re
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


MT = _load("v7stepmt", HERE / "code/step_m_table.py")
L = MT.L
B, S, read, np, pd, I, END = L.B, L.S, L.read, L.np, L.pd, L.I, L.END
GAP = 16
VARS = ("o", "s2", "s1")                                   # o=今の決まり(表の K36 と合う事の確かめ用)
HEAD = ("# 実験。観測専用 / READY通知不可 / 売買未使用。手順O の列(記録だけ。元の列は変えない。勝ち負けは計算していない)。16本・3本・6本・0.25倍は AI の仮の数字。\n"
        "# k23_c4_ep=数える足の行き来を、間が16本以内なら1回にした数。k23_c4_ep_ex=今の抜け(入る向きの一番新しい強い5分足の抜け)の足の前後16本の行き来を外して数えた固まり。\n"
        "# k23_v_ep=条件4だけ ep_ex<3。k23_v_ep_c2ge3 / c2ge2=条件2も止めの固まりが3以上 / 2以上。\n"
        "# k36_v_ep_s2 / s1=K36 の行き来を ep_ex<3、抜ける前の止めを固まりで2回以上 / 1回以上。距離(4時間足ATR以内)ほかは元のまま。\n"
        "# k31_wave_bars=波の始まりから端の4時間足の本数。k31_now_w3 / w6=k31_now○で波が3本以上 / 6本以上。past_band=今の値段が帯を戻りの向きに通り過ぎた側。\n"
        "# k29_v_*=k31_now_w3・K33・k36_v_ep が○で、3つとも今の値段から4時間足ATRの0.25倍以内。k29_n_*=その3つのうち、○で近い物の数。\n")


def strong(d, n5, lv, up, a0):
    """read.levels の「強く抜けた」と同じ式で、一番新しい足(5分足の番号)。無ければ None。"""
    if a0 >= n5 - 1: return None
    o5, _h, _l, c5 = d.arr["M5"]; a5 = d.X["atr"]["M5"]
    cl = up * c5[a0:n5 - 1]; thr = up * lv + read.BREAK_ATR * a5[a0:n5 - 1]
    hit = np.flatnonzero((cl >= thr) & (cl > up * o5[a0:n5 - 1]) & (up * c5[a0 + 1:n5] > cl) & (up * c5[a0 - 1:n5 - 2] < thr))
    for z in hit[::-1]:
        z = a0 + int(z)
        if ((up * (c5[z:z + 2] - o5[z:z + 2])) >= read.STRONG * a5[z:z + 2] - read.EPS).any(): return z
    return None


def groups(idx):
    """番号の並び -> 固まりの番号(1から)。間が GAP 本以内は同じ固まり。"""
    out = []
    for k, i in enumerate(idx): out.append(1 if k == 0 else out[-1] + (i - idx[k - 1] > GAP))
    return out


def ngroups(idx):
    return groups(idx)[-1] if idx else 0


def tfbar(d, tf, z):
    """5分足 z を含む数える足の番号。"""
    return int(np.searchsorted(d.end[tf], d.end["M5"][z], "left"))


def flips_ex(d, tf, lv, a, n, z):
    fl = [i for i, _ in MT.flips(d, tf, lv, a, n)]; bk = None if z is None else tfbar(d, tf, z)
    return fl, [i for i in fl if bk is None or abs(i - bk) > GAP], bk


def line(d, T, tf, i, lv):
    """山谷 i の値段 lv を、read.levels と同じ順で調べる。-> 役割の線になりうる向き u と、決まりごとの役割。"""
    off = d.off.get(tf, 0); n = d.n_at(tf, T); n5 = d.n_at("M5", T); o, h, l, c = (v[off:n] for v in d.arr[tf]); atr = d.X["atr"][tf][:n - off]; m = len(c)
    a = max(0, m - read.LEVEL_LOOK[tf]); o5, _h5, _l5, c5 = d.arr["M5"]; now = float(c5[n5 - 1])
    known = d.n_at("M5", d.end[tf][off + i + read.WING[tf]]) - 1; a0 = max(known + 1, 1)
    hits = {up: strong(d, n5, lv, up, a0) for up in (1, -1)}
    u = None
    for up in (1, -1):
        if hits[up] is not None and (u is None or hits[up] > hits[u]): u = up
    if u is None: return None
    z = hits[u]; got, _ = read.v5.touch_events(o, h, l, c, atr, lv, a, m)
    mz = d.n_at(tf, d.end["M5"][z - 1]) - off; before = [k for k, s in got if k < mz and s == -u]
    fl, rest, bk = flips_ex(d, tf, lv, off + a, off + m, z)
    held = not (u * c5[z:n5] < u * lv - read.BROKE_BACK - read.EPS).any() and u * (now - lv) >= -read.BROKE_BACK - read.EPS
    breaks = len(fl); sc = ngroups(before); ep = ngroups(rest)
    ok = dict(o=held and breaks < 3 and len(before) >= 2, s2=held and ep < 3 and sc >= 2, s1=held and ep < 3 and sc >= 1)
    t3 = read.returned(o, h, l, c, atr, lv, u, mz + 1, m) if any(ok.values()) else -1
    return dict(tf=tf, px=lv, i=off + i, bar_t=str(d.end[tf][off + i])[:16], u=u, z=z, breaks=breaks, stops=len(got), before=before, before_eps=sc, ep=ngroups(fl), ep_ex=ep, flips=fl, rest=rest, bk=bk,
                touches=[off + k for k, _ in got], mz=off + mz, held=held, ok=ok, conf=t3 >= 0, a=off + a, n=off + m, dist=round(100 * abs(now - lv), 1), dist_pips=round(100 * abs(now - lv), 1), now=now)


def near_lines(d, T, near):
    out = []; n5 = d.n_at("M5", T); now = float(d.arr["M5"][3][n5 - 1])
    for tf in ("H4", "H1", "M15"):
        off = d.off.get(tf, 0); n = d.n_at(tf, T); h, l = d.arr[tf][1][off:n], d.arr[tf][2][off:n]; m = len(h); a = max(0, m - read.LEVEL_LOOK[tf]); w = read.WING[tf]
        UP, UPW = read.upper_swings(d, T, tf)
        for P, px in zip(read.pivots(d, tf), (h, l)):
            for q in sorted(P):
                i = q - off
                if not (a <= i and i + w <= m - 1) or 100 * abs(float(px[i]) - now) > near + 10: continue
                r = line(d, T, tf, i, float(px[i]))
                if r: r["f1_upper"] = int(bool((np.abs(UP - r["px"]) <= UPW + read.EPS).any())); out.append(r)
    return out, now


def k36(lines, sg, var, near):
    """read.merge と items._role・k36 と同じ順。-> (答え, 選んだ線)"""
    R = read.merge([dict(q, role=q["u"]) for q in lines if q["ok"][var]])
    ins = sorted((q for q in R if q["role"] == sg and q["dist"] <= near + I.EPS), key=lambda q: (q["dist"], q["px"]))
    full = [q for q in ins if q["conf"]]; q = (full or ins or [None])[0]
    return ("×" if q is None else "○" if q["conf"] else "まだ"), q


def add(d, r, m, bad):
    """r=45項目の表の行、m=手順M の列の行。"""
    T = np.datetime64(r.time_utc, "ns"); sg = 1 if r.side == "買い" else -1; n5 = d.n_at("M5", T); now = float(d.arr["M5"][3][n5 - 1])
    near = I.atr_h4(dict(R=dict(T=str(T)[:19]), d=d)); o = {}
    # K23
    o.update(k23_c4_ep="", k23_c4_ep_ex="", k23_v_ep=r.K23, k23_v_ep_c2ge3=r.K23, k23_v_ep_c2ge2=r.K23)
    if m.k23_tf:
        tf, px = m.k23_tf, float(m.k23_px); off = d.off.get(tf, 0); n = d.n_at(tf, T); a = off + max(0, n - off - read.LEVEL_LOOK[tf])
        z = strong(d, n5, px, sg, max(int(np.searchsorted(d.end["M5"], d.end[tf][a], "right")), 1))
        fl, rest, _bk = flips_ex(d, tf, px, a, n, z); f = [re.search(p, r.K23_why)[1] == "○" for p in (r"上の足で引ける=(.)", r"止め\d+回=(.)", r"キリ番まで[\d.]+pips=(.)")]
        c4 = ngroups(rest) < 3; sc = int(m.k23_c2_cluster)
        o.update(k23_c4_ep=ngroups(fl), k23_c4_ep_ex=ngroups(rest), k23_v_ep=I.yn(all(f) and c4), k23_v_ep_c2ge3=I.yn(f[0] and sc >= 3 and f[2] and c4), k23_v_ep_c2ge2=I.yn(f[0] and sc >= 2 and f[2] and c4))
    # K36
    lines, _ = near_lines(d, T, near); got = {v: k36(lines, sg, v, near) for v in VARS}
    if got["o"][0] != r.K36: bad.append((r.id, got["o"][0], r.K36))
    for v in ("s2", "s1"):
        a, q = got[v]
        o.update({f"k36_v_ep_{v}": a, f"k36v_px_{v}": "" if q is None else round(q["px"], 3), f"k36v_tf_{v}": "" if q is None else q["tf"], f"k36v_bar_t_{v}": "" if q is None else q["bar_t"],
                  f"k36v_dist_{v}": "" if q is None else q["dist"]})
    # K31
    w = re.search(r"4時間足の波 [\d.]+\(([^)]+)\)(?:\([^)]*\))?→[\d.]+\(([^)]+)\)", r.K31_why.split(" / 参考")[0])
    bars = "" if not w else L.ix(d, "H4", w[2]) - L.ix(d, "H4", w[1])
    o.update(k31_wave_bars=bars, k31_now_w3=I.yn(m.k31_now == "○" and bars != "" and bars >= 3), k31_now_w6=I.yn(m.k31_now == "○" and bars != "" and bars >= 6), past_band="", past_band_pips="")
    if m.band_lo:
        past = (float(m.band_lo) - now) if sg > 0 else (now - float(m.band_hi))
        o.update(past_band="yes" if past > 1e-9 else "no", past_band_pips=round(100 * max(past, 0.0), 1))
    # K29
    lim = .25 * near + 1e-9
    a_ok = o["k31_now_w3"] == "○" and float(m.k31_dist_pips) <= lim
    b_ok = r.K33 == "○" and float(m.neck_dist_pips) <= lim
    for v in ("s2", "s1"):
        c_ok = o[f"k36_v_ep_{v}"] == "○" and o[f"k36v_dist_{v}"] <= lim
        o[f"k29_n_{v}"] = int(a_ok) + int(b_ok) + int(c_ok); o[f"k29_v_{v}"] = I.yn(a_ok and b_ok and c_ok)
    return o


def sets():
    V = HERE.parent / "v7_items/tables"
    one = B.read_csv(V / "items_131.csv").merge(B.read_csv(V / "items2_131.csv").drop(columns=["time_utc", "tf", "side"]), on="id")
    out = []
    for name, T in (("131", one[one.time_utc < END]), ("2y_extra", L.table("2y_extra")), ("halfyear", L.table("halfyear"))):
        p = HERE / f"tables/step_m_items_{name}.csv" ; p = p if name == "131" else Path(str(p) + ".gz")
        out.append((name, T.reset_index(drop=True), B.read_csv(p)))
    return out


if __name__ == "__main__":
    folder = Path(sys.argv[1]); parts = folder / "o_parts"; parts.mkdir(exist_ok=True)
    if sys.argv[2] != "join":
        k, n, budget = int(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4]); start = time.time()
        p = parts / f"p{k}.pkl"; K = pickle.loads(p.read_bytes()) if p.exists() else {}
        todo = [(name, i) for name, T, _ in sets() for i in range(len(T))][k::n]
        if all(t in K for t in todo): print("part", k, "終わり済み"); raise SystemExit
        m1, c = S.load(folder); assert str(m1.t.max()) < END; d = read.prep(c); S_ = {name: (T, M) for name, T, M in sets()}
        rowsT = {name: list(T.itertuples()) for name, (T, M) in S_.items()}; rowsM = {name: list(M.itertuples()) for name, (T, M) in S_.items()}
        for name, i in todo:
            if (name, i) in K: continue
            if time.time() - start > budget: break
            r, m = rowsT[name][i], rowsM[name][i]; assert r.id == m.id
            bad = []; o = add(d, r, m, bad); K[(name, i)] = (o, bad)
        p.write_bytes(pickle.dumps(K)); print("part", k, sum(t in K for t in todo), "/", len(todo), flush=True)
    else:
        K = {}
        for p in parts.glob("p*.pkl"): K.update(pickle.loads(p.read_bytes()))
        import gzip
        for name, T, M in sets():
            bad = sum((K[(name, i)][1] for i in range(len(T))), [])
            R = pd.DataFrame([dict(id=r.id, time_utc=r.time_utc, side=r.side, K23=r.K23, K29=r.K29, K31=r.K31, K33=r.K33, K36=r.K36, k31_now=m.k31_now, **K[(name, i)][0]) for i, (r, m) in enumerate(zip(T.itertuples(), M.itertuples()))])
            text = HEAD + R.to_csv(index=False)
            if name == "131": (HERE / "tables/step_o_131.csv").write_text(text)
            else: (HERE / f"tables/step_o_{name}.csv.gz").write_bytes(gzip.compress(text.encode(), mtime=0))
            print(f"== {name} 行 {len(R)}  K36 を今の決まりで追い直して表と違う行 {len(bad)} {bad[:3]}")
            for c_ in ["K23", "k23_v_ep", "k23_v_ep_c2ge3", "k23_v_ep_c2ge2", "K36", "k36_v_ep_s2", "k36_v_ep_s1", "K31", "k31_now", "k31_now_w3", "k31_now_w6", "K29", "k29_v_s2", "k29_v_s1", "past_band"]:
                print(" ", c_, R[c_].value_counts().to_dict())
            for c_ in ["k23_c4_ep", "k23_c4_ep_ex"]:
                v = pd.to_numeric(R[c_], errors="coerce").dropna(); print(" ", c_, "中央", v.median(), "3未満", int((v < 3).sum()), "/", len(v))
            v = pd.to_numeric(R.k31_wave_bars, errors="coerce").dropna(); print("  wave_bars 3未満", int((v < 3).sum()), "6未満", int((v < 6).sum()), "/", len(v))
            print("  2つだけ s2", int((R.k29_n_s2 == 2).sum()), "s1", int((R.k29_n_s1 == 2).sum()), "| K36 ○でない→○ s2", int(((R.K36 != "○") & (R.k36_v_ep_s2 == "○")).sum()), "○→○でない s2", int(((R.K36 == "○") & (R.k36_v_ep_s2 != "○")).sum()))
