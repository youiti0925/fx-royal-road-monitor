"""実験。観測専用。手順FZ2: 足した文(draft_count/fz_text_add.csv)の決まりで土台の表(主・重ね)を作り直して照らす。勝ち負けは読まない・書かない。入る足より後の足は使わない(入る値段=始値だけ)。
作った人の関数は呼ばない(決まりは step_bj_e2.py などを読んで写した。独立の考え直しではない)。足・場面の一覧・線の値段は step_fz_dump.py の控え。
使い方: python -B code/step_fz_base2.py run i n / join"""
import gzip, io, pickle, sys
from collections import Counter
from pathlib import Path
import numpy as np, pandas as pd
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]; W = Path("/tmp/claude-0/s/297670254253/scratchpad/fz"); PIP, EPS = 0.01, 1e-9
rd = lambda f: pd.read_csv(H / f"tables/{f}.csv.gz", comment="#", dtype=str, keep_default_na=False)
ns = lambda t: int(np.datetime64(t, "ns").astype("int64")); MIN = 60 * 10**9
iso = lambda x: str(np.datetime64(int(x), "ns"))[:16]
M = rd("step_dw7_main"); M = M[M["組_合わせ"].isin(["主", "重ね"])].reset_index(drop=True)
# 抜くと何が変わるかを見る決まり
RULES = {"P1": "山は、押しまでに終値で越えられていない物のうち一番新しい物", "P2": "新しい組への置き換えは、山が前と同じか新しい時だけ",
         "P3": "場面の時刻より前に越えた形は、底が更新されない限り覚えていて場面の時刻に入る", "P4": "山谷の同じ値は、左の 2 本はだめ・右の 2 本はよい",
         "P5": "5 分足の戻りは、1 分足が同じ分に閉じる 5 分足だけを見る(1 分足の欠けた所は見ない)",
         "P6": "押しが決まるたびに組み直す(新しい山が前の押しより後でなくてもよい)", "P7": "山を越え済みかは、山の次の足から押しの足までの全部の終値で見る(押しの足の終値だけでなく)",
         "P8": "一番新しい山がもう越えられていたら、次に古い越えられていない山と組む(山と押しを待ち直さない)",
         "P9": "覚えていた形は、場面の時刻より前でも底が更新されたら捨てて探し直す"}


def load():
    m = pickle.loads((W / "m1.pkl").read_bytes()); b = pickle.loads((W / "bars.pkl").read_bytes())
    m["t"] = np.asarray(m["t"], "datetime64[ns]").astype("int64"); assert m["t"].max() < ns("2024-02-01")
    b["end"] = {k: np.asarray(v, "datetime64[ns]").astype("int64") for k, v in b["end"].items()}
    return m, b, pickle.loads((W / "scenes.pkl").read_bytes())


def e2(m, b, s, side, off=()):
    sg = 1 if side == "買い" else -1; T = int(s["T"].astype("int64")); t = m["t"]
    k0 = int(np.searchsorted(t, T)); start = min(int(np.searchsorted(t, ns(s["touch"]) - 5 * MIN)), k0); lim = int(t[k0]) + 30 * MIN
    z = min(int(np.searchsorted(t, lim)) + 2, len(t)); a = max(start - 4, 0)
    hi = (m["BidHigh"][a:z] if sg > 0 else -m["BidLow"][a:z]).tolist(); lo = (m["BidLow"][a:z] if sg > 0 else -m["BidHigh"][a:z]).tolist()
    cl = (sg * m["BidClose"][a:z]).tolist(); e5 = b["end"]["M5"]; c5 = b["arr"]["M5"][3]
    def ph(p): return hi[p] >= max(hi[p - 2:p + 3]) if "P4" in off else hi[p] > hi[p - 1] and hi[p] > hi[p - 2] and hi[p] >= hi[p + 1] and hi[p] >= hi[p + 2]
    def pl(p): return lo[p] <= min(lo[p - 2:p + 3]) if "P4" in off else lo[p] < lo[p - 1] and lo[p] < lo[p - 2] and lo[p] <= lo[p + 1] and lo[p] <= lo[p + 2]
    bot = None; peaks = []; pair = None; done = None; j5 = int(np.searchsorted(e5, T, "right"))
    for i in range(start - a, z - a):
        k = a + i; wait = k >= k0; close = int(t[k]) + MIN
        if k == k0 and done is not None and "P3" not in off:
            return k0, done
        if wait and close > lim: return None, "30 分たつ"
        if bot is None or lo[i] < lo[bot] - EPS:
            if wait and bot is not None: return None, "底を割る"
            bot, peaks, pair = i, [], None
            if "P9" not in off: done = None
        if wait:
            if "P5" in off:
                while j5 < len(e5) and e5[j5] <= close:
                    if sg * (c5[j5] - s["line"][j5 - s["a"]]) < -EPS: return None, "戻る"
                    j5 += 1
            else:
                j = int(np.searchsorted(e5, close))
                if j < len(e5) and e5[j] == close and close > T and sg * (c5[j] - s["line"][j - s["a"]]) < -EPS: return None, "戻る"
        p = i - 2
        if p > bot:
            if ph(p): peaks.append(p)
            if pl(p) and lo[p] > lo[bot] + EPS:
                for h in reversed(peaks):
                    if h < p and ("P1" in off or (cl[p] if "P7" in off else max(cl[h + 1:p + 1])) <= hi[h] + EPS):
                        if pair is None or (h > pair[1] if "P6" in off else h >= pair[0] or "P2" in off): pair = (h, p)
                        break
                    if h < p and "P8" in off: break
        if pair is not None and cl[i] > hi[pair[0]] + EPS:
            info = dict(break_k=k, mount=hi[pair[0]], held=None)
            if wait:
                return (k + 1, info) if k + 1 < len(t) else (None, "足が無い")
            if done is None: done = info
    return None, "まだ"


class Walls:
    """利確の壁。足の番号は全部の期間。"""
    def __init__(self, b):
        self.b = b; self.P = {}
        for tf in ("H1", "H4", "D", "W"):
            _o, h, l, _c = b["arr"][tf]
            for up, x in ((True, h), (False, -l)):
                s = pd.Series(x); left = s.rolling(5).max().shift(1).values; right = s[::-1].rolling(5).max().shift(1).values[::-1]
                self.P[tf, up] = np.flatnonzero((x > left) & (x >= right))
        _o, h, l, _c = b["arr"]["H1"]
        for up, x in ((True, h), (False, -l)):                          # 1 時間足の小さい山谷: 左右 2 本・同じ値も
            self.P["H1s", up] = np.flatnonzero(x >= pd.Series(x).rolling(5, center=True).max().values)

    def n(self, tf, T): return int(np.searchsorted(self.b["end"][tf], T, "right"))

    def broken(self, tf, T, P, px, sg):
        """山の後、tf の終値(閉じた分)かその後の 5 分足の終値が 1pip より先へ出た。"""
        n = self.n(tf, T); c = sg * self.b["arr"][tf][3][:n]; suf = np.r_[np.maximum.accumulate(c[::-1])[::-1], -np.inf]
        a = self.n("M5", self.b["end"][tf][n - 1]); z = self.n("M5", T); tail = (sg * self.b["arr"]["M5"][3][a:z]).max() if z > a else -np.inf
        return np.maximum(suf[P + 1], tail) - sg * px > 0.01 + EPS

    def beyond(self, tf, T, P, px, sg):
        """山の足が閉じた後、5 分足の終値(5 分足が無い昔は 1 時間足)が 1pip 以上先。"""
        e5, e1 = self.b["end"]["M5"], self.b["end"]["H1"]; n5 = self.n("M5", T); te = self.b["end"][tf][P]
        c5 = sg * self.b["arr"]["M5"][3][:n5]; s5 = np.r_[np.maximum.accumulate(c5[::-1])[::-1], -np.inf]
        k = int(np.searchsorted(e1, e5[0], "right")); c1 = sg * self.b["arr"]["H1"][3][:k]; s1 = np.r_[np.maximum.accumulate(c1[::-1])[::-1], -np.inf]
        return np.maximum(s5[np.searchsorted(e5[:n5], te, "right")], s1[np.searchsorted(e1[:k], te, "right")]) - sg * px >= PIP - EPS

    def all(self, T, sg, E):
        b = self.b; got = []
        for tf, key, a_of, back in (("H1", "H1", lambda n: 0, 5), ("H4", "H4", lambda n: n - 600, 5), ("D", "D", lambda n: 0, 5), ("H1", "H1s", lambda n: n - 500, 2)):
            n = self.n(tf, T); P = self.P[key, sg > 0]; P = P[(P >= max(a_of(n), 0)) & (P <= n - 1 - back)]
            px = b["arr"][tf][1 if sg > 0 else 2][P]; keep = sg * (px - E) > 5e-4; P, px = P[keep], px[keep]
            if not len(P): continue
            keep = ~self.broken(tf, T, P, px, sg); P, px = P[keep], px[keep]
            if len(P): got += px[~self.beyond(tf, T, P, px, sg)].tolist()
        for tf, k, last in (("D", 5, 800), ("W", 2, 200)):             # 日足・週足: 山も谷も。越えられた物も残す
            n = self.n(tf, T); a = max(0, n - last); h, l = b["arr"][tf][1][a:n], b["arr"][tf][2][a:n]
            for i in range(k, len(h) - k):
                if h[i] >= h[i - k:i + k + 1].max(): got.append(float(h[i]))
                if l[i] <= l[i - k:i + k + 1].min(): got.append(float(l[i]))
        n = self.n("W", T); P = self.P["W", sg > 0]; P = P[(P < n - 200) & (P <= n - 6)]          # 200 本より昔の週足(越えていない物)
        px = b["arr"]["W"][1 if sg > 0 else 2][P]; keep = sg * (px - E) > EPS; P, px = P[keep], px[keep]
        if len(P): got += px[~self.broken("W", T, P, px, sg)].tolist()
        k = float(np.floor(E + 5e-4) + 1 if sg > 0 else np.ceil(E - 5e-4) - 1)
        e5 = b["end"]["M5"]; a = int(np.searchsorted(e5, T - 24 * 60 * MIN, "right")); c = b["arr"]["M5"][3][a:self.n("M5", T)]
        while True:
            s = np.sign(np.round(c - k, 6)); s = s[s != 0]
            if (np.diff(s) != 0).sum() < 3: break
            k += sg
        got.append(k)
        got = [round(p, 3) for p in got]
        return min((p for p in got if sg * (p - E) > 5e-4), key=lambda p: sg * p)


def stop_s6(m, b, sg, te, fn):
    e5 = b["end"]["M5"]; h5, l5 = b["arr"]["M5"][1], b["arr"]["M5"][2]; low = l5 if sg > 0 else -h5
    n5 = int(np.searchsorted(e5, te, "right"))
    for p in range(n5 - 3, 1, -1):
        v = low[p]
        if v > low[p - 2:p + 3].min() or not sg * (fn(p) - sg * v) > EPS:
            continue
        a = int(np.searchsorted(m["t"], e5[p] - 5 * MIN)); z = int(np.searchsorted(m["t"], te))
        x = (m["BidLow"] if sg > 0 else -m["BidHigh"])[a:z]
        base = x.min() if len(x) and v - x.min() > 1e-9 else v
        return round(float(sg * v - sg * PIP), 3), round(float(sg * base - sg * PIP), 3)
    return None, None


def tri(m, b, y):
    """確かめ後の三角。-> (向き, 入る 1 分足の番号, 線の値段の関数)"""
    tf = y["tf"]; e = b["end"][tf]; e5 = b["end"]["M5"]; c = b["arr"]["M5"][3]; atr = b["atr5"]
    def ln(tag):
        ia, ib = (int(np.searchsorted(e, ns(y[f"{tag}_{q}_t"]))) for q in "ab"); pa, pb = float(y[f"{tag}_a_px"]), float(y[f"{tag}_b_px"])
        return ia, pa, (pb - pa) / (ib - ia)
    U, D = ln("upper"), ln("lower"); at = lambda L, x: L[1] + L[2] * (x - L[0])
    left = max(U[0], D[0]); gap = D[2] - U[2]; apex = left + (at(U, left) - at(D, left)) / gap if gap > 0 else np.inf
    ti = lambda i: int(np.searchsorted(e, e5[i - 1], "right"))
    for i in range(int(np.searchsorted(e5, ns(y["found_t"]), "right")), len(c) - 1):
        if ti(i + 1) > apex: return None
        for sg, L in ((1, U), (-1, D)):
            d0 = sg * (c[i] - at(L, ti(i)))
            if d0 > 0 and d0 >= 0.3 * atr[i] - EPS and sg * (c[i + 1] - c[i]) > EPS and sg * (c[i + 1] - at(L, ti(i + 1))) > 0:
                k = int(np.searchsorted(m["t"], e5[i + 1]))
                return ("買い" if sg > 0 else "売り"), k, (lambda p, L=L: at(L, int(np.searchsorted(e, e5[p]))))
    return None


def line_fn(s):
    y = s["line"]; a = s["a"]
    def f(k):
        j = k - a
        if 0 <= j < len(y): return y[j]
        return y[0] + (y[1] - y[0]) * j if j < 0 else y[-1] + (y[-1] - y[-2]) * (j - len(y) + 1)
    return f


def run(i, n):
    m, b, S = load(); TRI = {r["id"]: r for r in rd("step_bl_tri").to_dict("records")}; walls = Walls(b); out = []
    for r in M.iloc[i::n].to_dict("records"):
        o = dict(id=r["id"], 形=r["形"])
        if r["形"] == "e2":
            s = S[r["id"]]; side = r["向き"]; k, info = e2(m, b, s, side); fn = line_fn(s)
            o["abl"] = {}
            for p in RULES:
                k2, _ = e2(m, b, s, side, (p,)); o["abl"][p] = "" if k2 is None else iso(m["t"][k2])
            if k is not None:
                T = int(s["T"].astype("int64")); sg = 1 if side == "買い" else -1; k0 = int(np.searchsorted(m["t"], T))
                o["gap"] = int((m["t"][k] - m["t"][k - 1]) // MIN) > 1
                o["wait"] = int((m["t"][k] - m["t"][info["break_k"]]) // MIN)
                o["notheld"] = bool(k == k0 and not sg * float(m["BidClose"][k - 1]) > info["mount"] + EPS)
        else:
            x = tri(m, b, TRI[r["id"][:-3]]); side, k, fn = x if x else (None, None, None)
        if k is None:
            o.update(時刻="", 理由なし=str(info if r["形"] == "e2" else "三角が確かにならない"))
        else:
            sg = 1 if side == "買い" else -1; te = int(m["t"][k]); E = round(float(m["AskOpen" if sg > 0 else "BidOpen"][k]), 3)
            before, stop = stop_s6(m, b, sg, te, fn); tp = walls.all(te, sg, E)
            o.update(時刻=iso(te), 値段=E, 損切り=stop, 損切り_前=before, 利確=tp, 向き=side)
            if stop is not None:
                rk = round(100 * sg * (E - stop), 1); gn = round(100 * sg * (tp - E), 1); o["2倍以上"] = "○" if gn > 0 and gn - 2 * rk >= -1e-9 else "×"
        out.append(o)
    (W / f"v2_{i}.pkl").write_bytes(pickle.dumps(out)); print(i, len(out))


def join():
    R = {o["id"]: o for i in range(4) for o in pickle.loads((W / f"v2_{i}.pkl").read_bytes())}; rows = []
    for r in M.to_dict("records"):
        o = R[r["id"]]
        for item, col in (("向き", "向き"), ("入る時刻", "入る時刻_utc"), ("入る値段", "入る値段"), ("損切り", "損切り"), ("損切り_前", "損切り_前"), ("利確", "利確"), ("2倍以上", "2倍以上")):
            if r[col] == "": continue
            new = o.get({"入る時刻": "時刻", "入る値段": "値段"}.get(item, item))
            new = "" if new is None else new
            same = (abs(float(new) - float(r[col])) < 5e-4 if new != "" else False) if item in ("入る値段", "損切り", "損切り_前", "利確") else new == r[col]
            rows.append(dict(id=r["id"], 項目=item, 今の値=r[col], 作り直した値=new, 同じか="○" if same else "×", 理由="" if same else o.get("理由なし", "未分類")))
    d = pd.DataFrame(rows); buf = io.BytesIO()
    with gzip.GzipFile(fileobj=buf, mode="wb", mtime=0) as g:
        g.write(("# 実験・観測専用。勝ち負けは読んでいない。手順FZ2: 足した文(プログラムから写した)で作り直し。独立の考え直しではない。\n" + d.to_csv(index=False)).encode())
    (H / "tables/step_fz_base2.csv.gz").write_bytes(buf.getvalue())
    print(d.groupby(["項目", "同じか"]).size().to_string())
    print("違う id", sorted(set(d.id[d.同じか == "×"]))[:20])
    E = [o for o in R.values() if o["形"] == "e2"]
    print("場面の時刻に入り、その直前の終値は山を越えていない", sum(o.get("notheld", False) for o in E), [o["id"] for o in E if o.get("notheld")][:3])
    print("入る足の前が 1 分より空く", sum(o.get("gap", False) for o in E), [o["id"] for o in E if o.get("gap")][:3])
    cur = dict(zip(M.id, M.入る時刻_utc))
    for p, t in RULES.items():
        x = [o["id"] for o in E if o["abl"][p] != cur[o["id"]]]; print(p, "抜くと変わる行", len(x), x[:3], t)
    old = pd.read_csv(H / "tables/step_fz_base.csv.gz", comment="#", dtype=str, keep_default_na=False)
    q = old[(old.項目 == "入る時刻") & old.理由.str.contains("未分類")]
    rec = []
    for r in q.itertuples():
        o = R[r.id]; need = [p for p in RULES if o["abl"][p] != cur[r.id]]
        note = " / ".join(f"{p}: {RULES[p]}" for p in need)
        if not need:
            note = "1 つ抜きでは変わらない(FZ の一番合う読みとの差は、複数の決まりの重なり)"
        rec.append(dict(id=r.id, 前の分け=r.理由, 今の値=r.今の値, 作り直した値=o["時刻"], 越えた足から分=o.get("wait", ""), 効く決まり=note))
    pd.DataFrame(rec).to_csv(H / "notes/FZ2_rows.csv", index=False)
    print("135 行", len(rec), "合う", sum(x["今の値"] == x["作り直した値"] for x in rec), Counter("+".join(p for p in RULES if R[x["id"]]["abl"][p] != cur[x["id"]]) or "なし" for x in rec))
    print(Counter(x["前の分け"] for x in rec))


if __name__ == "__main__":
    run(int(sys.argv[2]), int(sys.argv[3])) if sys.argv[1] == "run" else join()
