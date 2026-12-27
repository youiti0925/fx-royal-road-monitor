"""Recognition audit of the D / H4 direction reader. NO trade outcomes anywhere. scene4 / royal_sma are imported read-only.
Run: python -B audit.py   (needs royal_sma scene pickle rs_sigs.pkl in SCENE_TMP)."""
import os, sys, pickle
from pathlib import Path
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
ME = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research_pdca/royal_sma/code"))
from common import *          # B, ST, STB, states, Waves, idx, own, np, pd, SCRATCH
ME = Path(__file__).resolve().parents[1]      # common/base also define ME: set ours after the import
from PIL import Image
import draw
from draw import plt, candles, draw_waves, dates

assert B["H4"]["end"].max() <= np.datetime64("2024-02-01")
RS = ("R1", "R2", "R3")
W3 = 1.5      # R3: reversal size in ATR14 (the system uses 3.0)
TB = ME / "tables"; PIC = ROOT / "docs/research/round106"
WORD = {1: "上", -1: "下", 0: "横ばい", 9: "不明"}
EN = {1: "up", -1: "down", 0: "flat"}


def r1(b):
    c = pd.Series(b["c"]); s20 = c.rolling(20).mean().values; s75 = c.rolling(75).mean().values; v = b["c"]
    out = np.where((v > s20) & (v > s75) & (s20 > s75), 1, np.where((v < s20) & (v < s75) & (s20 < s75), -1, 0))
    out[np.isnan(s75)] = 9
    return out


def r2(b, n=60):
    h, l, c = b["h"], b["l"], b["c"]; out = np.full(len(c), 9)
    for i in range(n - 1, len(c)):
        a = i - n + 1; kh, kl = a + int(np.argmax(h[a:i+1])), a + int(np.argmin(l[a:i+1]))
        pos = (c[i] - l[kl]) / (h[kh] - l[kl])
        out[i] = 1 if kh > kl and pos >= 2 / 3 else -1 if kl > kh and pos <= 1 / 3 else 0
    return out


def r3(b, mult=W3):
    """same zigzag as core.Waves big, but mult x ATR; last two highs and lows."""
    h, l, a = b["h"], b["l"], b["a"]; out = np.full(len(h), 9); P = []; d = hi = lo = 0
    for i in range(len(h)):
        if h[i] > h[hi]: hi = i
        if l[i] < l[lo]: lo = i
        up = d >= 0 and i > hi and np.isfinite(a[hi]) and h[hi] - l[i] >= mult * a[hi]
        dn = d <= 0 and i > lo and np.isfinite(a[lo]) and h[i] - l[lo] >= mult * a[lo]
        if up and dn: up, dn = hi < lo, lo <= hi
        if up:
            put(P, "H", hi, h[hi], i); d = -1; lo = hi + 1 + int(np.argmin(l[hi+1:i+1]))
        elif dn:
            put(P, "L", lo, l[lo], i); d = 1; hi = lo + 1 + int(np.argmax(h[lo+1:i+1]))
        H = [x[2] for x in P if x[0] == "H"][-2:]; L = [x[2] for x in P if x[0] == "L"][-2:]
        if len(H) == 2 and len(L) == 2:
            out[i] = 1 if H[1] > H[0] and L[1] > L[0] else -1 if H[1] < H[0] and L[1] < L[0] else 0
    return out


from core import put

T = {}
for tf in ("D", "H4"):
    b = B[tf]
    v1 = np.array([x["dir"] for x in states(b)[0]])
    v2 = np.array([x["dir"] for x in ST[tf]])
    T[tf] = pd.DataFrame(dict(end=b["end"], c=b["c"], V2=v2, V1=v1, R1=r1(b), R2=r2(b), R3=r3(b)))
    T[tf]["ok"] = (T[tf][["V2", "V1", *RS]] != 9).all(axis=1)


def opp(df, col="V2"):
    return sum(((df[col] == 1) & (df[r] == -1)) | ((df[col] == -1) & (df[r] == 1)) for r in RS)


def same(df, col="V2"):
    return sum((df[col] != 0) & (df[r] == df[col]) for r in RS)


def bar_measure():
    conf, summ = [], []
    for tf in ("D", "H4"):
        g = T[tf][T[tf].ok]
        print(f"== {tf}: bars compared {len(g)} of {len(T[tf])}, {g.end.iloc[0]} .. {g.end.iloc[-1]}")
        for col in ("V2", "V1", *RS):
            print(f"  share {col}: " + " ".join(f"{EN[d]} {100*(g[col]==d).mean():.0f}%" for d in (1, -1, 0)))
        for r in RS:
            for s in (1, -1, 0):
                row = dict(frame=tf, reading=r, system=EN[s], **{"reading_" + EN[d]: int(((g.V2 == s) & (g[r] == d)).sum()) for d in (1, -1, 0)})
                conf.append(row)
        n = len(g); ud = g[g.V2 != 0]; bad = ud[opp(ud) >= 2]; ov = g.V2 != g.V1
        x = dict(frame=tf, bars=n, system_updown=len(ud), opposite2=len(bad), pct_of_updown=round(100 * len(bad) / len(ud), 1),
                 notagree2=int((same(ud) <= 1).sum()), agree2=int((same(ud) >= 2).sum()),
                 flat_but_2readings_same_dir=int(((g.V2 == 0) & ((sum((g[r] == 1).astype(int) for r in RS) >= 2) | (sum((g[r] == -1).astype(int) for r in RS) >= 2))).sum()),
                 override_bars=int(ov.sum()), opposite2_override=int(ov.loc[bad.index].sum()),
                 opp2_override_V1flat=int((ov.loc[bad.index] & (bad.V1 == 0)).sum()), opp2_override_V1opposite=int((ov.loc[bad.index] & (bad.V1 == -bad.V2)).sum()),
                 opp2_V1_updown_same=int((~ov.loc[bad.index]).sum()), override_bars_opp2=int((opp(g[ov]) >= 2).sum()), no_override_updown=int(((~ov) & (g.V2 != 0)).sum()),
                 no_override_opp2=int((opp(g[(~ov) & (g.V2 != 0)]) >= 2).sum()))
        summ.append(x)
        for r in RS:
            x[f"up_vs_{r}down"] = int(((g.V2 == 1) & (g[r] == -1)).sum()); x[f"down_vs_{r}up"] = int(((g.V2 == -1) & (g[r] == 1)).sum())
    pd.DataFrame(conf).to_csv(TB / "confusion.csv", index=False)
    pd.DataFrame(summ).to_csv(TB / "summary.csv", index=False)
    print(pd.DataFrame(conf).to_string(index=False)); print(pd.DataFrame(summ).T.to_string())


def variants():
    """recognition only: how candidate corrections of the override would read. NOT implemented in scene4."""
    rows = []
    for tf in ("D", "H4"):
        b = B[tf]; g = T[tf]; c = b["c"]; boxes = STB[tf][1]
        cut_edge = g.V2.values.copy()           # A: override ends at the first close back inside the box
        dead = set()
        for i in range(len(c)):
            if g.V2[i] == g.V1[i]: continue
            done = [(k, x) for k, x in enumerate(boxes) if x["end"] is not None and x["end"] <= i]
            if not done or any(x["start"] <= i and (x["end"] is None or x["end"] > i) for x in boxes): continue
            k, x = done[-1]
            edge = x["top"] if x["side"] == 1 else x["bot"]
            if (c[i] - edge) * x["side"] < 0: dead.add(k)
            if k in dead: cut_edge[i] = g.V1[i]
        never_opp = np.where((g.V1 != 0) & (g.V2 == -g.V1), g.V1, g.V2)
        only_agree = np.where((g.V2 != g.V1) & (g.V2 != 0), 0, g.V2)
        for name, col in (("now V2", g.V2.values), ("A end override on close back inside box", cut_edge), ("B override must not differ from V1 (else flat)", only_agree), ("C no box / override (V1)", g.V1.values)):
            y = g.assign(X=col)[g.ok]; ud = y[y.X != 0]
            rows.append(dict(frame=tf, variant=name, up=int((y.X == 1).sum()), down=int((y.X == -1).sum()), flat=int((y.X == 0).sum()),
                             opposite2=int((opp(ud, "X") >= 2).sum()), agree2=int((same(ud, "X") >= 2).sum()),
                             case_20220811=EN.get(int(col[idx(tf, np.datetime64("2022-08-11T01:15"))]))))
    v = pd.DataFrame(rows); v.to_csv(TB / "variants.csv", index=False); print(v.to_string(index=False))


def at_entries():
    S, _ = pickle.load(open(SCRATCH / "rs_sigs.pkl", "rb"))
    E = []
    for size in ("big", "small"):
        for tf, tag in (("H1", "T1"), ("M15", "T2")):
            E += [dict(set=f"royal_sma P2x{tag}", size=size, when=q["tau"], side=q["s"], cls=q["cls"]) for q in S[size, "P2", tf]]
    s4 = pd.read_csv(ROOT / "research_pdca/scene4/tables/entries_new.csv", parse_dates=["time"])
    for r in s4.itertuples():
        d = dirs(np.datetime64(r.time))
        assert (d["D"], d["H4"]) == (r.D, r.H4)
        E.append(dict(set="scene4 all enter points" , size=r.wtf, when=np.datetime64(r.time), side=r.d, cls=r.cls))
    out = []
    for x in E:
        row = dict(x); ok = True; k_side = {}
        for tf in ("D", "H4"):
            i = idx(tf, x["when"])
            if i < 0 or not T[tf].ok[i]: ok = False; continue
            y = T[tf].iloc[[i]]
            row[tf + "_sys"] = int(y.V2.iloc[0]); row[tf + "_V1"] = int(y.V1.iloc[0])
            for r in RS: row[f"{tf}_{r}"] = int(y[r].iloc[0])
            row[tf + "_sys_opp2"] = bool(opp(y).iloc[0] >= 2)
            row[tf + "_side_opp2"] = bool(sum(int(y[r].iloc[0]) == -x["side"] for r in RS) >= 2)
            row[tf + "_side_agree2"] = bool(sum(int(y[r].iloc[0]) == x["side"] for r in RS) >= 2)
        row["evaluable"] = ok
        out.append(row)
    e = pd.DataFrame(out); e.to_csv(TB / "entries.csv", index=False)
    summ = []
    sets = [(n, e[e.set == n]) for n in ("royal_sma P2xT1", "royal_sma P2xT2")]
    sets += [("royal_sma P2 T1+T2", e[e.set.str.startswith("royal")]), ("scene4 all", e[e.set.str.startswith("scene4")]),
             ("scene4 class a/b/c", e[e.set.str.startswith("scene4") & (e.cls != "x")])]
    for name, g in sets:
        n = len(g); g = g[g.evaluable]
        f = lambda s: int(s.astype(bool).sum())
        summ.append(dict(set=name, n=n, evaluable=len(g), H4_sys_opp2=f(g.H4_sys_opp2), D_sys_opp2=f(g.D_sys_opp2), either_sys_opp2=f(g.H4_sys_opp2.astype(bool) | g.D_sys_opp2.astype(bool)),
                         H4_side_opp2=f(g.H4_side_opp2), D_side_opp2=f(g.D_side_opp2), either_side_opp2=f(g.H4_side_opp2.astype(bool) | g.D_side_opp2.astype(bool)),
                         H4_side_agree2=f(g.H4_side_agree2), both_D_H4_side_agree2=f(g.H4_side_agree2.astype(bool) & g.D_side_agree2.astype(bool))))
    s = pd.DataFrame(summ); s.to_csv(TB / "entries_summary.csv", index=False); print(s.T.to_string())


def chart(i, tag, title, name):
    b = B["H4"]; y = T["H4"].iloc[i]; a = max(0, i - 149)
    W = Waves(b)
    for k in range(i + 1): W.step(k)
    cut = {k: v[:i+1] for k, v in b.items()}
    fig = plt.figure(figsize=(20, 12.5))
    fig.text(.5, .995, "観測専用 / READY通知不可 / 売買未使用", ha="center", va="top", fontsize=26, color="#a00000", bbox=dict(fc="#fff2f2", ec="#a00000"))
    fig.text(.02, .945, title, fontsize=30, va="top")
    fig.text(.02, .897, f"システムの4時間足の向き:{WORD[y.V2]}" + (f"(箱を抜けた後の上書き。高値安値だけなら{WORD[y.V1]})" if y.V2 != y.V1 else "(高値安値の形どおり)"),
             fontsize=30, va="top", color="#00306e")
    fig.text(.02, .852, f"目で確かめる3つ:R1 平均線={WORD[y.R1]}  R2 60本の位置={WORD[y.R2]}  R3 小さめの波={WORD[y.R3]}", fontsize=30, va="top", color="#00306e")
    ax = fig.add_axes([.055, .085, .925, .71])
    candles(ax, cut, a, i + 1)
    c = pd.Series(cut["c"])
    for n, col in ((20, "#1f9e5a"), (75, "#d01c24")): ax.plot(np.arange(a, i + 1), c.rolling(n).mean().values[a:], color=col, lw=2, alpha=.7)
    lo, hi = b["l"][a:i+1].min(), b["h"][a:i+1].max()
    ax.set_xlim(a - 1, i + 4); ax.set_ylim(lo - (hi - lo) * .05, hi + (hi - lo) * .08)
    draw_waves(ax, cut, W, STB["H4"][1], a, i + 1)
    dates(ax, cut, a, i + 1, nmax=8); ax.tick_params(labelsize=22)
    fig.text(.02, .012, "黒太=システムが向きを決める波 / 青細=小さい波 / 灰色の四角=箱 / 緑=20本平均 赤=75本平均。右はし=その時点(先は描かない)。日本時間。", fontsize=21)
    fig.savefig(PIC / name, dpi=80); plt.close(fig)


def pictures():
    draw.clock = lambda b: pd.DatetimeIndex(b["start"]) + pd.Timedelta("9h")
    g = T["H4"][T["H4"].ok]; ud = g[g.V2 != 0]
    pools = (("X", "食い違い", ud[opp(ud) >= 2].index.values), ("A", "一致", ud[same(ud) >= 2].index.values))
    rows, files = [], []
    for tag, jp, pool in pools:
        rng = np.random.default_rng(106)
        for n, i in enumerate(sorted(rng.choice(pool, 6, replace=False)), 1):
            jst = pd.Timestamp(B["H4"]["end"][i]) + pd.Timedelta("9h")
            name = f"{tag}{n}.png"
            chart(int(i), tag, f"{tag}{n}({jp}の組から無作為) {jst:%Y年%m月%d日 %H:%M} 時点の4時間足", name)
            files.append(name); rows.append(dict(chart=name, pool=jp, pool_size=len(pool), bar_end_utc=B["H4"]["end"][i], **{k: int(y) for k, y in T["H4"].loc[i, ["V2", "V1", *RS]].items()}))
    i = idx("H4", np.datetime64("2022-08-11T01:15"))
    chart(i, "C", "C(問題の場面)2022年08月11日 10:15 の買いの時点の4時間足", "C_20220811.png"); files.insert(6, "C_20220811.png")
    rows.append(dict(chart="C_20220811.png", pool="case", bar_end_utc=B["H4"]["end"][i], **{k: int(y) for k, y in T["H4"].loc[i, ["V2", "V1", *RS]].items()}))
    pd.DataFrame(rows).to_csv(TB / "pictures.csv", index=False)
    groups = (files[:4], files[4:7], files[7:11], files[11:])
    for k, names in enumerate(groups, 1):
        ims = [Image.open(PIC / m).convert("RGB") for m in names]
        w, h = 1200, ims[0].height * 1200 // ims[0].width
        sheet = Image.new("RGB", (2400, h * ((len(ims) + 1) // 2)), "white")
        for n, im in enumerate(ims): sheet.paste(im.resize((w, h), Image.LANCZOS), ((n % 2) * w, (n // 2) * h))
        sheet.save(PIC / f"sheet{k}.png")
    print(pd.DataFrame(rows).to_string(index=False))


if __name__ == "__main__":
    for tf in T: T[tf].to_csv(TB / f"bars_{tf}.csv", index=False)
    bar_measure(); variants(); at_entries(); pictures()
