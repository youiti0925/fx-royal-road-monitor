"""実験。観測専用 / READY通知不可 / 売買未使用。手順LA の絵(記録の列の確かめ用と、幅の見比べ)。勝ち負けは読まない。入る時刻より後の足は描かない。
python3 -B code/step_la_pics.py la | haba"""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sp = importlib.util.spec_from_file_location("la_main", HERE / "code/step_la_k31a.py"); L = importlib.util.module_from_spec(sp); sp.loader.exec_module(L)
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import numpy as np
import pandas as pd
matplotlib.rcParams["font.family"] = "WenQuanYi Zen Hei"
TAB, PICS = L.TAB, L.PICS
LA_IDS = sys.argv[2].split(",") if len(sys.argv) > 2 else None


def ban():
    import re
    t = (HERE / "FINAL20B.md").read_text(encoding="utf-8") + next(l for l in (HERE / "FINAL32.md").read_text(encoding="utf-8").splitlines() if "最後の 20(" in l)
    return set(re.findall(r"\b(?:R\d{4}|X\d{4}|BL\d{4})\b", t))


def jst(t):
    return (pd.Timestamp(t) + pd.Timedelta("9h")).strftime("%Y-%m-%d %H:%M")


def candles(ax, o, h, l, c):
    for i in range(len(o)):
        col = "#2a9d4a" if c[i] >= o[i] else "#d33"      # 王道の絵の色: 緑=上げ・赤=下げ
        ax.plot([i, i], [l[i], h[i]], color=col, lw=.8, zorder=2)
        ax.add_patch(Rectangle((i - .35, min(o[i], c[i])), .7, max(abs(c[i] - o[i]), .004), color=col, zorder=3))


def bars(d, tf, T, start_t, lead=10):
    """T までに閉じた足 + 作りかけ(5分足から T まで)。左端は start_t の少し前。"""
    end = d.end[tf]; n = int((end <= T).sum()); o, h, l, c = (v[:n] for v in d.arr[tf])
    e5 = d.end["M5"]; a = int((e5 <= end[n - 1]).sum()); z = int((e5 <= T).sum())
    if z > a:
        O, H, Lo, C = (v[a:z] for v in d.arr["M5"])
        o, h, l, c = np.append(o, O[0]), np.append(h, H.max()), np.append(l, Lo.min()), np.append(c, C[-1])
    i0 = max(0, int((end < start_t).sum()) - lead); i0 = min(i0, len(o) - 60)
    return i0, o[i0:], h[i0:], l[i0:], c[i0:]


def la():
    GB, BH, I, d, M = L.env(); M = M.set_index("id", drop=False)
    T_ = pd.read_csv(L.OUT, comment="#", dtype=str, keep_default_na=False).set_index("id")
    X = T_.join(M[["組_合わせ", "形", "向き"]]); X = X[(X.組_合わせ == "主") & (X.形 == "e2") & ~X.index.isin(ban())]
    if LA_IDS: ids = LA_IDS
    else:
        def pick(q):
            for i in q.sample(frac=1, random_state=11).index:
                w = L.waves(GB, BH, I, d, M.loc[i].to_dict())[2]
                if w["dir"] and w.get("ok") and 100 <= 100 * abs(w["end_px"] - w["start_px"]) <= 1500: return i
        diff = X[X.全部の波と同じ == "×"]
        ids = [pick(diff[(diff.答え50 == "○") & (diff.向き == "買い")]), pick(diff[(diff.答え50 == "○") & (diff.向き == "売り")]),
               pick(diff[(diff.答え50 == "×") & (diff.答え38 == "○") & (diff.向き == "買い")]), pick(X[(X.答え50 == "対象外") & (X.向き == "売り") & X.理由.str.contains("決め72")])]
    print(ids)
    fig, axs = plt.subplots(2, 2, figsize=(18, 13))
    for ax, i in zip(axs.flat, ids):
        r = M.loc[i].to_dict(); o_ = T_.loc[i]; T, sg, w, view, x, a = L.waves(GB, BH, I, d, r); px = float(r["入る値段"])
        st = np.datetime64(w["start_t"], "ns")
        i0, o, h, l, c = bars(d, "H4", T, st); n = len(o); end = d.end["H4"]
        candles(ax, o, h, l, c)
        xi = lambda t: min(int((end < np.datetime64(t, "ns")).sum()) - i0, n - 1)
        F = w["end_px"]; xe = xi(w["end_t"])

        def band(s, k1, k2, x0, color, alpha, label):
            lo, hi = sorted([F - w["dir"] * k1 * w["dir"] * (F - s), F - w["dir"] * k2 * w["dir"] * (F - s)])
            ax.add_patch(Rectangle((x0, lo), n + 3 - x0, hi - lo, color=color, alpha=alpha, lw=0, zorder=1, label=label))
        band(w["start_px"], .5, .618, xe, "#f90", .35, "全部の波の帯(50〜61.8%)")
        ax.plot([xi(w["start_t"]), xe], [w["start_px"], F], color="#f90", lw=1.6, ls="--", zorder=4)
        ax.plot([xi(w["start_t"])], [w["start_px"]], "o", color="#f90", ms=10, zorder=5)
        if o_.先 != "":
            s = float(o_.一区切りの始まり)
            band(s, .382, .5, xe, "#36c", .15, "一区切りの帯(38.2〜50%の足し分)")
            band(s, .5, .618, xe, "#36c", .45, "一区切りの帯(50〜61.8%)")
            ax.plot([xi(o_.始まりの時刻), xe], [s, F], color="#136", lw=2, zorder=4); ax.plot([xi(o_.始まりの時刻)], [s], "o", color="#136", ms=10, zorder=5)
        ax.axhline(px, color="black", lw=1, ls=":", zorder=4); ax.plot([n - 1], [px], "*", color="black", ms=18, zorder=6)
        ax.text(n + 3.5, px, f"入る値段\n{px:.3f}", fontsize=11, va="center")
        ax.set_xlim(-1, n + 14)
        ans = "対象外(数えない)" if o_.答え50 == "対象外" else f"50〜61.8%:{o_.答え50}   38.2〜61.8%:{o_.答え38}"
        ax.set_title(f"{i}  {r['向き']}  入る時 {jst(T)}(日本時間)\n一区切りの帯に 入る値段があるか → {ans}", fontsize=14)
        if o_.先 == "": ax.text(.02, .03, o_.理由.replace("(決め72)", ""), transform=ax.transAxes, fontsize=13, bbox=dict(fc="white", ec="#999"))
        k = [xi(w["start_t"]), n - 1]; ticks = np.linspace(0, n - 1, 5).astype(int)
        ax.set_xticks(ticks); ax.set_xticklabels([jst(end[min(i0 + t, len(end) - 1)])[5:10] for t in ticks])
    fig.suptitle("記録の列:戻りの帯を「全部の波」(オレンジ)と「最後の一区切り」(青)で引いた所。4時間足。入る時より後は描いていない。", fontsize=16)
    H, Lb = axs.flat[0].get_legend_handles_labels(); fig.legend(H, Lb, loc="lower center", ncol=3, fontsize=14)
    fig.tight_layout(rect=(0, .04, 1, 1)); PICS.mkdir(parents=True, exist_ok=True); out = PICS / "LA_01_v2.png"
    if out.exists(): raise SystemExit("もうある(上書きしない)")
    fig.savefig(out, dpi=90); print(out)


def haba(i="X2429"):
    assert i not in ban()
    sp2 = importlib.util.spec_from_file_location("st2", HERE / "code/step_ck_stage2.py"); C = importlib.util.module_from_spec(sp2); sp2.loader.exec_module(C)
    use = ["id", "向き", "入る値段", "K31", "K33", "K36", "K30", "軸_ATRpips", "軸_戻り距離pips", "軸_型の値段", "軸_型_距離pips", "軸_型の近さ", "軸_役割の線距離pips", "K31_帯下", "K31_帯上"]
    T3 = pd.read_csv(TAB / "step_ck_items3.csv.gz", comment="#", dtype=str, keep_default_na=False, usecols=use)
    main = pd.read_csv(TAB / "step_dw7_main.csv.gz", comment="#", dtype=str, keep_default_na=False, usecols=["id", "組_合わせ", "入る時刻_utc"])
    A = T3.merge(main, on="id"); A = A[A.組_合わせ == "主"]; assert len(A) == 1693

    def ax_w(r, k):
        q = dict(r); atr = float(r["軸_ATRpips"]); q["軸_ATRpips"] = str(atr * k); dist = r["軸_型_距離pips"]
        if dist not in ("", "対象外"): q["軸_型の近さ"] = "○" if float(dist) <= atr * k + 1e-9 else "×"
        return C.axes3(q)
    rows = A.to_dict("records")
    assert all(ax_w(r, 1) == C.axes3(r) for r in rows)
    W_ = (.5, 1, 2); cnt = [sum(ax_w(r, k).count("○") >= 2 for r in rows) for k in W_]
    assert cnt[1] == (A.K30 == "○").sum(); print("2つ以上", cnt)
    r = A.set_index("id", drop=False).loc[i].to_dict()
    gs = importlib.util.spec_from_file_location("la_gbname", HERE / "code/step_ck_gbname.py"); GN = importlib.util.module_from_spec(gs); gs.loader.exec_module(GN)   # 役割の帯は今の版
    role = pd.read_csv(TAB / f"{GN.GB}.csv.gz", comment="#", dtype=str, keep_default_na=False, usecols=["id", "K36_帯の下", "K36_帯の上"]).set_index("id").loc[i]
    GB, BH, I, d, M = L.env()
    T = np.datetime64(r["入る時刻_utc"][:16], "ns"); px = float(r["入る値段"]); atr = float(r["軸_ATRpips"])
    n = int((d.end["M15"] <= T).sum()); o, h, l, c = (v[n - 110:n] for v in d.arr["M15"]); N = len(o)
    fl = [float(r["K31_帯下"]), float(r["K31_帯上"])]; rl = [float(role.K36_帯の下), float(role.K36_帯の上)]; tp = float(r["軸_型の値段"])
    fig, axs = plt.subplots(1, 3, figsize=(21, 11.5), sharey=True)
    lo = min(l.min(), px - .02 * atr, rl[0], fl[0]) - .08; hi = max(h.max(), px + .02 * atr, rl[1], fl[1]) + .08
    for ax, k, total in zip(axs, W_, cnt):
        on = [v == "○" for v in ax_w(r, k)]
        w = k * atr / 100
        ax.axhspan(px - w, px + w, color="#888", alpha=.12, lw=0, zorder=0)
        for y in (px - w, px + w): ax.axhline(y, color="black", lw=1.2, ls=(0, (6, 4)), zorder=5)
        candles(ax, o, h, l, c)
        ax.axhline(px, color="black", lw=2.5, zorder=4); ax.plot([N - 1], [px], "*", color="black", ms=24, zorder=6)
        for nm, col, ys, flag, xa in (("戻りの帯", "#f80", fl, on[0], 2), ("型の線", "#a0c", [tp], on[1], 40), ("役割が変わった線", "#15c", rl, on[2], 70)):
            al = 1 if flag else .25; lw = 4 if flag else 1.5
            if len(ys) == 2:                                          # 帯は線 2 本だけ(塗らない)
                for y in ys:
                    if lo <= y <= hi: ax.axhline(y, color=col, lw=lw, alpha=al, ls="-" if flag else "--", zorder=4)
                ty = min(max(ys[1] if nm != "戻りの帯" else ys[0], lo), hi)
            else:
                ax.axhline(ys[0], color=col, lw=lw, alpha=al, ls="-" if flag else "--", zorder=4); ty = ys[0]
            note = "" if flag else "(幅の外)"
            if nm == "戻りの帯" and ys[0] <= px <= ys[1]: note = "(上と下の 2 本の間。入る値段はこの中)"
            ax.text(xa, ty, nm + note, color=col, alpha=1 if flag else .6, fontsize=17, va="bottom", zorder=7, bbox=dict(fc="white", ec="none", alpha=.75, pad=1))
        num = sum(on)
        ax.set_title(f"幅 {k:g} 本分(上下に {k * atr / 100:.2f} 円ずつ)" + ("  ← 今" if k == 1 else "") + f"\nこの場面の理由は {num} 個 → 2 つ以上は{'そろう' if num >= 2 else 'そろわない'}", fontsize=20)
        ax.set_xlim(-2, N + 4); ax.set_ylim(lo, hi); ax.set_xticks([]); ax.tick_params(labelsize=15)
        ax.set_xlabel(f"全 {len(rows):,} か所のうち、理由が 2 つ以上\nになる所:{total} か所", fontsize=21, labelpad=12)
    fig.suptitle(f"理由の線が「同じ値段の所にある」と数える幅を 3 つ並べた(例 {i}・{r['向き']}・{jst(T)} 日本時間)\n黒い線と星=入る値段。灰色=数える幅。濃い線=幅の中に入った理由。薄い点線=幅の外。", fontsize=21)
    fig.text(.5, .012, "「1 本分」=1 時間のローソク足 1 本の普段の大きさ。絵のローソク足は 15 分足で、入る時より後は描いていない。", ha="center", fontsize=17)
    fig.tight_layout(rect=(0, .04, 1, 1)); PICS.mkdir(parents=True, exist_ok=True); out = PICS / "HABA_01_v2.png"
    if out.exists(): raise SystemExit("もうある(上書きしない)")
    fig.savefig(out, dpi=80); print(out)


if __name__ == "__main__":
    if sys.argv[1:2] == ["la"]: la()
    elif sys.argv[1:] == ["haba"]: haba()
    else: print(__doc__)
