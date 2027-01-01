"""実験。観測専用 / READY通知不可 / 売買未使用。手順DZ2 の絵 8 枚(主から種 20270112): xB 2・xC 2・xD 2・三角の反対の線抜け 1・確かめ後の三角の1分足の印 1。
合図の足(入り直しがある行は入り直し)で絵を切る。勝ち負けの数字は書かない。 python -B step_dz2_pics.py"""
import importlib.util
from pathlib import Path
import sys
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sp = importlib.util.spec_from_file_location("dz2", HERE / "code/step_dz2.py"); C = importlib.util.module_from_spec(sp); sp.loader.exec_module(C)
Z, np, pd, rd, OK = C.Z, C.np, C.pd, C.rd, C.OK
ROOT = HERE.parents[1]; OUT = ROOT / "docs/research/v7_scenes/step_dz"


def main(only=None, suffix=""):
    v2 = suffix == "_v2"
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    from PIL import Image
    have = {f.name for f in font_manager.fontManager.ttflist}
    plt.rcParams["font.family"] = [f for f in ("Noto Sans CJK JP", "IPAGothic", "IPAexGothic", "WenQuanYi Zen Hei") if f in have] or ["sans-serif"]
    g = importlib.util.spec_from_file_location("picture_gate", ROOT / "scripts/picture_gate.py"); gate = importlib.util.module_from_spec(g); g.loader.exec_module(gate)
    X = rd("step_dz2_cols.csv.gz"); main_ = X[X["組_合わせ_3回"] == "主"]; rng = np.random.RandomState(20270112)
    pick = lambda z, n: list(z.id.iloc[rng.permutation(len(z))[:n]])
    plan = [(s, i) for s in ("xB", "xC", "xD") for i in pick(main_[main_[f"後_{s}_時刻"] != ""], 2)]
    plan += [("TRI", pick(main_[(main_["形"] == "cf") & (main_["後_反対の線を終値で抜けた"] == OK)], 1)[0]), ("J", pick(main_[main_["形"] == "cf"], 1)[0])]
    if only: plan = only
    x = Z.Ctx(); G = x.G; R = {r["id"]: r for r in C.rows()}; OUT.mkdir(parents=True, exist_ok=True)
    m1 = Z.D65.A.load()[0]; t1 = m1.t.values.astype("datetime64[ns]")
    five = m1.set_index("t").resample("5min", label="right", closed="left").agg({"BidOpen": "first", "BidHigh": "max", "BidLow": "min", "BidClose": "last"}).dropna()
    e5 = five.index.values.astype("datetime64[ns]")
    for tag, i in plan:
        r = R[i]; s = 1 if r["向き"] == "買い" else -1; E, sl, tp = (float(r[k]) for k in ("入る値段", "損切り", "利確")); T = np.datetime64(r["入る時刻_utc"][:16], "ns")
        tri = r["形"] in ("c", "cf"); base = i.replace("_cf", "")
        fn = x.c.tri_fn(base, s > 0) if tri else x.fn(i, r["向き"]); line = C.Z.line_idx(x.c, fn)
        k0 = int(np.searchsorted(G.t, T, "left")); upto = G.t[G.sim(s, k0, sl, tp)[1]]
        re, j, note, cut = None, None, "", T
        if tag in ("xB", "xC", "xD"):
            j = int(Z.hits(G, tag, s, k0, line, upto)[0]); cut = G.e[j]
            y = G.sim(s, k0, sl, tp, tag, line)
            if y[0] == "形":
                re = G.reenter(s, k0, y, sl, tp)
                if re is not None: cut = G.t[re[0]]
        elif tag == "TRI":
            other = C.Z.line_idx(x.c, x.c.tri_fn(base, s < 0))
            a = int(np.searchsorted(G.e, G.t[k0], "right")); b = int(np.searchsorted(G.e, upto, "right")); jj = np.arange(a, b)
            ref = other(jj, G.e[jj])
            if v2:                                  # 2本が交わった後は、抜けた線の中へ戻った時
                up_, dn_ = (C.Z.line_idx(x.c, x.c.tri_fn(base, u))(jj, G.e[jj]) for u in (True, False))
                ref = np.where(up_ <= dn_, up_ if s > 0 else dn_, ref)
            j = int(jj[s * (G.c[jj] - ref) < -1e-6][0]); cut = G.e[j]
        end5 = int(np.searchsorted(e5, cut, "right")); ent5 = int(np.searchsorted(e5, T, "right"))
        a5 = max(0, min(ent5 - 48, end5 - 120)); f = five.iloc[a5:end5]; te = f.index.values.astype("datetime64[ns]")
        a1 = int(np.searchsorted(t1, max(T - np.timedelta64(30, "m"), cut - np.timedelta64(120, "m")))); b1 = int(np.searchsorted(t1, cut, "left"))
        if tag == "J": a1 = int(np.searchsorted(t1, T - np.timedelta64(45, "m")))
        fig = plt.figure(figsize=(14, 10), dpi=80)
        ax5, ax1 = fig.add_axes([.06, .47, .88, .40]), fig.add_axes([.06, .05, .88, .35])
        for ax, bars, ts, title in ((ax5, f, te, "5分足(閉じた足)"), (ax1, m1.iloc[a1:b1], t1[a1:b1] + np.timedelta64(1, "m"), "1分足")):
            o, h, l, c = (bars[k].values for k in ("BidOpen", "BidHigh", "BidLow", "BidClose"))
            for n_, (oo, hh, ll, cc) in enumerate(zip(o, h, l, c)):
                col = "#e0524a" if cc >= oo else "#3b6fd1"
                ax.plot([n_, n_], [ll, hh], color=col, lw=.8); ax.add_patch(plt.Rectangle((n_ - .32, min(oo, cc)), .64, max(abs(cc - oo), .002), color=col))
            N = len(o)
            if v2 and title == "1分足":
                for n_ in np.flatnonzero(np.diff(ts) > np.timedelta64(1, "m")):
                    ax.axvline(n_ + .5, color="#888", lw=1, ls=":"); ax.text(n_ + .6, .03, f"空き {int(np.diff(ts)[n_] / np.timedelta64(1, 'm')) - 1}分", transform=ax.get_xaxis_transform(), fontsize=9, color="#555")
            xe = int(np.searchsorted(ts, T, "right"))
            if 0 <= xe <= N: ax.axvline(xe - .5, color="black", lw=.8)
            ys = list(l) + list(h) + [E]; pad = .08 * (max(ys) - min(ys)); y0, y1 = min(ys) - pad, max(ys) + pad
            for v, label, col in ((E, gate.entry_label(s, E, sl, tp), "black"), (sl, "損切り", "#c62828"), (tp, "利確", "#2e7d32")):
                if y0 <= v <= y1: ax.axhline(v, color=col, lw=1, ls="--"); ax.text(N + .5, v, f"{label} {v:.3f}", color=col, va="bottom", fontsize=9)
                else: ax.text(N + .5, y1 if v > y1 else y0, f"{label} {v:.3f}(枠の外)", color=col, va="top" if v > y1 else "bottom", fontsize=9)
            ax.set_ylim(y0, y1); ax.set_xlim(-1, N * 1.16 + 2)
            ticks = sorted({int(v) for v in np.linspace(0, N - 1, 7)}); ax.set_xticks(ticks); ax.set_xticklabels([str(ts[v])[5:16].replace("T", " ") for v in ticks], fontsize=8)
            ax.set_title(title, fontsize=10, loc="left")
        N = len(f); idx = np.arange(a5, end5); gi = np.searchsorted(G.e, te)                     # 5分足の番号(engine)
        if tag == "xB":
            v = float(G.sw[s][j]); word = "割った押し安値" if s > 0 else "超えた戻り高値"
            ax5.axhline(v, color="#7b2fbf", lw=1.4); ax1.axhline(v, color="#7b2fbf", lw=1.4); ax5.text(0, v, f"{word} {v:.3f}", color="#7b2fbf", va="bottom", fontsize=10)
            col_ = five.BidLow.values if s > 0 else five.BidHigh.values; p = next((p for p in range(end5 - 1, 0, -1) if abs(col_[p] - v) < 5e-4 and e5[p] < G.e[j]), None)
            if p is not None and p >= a5: ax5.plot([p - a5], [v], "o", mfc="none", mec="#7b2fbf", ms=14, mew=2)
            note = f"根拠: 5分足の終値 {G.c[j]:.3f} が{word} {v:.3f} の{'下' if s > 0 else '上'}"
        elif tag == "xC":
            ax5.plot(range(N), G.ma[gi], color="#b26b00", lw=1.4, label="20本平均線"); ax5.legend(fontsize=9, loc="upper left")
            note = f"根拠: 5分足の終値 {G.c[j]:.3f} が 20本平均線 {G.ma[j]:.3f} の{'下' if s > 0 else '上'}(AI の仮)"
        elif tag == "xD":
            lv = line(gi, G.e[gi]); band = lv - s * .25 * G.atr[gi]
            ax5.plot(range(N), lv, color="#7b2fbf", lw=1.4, label="元の線"); ax5.plot(range(N), band, color="#7b2fbf", lw=1, ls=":", label="帯(0.25ATR。AI の仮)"); ax5.legend(fontsize=9, loc="upper left")
            jl = float(line(np.array([j]), G.e[[j]])[0]); note = f"根拠: 5分足の終値 {G.c[j]:.3f} が元の線 {jl:.3f} の帯 {jl - s * .25 * G.atr[j]:.3f} より{'下' if s > 0 else '上'}"
        elif tag == "TRI":
            other = C.Z.line_idx(x.c, x.c.tri_fn(base, s < 0)); up = x.c.tri_fn(base, True); dn = x.c.tri_fn(base, False)
            ax5.plot(range(N), C.Z.line_idx(x.c, up)(gi, G.e[gi]), color="#7b2fbf", lw=1.2, label="三角の上の線"); ax5.plot(range(N), C.Z.line_idx(x.c, dn)(gi, G.e[gi]), color="#b26b00", lw=1.2, label="三角の下の線"); ax5.legend(fontsize=9, loc="upper left")
            ov = float(other(np.array([j]), G.e[[j]])[0]); note = f"根拠: 5分足の終値 {G.c[j]:.3f} が反対の{'下' if s > 0 else '上'}の線 {ov:.3f} を抜けた"
            u_, d_ = (float(C.Z.line_idx(x.c, f_)(np.array([j]), G.e[[j]])[0]) for f_ in (up, dn))
            if v2 and u_ <= d_: note = f"根拠: 2本の線は交わった後。5分足の終値 {G.c[j]:.3f} が抜けた{'上' if s > 0 else '下'}の線 {u_ if s > 0 else d_:.3f} の中へ戻った"
        else:
            up = x.c.tri_fn(base, True); dn = x.c.tri_fn(base, False)
            ax5.plot(range(N), C.Z.line_idx(x.c, up)(gi, G.e[gi]), color="#7b2fbf", lw=1.2, label="三角の上の線"); ax5.plot(range(N), C.Z.line_idx(x.c, dn)(gi, G.e[gi]), color="#b26b00", lw=1.2, label="三角の下の線"); ax5.legend(fontsize=9, loc="upper left")
            n1 = len(m1.iloc[a1:b1]); lx, ly = np.arange(n1, dtype=float), np.array(C.Z.line_idx(x.c, fn)(None, t1[a1:b1] + np.timedelta64(1, "m")), dtype=float)
            if v2:                                  # 空いた所で線をつながない
                br = np.flatnonzero(np.diff(t1[a1:b1]) > np.timedelta64(1, "m")) + 1; lx, ly = np.insert(lx, br, np.nan), np.insert(ly, br, np.nan)
            ax1.plot(lx, ly, color="#7b2fbf", lw=1.2, label="抜けた線"); ax1.legend(fontsize=9, loc="upper left")
            row = X.set_index("id").loc[i]
            note = "入る前の1分足の印: " + "  ".join(f"{n}={row['pre_' + k]}" for k, n in (("j1", "j1線の外5本中4本"), ("j2", "j2山越え"), ("j3", "j3実体の向き"), ("j4", "j4進み"), ("j5", "j5戻り半分未満"), ("j6", "j6ひげ<実体")))
        if tag != "J":
            ax5.plot([int(np.searchsorted(te, G.e[j]))], [G.c[j]], "D", mfc="none", mec="black", ms=11, mew=1.8)
            ax5.annotate("合図の足", (int(np.searchsorted(te, G.e[j])), G.c[j]), xytext=(-10, 16 if s < 0 else -22), textcoords="offset points", ha="right", fontsize=9)
        if re is not None:
            for ax, n_ in ((ax5, N - .2), (ax1, len(m1.iloc[a1:b1]) - .2)):
                ax.plot([n_ + .8], [re[1]], marker="*", color="#00897b", ms=15, ls="none")
            ax1.text(len(m1.iloc[a1:b1]) + 1, re[1], "入り直し", color="#00897b", va="top", fontsize=10)
        fig.text(.01, .968, f"DZ2_{tag} {i} 実験・観測専用・入ってよいではない  {r['向き']}  入る時刻 {str(T)[:16]}UTC  絵の終わり {str(cut)[:16]}UTC({'入り直しの足' if re is not None else '入る時刻' if tag == 'J' else '合図の足'}。その先は描かない)", fontsize=12)
        fig.text(.01, .935, gate.headline(s, E, sl, tp) + "  足は Bid。黒い縦線=入る時刻", fontsize=10)
        if v2 and tag == "J":
            row = X.set_index("id").loc[i]; w_ = rd("step_dz2b_cols.csv.gz").set_index("id").loc[i]
            note += f"   直近の1分足の空き(j で使う範囲)最長 {w_['pre_直近の1分足の空き_分']}分"
        fig.text(.01, .905, note + ("" if tag == "J" else "  入り直し " + ("あり(緑★)" if re is not None else "なし")), fontsize=11)
        for ax in (ax5, ax1): ax.ticklabel_format(axis="y", useOffset=False, style="plain")
        path = OUT / f"DZ2_{tag}_{i}{suffix}.png"; assert not path.exists(), path
        fig.savefig(path); plt.close(fig)
        Image.open(path).convert("RGB").quantize(128).save(path, optimize=True)
        print(path.name, path.stat().st_size // 1000, "KB 入り直し", re is not None)


if __name__ == "__main__":
    if sys.argv[1:] == ["v2"]: main([("TRI", "BL0014_cf"), ("J", "BL0045_cf")], "_v2")
    else: main()
