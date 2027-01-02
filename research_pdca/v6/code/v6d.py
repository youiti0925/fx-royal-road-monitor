"""実験。観測専用 / READY通知不可 / 売買未使用。
v6d: v6c を呼び、違う所だけ差し替える。勝ち負け・出方は計算しない。入る分より後の値は使わない。
  N = 首にも K23(線の定義): 止まり2回以上・首の点ができてからの終値の抜け3回未満
  W = 折り返し(turn)の合図を「安値L → 戻りの山H1(左右2本) → Lより高い安値L2 → H1を終値で超える」にする。損切りは L2 の外(M431)。前の1本の合図は記録だけ
  M = 向き(日足・4時間): 下向きは、一番新しい下げ(最後の下への切り替えの前の高値から)の61.8%を終値で取り戻すまで下のまま(M450)。下への切り替えは M166 のまま
V6D=NWM python -B v6d.py scan A B DIR   /   python -B v6d.py cut CSV A B OUT"""
import os
import sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import v6c                                                  # noqa: E402
from v6c import v6, v6b, v5, v4, np, pd, Z, BUF, mir, EPS, BOTTOMS, TURN_BROKE, OUT_PIPS  # noqa: E402

FL = os.environ.get("V6D", "NWM")
dow = v6c.dow
FLIP_BACK = .618                 # 下→上に戻すのに要る戻し(設計役の指示・M450)
PV = 2                           # H1・L2 の山谷: 左右この本数
MAXLEN = 288                     # L から合図まで最長 24 時間(AI)
_p = dict(eval=v6b.evaluate, row=v6b.row, pairs=v6c.turn_pairs, scan=v6.turn_scan, flips=v6c.flip_turns_c, side=v4.C.side)


# ---------------- M: 向き ----------------
def held(x):
    """-> 足ごとの向き。M166 の向きを使い、下から上へは「下げの始まりの高値 → 一番安値」の61.8%を終値で戻すまで切り替えない。"""
    D = dow.direction(x); raw, org = D["state"], D["origin"]
    h, l, c = x.h.values, x.l.values, x.c.values
    out = np.zeros(len(x), dtype=int); s = 0; top = bot = 0.0
    for i in range(len(x)):
        r = int(raw[i])
        if r == -1 and (i == 0 or raw[i - 1] != -1):       # M166 の下への切り替えのたびに「一番新しい下げ」を取り直す
            s = -1; o = int(org[i]); top = float(h[o]); bot = float(l[o:i + 1].min())
        elif s == -1:
            bot = min(bot, l[i])
            if r == 1 and top > bot and (c[i] - bot) / (top - bot) >= FLIP_BACK: s = 1
        else:
            s = r
        out[i] = s
    return out


def tf_bars(c, tf):
    return (c.bars["D"], c.tfend["D"]) if tf == "D" else v6c.full(c, tf)


def side_held(self, tf, k):
    if tf not in ("D", "H4"): return _p["side"](self, tf, k)     # 1時間足は M166 のまま
    x, end = tf_bars(self, tf)
    st = self.m(("held", tf), lambda: held(x))
    n = int(np.searchsorted(end, self.d.end["M5"][k], "right"))
    s = 0 if n < 30 else int(st[n - 1])
    return s, np.nan, s


# ---------------- W: 安値 → 山 → 高い安値 → 山超え ----------------
def dow_pairs(c, sg):
    """-> {(k, j): (p=H1, q=L2)}。j=安値L。k までの足だけで決まる。"""
    def f():
        lo_, hi_, cl_, _ = mir(c.d, sg)
        lo, hi, cl = lo_.tolist(), hi_.tolist(), cl_.tolist()
        out = {}; n = c.d.n
        for j in range(PV, n - 1):
            if not (lo[j] <= lo[j - 1] and lo[j] < lo[j + 1]): continue
            p = j + 1                                              # これまでの一番高い足
            for k in range(j + 2, min(n, j + MAXLEN)):
                if lo[k] <= lo[j]: break
                if k - p >= 3 and cl[k] > hi[p] and p - PV >= 0 and hi[p] >= max(hi[p - PV:p]):
                    q = min(range(p + 1, k), key=lambda i: (lo[i], -i))
                    if lo[q] > lo[j] and lo[q] <= min(lo[q - PV:q]) and lo[k] >= lo[q]:
                        out[(k, j)] = (p, q); break
                if hi[k] > hi[p]: p = k
                if hi[k] > lo[j] + 2 * Z + OUT_PIPS + EPS: break      # どの線から見ても帯を出た
        return out
    return c.m(("dowpairs", sg), f)


def stays(c, sg, L, k, j):
    """L の後、合図の足の前までに値段が線の帯から10pipsより離れていない。"""
    hi = mir(c.d, sg)[1]
    return not (hi[j + 1:k] > L + Z + OUT_PIPS + EPS).any()


def turn_scan_d(c, sg, line, a, b):
    lo, hi, cl, op = mir(c.d, sg); L = sg * line
    best = {}
    for k, j in _p["scan"](c, sg, line, a, b)[0]:
        best[k] = (1, 0.0, j)                                       # 弱い(前の1本の合図)
    for (k, j), _ in dow_pairs(c, sg).items():
        if not (a <= j < b) or abs(lo[j] - L) > Z + EPS or not stays(c, sg, L, k, j): continue
        if (cl[a:k + 1] < L - TURN_BROKE - EPS).any(): continue
        key = (0, float(lo[j]), j)
        if k not in best or key < best[k]: best[k] = key
    return [(k, best[k][2]) for k in sorted(best)], 0


def pairs_union(c, sg):
    def f():
        return sorted(set(_p["pairs"](c, sg)) | set(dow_pairs(c, sg)))
    return c.m(("pairs6d", sg), f)


def flip_turns_d(c, size):
    def f():
        out, sk = _p["flips"](c, size)
        best = {}
        for x in out:
            sg, k, j = x["sg"], x["k"], x["j"]; L = sg * x["fl"]["line"]
            lo = mir(c.d, sg)[0]
            if (k, j) in dow_pairs(c, sg) and stays(c, sg, L, k, j): key = (0, float(lo[j]))
            elif (k, j) in c.m(("weakset", sg), lambda: set(_p["pairs"](c, sg))): key = (1, 0.0)
            else: continue
            ident = (v6.flip_r(size, x["fl"])["cid"], k)
            if ident not in best or key < best[ident][0]: best[ident] = (key, x)
        return [x for _, x in sorted(best.values(), key=lambda t: (t[1]["k"], t[1]["fl"]["tf"], t[1]["fl"]["q"]))], sk
    return c.m(("flips6d", size), f)


# ---------------- N: 首の K23 ----------------
def neck_k23(c, r, k):
    tf = v5.ttf_of(r); L = r["line"]
    j0 = min(b for nm, b, _ in r["pts"] if nm not in BOTTOMS)
    o, h, l, cl = c.arr[tf]
    z0 = max(0, c.n_at(tf, c.d.end["M5"][j0]) - 1); a = max(0, z0 - dict(H4=60, H1=240, M15=960)[tf]); z = c.n_at(tf, c.d.end["M5"][k])

    def f():
        got, passes = v5.touch_events(o, h, l, cl, c.X["atr"][tf], L, a, z)
        s = np.where(cl[z0:z] > L + Z, 1, np.where(cl[z0:z] < L - Z, -1, 0)); idx = np.flatnonzero(s != 0)
        ch = [int(z0 + i) for i in idx[1:][np.diff(s[idx]) != 0]]
        return dict(tf=tf, line=L, touches=len(got), marks=[int(q) for q, _ in got], passes=len(passes), breaks=len(ch), break_bars=ch, z0=int(z0),
                    role=sum(1 for _, s_ in got if s_ == -r["sg"]), k23=bool(len(got) >= 2 and len(ch) < 3))
    return c.m(("neckk23", tf, L, a, z0, z, r["sg"]), f)


def evaluate_d(c, size, r, k, strategy, iL, s, q, st, pats):
    out = _p["eval"](c, size, r, k, strategy, iL, s, q, st, pats)
    if out is None: return None
    km, f, v = out; sg = r["sg"]; x = v["x"]
    if "N" in FL and r["type"] != "flip":
        nk = neck_k23(c, r, k)
        f["K23"] = nk["k23"]
        v["k23_on"].update({a: nk[a] for a in ("tf", "line", "touches", "marks", "breaks", "break_bars", "role")})
    ko = v["k23_on"]; ko["f"] = ko["f"][:1] + (int(ko["touches"] >= 3), ko["f"][2], int(ko["breaks"] < 3))
    x["trigger_kind"] = "-"; x["L"] = x["H1"] = x["L2"] = None; x["to_L_pips"] = None
    f["DOW"] = True
    if strategy == "turn":
        lo, hi, _, _ = mir(c.d, sg); L = sg * r["line"]
        hit = dow_pairs(c, sg).get((k, iL)) if "W" in FL else None
        ok = hit is not None and stays(c, sg, L, k, iL)
        x["trigger_kind"] = "dow" if ok else "weak"; x["L"] = int(iL)
        if "W" in FL: f["DOW"] = bool(ok)
        if ok:
            p, qq = hit; x["H1"], x["L2"] = int(p), int(qq)
            _, e, spread = v4.entry_at(c, r, k)
            stop_s = float(lo[qq]) - spread - BUF; risk = sg * e - stop_s
            t = v["target"]
            rr = float((sg * t - sg * e) / risk) if t is not None and risk > 0 else 0.0
            v.update(stop=round(sg * stop_s, 3), stop_bar=int(qq), stop_pips=round(100 * risk, 1), rr=round(rr, 2),
                     stop_x_h=None if r["type"] == "flip" else round(100 * risk / q["height"], 2),
                     stop_name="L2の外" ,
                     rr_mm=round(float((sg * v["mm"] - sg * e) / risk), 2) if v["mm"] is not None and risk > 0 else 0.0)
            f["K56"] = bool(t is not None and risk > 0 and rr >= 2.0 - EPS)
            x["to_L_pips"] = round(100 * (sg * e - float(lo[iL])), 1)
    return km, f, v


def row_d(c, size, r, s, q, st, k, strategy, iL, visit, out):
    o = _p["row"](c, size, r, s, q, st, k, strategy, iL, visit, out)
    x = out[2]["x"]
    o.update(trigger_kind=x["trigger_kind"], to_L_pips=x["to_L_pips"], L_bar=x["L"], H1_bar=x["H1"], L2_bar=x["L2"], k23_3plus=int(out[2]["k23_on"]["touches"] >= 3),
             DOW=int(out[1]["DOW"]), K23=int(out[1]["K23"]))
    return o


if "M" in FL: v4.C.side = side_held
if "W" in FL:
    v6.turn_scan = turn_scan_d
    v6c.turn_pairs = pairs_union
    v6b.flip_turns = flip_turns_d
v6b.evaluate = evaluate_d
v6b.row = row_d
if "N" in FL and "K23" not in v6b.STOPS: v6b.STOPS.append("K23")
if "W" in FL and "DOW" not in v6b.STOPS: v6b.STOPS.append("DOW")

if __name__ == "__main__":
    v6b.main(sys.argv[1:])
