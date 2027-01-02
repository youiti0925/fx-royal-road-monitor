"""実験・観測専用。手順FP3 の絵 4 枚。入る足の後は描かない。値段の決め(出る所・取る所)は描かない。python3 -B step_fp3_pics.py k24|d39|d48|d03"""
import sys, importlib.util, io, re
from pathlib import Path
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]; T = H / "tables"; OUT = H.parents[1] / "docs/research/v7_scenes/step_fp"
def L(n, f):
    s = importlib.util.spec_from_file_location(n, H / "code" / f); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
import numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.patches import Rectangle
from PIL import Image
for f in fm.findSystemFonts():
    if "gothic" in f.lower() or "cjk" in f.lower():
        fm.fontManager.addfont(f); plt.rcParams["font.family"] = fm.FontProperties(fname=f).get_name(); break
rd = lambda f: pd.read_csv(T / f, comment="#", dtype=str, keep_default_na=False)
ns = lambda t: np.datetime64(t, "ns")
jst = lambda t: str(np.datetime64(t, "m") + np.timedelta64(9, "h"))[5:16].replace("T", " ")

def candles(ax, o, h, l, c, end, a, b):
    for k, j in enumerate(range(a, b)):
        col = "#d84a3a" if c[j] >= o[j] else "#2b6cb0"; ax.plot([k, k], [l[j], h[j]], color=col, lw=.8)
        ax.add_patch(Rectangle((k - .35, min(o[j], c[j])), .7, max(abs(c[j] - o[j]), 1e-4), color=col))
    step = max(1, (b - a) // 7); ax.set_xticks(range(0, b - a, step)); ax.set_xticklabels([jst(end[a + k]) for k in range(0, b - a, step)], fontsize=8); ax.set_xlim(-1, b - a + 1)

def mark(ax, k, y, text, dy, col):
    ax.annotate(text, (k, y), xytext=(0, dy), textcoords="offset points", ha="center", va="bottom" if dy > 0 else "top", fontsize=8.5, color=col, arrowprops=dict(arrowstyle="->", color=col, lw=.9))

def save(fig, name, title):
    OUT.mkdir(parents=True, exist_ok=True); p = OUT / name; assert not p.exists() or "--again" in sys.argv, p
    fig.suptitle(f"実験・観測専用(入ってよいではない)  {title}\n右端が入る足。後の足は描いていない。時刻は日本時間", fontsize=11.5)
    fig.tight_layout(rect=(0, 0, 1, 1 - .75 / fig.get_size_inches()[1])); fig.savefig(p, dpi=85)
    if p.stat().st_size > 290_000: Image.open(p).convert("RGB").quantize(64).save(p, optimize=True)
    print(p, p.stat().st_size)

def k24():
    F = L("pp3", "step_fp3.py"); E = F.Tri(); X = rd("step_fp3_tri.csv.gz"); cf = X[X.形 == "c_cf"]; m = cf[cf.組 == "主"]
    pick = list(m[(m.K24_前 == "○") & (m.K24_main == "○")].id[:2]) + list(m[(m.K24_前 == "○") & (m.K24_main == "まだ")].id[:2]) + list(cf[(cf.K24_前 == "○") & (cf.K24_main == "×")].id[:1])
    fig, axs = plt.subplots(len(pick), 1, figsize=(12, 3.6 * len(pick)))
    for ax, i in zip(axs, pick):
        y = E.one(i, want_draw=True); q = y["_draw"]; b = q["b"]; n, brk, dec, w, line, sg = q["n"], q["brk"], q["dec"], q["w"], q["line"], q["sg"]
        a = max(0, brk - 14); a = max(a, n - 140); candles(ax, b["o"], b["h"], b["l"], b["c"], b["end"], a, n)
        xs = list(range(max(brk, a) - a, n - a)); ln = np.array([line(k + a) for k in xs]); ax.plot(xs, ln, color="#e67e22", lw=1.3); ax.fill_between(xs, ln - w, ln + w, color="#f5b041", alpha=.25)
        idx = lambda t: int(np.searchsorted(b["end"], ns(t), "left")) - a
        pts = [(brk - a, "抜けた足", "#000"), (dec - a, "確かめた足", "#6a1b9a")]
        if y["K24_start_t"]: pts.append((idx(y["K24_start_t"]), "戻りの始まり", "#1b5e20"))
        if y["K24_bar_t"]: pts.append((idx(y["K24_bar_t"]), "返した足", "#c0392b"))
        for z, (k, text, col) in enumerate(pts):
            if k < 0: continue
            up = z % 2 == 0; mark(ax, k, b["h"][k + a] if up else b["l"][k + a], text, 16 + 11 * (z // 2) if up else -16 - 11 * (z // 2), col)
        lo, hi = ax.get_ylim(); ax.set_ylim(lo - .25 * (hi - lo), hi + .3 * (hi - lo))
        ax.set_title(f"{i}  {y['向き']}  入る {jst(y['入る時刻_utc'])}  K24: 前 {E.old.at[i, 'K24_main']} → 今 {y['K24_main']}(帯 ±{y['帯の幅_pips']}pips)\n{y['K24_理由']}", fontsize=9, loc="left")
    save(fig, "FP_K24TRI_01.png", "三角の K24 を線と同じ決まりで付け直した。オレンジ=抜けた辺と帯。5 分足")

def d39():
    P2 = L("pp2", "step_fp2_cols.py"); B, A, d = P2.d39(); d2, k = P2.longer(d, B); X = rd("step_fp2_cols.csv.gz"); M = rd("step_dw7_main.csv.gz").set_index("id")
    e = X[(X.D39_端_今 == "端") & X.id.map(M.組_合わせ).eq("主")]
    pick = [e.id.iloc[0], e[e.id.map(M.向き) != M.at[e.id.iloc[0], "向き"]].id.iloc[0], e.id.iloc[-1]]
    o, h, l, c = d2.arr["H4"]; end = d2.end["H4"]; fig, axs = plt.subplots(3, 1, figsize=(12, 11))
    for ax, i in zip(axs, pick):
        r = X.set_index("id").loc[i]; Tn = ns(M.at[i, "入る時刻_utc"][:16]); n = int((end <= Tn).sum()); s0 = int(np.searchsorted(end, ns(r.D39_始点_t_今), "left")); s1 = int(np.searchsorted(end, ns(r.D39_始点_t_広げた), "left"))
        a = max(0, min(s0, s1) - 100); xs = np.arange(a, n); ax.fill_between(xs, l[a:n], h[a:n], color="#90a4ae", lw=0); ax.plot(xs, c[a:n], color="#263238", lw=.5)
        w_ = B.read.wave_big(d2 if False else d, "H4", Tn); e_ = int(np.searchsorted(end, ns(w_["end_t"]), "left")); ax.axvspan(max(a, e_ - 249), e_, color="#43a047", alpha=.10)
        for s, px, text, col in ((s0, float(r.D39_始点_今), "今の始点(250 本)", "#1b5e20"), (s1, float(r.D39_始点_広げた), "広げた始点(上限なし)", "#c0392b")):
            ax.plot([s], [px], "o", color=col, ms=8); mark(ax, s, px, f"{text}\n{str(end[s])[:10]}  {px:.3f}", 24, col)
        step = max(1, (n - a) // 8); ax.set_xticks(range(a, n, step)); ax.set_xticklabels([str(end[j])[:7] for j in range(a, n, step)], fontsize=8); lo, hi = ax.get_ylim(); ax.set_ylim(lo, hi + .25 * (hi - lo))
        ax.set_title(f"{i}  {M.at[i, '向き']}  入る {str(Tn)[:10]}  今の帯 {r.D39_帯_下_今}〜{r.D39_帯_上_今} / 広げた帯 {r.D39_帯_下_広げた}〜{r.D39_帯_上_広げた}  K31: {r.D39_K31_今} → {r.D39_K31_広げた}", fontsize=9, loc="left")
    save(fig, "FP_D39_01.png", "4 時間足の波の始点。緑の帯=今の探す範囲(流れの端から前へ 250 本)。灰=高値〜安値、黒=終値")

def d48():
    raise SystemExit("D48 の列(step_fp2)は使わない。今の理由は step_fp4_d48、絵は step_fp4_pics.py")
    FD = L("ppfd", "step_fd_cols.py"); J = FD.judge_new(); a_ = rd("step_fd_cols.csv.gz").set_index("id"); g = rd("step_fg_k40.csv.gz").set_index("id"); M = rd("step_dw7_main.csv.gz"); X = rd("step_fp2_cols.csv.gz").set_index("id")
    P = M[(M.組_合わせ == "主") & (M.形 == "e2")].set_index("id")
    u = [i for i in P.index if X.at[i, "D48_帯"]]
    pick = [next(i for i in u if X.at[i, "D48_帯"] == "帯が重ならない"), next(i for i in u if X.at[i, "D48_帯"] != "帯が重ならない" and g.at[i, "足の分足"] == "15分足"),
            next(i for i in u if X.at[i, "D48_帯"] != "帯が重ならない" and g.at[i, "足の分足"] == "5分足")]
    pick.append(next(i for i in P.index if a_.at[i, "K24_main"] == "○" and g.at[i, "K40_side"] == "○" and a_.at[i, "K24_bar_t"] == g.at[i, "足の時刻"]))
    b = J.b5; fig, axs = plt.subplots(4, 1, figsize=(12, 14))
    for ax, i in zip(axs, pick):
        T_s = P.at[i, "入る時刻_utc"][:16]; o = J.one(i, T_s); line, w = o["_line"], o["_w"]; n = int((b["end"] <= ns(T_s)).sum())
        j24 = int(np.searchsorted(b["end"], ns(a_.at[i, "K24_bar_t"]), "left")); j40 = int(np.searchsorted(b["end"], ns(g.at[i, "足の時刻"]), "left")); a = max(0, min(j24, j40) - 30); a = max(a, n - 130)
        candles(ax, b["o"], b["h"], b["l"], b["c"], b["end"], a, n); xs = list(range(0, n - a)); ln = np.array([line(k + a) for k in xs]); ax.plot(xs, ln, color="#e67e22", lw=1); ax.fill_between(xs, ln - w, ln + w, color="#f5b041", alpha=.22)
        lo40, hi40 = float(g.at[i, "帯_下"]), float(g.at[i, "帯_上"]); ax.add_patch(Rectangle((-1, lo40), n - a + 2, hi40 - lo40, fill=False, ec="#6a1b9a", lw=1.2, ls="--"))
        if j24 == j40: mark(ax, j24 - a, b["h"][j24], "K24 と K40 の足(同じ)", 22, "#c0392b")
        else:
            mark(ax, j24 - a, b["h"][j24], "K24 の足", 22, "#c0392b"); mark(ax, j40 - a, b["l"][j40], "K40 の足" + ("(15分足の終わり)" if g.at[i, "足の分足"] == "15分足" else ""), -22, "#6a1b9a")
        yl, yh = ax.get_ylim(); ax.set_ylim(yl - .25 * (yh - yl), yh + .25 * (yh - yl))
        why = re.sub(r"\d\d-\d\d \d\d:\d\d", lambda m: jst("2022-" + m[0].replace(" ", "T")), X.at[i, "D48_理由"]) if j24 != j40 else f"同じ足 {jst(a_.at[i, 'K24_bar_t'])}。K40 の帯は{g.at[i, '帯の名前']}"
        ax.set_title(f"{i}  {P.at[i, '向き']}  入る {jst(T_s)}\n" + why.replace("。", "\n", 1), fontsize=9, loc="left")
    save(fig, "FP_D48_01.png", "K24 の足と K40 の足。オレンジ=K24 の線と帯、紫の点線=K40 の帯。5 分足")

def d03():
    F = L("pp3", "step_fp3.py"); E = F.D03(); _A, d = F.load_d(); X = rd("step_fp3_d03.csv"); q = X[X.答えが変わる == "○"]
    fig, axs = plt.subplots(len(q), 1, figsize=(12, 3.5 * len(q)))
    for ax, r in zip(axs, q.to_dict("records")):
        i, tf = r["id"], r["K14_足"]; Tn = ns(E.M.at[i, "入る時刻_utc"][:16]); n = d.n_at(tf, Tn); o, h, l, c = d.arr[tf]; end = d.end[tf]; buy = E.M.at[i, "向き"] == "買い"
        idx = lambda t: int(np.searchsorted(end, ns(t), "left")); e = idx(r["端の足"]); jn = idx(r["戻りの足_前の足だけ"]); a = max(0, min(jn, e) - 25); a = max(a, n - 110); candles(ax, o, h, l, c, end, a, n)
        for px, text, col in ((float(r["値段_今"]), "今の決め(端の足の中も見る)", "#1b5e20"), (float(r["値段_前の足だけ"]), "端の足より前だけ", "#c0392b")):
            ax.axhline(px, color=col, lw=1, ls="--"); ax.text(n - a + 1.5, px, f"{text}\n{px:.3f}", fontsize=8, color=col, va="center")
        ext = h if buy else l; pull = l if buy else h
        mark(ax, e - a, ext[e], "端の足" if e != jn else "端の足", 18 if buy else -18, "#000"); mark(ax, jn - a, pull[jn], "前の足だけの" + ("押し安値" if buy else "戻り高値"), -18 if buy else 18, "#c0392b")
        if r["割った足_前の足だけ"]:
            j = idx(r["割った足_前の足だけ"]); mark(ax, j - a, c[j], "終値で割った最初の足", -34 if buy else 34, "#6a1b9a")
        ax.set_xlim(-1, (n - a) * 1.22); yl, yh = ax.get_ylim(); ax.set_ylim(yl - .25 * (yh - yl), yh + .25 * (yh - yl))
        ax.set_title(f"{i}  {E.M.at[i, '向き']}  {tf}  入る {jst(str(Tn))}  K14: 今 {r['K14_今']} → 端の足より前だけ {r['K14_前の足だけ']}", fontsize=9.5, loc="left")
    save(fig, "FP_D03_01.png", "戻りの山谷を、新しい山・谷を付けた足より前の足だけから取った時の K14")

globals()[sys.argv[1]]()
