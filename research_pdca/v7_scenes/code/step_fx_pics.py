"""実験・観測専用。手順FX の足りない絵 6 枚(1 枚 4 場面)。入る足の後は描かない。値段の決め(出る所・取る所)は描かない。python3 -B step_fx_pics.py k14|k31|k24|d70|k40|d70b(後の 2 枚は右の三角=入る足の始値まで)"""
import re, sys, importlib.util
from pathlib import Path
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]; OUT = H.parents[1] / "docs/research/v7_scenes/step_fx"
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
T = H / "tables"
rd = lambda f: pd.read_csv(T / f, comment="#", dtype=str, keep_default_na=False).drop_duplicates("id").set_index("id")
ns = lambda t: np.datetime64(t, "ns")
jst = lambda t: str(np.datetime64(t, "m") + np.timedelta64(9, "h"))[5:16].replace("T", " ")
M = rd("step_dw7_main.csv.gz")
POOL = M[(M.組_合わせ == "主") & (M.形 == "e2")]
spread = lambda ids, n: [ids[int(k)] for k in np.linspace(0, len(ids) - 1, n + 2)[1:-1]]

def candles(ax, arr, end, a, b):
    o, h, l, c = arr
    for k, j in enumerate(range(a, b)):
        col = "#d84a3a" if c[j] >= o[j] else "#2b6cb0"; ax.plot([k, k], [l[j], h[j]], color=col, lw=.8)
        ax.add_patch(Rectangle((k - .35, min(o[j], c[j])), .7, max(abs(c[j] - o[j]), 1e-4), color=col))
    step = max(1, (b - a) // 7); ax.set_xticks(range(0, b - a, step)); ax.set_xticklabels([jst(end[a + k]) for k in range(0, b - a, step)], fontsize=8); ax.set_xlim(-1, (b - a) * 1.14)
def mark(ax, k, y, text, dy, col):
    ax.annotate(text, (k, y), xytext=(0, dy), textcoords="offset points", ha="center", va="bottom" if dy > 0 else "top", fontsize=8.5, color=col, arrowprops=dict(arrowstyle="->", color=col, lw=.9))
def level(ax, n, y, text, col, ls="--"):
    ax.axhline(y, color=col, lw=1, ls=ls); ax.text(n + .6, y, text, fontsize=8, color=col, va="center")
def pad(ax):
    lo, hi = ax.get_ylim(); ax.set_ylim(lo - .22 * (hi - lo), hi + .22 * (hi - lo))
def save(fig, name, title):
    OUT.mkdir(parents=True, exist_ok=True); p = OUT / name; assert not p.exists() or "--again" in sys.argv, p
    fig.suptitle(f"実験・観測専用(入ってよいではない)  {title}\n右端が入る足。後の足は描いていない。時刻は日本時間", fontsize=11.5)
    fig.tight_layout(rect=(0, 0, 1, 1 - .75 / fig.get_size_inches()[1])); fig.savefig(p, dpi=82)
    if p.stat().st_size > 290_000: Image.open(p).convert("RGB").quantize(64).save(p, optimize=True)
    assert p.stat().st_size <= 300_000; print(p, p.stat().st_size)
def load_d():
    A = L("fxa", "step_cx2_trirows3.py").D.A; _m, _c, d = A.load(); return d

def k14():
    d = load_d(); X = rd("step_fa2_cols.csv.gz"); fs = rd("step_fs_cols.csv.gz"); FD = L("fxfd", "step_fd_cols.py"); J = FD.judge_new()
    P = X.loc[POOL.index]; nopat = fs.K38_main.reindex(P.index) == "×"
    pick = spread(list(P[(P.K14_main == "○") & (P.K14_足 == "M15")].index), 2) + spread(list(P[(P.K14_main == "×") & nopat].index), 2)
    fig, axs = plt.subplots(4, 1, figsize=(12, 14))
    for ax, i in zip(axs, pick):
        r = X.loc[i]; tf = r.K14_足; Tn = ns(M.at[i, "入る時刻_utc"][:16]); n = d.n_at(tf, Tn); end = d.end[tf]; buy = M.at[i, "向き"] == "買い"
        j = int(np.searchsorted(end, ns(r.K14_main_山谷の足), "left")); a = max(0, min(j - 20, n - 60)); a = max(a, n - 130); candles(ax, d.arr[tf], end, a, n); v = float(r.K14_main_値段)
        level(ax, n - a, v, f"{'押し安値' if buy else '戻り高値'} {v:.3f}", "#1b5e20")
        if j >= a: mark(ax, j - a, d.arr[tf][2 if buy else 1][j], "この山谷", -18 if buy else 18, "#1b5e20")
        first = X.at[i, "K14_main_割った足"]
        if r.K14_割った足:
            q = int(np.searchsorted(end, ns(r.K14_割った足), "left")); q1 = int(np.searchsorted(end, ns(first), "left"))
            mark(ax, q1 - a, d.arr[tf][3][q1], "最初に割った足" + ("=一番大きく割った足" if q1 == q else ""), -34 if buy else 34, "#6a1b9a")
            if q1 != q: mark(ax, q - a, d.arr[tf][3][q], "一番大きく割った足", -56 if buy else 56, "#c0392b")
        o = J.one(i, M.at[i, "入る時刻_utc"][:16]); lv = float(o["_line"](o["_n"] - 1)); name = "線" if fs.at[i, "K38_main"] == "×" else "型の線"; level(ax, n - a, lv, f"{name} {lv:.3f}", "#e67e22", ":")
        pad(ax); w = f"  最初に割った足 {jst(X.at[i, 'K14_main_割った足'])} / 一番大きく割った足 {jst(r.K14_割った足)}(幅 {r.K14_抜けた幅pips}pips)" if r.K14_割った足 else ""
        ax.set_title(f"{i}  {M.at[i, '向き']}  {tf}  入る {jst(str(Tn))}  K14 {r.K14_main}{w}  型(K38) {fs.at[i, 'K38_main']}", fontsize=9.5, loc="left")
    save(fig, "FX_01_v2.png", "K14: 押し安値・戻り高値を終値で割っていないか。緑=その値段、橙の点線=場面の線")

def k31():
    d = load_d(); X = rd("step_fa2_cols.csv.gz"); F = rd("step_fa_cols.csv.gz"); P = X.loc[POOL.index]; o_, h, l, c = d.arr["H4"]; end = d.end["H4"]
    BD = L("fxbd", "step_bd_table.py"); yes = spread(list(P[P.K31_main == "○"].index), 6); no = spread(list(P[P.K31_main == "×"].index), 6)
    G = rd("step_gb_k31.csv.gz")                       # BD の波の直し(手順 GB)。X3111 の帯が変わったので 04 だけ描き直す(場面は同じ)
    for name, pick in (("FX_04_v2.png", no[2:]),):
        fig, axs = plt.subplots(4, 1, figsize=(12, 14))
        for ax, i in zip(axs, pick):
            Tn = ns(M.at[i, "入る時刻_utc"][:16]); n = int((end <= Tn).sum()); g = G.loc[i]; s = int(np.searchsorted(end, ns(g.K31_始点_t[:16]), "left")); e = int(np.searchsorted(end, ns(g.K31_端_t[:16]), "left")); w = dict(start_px=float(g.K31_始点), end_px=float(g.K31_端の値段))
            a = max(0, s - 8); candles(ax, d.arr["H4"], end, a, n); lo, hi = float(g.K31_帯下), float(g.K31_帯上); px = float(M.at[i, "入る値段"])
            ax.axhspan(lo, hi, color="#ffd54f", alpha=.35); ax.text((n - a) * 1.01, hi, f"帯 {lo:.3f}〜{hi:.3f}", fontsize=8, va="bottom"); level(ax, n - a, px, f"入る値段 {px:.3f}", "#000")
            mark(ax, s - a, w["start_px"], "波の始点", -18 if M.at[i, "向き"] == "買い" else 18, "#1b5e20"); mark(ax, min(e, n - 1) - a, w["end_px"], "波の端", 18 if M.at[i, "向き"] == "買い" else -18, "#c0392b")
            pad(ax); ax.set_title(f"{i}  {M.at[i, '向き']}  入る {jst(str(Tn))}  K31 {g.K31_main}: {g.K31_main_理由}" + ("  (波の始点を取り直した)" if g.K31_取り直した == "○" else ""), fontsize=9.5, loc="left")
        save(fig, name, "K31: 4 時間足の波の戻りの帯(黄=50〜61.8%)。緑=始点、赤=端")

def k24():
    FD = L("fxfd", "step_fd_cols.py"); J = FD.judge_new(); X = rd("step_fd_cols.csv.gz"); b = J.b5; P = X.loc[POOL.index]
    q = P[(P.K24_main == "○") & (P.K24_dec_t != "")]; away = pd.to_numeric(q.K24_away_pips).sort_values(); pick = list(away.index[:2]) + spread(list(away.index[len(away) // 4:]), 2)
    fig, axs = plt.subplots(4, 1, figsize=(12, 14))
    for ax, i in zip(axs, pick):
        r = X.loc[i]; T_s = M.at[i, "入る時刻_utc"][:16]; o = J.one(i, T_s); line, w = o["_line"], o["_w"]; n = int((b["end"] <= ns(T_s)).sum()); idx = lambda t: int(np.searchsorted(b["end"], ns(t), "left"))
        dec, st, bar = idx(r.K24_dec_t), idx(r.K24_start_t), idx(r.K24_bar_t); a = max(0, dec - 20); a = max(a, n - 140); candles(ax, tuple(b[k] for k in "ohlc"), b["end"], a, n)
        xs = list(range(0, n - a)); ln = np.array([line(k + a) for k in xs]); ax.plot(xs, ln, color="#e67e22", lw=1.1); ax.fill_between(xs, ln - w, ln + w, color="#f5b041", alpha=.25)
        buy = M.at[i, "向き"] == "買い"
        for z, (j, text, col) in enumerate(((dec, "確かめた足", "#6a1b9a"), (st, "戻りの始まり", "#1b5e20"), (bar, "返した足", "#c0392b"))):
            if j < a: continue
            up = z % 2 == 0; mark(ax, j - a, b["h"][j] if up else b["l"][j], text, 16 + 9 * z if up else -20, col)
        pad(ax); ax.set_title(f"{i}  {M.at[i, '向き']}  入る {jst(T_s)}  K24 {r.K24_main}  離れた幅 {r.K24_away_pips}pips(帯 ±{100 * w:.1f})\n{r.K24_理由}", fontsize=9, loc="left")
    save(fig, "FX_05.png", "K24 ○: 線から一度離れて帯へ戻り、返した(左 2 つは離れた幅が一番小さい)。橙=線と帯。5 分足")

def d70():
    d = load_d(); X = rd("step_fs_cols.csv.gz"); P = X.loc[POOL.index]; P = P[P.首の線の場面 == "○"]
    up = list(P[(P.K38_main == "○") & (P.K38_根拠 == "場面の型")].index); no = list(P[P.K38_main == "×"].index)
    print("首の主: ×→○", len(up), "×", len(no)); pick = spread(up, 2) + spread(no, 2)
    fig, axs = plt.subplots(len(pick), 1, figsize=(12, 3.5 * len(pick)))
    for ax, i in zip(axs, pick):
        why = X.at[i, "K38_理由"]; tf = re.search(r"\((\w+?)足\)", why)[1]; neck = float(re.search(r"首([\d.]+)", why)[1]); Tn = ns(M.at[i, "入る時刻_utc"][:16]); n = d.n_at(tf, Tn); end = d.end[tf]; h, l = d.arr[tf][1], d.arr[tf][2]
        pts = []
        for md, hm, px in re.findall(r"(\d\d-\d\d) (\d\d:\d\d) (\d+\.\d{3})", why):
            px = float(px); hit = [j for j in range(max(0, n - 600), n) for off in (0, 9) if str(end[j] + np.timedelta64(off, "h"))[5:16] == f"{md}T{hm}" and min(abs(h[j] - px), abs(l[j] - px)) < 6e-4]
            if not hit: hit = [j for j in range(max(0, n - 600), n) if min(abs(h[j] - px), abs(l[j] - px)) < 6e-4][-1:]
            if hit: pts.append((hit[-1], px))
        a = max(0, min([j for j, _ in pts] + [n - 40]) - 20); candles(ax, d.arr[tf], end, a, n); level(ax, n - a, neck, f"首 {neck:.3f}", "#6a1b9a")
        for k, (j, px) in enumerate(pts): top = abs(h[j] - px) <= abs(l[j] - px); mark(ax, j - a, px, f"点{k + 1}", 16 if top else -16, "#000")
        pad(ax); typ = re.search(r"場面の型=(\S+?)\(", why)[1]
        ax.set_title(f"{i}  {M.at[i, '向き']}  {tf}  入る {jst(str(Tn))}  場面の型={typ}  K33 {X.at[i, 'K33_main']} K34 {X.at[i, 'K34_main']} K38 {X.at[i, 'K38_main']} K39 {X.at[i, 'K39_main']}\n" + why.split("。", 1)[1][:90], fontsize=9, loc="left")
    save(fig, "FX_06.png", "首の線の場面: その首を作った型。紫=首、点=型の山(谷)。上 2 つは × → ○、下 2 つは ×")

def k40():
    d = load_d(); G = rd("step_fg_k40.csv.gz"); P = G.loc[POOL.index]; q = P[P.K40_side == "○"]; dist = q.先からの距離_pips.astype(float).sort_values(kind="stable")
    pick = spread(list(dist[dist == dist.iloc[0]].index), 2) + list(dist.index[-2:])
    fig, axs = plt.subplots(4, 1, figsize=(12, 14))
    for ax, i in zip(axs, pick):
        r = q.loc[i]; Tn = ns(M.at[i, "入る時刻_utc"][:16]); tf = {"5分足": "M5", "15分足": "M15"}[r.足の分足]; n = d.n_at(tf, Tn); end = d.end[tf]
        j = int(np.searchsorted(end, ns(r.足の時刻), "left")); a = max(0, min(j - 30, n - 60)); candles(ax, d.arr[tf], end, a, n); buy = M.at[i, "向き"] == "買い"
        lo, hi = float(r.帯_下), float(r.帯_上); ax.axhspan(lo, hi, color="#ffd54f", alpha=.4); ax.text(0, hi, f"帯 {lo:.3f}〜{hi:.3f}", fontsize=8, va="bottom")
        px = float(M.at[i, "入る値段"]); ax.plot([n - a], [px], "k>", ms=7); ax.text((n - a) * 1.01, px, f"入る値段 {px:.3f}", fontsize=8, va="top")
        tip = d.arr[tf][2 if buy else 1][j]; mark(ax, j - a, tip, "反転の足", -22 if buy else 22, "#c0392b"); pad(ax)
        ax.set_title(f"{M.at[i, '向き']}  {r.足の分足}  入る {jst(str(Tn))}  {r.帯の名前}  {r.足の種類}\n反転の足の先から帯まで {float(r.先からの距離_pips):.1f}pips(4 時間足の普段の値幅の {float(r.先からの距離_ATR4h):.2f} 本分)", fontsize=10, loc="left")
    save(fig, "FX_07.png", "帯の中の反転の足 ○: 上 2 つは先が帯に近い、下 2 つは遠い。黄=帯。右の三角=入る足の始値")

def d70b():
    d = load_d(); X = rd("step_fs_cols.csv.gz"); P = X.loc[POOL.index]; P = P[P.首の線の場面 == "○"]
    used = {"X1645", "X4713", "X1312", "X4585"}        # FX_06 に出した場面
    up = [i for i in P[(P.K38_main == "○") & (P.K38_根拠 == "場面の型")].index if i not in used]; no = [i for i in P[P.K38_main == "×"].index if i not in used]
    u, v = spread(up, 2), spread(no, 2); pick = [u[0], v[0], u[1], v[1]]
    fig, axs = plt.subplots(4, 1, figsize=(12, 14))
    for ax, i in zip(axs, pick):
        why = X.at[i, "K38_理由"]; tf = re.search(r"\((\w+?)足\)", why)[1]; neck = float(re.search(r"首([\d.]+)", why)[1]); Tn = ns(M.at[i, "入る時刻_utc"][:16]); n = d.n_at(tf, Tn); end = d.end[tf]; h, l = d.arr[tf][1], d.arr[tf][2]
        pts = []
        for md, hm, px in re.findall(r"(\d\d-\d\d) (\d\d:\d\d) (\d+\.\d{3})", why):
            px = float(px); hit = [j for j in range(max(0, n - 600), n) for off in (0, 9) if str(end[j] + np.timedelta64(off, "h"))[5:16] == f"{md}T{hm}" and min(abs(h[j] - px), abs(l[j] - px)) < 6e-4]
            if not hit: hit = [j for j in range(max(0, n - 600), n) if min(abs(h[j] - px), abs(l[j] - px)) < 6e-4][-1:]
            if hit: pts.append((hit[-1], px))
        a = max(0, min([j for j, _ in pts] + [n - 40]) - 20); candles(ax, d.arr[tf], end, a, n); level(ax, n - a, neck, f"首 {neck:.3f}", "#6a1b9a")
        for k, (j, px) in enumerate(pts): top = abs(h[j] - px) <= abs(l[j] - px); mark(ax, j - a, px, f"点{k + 1}", 16 if top else -16, "#000")
        entry = float(M.at[i, "入る値段"]); ax.plot([n - a], [entry], "k>", ms=7); pad(ax); typ = re.search(r"場面の型=(\S+?)\(", why)[1]
        ax.set_title(f"{M.at[i, '向き']}  { {"M5": "5分足", "M15": "15分足", "H1": "1時間足", "H4": "4時間足"}.get(tf, tf)}  入る {jst(str(Tn))}  首を作った型={typ}\n下の足の反転の型 {X.at[i, 'K33_main']}  高さがそろう {X.at[i, 'K34_main']}  どの型か認識 {X.at[i, 'K38_main']}  形として認識 {X.at[i, 'K39_main']}", fontsize=10, loc="left")
    save(fig, "FX_08.png", "首の線の場面: その首を作った型で答える。紫=首、点=型の山(谷)。右の三角=入る足の始値")

globals()[sys.argv[1]]()
