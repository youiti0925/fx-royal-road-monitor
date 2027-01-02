"""実験。観測専用 / READY通知不可 / 売買未使用。手順JC: PREREG_ROYAL1 追記 38 の 38C。王道の場面(主・重ね)に付ける、ボリンジャーの見方 8 列。
列は IDEAS.csv の I323・I324・I326・I327・I329・I330・I331・I332。勝ち負け・入った後の足は使わない。良い向きはここでは決めない。数字は全部 AI の仮。
帯・足・穴の扱い・向きは HINT_PLAN_3.md と同じ(step_hb_ways3.py の Book をそのまま使う): Bid 終値の直前20本の平均 ± σ(母集団)、
入る時刻までに閉じた足だけ、直前の1分足が3分より古い/使う窓が4日を超える穴をまたぐ/足が足りない時は「分からない」。1分足は 2022-02-11〜2024-01-31。
式(「AI の仮」= IDEAS に決まっていないので 1 つに決めた所と理由):
 I323 15分足の終値が、その足の帯の入る向き1σより外(線ちょうどは外でない)に、直近の足から続けて何本か。今の足が内側なら 0。
 I324 AI の仮。足は 5分足(出典 BB2_FINDINGS BC02 の「できる」の書き方)。山(入る向きの。売りは谷)= 終値が前の2本より先で、後の2本以上(後の2本も T までに閉じた足)。
      直近48本(4時間。古すぎる山どうしを比べないため)の中の新しい2つ。高値安値でなく終値を使う(%b も帯も終値で作るので、同じ物どうしを比べる)。
      %b = 入る向きに (終値−真ん中)/(4σ)+0.5。新しい山が値段は先 かつ %b は低い = 1、その他 = 0。山が2つ無ければ「分からない」。
 I326 AI の仮。15分足の帯の幅(4σ)。直近125本の一番大きい幅が直近12本の中にあり、今の幅がそれより小さい = 1、その他 = 0。
      理由:「上の端まで広がった」を 125本の最大とすれば、出典にある 125 と 12 のほかに境目の数字を足さなくて済む。
 I327 1時間足の終値が入る向きの 2σ より外 = 2、1σ より外 = 1、その他 = 0。AI の仮: 逆向きの側も「走っても進んでもいない」ので 0。
 I329 AI の仮: 足は 1時間足(BC13)。今の閉じた終値を、21本前の足の帯と比べる。2σ より外 = 2、1σ より外 = 1、その他 = 0(向きは入る向き)。
 I330 15分足。20本と50本の帯(2σ)。( |下の線の差| − |上の線の差| ) を入る向きに + にそろえ、20本の σ で割る。
      AI の仮: 出典は真ん中の線(値段)で割るが、値段で割ると上下を裏返した時に鏡にならないので、B5・B6 と同じく σ で割る。
 I331 15分足の直近2本の終値が、それぞれの足の帯の入る向き 2σ より外 = 1、その他 = 0。AI の仮:「出た後か」は、入る時の直近2本で見る。
 I332 AI の仮: 15分足。値幅の帯はケルトナー(LazyBear の版。BC16): 20本平均の終値 ± 1.5×(真の値幅の20本の単純平均)。
      帯(20本・2σ)がその内側 = 1(2σ < 1.5×値幅)、その他 = 0。値幅は Bid の高値・安値。向きに関係しない。勢いの棒の部分は列にしていない。
python3 -B step_jc_bb.py build | check i n | break | mirror | corr | pics 番号..."""
import importlib.util
import io
import sys
from pathlib import Path
sys.dont_write_bytecode = True
import numpy as np
import pandas as pd

CODE = Path(__file__).resolve().parent; TAB = CODE.parent / "tables"; ROOT = CODE.parents[2]
sp = importlib.util.spec_from_file_location("hbw", CODE / "step_hb_ways3.py"); W = importlib.util.module_from_spec(sp); sp.loader.exec_module(W)
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/jc")
OUT = TAB / "step_jc_bb.csv.gz"; PICS = ROOT / "docs/research/v7_scenes/step_jc"
UNK, HOLE = W.UNK, W.HOLE
COLS = ["I323", "I324", "I326", "I327", "I329", "I330", "I331", "I332"]
MID = ["I324_古い山_utc", "I324_新しい山_utc", "I324_古い終値", "I324_新しい終値", "I324_古いpctb", "I324_新しいpctb",
       "I326_今の幅pips", "I326_125本の最大pips", "I326_最大は何本前", "I327_終値の場所σ", "I329_21本前の帯から見た場所σ",
       "I330_上の差pips", "I330_下の差pips", "I330_σpips", "I332_帯の半分pips", "I332_値幅の帯の半分pips"]
HEAD = W.HEAD
BANNED = set("X3242 X2305 R2524 X5500 X1035 R0870 X3015 X4190 X5297 X2548 R2083 X0341 X0858 X2496 X4475 X2888 X6262 X0286 R0499 X3292".split())
utc = lambda m: str(np.datetime64(int(m), "m"))


def read_m1():
    f = WORK / "m1.npz"
    if not f.exists():
        parts = []; names = ["BidOpen", "BidHigh", "BidLow", "BidClose"]
        for y in (2022, 2023, 2024):
            for ch in pd.read_csv(ROOT / f"data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz", usecols=["DateTime"] + names, chunksize=20000):
                t = pd.to_datetime(ch.DateTime, format="%m/%d/%Y %H:%M:%S.%f"); keep = (t < pd.Timestamp("2024-02-01")).values
                x = ch.loc[keep, names].copy(); x["t"] = t[keep].values; parts.append(x)
                if not keep.all(): break
        x = pd.concat(parts).sort_values("t").drop_duplicates("t")
        m = x.t.values.astype("datetime64[m]").astype(np.int64); use = (m >= W.START) & (m < W.STOP)
        WORK.mkdir(parents=True, exist_ok=True)
        np.savez(f, t=m[use], o=x.BidOpen.values[use], h=x.BidHigh.values[use], l=x.BidLow.values[use], c=x.BidClose.values[use])
    d = dict(np.load(f)); return d["t"], d["o"], d["h"], d["l"], d["c"]


class Book(W.Book):
    def __init__(self, t, h, l, c):
        super().__init__(t, c)
        g = t // 15; first = np.r_[0, np.flatnonzero(g[1:] != g[:-1]) + 1]
        self.h15, self.l15 = np.maximum.reduceat(h, first), np.minimum.reduceat(l, first)


def beyond(z, sd, k):
    """z = 向き×(終値−真ん中)。-> 2 / 1 / 0。"""
    return 2 if z - 2 * sd > 1e-9 else 1 if z - sd > 1e-9 else 0


def row(bk, T, sg):
    o = {c: UNK for c in COLS + MID}; why = []

    def get(m, back, name):
        k, e = bk.at(m, T, back)
        if k is None: why.append(f"{name}:{e}")
        return k

    # I323
    k = get(15, 0, "I323")
    if k is not None:
        s, c, mid, sd = bk.bars[15]; n = 0
        while k - n >= 19 and sg * (c[k - n] - mid[k - n]) - sd[k - n] > 1e-9: n += 1
        if k - n < 19: why.append("I323:15分足が足りない")
        elif get(15, n, "I323") is not None: o["I323"] = n
    # I324
    k = get(5, 49, "I324")
    if k is not None:
        s, c, mid, sd = bk.bars[5]; z = np.round(sg * c, 5); peaks = []
        for i in range(k - 2, k - 48, -1):
            if z[i] > z[i - 1] and z[i] > z[i - 2] and z[i] >= z[i + 1] and z[i] >= z[i + 2]:
                peaks.append(i)
                if len(peaks) == 2: break
        if len(peaks) < 2: why.append("I324:山が2つ無い")
        elif not min(sd[peaks[0]], sd[peaks[1]]) > 1e-9: why.append("I324:σが0")
        else:
            new, old = peaks; pb = {i: sg * (c[i] - mid[i]) / (4 * sd[i]) + .5 for i in peaks}
            o["I324"] = int(z[new] > z[old] and pb[new] < pb[old] - 1e-9)
            o.update({"I324_古い山_utc": utc(s[old]), "I324_新しい山_utc": utc(s[new]), "I324_古い終値": round(float(c[old]), 5),
                      "I324_新しい終値": round(float(c[new]), 5), "I324_古いpctb": round(float(pb[old]), 4), "I324_新しいpctb": round(float(pb[new]), 4)})
    # I326
    k = get(15, 124, "I326")
    if k is not None:
        w = np.round(4 * bk.bars[15][3][k - 124:k + 1], 9); top = w.max()
        o["I326"] = int(w[-12:].max() >= top and w[-1] < top)
        o.update({"I326_今の幅pips": round(100 * float(w[-1]), 3), "I326_125本の最大pips": round(100 * float(top), 3),
                  "I326_最大は何本前": int(124 - np.flatnonzero(w >= top)[-1])})
    # I327
    k = get(60, 0, "I327")
    if k is not None:
        s, c, mid, sd = bk.bars[60]
        if sd[k] > 1e-9:
            z = sg * (c[k] - mid[k]); o["I327"] = beyond(z, sd[k], k); o["I327_終値の場所σ"] = round(float(z / sd[k]), 4)
        else: why.append("I327:σが0")
    # I329
    k = get(60, 21, "I329")
    if k is not None:
        s, c, mid, sd = bk.bars[60]; j = k - 21
        if sd[j] > 1e-9:
            z = sg * (c[k] - mid[j]); o["I329"] = beyond(z, sd[j], j); o["I329_21本前の帯から見た場所σ"] = round(float(z / sd[j]), 4)
        else: why.append("I329:σが0")
    # I330
    k = get(15, 30, "I330")
    if k is not None:
        s, c, mid, sd = bk.bars[15]; m50, s50 = c[k - 49:k + 1].mean(), c[k - 49:k + 1].std()
        up = abs((mid[k] + 2 * sd[k]) - (m50 + 2 * s50)); dn = abs((mid[k] - 2 * sd[k]) - (m50 - 2 * s50))
        if sd[k] > 1e-9:
            o["I330"] = round(float(sg * (dn - up) / sd[k]), 4)
            o.update({"I330_上の差pips": round(100 * float(up), 3), "I330_下の差pips": round(100 * float(dn), 3), "I330_σpips": round(100 * float(sd[k]), 3)})
        else: why.append("I330:σが0")
    # I331
    k = get(15, 1, "I331")
    if k is not None:
        s, c, mid, sd = bk.bars[15]
        o["I331"] = int(all(sg * (c[i] - mid[i]) - 2 * sd[i] > 1e-9 for i in (k - 1, k)))
    # I332
    k = get(15, 1, "I332")
    if k is not None:
        s, c, mid, sd = bk.bars[15]; h, l, pc = bk.h15[k - 19:k + 1], bk.l15[k - 19:k + 1], c[k - 20:k]
        atr = np.maximum.reduce([h - l, np.abs(h - pc), np.abs(l - pc)]).mean()
        o["I332"] = int(1.5 * atr - 2 * sd[k] > 1e-9)
        o.update({"I332_帯の半分pips": round(200 * float(sd[k]), 3), "I332_値幅の帯の半分pips": round(150 * float(atr), 3)})
    o["分からない理由"] = " / ".join(why)
    return o


def one(bk, r):
    o = {k: r[k] for k in HEAD}; o.update(row(bk, W.MINS(r["入る時刻_utc"]), W.sign(r["向き"]))); return o


def rd(p=OUT):
    return pd.read_csv(p, dtype=str, keep_default_na=False)


def build():
    assert not OUT.exists()
    t, o, h, l, c = read_m1(); bk = Book(t, h, l, c)
    X = pd.DataFrame([one(bk, r) for r in W.scenes().to_dict("records")], columns=HEAD + COLS + MID + ["分からない理由"])
    X.to_csv(OUT, index=False, compression="gzip")
    X = rd(); print(X.shape, X["組_合わせ"].value_counts().to_dict())
    for k in COLS:
        v = pd.to_numeric(X[k], errors="coerce")
        print(k, "分からない", int(v.isna().sum()), v.value_counts().sort_index().to_dict() if k != "I330" else v.quantile([0, .25, .5, .75, 1]).round(2).tolist())
    print(X["分からない理由"][X["分からない理由"] != ""].str.split(" / ").explode().value_counts().to_dict())


# ---- 別の書き方(pandas。場面ごとに、時刻より前の1分足だけから足と帯を作り直す)----
def other(x, T, sg):
    x = x.iloc[x.index.searchsorted(T - 45 * 1440):x.index.searchsorted(T)]
    fresh = len(x) and T - 1 - x.index[-1] <= 3

    def frames(m):
        g = x.groupby(x.index // m).agg(h=("h", "max"), l=("l", "min"), c=("c", "last"))
        g = g[(g.index + 1) * m <= T]
        g["mid"] = g.c.rolling(20).mean(); g["sd"] = g.c.rolling(20).std(ddof=0)
        return g

    def ok(g, m, n):  # 直前 n 本の帯が使えるか
        if not fresh or len(g) < n + 19: return False
        return np.diff(np.r_[g.index[-(n + 19):] * m, T]).max() <= HOLE

    a, b, h = frames(5), frames(15), frames(60); v = {}
    if ok(b, 15, 1):
        out = (sg * (b.c - b.mid) > b.sd + 1e-9).values[::-1]
        n = int(np.argmin(out))
        if ok(b, 15, n + 1): v["I323"] = n
    if ok(a, 5, 50):
        z = (sg * a.c).round(5)
        peak = (z > z.shift(1)) & (z > z.shift(2)) & (z >= z.shift(-1)) & (z >= z.shift(-2))
        peak.iloc[-2:] = False
        p = a[peak & (np.arange(len(a)) >= len(a) - 48)].tail(2)
        if len(p) == 2:
            pb = sg * (p.c - p["mid"]) / (4 * p.sd) + .5
            v["I324"] = int(sg * p.c.iloc[1] > sg * p.c.iloc[0] + 1e-9 and pb.iloc[1] < pb.iloc[0] - 1e-9)
    if ok(b, 15, 125):
        w = (4 * b.sd).tail(125).round(9).reset_index(drop=True); where = w[w == w.max()].index
        v["I326"] = int(where.max() >= 113 and w.iloc[-1] < w.max())
    level = lambda c, g: int(sg * (c - g["mid"]) > g.sd + 1e-9) + int(sg * (c - g["mid"]) > 2 * g.sd + 1e-9)
    if ok(h, 60, 1): v["I327"] = level(h.c.iloc[-1], h.iloc[-1])
    if ok(h, 60, 22): v["I329"] = level(h.c.iloc[-1], h.iloc[-22])
    if ok(b, 15, 31):
        m50 = b.c.rolling(50).mean().iloc[-1]; s50 = b.c.rolling(50).std(ddof=0).iloc[-1]; m20, s20 = b["mid"].iloc[-1], b.sd.iloc[-1]
        dn = abs((m20 - 2 * s20) - (m50 - 2 * s50)); up = abs((m20 + 2 * s20) - (m50 + 2 * s50))
        v["I330"] = sg * (dn - up) / s20
    if ok(b, 15, 2):
        v["I331"] = int((sg * (b.c - b["mid"]) > 2 * b.sd + 1e-9).tail(2).all())
        tr = pd.concat([b.h - b.l, (b.h - b.c.shift()).abs(), (b.l - b.c.shift()).abs()], axis=1).max(axis=1)
        v["I332"] = int(2 * b.sd.iloc[-1] < 1.5 * tr.tail(20).mean() - 1e-9)
    return v


def check(part, n):
    t, o, h, l, c = read_m1(); x = pd.DataFrame(dict(h=h, l=l, c=c), index=t)
    bad = []; cells = unk = 0
    for r in rd().iloc[part::n].to_dict("records"):
        v = other(x, W.MINS(r["入る時刻_utc"]), W.sign(r["向き"]))
        for k in COLS:
            cells += 1
            if r[k] == UNK:
                unk += 1
                if k in v: bad.append((r["id"], k, r[k], v[k]))
            elif k not in v or not abs(float(r[k]) - v[k]) <= 2e-4: bad.append((r["id"], k, r[k], v.get(k)))
    print("別の書き方", part, "/", n, "照らした値(分からないも含む)", cells, "うち分からない", unk, "違い", len(bad), [b for b in bad if b[0] not in BANNED][:8])


def brk():
    t, o, h, l, c = read_m1(); full = Book(t, h, l, c); M = W.scenes(); rs = np.random.RandomState(3108)

    def broken(T):
        a = int(np.searchsorted(t, T - 60 * 1440)); b = int(np.searchsorted(t, T)); e = min(b + 3000, len(t))
        cc, hh, ll = c[a:e].copy(), h[a:e].copy(), l[a:e].copy()
        r = 50 + 100 * rs.rand(e - b); cc[b - a:] = r; hh[b - a:] = r + 5; ll[b - a:] = r - 5
        return Book(t[a:e], hh, ll, cc)
    after = before = 0
    for r in M.iloc[rs.choice(len(M), 60, replace=False)].to_dict("records"):
        T = W.MINS(r["入る時刻_utc"]); base = one(full, r)
        after += one(broken(T), r) != base
        before += one(broken(T - 1), r) != base
    print("入る時刻より後を壊した 60 場面で答えが変わった数", after, "/ 効き目の確かめ(直前の1分足も壊す)で変わった数", before)


def mirror():
    t, o, h, l, c = read_m1(); a = Book(t, h, l, c); b = Book(t, 300 - l, 300 - h, 300 - c); bad = {k: 0 for k in COLS}
    M = W.scenes().to_dict("records")
    for r in M:
        T, sg = W.MINS(r["入る時刻_utc"]), W.sign(r["向き"]); u, v = row(a, T, sg), row(b, T, -sg)
        for k in COLS:
            if u[k] == UNK or v[k] == UNK: bad[k] += u[k] != v[k]
            else: bad[k] += abs(u[k] - v[k]) > 2e-4
    print("裏返し(値段 300−p、向き逆)", len(M), "行の違い", bad)


def corr():
    X = rd(); H = rd(W.OUT); assert (X.id.values == H.id.values).all()
    T = pd.DataFrame({k: pd.to_numeric(X[k], errors="coerce") for k in COLS})
    for k in W.B: T[k] = pd.to_numeric(H[k], errors="coerce")
    for label, mask in (("主+重ね", np.ones(len(X), bool)), ("主", (X["組_合わせ"] == "主").values)):
        C = T[mask].corr(method="spearman")
        print("順位の相関", label, int(mask.sum()), "行"); print(C.loc[COLS, W.B].round(2).to_string())
        cs = list(C.columns)
        print(" |r|>0.8 の組", [(a, b, round(C.at[a, b], 3)) for i, a in enumerate(cs) for b in cs[i + 1:] if abs(C.at[a, b]) > .8 and (a in COLS or b in COLS)])
        print(" 8列どうしで |r|>0.6", [(a, b, round(C.at[a, b], 3)) for i, a in enumerate(COLS) for b in COLS[i + 1:] if abs(C.at[a, b]) > .6])


# ---- 絵(入る時刻より前の足だけ)----
PICK = [("買い", "主", {"I331": "1"}), ("売り", "主", {"I324": "1"}), ("買い", "主", {"I326": "1"}),
        ("売り", "主", {"I329": "2", "I327": "2"}), ("買い", "重ね", {"I332": "1", "I327": "0"}), ("売り", "重ね", {"I323": "0", "I326": "0", "I324": "0"})]


def pick(X):
    rs = np.random.RandomState(38); used = []
    for side, group, want in PICK:
        s = X[(X["向き"] == side) & (X["組_合わせ"] == group) & ~X.id.isin(BANNED | set(used))]
        s = s[(s[COLS] != UNK).all(axis=1)]
        for k, v in want.items(): s = s[s[k] == v]
        used.append(s.id.iloc[rs.randint(len(s))])
    return used


def pics(nums):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    from PIL import Image
    sys.path.insert(0, str(ROOT / "scripts"))
    from picture_gate import NOTICE, headline
    font_manager.fontManager.addfont("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf")
    plt.rcParams.update({"font.family": "IPAGothic", "axes.unicode_minus": False, "font.size": 10})
    X = rd(); ids = pick(X); X = X.set_index("id", drop=False); M = W.scenes().set_index("id", drop=False)
    t, o, h, l, c = read_m1(); x = pd.DataFrame(dict(o=o, h=h, l=l, c=c), index=t); PICS.mkdir(parents=True, exist_ok=True)
    for n in nums:
        r = X.loc[ids[n - 1]]; e = M.loc[r.id]; T, sg, E = W.MINS(r["入る時刻_utc"]), W.sign(r["向き"]), float(e["入る値段"])
        past = x.iloc[x.index.searchsorted(T - 45 * 1440):x.index.searchsorted(T)]; assert past.index.max() < T

        def bars(m):
            g = past.groupby(past.index // m).agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"))
            g = g[(g.index + 1) * m <= T].copy()
            g["mid"] = g.c.rolling(20).mean(); g["sd"] = g.c.rolling(20).std(ddof=0)
            return g

        fig = plt.figure(figsize=(15, 14), dpi=75)
        gs = fig.add_gridspec(4, 1, height_ratios=[3, 3.4, 1.3, 3], left=.05, right=.69, top=.93, bottom=.03, hspace=.35)

        def candles(ax, v, m, title):
            k = np.arange(len(v)); col = np.where(v.c >= v.o, "#c33", "#25a")
            ax.vlines(k, v.l, v.h, color=col, lw=.8); ax.bar(k, np.maximum((v.c - v.o).abs(), .002), bottom=np.minimum(v.o, v.c), color=col, width=.65)
            ax.plot(k, v["mid"], color="#222", lw=1.2, label="20本平均")
            for mult, ls, cc, lab in ((1, "--", "#e80", "±1σ"), (2, "-", "#096", "±2σ")):
                ax.plot(k, v["mid"] + mult * v.sd, color=cc, ls=ls, lw=1, label=lab); ax.plot(k, v["mid"] - mult * v.sd, color=cc, ls=ls, lw=1)
            ax.set_xlim(-1, len(v) + 1); ix = np.linspace(0, len(v) - 1, 5).astype(int)
            ax.set_xticks(ix); ax.set_xticklabels([utc(v.index[i] * m).replace("T", " ")[5:] for i in ix])
            ax.ticklabel_format(axis="y", useOffset=False); ax.grid(alpha=.2); ax.set_title(title, loc="left")

        g = bars(60); v = g.tail(60); ax = fig.add_subplot(gs[0])
        candles(ax, v, 60, "1時間足(I327・I329)。紫の点線=今の終値、灰の縦線=21本前の足")
        ax.axhline(v.c.iloc[-1], color="#a0a", ls=":", lw=1.2); ax.axvline(len(v) - 22, color="#888", lw=1.2)
        ax.legend(loc="lower right", bbox_to_anchor=(1, 1), ncol=3, fontsize=9, frameon=False)
        g = bars(15); m50 = g.c.rolling(50).mean(); s50 = g.c.rolling(50).std(ddof=0)
        tr = pd.concat([g.h - g.l, (g.h - g.c.shift()).abs(), (g.l - g.c.shift()).abs()], axis=1).max(axis=1).rolling(20).mean()
        v = g.tail(80); ax = fig.add_subplot(gs[1]); candles(ax, v, 15, "15分足(I323・I330・I331・I332)。水色=50本の帯±2σ、茶=値幅の帯(20本平均±1.5×値幅)")
        k = np.arange(len(v))
        for s in (1, -1):
            ax.plot(k, (m50 + s * 2 * s50).tail(80), color="#3bd", lw=1.2); ax.plot(k, v["mid"] + s * 1.5 * tr.tail(80), color="#852", lw=1, ls="-.")
        w = (400 * g.sd).tail(125); ax = fig.add_subplot(gs[2]); ax.plot(np.arange(len(w)), w.values, color="#096")
        ax.axvspan(len(w) - 12.5, len(w) - .5, color="#fd8", alpha=.5); top = int(np.argmax(w.values)); ax.plot(top, w.values[top], "o", color="#c00")
        ax.set_title("15分足の帯の幅(pips)直近125本。黄=直近12本、赤丸=125本の最大(I326)", loc="left"); ax.grid(alpha=.2); ax.set_xlim(-1, len(w) + 1)
        g = bars(5); v = g.tail(60); ax = fig.add_subplot(gs[3]); candles(ax, v, 5, "5分足(I324)。○=比べた2つの山(売りは谷)の終値。古い=灰、新しい=黒")
        ax.plot(np.arange(len(v)), v.c, color="#555", lw=.7)
        for key, cc in (("古い", "#888"), ("新しい", "#000")):
            start = W.MINS(r[f"I324_{key}山_utc"]) // 5; i = list(v.index).index(start)
            ax.plot(i, float(r[f"I324_{key}終値"]), "o", ms=11, mfc="none", mec=cc, mew=2)
        stop, target = float(e["損切り"]), float(e["利確"])
        fig.text(.05, .98, f"JC_{n:02d}  {r.id}({r['組_合わせ']})ドル円 {r['向き']}  {r['入る時刻_utc'].replace('T', ' ')}(世界時)。その時刻より前に閉じた足だけ", fontsize=14)
        fig.text(.05, .964, NOTICE + "。" + headline(sg, E, stop, target), fontsize=10)
        yes = lambda k, a, b: a if r[k] == "1" else b
        body = [
            ("I323 1σの外に続けて何本(15分)", f"{r.I323} 本"),
            ("I324 値段は先、帯の中の場所は下(5分)", f"{r.I324}({yes('I324', '弱りの形', 'その形でない')})\n終値 {r['I324_古い終値']} → {r['I324_新しい終値']}\n%b {float(r['I324_古いpctb']):.2f} → {float(r['I324_新しいpctb']):.2f}(入る向き)"),
            ("I326 帯の幅の山を越えたか(15分)", f"{r.I326}({yes('I326', '越えて縮み始め', 'その形でない')})\n最大 {float(r['I326_125本の最大pips']):.1f} pips は {r['I326_最大は何本前']} 本前、今 {float(r['I326_今の幅pips']):.1f}"),
            ("I327 1時間足の場所(3段)", f"{r.I327}(2=2σの外 1=1σの外 0=その他)\n今の終値は入る向きに {float(r['I327_終値の場所σ']):+.2f}σ"),
            ("I329 21本前の帯の外か(1時間)", f"{r.I329}(2=2σの外 1=1σの外 0=その他)\n21本前の帯から見て {float(r['I329_21本前の帯から見た場所σ']):+.2f}σ"),
            ("I330 20本と50本の帯の離れ方(15分)", f"{float(r.I330):+.2f}\n下の線の差 {float(r['I330_下の差pips']):.1f} / 上の線の差 {float(r['I330_上の差pips']):.1f} pips"),
            ("I331 2本続けて2σの外(15分)", f"{r.I331}({yes('I331', '続けて外', 'そうでない')})"),
            ("I332 帯が値幅の帯の内側か(15分)", f"{r.I332}({yes('I332', '内側=力ため', '外へ出ている')})\n帯の半分 {float(r['I332_帯の半分pips']):.1f} / 値幅の帯の半分 {float(r['I332_値幅の帯の半分pips']):.1f} pips"),
        ]
        y = .93
        for title, text in body:
            fig.text(.71, y, title, fontsize=11.5, fontweight="bold"); fig.text(.71, y - .012, text, fontsize=11, va="top", linespacing=1.4)
            y -= .04 + .017 * (text.count("\n") + 1)
        buf = io.BytesIO(); fig.savefig(buf, format="png"); plt.close(fig)
        path = PICS / f"JC_{n:02d}.png"; assert not path.exists(), path
        Image.open(buf).convert("RGB").quantize(colors=48, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).save(path, optimize=True)
        assert path.stat().st_size <= 300_000, path.stat().st_size
        print(path.name, r.id, path.stat().st_size)


if __name__ == "__main__":
    a = sys.argv[1]
    if a == "check": check(int(sys.argv[2]), int(sys.argv[3]))
    elif a == "pics": pics([int(v) for v in sys.argv[2:]])
    else: {"build": build, "break": brk, "mirror": mirror, "corr": corr}[a]()
