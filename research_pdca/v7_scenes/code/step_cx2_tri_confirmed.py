"""実験。観測専用 / READY通知不可 / 売買未使用。三角 446 個に「抜けを確かめてから入る形」(M515 と K28)を、今の形の横に並べて記録する。今の形は変えない。
確かめ = 5分足の終値が線から 5分足ATR×0.3 以上外へ出て、次の5分足の終値も同じ向き(次の足も線の外)。入る = その次の1分足の始値。戻ったら次に確かになるまで待つ。2本の線が交わるまでに無ければ入らない。
損切りは step_bl_table.trade、利確は step_db_tri.order(一番近い壁と 2 倍の確かめ)。勝ち負けは計算しない。
python -B code/step_cx2_tri_confirmed.py build / cut / pics"""
import gzip
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


sys.path.insert(0, str(HERE.parents[1] / "scripts"))
import picture_gate as PG                                        # 見出しと入る所の文字は必ずここから
DB = _load("cfdb", "step_db_tri.py")
L, CY, np, pd, rd, NS, at, ts = DB.L, DB.CY, DB.np, DB.pd, DB.rd, DB.NS, DB.at, DB.ts
read, A = CY.read, CY.A
TAB = HERE / "tables/step_cx2_tri_confirmed.csv.gz"
OUT = HERE.parents[1] / "docs/research/v7_scenes/step_cx2"
SIDE = {"上": 1, "下": -1}


def apex_index(U, Dn):
    left = max(U[0], Dn[0]); gap = Dn[3] - U[3]
    return left + float(at(U, left) - at(Dn, left)) / gap if gap > 0 else np.inf


def find(d, y, U, Dn):
    """-> (状態, 向き, 0.3ATR に届いた足, 次の足)。番号は 5分足。"""
    e5 = d.end["M5"]; C = d.arr["M5"][3]; a5 = d.X["atr"]["M5"]; apex = apex_index(U, Dn)
    ti = lambda i: d.n_at(y.tf, read.prev5(d, i))                 # 5分足 i の時の、三角の足の番号(K28 と同じ写し方)
    for i in range(int(np.searchsorted(e5, NS(y.found_t), "right")), len(C) - 1):
        if ti(i + 1) > apex: return "交わるまで確かにならない", 0, None, None
        for sg, ln in ((1, U), (-1, Dn)):
            d0 = sg * (C[i] - float(at(ln, ti(i))))
            if d0 > 0 and d0 >= read.BREAK_ATR * a5[i] - read.EPS and sg * (C[i + 1] - C[i]) > read.EPS and sg * (C[i + 1] - float(at(ln, ti(i + 1)))) > 0:
                return "確かになった", sg, i, i + 1
    return "まだ(データの終わり)", 0, None, None


def confirmed(d, m, y):
    U, Dn = DB.line(d, y, "upper"), DB.line(d, y, "lower")
    st, sg, i, j = find(d, y, U, Dn)
    o = dict(確かめ=st, 確かめ_向き="", 届いた足_終わり="", 次の足_終わり="", 確かめ_入る時刻="", 確かめ_入る値段="", 確かめ_損切り="", 確かめ_利確="", 確かめ_利確の壁="", 確かめ_損切りpips="", 確かめ_利確pips="", 確かめ_倍率="", 確かめ_2倍以上="")
    if st != "確かになった": return o, (U, Dn, None)
    ln = U if sg > 0 else Dn
    o.update(確かめ_向き="上" if sg > 0 else "下", 届いた足_終わり=ts(d.end["M5"][i]), 次の足_終わり=ts(d.end["M5"][j]))
    ke = int(np.searchsorted(m["t"], d.end["M5"][j], "left"))
    if ke >= len(m["t"]):
        o["確かめ"] = "まだ(データの終わり)"; return o, (U, Dn, None)
    Te = m["t"][ke]; E = round(float(m["ao" if sg > 0 else "bo"][ke]), 3)
    return price(d, o, y, Te, sg, E, ln), (U, Dn, (sg, i, j, Te))


def price(d, o, y, Te, sg, E, ln):
    lp = float(at(ln, d.n_at(y.tf, read.prev5(d, d.n_at("M5", Te) - 1))))
    q = L.trade(d, Te, sg, E, lp, ln, y.tf); w = DB.order(d, Te, sg, E, q["stop_px"])
    o.update(確かめ_入る時刻=ts(Te), 確かめ_入る値段=E, 確かめ_損切り=q["stop_px"], 確かめ_利確=w["target"], 確かめ_利確の壁=w["target_kind"], 確かめ_損切りpips=w["stop_pips"],
             確かめ_利確pips=w["target_pips"], 確かめ_倍率=w["rr"], 確かめ_2倍以上=w["K56"])
    return o


def data():
    m1, c, d = A.load(); assert str(m1.t.max()) < "2024-02-01"
    return m1, d, L.arrays(m1)


def build():
    m1, d, m = data(); Y = rd("step_bl_tri.csv.gz"); B = rd("step_db_tri_both.csv.gz").set_index("id")
    cy = rd("step_cy_trades.csv.gz"); now = set(cy.id[cy.形 == "c"]); rows = []; diff = []
    for _j, y in Y.iterrows():
        b = B.loc[y.id]
        r = dict(id=y.id, tf=y.tf, name=y["name"], found_t=y.found_t, pre_broken=y.pre_broken, 同じ抜けの2行目以後="○" if y.c_break_key_first not in ("", y.id) else "×", 数える表の106="○" if y.id in now else "×")
        p = {"上": "up", "下": "down"}.get(y.c_side, "") if y.c_status == "抜けた" else ""
        g = lambda k: b[f"{p}_{k}"] if p else ""
        r.update(今_向き=y.c_side if p else "", 今_入る時刻=g("entry_t"), 今_入る値段=g("entry_px"), 今_損切り=g("stop"), 今_利確=g("target"), 今_倍率=g("rr"), 今_2倍以上=g("K56"))
        o, (U, Dn, hit) = confirmed(d, m, y); r.update(o)
        if hit:                                                    # K28 の読み(read.state_of)と突き合わせる
            sg, i, j, _t = hit; nf = int(np.searchsorted(d.end[y.tf], NS(y.found_t), "right"))
            s = read.state_of(d, d.end["M5"][j], y.tf, U if sg > 0 else Dn, sg, nf)
            if s["state"] not in ("はっきり抜けた", "抜けた後に線へ戻った", "戻って返した") or s["dec_t"] != str(d.end["M5"][i])[:16]: diff.append((y.id, s["state"], s["dec_t"]))
        both = p and r["確かめ_入る時刻"]
        r["向きが今と"] = ("同じ" if r["確かめ_向き"] == r["今_向き"] else "反対") if both else ""
        r["遅れ_分"] = int((NS(r["確かめ_入る時刻"]) - NS(r["今_入る時刻"])) / np.timedelta64(1, "m")) if both else ""
        r["遅れ_pips"] = round(100 * SIDE[r["今_向き"]] * (float(r["確かめ_入る値段"]) - float(r["今_入る値段"])), 1) if both and r["向きが今と"] == "同じ" else ""
        rows.append(r)
    R = pd.DataFrame(rows)
    TAB.write_bytes(gzip.compress(("# 実験。観測専用 / READY通知不可 / 売買未使用。三角の今の形(今_)と確かめてから入る形(確かめ_)。遅れ_pips はプラスが不利な値段。勝ち負けは計算していない。作り方 code/step_cx2_tri_confirmed.py。\n" + R.to_csv(index=False)).encode(), mtime=0))
    print("read.state_of と違う", len(diff), diff[:8])
    for name, Z in (("全部446", R), ("数える表の106", R[R.数える表の106 == "○"])):
        both = Z[Z.向きが今と != ""]; same = Z[Z.向きが今と == "同じ"]
        mi = pd.to_numeric(same.遅れ_分); pp = pd.to_numeric(same.遅れ_pips)
        print(name, len(Z), Z.確かめ.value_counts().to_dict(), "今の形あり", int((Z.今_入る時刻 != "").sum()), "両方", len(both), both.向きが今と.value_counts().to_dict())
        print("  確かめ 上下", Z.確かめ_向き.value_counts().to_dict(), "2倍", Z.確かめ_2倍以上.value_counts().to_dict(), "今の2倍", Z.今_2倍以上.value_counts().to_dict())
        print("  同じ向き: 分 中央値", mi.median(), "最小", mi.min(), "最大", mi.max(), "pips 中央値", pp.median(), "最小", pp.min(), "最大", pp.max(), "早い行", int((mi < 0).sum()), "同時", int((mi == 0).sum()))


def cut():
    m1, d, m = data(); R = rd("step_cx2_tri_confirmed.csv.gz"); Y = rd("step_bl_tri.csv.gz").set_index("id", drop=False)
    Z = R[R.確かめ_入る時刻 != ""]; pick = Z.iloc[[int((j + .5) * len(Z) / 60) for j in range(60)]]; bad = []
    for r in pick.to_dict("records"):
        y = Y.loc[r["id"]]; Te = NS(r["確かめ_入る時刻"]); dc = CY.V.cut_d(d, Te); assert dc.end["M5"][-1] <= Te
        U, Dn = DB.line(dc, y, "upper"), DB.line(dc, y, "lower")
        # 次の足まで(入る時刻より前に閉じた足)だけで、同じ足で確かになるか
        st, sg, i, j = find(dc, y, U, Dn)
        if st != "確かになった" or ts(dc.end["M5"][j]) != r["次の足_終わり"] or ("上" if sg > 0 else "下") != r["確かめ_向き"]:
            bad.append((r["id"], st)); continue
        o = price(dc, {}, y, Te, sg, float(r["確かめ_入る値段"]), U if sg > 0 else Dn)
        diff = [k for k in ("確かめ_損切り", "確かめ_利確", "確かめ_2倍以上") if str(o[k]) != str(r[k]) and not (str(r[k]) and str(o[k]) and k != "確かめ_2倍以上" and abs(float(o[k]) - float(r[k])) < 1e-6)]
        if diff: bad.append((r["id"], diff))
    print("後の足を消して", len(pick), "行で違い", len(bad), bad[:6])


def candles(ax, d, tf, a, n, plt):
    o, h, l, c = (v[a:n] for v in d.arr[tf])
    for k in range(n - a):
        col = "#d9534f" if c[k] >= o[k] else "#3b6fb6"
        ax.plot([k, k], [l[k], h[k]], color=col, lw=.8); ax.add_patch(plt.Rectangle((k - .35, min(o[k], c[k])), .7, max(abs(c[k] - o[k]), .001), color=col))
    step = max(1, (n - a) // 7); tk = list(range(0, n - a, step))
    ax.set_xticks(tk); ax.set_xticklabels([str(d.end[tf][a + k] + np.timedelta64(9, "h"))[5:16].replace("T", " ") for k in tk], fontsize=8)


def pics():
    import re
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from PIL import Image
    plt.rcParams["font.family"] = "WenQuanYi Zen Hei"; plt.rcParams["axes.unicode_minus"] = False
    m1, d, m = data(); R = rd("step_cx2_tri_confirmed.csv.gz"); Y = rd("step_bl_tri.csv.gz").set_index("id", drop=False)
    ban = set(re.findall(r"\b(?:R\d{4}|X\d{4}|BL\d{4})\b", next(x for x in (HERE / "FINAL32.md").read_text(encoding="utf-8").splitlines() if "最後の 20(" in x))); assert len(ban) == 20
    Z = R[(R.向きが今と != "") & (R.pre_broken == "×") & (R.今_損切り != "") & (R.確かめ_損切り != "") & ~R.id.isin(ban) & (R.同じ抜けの2行目以後 == "×")]
    pick = Z.iloc[np.sort(np.random.RandomState(515).choice(len(Z), 6, replace=False))]
    print("絵の元", len(Z))
    for no, r in enumerate(pick.to_dict("records"), 1):
        y = Y.loc[r["id"]]; U, Dn = DB.line(d, y, "upper"), DB.line(d, y, "lower")
        T1, T2 = NS(r["今_入る時刻"]), NS(r["確かめ_入る時刻"]); T = max(T1, T2)
        tfs = ["M5"] + (["M15"] if y.tf == "M15" else []) + ["H1"]
        fig, axs = plt.subplots(len(tfs), 1, figsize=(15, 4.6 * len(tfs)))
        for ax, tf in zip(axs, tfs):
            n = int(np.searchsorted(d.end[tf], T, "right"))
            i_left = int(np.searchsorted(d.end[y.tf], d.end[y.tf][max(U[0], Dn[0])], "left"))
            first5 = int(np.searchsorted(d.end["M5"], d.end[y.tf][min(U[0], Dn[0])], "left"))
            count = min(max(n - first5 + 6, 60), 220) if tf == "M5" else min(max(n - min(U[0], Dn[0]) + 8, 60), 200) if tf == y.tf else 100
            a = max(0, n - count); candles(ax, d, tf, a, n, plt)
            if tf in (y.tf, "M5"):
                for ln, word in ((U, "上の線"), (Dn, "下の線")):
                    xs, ys = [], []
                    for k in range(a, n):
                        idx_ = k if tf == y.tf else d.n_at(y.tf, read.prev5(d, k))
                        if idx_ >= min(ln[0], ln[2]): xs.append(k - a); ys.append(float(at(ln, idx_)))
                    ax.plot(xs, ys, color="#b8860b", lw=1.5)
                    if xs: ax.annotate(word, (xs[0], ys[0]), fontsize=9, color="#7d6608")
            ax.set_title(dict(M5="5分足", M15="15分足", H1="1時間足(利確の壁を見る)")[tf] + ("  ← 三角の足" if tf == y.tf else ""), loc="left", fontsize=11)
        ax = axs[0]; n = int(np.searchsorted(d.end["M5"], T, "right")); a = max(0, n - min(max(n - int(np.searchsorted(d.end["M5"], d.end[y.tf][min(U[0], Dn[0])], "left")) + 6, 60), 220))
        ax.set_xlim(-1, n - a + 16); heads = []
        for tag, word, col, Te, sd in (("今_", "今の形", "#666666", T1, r["今_向き"]), ("確かめ_", "確かめ後", "black", T2, r["確かめ_向き"])):
            sg = SIDE[sd]; E, S, G = (float(r[tag + k]) for k in ("入る値段", "損切り", "利確"))
            try: heads.append(f"{word}: {PG.headline(sg, E, S, G)}"); lab = PG.entry_label(sg, E, S, G)
            except ValueError: heads.append(f"{word}: 見送り(損切りが置けない)"); lab = "見送り(損切りが置けない)"
            x = int(np.searchsorted(d.end["M5"], Te, "right")) - a - .5
            ax.plot(x, E, marker="^" if sg > 0 else "v", ms=13, color=col, mec="white", zorder=6)
            ax.axvline(x, color=col, lw=.8, ls=":")
            for px, w, c_, st in ((E, f"{word} {lab} {E:.3f}", col, "-"), (S, f"{word} 損切り {S:.3f}", "#c0392b", "--"), (G, f"{word} 利確 {G:.3f}", "#2471a3", "--")):
                x0 = x; ax.hlines(px, x0, n - a + (1 if tag == "今_" else 16), color=c_, lw=1, ls=st, alpha=.55 if tag == "今_" else 1)
        # 右の値段の文字は重ならないように縦へずらす
        labs = []
        for tag, word in (("今_", "今"), ("確かめ_", "確かめ")):
            labs += [(float(r[tag + "入る値段"]), f"{word} 入る", "black"), (float(r[tag + "損切り"]), f"{word} 損切り", "#c0392b"), (float(r[tag + "利確"]), f"{word} 利確", "#2471a3")]
        lo, hi = ax.get_ylim(); lo = min(lo, min(v for v, _w, _c in labs)); hi = max(hi, max(v for v, _w, _c in labs)); pad = (hi - lo) * .04; ax.set_ylim(lo - pad, hi + pad)
        gap = (hi - lo) * .052; last = -1e9
        for v, w, c_ in sorted(labs):
            yy = max(v, last + gap); last = yy
            ax.annotate(f"{w} {v:.3f}", xy=(n - a + 1, v), xytext=(n - a + 17, yy), fontsize=9, color=c_, va="center", annotation_clip=False, arrowprops=dict(arrowstyle="-", color=c_, lw=.5))
        h = axs[-1]; lo, hi = h.get_ylim()
        for tag, word, sty in (("今_", "今の利確", ":"), ("確かめ_", "確かめ後の利確", "--")):
            v = float(r[tag + "利確"]); h.axhline(v, color="#2471a3", ls=sty, lw=1); h.text(0, v, f"{word} {v:.3f}", fontsize=9, color="#2471a3", va="bottom" if tag == "確かめ_" else "top")
            lo, hi = min(lo, v), max(hi, v)
        h.set_ylim(lo - (hi - lo) * .04, hi + (hi - lo) * .04)
        jst = lambda t: str(NS(t) + np.timedelta64(9, "h"))[:16].replace("T", " ")
        fig.suptitle(f"実験・観測専用  三角 {r['id']}  向き 今={r['今_向き']} 確かめ={r['確かめ_向き']}   今の入る {jst(r['今_入る時刻'])} → 確かめ後 {jst(r['確かめ_入る時刻'])}(日本時間。{r['遅れ_分']}分後)\n"
                     + "   ".join(heads) + "\n灰の▲▼=今の形 / 黒の▲▼=確かめ後 / 金色=三角の線。足は確かめ後の入る時刻まで(その後は描かない)", fontsize=12)
        fig.tight_layout(rect=(0, 0, .91, 1 - .95 / fig.get_figheight()))
        p = OUT / f"CX2_TC_{no:02d}.png"; fig.savefig(p, dpi=85); plt.close(fig)
        for colors in (96, 64, 48, 32, 24):
            if p.stat().st_size <= 300_000: break
            Image.open(p).convert("RGB").quantize(colors=colors).save(p, optimize=True)
        assert p.stat().st_size <= 300_000
        print(p.name, r["id"], y.tf, p.stat().st_size, r["遅れ_分"], r["遅れ_pips"], r["今_倍率"], r["確かめ_倍率"])


if __name__ == "__main__":
    dict(build=build, cut=cut, pics=pics)[sys.argv[1]]()
