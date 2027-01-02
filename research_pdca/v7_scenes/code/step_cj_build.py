"""実験。観測専用 / READY通知不可 / 売買未使用。手順CJ: (1) 斜めの線の B を「線から一番遠いひげ」にした 4 点の表 (2) 三角の比べる数の表 (3) 後の足を切る確かめ。勝ち負けは読まない。
python3 -B step_cj_build.py points / tri / cut i n

三角の数(定義は AI の仮。場面の時刻までに終わった足だけ。売りは上下を裏返して、抜けた側の線を「上」にする):
  始め = 表の start_t の足、今 = 終値で抜けた足(場面の時刻の直前に終わった足)。長さ = 始め→今の足の本数(三角の足)。
  (a) u・o = 抜けた側の線・反対の線の傾き。5分足1本あたりの値段 ÷ 場面の時刻の5分足ATR。始めの幅でなく ATR で割る理由: 始めの幅に対する縮み方は (b)(c) がもう見ているので、
      始めの幅で割ると (a) が同じ事をもう一度数える。ATR で割れば「どれだけ急か」という別の事になる。
  (b) b = 抜けた足の1本前の幅 ÷ 始めの幅(表の c_width_ratio と同じ)。
  (c) c = 交わる所までの残り(本) ÷ 始め→今(本)。0〜5 で止める。直線なので (b) とほぼ同じ事になる(別の目盛り)。
  (d) 山谷 = 今の足までに確定した山と谷(read.pivots)の直近5本。p = 2本の線の間の位置(0=反対の線、1=抜けた側の線)、q = (山谷の足−始め)÷長さ。
  (e) body = 抜けた足の実体(入る向きが+)÷ATR、rng = 高値−安値 ÷ATR。"""
import gzip
import importlib.util
import json
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


K = _load("v7cjk", HERE / "code/step_bk4_keypoints.py")
np, pd, TAB, NS, MIN, TF, A, BP = K.np, K.pd, K.TAB, K.NS, K.MIN, K.TF, K.A, K.BP
read_ = _load("v7cjread", HERE.parent / "v7_reading/code/read.py")
NPIV = 5


def arr_of(d, x, r, q):
    """BK5 の表の行 q から、足の番号を戻す。-> 番号と線"""
    T = NS(q["T"]); sg = 1 if q["side"] == "買い" else -1; e5 = d.end["M5"]
    ia, i_c, e = (int(np.searchsorted(e5, NS(q[f"{k}_t"]), "left")) for k in "ACD")
    _k, line, _s = K.row_line(d, T, r, sg)
    return T, sg, e5, ia, i_c, e, e - int(q["break_ago_bars"]), line


def point_row(d, x, r, q, alt=False):
    """q(BK5 の行)の B を線から一番遠い所にした行。alt=True は C と A も線からの距離で取ったら変わるか(数えるだけ)。"""
    T, sg, e5, ia, i_c, e, ic, line = arr_of(d, x, r, q)
    h, l = d.arr["M5"][1], d.arr["M5"][2]
    far, near = (h, l) if sg > 0 else (-l, -h)
    a0 = max(ic - K.BACK, 0)
    L = np.array([line(j) for j in range(a0, e + 1)]); dfar, dnear = far[a0:e + 1] - sg * L, near[a0:e + 1] - sg * L
    c_close = i_c == ic
    ib = ic if c_close else ic + int(np.argmax(dfar[ic - a0:i_c - a0]))
    u = K.unit(d, e); o = dict(q)
    new = {}; K.measure(d, sg, line, ia, ib, i_c, e, u, new, c_close)
    o.update({k: str(v) for k, v in new.items()})
    n = K.count_bottoms(far, near, ib, e, u); o["bottoms"] = "一つ" if n == 1 else "二つ" if n == 2 else "三つ以上"
    NOTE = "抜けの大きさが1本分に足りない"; notes = [v for v in o["note"].split(" / ") if v]
    if float(o["B_pos"]) >= 1: notes = [v for v in notes if v != NOTE]
    elif NOTE not in notes: notes.append(NOTE)
    o["note"] = " / ".join(notes)
    if not alt: return o
    it = e
    if r.after_touch_t:
        it = int(np.searchsorted(e5, NS(r.after_touch_t), "right")) - 1
        if it < ic: it = e
    it = min(it, e)
    c_alt = it + int(np.argmin(dnear[it - a0:e - a0 + 1]))
    c_raw = it + int(np.argmin(near[it:e + 1]))
    ja, _edge = K.wave_start(dfar, dnear, ic - a0, u); a_raw, _e = K.wave_start(far, near, ic, u)
    return o, (c_alt != c_raw, ja + a0 != a_raw)


def same(a, b):
    try: return abs(float(a) - float(b)) < 6e-4
    except ValueError: return a == b


def lines_of():
    return {x.id: (x, r) for x, r in K.all_rows()}


def points():
    old = K.read("step_bk5_points.csv.gz"); rows = lines_of(); _m1, _c, d = A.load()
    out, diff, alt_c, alt_a = [], {}, 0, 0
    for q in old.to_dict("records"):
        if q["src"] != "行": out.append(q); continue
        x, r = rows[q["id"]]
        if q["kind"] == "斜め": o, (c_, a_) = point_row(d, x, r, q, alt=True); alt_c += c_; alt_a += a_
        else: o = point_row(d, x, r, q)
        d_ = [k for k in q if not same(q[k], o[k])]
        if d_: diff.setdefault(q["kind"], []).append((q["id"], d_))
        out.append(o)
    R = pd.DataFrame(out, columns=old.columns)
    head = "# 実験。観測専用 / READY通知不可 / 売買未使用。手順CJ の4点。BK5 のうち斜めの線の B を「線から一番遠いひげ」にした物。勝ち負けは読んでいない。code/step_cj_build.py\n"
    (TAB / "step_cj_points.csv.gz").write_bytes(gzip.compress((head + R.to_csv(index=False)).encode(), mtime=0))
    print("行", len(R), R.kind.value_counts().to_dict())
    for k in ("水平", "首", "斜め"):
        v = diff.get(k, []); print(k, "変わった行", len(v), "うちBの時刻か値段", sum(any(c in ("B_t", "B_px") for c in cs) for _, cs in v), "B以外の時刻", sum(any(c in ("A_t", "C_t", "D_t") for c in cs) for _, cs in v))
    print("斜めで C も線の距離で取ると変わる行", alt_c, " A", alt_a, "(表には入れていない)")


def tri_feats(d, y):
    sg = 1 if y["c_side"] == "上" else -1; tf = y["tf"]; end = d.end[tf]; T = NS(y["c_entry_t"])
    idx = lambda s: int(np.searchsorted(end, NS(s), "left"))
    ic, left = idx(y["c_break_t"]), idx(y["start_t"])
    ln = {}
    for tag in ("upper", "lower"):
        ia, ib = idx(y[f"{tag}_a_t"]), idx(y[f"{tag}_b_t"]); pa, pb = float(y[f"{tag}_a_px"]), float(y[f"{tag}_b_px"]); ln[tag] = (ia, pa, ib, (pb - pa) / (ib - ia))
    val = lambda tag, i: ln[tag][1] + ln[tag][3] * (i - ln[tag][0])
    mine, other = ("upper", "lower") if sg > 0 else ("lower", "upper")
    n5 = d.n_at("M5", T); atr = float(d.X["atr"]["M5"][n5 - 1]); n = ic - left; assert n > 0 and end[ic] <= T
    width = lambda i: val("upper", i) - val("lower", i)
    gap = ln["lower"][3] - ln["upper"][3]
    apex = left + width(left) / gap if gap > 0 else np.inf
    per5 = 5 / TF[tf]
    o = dict(id=y["id"], tf=tf, side="買い" if sg > 0 else "売り", T=str(T)[:16], bars=n, minutes=n * TF[tf],
             a_u=sg * ln[mine][3] * per5 / atr, a_o=sg * ln[other][3] * per5 / atr, b=width(ic - 1) / width(left), c=float(min(max((apex - ic) / n, 0), 5)))
    O, H, L, C = d.arr[tf]
    o.update(e_body=sg * (C[ic] - O[ic]) / atr, e_rng=(H[ic] - L[ic]) / atr)
    Hs, Ls = read_.pivots(d, tf); w = read_.WING[tf]
    piv = sorted([(j, "山", H[j]) for j in Hs if left <= j <= ic - w] + [(j, "谷", L[j]) for j in Ls if left <= j <= ic - w])[-NPIV:]
    pts = []
    for j, kind, px in piv:
        p = (px - val("lower", j)) / max(val("upper", j) - val("lower", j), 1e-9)
        p = float(min(max(p if sg > 0 else 1 - p, -.5), 1.5))
        pts.append(dict(t=str(end[j])[:16], px=round(float(px), 3), kind=kind, p=round(p, 4), q=round((j - left) / n, 4)))
    o.update({k: round(float(v), 5) for k, v in o.items() if k in ("a_u", "a_o", "b", "c", "e_body", "e_rng")})
    o.update(n_piv=len(pts), pivots=json.dumps(pts, ensure_ascii=False), atr_pips=round(100 * atr, 2),
             start_t=str(end[left])[:16], break_t=str(end[ic])[:16], upper_start=round(val("upper", left), 4), upper_end=round(val("upper", ic), 4),
             lower_start=round(val("lower", left), 4), lower_end=round(val("lower", ic), 4))
    return o


def tri_rows():
    Y = K.read("step_bl_tri.csv.gz")
    return Y[(Y.pre_broken == "×") & (Y.c_status == "抜けた") & (Y.c_entry_t != "") & (Y.c_after_apex == "×")].to_dict("records")


def tri():
    _m1, _c, d = A.load(); R = pd.DataFrame([tri_feats(d, y) for y in tri_rows()])
    head = "# 実験。観測専用 / READY通知不可 / 売買未使用。手順CJ: 三角の比べる数。線が交わった後の抜けは入れない。勝ち負けは読んでいない。code/step_cj_build.py\n"
    (TAB / "step_cj_tri.csv.gz").write_bytes(gzip.compress((head + R.to_csv(index=False)).encode(), mtime=0))
    print("行", len(R), "山谷の数", R.n_piv.value_counts().sort_index().to_dict(), "2023-01-31まで", int((R["T"] < "2023-02-01").sum()))
    print(R[["a_u", "a_o", "b", "c", "e_body", "e_rng"]].quantile([.1, .5, .9]).round(3).to_string())


def cut(i, n):
    """30 行: その行の場面の時刻より後の 1 分足を消して作り直し、同じになるか。斜め15・水平と首5・三角10。"""
    m1, _c, d = A.load(); rs = np.random.RandomState(20270106)
    Pn = K.read("step_cj_points.csv.gz"); Po = K.read("step_bk5_points.csv.gz").set_index("id"); Tn = K.read("step_cj_tri.csv.gz").set_index("id")
    used = set(K.read("step_cd_trades.csv.gz").id); rows = lines_of()
    pick = []
    for kinds, k in ((("斜め",), 15), (("水平", "首"), 5), (("三角",), 10)):
        z = Pn[Pn.kind.isin(kinds) & Pn.id.isin(used)].id.values; pick += list(z[rs.choice(len(z), k, replace=False)])
    ys = {y["id"]: y for y in tri_rows()}; Pn = Pn.set_index("id"); bad, done = [], 0
    for ident in pick[i::n]:
        T = pd.Timestamp(Pn["T"][ident]); m2 = m1[m1.t < T].reset_index(drop=True)
        d2 = BP.E2.A.read.prep(BP.E2.A.read.v5.C(m2, T)); done += 1
        if ident in ys:
            a, b = tri_feats(d2, ys[ident]), Tn.loc[ident]
            diff = [k for k in a if k != "id" and not same(str(b[k]), str(a[k]))]
        else:
            x, r = rows[ident]; a = point_row(d2, x, r, dict(Po.loc[ident], id=ident))
            diff = [k for k in a if k != "id" and not same(Pn.loc[ident][k], a[k])]
        if diff: bad.append((ident, diff[:6]))
    print("後の足を消して作り直し", done, "違う行", len(bad), bad[:6])


if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "points": points()
    elif mode == "tri": tri()
    else: cut(int(sys.argv[2]), int(sys.argv[3]))
