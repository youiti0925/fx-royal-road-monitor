"""実験。観測専用 / READY通知不可 / 売買未使用。
v6c: v6b を呼び、違う所だけ差し替える。勝ち負け・出方は計算しない。入る分より後の値は使わない。
  T = 折り返しの合図: 線の帯(±3pips)の中の安値 L の後、L を下回らずに「前の足の高値を終値で超える」5分足(売りは逆)
  G = 役割が変わった線は K23(判断の時点で 止まり2回以上・終値の抜け3回未満)を満たす物だけ
  D = 向き(K08 他)を持ち主の決まり M166(dow.direction)にする + 2022-02-11 より前の足(2021年と2022年1-2月)で H4/H1 の向きと K06 の ATR を温める
環境変数 V6C で T/G/D を選ぶ(入りの減り方を数えるため)。既定は TGD。
V6C=TGD python -B v6c.py scan A B DIR   /   python -B v6c.py cut CSV A B OUT"""
import os
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE / "code"))
import v6b                                                  # noqa: E402
from v6b import v6, v5, v4, np, pd, JST, Z, BUF, DTF, mir, EPS, MARGIN, TURN_NEAR, TURN_BROKE, FLIP_TFS, BOTTOMS  # noqa: E402
sys.path.append(str(ROOT / "research_pdca/dir_warmup/code"))
sys.path.append(str(ROOT / "src"))
import warm                                                 # noqa: E402  (read only: 古い足は向きと ATR の下準備だけ)
from fx_monitor.structure import waves                      # noqa: E402  (read only: 前のアプリ側の波の骨格)
from fx_monitor.market.bars import BarArray                 # noqa: E402
from fx_monitor.research.c2 import patterns_c2             # noqa: E402  (read only: 二つ/三つ/三尊の呼び名)
assert not [m for m in sys.modules if m.startswith("fx_monitor.execution")]

FLAGS = os.environ.get("V6C", "TGD")
dow = v4.upper.dow
OUT_PIPS = .10                  # 線の帯から 10pips より離れたら「線を出た」
_b = dict(eval=v6b.evaluate, answers=v6b.answers, row=v6b.row, turn_scan=v6.turn_scan, flip_turns=v6b.flip_turns,
          side=v4.C.side, crisis=v4.C.crisis)


# ---------------- 温めた H4 / H1(窓より前の足を前に足すだけ) ----------------
def pre_bars(tf):
    if tf not in warm._CACHE.setdefault("pre", {}):
        m = pd.concat([warm.read_old(2021), warm.current_m1()], ignore_index=True)
        b = warm.own.bars(m, tf)
        start, end = pd.DatetimeIndex(b["start"]), pd.DatetimeIndex(b["end"])
        keep = np.ones(len(start), bool)
        if tf == "H4":
            ny = start.tz_localize("UTC").tz_convert("America/New_York")
            keep = ~np.asarray((ny.dayofweek == 4) & (ny.hour >= 17))
        warm._CACHE["pre"][tf] = pd.DataFrame(dict(t=(start + JST)[keep], end=end[keep], **{k: b[k][keep] for k in "ohlc"}))
    return warm._CACHE["pre"][tf]


def full(c, tf):
    """-> (窓より前の足 + c の足, end の配列)。c の足が打ち切ってあれば、その通り打ち切られる。"""
    def f():
        x = c.X[tf][["t", "end", "o", "h", "l", "c"]]
        p = pre_bars(tf); p = p[p.t < x.t.iat[0]]
        y = pd.concat([p, x], ignore_index=True)
        return y, y.end.values.astype("datetime64[ns]")
    return c.m(("full", tf), f)


def side_m166(self, tf, k):
    T = self.d.end["M5"][k]
    if tf == "D": x, end = self.bars["D"], self.tfend["D"]
    else: x, end = full(self, tf)
    st = self.m(("dowfull", tf), lambda: dow.direction(x)["state"])
    n = int(np.searchsorted(end, T, "right"))
    s = 0 if n < 30 else int(st[n - 1])
    return s, np.nan, s


def crisis_warm(self, T):
    (h1, e1), (h4, e4) = full(self, "H1"), full(self, "H4")
    n1, n4 = int(np.searchsorted(e1, T, "right")), int(np.searchsorted(e4, T, "right"))
    return self.m(("crw", n1, n4), lambda: v4.upper.sharp_move(dict(H1=h1.iloc[max(0, n1 - 100):n1].reset_index(drop=True),
                                                                   H4=h4.iloc[max(0, n4 - 1500):n4].reset_index(drop=True))))


# ---------------- T: 折り返しの合図 ----------------
def turn_pairs(c, sg):
    """-> [(k, j)]: 前の合図より後の一番安い足 j の後、最初に「前の足の高値を終値で超えた」足 k。j..k の間に j を下回る足はない。"""
    def f():
        lo, hi, cl, _ = mir(c.d, sg)
        lo, hi, cl = lo.tolist(), hi.tolist(), cl.tolist()
        out = []; j = 0
        for k in range(1, c.d.n):
            if j is None or lo[k] <= lo[j]: j = k
            elif cl[k] > hi[k - 1]:
                out.append((k, j)); j = None
        return out
    return c.m(("pairs6c", sg), f)


def turn_scan_c(c, sg, line, a, b):
    lo, hi, cl, op = mir(c.d, sg); L = sg * line
    out = []
    for k, j in turn_pairs(c, sg):
        if not (a <= j < b): continue
        if abs(lo[j] - L) > Z + EPS: continue
        if (cl[a:k + 1] < L - TURN_BROKE - EPS).any(): continue
        out.append((k, j))
    return out, 0


# ---------------- G: K23 を判断の時点で ----------------
def line_k23(c, fl, k):
    """線の足で、抜けの約10日前から判断の足まで: 止まった回数と、終値が線の帯の反対へ移った回数。"""
    tf, L = fl["tf"], fl["line"]
    o, h, l, cl = c.arr[tf]
    z0 = c.n_at(tf, c.d.end["M5"][fl["brk"] - 1]); a = max(0, z0 - dict(H4=60, H1=240, M15=960)[tf]); z = c.n_at(tf, c.d.end["M5"][k])

    def f():
        got, passes = v5.touch_events(o, h, l, cl, c.X["atr"][tf], L, a, z)
        s = np.where(cl[a:z] > L + Z, 1, np.where(cl[a:z] < L - Z, -1, 0)); idx = np.flatnonzero(s != 0)
        ch = [int(a + i) for i in idx[1:][np.diff(s[idx]) != 0]]
        return dict(touches=len(got), marks=[int(q) for q, _ in got], passes=len(passes), breaks=len(ch), break_bars=ch, a=int(a),
                    k23=bool(len(got) >= 2 and len(ch) < 3))
    return c.m(("k23at", tf, L, a, z), f)


def flip_turns_c(c, size):
    if "T" not in FLAGS and "G" not in FLAGS: return _b["flip_turns"](c, size)

    def f():
        d = c.d; tf = DTF[size]; out = []
        for sg in (1, -1):
            lines = [fl for ftf in FLIP_TFS[size] for fl in v6.flips(c, ftf, sg) if fl["brk"] >= 0]
            if not lines: continue
            LL = np.array([sg * fl["line"] for fl in lines]); BK = np.array([fl["brk"] for fl in lines])
            lo, hi, cl, op = mir(d, sg)
            if "T" in FLAGS: pairs = turn_pairs(c, sg)
            else:
                isl = np.flatnonzero((lo[1:-2] <= lo[:-3]) & (lo[2:-1] >= lo[1:-2]) & (lo[3:] >= lo[1:-2])) + 1
                pairs = [(int(j) + 2, int(j)) for j in isl]
            last = {}
            for k, j in pairs:
                hit = np.flatnonzero((np.abs(lo[j] - LL) <= Z + EPS) & (BK < j))
                if not len(hit): continue
                g = c.flow(size, sg, k)
                if isinstance(g, str): continue
                F, S, fbar = g["F"], g["S"], g["fbar"]; leg = g["leg"]
                if not fbar < j: continue
                start5 = int(np.searchsorted(d.end["M5"], (c.X[tf].t.iat[leg["s"]] - JST).to_datetime64(), "right"))
                ok = [i for i in hit if sg * S < LL[i] < sg * F and start5 <= BK[i] <= fbar and not (cl[fbar:k + 1] < LL[i] - TURN_BROKE - EPS).any()]
                if not ok: continue
                got = v4.entry_at(c, dict(sg=sg), k)
                if got is None: continue
                best = None
                order = sorted(ok, key=lambda i: (abs(lo[j] - LL[i]), i))
                for i in (order if "G" in FLAGS else order[:6]):
                    fl = lines[i]
                    at = line_k23(c, fl, k) if "G" in FLAGS else None
                    if at is not None and not at["k23"]: continue
                    det = v6.flip_detail(c, fl); cross = len(v5.crossings(c, fl["line"], k))
                    if at is not None: det = dict(det, **{x: at[x] for x in ("touches", "marks", "passes", "breaks", "break_bars", "k23")})
                    q_ = bool(det["k36"] and det["k23"] and cross < v5.CROSS_MAX)
                    if best is None or (q_ and not best[0]): best = (q_, i, fl, det, cross)
                    if q_: break
                if best is None: continue
                q_, i, fl, det, cross = best
                L = float(LL[i])
                if "T" not in FLAGS:                                 # v6b の合図の時は v6b の「一度の訪れ・追いかけ」の扱い
                    key = (fl["tf"], fl["q"])
                    if key in last and not (lo[last[key] + 1:j + 1] > L + Z + EPS).any(): continue
                    if abs(sg * got[1] - L) > TURN_NEAR + EPS: continue
                    last[key] = j
                A = float(c.X["atr"][tf][c.n_at(tf, d.end["M5"][k]) - 1]); m = MARGIN * A
                R = sg * (F - S); zlo, zhi = sg * F - .618 * R - m, sg * F - .5 * R + m
                pbm = float(lo[fbar + 1:k + 1].min())
                s = dict(ok=True, why="", S=float(S), F=float(F), pb=float(sg * pbm), depth=round(float((sg * F - pbm) / R), 3), fbar=int(fbar),
                         legS=int(leg["s"]), legE=int(leg["e"]), atr_leg=A, band=(round(min(sg * zlo, sg * zhi), 3), round(max(sg * zlo, sg * zhi), 3)),
                         origin=not v6.origin_broken(c, tf, leg, sg, k), inpull=True, reachA=bool(pbm <= zhi + EPS), reachC=q_,
                         A=bool(zlo - EPS <= lo[j] <= zhi + EPS), C=q_, flip=dict(fl, cross=cross, ok=q_, **det))
                out.append(dict(k=int(k), j=int(j), sg=sg, fl=fl, s=s))
        return out, []
    return c.m(("flipturns_c", size), f)


# ---------------- 11 項目の仕上げ(記録だけ。止めない) ----------------
def csv_(name):
    if name not in warm._CACHE:
        warm._CACHE[name] = pd.read_csv(ROOT / f"research_pdca/funda_data/data/{name}.csv", comment="#")
    return warm._CACHE[name]


O, X_, U = "○", "×", "？"
ox = lambda a: O if a > 0 else X_ if a < 0 else U


def k01(c, v, sg, Tt):
    rates = {"yes": 1, "no": -1, "unknown": 0}[v["k01"]["value"]]
    fed = csv_("fed_stance"); fed = fed[pd.to_datetime(fed.datetime_utc) <= Tt]
    mv = fed[fed.change_bp != 0]
    fdir = 0 if not len(mv) else int(np.sign(mv.change_bp.iat[-1]))
    boj = csv_("boj_stance"); boj = boj[pd.to_datetime(boj.datetime_utc) <= Tt]
    tight = bool(len(boj) and boj.label.iat[-1] == "tightening_step")
    stance = 1 if fdir > 0 and not tight else -1 if fdir < 0 and tight else 0            # USDJPY の向き(AI の決め方)
    s = csv_("currency_strength_daily"); s = s[pd.to_datetime(s.usable_from) <= Tt].tail(20)
    dif = float((s.strength_USD - s.strength_JPY).sum()) if len(s) == 20 else 0.0
    spx = v["k01"].get("spx")
    risk = 0 if spx is None else int(np.sign(spx))                                          # 株高=円安の向き(AI)
    parts = dict(金利=rates * 1, 中銀=stance * sg, 通貨の強さ=int(np.sign(dif)) * sg, リスク=risk * sg)
    n = sum(np.sign(x) for x in parts.values())
    txt = (f"金利{ox(parts['金利'])}(差20日 {v['k01'].get('ch')}) 中銀{ox(parts['中銀'])}(FRB最後の変更{'上げ' if fdir > 0 else '下げ' if fdir < 0 else 'なし'}・"
           f"日銀直近{boj.label.iat[-1] if len(boj) else 'なし'}) 強さ{ox(parts['通貨の強さ'])}(USD-JPY20日計{dif:+.1f}) リスク{ox(parts['リスク'])}(S&P20日{spx}%・VIX未収集)")
    return ox(n), txt


def k02(c, Tt):
    e = csv_("k02_k03_events"); e = e[e.group == "named_in_K02"]
    t = pd.to_datetime(e.event_utc)
    near = e[(t >= Tt - pd.Timedelta("60min")) & (t <= Tt + pd.Timedelta("60min"))]
    names = [f"{a}" for a in near.type]
    sp = csv_("speeches")
    for bank, tz in (("FED", "America/New_York"), ("BOJ", "Asia/Tokyo")):
        day = str(Tt.tz_localize("UTC").tz_convert(tz).date())
        names += [f"{bank}要人{day[5:]}" for _ in range(int(((sp.bank == bank) & (sp.date_local == day)).sum()))]
    return (X_ if names else O), ("なし" if not names else "/".join(names))


def pivots_of(c, tf):
    return c.m(("piv38", tf), lambda: tuple(sorted(q) for q in dow.pivots(c.X[tf])))


def k38(c, ptf, T):
    """型の足の確定した山2つ・谷2つから 三角/旗/ペナント/ウェッジ。-> (呼び名, 詳しい値)"""
    n = c.n_at(ptf, T)
    def f():
        P, V = pivots_of(c, ptf); h, l, cl = (c.X[ptf][x].values for x in ("h", "l", "c"))
        P = [j for j in P if j + dow.K < n][-2:]; V = [j for j in V if j + dow.K < n][-2:]
        if len(P) < 2 or len(V) < 2: return "なし", None
        first = min(P[0], V[0]); span = n - 1 - first
        if span > 300 or span < 10: return "なし", None
        su = (h[P[1]] - h[P[0]]) / (P[1] - P[0]); sl = (l[V[1]] - l[V[0]]) / (V[1] - V[0])
        up = lambda i: h[P[0]] + su * (i - P[0]); dn = lambda i: l[V[0]] + sl * (i - V[0])
        H = up(first) - dn(first); W = up(n - 1) - dn(n - 1)
        if H <= 0 or W <= 0: return "なし", None
        du, dl = su * span / H, sl * span / H
        dirn = lambda x: 0 if abs(x) <= .25 else int(np.sign(x))
        a, b = dirn(du), dirn(dl)
        conv = W <= .75 * H; par = .75 * H <= W <= 1.25 * H
        w0 = max(0, first - span); mid = (up(first) + dn(first)) / 2
        pole_up = first > w0 and mid - l[w0:first].min() >= 2 * H
        pole_dn = first > w0 and h[w0:first].max() - mid >= 2 * H
        pole = 1 if pole_up and not pole_dn else -1 if pole_dn and not pole_up else 0
        name = "なし"
        if par and a == b and a != 0 and pole == -a: name = "上昇フラッグ" if pole > 0 else "下降フラッグ"
        elif conv and a == -1 and b == 1: name = ("上昇ペナント" if pole > 0 else "下降ペナント") if pole else "対称三角"
        elif conv and a == 0 and b == 1: name = "上昇三角"
        elif conv and a == -1 and b == 0: name = "下降三角"
        elif conv and a == b and a != 0: name = "上昇ウェッジ" if a > 0 else "下降ウェッジ"
        brk = "上へ抜け" if cl[n - 1] > up(n - 1) else "下へ抜け" if cl[n - 1] < dn(n - 1) else "中"
        return name, dict(tf=ptf, P=[int(q) for q in P], V=[int(q) for q in V], first=int(first), n=int(n), su=float(su), sl=float(sl), pole=pole, brk=brk)
    return c.m(("k38", ptf, n), f)


def waves_of(c, tf):
    def f():
        x = c.X[tf]; dur = dict(M5=300, M15=900)[tf]
        end = x.end.values.astype("datetime64[s]").astype(np.int64)
        b = BarArray(tf, end - dur, end, *(x[k].values.astype(float) for k in "ohlc"), np.ones(len(x), np.int32))
        return waves.compute_waves(b, 0.01)
    return c.m(("waves", tf), f)


def k39(c, ptf, T, sg):
    """前のアプリ側の波(waves.py の小の段)の骨格と、patterns_c2 の呼び名(天井/底)。-> (呼び名, 骨格の点)"""
    n = c.n_at(ptf, T); ws = waves_of(c, ptf); A = float(c.X["atr"][ptf][n - 1])
    H = sorted(waves.last_confirmed_pivots(ws, n - 1, 0, "H", 6), key=lambda p: p.i)
    L = sorted(waves.last_confirmed_pivots(ws, n - 1, 0, "L", 6), key=lambda p: p.i)
    peaks, valleys, sign = (L, H, -1.0) if sg > 0 else (H, L, 1.0)          # 買いは底の形、売りは天井の形
    hit = patterns_c2._one_side(peaks[-3:], valleys, A, sign)
    name = "なし" if hit is None else patterns_c2._NAMES[(sign, hit[0])]
    pts = sorted([(int(p.i), float(p.price), p.kind) for p in H + L])[-12:]
    return name, pts


def fall_into(c, sg, k, j):
    """線への落ち方: j より前の、最後の5分足の山(左右5本・k までに確定)から j の安値まで。-> (pips, 本数, 山の番号)"""
    lo, hi = mir(c.d, sg)[:2]
    for p in range(min(j, k - dow.K), max(dow.K, j - 2000), -1):
        if hi[p] > hi[p - dow.K:p].max() and hi[p] >= hi[p + 1:p + dow.K + 1].max() and p <= j:
            return round(100 * float(hi[p] - lo[j]), 1), int(j - p), int(p)
    return None, None, None


def evaluate_c(c, size, r, k, strategy, iL, s, q, st, pats):
    out = _b["eval"](c, size, r, k, strategy, iL, s, q, st, pats)
    if out is None: return None
    km, f, v = out; sg = r["sg"]; d = c.d; T = d.end["M5"][k]; Tt = pd.Timestamp(T)
    if "G" in FLAGS and r["type"] == "flip" and s["flip"]:
        at = line_k23(c, s["flip"], k)
        v["k23_on"].update(touches=at["touches"], breaks=at["breaks"], marks=at["marks"])
    if "G" not in FLAGS and r["type"] != "flip": pass
    ko = v["k23_on"]; tfl = ko["tf"]
    n4 = c.n_at("H4", T)
    hp = c.m(("hp", n4), lambda: [p for p, _ in v4.upper.pivots_k(c.bars_("H4", n4, 600), 2)])
    A4 = float(c.X["atr"]["H4"][n4 - 1])
    ko["f"] = (int(any(abs(p - ko["line"]) <= .25 * A4 for p in hp)), int(ko["touches"] >= 3), int(abs(ko["line"] - round(ko["line"])) <= .20 + EPS), int(ko["breaks"] < 3))
    j = iL if iL is not None else (v["stop_bar"])
    fp, fb, fbar_ = fall_into(c, sg, k, int(j))
    ptf = r["ptf"] if r["type"] != "flip" else dict(BIG="M15", SMALL="M5")[size]
    x = dict(fall_pips=fp, fall_bars=fb, fall_bar=fbar_)
    x["a01"], x["k01_text"] = k01(c, v, sg, Tt)
    x["a02"], x["k02_text"] = k02(c, Tt)
    x["k38_name"], x["k38_det"] = k38(c, ptf, T)
    x["k39_name"], x["k39_pts"] = k39(c, ptf, T, sg)
    c5 = c.cand("M5", T)
    good = {"下ヒゲピンバー", "陽の包み足", "大陽線", "陽の確認サイズ", "長い下ヒゲ"} if sg > 0 else {"上ヒゲピンバー", "陰の包み足", "大陰線", "陰の確認サイズ", "長い上ヒゲ"}
    x["k41_names"] = [n for n in c5["names"] if n in good or (n == "はらみ足" and c5["colour"] == sg)]
    x["k41_all"] = list(c5["names"]); x["k05_text"] = f"介入帯158-162の外({v['entry']:.2f})・口先介入の発言データは未収集(円ペア)"
    x["signal_utc"] = str(Tt)[:19]; x["entry_time_utc"] = str(pd.Timestamp(d.t[km]))[:19]; x["k06_fall"] = v["k06"]["fall"]
    v["x"] = x
    return km, f, v


def answers_c(f, v, r, size, s):
    out = _b["answers"](f, v, r, size, s)
    x = v["x"]; m = lambda b: O if b else X_
    named = x["k38_name"] != "なし" or r["type"] == "pattern"
    out.update(K01=x["a01"], K02=x["a02"], K38=m(named), K39=m(x["k39_name"] != "なし"), K41=m(x["k41_names"]))
    assert len(out) == 45
    return out


def row_c(c, size, r, s, q, st, k, strategy, iL, visit, out):
    o = _b["row"](c, size, r, s, q, st, k, strategy, iL, visit, out)
    v = out[2]; x = v["x"]; ko = v["k23_on"]; d = c.d
    o.update(fall_pips=x["fall_pips"], fall_bars=x["fall_bars"], signal_utc=x["signal_utc"], entry_time_utc=x["entry_time_utc"],
             k01_text=x["k01_text"], k02_text=x["k02_text"], k05_text=x["k05_text"], k06_fall=x["k06_fall"],
             k23_line=ko["line"], k23_touches=ko["touches"], k23_breaks=ko["breaks"], k23_f="".join(map(str, ko["f"])),
             k36_role=int(s["flip"]["role"]) if s["flip"] else None, k38_name=x["k38_name"],
             k38_break=None if not x["k38_det"] else x["k38_det"]["brk"], k39_name=x["k39_name"], k41_names="/".join(x["k41_names"]),
             dirD=v["dirs"]["D"]["leg"], dirH4=v["dirs"]["H4"]["leg"], dirH1=v["dirs"]["H1"]["leg"])
    return o


if "T" in FLAGS: v6.turn_scan = turn_scan_c
v6b.flip_turns = flip_turns_c
if "D" in FLAGS:
    v4.C.side = side_m166
    v4.C.crisis = crisis_warm
v6b.evaluate = evaluate_c
v6b.answers = answers_c
v6.answers = answers_c
v6b.row = row_c

def noind(src, out):
    """K44: 指標(c.ind)を空にして全部の入りを作り直し、止める項目・入る値段・損切り・利確が同じかを見る。"""
    m1, c = v6.load_all()
    N = pd.read_csv(src, comment="#", dtype={"cid": str})
    keys = ("RSI", "MACD", "シグナル", "ボリンジャー", "MACDの3点", "オシレーターの軸")
    res = []
    for q in N.to_dict("records"):
        _, _, _, _, _, f, v = v6b.redo(c, q)
        keep = v4.C.ind
        v4.C.ind = lambda self, tf, T, sg: dict(state="なし", ma=False, k45=dict(value="unknown", n=dict.fromkeys(keys)))
        try:
            _, _, _, _, _, f2, v2 = v6b.redo(c, q)
        finally:
            v4.C.ind = keep
        diff = [x for x in v6b.STOPS + ["K23"] if bool(f[x]) != bool(f2[x])] + [x for x in ("entry", "stop", "target") if v[x] != v2[x]]
        res.append(dict(name=q["name"], same=int(not diff), diff=" ".join(diff)))
    pd.DataFrame(res).to_csv(out, index=False)
    print("noind same", sum(r["same"] for r in res), "/", len(res))


if __name__ == "__main__":
    if sys.argv[1] == "noind": noind(sys.argv[2], sys.argv[3])
    else: v6b.main(sys.argv[1:])
