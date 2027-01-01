"""実験。観測専用。手順FZ: 土台の表(主・重ね)を PREREG_clean.md の 1・2 の文だけから作り直して照らす。勝ち負けは読まない・書かない。
作った人の組み立てプログラム(step_dw*・step_do*・step_dq*・step_dy* など)は読まず、呼ばない。足と場面の一覧は step_fz_dump.py の控え。
使い方: run i n(1 回分) | join。「読み」を変えた形(VARIANTS)は、違う行が文の 2 通りで説明できるかを分けるためだけに使う。"""
import gzip, io, itertools, pickle, sys
from pathlib import Path
import numpy as np, pandas as pd
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]; W = Path("/tmp/claude-0/s/297670254253/scratchpad/fz"); PIP = 0.01
rd = lambda f: pd.read_csv(H / f"tables/{f}.csv.gz", comment="#", dtype=str, keep_default_na=False)
ns = lambda t: int(np.datetime64(t, "ns").astype("int64"))
MIN = 60 * 10**9
def iso(x): return "" if x is None else str(np.datetime64(int(x), "ns"))[:16]
M = rd("step_dw7_main"); M = M[M["組_合わせ"].isin(["主", "重ね"])].reset_index(drop=True)

# ---- e2 の読み。最初の値が、この作り直しで先に決めた読み
AXES = dict(tie=("同じ値も山谷", "同じ値は山谷でない"), mount=("押しの直前の山", "底の後の最初の山", "山と押しは新しい組に置き換える"),
            origin=("30分は触れた足から", "30分は場面の時刻から"), early=("場面の時刻より前でも入る", "場面の時刻より後の合図だけ", "前にそろった形は場面の時刻に入る", "場面の時刻の直前か後の終値が山を越えた時", "前にそろった形は、直前の終値が一番新しい山も越えていれば場面の時刻に入る"),
            touch=("触れた時刻=足の始まり", "触れた時刻=足の終わり"),
            bot=("底は山が決まったら固定", "押しが決まるまで底は下がる", "場面の時刻まで底は下がる"))
VARIANTS = list(itertools.product(*[range(len(a)) for a in AXES.values()]))

def load():
    m = pickle.loads((W / "m1.pkl").read_bytes()); b = pickle.loads((W / "bars.pkl").read_bytes())
    m["t"] = np.asarray(m["t"], "datetime64[ns]").astype("int64")
    assert m["t"].max() < ns("2024-02-01")
    b["end"] = {k: np.asarray(v, "datetime64[ns]").astype("int64") for k, v in b["end"].items()}
    return m, b, pickle.loads((W / "scenes.pkl").read_bytes())

def piv(x, p, strict, up):
    v = x[p] if up else -x[p]
    for k in (p - 2, p - 1, p + 1, p + 2):
        w = x[k] if up else -x[k]
        if w > v or (strict and w == v):
            return False
    return True

def e2(m, b, s, var):
    """戻り (入る時刻, 入る値段) か (None, 入らない理由)。買いの形で考え、売りは値段の符号を返す。"""
    strict, first, fromT, late, tend, bm = var; sg = 1 if s["side"] == "買い" else -1
    T = int(s["T"].astype("int64")); tc = int(np.datetime64(s["touch"], "ns").astype("int64")) - (5 * MIN if tend else 0)
    t = m["t"]; i0 = int(np.searchsorted(t, tc)); lim = (T if fromT else tc) + 30 * MIN
    i1 = int(np.searchsorted(t, lim)) + 1; lo_i = max(i0 - 5, 0)
    h = (m["BidHigh"][lo_i:i1] if sg > 0 else -m["BidLow"][lo_i:i1]).tolist()
    l = (m["BidLow"][lo_i:i1] if sg > 0 else -m["BidHigh"][lo_i:i1]).tolist()
    c = (sg * m["BidClose"][lo_i:i1]).tolist(); off = i0 - lo_i
    e5 = b["end"]["M5"]; c5 = b["arr"]["M5"][3]; k5 = int(np.searchsorted(e5, T, "right"))
    bot = float("inf"); bi = off; mt = None; pu = None; after = off; m2 = None; last = None; formed = False
    for i in range(off, len(c)):
        now = int(t[lo_i + i]) + MIN                       # この 1 分足が閉じた時刻
        if now > lim:
            return None, "30 分たつ"
        while k5 < len(e5) and e5[k5] <= now:              # 場面の時刻より後に閉じた 5 分足
            j = k5 - s["a"]
            if 0 <= j < len(s["line"]) and sg * (c5[k5] - s["line"][j]) < 0:
                return None, "5 分足が線の元の側へ戻る"
            k5 += 1
        if mt is None:
            if l[i] < bot:
                bot, bi = l[i], i
        elif l[i] < bot:
            if (bm == 1 and pu is None) or (bm == 2 and now <= T):
                bot, bi = l[i], i; mt = None; pu = None; m2 = None; after = i
            else:
                return None, "底を割る"
        p = i - 2
        if late == 4 and p > bi and piv(h, p, strict, True):
            last = p
        if pu is None and p >= 2:
            if mt is not None and p > mt and l[p] > bot and piv(l, p, strict, False):
                if c[p] > h[mt]:
                    mt = None; after = p                  # 山を捨てて次の山と押しを待つ
                else:
                    pu = p
            if pu is None and p > bi and p >= after and piv(h, p, strict, True) and (mt is None or (first != 1 and p > mt)):
                mt = p
        elif first == 2 and pu is not None and p > pu:
            if m2 is not None and p > m2 and l[p] > bot and piv(l, p, strict, False) and not c[p] > h[m2]:
                mt, pu, m2 = m2, p, None
            elif piv(h, p, strict, True):
                m2 = p
        hit = pu is not None and i >= pu + 2 and c[i] > h[mt]
        if late == 4 and now <= T:
            formed = formed or hit
            if now == T and formed and last is not None and c[i] > h[last]:
                k = lo_i + i + 1
                return int(t[k]), float(m["AskOpen" if sg > 0 else "BidOpen"][k])
            continue
        if hit:
            if (late == 1 and now <= T) or (late == 3 and now < T):
                continue
            k = lo_i + i + 1
            if late == 2 and now < T:
                k = int(np.searchsorted(t, T))
            if k >= len(t):
                return None, "足が無い"
            return int(t[k]), float(m["AskOpen" if sg > 0 else "BidOpen"][k])
    return None, "30 分たつ"

def s6(m, b, side, te, lv, var="a"):
    """lv(k) = 5 分足 k での線の値段。var: a=線との比べは山谷の足の所 / e=入る時の線 / s=同じ値は数えない"""
    sg = 1 if side == "買い" else -1; e5 = b["end"]["M5"]; h5, l5 = b["arr"]["M5"][1], b["arr"]["M5"][2]
    low = l5 if sg > 0 else -h5
    kmax = int(np.searchsorted(e5, te, "right")) - 1
    for p in range(kmax - 2, max(kmax - 1500, 2), -1):
        v = low[p]
        if v > low[p - 1] or v > low[p - 2] or v > low[p + 1] or v > low[p + 2]:
            continue
        if var == "s" and (v in (low[p - 1], low[p - 2], low[p + 1], low[p + 2])):
            continue
        ln = sg * lv(kmax if var == "e" else p)
        if not v < ln:
            continue
        t = m["t"]; a = int(np.searchsorted(t, e5[p])); z = int(np.searchsorted(t, te))
        ext = (m["BidLow"] if sg > 0 else -m["BidHigh"])[a:z]
        raw = sg * v - sg * PIP
        broke = len(ext) and ext.min() < v - 1e-9
        fin = sg * ext.min() - sg * PIP if broke else raw
        return round(float(raw), 3), round(float(fin), 3), iso(e5[p])
    return None, None, ""

def crosses(b, level, te):
    e5 = b["end"]["M5"]; c = b["arr"]["M5"][3]; a = int(np.searchsorted(e5, te - 24 * 60 * MIN, "right")); z = int(np.searchsorted(e5, te, "right"))
    sd = np.sign(np.round(c[a:z] - level, 6)); sd = sd[sd != 0]
    return int((sd[1:] != sd[:-1]).sum())

def line_fn(s):
    y = s["line"]; a = s["a"]
    def f(k):
        j = k - a
        if 0 <= j < len(y): return y[j]
        if j < 0: return y[0] + (y[1] - y[0]) * j
        return y[-1] + (y[-1] - y[-2]) * (j - len(y) + 1)
    return f

def tri_fn(b, x, side):
    up = side == "買い"; p = "upper" if up else "lower"; e = b["end"][x["tf"]]; e5 = b["end"]["M5"]
    na, nb = (int(np.searchsorted(e, ns(x[f"{p}_{q}_t"]))) for q in "ab"); pa, pb = float(x[f"{p}_a_px"]), float(x[f"{p}_b_px"])
    def f(k):
        n = int(np.searchsorted(e, e5[k]))
        return pa + (pb - pa) * (n - na) / (nb - na)
    return f

# 三角の確かめ後の読み(最初の値が先に決めた読み)。次の足: 線の外ならよい/陽線(売りは陰線)も要る。1 本目: 外ならよい/陽線も要る
TRIV = list(itertools.product((0, 1), (0, 1), (0, 1)))     # 3 つ目: 探し始め = 抜けの時刻/その 1 本(三角の足)前

def tri_entry(m, b, x, side, v):
    f = tri_fn(b, x, side); sg = 1 if side == "買い" else -1; e5 = b["end"]["M5"]; o, c, atr = b["arr"]["M5"][0], b["arr"]["M5"][3], b["atr5"]
    back = {"M5": 5, "M15": 15, "H1": 60, "H4": 240}.get(x["tf"], 0) if v[2] else 0
    k0 = int(np.searchsorted(e5, ns(x["c_break_t"]) - back * MIN, "right" if v[2] else "left"))
    for k in range(k0, k0 + 100):
        d1 = sg * (c[k] - f(k)); d2 = sg * (c[k + 1] - f(k + 1))
        if (d1 >= 0.3 * atr[k] and d2 > 0.001 and (not v[0] or sg * (c[k + 1] - o[k + 1]) > 0)
                and (not v[1] or sg * (c[k] - o[k]) > 0)):
            j = int(np.searchsorted(m["t"], e5[k + 1]))
            return int(m["t"][j]), float(m["AskOpen" if sg > 0 else "BidOpen"][j]), iso(e5[k + 1])
    return None, None, ""

def run(i, n):
    m, b, S = load(); TRI = {r["id"]: r for r in rd("step_bl_tri").to_dict("records")}
    out = []
    for r in M.iloc[i::n].to_dict("records"):
        o = dict(id=r["id"], 形=r["形"]); te = ns(r["入る時刻_utc"]); sg = 1 if r["向き"] == "買い" else -1
        o.update(今_時刻=r["入る時刻_utc"], 今_値段=r["入る値段"], 今_損切り=r["損切り"], 今_損切り_前=r["損切り_前"], 今_利確=r["利確"])
        j = int(np.searchsorted(m["t"], te)); o["今の時刻の始値"] = round(float(m["AskOpen" if sg > 0 else "BidOpen"][j]), 3) if m["t"][j] == te else ""
        if r["形"] == "e2":
            s = S[r["id"]]; o["場面の時刻"] = str(s["T"])[:16]; o["触れた時刻"] = str(s["touch"])[:16]; o["向き違い"] = s["side"] != r["向き"]
            o["v"] = {v: e2(m, b, s, v) for v in VARIANTS}; lv = line_fn(s)
        else:
            x = TRI[r["id"].replace("_cf", "")]; lv = tri_fn(b, x, r["向き"])
            o["向き違い"] = ("買い" if x["c_side"] == "上" else "売り") != r["向き"]
            o["tri"] = {v: tri_entry(m, b, x, r["向き"], v) for v in TRIV}
            o["線の値段の差"] = abs(tri_fn(b, x, "買い" if x["c_side"] == "上" else "売り")(int(np.searchsorted(b["end"]["M5"], ns(x["c_break_t"])))) - float(x["c_line_px"]))
        o["s6"] = {v: s6(m, b, r["向き"], te, lv, v) for v in "aes"}      # 入る時刻は今の物を使い、損切りだけを比べる
        # 利確: 節目の決まりだけ(壁そのものは文に定義が無い)
        en, tp, st = float(r["入る値段"]), float(r["利確"]), float(r["損切り"])
        o["利確の節目の回数"] = crosses(b, round(tp), te) if "キリ番" in r["利確の種類"] and abs(tp - round(tp)) < 0.02 else ""
        lo, hi = sorted((en, tp))
        o["手前の節目"] = ";".join(f"{y}={crosses(b, y, te)}" for y in range(int(np.ceil(lo + 0.011)), int(np.floor(hi - 0.011)) + 1))
        o["倍_今"] = (tp - en) * sg / ((en - st) * sg) if (en - st) * sg > 0 else -1.0
        out.append(o)
    (W / f"part_{i}.pkl").write_bytes(pickle.dumps(out))
    print(i, len(out))

if __name__ == "__main__":
    if sys.argv[1] == "run":
        run(int(sys.argv[2]), int(sys.argv[3]))

# ---- join: 表にまとめる。作り直した値は「先に決めた読み」の値(触れた時刻だけは足の終わり=控えの意味に合わせた)
BASE = (0, 0, 0, 0, 1, 0); TBASE = (0, 0, 0)
KIND = ["文が足りない(同じ値の山谷)", "文が足りない(山と押しをどの組にするか)", "文が足りない(30 分をどこから)",
        "プログラムが文と違う(前にそろった形を場面の時刻に入れる など)", "私の読み違い(触れた時刻の意味)",
        "プログラムが文と違うか文が足りない(底を割るを場面の時刻の後だけにする など)"]
TKIND = ["文が足りない(次の足の『同じ向き』=陽線・陰線)", "文が足りない(1 本目の向き)", "文が足りない(どの足から探すか)"]

BEST = (0, 2, 1, 2, 1, 2); TBEST = (1, 0, 1)   # 今の値と一番多く合った読み(後から探した)

def why(vals, cur, base, best, names, kinds):
    """一番多く合った読みで合う行は、そこから先に決めた読みへ 1 つずつ戻し、戻すと合わなくなる所だけを理由にする。"""
    hit = lambda v: vals[v][0] is not None and iso(vals[v][0]) == cur
    if hit(best):
        v = best
        for k in range(len(v)):
            w = v[:k] + (base[k],) + v[k + 1:]
            if hit(w):
                v = w
        return " / ".join(f"{kinds[k]}: {names[k][v[k]]}" for k in range(len(v)) if v[k] != base[k])
    return "別の組み合わせの読みだけで合う(未分類)" if any(hit(v) for v in vals) else "どの読みでも合わない(未分類)"

def join():
    R = sum((pickle.loads((W / f"part_{i}.pkl").read_bytes()) for i in range(4)), [])
    R = {o["id"]: o for o in R}; names = [a for a in AXES.values()]
    tnames = [("次の足は線の外ならよい", "次の足も陽線(売りは陰線)"), ("1 本目は外ならよい", "1 本目も陽線"), ("抜けの時刻から", "三角の足 1 本前から")]
    grp = M.groupby(["入る時刻_utc", "向き"]).id.apply(list).to_dict()
    rows = []
    def add(i, item, now, new, same, reason):
        rows.append(dict(id=i, 項目=item, 今の値=now, 作り直した値=new, 同じか=same, 理由=reason))
    for r in M.to_dict("records"):
        i = r["id"]; o = R[i]
        x = o["v"][BASE] if r["形"] == "e2" else o["tri"][TBASE]
        t = iso(x[0]) if x[0] is not None else ""; same = t == r["入る時刻_utc"]
        rs = "" if same else (why(o["v"], r["入る時刻_utc"], BASE, BEST, names, KIND) if r["形"] == "e2"
                              else why(o["tri"], r["入る時刻_utc"], TBASE, TBEST, tnames, TKIND))
        add(i, "入る時刻", r["入る時刻_utc"], t or f"入らない({x[1]})", "○" if same else "×", rs)
        p = f"{x[1]:.3f}" if x[0] is not None else ""; ps = p != "" and abs(x[1] - float(r["入る値段"])) < 0.0005
        add(i, "入る値段", r["入る値段"], p, "○" if ps else "×", "" if ps else ("入る時刻が違うため" if not same else "値段だけ違う"))
        for item, k, col in (("損切り", 1, "損切り"), ("損切り_前", 0, "損切り_前")):
            new = o["s6"]["a"][k]
            if r[col] == "": continue
            ok = new is not None and abs(new - float(r[col])) < 0.0005
            add(i, item, r[col], "" if new is None else f"{new:.3f}", "○" if ok else "×", "" if ok else "未分類")
        add(i, "利確", r["利確"], "", "照らせない", "文が足りない(『手前の壁』の足・山谷・期間が 1 と 2 に無い)")
        bad = o["利確の節目の回数"] != "" and o["利確の節目の回数"] >= 3
        near = any(int(q.split("=")[1]) < 3 for q in o["手前の節目"].split(";") if q)
        add(i, "利確_1円の節目の決まり", r["利確の種類"], f"利確の節目を越えた回数={o['利確の節目の回数']} 手前の節目={o['手前の節目']}", "×" if bad or near else "○", "")
        two = "○" if o["倍_今"] >= 2 - 1e-9 else "×"
        add(i, "2倍以上", r["2倍以上"], two, "○" if two == r["2倍以上"] else "×", "今の値段・損切り・利確から計算")
        others = [q for q in grp[(r["入る時刻_utc"], r["向き"])] if q != i]
        note = f"文だけでは 1 つに決まらない恐れ: 同じ分・同じ向きが他に {len(others)} 行(上の足・先に抜けた方の意味が要る)" if others else "勝ち負け(出た時刻)が要るので照らしていない"
        for col in ("組_合わせ", "組_三角だけ"):
            add(i, col, r[col], "", "照らせない", note)
    d = pd.DataFrame(rows)
    buf = io.BytesIO()
    with gzip.GzipFile(fileobj=buf, mode="wb", mtime=0) as g:
        g.write(("# 実験・観測専用。勝ち負けは読んでいない。手順FZ: 土台の表の別計算(PREREG_clean.md の 1・2 の文から)。\n"
                 "# 作り直した値=先に決めた読み。理由=今の値と合う読み(後から探した)のうち変える所が一番少ない物。独立の一致ではない。\n"
                 + d.to_csv(index=False)).encode())
    (H / "tables/step_fz_base.csv.gz").write_bytes(buf.getvalue())
    print(d.groupby(["項目", "同じか"]).size().to_string())
    for item in ("入る時刻",):
        q = d[(d.項目 == item) & (d.同じか == "×")]
        from collections import Counter
        C = Counter(s.split(":")[0].strip() for v in q.理由 for s in v.split(" / "))
        print(C)
        for k in C:
            print(k, q[q.理由.str.contains(k, regex=False)].id.head(3).tolist())
        print("1 つだけで合う", Counter(v.split(":")[0] for v in q.理由 if " / " not in v))
    for f, lbl in ((lambda o: o["形"] == "e2", "e2"), (lambda o: o["形"] != "e2", "tri")):
        print(lbl, "先の読みで同じ", sum((d.id.map(lambda i: f(R[i]))) & (d.項目 == "入る時刻") & (d.同じか == "○")))
    g = [v for v in grp.values() if len(v) > 1]
    print("同じ分・同じ向きの組", len(g), "行", sum(map(len, g)), "id 例", [v[:3] for v in g[:3]])

if __name__ == "__main__" and sys.argv[1] == "join":
    join()
