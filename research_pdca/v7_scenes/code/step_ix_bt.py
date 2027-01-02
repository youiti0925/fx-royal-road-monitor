"""実験。観測専用 / 売買未使用。形 BT の P1〜P12(IDEA_PLAN / IDEA_SPEC_BY_DESIGNER)。土台 = step_ix_base.py(直さない)。1 番号 1 関数(P1〜P12)。
m = 材料の 1 行(step_ix_bt.csv.gz): s, E, 損切り, 利確, 次の壁, P1_値, P6_値, P7_値。各関数は 土台の 形 か None(作れない)を返す。
本物の場面では形を走らせない。build は入る時までに決まる物(閉じた足だけ)を数えるだけ。勝ち負けは作らない。
こう読んだ(決めに無い所。AI の読み):
 P1 首・三角 = e2 の線の名前に「首」「三角」がある行と c_cf(ウェッジ・型なしは入れない)。目標は今ある型の高さ(step_ba の t4_px)。三角は c_line_px ± height_pips。入る値段を越えていれば作れない。
 P3 次の壁 = step_ef の「今」の一覧(越えていない山谷+日足週足+1円)に step_dw6_k10 の昔の週足の山谷を足し、主の利確より先の一番近い物。
 P6 波の有無・始点・端 = 45項目の表と同じ step_gb5_cols(K31_新が対象外でない行)。前の波 = 端のすぐ前の谷(売りは山)から端まで。
    谷 = 4時間足の山谷(左右5本。read.pivots と同じ決まり)で、始点の足以後・端の足より前・入る時までに決まった一番後の物。無ければ始点。
    戻りの端 = step_bi2_table.pull_back(入る時刻まで)。始点から端の全部の幅は P6_流れ全部。
 P8〜P10 入る時にもう線(押し・戻り)を終値で割っている回は対象外(作れない)。
 P12 8割の値段 = 入る値段 + 0.8×(利確 − 入る値段)(売りも同じ式)。
 P7 4時間足・日足の山谷だけ(週足・1時間足・1円は使わない)。
 P11 帯 = 閉じた 1 時間足 20 本の平均 ± 2 × 標準偏差(ddof=0)。帯が入る値段より先にある間だけ、主の利確と近い方。足が閉じた時に値段がもう帯の外なら次の分で降りる。
 P12 H4 = step_ha の A4(一番長い足踏みの割合)、H6 = A6(進む足÷戻す足)。8 割に触れた分より前に閉じた 1 分足だけ。分からない時・始値がもう主の利確の先の時は移さない。
python3 -B step_ix_bt.py test [手|鏡0|鏡1|後] [番号…](作り物だけ) / build [秒] / out / cut / pics"""
import importlib.util
import pickle
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
import numpy as np
import pandas as pd

CODE = Path(__file__).resolve().parent; HERE = CODE.parent; TAB = HERE / "tables"; ROOT = HERE.parents[1]
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/ixf_bt")
OUT = TAB / "step_ix_bt.csv.gz"
PICS = ROOT / "docs/research/v7_scenes/step_ix"


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


B = _load("ixbase", CODE / "step_ix_base.py")
PIP, EPS = B.PIP, B.EPS
NAMES = [f"P{i}" for i in range(1, 13)]


# ---------------- 入る時に決まる値段(ただの関数) ----------------
def 型の目標(line, height, s):
    return line + s * height


def 次の壁(piv, 利確, yen_over, s):
    """piv = [値段]。yen_over(k) = その 1 円を 24 時間で何回越えたか。主の利確より先の一番近い壁。"""
    k = float(np.floor(利確 + EPS) + 1 if s > 0 else np.ceil(利確 - EPS) - 1)
    while yen_over(k) >= 3: k += s
    L = [p for p in piv if s * (p - 利確) > 5e-4] + [k]
    return round(float(min(L, key=lambda p: s * p)), 3)


def 上の足の壁(walls, E, s):
    """walls = [(値段, 種類)]。4時間足・日足の山谷だけで一番近い物。無ければ None。"""
    L = [p for p, src in walls if src in ("4時間足の山谷", "日足の山谷") and s * (p - E) > 5e-4]
    return None if not L else round(float(min(L, key=lambda p: s * p)), 3)


def 波の目標(戻りの端, 始点, 端, s):
    return round(戻りの端 + s * abs(端 - 始点), 3)


def 波の谷(h, l, s, i0, i1, n, k=5):
    """4時間足の配列。i0 = 始点の足, i1 = 端の足, n = 入る時に閉じている本数。端のすぐ前の谷(売りは山)の値段。無ければ None。"""
    x = np.asarray(l, float) if s > 0 else -np.asarray(h, float)
    for j in range(min(i1, n - k) - 1, max(i0, k) - 1, -1):
        if x[j] < x[j - k:j].min() and x[j] <= x[j + 1:j + k + 1].min(): return float(s * x[j])
    return None


def 八割(E, 利確, 割=0.8):
    return E + 割 * (利確 - E)


def もう割れ(Bx, sc, tf):
    """入る時に閉じている足の最後の終値が、もう押し(売りは戻り)を割っているか。"""
    v = Bx.view(tf, sc.入る時刻)
    if not v.n: return False
    p = v.押し[-1] if sc.s > 0 else v.戻り[-1]
    return bool(sc.s * (v.c[-1] - p) < -EPS)


def 押しの線(h, l, s):
    """閉じた足の配列から、今使える押し安値(売りは戻り高値)。土台の .押し/.戻り と同じ。"""
    v = B._swing_last(l, 1) if s > 0 else B._swing_last(-h, -1)
    return float(v[-1]) if len(v) else float("nan")


def 帯(close, s, k=2.0, n=20):
    if len(close) < n: return None
    w = np.asarray(close[-n:], float)
    return float(w.mean() + s * k * w.std())


# ---------------- 形(1 番号 1 関数) ----------------
def _利確だけ(x):
    return None if x is None or x == "" else B.形(始め=lambda c: c.利確を(x))


def _値(m, k):
    v = m.get(k, "")
    return None if v is None or v == "" or not m["s"] * (float(v) - m["E"]) > EPS else float(v)


def P1(m):
    """利確を型の高さぶん(首・三角だけ)。"""
    return _利確だけ(_値(m, "P1_値"))


def P2(m, 手前=2.0):
    """利確を主の利確の 2 pips 手前。"""
    x = m["利確"] - m["s"] * 手前 * PIP
    return _利確だけ(x if m["s"] * (x - m["E"]) > EPS else None)


def P3(m):
    """利確を次の壁。"""
    return _利確だけ(_値(m, "次の壁"))


def P4(m):
    """半分を主の利確、残りを次の壁。"""
    x = _値(m, "次の壁")
    return _利確だけ(None if x is None else [(m["利確"], 0.5), (x, None)])


def P5(m, 割合=0.5):
    """損切り幅 1 つ分で半分、残りは主の利確。主の利確が 1 倍より手前なら主のまま。"""
    s = m["s"]; one = m["E"] + s * abs(m["E"] - m["損切り"])
    return _利確だけ([(one, 割合), (m["利確"], None)] if s * (m["利確"] - one) > EPS else m["利確"])


def P6(m):
    """利確を前の波と同じ幅。"""
    return _利確だけ(_値(m, "P6_値"))


def P7(m):
    """利確を 4 時間足・日足の山谷だけに。"""
    return _利確だけ(_値(m, "P7_値"))


def _押し割れ(m, n, tf, 利確を残す=False, 余り=0.0):
    if m.get(f"P{n}_入る時もう割れ") == "○": return None        # 入る時にもう割っている回は対象外
    def start(c):
        if not 利確を残す: c.利確を(None)

    def f(c):
        v = c.足(tf)
        if not v.n: return
        p = v.押し[-1] if c.s > 0 else v.戻り[-1]
        if c.s * (v.c[-1] - p) < -余り - EPS: c.降りる(理由=f"押し{tf}")
    return B.形(始め=start, 判断={tf: f})


def P8(m, **kw):
    """利確を置かず、5 分足の押しを終値で割るまで。"""
    return _押し割れ(m, 8, 5, **kw)


def P9(m, **kw):
    """利確を置かず、1 時間足の押しを終値で割るまで。"""
    return _押し割れ(m, 9, 60, **kw)


def P10(m, **kw):
    """利確を置かず、4 時間足の押しを終値で割るまで。"""
    return _押し割れ(m, 10, 240, **kw)


def P11(m, k=2.0):
    """1 時間足 20 本 2σ の入る向きの線で利確。主の利確が近ければそこ。"""
    tp = m["利確"]

    def upd(c):
        b = 帯(c.足(60).c, c.s, k)
        if b is None or not c.s * (b - c.入る値段) > EPS or c.s * (b - tp) >= 0:
            c.利確を(tp); return
        if c.今 > c.入る時刻 and c.s * (c.今の値段() - b) >= -EPS:
            c.利確を(tp); c.降りる(理由="帯の外"); return
        c.利確を(b)
    return B.形(始め=upd, 判断={60: upd})


def 勢い(c):
    """-> (H4, H6)。分からなければ None。入ってから今までに閉じた 1 分足だけ。step_ha の A4・A6 と同じ決まり。"""
    v = c.足(1); n = v.n; minute = np.timedelta64(1, "m")
    t = v.start[:n]; k0 = int(np.searchsorted(t, c.入る時刻)); i = n - 1
    if i < k0 or (np.diff(t[k0:n]) > 60 * minute).any(): return None, None
    T = c.入る時刻; tau = t[i] + minute; dur = int((tau - T) / minute)
    close = c.B.p["BidClose" if c.s > 0 else "AskClose"][:n]           # 出る側の終値(買い Bid・売り Ask)
    edge = c.s * c.入る値段; ups = []
    for j in range(k0, n):
        if c.s * close[j] > edge + 1e-9: edge = c.s * close[j]; ups.append(int((t[j] + minute - T) / minute))
    h4 = None
    if dur >= 5 and dur - (i - k0 + 1) <= 10: h4 = round(float(np.diff([0] + ups + [dur]).max()) / dur, 3)
    if dur > 30:
        k = i; j = int(np.searchsorted(t, t[k] - 30 * minute, "right")) - 1
        if j < 0 or (t[k] - 30 * minute - t[j]) > 3 * minute or k - j < 24: return h4, None
    else:
        j, k = k0 - 1, i
        if j < 0 or k - j < 5 or t[k0] - t[j] > 3 * minute: return h4, None
    body = c.s * (v.c[j + 1:k + 1] - v.o[j + 1:k + 1]); up, dn = body[body > 1e-9], -body[body < -1e-9]
    h6 = round(float(up.mean() / dn.mean()), 3) if len(up) >= 2 and len(dn) >= 2 else None
    return h4, h6


def P12(m, h4_max=0.3, h6_min=1.0, 割=0.8):
    """主の利確の 8 割で勢いがあれば、利確を次の壁へ。"""
    nxt = _値(m, "次の壁"); s, E, tp = m["s"], m["E"], m["利確"]
    if nxt is None: return None

    def hit(c):
        if c.s * (c.B.side(c.s)[0][c.k] - tp) >= 0: return        # 始値がもう主の利確の先(指値は主の値段で約定)
        h4, h6 = 勢い(c); c.状態["勢い"] = (h4, h6)
        if h4 is not None and h6 is not None and h4 < h4_max and h6 > h6_min: c.利確を(nxt)
    return B.形(始め=lambda c: c.触れたら(八割(E, tp, 割), hit))


# ---------------- 材料(本物。入る時までに決まる物だけ) ----------------
def rd(f):
    return pd.read_csv(TAB / f, comment="#", dtype=str, keep_default_na=False)


def main_rows():
    M = rd("step_dw7_main.csv.gz"); M = M[M["組_合わせ"] == "主"]
    assert len(M) == 1693 and M["入る時刻_utc"].max() < "2024-02-01"
    return M.to_dict("records")


def _env():
    F = _load("ixbt_ef", CODE / "step_ef.py")
    m1, _c, d = F.A.load(); assert str(m1.t.max()) < "2024-02-01"
    return dict(F=F, d=d, PB=_load("ixbt_bi2", CODE / "step_bi2_table.py"), K10=_load("ixbt_k10", CODE / "step_dw6_k10.py"),     # K10: 200 本より昔の週足の壁(主の利確にも足してある。手順 FE)
                ev=rd("step_bn_events.csv.gz").set_index("id"), gb5=rd("step_gb5_cols.csv.gz").set_index("id"), bl=rd("step_bl_tri.csv.gz").set_index("id"),
                ba=pd.concat([rd(f"step_ba_{x}.csv.gz") for x in ("halfyear", "2y_extra")]).set_index("id"))


def one(env, d, r):
    F, PB, K10, ev, gb5, ba, bl = (env[k] for k in ("F", "PB", "K10", "ev", "gb5", "ba", "bl"))
    Y, REAL = F.Y, F.REAL; i = r["id"]
    s = 1 if r["向き"] == "買い" else -1; T = np.datetime64(r["入る時刻_utc"], "ns")
    E, stop, tp = float(r["入る値段"]), float(r["損切り"]), float(r["利確"])
    o = dict(id=i, 形=r["形"], 向き=r["向き"], 入る時刻_utc=r["入る時刻_utc"], s=s, E=E, 損切り=stop, 利確=tp)
    Y.A.crossings = lambda *_a: 0
    try: W = Y.walls(d, T, s, E)
    finally: Y.A.crossings = REAL
    piv = [p for p, src in W if src != "1円のキリ番"]
    old = [round(p, 3) for p, _q in K10.old_weeks(Y, d, T, s, E)]
    o["次の壁_昔の週足なし"] = 次の壁(piv, tp, lambda x: REAL(d, T, x), s); piv += old
    k = float(np.floor(E + EPS) + 1 if s > 0 else np.ceil(E - EPS) - 1)
    while REAL(d, T, k) >= 3: k += s
    o["主の利確_作り直し"] = round(float(min(piv + [k], key=lambda x: s * x)), 3)
    o["次の壁"] = 次の壁(piv, tp, lambda x: REAL(d, T, x), s)
    x = 上の足の壁(W, E, s); o["P7_値"] = "" if x is None else x
    # P1
    o.update(P1_値="", P1_対象="×", P1_線="")
    if r["形"] == "c_cf":
        y = bl.loc[i.replace("_cf", "")]; o.update(P1_対象="○", P1_線=y["name"], P1_値=round(型の目標(float(y.c_line_px), float(y.height_pips) * PIP, s), 3))
    else:
        name = ev.line_name[i]; o["P1_線"] = name
        if "首" in name or "三角" in name:
            q = ba.loc[i]; assert (q.side == r["向き"]) and q.t4_px != "", i
            o.update(P1_対象="○", P1_値=round(float(q.t4_px), 3), P1_作り直し差pips=round(100 * (型の目標(float(q.line_now), float(q.t4_height_pips) * PIP, s) - float(q.t4_px)), 1))
    # P6
    g = gb5.loc[i]; assert g.入る時刻_utc == r["入る時刻_utc"] and g.向き == r["向き"], i
    o.update(P6_始点="", P6_端="", P6_谷="", P6_谷の時刻="", P6_谷が無く始点="", P6_戻りの端="", P6_値="", P6_流れ全部="")
    if g.K31_新 != "対象外" and g.K31_波の始まりの値段 != "":
        st, end = g.K31_波の始まりの時刻, g.K31_波の終わりの時刻; assert np.datetime64(st, "ns") <= np.datetime64(end, "ns") <= T, (i, st, end)
        a, b = float(g.K31_波の始まりの値段), float(g.K31_波の終わりの値段); pb = PB.pull_back(d, T, dict(dir=s, end_t=end))
        e4 = d.end["H4"]; _o, h4, l4, _c4 = d.arr["H4"]
        i0, i1 = (int(np.searchsorted(e4, np.datetime64(x, "ns"), "left")) for x in (st, end))
        t = 波の谷(h4, l4, s, i0, i1, d.n_at("H4", T)); 谷 = a if t is None else t
        if t is not None:
            j = [j for j in range(i0, i1) if (l4 if s > 0 else h4)[j] == t][-1]; o["P6_谷の時刻"] = str(e4[j])[:16]
        assert s * (b - 谷) > 0, (i, 谷, b)
        o.update(P6_始点=a, P6_端=b, P6_谷=round(谷, 3), P6_谷が無く始点="○" if t is None else "×", P6_戻りの端=round(pb, 3),
                 P6_値=波の目標(pb, 谷, b, s), P6_流れ全部=波の目標(pb, a, b, s))
    # 降り方の線(入る時)
    for nm, tf in (("P8", "M5"), ("P9", "H1"), ("P10", "H4")):
        n = d.n_at(tf, T); _o, h, l, _c2 = d.arr[tf]; a = max(0, n - 2000)
        v = 押しの線(h[a:n], l[a:n], s); o[f"{nm}_入る時の線"] = "" if not np.isfinite(v) else round(v, 3)
        o[f"{nm}_入る時もう割れ"] = "○" if np.isfinite(v) and s * (d.arr[tf][3][n - 1] - v) < -EPS else "×"
    n = d.n_at("H1", T); b = 帯(d.arr["H1"][3][:n], s); o["P11_帯"] = round(b, 3)
    return o


def build(budget):
    t0 = time.time(); p = WORK / "build.pkl"; got = pickle.loads(p.read_bytes()) if p.exists() else {}; env = _env()
    for r in main_rows():
        if r["id"] in got: continue
        if time.time() - t0 > budget: break
        got[r["id"]] = one(env, env["d"], r)
    p.write_bytes(pickle.dumps(got)); print("済み", len(got), "/ 1693", f"{time.time() - t0:.0f}秒")


def cut(count=200):
    """後の足を消した d で材料を作り直して、同じかを見る(本物。勝ち負けは無い)。"""
    got = pickle.loads((WORK / "build.pkl").read_bytes()); env = _env(); rows = {r["id"]: r for r in main_rows()}
    rng = np.random.RandomState(20270103); ids = sorted(rows); pick = list(rng.choice(ids, count, replace=False))
    for col in ("P1_値", "P6_値", "P6_谷の時刻"):
        pick += list(rng.choice([i for i in ids if got[i][col] != "" and i not in pick], 20, replace=False))
    t0 = time.time(); bad = []; n = 0
    for i in pick:
        if time.time() - t0 > 40: break
        T = np.datetime64(rows[i]["入る時刻_utc"], "ns"); dc = env["F"].V.cut_d(env["d"], T)
        assert all(dc.end[tf][-1] <= T for tf in ("M5", "H1", "H4", "D", "W"))
        o = one(env, dc, rows[i]); n += 1
        diff = [k for k, v in o.items() if str(v) != str(got[i][k])]
        if diff: bad.append((i, diff))
    print("後の足を消して作り直し", n, "/", len(pick), "行で違い", len(bad), bad[:5])


def 利確たち(m, n):
    """入る時に置く利確の値段の一覧(作れなければ None)。形そのものは走らせない。"""
    class C:
        s, 入る値段, 入る時刻, 今 = m["s"], m["E"], 0, 0

        def __init__(self): self.tp, self.state = [(m["利確"], None)], {}

        def 利確を(self, x): self.tp = [] if x is None else [(x, None)] if np.isscalar(x) else list(x)

        def 足(self, tf):
            class V: pass
            v = V(); v.c = np.asarray(m["_h1c"]); return v
    f = {f"P{i}": globals()[f"P{i}"] for i in range(1, 13)}[n](m)
    if f is None: return None
    c = C()
    if n in ("P8", "P9", "P10"): return []
    if n == "P12": return [(m["利確"], None)]
    f.始め(c); return c.tp


def 前を残す(X):
    """前の表と答えが違う列・無くなった列は、前の答えを `_前` の名前で残す(IDEA_PLAN 直し 1)。"""
    import io
    if not OUT.exists(): return X
    old = pd.read_csv(OUT, comment="#", dtype=str, keep_default_na=False)
    new = pd.read_csv(io.StringIO(X.to_csv(index=False)), dtype=str, keep_default_na=False)
    assert list(old.id) == list(new.id)
    add = {}
    for c in old.columns:
        if c.endswith("_前"): add[c] = old[c]
        elif c + "_前" in old.columns: continue
        elif c not in new.columns or (old[c] != new[c]).any(): add[c + "_前"] = old[c]
    return pd.concat([X.reset_index(drop=True), pd.DataFrame(add)], axis=1)


def out():
    got = pickle.loads((WORK / "build.pkl").read_bytes()); rows = main_rows(); assert len(got) == 1693
    F = _load("ixbt_ef", CODE / "step_ef.py"); m1, _c, d = F.A.load()
    X = []
    for r in rows:
        o = dict(got[r["id"]]); s, E, tp, stop = o["s"], o["E"], o["利確"], o["損切り"]; risk = s * (E - stop)
        T = np.datetime64(o["入る時刻_utc"], "ns"); n = d.n_at("H1", T)
        m = dict(o, _h1c=d.arr["H1"][3][max(0, n - 20):n])
        for nm in NAMES:
            if nm in ("P8", "P9", "P10"): o[f"{nm}_作れる"] = "×" if o[f"{nm}_入る時もう割れ"] == "○" else "○"; continue
            L = 利確たち(m, nm)
            if L is None: o[f"{nm}_作れる"] = "×"; continue
            o[f"{nm}_作れる"] = "○"
            if nm == "P12": continue
            far = max((p for p, _f in L), key=lambda p: s * p); near = min((p for p, _f in L), key=lambda p: s * p)
            o[f"{nm}_利確"] = round(far, 3)
            if nm in ("P4", "P5"): o[f"{nm}_手前の利確"] = round(near, 3)
            o[f"{nm}_主との差pips"] = round(100 * s * (far - tp), 1)
            o[f"{nm}_倍率"] = round(s * (far - E) / risk, 2); o[f"{nm}_2倍未満"] = "○" if s * (far - E) < 2 * risk - 1e-9 else "×"
            if nm == "P11": o["P11_主より近い帯"] = "○" if s * (far - tp) < -EPS else "×"
        o["P12_8割の値段"] = round(八割(E, tp), 4); o["P12_移し先"] = o["次の壁"]
        for nm in ("P8", "P9", "P10"):
            v = o[f"{nm}_入る時の線"]; o[f"{nm}_線まで_pips"] = "" if v == "" else round(100 * s * (E - v), 1)
            o[f"{nm}_損切りより先に効かない"] = "" if v == "" else ("○" if s * (v - stop) <= 0 else "×")
        X.append(o)
    X = pd.DataFrame(X).drop(columns=["s", "E"])
    X.insert(5, "入る値段", [r["入る値段"] for r in rows])
    print("次の壁が昔の週足で変わる行", int((abs(X.次の壁 - X.次の壁_昔の週足なし) > 5e-4).sum()))
    head = "# 実験。観測専用 / 売買未使用。形 BT の P1〜P12 の、入る時に決まる値段。勝ち負けは無い。作り方 code/step_ix_bt.py。\n"
    import gzip, io
    X = 前を残す(X)
    OUT.write_bytes(gzip.compress((head + X.to_csv(index=False)).encode(), mtime=0))
    print("行", len(X), "主の利確の作り直しが違う", int((abs(X.主の利確_作り直し - X.利確) > 5e-4).sum()))
    print("P1 対象", int((X.P1_対象 == "○").sum()), "型の目標の作り直し差 最大pips", float(pd.to_numeric(X.P1_作り直し差pips, errors="coerce").abs().max()), "三角", int((X.形 == "c_cf").sum()),
          "ウェッジ等(入れない)", int(X.P1_線.str.contains("型の線").sum() - (X.P1_線.str.contains("型の線") & (X.P1_対象 == "○")).sum()))
    p6 = X[X.P6_始点.astype(str) != ""]
    print("P6 波あり", len(p6), "谷が無く始点", int((p6.P6_谷が無く始点 == "○").sum()), "谷が始点と違う値段", int((abs(p6.P6_谷.astype(float) - p6.P6_始点.astype(float)) > 5e-4).sum()))
    for nm in NAMES:
        if nm in ("P8", "P9", "P10"):
            v = pd.to_numeric(X[f"{nm}_線まで_pips"], errors="coerce")
            print(nm, "線あり", int(v.notna().sum()), "入る値段から線まで pips の分位", np.round(v.quantile([0, .25, .5, .75, 1]).values, 1).tolist(), "入る時もう割れ(対象外)", int((X[f"{nm}_入る時もう割れ"] == "○").sum()),
                  "線が損切りより外", int((X[f"{nm}_損切りより先に効かない"] == "○").sum()))
            continue
        ok = X[X[f"{nm}_作れる"] == "○"]
        if nm == "P12": print(nm, "作れる", len(ok)); continue
        v = ok[f"{nm}_主との差pips"].astype(float)
        print(nm, "作れる", len(ok), "遠い", int((v > .05).sum()), "同じ", int((v.abs() <= .05).sum()), "近い", int((v < -.05).sum()), "差pips分位", np.round(v.quantile([0, .25, .5, .75, 1]).values, 1).tolist(),
              "2倍未満", int((ok[f"{nm}_2倍未満"] == "○").sum()), *(["帯が主より近い", int((ok.P11_主より近い帯 == "○").sum())] if nm == "P11" else []))
    half = X.P5_手前の利確.astype(float) != X.P5_利確.astype(float)
    print("P5 半分が 1 倍で置ける", int(half.sum()))


# ---------------- 絵(本物の主 4 場面。入る前の足と値段だけ) ----------------
def pics():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    from matplotlib.patches import Rectangle
    gate = _load("ixbt_gate", ROOT / "scripts/picture_gate.py")
    font_manager.fontManager.addfont("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf")
    plt.rcParams.update({"font.family": ["DejaVu Sans", "IPAGothic"], "axes.unicode_minus": False, "font.size": 9})
    X = pd.read_csv(OUT, comment="#"); F = _load("ixbt_ef", CODE / "step_ef.py"); _m1, _c, d = F.A.load()
    full = X[(X.P1_対象 == "○") & (X.P1_作れる == "○") & (X.P6_作れる == "○") & (X.P7_作れる == "○")]
    rng = np.random.RandomState(20270102)
    picks = []
    for cond in (full.向き == "買い", full.向き == "売り"): picks += list(rng.choice(full[cond & (full.形 == "e2")].id.values, 1))
    rest = X[(X.P1_対象 == "○") & (X.P1_作れる == "○") & (X.形 == "c_cf")]; picks += list(rng.choice(rest.id.values, 1))
    rest = X[(X.P1_対象 == "×") & (X.P11_主より近い帯 == "○") & (X.P6_作れる == "○")]; picks += list(rng.choice(rest.id.values, 1))
    fig, axes = plt.subplots(2, 2, figsize=(15, 10), dpi=80)
    for ax, i in zip(axes.ravel(), picks):
        r = X.set_index("id").loc[i]; s = 1 if r.向き == "買い" else -1; E = float(r.入る値段); T = np.datetime64(r.入る時刻_utc, "ns")
        n = d.n_at("M5", T); a = n - 96; o, h, l, c = (v[a:n] for v in d.arr["M5"]); end = d.end["M5"][a:n]
        for j in range(len(c)):
            col = "green" if c[j] >= o[j] else "red"
            ax.plot([j, j], [l[j], h[j]], color=col, lw=.8); ax.add_patch(Rectangle((j - .35, min(o[j], c[j])), .7, max(abs(c[j] - o[j]), .002), color=col))
        L = [("入るならここ", E, "black", "-"), ("損切りならここ", r.損切り, "red", "-"), ("利確ならここ(主)", r.利確, "green", "-"), ("P1 型の高さ", r.get("P1_利確"), "purple", "--"),
             ("P2 2pips手前", r.get("P2_利確"), "olive", ":"), ("P3/P4/P12 次の壁", r.get("P3_利確"), "blue", "--"), ("P5 半分(1倍)", r.get("P5_手前の利確"), "darkorange", ":"),
             ("P6 前の波の幅", r.get("P6_利確"), "brown", "-."), ("P7 4H・日足の壁", r.get("P7_利確"), "teal", "-."), ("P11 帯(入る時)", r.get("P11_利確"), "magenta", ":"),
             ("P8 5分の押し", r.P8_入る時の線, "gray", "--"), ("P9 1Hの押し", r.P9_入る時の線, "dimgray", "-."), ("P10 4Hの押し", r.P10_入る時の線, "silver", "-")]
        broken = [f"P{n}" for n in (8, 9, 10) if r[f"P{n}_入る時もう割れ"] == "○"]
        L = [x for x in L if x[0].split()[0] not in broken]
        L = [(nm, float(v), col, ls) for nm, v, col, ls in L if pd.notna(v) and str(v) != ""]
        core = [v for _n, v, _c3, _l in L[:3]] + [l.min(), h.max()]; span = max(core) - min(core)
        lo, hi = min(core) - .5 * span, max(core) + .5 * span
        off = []
        for nm, v, col, ls in L:
            if lo <= v <= hi: ax.axhline(v, color=col, ls=ls, lw=1.2, label=f"{nm} {v:.3f}")
            else: off.append(f"{nm} {v:.3f}({100 * s * (v - E):+.0f}pips)")
        ax.set_ylim(lo, hi); ax.set_xlim(-1, 100); ax.axvline(len(c) - .5, color="k", lw=.6)
        ax.legend(fontsize=7, loc="center left", bbox_to_anchor=(1.0, .5), frameon=False)
        jst = pd.DatetimeIndex(end) + pd.Timedelta("9h"); idx = list(range(0, len(c), 24))
        ax.set_xticks(idx); ax.set_xticklabels([jst[j].strftime("%m/%d %H:%M") for j in idx], fontsize=8)
        when = (pd.Timestamp(T) + pd.Timedelta("9h")).strftime("%Y-%m-%d %H:%M")
        ax.set_title(f"{i} {r.向き} {when}(日本時間) {r.P1_線}\n{gate.headline(s, E, float(r.損切り), float(r.利確))}" + (f"\n入る時にもう割っていて対象外: {'・'.join(broken)}" if broken else "") + ("\n絵の外: " + "\n".join(" / ".join(off[k:k + 2]) for k in range(0, len(off), 2)) if off else ""), fontsize=9)
    fig.suptitle("形 BT:利確を変える案の値段(入る時に決まる物だけ。入った後は描かない)。" + gate.NOTICE + "。5 分足、緑=上げ・赤=下げ", fontsize=11)
    fig.tight_layout(); PICS.mkdir(parents=True, exist_ok=True)
    p = PICS / "IX_BT_01.png"
    while p.exists(): p = p.with_name(p.stem.split("_v")[0] + f"_v{int(p.stem.split('_v')[1]) + 1 if '_v' in p.stem else 2}.png")
    fig.savefig(p); print(p, p.stat().st_size, picks)


# ---------------- 確かめ(作り物だけ) ----------------
def bars(rows, start="2001-03-05 22:00", tf=1, hole_after=None):
    """rows = [(o,h,l,c)] (Bid)。tf 分の足 1 本 = 最初の 1 分が o,h,l,c、残りは c で平ら。Ask = Bid + 0.01。hole_after 本目の後に 5 日の穴。"""
    t, R = [], []
    base = pd.Timestamp(start)
    for j, (o, h, l, c) in enumerate(rows):
        t0 = base + pd.Timedelta(minutes=tf * j) + (pd.Timedelta("5D") if hole_after is not None and j > hole_after else pd.Timedelta(0))
        for q in range(tf):
            t.append(t0 + pd.Timedelta(minutes=q)); R.append((o, h, l, c) if q == 0 else (c, c, c, c))
    d = {"t": t}
    for j, k in enumerate(("Open", "High", "Low", "Close")):
        d["Bid" + k] = [r[j] for r in R]; d["Ask" + k] = [round(r[j] + .01, 3) for r in R]
    return B.足(pd.DataFrame(d))


def M(**kw):
    return dict(s=1, E=100.0, 損切り=99.9, 利確=100.2, 次の壁=100.5, P1_値=100.3, P6_値=100.35, P7_値=100.4) | kw


FLAT = (100.0, 100.02, 99.99, 100.01)


def _price_cases(target_R, target):
    """利確が target の形の例: 普通 / 窓で先 / 窓で損切りの先 / 同じ 1 分に両方 / データの穴。"""
    up = round(target + .02, 3)
    return [([FLAT, (100.01, up, 100.0, 100.1)], None, (target_R, 1)),
            ([FLAT, (up + .05, up + .08, up + .04, up + .06)], None, (target_R, 1)),
            ([FLAT, (99.7, 99.72, 99.6, 99.65)], None, (-3.0, 1)),
            ([FLAT, (100.0, up, 99.85, 100.0)], None, (-1.0, 1)),
            ([FLAT, FLAT, (100.01, up, 100.0, 100.1)], 1, ("穴", target_R, 2))]          # データの穴をまたぐ回は次の足で続ける


def 例_値段(form_of, n):
    """-> [(足, m, 形, 入る足, 答え)]"""
    m = M(); goal = dict(P1=(3.0, 100.3), P2=(1.8, 100.18), P3=(5.0, 100.5), P6=(3.5, 100.35), P7=(4.0, 100.4))
    out = []
    if n in goal:
        for rows, hole, ans in _price_cases(*goal[n]):
            out.append((bars(rows, hole_after=hole), m, form_of(m), 0, ans))
    if n in ("P4", "P5"):
        a, b = (100.2, 100.5) if n == "P4" else (100.1, 100.2)
        Ra, Rb = (a - 100) / .1, (b - 100) / .1
        both = round(.5 * Ra + .5 * Rb, 6)
        cases = [([FLAT, (100.01, a + .01, 100.0, a), (a, b + .01, a - .01, b)], None, (both, 2)),
                 ([FLAT, (b + .1, b + .12, b + .05, b + .1)], None, (both, 1)),
                 ([FLAT, (100.01, a + .01, 100.0, a), (99.7, 99.72, 99.6, 99.65)], None, (round(.5 * Ra - 1.5, 6), 2)),
                 ([FLAT, (100.0, b + .1, 99.85, 100.0)], None, (-1.0, 1)),
                 ([FLAT, FLAT, (100.01, b + .01, 100.0, b)], 1, ("穴", both, 2))]
        out += [(bars(rows, hole_after=h), m, form_of(m), 0, ans) for rows, h, ans in cases]
    return out


def 例_押し(form_of, tf):
    m = M(利確=100.2)
    hist = [(100.0, 100.01, 99.99, 100.0), (100.0, 100.01, 99.97, 99.98), (99.98, 99.99, 99.95, 99.97), (99.97, 99.99, 99.97, 99.98), (99.98, 100.01, 99.98, 100.0)]
    b5 = (100.0, 100.03, 99.99, 100.02); b6 = (100.02, 100.03, 99.94, 99.96); b7 = (99.96, 99.97, 99.92, 99.93)
    at = 5 * tf
    cases = [([b5, b6, b7, (99.92, 99.93, 99.91, 99.92)], (-0.8, 8 * tf)),                       # 終値 99.93 < 押し 99.95 → 次の足の始値
             ([b5, b6, b7, (99.80, 99.82, 99.78, 99.80)], (-2.0, 8 * tf)),                       # 窓: 始値が損切りの先
             ([b5, (100.02, 100.5, 99.85, 100.4)], (-1.0, 6 * tf)),                              # 同じ 1 分に上も下も → 損切り
             ([b5, b6, (99.96, 100.6, 99.955, 100.5), (100.5, 100.52, 99.96, 99.97), (99.97, 99.98, 99.93, 99.94), (99.93, 99.94, 99.92, 99.93), (99.93, 99.94, 99.92, 99.93)], (-0.7, 11 * tf))]  # 利確を越えても持つ。押しが 99.94 に上がった後、終値 99.93 で降りる
    out = [(bars(hist + rows, tf=tf), m, form_of(m), at, ans) for rows, ans in cases]
    out.append((bars(hist + [b5, b6, b7, (99.92, 99.93, 99.91, 99.92)], tf=tf, hole_after=6), m, form_of(m), at, ("穴", -0.8, 8 * tf)))
    # 入る時にもう割れている → 対象外(押し 99.95、直前の終値 99.94)
    broken = hist + [(100.0, 100.01, 99.99, 100.0), (100.0, 100.0, 99.93, 99.94)]
    Bx = bars(broken + [b5, b6], tf=tf); at2 = 7 * tf; n = {5: 8, 60: 9, 240: 10}[tf]
    m2 = m | {f"P{n}_入る時もう割れ": "○" if もう割れ(Bx, B.場面(1, Bx.t[at2], m["E"], m["損切り"], m["利確"]), tf) else "×"}
    out.append((Bx, m2, form_of(m2), at2, "対象外"))
    return out


def 例_帯(form_of):
    def hist(a, b): return [((a, a + .005, a - .005, a) if j % 2 else (b, b + .005, b - .005, b)) for j in range(20)]
    up = hist(99.98, 100.02); low = hist(99.88, 99.92)              # 帯の上 = 100.04 / 99.94
    m = M(); at = 20 * 60; out = []
    cases = [(up, [(100.0, 100.05, 99.99, 100.02)], (0.4, at)), (up, [FLAT, (100.3, 100.32, 100.28, 100.3)], None),
             (up, [(100.0, 100.06, 99.85, 100.0)], (-1.0, at)), (low, [(100.0, 100.05, 99.99, 100.02), (100.02, 100.25, 100.0, 100.2)], (2.0, at + 60))]
    for h, rows, ans in cases:
        if ans is None: ans = (0.387301, at + 60)   # 1 本目(終値 100.01)が閉じると帯は平均 99.9995 + 2×0.019615 = 100.03873。窓で先に開いても帯の値段
        out.append((bars(h + rows, tf=60), m, form_of(m), at, ans))
    # 帯が下がって値段がもう外: 大きく散った 20 本(帯は遠い)の後、狭い足が続き、閉じた時に帯が値段より下 → 次の分の始値
    wide = [((99.0, 99.01, 98.99, 99.0) if j % 2 else (100.8, 100.81, 100.79, 100.8)) for j in range(2)] + [(100.0, 100.01, 99.99, 100.0)] * 17 + [(100.0, 100.01, 99.99, 100.0)]
    rows = [(100.0, 100.16, 99.99, 100.15), (100.15, 100.16, 100.14, 100.15), (100.15, 100.16, 100.14, 100.15)]
    Bx = bars(wide + rows, tf=60); closes = Bx.frame(60).a["c"]
    k = next(j for j in range(20, len(closes)) if 100.0 < 帯(closes[:j + 1], 1) <= closes[j])
    out.append((Bx, m, form_of(m), at, (1.5, (k + 1) * 60)))
    # 穴をまたぐ: 1 本目の後の帯 100.03873、2 本目の後(終値 100.01, 100.01 が入る)の帯 100.001 + 2×0.019209 = 100.03942 を 3 本目の高値が越える
    out.append((bars(up + [FLAT, FLAT, (100.0, 100.05, 99.99, 100.02)], tf=60, hole_after=20), m, form_of(m), at, ("穴", 0.394188, 22 * 60)))
    return out


def _path(closes, start=100.0):
    rows = []; p = start
    for c in closes:
        rows.append((p, round(max(p, c) + .001, 3), round(min(p, c) - .001, 3), c)); p = c
    return rows


def 例_勢い(form_of):
    m = M(次の壁=100.4); pre = (100.0, 100.001, 99.999, 100.0)
    fast = _path([100.02, 100.015, 100.04, 100.035, 100.06, 100.08, 100.10, 100.12])
    slow = _path([100.02, 100.015, 100.015, 100.015, 100.015, 100.04, 100.035, 100.12])      # 足踏み 4/8
    weak = _path([100.08, 100.02, 100.09, 100.03, 100.10, 100.11, 100.12, 100.13])          # 戻す足が大きい
    touch = (100.12, 100.17, 100.11, 100.16); go = (100.16, 100.45, 100.15, 100.4)
    cases = [(fast, [touch, go], (4.0, 10)), (slow, [touch, go], (2.0, 10)), (weak, [touch, go], (2.0, 10)),
             (fast, [(100.25, 100.45, 100.24, 100.4)], (2.0, 9)),                               # 窓: 始値がもう主の利確の先
             (fast, [(100.12, 100.45, 99.85, 100.0)], (-1.0, 9)),                               # 同じ 1 分に両方
             (fast[:3], [touch, go], (2.0, 5))]                                                 # 短すぎて分からない
    out = [(bars([pre] + a + b), m, form_of(m), 1, ans) for a, b, ans in cases]
    out.append((bars([pre] + fast + [touch, go], hole_after=4), m, form_of(m), 1, ("穴", 2.0, 10)))    # 間が空くと勢いは分からない → 移さず主の利確
    return out


def 例(n, form_of=None):
    form_of = form_of or globals()[n]
    if n in ("P1", "P2", "P3", "P4", "P5", "P6", "P7"): return 例_値段(form_of, n)
    if n in ("P8", "P9", "P10"): return 例_押し(form_of, dict(P8=5, P9=60, P10=240)[n])
    return 例_帯(form_of) if n == "P11" else 例_勢い(form_of)


値段の名 = ("E", "損切り", "利確", "次の壁", "P1_値", "P6_値", "P7_値")


def 売りの例(ex, form_of):
    """手の例を上下に逆にする(値段 p -> 2×入る値段 − p、Bid と Ask を入れ替え、向きも逆)。答えは同じ。"""
    Bx, m, _f, at, ans = ex
    Bx2, _sc, A = B.mirror(Bx, B.場面(m["s"], Bx.t[at], m["E"], m["損切り"], m["利確"]), 図を保つ=True)
    m2 = dict(m, s=-m["s"], **{k: round(2 * A - m[k], 6) for k in 値段の名})
    return Bx2, m2, form_of(m2), at, ans


def _違い(n, form_of=None):
    """-> 違う例の一覧。買いの手の例と、それを逆にした売りの手の例。"""
    bad = []; f = form_of or globals()[n]
    for j, ex in enumerate(例(n, f)):
        for side, (Bx, m, form, at, ans) in (("買い", ex), ("売り", 売りの例(ex, f))):
            if ans == "対象外":
                if form is not None: bad.append((j, side, "形ができた", ans))
                continue
            if form is None: bad.append((j, side, "対象外", ans)); continue
            sc = B.場面(m["s"], Bx.t[at], m["E"], m["損切り"], m["利確"]); r = B.走らせる(Bx, sc, form)
            got = None if r["R"] is None else round(r["R"], 6), (r["部分"][-1]["足"] if r["部分"] else None)
            want = ans[1:] if ans[0] == "穴" else ans
            ok = got[1] == want[1] and got[0] is not None and abs(got[0] - want[0]) < 2e-6 and r["穴"] == (ans[0] == "穴")
            if ans[0] == "穴": ok = ok and r["R_穴抜き"] is None
            if not ok: bad.append((j, side, got, r["穴"], ans))
    return bad


def 間違い():
    """わざと間違えた作り -> 手の例で落ちなければならない。{番号: {名: 形を作る関数}}"""
    rev = lambda f, k: (lambda m: f(dict(m, **{k: 2 * m["E"] - m[k]}) if False else dict(m, **{k: 型の目標(m["E"], m[k] - m["E"], -1)})))

    def wrong_push(tf, ahead):
        def form_of(m):
            def f(c):
                v = c.足(tf)
                if not v.n: return
                if ahead:                                   # 先の足を見る
                    a = c.B.frame(tf).a; j = min(v.n, len(a["c"]) - 1); close = a["c"][j]
                else: close = v.c[-1]
                p = v.押し[-1] if (c.s > 0) == ahead else v.戻り[-1]
                if c.s * (close - p) < -EPS: c.降りる()
            return B.形(始め=lambda c: c.利確を(None), 判断={tf: f})
        return form_of

    def band(ahead, sign):
        def form_of(m):
            tp = m["利確"]

            def upd(c):
                a = c.B.frame(60).a["c"]; n = c.足(60).n + (1 if ahead else 0)
                b = 帯(a[:n], sign * c.s)
                if b is None or not c.s * (b - c.入る値段) > EPS or c.s * (b - tp) >= 0: c.利確を(tp); return
                if c.今 > c.入る時刻 and c.s * (c.今の値段() - b) >= -EPS: c.利確を(tp); c.降りる(); return
                c.利確を(b)
            return B.形(始め=upd, 判断={60: upd})
        return form_of

    def force(ahead):
        def form_of(m):
            def hit(c):
                if not ahead and c.s * (c.B.side(c.s)[0][c.k] - m["利確"]) >= 0: return
                if ahead:                                   # 先の足(この後の高値)を見て決める
                    if c.B.p["BidHigh"][c.k:c.k + 5].max() >= m["次の壁"]: c.利確を(m["次の壁"])
                    return
                h4, h6 = 勢い(c)
                if h4 is not None and h6 is not None and h4 > 0.3 and h6 < 1: c.利確を(m["次の壁"])     # 向きが逆
            return B.形(始め=lambda c: c.触れたら(m["E"] + m["s"] * .8 * (m["利確"] - m["E"]), hit))
        return form_of
    return {"P1": {"向き逆": rev(P1, "P1_値"), "主の利確のまま": lambda m: P1(dict(m, P1_値=m["利確"]))}, "P2": {"向き逆(先へ2pips)": lambda m: P2(m, 手前=-2.0), "手前なし": lambda m: P2(m, 手前=0)},
            "P3": {"向き逆": rev(P3, "次の壁"), "次でなく主": lambda m: P3(dict(m, 次の壁=m["利確"]))}, "P4": {"半分にしない": lambda m: P3(m), "順が逆": lambda m: _利確だけ([(m["次の壁"], None)])},
            "P5": {"向き逆(1倍を損側)": lambda m: _利確だけ([(m["利確"], None)]), "全部1倍で": lambda m: P5(m, 割合=1.0)}, "P6": {"向き逆": rev(P6, "P6_値")}, "P7": {"向き逆": rev(P7, "P7_値")},
            "P8": {"先の足": wrong_push(5, True), "向き逆": wrong_push(5, False)}, "P9": {"先の足": wrong_push(60, True), "向き逆": wrong_push(60, False)},
            "P10": {"先の足": wrong_push(240, True), "向き逆": wrong_push(240, False)}, "P11": {"先の足": band(True, 1), "向き逆": band(False, -1)},
            "P12": {"先の足": force(True), "向き逆": force(False)}}


def _値段の関数の試験():
    bad = []
    chk = lambda name, a, b: None if a == b else bad.append((name, a, b))
    chk("型 買い", round(型の目標(100, .3, 1), 3), 100.3); chk("型 売り", round(型の目標(100, .3, -1), 3), 99.7); chk("型 首", round(型の目標(139.349, .552, -1), 3), 138.797)
    none = lambda k: 0
    chk("次の壁 山", 次の壁([100.1, 100.2, 100.5], 100.2, none, 1), 100.5); chk("次の壁 1円", 次の壁([102.5], 100.2, none, 1), 101.0)
    chk("次の壁 越え3回の1円を飛ばす", 次の壁([], 100.2, lambda k: 3 if k == 101 else 0, 1), 102.0); chk("次の壁 売り・利確が1円", 次の壁([99.8, 100.0], 100.0, none, -1), 99.8)
    chk("次の壁 売り", 次の壁([99.5], 100.0, none, -1), 99.5)
    W = [(100.1, "1時間足の山谷"), (100.15, "1時間足の小さい山谷"), (100.2, "週足の山谷"), (101.0, "1円のキリ番"), (100.4, "日足の山谷"), (100.6, "4時間足の山谷"), (99.0, "日足の山谷")]
    chk("上の足 買い", 上の足の壁(W, 100, 1), 100.4); chk("上の足 売り", 上の足の壁(W, 100, -1), 99.0); chk("上の足 無し", 上の足の壁(W[:4], 100, 1), None)
    lo = [101.0] * 5 + [100.0] + [101.0] * 5 + [100.5] + [101.0] * 5 + [102.0]; hi = [x + .5 for x in lo]
    chk("谷 端のすぐ前", 波の谷(hi, lo, 1, 0, 17, 18), 100.5); chk("谷 右5本がまだ", 波の谷(hi, lo, 1, 0, 17, 16), 100.0); chk("谷 始点より前は使わない", 波の谷(hi, lo, 1, 12, 17, 18), None)
    chk("谷 端の足より前だけ", 波の谷(hi, lo, 1, 0, 11, 18), 100.0)
    chk("山 売り", 波の谷([200 - x for x in lo], [200 - x for x in hi], -1, 0, 17, 18), 99.5); chk("山 売り 無し", 波の谷([200 - x for x in lo], [200 - x for x in hi], -1, 12, 17, 18), None)
    chk("8割 買い", round(八割(100.0, 100.2), 4), 100.16); chk("8割 売り", round(八割(100.0, 99.8), 4), 99.84); chk("8割 売り2", round(八割(135.0, 133.5), 4), 133.8)
    chk("波 買い", 波の目標(101.0, 100.0, 102.0, 1), 103.0); chk("波 売り", 波の目標(101.0, 102.0, 100.0, -1), 99.0); chk("波 小", 波の目標(100.5, 100.2, 100.9, 1), 101.2)
    # 戻りの端(作り物の d。T より後の安値 90 は使わない)
    PB = _load("ixbt_bi2t", CODE / "step_bi2_table.py")
    ns = lambda s: np.datetime64(s, "ns")
    e5 = np.array([ns("2001-03-05T10:00") + np.timedelta64(5 * j, "m") for j in range(6)]); e4 = np.array([ns("2001-03-05T10:00")])
    flat = lambda lows: (np.array(lows) + .5, np.array(lows) + 1, np.array(lows), np.array(lows) + .5)

    class D:
        end = {"M5": e5, "H4": e4}; arr = {"M5": flat([101.0, 100.8, 100.6, 100.7, 100.9, 90.0]), "H4": flat([101.0])}

        def n_at(self, tf, T): return int(np.searchsorted(self.end[tf], T, "right"))
    chk("戻りの端 T まで", round(PB.pull_back(D(), ns("2001-03-05T10:20"), dict(dir=1, end_t="2001-03-05T10:00")), 3), 100.6)
    chk("戻りの端 先の足を見る作りは違う", bool(D.arr["M5"][2].min() != 100.6), True)
    # 押しの線は土台の列と同じ
    Bx = B.作り物の足(7, n=4000); f = Bx.frame(5)
    for n in (50, 200, 700):
        v = B.View(f, n)
        for s, col in ((1, v.押し), (-1, v.戻り)):
            chk(f"押し {n} {s}", 押しの線(v.h, v.l, s), float(col[-1]))
    return bad


def _主と同じ(count=250, seeds=(1, 2)):
    """どの番号も、主と同じ決まりにすると royal の sim(xA)と全部同じ。P8 は利確を残すと sim(xB)とも同じ。"""
    diff, tried = [], 0
    for seed in seeds:
        Bx = B.作り物の足(seed, n=60000); G = B._royal(Bx); rng = np.random.RandomState(100 + seed)
        for i in range(count):
            base = int(Bx.holes[i % len(Bx.holes)]) if len(Bx.holes) and i < 30 else Bx.n
            k0 = int(max(1500, base - rng.randint(1, 300))) if i < 40 else int(rng.randint(1500, Bx.n - 50))
            s = int(rng.choice([1, -1])); E = float(Bx.p["AskOpen" if s > 0 else "BidOpen"][k0])
            stop = round(E - s * rng.uniform(.03, .4), 3); tp = round(E + s * rng.uniform(.03, .8), 3)
            sc = B.場面(s, Bx.t[k0], E, stop, tp)
            m = dict(s=s, E=E, 損切り=stop, 利確=tp, 次の壁=tp, P1_値=tp, P6_値=tp, P7_値=tp)
            same = dict(P1=P1(m), P2=P2(m, 手前=0), P3=P3(m), P4=P4(m), P5=P5(m, 割合=0), P6=P6(m), P7=P7(m), P8=P8(m, 利確を残す=True, 余り=1e9),
                        P9=P9(m, 利確を残す=True, 余り=1e9), P10=P10(m, 利確を残す=True, 余り=1e9), P11=P11(m, k=1e9), P12=P12(m, h4_max=-1))
            for nm, form in list(same.items()) + [("P8=xB", P8(m, 利確を残す=True))]:
                why, k, got, _ = G.sim(s, k0, stop, tp, "xB" if nm == "P8=xB" else "xA", lambda j, t: 0)
                r = B.走らせる(Bx, sc, form); tried += 1
                if why == "まだ": ok = not r["終わった"]
                else:
                    if nm == "P8=xB" and r["理由"] == "押し5": mine = "xB"
                    else: mine = r["理由"]
                    ok = r["終わった"] and r["部分"][-1]["足"] == k and all(abs(p["値段"] - got) < 1e-6 and p["足"] == k for p in r["部分"]) and (mine == why or nm == "P8=xB")
                if not ok: diff.append((seed, i, nm, why, k, got, r["理由"], r["部分"]))
    return tried, diff


def _材料(Bx, sc):
    m = dict(s=sc.s, E=sc.入る値段, 損切り=sc.損切り, 利確=sc.利確, **sc.値)
    for n, tf in ((8, 5), (9, 60), (10, 240)): m[f"P{n}_入る時もう割れ"] = "○" if もう割れ(Bx, sc, tf) else "×"
    return m


def _値つき(場面の列, seed=1):
    """場面に、次の壁・型の目標などの値段(入る向きの先)を足す。"""
    R = np.random.RandomState(seed)
    for sc in 場面の列:
        sc.値 = {k: round(sc.入る値段 + sc.s * float(R.uniform(.01, .6)), 3) for k in ("P1_値", "P6_値", "P7_値")}
        sc.値["次の壁"] = round(sc.利確 + sc.s * float(R.uniform(.01, .5)), 3)
    return 場面の列


def _鏡(版=(False, True), names=None):
    """形 P1〜P12 の鏡の試し(200場面。差なし・差あり)と、値段を作る関数の鏡の試し。-> 違いの数"""
    total = 0
    for 差あり in 版:
        Bx = B._mirror_base(0, 差あり); L = _値つき(B.鏡の場面(Bx, 200, 0))
        for n in names or NAMES:
            made = []

            def 作る(足, sc, n=n):
                f = globals()[n](_材料(足, sc)); made.append(f is not None); return f
            cnt, ex = B.鏡試し(作る, 元の足=Bx, 場面の列=L, 差あり=差あり)
            total += cnt
            print(f"  {n} {'差あり' if 差あり else '差なし'}: 違い {cnt} / 200(形が作れた場面 {sum(made[::2])})", ex[:1] if cnt else "")
    if names and "P1" not in names: return total
    R = np.random.RandomState(9); bad = {k: 0 for k in ("型の目標", "次の壁", "上の足の壁", "波の目標", "波の谷", "押しの線", "帯", "八割")}
    eq = lambda a, b, A: (a is None and b is None) or (a is not None and b is not None and abs((2 * A - b) - a) < 2e-3)
    for _ in range(200):
        s = int(R.choice([1, -1])); E = round(float(R.uniform(100, 150)), 3); A = float(round(E)); m = lambda p: round(2 * A - p, 3)       # 1円の位置を使うので軸は整数
        tp = round(E + s * R.uniform(.05, 2), 3); piv = [round(float(x), 3) for x in E + R.uniform(-3, 3, 6)]
        counts = {k: int(R.randint(0, 5)) for k in range(int(A) - 8, int(A) + 9)}
        mirrored = lambda k: counts[int(round(2 * A - k))]
        bad["次の壁"] += not eq(次の壁(piv, tp, lambda k: counts[int(k)], s), 次の壁([m(p) for p in piv], m(tp), mirrored, -s), A)
        W = [(p, str(R.choice(["4時間足の山谷", "日足の山谷", "週足の山谷"]))) for p in piv]
        bad["上の足の壁"] += not eq(上の足の壁(W, E, s), 上の足の壁([(m(p), k) for p, k in W], m(E), -s), A)
        h = float(R.uniform(.05, 1)); bad["型の目標"] += not eq(型の目標(E, h, s), 型の目標(m(E), h, -s), A)
        a, b_ = round(E - s * .5, 3), round(E + s * .7, 3); bad["波の目標"] += not eq(波の目標(E, a, b_, s), 波の目標(m(E), m(a), m(b_), -s), A)
        c = np.round(E + np.cumsum(R.normal(0, .1, 60)), 3); hi = np.round(c + R.uniform(0, .2, 60), 3); lo = np.round(c - R.uniform(0, .2, 60), 3)
        mh, ml, mc = (np.round(2 * A - x, 3) for x in (lo, hi, c))
        bad["波の谷"] += not eq(波の谷(hi, lo, s, 3, 55, 60), 波の谷(mh, ml, -s, 3, 55, 60), A)
        f = lambda v: None if not np.isfinite(v) else v
        bad["押しの線"] += not eq(f(押しの線(hi, lo, s)), f(押しの線(mh, ml, -s)), A)
        bad["帯"] += not eq(帯(c, s), 帯(mc, -s), A)
        bad["八割"] += not eq(八割(E, tp), 八割(m(E), m(tp)), A)
    print("  値段を作る関数(200回ずつ):", bad)
    return total + sum(bad.values())


def _後を消す(count=60, seed=3):
    """出た分より後の足を消して作り直し、同じか(作り物 60 場面 × P1〜P12)。"""
    Bx = B.作り物の足(seed, n=30000); rng = np.random.RandomState(seed); diff, tried = [], 0
    L = []
    for i in range(count):
        k0 = int(rng.randint(8000, Bx.n - 3000)); s = int(rng.choice([1, -1])); E = float(Bx.p["AskOpen" if s > 0 else "BidOpen"][k0])
        stop = round(E - s * rng.uniform(.05, .3), 3)
        L.append(B.場面(s, Bx.t[k0], E, stop, round(E + s * rng.uniform(.05, .8), 3), id=f"C{i}"))
    for sc in _値つき(L):
        for n in NAMES:
            f = globals()[n](_材料(Bx, sc))
            if f is None: continue
            r = B.走らせる(Bx, sc, f)
            if not r["終わった"]: continue
            cut = B.足(Bx.df.iloc[:max(p["足"] for p in r["部分"]) + 1]); r2 = B.走らせる(cut, sc, globals()[n](_材料(cut, sc))); tried += 1
            if r2["R"] is None or abs(r["R"] - r2["R"]) > 1e-9: diff.append((sc.id, n, r["R"], r2["R"]))
    return tried, diff


def test(部="全部", *names):
    """部 = 手(手の例・主と同じ・勢い) / 鏡0(差なし) / 鏡1(差あり) / 後 / 全部。1 分を超えないように分けて回せる。"""
    if 部 != "全部" and 部 != "手":
        if 部 in ("鏡0", "鏡1"): fail = _鏡((部 == "鏡1",), list(names) or None)
        else:
            tried, diff = _後を消す(); fail = len(diff); print("出た分より後を消す: 60 場面、比べ", tried, "回で違い", len(diff), diff[:3])
        print("違い", fail); sys.exit(1 if fail else 0)
    fail = 0
    bad = _値段の関数の試験(); print("値段の関数 違い", len(bad), bad[:6]); fail += len(bad)
    wrong = 間違い()
    for n in NAMES:
        ex = 例(n); bad = _違い(n); fail += len(bad)                         # 買いと売り
        caught = {k: len(_違い(n, f)) for k, f in wrong[n].items()}; fail += sum(v == 0 for v in caught.values())
        print(n, "手の例(買い・売り)", len(ex), "×2 違い", len(bad), bad[:3], "| 間違えた作りが落ちた例の数", caught)
    tried, diff = _主と同じ(); fail += len(diff)
    print("主と同じ決まり vs royal sim:", tried, "回の比べで違い", len(diff), diff[:3])
    # 勢い = step_ha の A4・A6
    HA = _load("ixbt_ha", CODE / "step_ha_build.py"); HN = HA.B; HN.parts = lambda *a: (None, "x"); HN.YEN = []
    cls = next(v for v in vars(HN).values() if isinstance(v, type) and "span" in vars(v))
    Bx = B.作り物の足(3, n=20000); rng = np.random.RandomState(5); cnt = 0; dif = []
    x = dict(t=Bx.t.astype("datetime64[m]").astype(np.int64), **{k: Bx.p[c] for k, c in zip(HA.KEYS, HA.COLS)})
    bk = cls.__new__(cls); bk.S = {"USDJPY": x}
    for _ in range(600):
        k0 = int(rng.randint(100, Bx.n - 200)); k = k0 + int(rng.randint(1, 80)); s = int(rng.choice([1, -1]))
        E = float(Bx.p["AskOpen" if s > 0 else "BidOpen"][k0])

        class C: pass
        c = C(); c.B, c.s, c.入る値段, c.入る時刻 = Bx, s, E, Bx.t[k0]; c.足 = lambda tf, k=k: Bx.view(tf, Bx.t[k])
        h4, h6 = 勢い(c)
        i = k - 1; close = x["c"] if s > 0 else x["a"]; edge = s * E; ups = []
        for j in range(k0, k):
            if s * close[j] > edge + 1e-9: edge = s * close[j]; ups.append(int(x["t"][j]) + 1)
        if (np.diff(x["t"][k0:k]) > 60).any(): continue
        o, why = {"A5_見た本数": ""}, []
        HA.values(bk, int(x["t"][k0]), s, E, .1, int(x["t"][i]) + 1, i, ups, o, why)
        theirs = tuple(None if o.get(a, "分からない") == "分からない" else o[a] for a in ("A4", "A6")); cnt += 1
        if theirs != (h4, h6): dif.append((k0, k, s, (h4, h6), theirs))
    print("勢い vs step_ha の A4・A6:", cnt, "回で違い", len(dif), dif[:3]); fail += len(dif)
    if 部 == "全部":
        print("鏡の試し(P1〜P12)"); fail += _鏡()
        tried, diff = _後を消す(); fail += len(diff); print("出た分より後を消す: 60 場面、比べ", tried, "回で違い", len(diff), diff[:3])
    print("全部の違い", fail)
    sys.exit(1 if fail else 0)


if __name__ == "__main__":
    WORK.mkdir(parents=True, exist_ok=True)
    a = sys.argv[1:]
    if a[:1] == ["test"]: test(*a[1:])
    elif a[:1] == ["build"]: build(float(a[1]) if len(a) > 1 else 40)
    elif a[:1] == ["cut"]: cut()
    elif a[:1] == ["out"]: out()
    elif a[:1] == ["pics"]: pics()
    else: print(__doc__)
