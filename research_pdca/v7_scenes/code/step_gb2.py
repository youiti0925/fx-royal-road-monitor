"""手順GB2: 同じ言葉の決まりを1つにする(TWO_RULES_DECISIONS_BY_DESIGNER.csv の担当BD 1〜5)。出す表 tables/step_gb2_cols.csv.gz(ほかの表は書き替えない)。勝ち負けは読まない。
1 4時間足の戻りの帯は K31 の部品1つ(始点の取り直し・失効・足1本より短い波は使わない)。2 日足も同じ決まり(近さ=日足ATRの半分、触れ=15分足144本以内。AIの仮)。
3 失効は終値で78.6%超えだけ(ひげの × をやめる)。4 K40 は入る直前の戻り(K24 と同じ範囲)の反転の足。5 4時間足の線=600本の中のまだ越えられていない山谷+役割が変わった線(K36)。
python -B code/step_gb2.py k36 秒 | bars 秒 | row 秒 | out | check 秒 | pics"""
import gzip
import re
import importlib.util
import pickle
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
T0 = time.time()
HERE = Path(__file__).resolve().parents[1]; TAB, ROOT = HERE / "tables", HERE.parents[1]
W = Path("/tmp/claude-0/s/297670254253/scratchpad/gb2")


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


G = _load("gb2g", "step_gb_k31.py"); BD, read, np, pd, rd, B2 = G.BD, G.read, G.np, G.pd, G.rd, G.B2
OK, NG, NA, WAIT = "○", "×", "対象外", "まだ"
EPS = 1e-6
B4, BDAY, L4, LD = "4時間足の戻りの帯", "日足の戻りの帯", "4時間足の線", "日足の線"
UNIT = dict(H4=48, D=288); FRESH = dict(H4=24, D=144); JA = dict(H4="4時間足", D="日足")


def load_pkl(n):
    p = W / n; return p, (pickle.loads(p.read_bytes()) if p.exists() else {})


PAT_TAB = "step_fs11_cols.csv.gz"          # 型(K33)と型の線までの距離を読む表(新しい答え)
PAT_NOW = "step_fs9_cols.csv.gz"           # 今のつなぎが型に使っている表(「前」の列はこちらで作る)
USED = [("step_dw7_main", ["形", "向き", "組_合わせ", "入る時刻_utc", "入る値段"]), ("step_gb_k31", ["K31_main", "軸_戻り距離pips"]),
        ("step_gb_dep", ["K09_main", "K09_main_届いた物", "K40_side2", "K40_side2_足の時刻", "軸_戻り距離pips"]), ("step_fw_k36why", ["K36_turn"]),
        ("step_fr6_cols", ["戻りの始まり"]), ("step_fs11_cols", ["K33_main", "軸_型の近さ", "軸_型の値段"]), ("step_fs9_cols", ["K33_main", "軸_型の近さ"]),
        ("step_ea_axes", ["atr_h1_pips", "flip_dist_pips"]), ("step_gb2_cols_v1", ["K09_新"]), ("step_gb2_cols_v4", ["K36_新", "K09_新", "K40_新", "K30_新", "K29_新"])]          # 読んだ表と列(印は使った列だけの中身)


def verify():
    M = _load("gb2marks", "step_marks.py"); bad = M.check(TAB / "step_gb2_cols.csv.gz", TAB)
    assert bad == [], f"元の表の使った列が替わっている。out を流し直す: {bad}"
    print("使った列の印は全部同じ", len(USED), "表")


def main_rows():
    return rd("step_dw7_main.csv.gz").to_dict("records")


def TS(r): return np.datetime64(r["入る時刻_utc"][:16], "ns")


def SG(r): return 1 if r["向き"] == "買い" else -1


def save(p, got):
    W.mkdir(parents=True, exist_ok=True); p.write_bytes(pickle.dumps(got))


# ---------------- 帯の部品(K31 と同じ決まり。tf = H4 か D) ----------------
def wave_of(d, tf, T):  # K31 K32
    """read.wave_big。端より 3pips を越えて先の値段が始点と端の間にあれば、最後に越えた足の後ろの一番反対の端を始点にする。"""
    w = G.ORIG(d, tf, T)
    if w["dir"] == 0 or not w.get("ok"): return w, False
    st, Fp = w["dir"], w["end_px"]; t, hi, lo, k = B2.span(d, T, w); far, near = (hi, lo) if st > 0 else (lo, hi)
    past = np.flatnonzero(st * (far[:k] - Fp) > read.Z + 1e-9)
    if not len(past): return w, False
    i = past[-1] + 1; seg = near[i:]; j = i + int(np.argmin(st * seg)); start = float(near[j]); size = st * (Fp - start)
    if size <= 0: return dict(dir=st, ok=0), True
    pb = B2.pull_back(d, T, w); band = sorted([Fp - st * .5 * size, Fp - st * .618 * size])
    return dict(w, start_px=start, start_t=str(t[j])[:16], depth=round(float(st * (Fp - pb) / size), 3), band_lo_px=band[0], band_hi_px=band[1]), True


def band(d, tf, T, sg, px, wick=False):  # K31 K32
    """-> dict(use=帯を根拠の帯として使えるか, ans=今の値段が帯の中か触れて返して近い(○/×/対象外), why, lo, hi)。step_bd_table.a_axis と同じ式。"""
    if "D" not in d.X["atr"]:                       # 日足の ATR は読みの部品に無いので、4時間足と同じ式(足の型の部品の atr)で作る
        x = pd.DataFrame(dict(zip("ohlc", d.arr["D"]), t=d.end["D"])); d.X["atr"]["D"] = np.asarray(BD.I.CANDLE.atr(x), float)
    w, took = wave_of(d, tf, T); o = dict(use=False, ans=NA, why=f"戻りを測る{JA[tf]}の波が入る向きに無い(波が読めない)", lo=None, hi=None, took=took)
    if w["dir"] == 0 or not w.get("ok"): return o
    if w["dir"] != sg: o["why"] = f"戻りを測る{JA[tf]}の波が入る向きに無い(波の向きが逆)"; return o
    lo, hi = round(w["band_lo_px"], 3), round(w["band_hi_px"], 3); p0, p1 = round(w["start_px"], 3), round(w["end_px"], 3)
    t0, t1 = np.datetime64(w["start_t"], "ns"), np.datetime64(w["end_t"], "ns")
    o.update(lo=float(w["band_lo_px"]), hi=float(w["band_hi_px"]), ans=NG)
    n5 = d.n_at("M5", T); _, h5, l5, c5 = (v[:n5] for v in d.arr["M5"]); e5 = d.end["M5"][:n5]
    n4 = d.n_at("H4", T); old = np.flatnonzero(d.end["H4"][:n4] <= e5[0])
    E = np.concatenate([d.end["H4"][:n4][old], e5]); H = np.concatenate([d.arr["H4"][1][:n4][old], h5]); Lw = np.concatenate([d.arr["H4"][2][:n4][old], l5])
    Cl = np.concatenate([d.arr["H4"][3][:n4][old], c5])
    wt = np.concatenate([np.full(len(old), 48 / UNIT[tf]), np.full(n5, 1 / UNIT[tf])])
    i = int(np.searchsorted(E, t0, "left")); j = int(np.searchsorted(E, t1, "right")); bars = float(wt[i + 1:j].sum()); short = not bars >= 1 - 1e-6
    if BD.I.void_at(dict(d=d, R=dict(T=str(T)[:19])), w, tf) is not None: o["why"] = "失効(終値で78.6%より深く戻した)"; return o
    o["use"] = not short
    if w["depth"] < .5 - 1e-6: o["why"] = "帯(50%)に届いていない"; return o
    st = 1 if p1 > p0 else -1; size = st * (p1 - p0)
    over = max(0.0, float(H[i:j].max()) - max(p0, p1), min(p0, p1) - float(Lw[i:j].min())) * 100
    after = (Lw if st > 0 else H)[j:]; pb = float(Cl[j - 1])
    if len(after): pb = float(min(pb, after.min()) if st > 0 else max(pb, after.max()))
    depth = st * (p1 - pb) / size
    _o, h, l, c, e = BD.G.bars(d, "M15", T); k = np.flatnonzero((l <= hi + 1e-9) & (h >= lo - 1e-9) & (e > t1))
    touched = len(k) > 0; fresh = touched and len(c) - 1 - int(k[-1]) <= FRESH[tf]
    inside = lo - 1e-9 <= px <= hi + 1e-9; turned = touched and (px > hi if st > 0 else px < lo)
    dist = round(100 * max(lo - px, px - hi, 0.0), 1); tfatr = round(BD.atr(d, tf, T), 1)
    bad = [x for x, ok in (("波の途中に始点・終点を越える所がある", over <= 1e-7), (f"波が{JA[tf]}1本より短い", not short), ("ひげで78.6%以上戻した", not (wick and depth >= .786 - 1e-9)),
                           (f"帯まで{JA[tf]}ATRの半分より遠い", float(f"{dist / tfatr:.2f}") <= .5 + 1e-9), (f"帯に触れたのが15分足{FRESH[tf]}本より前", fresh), ("帯の向こう側に抜けたまま", inside or turned)) if not ok]
    o.update(ans=NG if bad else OK, why=" / ".join(bad) if bad else "今の値段が帯の中か、帯に触れて返した", dist=dist)
    return o


# ---------------- K36(役割が変わった線)を 600 本で ----------------
def k36_wrap(N):
    """K36 の帯を作る所の 4 時間足の見る本数を 60 → 600 にする。-> 替えた呼び出しの数を入れる箱"""
    K = N.K; calls = [0]
    mods = {id(x): x for x in (N.N.Q.A, K.AS.Q.A, K.AU.Q.A, K.AU.A.P.Q.A)}
    for x in mods.values():
        def wrap(orig):
            def z(d_, T_, tf, look, *a, **k):
                if tf == "H4" and look == 60: look = 600; calls[0] += 1
                return orig(d_, T_, tf, look, *a, **k)
            return z
        x.zones = wrap(x.zones)
    return calls


def restart(d, T, sg, lo, hi, breaks_at, bi):
    """決め50: 使う抜け(bi)より前の同じ向きの抜けの後に手前側で閉じた1時間足があれば、止まりはその足の次から数え直す。-> 数え始めの1時間足の番号(無ければ 0)。"""
    c = d.arr["H1"][3][:d.n_at("H1", T)]
    near = np.flatnonzero((c < lo - .03 - EPS) if sg > 0 else (c > hi + .03 + EPS))
    back = [int(near[k]) for b in breaks_at if b < bi for k in [int(np.searchsorted(near, b, "left"))] if k < len(near) and near[k] < bi]
    return max(back) + 1 if back else 0


class K36All:  # K36
    """決め47: 候補の帯(1時間足 240 本・4時間足 600 本、入る値段から4時間足の値幅以内で入る向きの側)を 1 本ずつ別に判定する。帯ごとの決まりは今までと同じ(turned)。"""
    def __init__(self, N):
        self.N = N; self.K = N.K; self.orig = self.K.AU.read_all; self.c = {}
        dv = N.N; old_answer, old_visits = dv.OLD_ANSWER, dv.visits
        def answer(d_, T_, tf, *a):
            self.tf = tf; return old_answer(d_, T_, tf, *a)
        def visits(d_, T_, sg_, lo, hi, i0, bi):                    # 決め50
            if bi is not None:
                tf = self.tf
                first = next((q for a_, b_, q in self.K.AS.Q.A.zones(d_, T_, tf, 60 if tf == "H4" else self.K.read.LEVEL_LOOK["H1"])[0] if a_ == lo and b_ == hi), None)
                if first is not None: i0 = max(i0, restart(d_, T_, sg_, lo, hi, [x[1] for x in self.K.breaks(d_, T_, tf, lo, hi, first, sg_)], bi))
            return old_visits(d_, T_, sg_, lo, hi, i0, bi)
        dv.OLD_ANSWER, dv.visits = answer, visits
        def ra(d_, T_, sg_):
            if "res" not in self.c: self.c["res"] = self.orig(d_, T_, sg_)
            res = self.c["res"]; now = float(d_.arr["M5"][3][d_.n_at("M5", T_) - 1]); C = self.K.AU.A.candidates(res[1], now, sg_); self.c["n"] = len(C)
            if not C: return res
            b_ = C[self.c["i"]]; self.tf = b_["tf"]; new = dict(res[0], k36_v8=self.K.AU.split(b_["v6"]["ans"], b_, now))
            return (new, res[1], b_) + tuple(res[3:])
        self.K.AU.read_all = ra

    def one(self, d, ts, side, px):
        T = np.datetime64(ts, "ns"); sg = 1 if side == "買い" else -1; self.c.clear(); self.c["i"] = 0; got = []; e = d.end["H1"]; jst = lambda t: str(t)[:16].replace("T", " ")
        while True:
            o, V = self.N.N.turned(d, T, sg); rp = o["rp"]
            if rp is None: break
            g = o["again"]; v = rp["v6"]; word = self.K.table_word(o["kept"]); stops = g["stops"] if g else [x["at"] for x in V if x["ok"]]
            brk = g["t"] if g else v["brk_t"]; kr = g["kr"] if g else v["kr"]
            first = next(q for a_, b_, q in self.K.AS.Q.A.zones(d, T, rp["tf"], 60 if rp["tf"] == "H4" else self.K.read.LEVEL_LOOK["H1"])[0] if a_ == rp["lo"] and b_ == rp["hi"])     # 帯の一番早い山谷の足(rp["a"] は見る範囲の始まり)
            band_ = f"{rp['tf']}の帯 {rp['lo']:.3f}〜{rp['hi']:.3f}"; r = dict(tf=rp["tf"], lo=float(rp["lo"]), hi=float(rp["hi"]), word=word, bounce="", n_stop=len(stops),
                     first=str(d.end[rp["tf"]][first])[:16], stop_t=[str(e[j])[:16] for j in stops], brk_t="" if brk is None else str(brk)[:16], ret_t="" if kr is None else str(e[kr])[:16])
            if word == OK:
                assert brk is not None and kr is not None and len(stops) >= 2, (ts, brk, kr, stops)
                r["why"] = (f"{band_}(最初の山谷の足 {jst(d.end[rp['tf']][first])}): " + "・".join(jst(e[j]) for j in stops) + f" に {len(stops)} 回止まり、{jst(brk)} に抜け" + ("(一度抜け返された後のやり直し)" if g else "") + f"、{jst(e[kr])} の1時間足で反対側から支えた(UTC の足の終わり)")
                bi = int(np.searchsorted(e, np.datetime64(brk, "ns"), "left")); c = d.arr["H1"][3][sorted(stops)[1] + 1:bi]
                side_ = [1 if sg * (x - (r["hi"] if sg > 0 else r["lo"])) > EPS else -1 if sg * (x - (r["lo"] if sg > 0 else r["hi"])) < -EPS else 0 for x in c]
                side_ = [x for x in side_ if x]; r["bounce"] = sum(1 for j in range(1, len(side_)) if side_[j - 1] == 1 and side_[j] == -1)
                r["rank"] = 5
            else:
                far = o["kept"] == "○(離れた)"
                verdict = "抜け返された" if o["reason"] == "抜け返された" else "帯が入る値段から遠い(1時間足の値幅より先)" if far else "" if word == WAIT else {"×": "順がそろわない", "割れた": "支えた後に割れた", "もみ合い": "もみ合い", "広い": "帯が広すぎる(4時間足の値幅より太い)"}.get(v["ans"], v["ans"])
                r["why"] = f"{band_}: 止まり {len(stops)} 回、" + (f"{jst(brk)} に抜け" if brk is not None else "抜けは無い") + ("、反対側から支えた足はまだ無い" if word == WAIT else f" → {verdict}")
                r["rank"] = 4 if word == WAIT else 3 if brk is not None and len(stops) >= 2 else 2 if len(stops) >= 2 else 1 if brk is not None else 0
            got.append(r)
            self.c["i"] += 1
            if self.c["i"] >= self.c["n"]: break
        key = lambda r: (-r["rank"], max(r["lo"] - px, px - r["hi"], 0.0), r["hi"] - r["lo"], r["lo"])
        oks = sorted((r for r in got if r["word"] == OK), key=key)
        if not got: return dict(K36_turn=NG, reason="", why="入る値段の近くに候補の帯が無い", band_tf="", band_lo="", band_hi="", ok=[], n_band=0, bounce="", n_stop="")
        top = sorted(got, key=key)[0]
        return dict(K36_turn=top["word"], reason="", why=top["why"], band_tf=top["tf"], band_lo=round(top["lo"], 3), band_hi=round(top["hi"], 3),
                    ok=[(r["tf"], round(r["lo"], 3), round(r["hi"], 3)) for r in oks], n_band=len(got), bounce=top["bounce"], n_stop=top["n_stop"], draw={q: top[q] for q in ("first", "stop_t", "brk_t", "ret_t")})


def k36(budget):
    N = _load("gb2ea", "step_ea_k36.py"); m1, _c, d = N.M.A3.A.load(); assert str(m1.t.max()) < "2024-02-01"
    calls = k36_wrap(N); A = K36All(N); p, got = load_pkl("k36b.pkl")
    for r in main_rows():
        if r["id"] in got: continue
        if time.time() - T0 > budget: break
        got[r["id"]] = A.one(d, r["入る時刻_utc"][:16], r["向き"], float(r["入る値段"]))
        if len(got) % 100 == 0: save(p, got)
    save(p, got); print("k36", len(got), "600本に替えた呼び出し", calls[0], f"{time.time() - T0:.0f}秒")


# ---------------- 絵と文に要る列(答えは変えない) ----------------
def jt(t): return str(np.datetime64(t, "m"))


def win_maker(d):
    """K09 の届きを見る 5 分足の範囲(row と同じ作り方)。-> 関数(行) -> (始まりの番号, 終わりの番号)"""
    D5 = _load("gb2wd5", "step_dn5_k40.py"); D5.more()
    B = {tf: dict(zip(("o", "h", "l", "c"), d.arr[tf]), end=d.end[tf], atr=np.zeros(len(d.end[tf]))) for tf in ("M5", "M15", "H1", "H4", "D")}
    P = {tf: D5.BY.C.pivots(B[tf], D5.BY.C.WING[tf]) for tf in ("H4", "D")}
    def one(r):
        T, sg = TS(r), SG(r); f = D5.facts(d, T, sg, NG, None); q = read.pull(d, T, sg); ex, xt, _b, _o = D5.CK.base_point(d, T, sg, q)
        i = r["id"]; FT = {i: dict(sg=sg, extreme=None if ex is None else float(ex), extreme_t=None if xt is None else str(xt), close=f["close"], atr4=f["atr4"], h4_lines=f["h4_lines"], d_lines=f["d_lines"], dwave=None)}
        _b_, a_, n_ = D5.BY.context(B, P, FT, dict(id=i, time_utc=r["入る時刻_utc"][:16], side=r["向き"], K31=NG))["winx"]
        return int(a_), int(n_)
    return one


def reach_at(d, r, win, lo, hi):
    """線・役割の帯に届いた値段と時刻: 範囲の中で最初に帯に重なった 5 分足の先(買いは安値・売りは高値)。重ならず近さで届いた時は、範囲の一番先の足。"""
    a, n = win; sg = SG(r); h, l = d.arr["M5"][1][a:n], d.arr["M5"][2][a:n]
    k = np.flatnonzero((l <= hi + EPS) & (h >= lo - EPS)); j = int(k[0]) if len(k) else int(np.argmin(l) if sg > 0 else np.argmax(h))
    return float((l if sg > 0 else h)[j]), jt(d.end["M5"][a + j])


def band_at(d, r, tf, lo, hi):
    """戻りの帯に届いた値段と時刻: 波の終わりより後で、帯に触れた一番新しい 15 分足の先。無ければ入る値段と時刻(帯の中で入る)。"""
    T, sg = TS(r), SG(r); w, _t = wave_of(d, tf, T); _o, h, l, _c, e = BD.G.bars(d, "M15", T)
    k = np.flatnonzero((l <= hi + 1e-9) & (h >= lo - 1e-9) & (e > np.datetime64(w["end_t"], "ns")))
    if not len(k): return float(r["入る値段"]), jt(T)
    return float((l if sg > 0 else h)[k[-1]]), jt(e[k[-1]])


def k09_details(d, r, win, items):
    """items = [(種類, 足, 下, 上)] -> 同じ順の列"""
    got = [(band_at(d, r, tf, lo, hi) if "戻りの帯" in kind else reach_at(d, r, win, lo, hi)) for kind, tf, lo, hi in items]
    j = lambda x: "、".join(x)
    return {"K09_届いた物_種類": j([x[0] for x in items]), "K09_届いた物_足": j([x[1] for x in items]), "K09_届いた物_下端": j([f"{x[2]:.3f}" for x in items]),
            "K09_届いた物_上端": j([f"{x[3]:.3f}" for x in items]), "K09_届いた物_値段": j([f"{p:.3f}" for p, _ in got]), "K09_届いた物_時刻": j([t for _, t in got])}


def wave_cols(d, r, ans):
    w, _t = wave_of(d, "H4", TS(r)); ok = ans != NA and w["dir"] == SG(r) and bool(w.get("ok"))
    return {"K31_波の始まりの値段": f"{w['start_px']:.3f}" if ok else "", "K31_波の始まりの時刻": jt(np.datetime64(w["start_t"])) if ok else "",
            "K31_波の終わりの値段": f"{w['end_px']:.3f}" if ok else "", "K31_波の終わりの時刻": jt(np.datetime64(w["end_t"])) if ok else "",
            "K31_帯の下端": f"{min(w['band_lo_px'], w['band_hi_px']):.3f}" if ok else "", "K31_帯の上端": f"{max(w['band_lo_px'], w['band_hi_px']):.3f}" if ok else ""}


TIME_COLS = ("K09_届いた物_時刻", "K31_波の始まりの時刻", "K31_波の終わりの時刻", "K36_抜けた時刻", "K36_帯の最初の足の時刻", "K40_足の時刻")


# ---------------- K40 の足の候補 ----------------
def k24_starts():
    f = TAB / "step_fr6_cols.csv.gz"
    a = rd("step_fd_cols.csv.gz").set_index("id"); b = rd("step_fp3_tri.csv.gz").set_index("id")
    got = {i: a.at[i, "K24_start_t"] for i in a.index}; got.update({i: b.at[i, "K24_start_t"] for i in b.index}); src = "今の K24(step_fd_cols・step_fp3_tri)"
    if f.exists():
        x = rd("step_fr6_cols.csv.gz").set_index("id")
        got = x["戻りの始まり"].to_dict(); src = "step_fr6_cols の 戻りの始まり"
    return got, src


def pull_bars(d, r, start, I):
    if not start: return None
    n5 = d.n_at("M5", TS(r)); n15 = d.n_at("M15", TS(r)); a = int(np.searchsorted(d.end["M5"], np.datetime64(start, "ns"), "left")); b = int(np.searchsorted(d.end["M15"], d.end["M5"][a], "left"))
    X = dict(d=d, sg=SG(r))
    q = [(np.datetime64(k["time"], "ns"), 5, "5分足", k) for k in (I._m5(X, a, n5) if a < n5 else [])] + [(np.datetime64(k["time"], "ns"), 15, "15分足", k) for k in (I._m15(X, b, n15) if b < n15 else [])]
    return [(e, tf, k) for e, _m, tf, k in sorted(q, key=lambda z: (z[0], z[1]))]


# ---------------- 線が越えられたか(決め35: 線の足の終値) ----------------
def lines4(d, T):
    """600 本の中の 4時間足の山谷。-> [(値段, +1=山/-1=谷, 足の番号)]"""
    n = d.n_at("H4", T)
    return [(float(d.arr["H4"][1 if s > 0 else 2][q]), s, q) for P, s in zip(read.pivots(d, "H4"), (1, -1)) for q in sorted(P) if n - 600 <= q and q + read.WING["H4"] <= n - 1]


def linesD(d, T):
    """日足の山谷(read.upper_swings と同じ: 800本、左右5本)。-> [(値段, +1/-1, 足の番号)]"""
    nd = d.n_at("D", T); a = max(0, nd - 800); _, h, l, _ = (v[a:nd] for v in d.arr["D"]); out = []
    for i in range(5, len(h) - 5):
        if h[i] >= h[i - 5:i + 6].max(): out.append((float(h[i]), 1, a + i))
        if l[i] <= l[i - 5:i + 6].min(): out.append((float(l[i]), -1, a + i))
    return out


def broken(d, T, tf, v, s, q):
    """山谷の足の後、T までに閉じた tf の終値が 1pip 以上向こうへ出たか。作りかけの足は見ない。"""
    c = d.arr[tf][3][q + 1:d.n_at(tf, T)]
    return bool(len(c) and (s * (c - v)).max() >= .01 - 1e-6)


def once(d, T, sg, v, s, q, tf="H4"):
    """入る向きへ終値で 1 回だけ越えて、その後 1 度も戻って越えていない線(買い=山を上へ、売り=谷を下へ)。"""
    if s != sg: return False
    c = sg * (d.arr[tf][3][q + 1:d.n_at(tf, T)] - v); up = np.flatnonzero(c >= .01 - 1e-6)
    return bool(len(up) and not (c[up[0]:] <= -.01 + 1e-6).any())


def reach(o, sg, v):  # K09
    """K09 の届き方(step_by_k09.answer): 入る時の終値が支える側で、戻りの先から入るまでの足が線に届くか、戻りの先が ATR4h の 4 分の 1 以内。"""
    wl, wh, _ = o["win"]
    if wl is None or sg * (o["close"] - v) < -EPS: return False
    return bool((wl <= v + EPS and wh >= v - EPS) or abs((wl if sg > 0 else wh) - v) <= o["tol"] + EPS)


def bars(budget):
    FG = _load("gb2fg", "step_fg_k40.py"); p, got = load_pkl("bars.pkl"); start, _src = k24_starts(); envs = {}; d0 = None
    for r in main_rows():
        i = r["id"]
        if i in got: continue
        if time.time() - T0 > budget: break
        form = r["形"]
        if form not in envs: envs[form] = FG.env_of([form])
        env = envs[form]; d = env["C"].d if form == "c_cf" else env["d"]
        old = [(e, tf, k) for e, tf, k in FG.bars_for(d, r, env)]
        pull = None
        if start.get(i):
            n5 = d.n_at("M5", TS(r)); n15 = d.n_at("M15", TS(r)); a = int(np.searchsorted(d.end["M5"], np.datetime64(start[i], "ns"), "left")); b = int(np.searchsorted(d.end["M15"], d.end["M5"][a], "left"))
            X = dict(d=d, sg=SG(r))
            q = [(np.datetime64(k["time"], "ns"), 5, "5分足", k) for k in (FG.I._m5(X, a, n5) if a < n5 else [])] + [(np.datetime64(k["time"], "ns"), 15, "15分足", k) for k in (FG.I._m15(X, b, n15) if b < n15 else [])]
            pull = [(e, tf, k) for e, _m, tf, k in sorted(q, key=lambda z: (z[0], z[1]))]
        got[i] = dict(old=old, pull=pull)
    save(p, got); print("bars", len(got), "/ 2892", f"{time.time() - T0:.0f}秒")


# ---------------- 行ごと ----------------
def swings_600(d, T):
    """4時間足の山谷(左右5本)のうち 600 本の中の物。-> [(値段, 越えられたか)]"""
    BA = swings_600.BA; n = d.n_at("H4", T); _, h, l, _ = d.arr["H4"]; out = []; m5_start = d.end["M5"][0]
    for P, x, s in zip(read.pivots(d, "H4"), (h, l), (1, -1)):
        q = np.array(sorted(j for j in P if n - 600 <= j and j + read.WING["H4"] <= n - 1), dtype=int)
        if not len(q): continue
        br = BA.beyond_after(d, T, s, "H4", q, x[q], m5_start)
        out += [(round(float(v), 3), bool(b)) for v, b in zip(x[q], br)]
    return out


def row(budget):
    swings_600.BA = _load("gb2ba", "step_ba3_table.py")
    D5 = _load("gb2d5", "step_dn5_k40.py"); D5.more()
    d = G.data(); B = {tf: dict(zip(("o", "h", "l", "c"), d.arr[tf]), end=d.end[tf], atr=np.zeros(len(d.end[tf]))) for tf in ("M5", "M15", "H1", "H4", "D")}
    P = {tf: D5.BY.C.pivots(B[tf], D5.BY.C.WING[tf]) for tf in ("H4", "D")}
    p, got = load_pkl("row.pkl")
    for r in main_rows():
        i = r["id"]
        if i in got: continue
        if time.time() - T0 > budget: break
        T, sg, px = TS(r), SG(r), float(r["入る値段"]); Ts = r["入る時刻_utc"][:16]
        o = dict(h4w=band(d, "H4", T, sg, px, wick=True), h4=band(d, "H4", T, sg, px), d=band(d, "D", T, sg, px))
        f = D5.facts(d, T, sg, NG, None); q = read.pull(d, T, sg); ex, xt, _b, _o = D5.CK.base_point(d, T, sg, q)
        sw = swings_600(d, T); o["sw"] = sw
        o["broken"] = {round(float(v), 3): b for v, b in sw}
        FT = {i: dict(sg=sg, extreme=None if ex is None else float(ex), extreme_t=None if xt is None else str(xt), close=f["close"], atr4=f["atr4"], h4_lines=f["h4_lines"], d_lines=f["d_lines"], dwave=None)}
        cx = D5.BY.context(B, P, FT, dict(id=i, time_utc=Ts, side=r["向き"], K31=NG))
        _v, hit = D5.BY.answer(cx, set("acdef") | {"b"}); o["old_hit"] = [(nm, round(float(v), 3)) for nm, v, _a in hit]
        cx["f"] = dict(cx["f"], h4_lines=[v for v, b in sw if not b])
        _v, hit = D5.BY.answer(cx, set("acdef") | {"b"}); o["new_hit"] = [(nm, round(float(v), 3)) for nm, v, _a in hit]
        win = cx["win1"] if False else cx["winx"]; b_, a_, n_ = win
        o["win"] = (None, None, None) if n_ <= a_ else (float(b_["l"][a_:n_].min()), float(b_["h"][a_:n_].max()), None)
        o["close"] = f["close"]; o["tol"] = .25 * f["atr4"]
        o["atr1"] = float("nan"); o["daily"] = [round(float(v), 3) for v in read.upper_swings(d, T, "H4")[0]]
        got[i] = o
    save(p, got); print("row", len(got), "/ 2892", f"{time.time() - T0:.0f}秒")


# ---------------- まとめ ----------------
Z_ = 0.03


def is_rev_(k, sg, I): return I.rev_candle(k, sg) or ("はらみ足" in k["names"] and k["colour"] == sg)


def is_rev36(k, sg):
    """決め36: ピンバー・包み足・はらみ足(入る向きの色)・大陽線/大陰線・片側のひげが実体より長い足。実体が普段の値幅 1 本分以上なだけの足(確認サイズ)は数えない。
    ひげの下限(普段の値幅の 0.5 本分・反対側も長い足は外す)は今の K40 のまま。"""
    wick, other = (k["lw"], k["uw"]) if sg > 0 else (k["uw"], k["lw"])
    one_side = wick > k["body"] and wick >= .5 and not (other > k["body"] and other >= .5)
    return bool(k["pin"] == sg or k["engulf"] == sg or one_side or ("はらみ足" in k["names"] and k["colour"] == sg) or ("大陽線" if sg > 0 else "大陰線") in k["names"])


def k40_eval(d, r, bars_, zones, I, kind36=True):  # K40
    """zones = [(下, 上, 名前, 線の値段 or None=帯)]。step_fg_k40.one と同じ側の決まり・同じ選び方。-> dict"""
    sg, T = SG(r), TS(r); close = float(d.arr["M5"][3][d.n_at("M5", T) - 1])
    edge = lambda z: z[3] if z[3] is not None else z[0] if sg > 0 else z[1]
    rev = [(e, tf, k) for e, tf, k in bars_ if (is_rev36(k, sg) if kind36 else is_rev_(k, sg, I))]
    touch = [(e, tf, k, z) for e, tf, k in rev for z in zones if k["l"] <= z[1] + EPS and k["h"] >= z[0] - EPS]
    JT = {"5分足": "M5", "15分足": "M15"}
    hit = [h for h in touch if sg * (close - edge(h[3])) >= -EPS and sg * (float(d.arr[JT[h[1]]][3][int(np.searchsorted(d.end[JT[h[1]]], h[0], "left"))]) - edge(h[3])) >= -EPS]
    if not zones: return dict(ans="分からない", why="根拠の帯・線が1つも無い", t="", tf="", kind="", name="", lo="", hi="")
    if not hit:
        why = "見る足が無い" if not bars_ else "反転の足が無い" if not rev else "反転の足はあるが根拠の帯・線に触れない" if not touch else "触れたが終値が反対側"
        return dict(ans=NG, why=why, t="", tf="", kind="", name="", lo="", hi="")
    last = max(h[0] for h in hit); tip = lambda k: k["l"] if sg > 0 else k["h"]
    e, tf, k, z = min((h for h in hit if h[0] == last), key=lambda h: (abs(tip(h[2]) - (h[3][0] + h[3][1]) / 2), h[3][2]))
    t = str(e)[:16]; kind = "・".join(k["names"]) or "入る向きの片側のひげ"
    return dict(ans=OK, why=f"{t}(UTC)の{tf}の{kind}が{z[2]}({z[0]:.3f}〜{z[1]:.3f})に触れた", t=t, tf=tf, kind=kind, name=z[2], lo=f"{z[0]:.3f}", hi=f"{z[1]:.3f}")


def hits_role(o, sg, k):
    """役割が変わった線(K36 ○ で 4時間足の帯)が、K09 の窓(戻りの先から入るまで)で届いたか。"""
    if not (k["K36_turn"] == OK and k["band_tf"] == "H4"): return None
    lo, hi = float(k["band_lo"]), float(k["band_hi"]); wl, wh, _ = o["win"]
    if wl is None or sg * (o["close"] - (lo if sg > 0 else hi)) < -EPS: return None
    ext = wl if sg > 0 else wh
    return (lo, hi) if (wl <= hi + EPS and wh >= lo - EPS) or lo - o["tol"] - EPS <= ext <= hi + o["tol"] + EPS else None


def out():
    _p, R = load_pkl("row.pkl"); _p, K = load_pkl("k36b.pkl"); _p, BR = load_pkl("bars.pkl"); assert len(R) == len(K) == len(BR) == 2892, (len(R), len(K), len(BR))
    FG = _load("gb2fg", "step_fg_k40.py"); I = FG.I; d = G.data()
    X = rd("step_gb_k31.csv.gz").set_index("id"); D = rd("step_gb_dep.csv.gz").set_index("id"); K36 = rd("step_fw_k36why.csv.gz").set_index("id")
    S11 = rd(PAT_TAB).set_index("id"); S9 = rd(PAT_NOW).set_index("id"); assert len(S11) == len(S9) == 2892; EA = rd("step_ea_axes.csv.gz").set_index("id"); start, src = k24_starts(); f = lambda s: float(s) if s not in ("", None) else None
    WF = win_maker(d); _p, WIN = load_pkl("win.pkl")
    rows_ = []; chk = dict(h4w=[], k40base=[], hit4=[], hitd=[], names4=[], reach5=[], namesD=[], daily=[], pull=0, before=[], free36=[]); broke = dict(any=[], only=[])
    V1 = rd("step_gb2_cols_v1.csv.gz").set_index("id"); why36 = None
    RD = _load("gb2rd", "step_gb2_roleD.py"); _p, ROLE = load_pkl("roled.pkl"); assert len(ROLE) == 2892
    for b_ in BR.values():
        if "start" not in b_: b_.pop("pull", None)              # 始まりの値を持たない控えは作り直す
    for r in main_rows():
        i = r["id"]; o = R[i]; k = K[i]; T, sg, px = TS(r), SG(r), float(r["入る値段"]); b = BR[i]
        q = dict(id=i, 形=r["形"], 向き=r["向き"], 組=r["組_合わせ"], 入る時刻_utc=r["入る時刻_utc"][:16])
        # K31
        p31, n31 = X.at[i, "K31_main"], o["h4"]
        if o["h4w"]["ans"] != p31: chk["h4w"].append(i)
        why31 = n31["why"] if n31["ans"] == NA else ("" if n31["ans"] == OK else "波はあるが帯に居ない: ") + n31["why"]
        q.update(K31_新=n31["ans"], K31_前=p31, K31_理由=why31, K31_決め="3" if n31["ans"] != p31 else "")
        # K09
        p09 = D.at[i, "K09_main"]; names = [t for t in D.at[i, "K09_main_届いた物"].split("、") if t]
        had4 = [t for t in names if t.startswith(L4)]; hadD = [t for t in names if t.startswith(LD + " ") or t == LD]; has4b = any(t.startswith(B4) for t in names); hasDb = any(t.startswith(BDAY) for t in names)
        if (p09 == OK) and bool(had4) != any(n == L4 for n, _v in o["old_hit"]): chk["names4"].append(i)
        if had4:                                                   # 今の ○ を作っている 60 本の線に、越えられた線があるか
            vals = [v for n, v in o["old_hit"] if n == L4]; br = [v for v in vals if o["broken"].get(v, False)]
            if br:
                broke["any"].append(i)
                if len(br) == len(vals) and len(had4) == len(names): broke["only"].append(i)
        roles4 = [x for x in (hits_role(o, sg, dict(K36_turn=OK, band_tf=t_, band_lo=l_, band_hi=h_)) for t_, l_, h_ in k["ok"]) if x]
        L = lines4(d, T); alive = sorted({round(v, 3) for v, s, q_ in L if not broken(d, T, "H4", v, s, q_)}); LDs = linesD(d, T)
        if sorted({v for v, br in o["sw"] if not br and reach(o, sg, v)}) != sorted({v for n, v in o["new_hit"] if n == L4}): chk["reach5"].append(i)
        if {round(v, 3) for v, _s, _q in LDs} != set(o["daily"]): chk["daily"].append(i)
        aliveD = {round(v, 3) for v, s, q_ in LDs if not broken(d, T, "D", v, s, q_)}
        hit4 = [v for v in alive if reach(o, sg, v)]; onc = [v for v in sorted({round(v, 3) for v, s, q_ in L if once(d, T, sg, v, s, q_)}) if reach(o, sg, v)]
        oncD = [v for v in sorted({round(v, 3) for v, s, q_ in LDs if once(d, T, sg, v, s, q_, "D")}) if reach(o, sg, v)]
        new4 = [f"{L4} {v:.3f}" for v in hit4] + [f"{L4}(役割が変わった {x[0]:.3f}〜{x[1]:.3f})" for x in roles4]
        hadDl = [t for t in names if t.startswith(LD)]; hitDold = [v for n, v in o["old_hit"] if n == LD]
        if (p09 == OK) and bool(hadDl) != bool(hitDold): chk["namesD"].append(i)
        newD = [f"{LD} {v:.3f}" for v in hitDold if v in aliveD]
        other = [t for t in names if not t.startswith((L4, LD, B4, BDAY))]
        bandtxt = lambda name, w: f"{name}({w['lo']:.3f}〜{w['hi']:.3f})"
        st = [dict(b4=has4b, bd=hasDb, l4=had4, ld=hadDl)]
        def step(**kw): st.append(dict(st[-1], **kw))
        step(b4=n31["ans"] == OK); step(bd=o["d"]["ans"] == OK); step(l4=new4); step(ld=newD if p09 == OK or newD else hadDl)
        yn_ = lambda z: OK if (z["b4"] or z["bd"] or z["l4"] or z["ld"] or other) else NG
        ans = [p09] + [yn_(z) for z in st[1:]]
        hitR = sorted((x for x in ROLE[i] if RD.reach_band(o, sg, x["lo"], x["hi"])), key=lambda x: (abs((o["win"][0] - x["hi"]) if sg > 0 else (o["win"][1] - x["lo"])), x["lo"]))
        if hitR: ans.append(OK); st.append(dict(st[-1], role=hitR))
        else: ans.append(ans[-1])
        dec = [num for num, a_, b_ in zip(("3", "2", "5", "35日足", "37"), ans, ans[1:]) if a_ != b_]
        z = st[-1]; items = list(z["l4"]) + list(z["ld"]) + other + ([bandtxt(B4, n31)] if z["b4"] else []) + ([bandtxt(BDAY, o["d"])] if z["bd"] else []) + [f"日足の役割が変わった帯 {x['lo']:.3f}〜{x['hi']:.3f}" for x in hitR]
        n09 = ans[-1]
        q.update(K09_新=n09, K09_前=p09, K09_理由="届いた物: " + "、".join(items) + "".join("。" + RD.words(d, x) for x in hitR) if n09 == OK else "4時間足・日足の線にも戻りの帯にも届いていない", K09_決め="・".join(dec), K09_届いた物_新="、".join(items), K09_4時間の線=" ".join(f"{v:.3f}" for v in hit4), K09_日足の線=" ".join(x.split(" ")[1] for x in newD),
                 K09_線の越え_5分足で見た=V1.at[i, "K09_新"], K09_一度だけ越えて戻った線=OK if onc else NG, K09_一度だけの線=" ".join(f"{v:.3f}" for v in onc),
                 K09_一度だけ越えて戻った線_日足=OK if oncD else NG, K09_一度だけの線_日足=" ".join(f"{v:.3f}" for v in oncD), K09_日足の帯=o["d"]["ans"], K09_日足の帯_理由=o["d"]["why"] + ("(近さ=日足ATRの半分・触れ=15分足144本以内は AI の仮)"))
        # K36
        p36, n36 = K36.at[i, "K36_turn"], k["K36_turn"]
        q.update(K36_新=n36, K36_前=p36, K36_理由=k["why"], K36_決め="5・47・50" if p36 != n36 else "", **{"K36_○の帯の本数": len(k["ok"]), "K36_候補の帯の本数": k["n_band"], "K36_抜け前の出入り回数": k["bounce"], "K36_数え直し後の止まり回数": k["n_stop"]})
        # K40
        form = r["形"]; lines_old = [(float(v["px"]) - Z_, float(v["px"]) + Z_, L4, float(v["px"])) for v in FG.K40.h4_px(d, T)]
        daily = [(v - Z_, v + Z_, "日足の山谷", v) for v in o["daily"]]; daily_new = [z for z in daily if z[3] in aliveD]
        w, _took = wave_of(d, "H4", T)
        b4 = [(o["h4"]["lo"], o["h4"]["hi"], B4, None)] if o["h4"]["lo"] is not None and BD.I.void_at(dict(d=d, R=dict(T=str(T)[:19])), w, "H4") is None else []
        b4s = b4 if o["h4"]["use"] else []
        bd = [(o["d"]["lo"], o["d"]["hi"], BDAY, None)] if o["d"]["use"] else []
        lines_new = [(v - Z_, v + Z_, L4, v) for v in alive]
        lines_new += [(l_ - Z_, h_ + Z_, "役割が変わった4時間足の線", None) for t_, l_, h_ in k["ok"] if t_ == "H4"]
        Zs = [b4 + lines_old + daily, b4s + lines_old + daily, b4s + bd + lines_old + daily, b4s + bd + lines_new + daily, b4s + bd + lines_new + daily_new]
        ev = []
        for zz in Zs:
            e = k40_eval(d, r, b["old"], zz, I, kind36=False)
            if form == "c_cf" and not b["old"]: e = dict(e, ans=WAIT, why="戻って反転する足がまだ出ていない")
            ev.append(e)
        p40 = D.at[i, "K40_side2"]
        if ev[0]["ans"] != p40: chk["k40base"].append(i)
        if b.get("start") != start.get(i) or "pull" not in b or b["pull"] is None: b["start"] = start.get(i); b["pull"] = pull_bars(d, r, start.get(i), I); chk["pull"] += 1
        none = dict(ans=NG, why="入る時刻までに戻りが無い(K24 は まだ)", t="", tf="", kind="", name="", lo="", hi="")
        if not start.get(i) and form in ("c", "c_cf"): none = dict(none, ans=WAIT, why="入る時刻までに戻りが無い(K24 は まだ)")   # 決め48
        def ret(kind36): return k40_eval(d, r, b["pull"], Zs[-1], I, kind36=kind36) if b["pull"] is not None else none
        zr = Zs[-1] + [(x["lo"], x["hi"], "日足の役割が変わった帯", None) for x in ROLE[i]]
        def ret37(kind36): return k40_eval(d, r, b["pull"], zr, I, kind36=kind36) if b["pull"] is not None else none
        m36 = ret(True); e4, e36, e37 = ret37(False), m36, ret37(True); free36 = k40_eval(d, r, b["old"], zr, I)
        e4a = ret(False)
        if ev[4]["ans"] == OK and free36["ans"] != OK and r["組_合わせ"] in ("主", "重ね"): chk["free36"].append((i, r["組_合わせ"]))
        ev += [e4a, e36, e37]
        dec = [num for num, a_, c_ in zip(("1", "2", "5", "35日足", "4", "36", "37"), ev, ev[1:]) if a_["ans"] != c_["ans"]]
        why40 = e37["why"]
        if e37["name"] == "日足の役割が変わった帯":
            x = next(x for x in ROLE[i] if f"{x['lo']:.3f}" == e37["lo"] and f"{x['hi']:.3f}" == e37["hi"]); why40 += "。" + RD.words(d, x)
        new = ev[-1]; old_foot_t = D.at[i, "K40_side2_足の時刻"]  # K40
        if new["ans"] == OK and not (new["t"] and start.get(i) and new["t"] >= start[i][:16]): chk["before"].append(i)
        q.update(K40_新=new["ans"], K40_前=p40, K40_理由=why40, K40_決め="・".join(dec), K40_足の時刻=new["t"], K40_足の分足=new["tf"], K40_足の種類=new["kind"], K40_帯の名前=new["name"], K40_帯_下=new["lo"], K40_帯_上=new["hi"], K40_前の足の時刻=old_foot_t,
                 K40_戻りの始まり=start.get(i, ""), K40_確認サイズも数える=e4["ans"], K40_戻りの範囲を使わない=free36["ans"], K40_戻りの範囲の元=src)
        # 軸・K29・K30
        A = f(EA.at[i, "atr_h1_pips"]) if i in EA.index else None; dist = n31.get("dist", None)
        dist31 = X.at[i, "軸_戻り距離pips"]
        pat = S11.at[i, "K33_main"] == OK and S11.at[i, "軸_型の近さ"] == OK
        pat_now = S9.at[i, "K33_main"] == OK and S9.at[i, "軸_型の近さ"] == OK
        def axes(k31, k36v, fdist, pat):
            fib = k31 == OK and A is not None and f(dist31) is not None and f(dist31) <= A + 1e-9
            flip = k36v == OK and A is not None and fdist is not None and fdist <= A + 1e-9
            n = [fib, pat, flip].count(True)
            return fib, flip, n
        fd_old = f(EA.at[i, "flip_dist_pips"]) if i in EA.index else None
        fd_new = None if k["K36_turn"] != OK or k["band_lo"] == "" else round(100 * max(float(k["band_lo"]) - px, px - float(k["band_hi"]), 0.0), 1)
        a0, a1 = axes(p31, p36, fd_old, pat_now), axes(n31["ans"], n36, fd_new, pat); yn = lambda c_: OK if c_ else NG
        q.update(軸_戻り距離pips="" if n31["ans"] == NA else dist31, 軸_役割の線距離pips_新="" if fd_new is None else fd_new)
        for nm, v0, v1, why in (("ax_fib", yn(a0[0]), yn(a1[0]), "K31 が ○ で帯まで1時間足ATR以内"), ("ax_flip", yn(a0[1]), yn(a1[1]), "K36 が ○ で帯まで1時間足ATR以内"),
                                ("K30", yn(a0[2] >= 2), yn(a1[2] >= 2), f"根拠の軸 {a1[2]} 個(2個以上で○)"), ("K29", yn(a0[2] == 3), yn(a1[2] == 3), f"根拠の軸 {a1[2]} 個(3個で○)")):
            q.update({nm + "_新": v1, nm + "_前": v0, nm + "_理由": why, nm + "_決め": ("3" if n31["ans"] != p31 else "") + ("・5" if p36 != n36 else "") if v0 != v1 else ""})  # K29 K30
            q[nm + "_決め"] = q[nm + "_決め"].strip("・")
        def bandcols(nm, band_):
            if band_ is None: q.update({nm + "_帯の下": "", nm + "_帯の上": "", nm + "_帯の幅_円": "", nm + "_入る値段が帯の中": "", nm + "_手前の端に触れた": ""}); return
            lo, hi = band_; wl, wh, _ = o["win"]; near = hi if sg > 0 else lo
            q.update({nm + "_帯の下": f"{lo:.3f}", nm + "_帯の上": f"{hi:.3f}", nm + "_帯の幅_円": f"{hi - lo:.3f}", nm + "_入る値段が帯の中": OK if lo - EPS <= px <= hi + EPS else NG,
                      nm + "_手前の端に触れた": OK if wl is not None and wl - EPS <= near <= wh + EPS else NG})
        xr = hitR[0] if hitR else None
        q["日足役割_届いた帯の数"] = len(hitR); bandcols("日足役割", None if xr is None else (xr["lo"], xr["hi"]))
        bandcols("K36", None if k["band_lo"] == "" else (float(k["band_lo"]), float(k["band_hi"])))
        k36d = OK if (n36 == OK or hitR) else n36
        fdD = None if not hitR else min(round(100 * max(x["lo"] - px, px - x["hi"], 0.0), 1) for x in hitR)
        flipD = a1[1] or (fdD is not None and A is not None and fdD <= A + 1e-9); nD = [a1[0], pat, flipD].count(True)
        q.update(K36_日足の帯も入れる=k36d, ax_flip_日足の帯も入れる=yn(flipD), K30_日足の帯も入れる=yn(nD >= 2), K29_日足の帯も入れる=yn(nD == 3))
        # 絵と文に要る列
        if i not in WIN: WIN[i] = WF(r)
        a_, n_ = WIN[i]; assert o["win"][0] is None or (abs(float(d.arr["M5"][2][a_:n_].min()) - o["win"][0]) < 1e-9 and abs(float(d.arr["M5"][1][a_:n_].max()) - o["win"][1]) < 1e-9), i
        its = []
        if n09 == OK:
            its += [("4時間足の線", "H4", v, v) for v in hit4] + [("4時間足の役割が変わった帯", "H4", x[0], x[1]) for x in roles4]
            its += [("日足の線", "D", float(x.split(" ")[1]), float(x.split(" ")[1])) for x in z["ld"]]
            its += ([("4時間足の戻りの帯", "H4", n31["lo"], n31["hi"])] if z["b4"] else []) + ([("日足の戻りの帯", "D", o["d"]["lo"], o["d"]["hi"])] if z["bd"] else [])
            its += [("日足の役割が変わった帯", "D", x["lo"], x["hi"]) for x in hitR]
            assert its and not other, (i, its, other)
        q.update(k09_details(d, r, WIN[i], its)); q.update(wave_cols(d, r, n31["ans"]))
        has36 = k["band_lo"] != ""
        brk = re.findall(r"回止まり、(\d{4}-\d\d-\d\d \d\d:\d\d) に抜け", k["why"]) if n36 == OK else []
        first = re.findall(r"最初の山谷の足 (\d{4}-\d\d-\d\d \d\d:\d\d)", k["why"]) if n36 == OK else []
        assert n36 != OK or (brk and first), (i, k["why"])
        q.update(K36_帯の足=k["band_tf"] if has36 else "", K36_帯の下端=f"{float(k['band_lo']):.3f}" if has36 else "", K36_帯の上端=f"{float(k['band_hi']):.3f}" if has36 else "",
                 K36_抜けた時刻=brk[0].replace(" ", "T") if brk else "", K36_帯の最初の足の時刻=first[0].replace(" ", "T") if first else "")
        def axis_text(flags, flipband):
            got = []
            if flags[0]: got.append(("戻りの波の半値の帯", f"{n31['lo']:.3f}〜{n31['hi']:.3f}"))
            if flags[1]: got.append(("型の線", S11.at[i, "軸_型の値段"]))
            if flags[2]: got.append(flipband)
            return "、".join(x for x, _ in got), "、".join(y for _, y in got)
        flip4 = ("役割が変わった帯", f"{float(k['band_lo']):.3f}〜{float(k['band_hi']):.3f}") if has36 else None
        nmA, vA = axis_text((a1[0], pat, a1[1]), flip4)
        near_ = [x for x in hitR if fdD is not None and round(100 * max(x["lo"] - px, px - x["hi"], 0.0), 1) == fdD]
        bandD = flip4 if a1[1] else ("日足の役割が変わった帯", f"{near_[0]['lo']:.3f}〜{near_[0]['hi']:.3f}") if near_ else None
        nmD, vD = axis_text((a1[0], pat, flipD), bandD)
        q.update(K29K30_根拠=nmA, K29K30_根拠の値段=vA, K29K30_日足の帯も入れる_根拠=nmD, K29K30_日足の帯も入れる_根拠の値段=vD)
        rows_.append(q)
    save(W / "bars.pkl", BR)
    save(W / "win.pkl", WIN)
    Y = pd.DataFrame(rows_).fillna("")
    V4 = rd("step_gb2_cols_v4.csv.gz").set_index("id"); assert sorted(V4.index) == sorted(Y.id)
    for it in ("K36", "K09", "K40", "K30", "K29"): Y[it + "_決め47"] = V4.loc[Y.id, it + "_新"].values          # 決め50の前の答え(比べる列)
    for c_ in TIME_COLS:                                                          # 入る時刻より後の時刻が無い事
        bad_ = [i for i, v, t in zip(Y.id, Y[c_], Y["入る時刻_utc"]) for x in v.split("、") if x and x[:16].replace(" ", "T") > t.replace(" ", "T")]
        assert not bad_, (c_, bad_[:5])
    for it in ("K09", "K40", "K36"): assert not ((Y[it + "_新"] == OK) & (Y[it + "_理由"] == "")).any(), it + " が ○ なのに理由が空の行がある"
    assert len(Y) == 2892 and not Y.id.duplicated().any() and not any((Y[c] == "").any() for c in Y.columns if c.endswith("_新") and c.startswith(("K", "ax")) and c != "K09_届いた物_新")
    (TAB / "step_gb2_cols.csv.gz").write_bytes(gzip.compress((_load("gb2marks", "step_marks.py").write_head(TAB, USED) + " / 実験・観測専用。勝ち負けは読んでいない。手順GB2。項目ごとに 新/前/理由/決め(TWO_RULES_DECISIONS の番号)。絵と文に要る列: 複数は「、」で同じ順。届いた値段・時刻は、線と役割の帯=見る範囲で最初に重なった5分足の先(重ならず近さで届いた時は範囲の一番先)、戻りの帯=帯に触れた一番新しい15分足の先(無ければ入る値段)。K36 の抜けた時刻は○の行だけ。決め50=使う抜けより前の同じ向きの抜けの後に手前側で閉じたら、止まりはその後から数え直す(K36 と日足の役割の帯)。K36_数え直し後の止まり回数=代表の帯。主は決め50の版。K36・K09・K40・K30・K29 の _決め47 は決め50の前の版(step_gb2_cols_v4)の答えで、比べる列。K36=決め47(候補の帯を1本ずつ判定。代表は入る値段に一番近い帯、同じなら狭い方)、抜け前の出入り回数=代表の帯で2回目の止まりから抜けまでに1時間足の終値が反対側へ出て戻った回数。決め48=三角(c・c_cf)で戻りが無い行の K40 は まだ。「前」は今のつなぎ(型は step_fs9_cols)、「新」は型を step_fs11_cols から。K09・K40 は決め37(日足の役割が変わった帯)入り。K40_新=決め1・2・4・5・35・36・37(戻りの範囲は step_fr6_cols の戻りの始まりから入るまで)、K40_確認サイズも数える=決め36の前、K40_戻りの範囲を使わない=決め4だけ外した答え。時刻は UTC。作り方 code/step_gb2.py\n" + Y.to_csv(index=False)).encode(), mtime=0))
    print("届き方の書き直しと前の違い(5分足版)", len(chk["reach5"]), chk["reach5"][:5], "| 日足の山谷の値", len(chk["daily"]), "| K09 の日足の線の有無", len(chk["namesD"]), chk["namesD"][:5])
    v1 = V1.reindex(Y.id); m = Y.組.isin(["主", "重ね"]).values
    for it in ("K09", "K40"):
        u = Y[m & (v1[it + "_新"].values != Y[it + "_新"].values)]; old_ = v1.loc[u.id, it + "_新"].values
        print(it, "v1→今", len(u), "主", int((u.組 == "主").sum()), {f"{a}→{b}": int(((old_ == a) & (u[it + "_新"].values == b)).sum()) for a, b in ((NG, OK), (OK, NG), (WAIT, OK))}, list(u.id)[:3])
    u = Y[m & (Y["K09_一度だけ越えて戻った線"] == OK)]; print("一度だけ越えて戻った線○", len(u), "そのうち K09_新×", int((u.K09_新 == NG).sum()))
    u = Y[m & Y.K09_決め.str.contains("35日足")]; print("日足の線の決めで K09 が変わる", len(u), list(u.id)[:3]); u = Y[m & Y.K40_決め.str.contains("35日足")]; print("日足の線の決めで K40 が変わる", len(u), list(u.id)[:3])
    (W / "check_base.pkl").write_bytes(pickle.dumps(dict(chk=chk, broke=broke)))
    use = Y.組.isin(["主", "重ね"]); print("行", len(Y), "主+重ね", int(use.sum()), "K24の範囲", src)
    print("作り直しの違い: K31(ひげ有りで今と)", len(chk["h4w"]), chk["h4w"][:6], "| K40 の土台", len(chk["k40base"]), chk["k40base"][:6], "| K09 の4時間足の線の有無", len(chk["names4"]), chk["names4"][:6])
    for nm, ids in (("60本の線の○に越えられた線が入る", broke["any"]), ("越えられた線だけで○", broke["only"])):
        v = Y[Y.id.isin(ids) & use]; print(nm, "主+重ね", len(v), "主", int((v.組 == "主").sum()), list(v.id)[:8])
    for it in ("K31", "K09", "K40", "K36", "ax_fib", "ax_flip", "K30", "K29"):
        u = Y[use & (Y[it + "_新"] != Y[it + "_前"])]
        print(it, "変わる", len(u), "主", int((u.組 == "主").sum()), u.groupby([it + "_前", it + "_新"]).size().to_dict())
        for dc, g in u.groupby(it + "_決め"): print("    決め", dc or "-", len(g), list(g.id)[:3])
    print("K40 ○の足の時刻が戻りの始まりより前・無い", len(chk["before"]), chk["before"][:6], "| 足の候補を作り直した行", chk["pull"])
    u = Y[use & (Y.K40_確認サイズも数える == OK) & (Y.K40_新 != OK)]; print("決め36で K40 ○→×", len(u), "主", int((u.組 == "主").sum()), list(u.id)[:3])
    u = Y[use & (Y.K40_戻りの始まり == "")]; print("戻りが無い行", len(u), "そのうち前が○", int((u.K40_前 == OK).sum()), "戻りの範囲を使わなければ○", int((u.K40_戻りの範囲を使わない == OK).sum()))
    u = Y[use & (Y.K40_戻りの範囲を使わない != Y.K40_新)]; print("決め4で変わる", len(u), u.groupby(["K40_戻りの範囲を使わない", "K40_新"]).size().to_dict(), list(u.id)[:3])
    print("戻りの範囲を使わない形での決め36 ○→×", len(chk["free36"]), "主", sum(g == "主" for _i, g in chk["free36"]), [i for i, _g in chk["free36"]][:4])
    print("K40_新", Y[use].K40_新.value_counts().to_dict())
    u = Y[use & (Y.K09_日足の帯 == OK)]; print("日足の帯○(新)", len(u), "主", int((u.組 == "主").sum()))


# ---------------- 別の書き方(K40) ----------------
def check(budget, part=0, parts=1):
    """帯・線・側の決まりを生の足の繰り返しで書き直す(step_fg_k40 の関数は呼ばない)。見る足の候補(bars.pkl)と K36 の帯(k36.pkl)、反転の足の型は同じ部品。"""
    _p, K = load_pkl("k36b.pkl"); _p, BR = load_pkl("bars.pkl"); Y = rd("step_gb2_cols.csv.gz").set_index("id"); d = G.data()
    I = _load("gb2it", "../../v7_items/code/items.py"); p, got = load_pkl(f"check3_{int(part)}.pkl")
    e5 = d.end["M5"]; c5 = d.arr["M5"][3]; RC = {}
    for f_ in W.glob("rolec_*.pkl"): RC.update(pickle.loads(f_.read_bytes()))
    assert len(RC) == 2892
    def cut4(T, j, v, s_, tf):
        k = j + 1
        while k < len(d.end[tf]) and d.end[tf][k] <= T:
            if s_ * (d.arr[tf][3][k] - v) >= .01 - 1e-6: return True
            k += 1
        return False
    def zone_band(T, sg, tf):
        w = G.ORIG(d, tf, T)
        if w["dir"] != sg or not w.get("ok"): return None
        F = w["end_px"]; t0, t1 = np.datetime64(w["start_t"], "ns"), np.datetime64(w["end_t"], "ns"); n = d.n_at(tf, T); n4 = d.n_at("H4", T); n5 = d.n_at("M5", T)
        seq = [(d.end["H4"][j], d.arr["H4"][1][j], d.arr["H4"][2][j], 48) for j in range(max(0, n4 - 3000), n4) if d.end["H4"][j] <= e5[0]]
        a = int(np.searchsorted(e5, min(t0, t1) - np.timedelta64(1, "D"), "left"))
        seq += [(e5[j], d.arr["M5"][1][j], d.arr["M5"][2][j], 1) for j in range(a, n5)]
        last = None
        for k, (e, h, l, _u) in enumerate(seq):
            if t0 < e < t1 and (h - F if sg > 0 else F - l) > .03 + 1e-9: last = k
        start = w["start_px"]
        if last is not None:
            best = None
            for e, h, l, _u in seq[last + 1:]:
                if e > t1: break
                v = l if sg > 0 else h
                if best is None or sg * (v - best[0]) < 0: best = (v, e)
            start, t0 = float(best[0]), best[1]
        size = sg * (F - start)
        if size <= 0: return None
        for j in range(n):                                                  # 失効: 端を含む足から後の終値
            if d.end[tf][j] >= t1 and sg * (F - d.arr[tf][3][j]) / size > .786 + 1e-6: return None
        length = 0.0; seen = False
        for e, _h, _l, u in seq:
            if e >= t0 and not seen: seen = True; continue
            if seen and e <= t1: length += u / (48 if tf == "H4" else 288)
        if length < 1 - 1e-6: return None
        x, y = F - sg * .5 * size, F - sg * .618 * size
        return (min(x, y), max(x, y))
    todo = main_rows()[int(part)::int(parts)]
    for r in todo:
        i = r["id"]
        if i in got: continue
        if time.time() - T0 > budget: break
        T, sg = TS(r), SG(r); n4 = d.n_at("H4", T); _, h, l, _ = d.arr["H4"]; close = c5[d.n_at("M5", T) - 1]
        Z = []                                                              # (下, 上, 側を見る値段)
        for j in range(max(5, n4 - 600), n4 - 5):
            if h[j] > max(h[j - 5:j]) and h[j] >= max(h[j + 1:j + 6]) and not cut4(T, j, h[j], 1, "H4"): Z.append((h[j] - .03, h[j] + .03, float(h[j])))
            if l[j] < min(l[j - 5:j]) and l[j] <= min(l[j + 1:j + 6]) and not cut4(T, j, l[j], -1, "H4"): Z.append((l[j] - .03, l[j] + .03, float(l[j])))
        nd = d.n_at("D", T); a0 = max(0, nd - 800); _, dh, dl, _ = (v[a0:nd] for v in d.arr["D"])
        for q in range(5, len(dh) - 5):
            if dh[q] >= max(dh[q - 5:q + 6]) and not cut4(T, a0 + q, dh[q], 1, "D"): Z.append((dh[q] - .03, dh[q] + .03, float(dh[q])))
            if dl[q] <= min(dl[q - 5:q + 6]) and not cut4(T, a0 + q, dl[q], -1, "D"): Z.append((dl[q] - .03, dl[q] + .03, float(dl[q])))
        for tf in ("H4", "D"):
            z = zone_band(T, sg, tf)
            if z: Z.append((z[0], z[1], z[0] if sg > 0 else z[1]))
        k = K[i]
        for t_, lo, hi in k["ok"]:
            if t_ == "H4": Z.append((lo - .03, hi + .03, lo - .03 if sg > 0 else hi + .03))
        for lo, hi, *_x in RC[i]: Z.append((lo, hi, lo if sg > 0 else hi))
        def run(bars_):
            best = None
            for e, tf, c in bars_:
                w_, o_ = (c["lw"], c["uw"]) if sg > 0 else (c["uw"], c["lw"])
                if not (c["pin"] == sg or c["engulf"] == sg or (w_ > c["body"] and w_ >= .5 and not (o_ > c["body"] and o_ >= .5)) or ("はらみ足" in c["names"] and c["colour"] == sg) or (c["body"] >= 2 and c["colour"] == sg)): continue
                name = "M5" if tf == "5分足" else "M15"; cl = d.arr[name][3][int((d.end[name] <= e).sum()) - 1]
                for lo, hi, v in Z:
                    if c["l"] <= hi + 1e-6 and c["h"] >= lo - 1e-6 and sg * (close - v) >= -1e-6 and sg * (cl - v) >= -1e-6: best = e if best is None else max(best, e)
            return (OK, str(best)[:16]) if best is not None else (NG, "")
        got[i] = run(BR[i]["pull"]) if BR[i]["pull"] is not None else (NG, "")
    save(p, got); print("check", int(part), len(got), "/", len(todo), f"{time.time() - T0:.0f}秒")


def check_sum():
    Y = rd("step_gb2_cols.csv.gz").set_index("id"); got = {}
    for f in W.glob("check3_*.pkl"): got.update(pickle.loads(f.read_bytes()))
    assert len(got) == 2892, len(got)
    if True:
        bad = [i for i, v in got.items() if (v[0] == OK) != (Y.at[i, "K40_新"] == OK) or (v[0] == OK and v[1] != Y.at[i, "K40_足の時刻"])]
        early = [i for i in got if Y.at[i, "K40_新"] == OK and not Y.at[i, "K40_足の時刻"] >= Y.at[i, "K40_戻りの始まり"][:16]]
        print("別の書き方との違い K40_新", len(bad), [(i, got[i], Y.at[i, "K40_新"], Y.at[i, "K40_足の時刻"]) for i in bad[:8]], "| 足の時刻 < 戻りの始まり", len(early))


def check9():
    """K09 の 4時間足の線を 4時間足の終値だけの短いコードで作り直す(部品は山谷の左右5本と届き方の式も書き直し)。全行。"""
    Y = rd("step_gb2_cols.csv.gz").set_index("id"); d = G.data(); _p, R = load_pkl("row.pkl"); bad, bad1 = [], []
    _, h, l, c = d.arr["H4"]; e = d.end["H4"]
    for r in main_rows():
        i = r["id"]; T, sg = TS(r), SG(r); o = R[i]; wl, wh, _ = o["win"]; n = int((e <= T).sum()); got, one_ = set(), set()
        for q in range(max(5, n - 600), n - 5):
            for v, s in ((h[q], 1), (l[q], -1)):
                piv = (h[q] > max(h[q - 5:q]) and h[q] >= max(h[q + 1:q + 6])) if s > 0 else (l[q] < min(l[q - 5:q]) and l[q] <= min(l[q + 1:q + 6]))
                if not piv or wl is None or sg * (o["close"] - v) < -1e-6: continue
                if not (wl - 1e-6 <= v <= wh + 1e-6 or abs((wl if sg > 0 else wh) - v) <= o["tol"] + 1e-6): continue
                beyond = [k for k in range(q + 1, n) if s * (c[k] - v) >= .01 - 1e-6]
                if not beyond: got.add(f"{v:.3f}")
                elif s == sg and not any(sg * (c[k] - v) <= -.01 + 1e-6 for k in range(beyond[0], n)): one_.add(f"{v:.3f}")
        if got != set(Y.at[i, "K09_4時間の線"].split()): bad.append(i)
        if one_ != set(Y.at[i, "K09_一度だけの線"].split()): bad1.append(i)
    print("K09 の線(別の書き方)の違い", len(bad), bad[:6], "| 一度だけ越えた線の違い", len(bad1), bad1[:6])


def cut():
    """入る時刻より後の分足を全部消して、帯と線の部品が同じか。20 行。"""
    m1, c = G.S.load(G.FA.CACHE); assert str(m1.t.max()) < "2024-02-01"; d = read.prep(c); rs = np.random.RandomState(20270143); rows = main_rows(); bad = []
    RD = _load("gb2rd", "step_gb2_roleD.py"); _p, R = load_pkl("row.pkl"); Y = rd("step_gb2_cols.csv.gz").set_index("id")
    has = [j for j, r in enumerate(rows) if Y.at[r["id"], "日足役割_届いた帯の数"] != "0"]
    sel = [has[k] for k in rs.permutation(len(has))[:10]]; sel += [j for j in rs.permutation(len(rows)) if j not in sel][:10]
    def parts(d_, r):
        T, sg, px = TS(r), SG(r), float(r["入る値段"])
        b = [(x["ans"], x["use"], None if x["lo"] is None else round(x["lo"], 3)) for x in (band(d_, "H4", T, sg, px), band(d_, "D", T, sg, px))]
        return b, sorted(round(v, 3) for v, s, q in lines4(d_, T) if not broken(d_, T, "H4", v, s, q)), sorted(round(v, 3) for v, s, q in linesD(d_, T) if not broken(d_, T, "D", v, s, q)), sorted(round(v, 3) for v, s, q in lines4(d_, T) if once(d_, T, sg, v, s, q)), [(round(x["lo"], 5), round(x["hi"], 5), x["stops"], x["brk"], x["ret"]) for x in RD.roles(d_, T, sg)]
    N = _load("gb2cutea", "step_ea_k36.py"); k36_wrap(N); KA = K36All(N); bad2 = []
    for j in sel:
        r = rows[j]; Ts = pd.Timestamp(r["入る時刻_utc"][:16]); d2 = read.prep(read.v5.C(m1[m1.t < Ts].reset_index(drop=True), Ts))
        if parts(d, r) != parts(d2, r): bad.append(r["id"])
        i = r["id"]; t = Y.loc[i]; sp = lambda c: [x for x in t[c].split("、") if x]; w1, w2 = win_maker(d)(r), win_maker(d2)(r)
        its = list(zip(sp("K09_届いた物_種類"), sp("K09_届いた物_足"), map(float, sp("K09_届いた物_下端")), map(float, sp("K09_届いた物_上端"))))
        wc1, wc2 = wave_cols(d, r, t["K31_新"]), wave_cols(d2, r, t["K31_新"])
        k1, k2 = (KA.one(x, r["入る時刻_utc"][:16], r["向き"], float(r["入る値段"])) for x in (d, d2))
        if w1 != w2 or k09_details(d, r, w1, its) != k09_details(d2, r, w2, its) or wc1 != wc2 or k1 != k2 or any(wc1[c] != t[c] for c in wc1): bad2.append(i)
    print("後の足を消す試し", len(sel), "行(日足の役割の帯に届く行", sum(j in has for j in sel), ")違い", len(bad), bad, "| 足した列(届いた値段・時刻、波、K36)の違い", len(bad2), bad2[:5])


def pics7():
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt; from matplotlib.patches import Rectangle
    plt.rcParams["font.family"] = "IPAGothic"
    Y = rd("step_gb2_cols.csv.gz").set_index("id"); M = {r["id"]: r for r in main_rows()}; d = G.data(); rs = np.random.RandomState(20270144); _p, R = load_pkl("row.pkl")
    use = Y[Y.組 == "主"]
    def dip(i):                                   # 戻った線のうち、5分足の終値では越えたが 4時間足の終値では越えていない物
        T = TS(M[i]); got = []
        for v, s, q in lines4(d, T):
            if f"{v:.3f}" not in Y.at[i, "K09_4時間の線"].split() or broken(d, T, "H4", v, s, q): continue
            a = int(np.searchsorted(d.end["M5"], d.end["H4"][q], "right")); n5 = d.n_at("M5", T); hit = np.flatnonzero(s * (d.arr["M5"][3][a:n5] - v) >= .01 - 1e-6)
            if len(hit): got.append((a + int(hit[0]), v, q))
        return max(got) if got else None
    back = [i for i in use.index if use.at[i, "K09_線の越え_5分足で見た"] == NG and use.at[i, "K09_新"] == OK]
    stay = [i for i in use.index if use.at[i, "K09_前"] == OK and use.at[i, "K09_新"] == NG]
    def pick(ids, f):
        got, seen = [], set()
        for i in rs.permutation(ids):
            x = f(i)
            if x is None or M[i]["入る時刻_utc"][:7] in seen: continue
            got.append((i, x)); seen.add(M[i]["入る時刻_utc"][:7])
            if len(got) == 2: return got
        return got
    def lost(i):
        vals = [v for n, v in R[i]["old_hit"] if n == L4]; T = TS(M[i]); got = [(v, s, q) for v, s, q in lines4(d, T) if round(v, 3) in vals and broken(d, T, "H4", v, s, q)]
        if not got: return None
        v, s, q = got[-1]; k = q + 1 + int(np.flatnonzero(s * (d.arr["H4"][3][q + 1:d.n_at("H4", T)] - v) >= .01 - 1e-6)[0])
        return (k, v, q)
    def candles(ax, tf, T, a, b):
        o, h, l, c = (v[a:b] for v in d.arr[tf])
        for k in range(len(c)):
            col = "#c33" if c[k] >= o[k] else "#36c"; ax.plot([k, k], [l[k], h[k]], color=col, lw=.7); ax.add_patch(Rectangle((k - .35, min(o[k], c[k])), .7, max(abs(c[k] - o[k]), .002), color=col))
        return l, h
    sel = pick(back, dip) + pick(stay, lost)
    fig, axs = plt.subplots(len(sel), 2, figsize=(15, 4.3 * len(sel)))
    for row_, (i, (k, v, q)) in enumerate(sel):
        r = M[i]; T, px = TS(r), float(r["入る値段"]); restored = row_ < 2; ax, ax2 = axs[row_]
        n = d.n_at("H4", T); a = max(0, min(q - 5, n - 60)); l, h = candles(ax, "H4", T, a, n); ax.plot([q - a], [v], "o", mfc="none", color="black", ms=9)
        ax.axhline(v, color="#e07000", ls="--", lw=1.1); ax.plot([n - a], [px], ">", color="black", ms=9); ax.set_xlim(-1, n - a + 8); ax.set_xticks([])
        n5 = d.n_at("M5", T)
        if restored: j = k
        else:                                   # 越えた 4時間足の中
            j = int(np.searchsorted(d.end["M5"], d.end["H4"][k], "left")) if d.end["H4"][k] > d.end["M5"][0] else None
        if j is not None:
            a5 = max(0, j - 70); b5 = min(n5, j + 40); l2, h2 = candles(ax2, "M5", T, a5, b5); ax2.axhline(v, color="#e07000", ls="--", lw=1.1); ax2.axvspan(j - a5 - .5, j - a5 + .5, color="#888", alpha=.25)
        ax2.set_xticks([])
        head = f"{r['向き']}  {r['入る時刻_utc'][:16].replace('T', ' ')} UTC  入る {px:.3f}  線 {v:.3f}"
        if restored:
            ax.set_title(head + "\n4時間足: 線(○の山か谷から)を終値で越えた足は無い → 届いた線に数える", fontsize=10, loc="left")
            ax2.set_title(f"5分足: 灰色の足({str(d.end['M5'][k])[5:16].replace('T', ' ')} UTC)で線の向こうで閉じた。4時間足が閉じる時には戻っている", fontsize=10, loc="left")
        else:
            ax.plot([k - a, k - a], [l[k - a], h[k - a]], color="black", lw=2.5)
            ax.set_title(head + "\n4時間足: 黒いひげの足の終値が線を越えた → 今は数えない", fontsize=10, loc="left"); ax2.set_title("5分足: 越えた4時間足の始めの所", fontsize=10, loc="left")
    fig.suptitle("4時間足の線が「越えられた」は 4時間足の終値で見る(上2つ=届いた線に戻る、下2つ=越えられたまま)。右端より後は描かない", fontsize=12)
    fig.tight_layout(rect=(0, 0, 1, .97)); p = W / "GB_07.png"; fig.savefig(p, dpi=72); print(p, [i for i, _x in sel], p.stat().st_size // 1024, "KB")


# ---------------- 絵 ----------------
def pics():
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt; from matplotlib.patches import Rectangle
    plt.rcParams["font.family"] = "IPAGothic"
    Y = rd("step_gb2_cols.csv.gz").set_index("id"); M = {r["id"]: r for r in main_rows()}; d = G.data(); _p, R = load_pkl("row.pkl"); _p, K = load_pkl("k36.pkl"); rs = np.random.RandomState(20270142)
    use = Y[Y.組.isin(["主"])]
    def pick(m, n=2, key=None):
        got, seen = [], set()
        for i in rs.permutation(m.index.values):
            day = key(i) if key else M[i]["入る時刻_utc"][:7]
            if day not in seen: got.append(i); seen.add(day)
            if len(got) == n: break
        return got
    def candles(ax, tf, T, a):
        n = d.n_at(tf, T); o, h, l, c = (v[a:n].copy() for v in d.arr[tf]); end = d.end[tf][a:n]
        if tf != "M5":                                    # 作りかけの足(入る時刻まで)
            j = d.n_at("M5", d.end[tf][n - 1]); n5 = d.n_at("M5", T)
            if n5 > j: o = np.append(o, d.arr["M5"][0][j]); h = np.append(h, d.arr["M5"][1][j:n5].max()); l = np.append(l, d.arr["M5"][2][j:n5].min()); c = np.append(c, d.arr["M5"][3][n5 - 1]); end = np.append(end, T)
        for k in range(len(c)):
            col = "#c33" if c[k] >= o[k] else "#36c"; ax.plot([k, k], [l[k], h[k]], color=col, lw=.7)
            ax.add_patch(Rectangle((k - .35, min(o[k], c[k])), .7, max(abs(c[k] - o[k]), .002), color=col))
        return end, l, h
    def finish(ax, end, l, h, px, extra, title):
        m = len(end); ax.plot([m - 1], [px], ">", color="black", ms=9); ax.annotate(f"入る {px:.3f}", (m - 1, px), fontsize=9, xytext=(8, -3), textcoords="offset points")
        ys = [l.min(), h.max(), px] + extra; pad = (max(ys) - min(ys)) * .05; ax.set_ylim(min(ys) - pad, max(ys) + pad); ax.set_xlim(-1, m * 1.14 + 2); ax.set_xticks([]); ax.set_title(title, fontsize=10, loc="left")
    side = lambda i: f"{M[i]['向き']}  {M[i]['入る時刻_utc'][:16].replace('T', ' ')} UTC"
    figs = []
    D_ = rd("step_gb_dep.csv.gz").set_index("id")
    # 5: 4時間足・日足の線や戻りの帯に届いたか
    lost = pick(use[(use.K09_前 == OK) & (use.K09_新 == NG)]); daily = pick(use[(use.K09_新 == OK) & use.K09_届いた物_新.str.startswith(BDAY)], key=lambda i: Y.at[i, "K09_届いた物_新"])
    fig, axs = plt.subplots(4, 1, figsize=(12, 17))
    for ax, i in zip(axs, lost + daily):
        r = M[i]; T, sg, px = TS(r), SG(r), float(r["入る値段"]); isd = i in daily; tf = "D" if isd else "H4"
        b = R[i]["d" if isd else "h4"]; w, _t = wave_of(d, tf, T)
        a = max(0, int(np.searchsorted(d.end[tf], np.datetime64(w["start_t"], "ns"), "left")) - 20) if w.get("ok") else d.n_at(tf, T) - 120
        a = max(0, min(a, d.n_at(tf, T) - 60)); end, l, h = candles(ax, tf, T, a); extra = []
        if b["lo"] is not None:
            ax.axhspan(b["lo"], b["hi"], color="#a855f7", alpha=.2); extra += [b["lo"], b["hi"]]
            for nm, t, v in (("流れの始まり", w["start_t"], w["start_px"]), ("流れの端", w["end_t"], w["end_px"])):
                k = int(np.searchsorted(end, np.datetime64(t, "ns"), "left")); ax.plot([k], [v], "s", mfc="none", color="black", ms=8); ax.annotate(nm, (k, v), fontsize=9, xytext=(5, 3), textcoords="offset points"); extra.append(v)
        why = (f"日足の戻りの帯に届いたので「上の足の根拠に届いた」に入る(帯 {b['lo']:.3f}〜{b['hi']:.3f})" if isd else
               "前は「4時間足の戻りの帯に届いた」→ 今は届いていない扱い。理由: " + b["why"])
        if not isd:
            names = [t for t in D_.at[i, "K09_main_届いた物"].split("、") if t]; vals = [v for n, v in R[i]["old_hit"] if n == L4 and R[i]["broken"].get(v, False)]
            if vals and all(t.startswith(L4) for t in names):
                for v in vals: ax.axhline(v, color="#e07000", ls="--", lw=1.2); extra.append(v)
                why = f"前は「4時間足の線(橙の破線 {'・'.join(f'{v:.3f}' for v in vals)})に届いた」→ 今は届いていない扱い\n理由: その線は、できた後に終値で越えられていて、戻って支え・抵抗に変わったとも認められない"
                ax.clear(); k0 = max(0, d.n_at("H4", T) - 130); end, l, h = candles(ax, "H4", T, k0); extra = list(vals)
                for v in vals: ax.axhline(v, color="#e07000", ls="--", lw=1.2)
        finish(ax, end, l, h, px, extra, f"{side(i)}  {JA[tf]}\n{why}")
    fig.suptitle("上の足の線や戻りの帯に届いたか(紫=戻りの帯。右端が入る足。その先は描かない)", fontsize=12); fig.tight_layout(rect=(0, 0, 1, .97)); figs.append(("GB_05", fig, lost + daily))
    # 6: 根拠の帯で反転の足が出たか
    up = pick(use[(use.K40_前 == NG) & (use.K40_新 == OK)]); down = pick(use[(use.K40_前 == OK) & (use.K40_新 == NG)])
    fig, axs = plt.subplots(4, 1, figsize=(12, 17))
    for ax, i in zip(axs, up + down):
        r = M[i]; T, sg, px = TS(r), SG(r), float(r["入る値段"]); q = Y.loc[i]; new = i in up
        t = q.K40_足の時刻 if new else q.K40_前の足の時刻
        n = d.n_at("M5", T); a = max(0, n - 100)
        if t: a = max(0, min(a, int(np.searchsorted(d.end["M5"], np.datetime64(t, "ns"), "left")) - 20))
        end, l, h = candles(ax, "M5", T, a); extra = []
        if new: lo, hi, name = float(q.K40_帯_下), float(q.K40_帯_上), q.K40_帯の名前
        else:
            lo, hi, name = float(D_.at[i, "K40_side2_帯_下"]), float(D_.at[i, "K40_side2_帯_上"]), D_.at[i, "K40_side2_帯の名前"]
        ax.axhspan(lo, hi, color="#ffb300", alpha=.35); extra += [lo, hi]
        if t:
            k = int(np.searchsorted(end, np.datetime64(t, "ns"), "left")); ax.axvspan(k - (3 if new and q.K40_足の分足 == "15分足" else 1) + .5, k + .5, color="#43a047", alpha=.3)
        why = (f"前は無し → 今は「反転の足あり」(緑)。{name}(黄) {lo:.3f}〜{hi:.3f}" if new else f"前は{name}(黄)で反転の足(緑)あり → 今は無し\n" + (f"理由: その線は、できた後に終値で越えられているので今は数えない" if name == L4 else q.K40_理由))
        finish(ax, end, l, h, px, extra, f"{side(i)}  5分足\n{why}")
    fig.suptitle("上の足の根拠の所で反転の足が出たか(右端が入る足。その先は描かない)", fontsize=12); fig.tight_layout(rect=(0, 0, 1, .97)); figs.append(("GB_06", fig, up + down))
    for nm, fg, ids in figs:
        p = W / f"{nm}.png"; fg.savefig(p, dpi=75); plt.close(fg); print(p, ids, p.stat().st_size // 1024, "KB")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] in ("k36", "bars", "row"): {"k36": k36, "bars": bars, "row": row}[a[0]](float(a[1]))
    elif a[0] == "check": check(float(a[1]), *map(int, a[2:]))
    else: {"out": out, "pics": pics, "pics7": pics7, "check9": check9, "cut": cut, "verify": verify, "check_sum": check_sum}[a[0]]()
