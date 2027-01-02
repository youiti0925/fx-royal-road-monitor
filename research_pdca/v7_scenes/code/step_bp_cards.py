"""実験。観測専用 / READY通知不可 / 売買未使用。手順BP: 1場面1枚の札(数える前に目で見る絵)と、6場面の一覧。勝ち負け・到達・損益は計算しない。
上=1時間足60本、中=15分足80本、下=5分足72本、右下=1分足30本。入る時刻より前に始まった1分足だけで描く(作りかけの足は入る時刻までの分で作る)。
主の利確は t10(手前の壁。PREREG_ROYAL1.md)。t7 は違う値段の時だけ薄い線で添える。倍率の見出しは scripts/picture_gate.py で、入る値段・s6・t10 から計算し直す。
斜めの線は今のコードの線(傾きと2点)を使い、足の途中は市場が開いている時間に比例させて真っすぐ描く(足の終わりでは今のコードの値段と同じ)。

使い方:
  python3 -B step_bp_cards.py sample                     # 試しの12場面の一覧(乱数)
  python3 -B step_bp_cards.py main                       # 主の形の全場面の表 tables/step_bp_main.csv(結果は出さない)
  python3 -B step_bp_cards.py sample2                    # 12場面の後ろに、主の形から12場面を足した一覧
  python3 -B step_bp_cards.py render 一覧.csv --out 場所 [--workers 2] [--items items45_halfyear.csv.gz ...] [--limit N] [--force] [--after]
一覧.csv の列: no, id, entry。entry は e0 / e1 / e2(BJ の行 R…/X… )、c / k(三角 BL…)。空なら e0 か c。
  (e0 の札に e2 の山谷を描くのは、その時刻までの足だけで分かる分。e2 が後で出たかは札に出さない。)
既にある札は描き直さない(途中から再開)。--after は入った後まで描く形(結果が見える。数える前の目視には使わない)。"""
import argparse
import hashlib
import importlib.util
import os
import sys
import time
from multiprocessing import Process
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


E2 = _load("v7bpe2", HERE / "code/step_bj_e2.py")
BL = _load("v7bpbl", HERE / "code/step_bl_table.py")
picture_gate = _load("picture_gate_bp", ROOT / "scripts/picture_gate.py")
B, A, M, np, pd, TAB, at = E2.B, E2.A, E2.B.M, E2.np, E2.pd, E2.TAB, BL.at
from PIL import Image, ImageDraw, ImageFont, PngImagePlugin

FONT = "/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf"
F = {s: ImageFont.truetype(FONT, s) for s in (11, 12, 13, 14, 16, 18, 26, 40)}
W, H = 1000, 760
UP, DOWN = (10, 138, 58), (204, 34, 34)
GOLD, PURPLE, BLUE, RED, GREEN, BLACK, GREY, MAGENTA = (184, 134, 11), (106, 61, 154), (26, 79, 208), (221, 0, 0), (0, 128, 0), (0, 0, 0), (110, 110, 110), (192, 0, 192)
SELL, PALE = (200, 90, 0), (120, 185, 120)
BASE = [UP, DOWN, GOLD, PURPLE, BLUE, RED, GREEN, BLACK, GREY, MAGENTA, SELL, PALE, (200, 120, 0), (190, 190, 190), (210, 210, 210), (255, 224, 224), (120, 120, 255)]
PAL = [(255, 255, 255)] + BASE + [tuple(int(c + (255 - c) * f) for c in col) for f in (.2, .4, .6, .8) for col in BASE[:13]]
PAL += [(255, 255, 255)] * (256 - len(PAL))
PALIMG = Image.new("P", (1, 1)); PALIMG.putpalette([v for c in PAL for v in c])
MIN = np.timedelta64(1, "m")
NS = lambda v: np.datetime64(v, "ns")
JST = np.timedelta64(9, "h")
TFMIN = dict(H1=60, M15=15, M5=5, M1=1)
PANELS = (("H1", "1時間足", 60, (4, 78, 996, 244)), ("M15", "15分足", 80, (4, 247, 996, 431)),
          ("M5", "5分足", 72, (4, 434, 666, 680)), ("M1", "1分足", 30, (669, 434, 996, 680)))
AFTER = dict(H1=12, M15=24, M5=36, M1=10)          # --after の時に、入る足の後ろに足す本数
IF_WORDS = False          # 所有者へ見せる絵(step_rv_pics)は True:線の名前を「入るならここ」などにする(M767)
ENTER = E2.ENTER


def jst(t, f="%m-%d %H:%M"):
    return pd.Timestamp(NS(t) + JST).strftime(f)


def open_hours(a, b):
    """a から b までの時間のうち、週末(金 21:00〜日 22:00 UTC)でない時間。"""
    a, b = pd.Timestamp(a), pd.Timestamp(b); total = (b - a).total_seconds()
    fri = (a - pd.Timedelta(days=(a.weekday() - 4) % 7)).normalize() + pd.Timedelta(hours=21)
    while fri < b:
        total -= max(0, (min(b, fri + pd.Timedelta(hours=49)) - max(a, fri)).total_seconds()); fri += pd.Timedelta(days=7)
    return total / 3600


def straight(ln, end, tf, t_end):
    """時刻 t_end の線の値段。足の終わりでは今のコードの at(ln, i) と同じで、途中は直線。"""
    i = int(np.searchsorted(end, t_end, "left"))
    back = 0.0
    if 0 < i <= len(end):            # 足の途中: 前の足の終わりからの分だけで決める(後の足が有るか無いかで変わらない)
        back = (float((end[i - 1] - t_end) / MIN) % TF_MINUTES[tf]) / TF_MINUTES[tf]
    return float(at(ln, i - back))


TF_MINUTES = dict(M1=1, M5=5, M15=15, H1=60, H4=240, D=1440, W=10080)


# ---------------- 場面を読む ----------------
class Data:
    def __init__(self, ids, items):
        m1, _c, self.d = A.load(); self.m = B.arrays(m1)
        self.bj = {}
        names = {"halfyear" if i[0] == "R" else "2y_extra" for i in ids if not i.startswith("BL")}
        for n in names:
            X, G, _b, _b2, B3 = B.rows_of(n)
            self.bj[n] = ({x.id: x for x in X.itertuples(index=False)}, G, B3)
        read = lambda f: pd.read_csv(TAB / f, comment="#", dtype=str, keep_default_na=False).set_index("id", drop=False)
        self.pre = read("step_bj_pre.csv.gz") if names else None
        self.e2 = read("step_bj_e2.csv.gz") if names else None
        self.tri = read("step_bl_tri.csv.gz") if any(i.startswith("BL") for i in ids) else None
        self.t10 = read("step_ba5_t10.csv.gz") if names else None
        # 足の穴: 週末(金21時〜日22時 UTC)を除いて 24 時間以上、1分足が無い所
        t = self.m["t"]; self.holes = []
        for k in np.flatnonzero(np.diff(t) >= np.timedelta64(24, "h")):
            h = open_hours(t[k], t[k + 1])
            if h >= 24: self.holes.append((t[k], t[k + 1], h / 24))
        self.items = {}
        for f in items:
            p = Path(f) if Path(f).exists() else TAB / f
            t = pd.read_csv(p, comment="#", dtype=str, keep_default_na=False)
            ks = [c for c in t.columns if len(c) == 3 and c[0] == "K" and c[1:].isdigit()]
            for r in t[["id"] + ks].to_dict("records"): self.items.setdefault(r.pop("id"), {}).update(r)
        req = pd.read_csv(HERE / "items45.csv", comment="#", dtype=str)
        self.knames = list(req.id); assert len(self.knames) == 45


def scene_bj(D, i, entry):
    """-> 札1枚に描く物(dict)。入る時刻 Te より後の事は入れない。"""
    X, G, B3 = D.bj["halfyear" if i[0] == "R" else "2y_extra"]; x = X[i]; d, m = D.d, D.m
    s = B.scene(d, x, G, B3[i]); sg, r = s["sg"], s["r"]
    p, q = D.pre.loc[i], D.e2.loc[i]
    if entry in ("e0", "e1"):
        assert p[f"{entry}_status"] == "入る", f"{i} {entry}: {p[entry + '_status']}"
        Te, E = NS(p[f"{entry}_t"]), float(p[f"{entry}_px"])
    else:
        assert q.e2_status in ENTER, f"{i} e2 は入る行ではない"
        Te, E = NS(q.e2_t), float(q.e2_px)
    end5 = d.end["M5"]; fn = s["fn"]
    line = dict(color=GOLD, name="線", start=None, dots=[], at=lambda end, t_start: fn(int(np.searchsorted(end5, end, "left"))))
    if r.type in "123":
        a_t, b_t = NS(r.a_t), NS(r.b_t)
        line["start"] = a_t
        if r.type == "1":
            e_, _w, ltf = M.row_line(d, s["T"], r, sg); ln = e_["ln"]; endl = d.end[ltf]
            line["at"] = lambda end, t_start, ln=ln, endl=endl, ltf=ltf: straight(ln, endl, ltf, end)
            line["dots"] = [(endl[int(i_)], float(at(ln, int(i_)))) for i_ in (ln[0], ln[2])]
    t10 = D.t10.loc[i].t10_px; tp = None if t10 == "" else float(t10)
    sc = dict(id=i, sg=sg, Te=Te, E=E, stop=s["stop"], tp=tp, t7=s["tp"], lines=[line], title=r.name, entry=entry,
              spread=float((q if entry == "e2" else p)[f"{entry}_spread_pips"]), marks=[], stop2=None, other_entry=None,
              dist=float((q if entry == "e2" else p)[f"{entry}_line_pips"]))
    e2_cols = None
    if entry == "e2":
        e2_cols = {k: (NS(q[f"e2_{k}_t"]), float(q[f"e2_{k}_px"])) for k in ("bottom", "peak", "push") if q[f"e2_{k}_t"]}
        if q.e2_break_t: sc["marks"].append((NS(q.e2_break_t), None, "越えた足", MAGENTA, 1))
        if q.e2p_stop_px: sc["stop2"] = float(q.e2p_stop_px)
        if p.e0_status == "入る" and NS(p.e0_t) < Te: sc["other_entry"] = (NS(p.e0_t), float(p.e0_px), "e0")
    else:
        k = int(np.searchsorted(m["t"], Te, "left")); k0 = int(np.searchsorted(m["t"], s["T"], "left"))
        # 入る時刻より前の1分足だけで底・山・押しを作る。入る足は時刻だけ(値段は空)
        cut = {n: v[:k + 1] if n == "t" else np.append(v[:k], np.nan) for n, v in m.items()}
        _st, _k, b, h, qq = E2.e2_find(d, cut, s, k0)
        up = sg > 0; e2_cols = {}
        for key, ix, col in (("bottom", b, "bl" if up else "bh"), ("peak", h, "bh" if up else "bl"), ("push", qq, "bl" if up else "bh")):
            if ix is not None: e2_cols[key] = (cut["t"][ix], float(cut[col][ix]))
    ja = dict(bottom=("底" if sg > 0 else "天", -sg), peak=("山" if sg > 0 else "谷", sg), push=("押" if sg > 0 else "戻", -sg))
    for key, (t, px) in e2_cols.items(): sc["marks"].append((t, px, ja[key][0], BLACK, ja[key][1]))
    return sc


def scene_bl(D, i, entry):
    d = D.d; y = D.tri.loc[i]; e = entry
    assert y.pre_broken == "×" and y[f"{e}_stop_ok"] == "置ける", f"{i} {e}: 入れない行"
    sg = 1 if y[f"{e}_side"] == "上" else -1; tf = y.tf; end = d.end[tf]
    Te = NS(y.c_entry_t if e == "c" else y.k_t); E = float(y[f"{e}_entry_px"])
    if e == "k": Te = Te + MIN          # 触れた1分足は描く(中で入る形)
    lines = []
    for tag, col, name in (("upper", GOLD, "上の線"), ("lower", PURPLE, "下の線")):
        ta, tb = NS(y[f"{tag}_a_t"]), NS(y[f"{tag}_b_t"]); pa, pb = float(y[f"{tag}_a_px"]), float(y[f"{tag}_b_px"])
        ia, ib = (int(np.searchsorted(end, t, "left")) for t in (ta, tb)); ln = (ia, pa, ib, (pb - pa) / (ib - ia))

        def val(t_end, t_start, ln=ln):
            return straight(ln, end, tf, t_end)
        lines.append(dict(color=col, name=name, start=ta, dots=[(ta, pa), (tb, pb)], at=val))
    num = lambda v: None if v == "" else float(v)
    t7, t10 = num(y[f"{e}_t7_px"]), num(y[f"{e}_t10_px"])
    k_ = int(np.searchsorted(D.m["t"], NS(y.c_entry_t if e == "c" else y.k_t), "left"))
    sc = dict(id=i, sg=sg, Te=Te, E=E, stop=float(y[f"{e}_stop_px"]), tp=t10, t7=t7, spread=round(100 * float(D.m["ao"][k_] - D.m["bo"][k_]), 1), lines=lines, title=f"{ {'M5': '5分足', 'M15': '15分足'}.get(tf, tf)}の{y['name']}",
              entry=e, marks=[], stop2=None, other_entry=None, dist=float(y[f"{e}_entry_from_line_pips"]))
    if e == "c" and y.k_t and NS(y.k_t) < Te and y.k_entry_px: sc["other_entry"] = (NS(y.k_t), float(y.k_entry_px), "触れた瞬間")
    return sc


# ---------------- 足を作る ----------------
def bars(D, tf, n, Te, after):
    """入る時刻 Te より前に始まった1分足から、後ろ n 本。-> (o,h,l,c, 足の始まり, 足の終わり)。"""
    m, d = D.m, D.d; cut = Te + (AFTER[tf] * TFMIN[tf] * MIN if after else 0 * MIN)
    k1 = int(np.searchsorted(m["t"], cut, "left")); step = TFMIN[tf] * MIN
    if tf == "M1":
        a = max(0, k1 - n - (AFTER[tf] if after else 0))
        t = m["t"][a:k1]
        return m["bo"][a:k1], m["bh"][a:k1], m["bl"][a:k1], m["bc"][a:k1], t, t + MIN
    end = d.end[tf]; j = int(np.searchsorted(end, cut, "right"))            # 終わった足
    k = n + (AFTER[tf] if after else 0)
    a = max(0, j - k); o, h, l, c = (v[a:j] for v in d.arr[tf]); e = end[a:j]
    p0 = int(np.searchsorted(m["t"], end[j - 1], "left"))
    if p0 < k1:                                                             # 作りかけの足
        o = np.append(o, m["bo"][p0]); h = np.append(h, m["bh"][p0:k1].max()); l = np.append(l, m["bl"][p0:k1].min()); c = np.append(c, m["bc"][k1 - 1])
        e = np.append(e, m["t"][k1 - 1] + MIN)
    o, h, l, c, e = (v[-k:] for v in (o, h, l, c, e))
    st = np.r_[e[0] - step, e[:-1]]
    st = np.maximum(st, e - step)
    return o, h, l, c, st, e


# ---------------- 描く ----------------
def dashed(g, x0, x1, y, color, style="--", width=1):
    if style == "-": g.line([(x0, y), (x1, y)], fill=color, width=width); return
    on, off = (7, 4) if style == "--" else (2, 3)
    x = x0
    while x < x1:
        g.line([(x, y), (min(x + on, x1), y)], fill=color, width=width); x += on + off


def spread(items, lo, hi, gap):
    """右の値段の字が重ならないように縦にずらす。items=[[y,...]] -> 置く y"""
    items = sorted(items, key=lambda v: v[0]); ys = []
    for it in items: ys.append(max(it[0], ys[-1] + gap if ys else lo))
    for i in range(len(ys) - 1, -1, -1):
        ys[i] = min(ys[i], hi - (len(ys) - 1 - i) * gap)
    return [(y, it) for y, it in zip(ys, items)]


def panel(g, D, sc, tf, ja, n, box, after):
    x0, y0, x1, y1 = box; sg, Te, E = sc["sg"], sc["Te"], sc["E"]
    o, h, l, c, st, en = bars(D, tf, n, Te, after)
    N = len(c); small = tf == "M1"
    lab_w = 136 if IF_WORDS else 94 if not small else 88
    px0, px1, py0, py1 = x0 + 3, x1 - lab_w, y0 + 17, y1 - 14
    g.rectangle(box, outline=(190, 190, 190))
    slot = (px1 - px0) / (n + 4 + (AFTER[tf] if after else 0))
    X = lambda i: px0 + (i + .5) * slot
    lvals = []
    for ln in sc["lines"]:
        v = [ln["at"](en[i], st[i]) if ln["start"] is None or en[i] >= ln["start"] else np.nan for i in range(N)]
        lvals.append(np.array(v, float))
    # 縦の幅: 足 + 入る値段 + 損切り + 入る所の線。利確は近ければ入れ、遠ければ矢印
    lo, hi = float(l.min()), float(h.max())
    must = [E] + ([] if sc["stop"] is None else [sc["stop"]]) + [v[-1] for v in lvals if not np.isnan(v[-1]) and abs(v[-1] - E) < 1.5 * (hi - lo) + .05]
    lo, hi = min([lo] + must), max([hi] + must)
    span = max(hi - lo, .03)
    for v in [t for t in (sc["tp"], sc["t7"]) if t is not None] + ([sc["stop2"]] if sc["stop2"] is not None else []):
        if max(hi, v) - min(lo, v) <= 1.6 * span: lo, hi = min(lo, v), max(hi, v)
    # つぶれる時: 足の高値安値の 2〜98% と値段の線が入る幅にして、はみ出した足は切る
    prices = [E] + [v for v in (sc["stop"], sc["stop2"], sc["tp"]) if v is not None] + [float(v[-1]) for v in lvals if not np.isnan(v[-1])]
    rlo, rhi = min([float(np.percentile(l, 2))] + prices), max([float(np.percentile(h, 98))] + prices)
    cut = hi - lo > 1.4 * max(rhi - rlo, .03)
    if cut: lo, hi = rlo, rhi
    pad = .09 * max(hi - lo, .03); lo, hi = lo - pad, hi + pad
    Y = lambda v: py1 - (v - lo) / (hi - lo) * (py1 - py0)
    # 足
    bw = max(1, int(slot * .62))
    clip = lambda v: min(max(Y(v), py0), py1)
    over = dict(up=[], down=[])
    for i in range(N):
        col = UP if c[i] >= o[i] else DOWN; x = int(round(X(i)))
        g.line([(x, clip(h[i])), (x, clip(l[i]))], fill=col, width=1)
        ya, yb = clip(max(o[i], c[i])), clip(min(o[i], c[i]))
        g.rectangle([x - bw // 2, ya, x - bw // 2 + bw - 1, max(yb, ya + 1)], fill=col)
        if h[i] > hi: over["up"].append(x)
        if l[i] < lo: over["down"].append(x)
    for side_, yy, sign in (("up", py0, -1), ("down", py1, 1)):
        for x in over[side_]: g.polygon([(x, yy), (x - 4, yy - 6 * sign), (x + 4, yy - 6 * sign)], fill=BLACK)
        if over[side_]:
            tx = min(max(over[side_][0] + 6, px0), px1 - 70)
            g.text((tx, yy - 8 * sign), ("▲" if side_ == "up" else "▼") + "はみ出し", font=F[11], fill=BLACK, anchor="lm")
    for i in range(1, N):               # 足の間が空いている所(週末・データの穴)
        gap = (st[i] - st[i - 1]) / np.timedelta64(1, "h")
        if gap >= 6:
            x = (X(i - 1) + X(i)) / 2
            for yy in range(int(py0), int(py1), 6): g.line([(x, yy), (x, yy + 2)], fill=GREY)
            g.text((x + 2, py1 - 2), f"{gap / 24:.1f}日あき", font=F[11], fill=GREY, anchor="lb" if x < px1 - 50 else "rb")
    right = []          # [y, 字, 色]
    # 線
    for ln, v in zip(sc["lines"], lvals):
        pts = []
        for i in range(N):
            if np.isnan(v[i]) or not lo <= v[i] <= hi:
                if len(pts) > 1: g.line(pts, fill=ln["color"], width=2)
                pts = []; continue
            pts.append((X(i), Y(v[i])))
        if len(pts) > 1: g.line(pts, fill=ln["color"], width=2)
        if not np.isnan(v[-1]):
            if lo <= v[-1] <= hi:
                g.line([(X(N - 1), Y(v[-1])), (px1, Y(v[-1]))], fill=ln["color"], width=2)
                right.append([Y(v[-1]), f"{ln['name']}{v[-1]:.3f}", ln["color"]])
            else:
                up = v[-1] > hi; right.append([py0 if up else py1, f"{'↑' if up else '↓'}{ln['name']}{v[-1]:.3f}", ln["color"]])
        for t, pv in ln["dots"]:
            i = int(np.searchsorted(en, t, "left"))
            if i < N and st[0] < t and lo <= pv <= hi: g.ellipse([X(i) - 4, Y(pv) - 4, X(i) + 4, Y(pv) + 4], outline=ln["color"], width=2)
    # 損切り・利確・入る値段
    stop_w, tp_w = (picture_gate.IF_WORDS["損切り"], picture_gate.IF_WORDS["利確"]) if IF_WORDS else ("損切", "利確")
    levels = [] if sc["stop"] is None else [(sc["stop"], stop_w, RED, "--")]
    if sc["stop2"] is not None: levels.append((sc["stop2"], "押外", RED, ":"))
    if sc["tp"] is not None: levels.append((sc["tp"], tp_w, GREEN, "--"))
    if sc["t7"] is not None and (sc["tp"] is None or abs(sc["t7"] - sc["tp"]) > 5e-4):
        far = sc["tp"] is None or sg * (sc["t7"] - sc["tp"]) > 0
        levels.append((sc["t7"], "遠い利確 " if far else "別のt7 ", PALE, ":"))
    for v, nm, col, s_ in levels:
        if lo <= v <= hi:
            dashed(g, px0, px1, Y(v), col, s_); right.append([Y(v), f"{nm}{v:.3f}", col])
        else:
            up = v > hi; right.append([py0 if up else py1, f"{'↑' if up else '↓'}{nm}{v:.3f}", col])
    # 入る足の位置(作りかけを含む最後の足の次)
    ie = int(np.searchsorted(st, Te, "right")) - 1 if after else N - 1
    xe = X(ie) + slot * (1.0 if not after else 0)
    if after: g.line([(X(ie), py0), (X(ie), py1)], fill=(120, 120, 255), width=1)
    ye = Y(E)
    dashed(g, max(px0, xe - 14 * slot if small else xe - (px1 - px0) * .18), px1, ye, BLUE, "-", 1)
    tri = [(xe, ye), (xe + 9, ye + 13), (xe - 9, ye + 13)] if sg > 0 else [(xe, ye), (xe + 9, ye - 13), (xe - 9, ye - 13)]
    g.polygon(tri, fill=BLUE, outline=(255, 255, 255))
    word = "入る"
    if sc["tp"] is not None and sg * (sc["tp"] - E) <= 1e-9: word = "見送り"
    elif sc["stop"] is not None and sc["tp"] is not None and sg * (E - sc["stop"]) > 1e-9:
        word = picture_gate.entry_label(sg, E, sc["stop"], sc["tp"]).split("(")[0]
    if IF_WORDS: word = picture_gate.IF_WORDS.get(word, word)
    right.append([ye, f"{word}{E:.3f}", BLUE])
    for yy, it in spread(right, py0 + 1, py1 - 1, 13):
        g.rectangle([px1 + 2, yy - 6, x1 - 1, yy + 6], fill=(255, 255, 255))
        g.text((px1 + 3, yy), it[1].replace("遠い利確 ", "遠利 ") if small else it[1], font=F[11] if small or it[2] == PALE else F[12], fill=it[2], anchor="lm")
    # 前の入る所(e2 の札の e0、終値の札の触れた瞬間)
    if sc["other_entry"] and tf in ("M5", "M1"):
        t, pv, nm = sc["other_entry"]
        i = int(np.searchsorted(st, t, "right")) - 1
        if i >= 0 and t >= st[0] and lo <= pv <= hi:
            x, yy = X(i), Y(pv); g.polygon([(x, yy - 5), (x + 5, yy), (x, yy + 5), (x - 5, yy)], outline=MAGENTA, width=2)
    # 底・山・押し・越えた足(5分足と1分足)
    one_from = D.m["t"][max(0, int(np.searchsorted(D.m["t"], Te, "left")) - 30)]
    if tf == "M1" or (tf == "M5" and any(mk[0] < one_from for mk in sc["marks"])):
        placed = []
        for t, pv, text, col, side in sorted(sc["marks"], key=lambda v: v[0]):
            if t < st[0]: continue
            i = int(np.searchsorted(st, t, "right")) - 1
            if pv is None:
                pv = float(c[i]); side = sg
            if not lo <= pv <= hi: continue
            x, yy = X(i), Y(pv); g.ellipse([x - 3, yy - 3, x + 3, yy + 3], outline=col, width=2)
            tw = g.textlength(text, font=F[13]) + 4
            for off, dx in [(o_, d_) for d_ in (0, -1, 1, -2) for o_ in (17, 33, 49, -17, -33, -49)]:
                cy = yy - side * off; cx = min(max(x + dx * (tw + 3), px0 + tw / 2), px1 - tw / 2)
                r_ = (cx - tw / 2, cy - 8, cx + tw / 2, cy + 8)
                if r_[1] < py0 or r_[3] > py1: continue
                if not any(r_[0] < q[2] and q[0] < r_[2] and r_[1] < q[3] and q[1] < r_[3] for q in placed): break
            placed.append(r_); g.line([(x, yy), (cx, cy)], fill=col, width=1)
            g.rectangle(r_, fill=(255, 255, 255), outline=col); g.text((cx, cy), text, font=F[13], fill=col, anchor="mm")
    # 名前と時刻の目盛り
    g.text((x0 + 4, y0 + 2), f"{ja}{N}本", font=F[13], fill=BLACK)
    fmt = "%d日%H:%M" if tf in ("H1", "M15") else "%H:%M"
    step = max(1, N // (6 if not small else 3))
    for i in range(0, N, step):
        x = X(i)
        if x >= x0 + 30: g.line([(x, py1), (x, py1 + 2)], fill=GREY)
        g.text((max(x, x0 + 30), y1 - 2), jst(st[i], fmt), font=F[11], fill=GREY, anchor="ms")
    for v, anchor, yy in ((hi, "rt", y0 + 2), ):
        g.text((px1, yy), f"縦幅{100 * (hi - lo):.0f}pips", font=F[11], fill=GREY, anchor=anchor)


def headline(sc, stop, target):
    sg, E = sc["sg"], sc["E"]
    if stop is None or not sg * (E - stop) > 1e-9: return "損切りが置けない", GREY
    near = f"  損切りが近すぎる(往復の手数料 {sc['spread']:.1f} pips)" if round(100 * sg * (E - stop), 1) < 3 else ""
    if target is None: return "利確の線が無い" + near, GREY
    if not sg * (target - E) > 1e-9:
        return f"利確を通り過ぎた(利確 {target:.3f} / 入る {E:.3f}。見送り)" + near, RED
    t = picture_gate.headline(sg, E, stop, target)
    return t + near, (RED if t.startswith("見送り") else GREEN)


def items_row(g, D, sid):
    y0 = 684; vals = D.items.get(sid, {})
    cnt = dict(o=0, x=0, q=0)
    mark = {"○": ("○", GREEN), "×": ("×", RED), "対象外": ("－", GREY)}
    w = (W - 8) / 45
    for j, k in enumerate(D.knames):
        v = vals.get(k, ""); ch, col = mark.get(v, ("？", (200, 120, 0)))
        cnt["o" if v == "○" else "x" if v == "×" else "q"] += 1
        x = 4 + w * (j + .5)
        if v == "×": g.rectangle([x - w / 2 + 1, y0 + 14, x + w / 2 - 1, y0 + 34], fill=(255, 224, 224))
        g.text((x, y0 + 7), k[1:], font=F[11], fill=GREY, anchor="mm")
        g.text((x, y0 + 24), ch, font=F[16], fill=col, anchor="mm")
        if j % 5 == 0 and j: g.line([(x - w / 2, y0 + 2), (x - w / 2, y0 + 34)], fill=(210, 210, 210))
    note = "" if vals else "(項目の表なし)"
    g.text((4, y0 + 40), f"45項目: ○{cnt['o']} ×{cnt['x']} ？・－{cnt['q']} {note}  ？=分からない・まだ・付けられない －=対象外 紫◇=前の入り方 実験・観測専用・入ってよいではない", font=F[12], fill=GREY)


def hole_days(D, Te):
    """1時間足60本の中にある足の穴の日数(週末を除く)。無ければ 0。"""
    st = bars(D, "H1", 60, Te, False)[4]
    return sum(h for a, b, h in D.holes if b > st[0] and a < Te)


def card(D, no, sid, entry, after=False):
    sc = scene_bl(D, sid, entry) if sid.startswith("BL") else scene_bj(D, sid, entry)
    sg = sc["sg"]; im = Image.new("RGB", (W, H), (255, 255, 255)); g = ImageDraw.Draw(im)
    for tf, ja, n, box in PANELS: panel(g, D, sc, tf, ja, n, box, after)
    side, col = ("▲買い", BLUE) if sg > 0 else ("▼売り", SELL)
    g.text((6, 3), str(no), font=F[26], fill=BLACK)
    x = 12 + g.textlength(str(no), font=F[26])
    g.text((x, 3), side, font=F[26], fill=col); x += g.textlength(side, font=F[26]) + 10
    ename = dict(e0="e0=すぐ", e1="e1=1分の切り替わり", e2="e2=底・山・押しの後", c="終値で抜けた次の足", k="線に触れた瞬間")[sc["entry"]]
    g.text((x, 8), f"{sc['title']}  入り方 {ename}  {jst(sc['Te'], '%Y-%m-%d %H:%M')}(日本時間) {sid}" + ("  【入った後まで描いた絵】" if after else ""), font=F[16], fill=BLACK)
    t, c_ = headline(sc, sc["stop"], sc["tp"]); g.text((6, 33), t, font=F[18] if g.textlength(t, font=F[18]) < 740 else F[14], fill=c_)
    if sc["stop2"] is not None:
        t2, c2 = headline(sc, sc["stop2"], sc["tp"]); g.text((6, 57), f"損切りを押しの外: {t2}", font=F[12], fill=c2)
    if sc["t7"] is not None and (sc["tp"] is None or abs(sc["t7"] - sc["tp"]) > 5e-4):
        t2, c2 = headline(sc, sc["stop"], sc["t7"])
        far = sc["tp"] is None or sg * (sc["t7"] - sc["tp"]) > 0
        g.text((520, 57), f"{'遠い利確' if far else '別利確t7'}なら: {t2.split('  損切りが近すぎる')[0]}", font=F[11], fill=GREY)
    g.text((W - 6, 33), f"線から入る値段まで {sc['dist']:+.1f}pips", font=F[16], fill=BLACK, anchor="ra")
    days = hole_days(D, sc["Te"])
    if days:                                                     # 1時間足の枠の上の左(他の字と重ならない所)
        g.rectangle([108, 79, 300, 96], fill=(255, 255, 255)); g.text((112, 80), f"データの穴 {days:.1f}日", font=F[16], fill=RED)
    items_row(g, D, sid)
    im.info["hole"] = f"{days:.1f}" if days else ""
    return im


def stamp_of(p):
    if not p.exists(): return None
    with Image.open(p) as im: return im.info.get("bp")


def save_png(im, p, stamp, limit=300_000):
    info = PngImagePlugin.PngInfo(); info.add_text("bp", stamp)
    tmp = p.with_suffix(".tmp")
    info.add_text("hole", im.info.get("hole", ""))
    im.quantize(palette=PALIMG, dither=Image.Dither.NONE).save(tmp, "PNG", compress_level=9, pnginfo=info)
    assert tmp.stat().st_size <= limit, (p, tmp.stat().st_size)
    os.replace(tmp, p)


def card_stamp(r, after):
    return f"{r['id']}|{r['entry']}|{int(after)}"


def is_todo(r, out, after, force):
    return force or stamp_of(out / "cards" / f"{r['no']}.png") != card_stamp(r, after)


def render_part(todo, out, items, after):
    if not todo: return
    t0 = time.time(); D = Data([r["id"] for r in todo], items); t1 = time.time(); bad = []
    for r in todo:
        try:
            save_png(card(D, r["no"], r["id"], r["entry"], after), out / "cards" / f"{r['no']}.png", card_stamp(r, after))
        except Exception as ex:          # 1枚の失敗で全体を止めない。最後に失敗として出す
            bad.append((r["no"], r["id"], repr(ex)[:200])); (out / "cards" / f"{r['no']}.png").unlink(missing_ok=True)
    print(f"[係] 読み込み {t1 - t0:.1f}秒、{len(todo) - len(bad)}枚 {time.time() - t1:.1f}秒(1枚 {(time.time() - t1) / len(todo):.3f}秒)", flush=True)
    for b in bad: print("失敗", b, flush=True)
    if bad: sys.exit(1)


def sheets(rows, out, after):
    """一覧の順に6枚ずつ(2列×3段)。番号は札の左上の大きい字+ます目の枠。表を書く。"""
    man = []
    for s in range(0, len(rows), 6):
        group = rows[s:s + 6]; name = f"BP_{'after_' if after else ''}sheet_{s // 6 + 1:03d}.png"; p = out / "sheets" / name
        cards = [out / "cards" / f"{r['no']}.png" for r in group]
        cards = [c if stamp_of(c) == card_stamp(r, after) else None for r, c in zip(group, cards)]
        if any(cards):
            stamp = " ".join("-" if c is None else hashlib.sha256(c.read_bytes()).hexdigest() for c in cards)
            if stamp_of(p) != stamp:
                im = Image.new("RGB", (W * 2, H * 3), (255, 255, 255)); g = ImageDraw.Draw(im)
                for k, c in enumerate(cards):
                    x, y = (k % 2) * W, (k // 2) * H
                    if c is None: g.text((x + W // 2, y + H // 2), f"{group[k]['no']} {group[k]['id']} はまだ描けていない", font=F[26], fill=RED, anchor="mm")
                    else: im.paste(Image.open(c).convert("RGB"), (x, y))
                    g.rectangle([x, y, x + W - 1, y + H - 1], outline=BLACK, width=2)
                    g.rectangle([x + W - 62, y + 2, x + W - 3, y + 30], fill=BLACK); g.text((x + W - 32, y + 16), f"{k + 1}番", font=F[26], fill=(255, 255, 255), anchor="mm")
                save_png(im, p, stamp)
        for k, (r, c) in enumerate(zip(group, cards)):
            if c is not None:
                rel = lambda q: str(q.resolve().relative_to(ROOT)) if q.resolve().is_relative_to(ROOT) else str(q.resolve())
                man.append(dict(no=r["no"], id=r["id"], entry=r["entry"], picture=rel(c), sha256=hashlib.sha256(c.read_bytes()).hexdigest(),
                                sheet=rel(p) if p.exists() else "", pos=k + 1, hole=Image.open(c).info.get("hole", "")))
    pd.DataFrame(man).to_csv(out / f"step_bp_manifest{'_after' if after else ''}.csv", index=False)
    return man


def read_list(path):
    L = pd.read_csv(path, comment="#", dtype=str, keep_default_na=False)
    if "entry" not in L: L["entry"] = ""
    L["entry"] = [e or ("c" if i.startswith("BL") else "e0") for e, i in zip(L.entry, L.id)]
    assert L.no.is_unique, "no が重なっている"
    return L[["no", "id", "entry"]].to_dict("records")


def sample(path, seed=20270101):
    """試しの12場面: 水平4・斜め3・首2・三角3。売り買いは交互。結果の列は読まない。"""
    read = lambda f: pd.read_csv(TAB / f, comment="#", dtype=str, keep_default_na=False)
    P = read("step_bj_pre.csv.gz").merge(read("step_bj_e2.csv.gz")[["id", "e2_status"]], on="id")
    T3 = read("step_bl_tri.csv.gz"); rs = np.random.RandomState(seed); got = []; side = 0
    for kind, k, prefix in (("水平", 4, "水平の線"), ("斜め", 3, "斜めの線"), ("首", 2, "首")):
        q = P[P.line_name.str.contains(prefix) & (P.e0_status == "入る")]
        for j in range(k):
            want = ("買い", "売り")[side % 2]; side += 1
            entry = "e0" if j == 1 else "e2"
            z = q[(q.side == want) & (q.e2_status.isin(ENTER) if entry == "e2" else True)]
            y = z.iloc[rs.randint(len(z))]; got.append(dict(id=y.id, entry=entry, kind=kind))
    z = T3[(T3.pre_broken == "×") & (T3.c_status == "抜けた") & (T3.c_stop_ok == "置ける") & (T3.c_after_apex == "×") & (T3.c_break_key_first == T3.id)]
    for j in range(3):
        q = z[z.c_side == ("上", "下")[side % 2]]; side += 1
        got.append(dict(id=q.iloc[rs.randint(len(q))].id, entry="c", kind="三角"))
    rs.shuffle(got)
    U = pd.DataFrame([dict(no=f"BP_{k:04d}", **g) for k, g in enumerate(got, 1)])
    path.write_text(f"# 手順BP の試しの12場面。乱数の種 {seed}。結果の列は見ていない。\n"); U.to_csv(path, mode="a", index=False); print(U.to_string(index=False))


def main_table():
    """主の形: 場面は e2・損切り s6・利確 t10・2倍以上。三角は終値で抜けた次の足・同じく t10。結果の列は読まない。"""
    read = lambda f: pd.read_csv(TAB / f, comment="#", dtype=str, keep_default_na=False)
    P = read("step_bj_pre.csv.gz")[["id", "side", "line_name", "stop_s6"]].merge(read("step_bj_e2.csv.gz")[["id", "e2_status", "e2_t", "e2_px", "e2_spread_pips"]], on="id")
    P = P.merge(read("step_ba5_t10.csv.gz")[["id", "t10_px"]], on="id")
    m1, _c, d = A.load(); D = Data.__new__(Data); D.d, D.m = d, B.arrays(m1)
    t = D.m["t"]; D.holes = [(t[k], t[k + 1], open_hours(t[k], t[k + 1]) / 24) for k in np.flatnonzero(np.diff(t) >= np.timedelta64(24, "h")) if open_hours(t[k], t[k + 1]) >= 24]
    rows = []

    def add(i, form, kind, side, te, E, stop, tp, spread):
        sg = 1 if side == "買い" else -1
        if not sg * (E - stop) > 1e-9 or not sg * (tp - E) > 1e-9: return
        ok, _r, _g, rr = picture_gate.check(sg, E, stop, tp)
        if not ok: return
        days = hole_days(D, NS(te))
        rows.append({"id": i, "形": form, "線": kind, "side": side, "入る時刻_utc": str(NS(te))[:16], "入る値段": E, "損切り": stop, "利確": tp,
                     "倍率": round(rr, 2), "スプレッド": spread, "hole": f"{days:.1f}" if days else ""})
    for r in P[P.e2_status.isin(ENTER) & (P.stop_s6 != "") & (P.t10_px != "")].itertuples(index=False):
        add(r.id, "e2", r.line_name, r.side, r.e2_t, float(r.e2_px), float(r.stop_s6), float(r.t10_px), float(r.e2_spread_pips))
    Y = read("step_bl_tri.csv.gz")
    Y = Y[(Y.pre_broken == "×") & (Y.c_status == "抜けた") & (Y.c_stop_ok == "置ける") & (Y.c_t10_px != "") & (Y.c_after_apex == "×") & (Y.c_break_key_first == Y.id)]
    for r in Y.itertuples(index=False):
        k = int(np.searchsorted(t, NS(r.c_entry_t), "left"))
        add(r.id, "c", "三角", "買い" if r.c_side == "上" else "売り", r.c_entry_t, float(r.c_entry_px), float(r.c_stop_px), float(r.c_t10_px), round(100 * float(D.m["ao"][k] - D.m["bo"][k]), 1))
    R = pd.DataFrame(rows).merge(read("step_bn_events.csv.gz")[["id", "event_id", "event_main"]], on="id", how="left")
    head = "# 実験。観測専用 / READY通知不可 / 売買未使用。手順BP: 主の形(e2・s6・t10・2倍以上。三角は終値の形 c)。勝ち負けは出していない。時刻は UTC。同じ抜けの重なりは event_id で分かる(まとめていない)。\n"
    (TAB / "step_bp_main.csv").write_text(head); R.to_csv(TAB / "step_bp_main.csv", mode="a", index=False)
    print("行", len(R), dict(R["形"].value_counts()), "出来事(event_id)", R.event_id.nunique(), "穴あり", int((R.hole != "").sum()))


def sample2(path, seed=20270102):
    """前の12場面の後ろに、主の形から斜め・水平・首・三角を3つずつ足す(売り買い交互)。"""
    first = pd.read_csv(TAB / "step_bp_sample.csv", comment="#", dtype=str)
    M_ = pd.read_csv(TAB / "step_bp_main.csv", comment="#", dtype=str)
    rs = np.random.RandomState(seed); got = []; side = 0
    for kind in ("斜め", "水平", "首", "三角"):
        for _ in range(3):
            want = ("買い", "売り")[side % 2]; side += 1
            q = M_[M_["線"].str.contains(kind) & (M_.side == want) & ~M_.id.isin(set(first.id) | {g["id"] for g in got})]
            y = q.iloc[rs.randint(len(q))]; got.append(dict(id=y.id, entry=y["形"], kind=kind))
    rs.shuffle(got)
    U = pd.DataFrame([dict(no=f"BP_{k:04d}", **g) for k, g in enumerate(got, len(first) + 1)])
    path.write_text(f"# 手順BP の24場面。1〜12 は step_bp_sample.csv、13〜24 は主の形から乱数の種 {seed}。\n"); pd.concat([first, U]).to_csv(path, mode="a", index=False); print(U.to_string(index=False))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("mode", choices=["sample", "sample2", "main", "render"]); ap.add_argument("list", nargs="?")
    ap.add_argument("--out", default=str(ROOT / "docs/research/v7_scenes/step_bp")); ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--items", nargs="*", default=["items45_halfyear.csv.gz", "items45_2y_extra.csv.gz"])
    ap.add_argument("--limit", type=int, default=0, help="まだ無い札をこの枚数だけ描く(1コマンドを短くする)")
    ap.add_argument("--force", action="store_true"); ap.add_argument("--after", action="store_true")
    a = ap.parse_args()
    if a.mode == "sample":
        sample(Path(a.list or TAB / "step_bp_sample.csv")); return
    if a.mode == "main": main_table(); return
    if a.mode == "sample2": sample2(Path(a.list or TAB / "step_bp_sample2.csv")); return
    t0 = time.time(); rows = read_list(a.list); out = Path(a.out)
    if a.after: out = out / "after"
    for s in ("cards", "sheets"): (out / s).mkdir(parents=True, exist_ok=True)
    todo = [r for r in rows if is_todo(r, out, a.after, a.force)]
    if a.limit: todo = todo[:a.limit]
    n = max(1, min(a.workers, 2, len(todo) or 1))
    failed = False
    if todo:
        P = [Process(target=render_part, args=(todo[i::n], out, a.items, a.after)) for i in range(n)]
        for p in P: p.start()
        for p in P: p.join()
        failed = any(p.exitcode for p in P)
    man = sheets(rows, out, a.after)
    print(f"札 {len(man)}/{len(rows)}、一覧 {len(list((out / 'sheets').glob('*.png')))}枚、全体 {time.time() - t0:.1f}秒", flush=True)
    if failed: sys.exit("描けなかった札がある(上の「失敗」の行)")


if __name__ == "__main__":
    main()
