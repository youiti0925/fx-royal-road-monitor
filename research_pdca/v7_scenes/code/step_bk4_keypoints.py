"""実験。観測専用 / READY通知不可 / 売買未使用。手順BK4: 似た場面さがしの4点(A 抜ける前・B 抜けた後の一番遠い所・C 線へ戻った所・D 今)を全部の場面で取る。
勝ち負け・入った後の値動きは読まない。使うのは D(場面の時刻。三角は入る時刻)までに終わった5分足だけ。線は札(step_bp_cards)と同じ直線。

決め方(数字と定義は AI の仮):
  抜けた足 = 今の表の抜けの時刻の足(場面の足の中で最初に終値が先へ出た5分足)から、終値が線の先にあり続ける間さかのぼった、最初の足(288本まで)。三角は表の抜けの足。
  A = 抜けた足から後ろへたどり、その前に 3本分(物差し)以上の高い所が出るまでの一番安い所(売りは上下を裏返す)。後ろへは288本まで。三角は一番広い所(抜けない側の線の1点目の足)。
  C = 戻りの時刻(表の after_touch_t)の足から D までで一番線に近い(線の向こうへ一番入った)所。  D = 今の終値。
  B = 抜けた足から C までの一番遠い所。三角は戻りの時刻が無いので、B = 抜けた足から D までの一番遠い所、C = B から D。
  B と C が同じ足になる時は、C はその足の終値か、後の足(足の中の順が分からないため)。
  大きさが物差し1本分に足りなくても落とさない(注に書く)。物差し = 直近72本の5分足の高値−安値のまん中。
  波の数 = B から D の底の数(3本分以上の折り返しで分ける)。傾き = 線が1時間に何本分動くか(入る向きが +)。

python3 -B step_bk4_keypoints.py part i n / tri / merge / bk3 / cut i n / pics"""
import gzip
import importlib.util
import pickle
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


BP = _load("v7bk4bp", HERE / "code/step_bp_cards.py")
B, A, M, np, pd, TAB = BP.B, BP.A, BP.M, BP.np, BP.pd, BP.TAB
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/step_bk4")
OUT = ROOT / "docs/research/v7_scenes/step_bk4"
TF = BP.TF_MINUTES
MIN = np.timedelta64(1, "m")
BACK, REV, WAVE = 288, 3.0, 3.0
TABLE = TAB / "step_bk4_points.csv.gz"
NS = lambda v: np.datetime64(v, "ns")


def read(f):
    return pd.read_csv(TAB / f, comment="#", dtype=str, keep_default_na=False)


def kind_of(r):
    return "水平" if r.type == "4" else "首" if r.type in "23" else "斜め"


# ---------------- 線 ----------------
def row_line(d, T, r, sg):
    """-> (種類, 値(5分足の番号), 1時間あたりの値段の傾き)"""
    if r.type == "1":
        e, _w, ltf = M.row_line(d, T, r, sg); ln = e["ln"]; end = d.end[ltf]; e5 = d.end["M5"]
        return "斜め", (lambda j: BP.straight(ln, end, ltf, e5[j])), float(ln[3]) * 60 / TF[ltf]
    L = float(r.line_px)
    return kind_of(r), (lambda j: L), 0.0


# ---------------- 4点 ----------------
def unit(d, e):
    h, l = d.arr["M5"][1], d.arr["M5"][2]
    return float(np.median((h - l)[max(0, e - 71):e + 1]))


def wave_start(far, near, ic, u):
    """抜けた足 ic から後ろへ: 一番安い所(near)。その前に REV 本分以上高い所が出たら止める。-> (番号, 端に届いたか)"""
    best = ic
    for i in range(ic - 1, max(ic - BACK, 0) - 1, -1):
        if near[i] < near[best]: best = i
        elif far[i] - near[best] >= REV * u: return best, False
    return best, True


def after_b(near, closes, ib, e):
    """B と C が同じ足の時: 足の中の順は分からないので、その足は終値だけを B の後とする。-> (番号, 終値を使うか)"""
    w = near[ib:e + 1].copy(); w[0] = closes[ib]
    i = ib + int(np.argmin(w))
    return i, i == ib


def count_bottoms(far, near, b, e, u):
    falling, ext, n = True, near[b], 0
    peak = far[b]
    for i in range(b + 1, e + 1):
        if falling:
            ext = min(ext, near[i])
            if far[i] - ext >= WAVE * u: n += 1; falling, peak = False, far[i]
        else:
            peak = max(peak, far[i])
            if peak - near[i] >= WAVE * u: falling, ext = True, near[i]
    if falling and n and peak - ext >= WAVE * u: n += 1
    return max(n, 1)


def measure(d, sg, line, ia, ib, ic_, e, u, out, c_close=False):
    """4点の番号から、値段・線からの距離・大きさ・角度・長さ。"""
    h, l, c = d.arr["M5"][1], d.arr["M5"][2], d.arr["M5"][3]; end = d.end["M5"]
    pts = dict(A=(ia, l[ia] if sg > 0 else h[ia]), B=(ib, h[ib] if sg > 0 else l[ib]), C=(ic_, c[ic_] if c_close else l[ic_] if sg > 0 else h[ic_]), D=(e, c[e]))
    y = {}
    for k, (i, px) in pts.items():
        L = line(i); y[k] = sg * (float(px) - L) / u
        out.update({f"{k}_t": str(end[i])[:16], f"{k}_px": round(float(px), 3), f"{k}_line_px": round(L, 4), f"{k}_pips": round(100 * sg * (float(px) - L), 1), f"{k}_pos": round(y[k], 3)})
    for a, b in ("AB", "BC", "CD"):
        dy = y[b] - y[a]; dx = pts[b][0] - pts[a][0]
        out.update({f"{a}{b}_size": round(dy, 3), f"{a}{b}_angle": round(float(np.degrees(np.arctan(dy / max(dx, 1)))), 2), f"{a}{b}_bars": int(dx)})


def scene_row(d, x, r):
    """場面の行1つ。x=items の行(id, time_utc, side)、r=線の行。"""
    T = NS(x.time_utc); sg = 1 if x.side == "買い" else -1; e5 = d.end["M5"]
    o = dict(id=x.id, src="行", kind=kind_of(r), line_name=r.name, side=x.side, T=str(T)[:16], ok="×", reason="", note="")
    e = int(np.searchsorted(e5, T, "right")) - 1
    if e < 12: o["reason"] = "物差しに使う5分足が12本に足りない"; return o
    if not r.time_utc: o["reason"] = "抜けの時刻が無い"; return o
    brk = NS(r.time_utc)
    if brk > T: o["reason"] = "抜けの時刻が場面より後"; return o
    u = unit(d, e); o["unit_pips"] = round(100 * u, 2)
    _k, line, slope = row_line(d, T, r, sg)
    o["slope_per_h"] = round(sg * slope / u, 3)
    h, l, c = d.arr["M5"][1], d.arr["M5"][2], d.arr["M5"][3]
    far, near = (h, l) if sg > 0 else (-l, -h)
    i_brk = min(max(int(np.searchsorted(e5, brk, "right")) - 1, 0), e)
    i_from = int(np.searchsorted(e5, brk - TF.get(r.tf, 5) * MIN, "right"))
    ic = next((i for i in range(i_from, i_brk + 1) if sg * (c[i] - line(i)) > 0), i_brk)
    notes = []
    i0 = ic
    while ic > max(i0 - BACK, 0) and sg * (c[ic - 1] - line(ic - 1)) > 0: ic -= 1          # 実際に線をまたいだ足まで戻る
    o["table_break_ago_bars"] = e - i0
    if ic < i0: notes.append("表の抜けの時刻より前にまたいでいた")
    ia, edge = wave_start(far, near, ic, u)
    if edge: notes.append("Aは後ろの端(288本か足の始まり)")
    if e - ic >= BACK: notes.append("抜けが288本より前(Aは抜ける前ではない)")
    if r.after_touch_t:
        it = int(np.searchsorted(e5, NS(r.after_touch_t), "right")) - 1
        if it < ic: it = e; notes.append("戻りの時刻が抜けの足より前なので今までで見た")
    else: it = e; notes.append("戻りの時刻が無いので今までで見た")
    it = min(it, e)
    i_c = it + int(np.argmin(near[it:e + 1]))
    ib = ic + int(np.argmax(far[ic:i_c + 1]))
    c_close = False
    if ib == i_c: i_c, c_close = after_b(near, sg * c, ib, e)
    measure(d, sg, line, ia, ib, i_c, e, u, o, c_close)
    o["ok"] = "○"; o["break_ago_bars"] = e - ic
    n = count_bottoms(far, near, ib, e, u); o["bottoms"] = "一つ" if n == 1 else "二つ" if n == 2 else "三つ以上"
    if o["A_pos"] > 0: notes.append("Aが線の先側にある(抜ける前の形が無い)")
    if o["A_pos"] > -1: notes.append("Aが線の手前1本分に足りない")
    if o["B_pos"] < 1: notes.append("抜けの大きさが1本分に足りない")
    if i_c == e: notes.append("C=今の足")
    if c_close: notes.append("BとCが同じ足(Cはその足の終値)")
    o["note"] = " / ".join(notes)
    return o


def tri_row(d, y):
    o = dict(id=y["id"], src="三角", kind="三角", line_name=y["name"], side="", T="", ok="×", reason="", note="")
    if y["pre_broken"] == "○": o["reason"] = "見つけた時にはもう抜けていた(入る時刻が無い)"; return o
    if y["c_side"] not in ("上", "下"): o["reason"] = "抜けが無いか、両方の線を抜けた"; return o
    if not y["c_entry_t"]: o["reason"] = "抜けた次の足がまだ無い"; return o
    sg = 1 if y["c_side"] == "上" else -1; tf = y["tf"]; end = d.end[tf]; e5 = d.end["M5"]; T = NS(y["c_entry_t"])
    o.update(side="買い" if sg > 0 else "売り", T=str(T)[:16])
    e = int(np.searchsorted(e5, T, "right")) - 1
    if e < 12: o["reason"] = "物差しに使う5分足が12本に足りない"; return o
    u = unit(d, e); o["unit_pips"] = round(100 * u, 2)
    mine, other = ("upper", "lower") if sg > 0 else ("lower", "upper")
    ia_, ib_ = (int(np.searchsorted(end, NS(y[f"{mine}_{k}_t"]), "left")) for k in "ab")
    pa, pb = float(y[f"{mine}_a_px"]), float(y[f"{mine}_b_px"]); ln = (ia_, pa, ib_, (pb - pa) / (ib_ - ia_))
    line = lambda j: BP.straight(ln, end, tf, e5[j])
    o["slope_per_h"] = round(sg * ln[3] * 60 / TF[tf] / u, 3)
    h, l, c = d.arr["M5"][1], d.arr["M5"][2], d.arr["M5"][3]
    far, near = (h, l) if sg > 0 else (-l, -h)
    brk = NS(y["c_break_t"]); i_brk = int(np.searchsorted(e5, brk, "right")) - 1
    i_from = int(np.searchsorted(e5, brk - TF[tf] * MIN, "right"))
    ic = next((i for i in range(i_from, i_brk + 1) if sg * (c[i] - line(i)) > 0), i_brk)
    wide = NS(y[f"{other}_a_t"]); a0 = int(np.searchsorted(e5, wide - TF[tf] * MIN, "right")); a1 = int(np.searchsorted(e5, wide, "right"))
    if not a0 < a1 <= ic: o["reason"] = "一番広い所の5分足が無いか、抜けより後"; return o
    ia = a0 + int(np.argmin(near[a0:a1]))
    ib = ic + int(np.argmax(far[ic:e + 1]))
    i_c, c_close = after_b(near, sg * c, ib, e)
    measure(d, sg, line, ia, ib, i_c, e, u, o, c_close)
    o["ok"] = "○"; o["break_ago_bars"] = e - ic
    n = count_bottoms(far, near, ib, e, u); o["bottoms"] = "一つ" if n == 1 else "二つ" if n == 2 else "三つ以上"
    notes = ["入る時刻は抜けた直後(戻りがまだ無い)"]
    if c_close: notes.append("BとCが同じ足(Cはその足の終値)")
    if y["c_after_apex"] == "○": notes.append("線が交わった後の抜け")
    if o["B_pos"] < 1: notes.append("抜けの大きさが1本分に足りない")
    o["note"] = " / ".join(notes)
    return o


def rows_of(name):
    """-> [(items の行, 線の行)](step_bj_table.scene と同じ選び方)"""
    X, G = A.source(name)
    return [(x, next(G[(x.time_utc, x.side, x.rep_line_id)].sort_values(["after_touch_t", "time_utc"], kind="stable").itertuples(index=False)))
            for x in X.itertuples(index=False)]


def all_rows():
    return rows_of("halfyear") + rows_of("2y_extra")


# ---------------- BK3 との比べ ----------------
def bk3():
    """設計者の BK3 を読み込むだけ(書き換えない)。取れなかった理由を数え、水平の線で違う所を比べる。"""
    sys.path.insert(0, str(HERE / "code"))
    import step_bk3_keypoints_by_designer as K3
    bars = K3.S.B; bt = (bars.index + pd.Timedelta("5min")).values.astype("datetime64[ns]")
    R = pd.read_csv(TABLE, comment="#", dtype=str, keep_default_na=False)
    pos = {i: n for n, i in enumerate(K3.I.id)}
    why, cmp_ = {}, []
    for q in R[R.src == "行"].itertuples(index=False):
        n = pos.get(q.id)
        if n is None: why[q.id] = "BK3の対象外(足が72本に足りないか線の値が無い)"; continue
        k = K3.K[n]
        if k is None:
            P, u = K3.S.skeleton(K3.I.iloc[n]); r = K3.I.iloc[n]
            y = (np.array([p[1] for p in P]) - r.s * r.rep_line_px) / u
            w = [i for i in range(len(y) - 2) if y[i] < -1 and y[i + 1] > 1]
            if q.ok == "○" and int(q.break_ago_bars) >= BACK: why[q.id] = "抜けが288本より前"
            elif not w:
                if q.ok == "○" and (float(q.A_pos) > -1 or float(q.B_pos) < 1): why[q.id] = "抜けが小さい(線の手前か先が1本分に足りない)"
                elif q.kind == "斜め": why[q.id] = "その他: 斜めの線を平らに見ていて、抜けた波が無い"
                else: why[q.id] = "その他: 3本分の折り返しの骨組みに、抜けた波が無い"
            else:
                a = w[-1]; b = a + 1 + int(np.argmax(y[a + 1:-1]))
                why[q.id] = "その他: 一番遠い所が今の足" if b >= len(y) - 1 else "戻りの途中(C=今)"
            continue
        if q.kind != "水平" or q.ok != "○": continue
        x = k[0]; times = [str(bt[i])[:16] for i in x[:3]]
        mine = [q.A_t, q.B_t, q.C_t]
        diff = [nm for nm, a, b in zip("ABC", times, mine) if a != b]
        if not diff: cmp_.append((q.id, "同じ", "")); continue
        rr = K3.I.iloc[n]
        ic_t = str(NS(q.T) - int(q.break_ago_bars) * 5 * MIN)[:16]
        if times[0] >= ic_t: reason = "BK3は後でもう一度線をまたいだ波を拾っている"
        elif times[1] < ic_t: reason = "BK3は今の表の抜けより前の波を拾っている"
        elif "A" in diff and diff == ["A"]: reason = "Aだけ違う(3本分の折り返しの数え方)"
        elif "B" in diff: reason = "Bが違う(BK4は戻りより前の足の一番遠い所。BK3は骨組みの山)"
        elif "C" in diff: reason = "Cが違う(BK4は1本ずつの一番深い所。BK3は骨組みの後の最小)" if "A" not in diff else "AとCが違う(折り返しの数え方)"
        else: reason = "その他"
        cmp_.append((q.id, "・".join(diff), reason))
    R["bk3_had"] = R.id.map(lambda i: "" if i.startswith("BL") else "×" if i in why else "○")
    R["bk3_reason"] = R.id.map(why).fillna("")
    write(R)
    W = pd.Series(why); print("BK3で取れなかった行", len(W)); print(W.value_counts().to_string())
    print("そのうち BK4 で取れた", int((R[R.bk3_had == "×"].ok == "○").sum()))
    C = pd.DataFrame(cmp_, columns=["id", "diff", "reason"])
    print("水平の線で両方取れた行", len(C), "同じ(A・B・Cの時刻)", int((C["diff"] == "同じ").sum()))
    print(C[C["diff"] != "同じ"].reason.value_counts().to_string())
    print("違う点の組", C[C["diff"] != "同じ"]["diff"].value_counts().to_dict())
    d = A.load()[2]; j = np.searchsorted(bt, d.end["M5"]); j = np.minimum(j, len(bt) - 1); same = bt[j] == d.end["M5"]
    print("5分足の突き合わせ", int(same.sum()), "/", len(same), "高値の違う本数", int((np.abs(bars.h.values[j[same]] - d.arr["M5"][1][same]) > 5e-4).sum()))


def write(R):
    head = "# 実験。観測専用 / READY通知不可 / 売買未使用。手順BK4 の4点。時刻は5分足の終わり(UTC)。pos・size は物差しの何本分、pips は線からの距離(入る向きが +)。勝ち負けは読んでいない。決め方は code/step_bk4_keypoints.py の頭。\n"
    TABLE.write_bytes(gzip.compress((head + R.to_csv(index=False)).encode(), mtime=0))


# ---------------- 絵 ----------------
def pick(R, seed=20270103):
    rs = np.random.RandomState(seed); got = []
    ok = R[R.ok == "○"]
    for kind, k, old in (("水平", 4, 2), ("斜め", 4, 2), ("首", 2, 1), ("三角", 2, 0)):
        if kind == "三角": parts = [(ok[ok.kind == kind], k)]
        else: parts = [(ok[(ok.kind == kind) & (ok.bk3_had == "×")], old), (ok[(ok.kind == kind) & (ok.bk3_had == "○")], k - old)]
        for q, n in parts:
            got += list(q.id.values[rs.choice(len(q), n, replace=False)])
    rs.shuffle(got)
    return got


def pics():
    from PIL import Image, ImageDraw
    F = BP.F; R = pd.read_csv(TABLE, comment="#", dtype=str, keep_default_na=False).set_index("id", drop=False)
    ids = pick(R.reset_index(drop=True)); _m1, _c, d = A.load(); tri = read("step_bl_tri.csv.gz").set_index("id", drop=False)
    rows = {x.id: (x, r) for x, r in all_rows()}
    W, H = 900, 520; OUT.mkdir(parents=True, exist_ok=True); cards = []
    e5 = d.end["M5"]; O, Hi, Lo, C = d.arr["M5"]
    for no, i in enumerate(ids, 1):
        q = R.loc[i]; sg = 1 if q.side == "買い" else -1
        idx = {k: int(np.searchsorted(e5, NS(q[f"{k}_t"]), "left")) for k in "ABCD"}
        e = idx["D"]; a = max(0, idx["A"] - max(10, (e - idx["A"]) // 10))
        if i.startswith("BL"):
            y = tri.loc[i]; tf = y.tf; end = d.end[tf]; lines = []
            for tag, col in (("upper", BP.GOLD), ("lower", BP.PURPLE)):
                ia, ib = (int(np.searchsorted(end, NS(y[f"{tag}_{k}_t"]), "left")) for k in "ab")
                pa, pb = float(y[f"{tag}_a_px"]), float(y[f"{tag}_b_px"]); ln = (ia, pa, ib, (pb - pa) / (ib - ia))
                lines.append((col, lambda j, ln=ln, end=end, tf=tf: BP.straight(ln, end, tf, e5[j]) if e5[j] >= end[ln[0]] else None))
        else:
            x, r = rows[i]; _k, line, _s = row_line(d, NS(q["T"]), r, sg)
            start = NS(r.a_t) if r.type in "123" else None
            lines = [(BP.GOLD, lambda j, line=line, start=start: line(j) if start is None or e5[j] >= start else None)]
        im = Image.new("RGB", (W, H), (255, 255, 255)); g = ImageDraw.Draw(im)
        n = e - a + 1; x0, x1, y0, y1 = 8, W - 70, 84, H - 24; slot = (x1 - x0) / (n + 2); X = lambda j: x0 + (j - a + .5) * slot
        vals = [[fn(j) for j in range(a, e + 1)] for _c_, fn in lines]
        pxs = [float(q[f"{k}_px"]) for k in "ABCD"]
        lo = min([float(Lo[a:e + 1].min())] + pxs + [v[-1] for v in vals]); hi = max([float(Hi[a:e + 1].max())] + pxs + [v[-1] for v in vals])
        pad = .08 * (hi - lo); lo, hi = lo - pad, hi + pad; Y = lambda v: y1 - (v - lo) / (hi - lo) * (y1 - y0)
        bw = max(1, int(slot * .6))
        for j in range(a, e + 1):
            col = BP.UP if C[j] >= O[j] else BP.DOWN; x = int(round(X(j)))
            g.line([(x, Y(Hi[j])), (x, Y(Lo[j]))], fill=col, width=1)
            g.rectangle([x - bw // 2, Y(max(O[j], C[j])), x - bw // 2 + bw - 1, max(Y(min(O[j], C[j])), Y(max(O[j], C[j])) + 1)], fill=col)
        for (col, _fn), v in zip(lines, vals):
            seg = []
            for j, val in zip(range(a, e + 1), v):
                if val is None or not lo <= val <= hi:
                    if len(seg) > 1: g.line(seg, fill=col, width=2)
                    seg = []; continue
                seg.append((X(j), Y(val)))
            if len(seg) > 1: g.line(seg, fill=col, width=2)
            if v[-1] is not None: g.text((x1 + 3, Y(v[-1])), f"線{v[-1]:.3f}", font=F[12], fill=col, anchor="lm")
        pts = [(X(idx[k]), Y(float(q[f"{k}_px"]))) for k in "ABCD"]
        g.line(pts, fill=BP.BLACK, width=3)
        placed = []
        for k, (px_, py_) in zip("ABCD", pts):
            g.ellipse([px_ - 4, py_ - 4, px_ + 4, py_ + 4], fill=BP.BLACK)
            up = (k == "B") == (sg > 0)
            if k == "D": up = sg > 0
            for off, dx in [(o_, d_) for d_ in (0, 1, -1, -2, -3) for o_ in (20, 40, -20, -40)]:
                cx = min(max(px_ + dx * 24, x0 + 12), x1 - 12); cy = min(max(py_ - off if up else py_ + off, y0 + 12), y1 - 12)
                if all(abs(cx - a_) > 22 or abs(cy - b_) > 22 for a_, b_ in placed): break
            placed.append((cx, cy)); g.line([(px_, py_), (cx, cy)], fill=BP.RED, width=1)
            g.rectangle([cx - 10, cy - 11, cx + 10, cy + 11], fill=(255, 255, 255), outline=BP.RED); g.text((cx, cy), k, font=F[18], fill=BP.RED, anchor="mm")
        g.text((8, 4), f"{no}番  {i}  {q.side}  {q.line_name}  D={BP.jst(NS(q['T']), '%Y-%m-%d %H:%M')}(日本時間)  5分足{n}本", font=F[16], fill=BP.BLACK)
        g.text((8, 26), "線から(物差し何本分) " + " ".join(f"{k}{float(q[k + '_pos']):+.1f}" for k in "ABCD") + f"   物差し{float(q.unit_pips):.1f}pips  底の数 {q.bottoms}  傾き {float(q.slope_per_h):+.2f}本/時", font=F[14], fill=BP.BLACK)
        g.text((8, 46), "  ".join(f"{a_}→{b_} 大きさ{float(q[a_ + b_ + '_size']):+.1f} 角度{float(q[a_ + b_ + '_angle']):+.0f}° 長さ{q[a_ + b_ + '_bars']}" for a_, b_ in ("AB", "BC", "CD")), font=F[13], fill=BP.BLACK)
        g.text((8, 64), ("BK3では取れなかった: " + q.bk3_reason if q.bk3_had == "×" else "BK3でも取れた" if q.bk3_had == "○" else "三角") + (f"  注: {q.note}" if q.note else ""), font=F[12], fill=BP.GREY)
        step = max(1, n // 7)
        for j in range(a + step // 2, e + 1, step): g.text((X(j), H - 6), BP.jst(e5[j] - 5 * MIN, "%d日%H:%M"), font=F[11], fill=BP.GREY, anchor="ms")
        g.rectangle([0, 0, W - 1, H - 1], outline=BP.BLACK)
        cards.append(im)
    for s in range(2):
        sheet = Image.new("RGB", (W * 2, H * 3), (255, 255, 255))
        for k, im in enumerate(cards[s * 6:s * 6 + 6]): sheet.paste(im, ((k % 2) * W, (k // 2) * H))
        p = OUT / f"BK4_sheet_{s + 1}.png"; sheet.quantize(palette=BP.PALIMG, dither=Image.Dither.NONE).save(p, "PNG", compress_level=9)
        assert p.stat().st_size <= 300_000, p.stat().st_size; print(p, p.stat().st_size)
    print(ids, "BK3で取れなかった/三角:", sum(R.loc[i].bk3_had != "○" for i in ids))


if __name__ == "__main__":
    WORK.mkdir(parents=True, exist_ok=True); mode = sys.argv[1]
    if mode == "part":
        i, n = int(sys.argv[2]), int(sys.argv[3]); _m1, _c, d = A.load()
        got = [scene_row(d, x, r) for x, r in all_rows()[i::n]]
        (WORK / f"part_{i}_{n}.pkl").write_bytes(pickle.dumps(got)); print("part", i, len(got))
    elif mode == "merge":
        rows = [r for f in sorted(WORK.glob("part_*.pkl")) for r in pickle.loads(f.read_bytes())]
        ids = [x.id for x, _r in all_rows()]; by = {r["id"]: r for r in rows}; assert len(by) == len(ids) == 9585
        _m1, _c, d = A.load(); T = [tri_row(d, y) for y in read("step_bl_tri.csv.gz").to_dict("records")]
        R = pd.DataFrame([by[i] for i in ids] + T)
        for c_ in [c_ for c_ in R.columns if c_.endswith("_bars")]: R[c_] = R[c_].map(lambda v: "" if pd.isna(v) else int(v))
        write(R)
        for nm, q in (("場面の行", R[R.src == "行"]), ("三角", R[R.src == "三角"])):
            print(nm, len(q), "取れた", int((q.ok == "○").sum()), q[q.ok != "○"].reason.value_counts().to_dict())
            g = q[q.ok == "○"]
            print("  注", pd.Series([n for v in g.note for n in v.split(" / ") if n]).value_counts().to_dict())
            print("  底の数", g.bottoms.value_counts().to_dict(), "傾き(絶対値)中央/上1割", g.slope_per_h.abs().quantile([.5, .9]).round(2).tolist())
    elif mode == "bk3": bk3()
    elif mode == "cut":
        i, n = int(sys.argv[2]), int(sys.argv[3]); m1, _c, d = A.load()
        rows = all_rows(); tri = read("step_bl_tri.csv.gz"); tri = tri[(tri.pre_broken == "×") & tri.c_side.isin(["上", "下"]) & (tri.c_entry_t != "")]
        rs = np.random.RandomState(7)
        pick_ = [("行", rows[k]) for k in rs.choice(len(rows), 180, replace=False)] + [("三角", y) for y in tri.iloc[rs.choice(len(tri), 20, replace=False)].to_dict("records")]
        bad, done = [], 0
        for kind, item in pick_[i::n]:
            T = pd.Timestamp(item[0].time_utc if kind == "行" else item["c_entry_t"])
            m2 = m1[m1.t < T].reset_index(drop=True); d2 = A.read.prep(A.read.v5.C(m2, T)) if hasattr(A, "read") else BP.E2.A.read.prep(BP.E2.A.read.v5.C(m2, T))
            full = scene_row(d, *item) if kind == "行" else tri_row(d, item)
            cut = scene_row(d2, *item) if kind == "行" else tri_row(d2, item)
            done += 1
            diff = [k for k in set(full) | set(cut) if str(full.get(k)) != str(cut.get(k))]
            if diff: bad.append((full["id"], diff[:6], [(full.get(k), cut.get(k)) for k in diff[:3]]))
        print("後の足を消して作り直し", done, "違う行", len(bad), bad[:5])
    else: pics()
