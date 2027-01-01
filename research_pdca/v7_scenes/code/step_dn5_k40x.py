"""実験・観測専用。DN5 B の確かめと絵(step_dn5_k40.py から呼ぶ)。check=別の書き方 200 行 / cut=入る時刻より後を消して 30 行 / k09=K09 を作り直して表と照らす / pics。"""
import sys
import numpy as np, pandas as pd, pickle, time

def load_done(M, nm):
    p = M.W / nm; return p, (pickle.loads(p.read_bytes()) if p.exists() else {})

def sample(M, n, seed):
    X = M.rd("step_dn5_k40.csv.gz"); return X, X.iloc[np.sort(np.random.RandomState(seed).choice(len(X), n, replace=False))]

def check(M, a):
    M.more(); src, it = M.setup_targets(); d = M.F.load(M.BI.CACHE); X, S = sample(M, 200, 20270124); bad = done = 0; i_, n_ = int(a[0]), int(a[1])
    p_, D = load_done(M, f"check_{i_}.pkl"); print("準備", round(time.time() - M.T0), "秒", flush=True)
    for r in S.iloc[i_::n_].to_dict("records"):
        if r["id"] in D: continue
        if time.time() - M.T0 > 50: break
        T_s = r["入る時刻_utc"]; Te = np.datetime64(T_s, "ns"); sg = 1 if r["向き"] == "買い" else -1
        _m, bars, _n = M.bars_of(d, r["id"], T_s, r["向き"], src, it)
        # 線は生の足から書き直す
        close = [float(v) for v, e in zip(d.arr["M5"][3], d.end["M5"]) if e <= Te][-1] if False else float(d.arr["M5"][3][int((d.end["M5"] <= Te).sum()) - 1])
        n = int((d.end["H4"] <= Te).sum()); off = d.off.get("H4", 0); _, h, l, _ = d.arr["H4"]; h4 = set()
        for q in range(off + max(0, n - off - 60), n - 5):
            if q - 5 >= 0 and h[q] > max(h[q - 5:q]) and h[q] >= max(h[q + 1:q + 6]): h4.add(round(float(h[q]), 3))
            if q - 5 >= 0 and l[q] < min(l[q - 5:q]) and l[q] <= min(l[q + 1:q + 6]): h4.add(round(float(l[q]), 3))
        nd = int((d.end["D"] <= Te).sum()); _, dh, dl, _ = (x[max(0, nd - 800):nd] for x in d.arr["D"]); dd = set()
        for q in range(5, len(dh) - 5):
            if dh[q] >= max(dh[q - 5:q + 6]): dd.add(round(float(dh[q]), 3))
            if dl[q] <= min(dl[q - 5:q + 6]): dd.add(round(float(dl[q]), 3))
        lines = [v for v in list(h4) + list(dd) if (v <= close + 1e-6 if sg > 0 else v >= close - 1e-6)]
        tol = .25 * float(d.X["atr"]["H4"][n - 1 - off])
        k31, b31 = M.k31_of(d, Te, sg); bands = M.facts(d, Te, sg, k31, b31)["bands"]          # 戻りの帯は同じ部品(ここは別の書き方でない)
        best = None
        for end, _mins, _tf, k in bars:
            tip = k["l"] if sg > 0 else k["h"]
            if any(min(abs(tip - v), 0 if k["l"] - 1e-6 <= v <= k["h"] + 1e-6 else 9) <= tol + 1e-6 for v in lines) or any(not (k["h"] < lo - 1e-6 or k["l"] > hi + 1e-6) for lo, hi, _ in bands):
                best = max(best, end) if best is not None else end
        v = "○" if best is not None else "×"; t = "" if best is None else str(best)[:16]
        same = v == r["K40_z09"] and t == r["足の時刻"] and abs(100 * tol - float(r["近さtol_pips"])) < .02
        D[r["id"]] = same; p_.write_bytes(pickle.dumps(D))
        if not same: print("違う", r["id"], v, r["K40_z09"], t, r["足の時刻"])
    print("別の書き方 分け", i_, len(D), "/", len(S.iloc[i_::n_]), "行 違い", sum(not x for x in D.values()))

def cut(M, a):
    M.more(); src, it = M.setup_targets(); d = M.F.load(M.BI.CACHE); m1 = None
    B2 = M.L("d5b2", "step_bi2_table.py"); m1, c = B2.S.load(B2.CACHE); X, S = sample(M, 30, 20270125); i, n = int(a[0]), int(a[1]); bad = done = 0
    p_, D = load_done(M, f"cut_{i}.pkl")
    for r in S.iloc[i::n].to_dict("records"):
        if r["id"] in D: continue
        if time.time() - M.T0 > 47: break
        T = pd.Timestamp(r["入る時刻_utc"]); d2 = M.read.prep(M.read.v5.C(m1[m1.t < T].reset_index(drop=True), T))
        row = {"id": r["id"], "入る時刻_utc": r["入る時刻_utc"], "向き": r["向き"], "組_合わせ": r["組"]}
        x, y = M.one(d, row, src, it), M.one(d2, row, src, it)
        keys = ("K40_今_作り直し", "K40_z09", "当たった線", "値段", "足の時刻", "近さtol_pips")
        same = all(str(x.get(k, "")) == str(y.get(k, "")) for k in keys) and x["K40_z09"] == r["K40_z09"]
        D[r["id"]] = same; p_.write_bytes(pickle.dumps(D))
        if not same: print("違う", r["id"], {k: (x.get(k), y.get(k)) for k in keys if str(x.get(k, "")) != str(y.get(k, ""))})
    print("後を消す試し 分け", i, len(D), "/", len(S.iloc[i::n]), "行 違い", sum(not v for v in D.values()))

def k09(M, a):
    """K09 を同じ線・近さの部品で作り直して items と照らす(200 行)+ 表に無い 4 行。"""
    M.more(); d = M.F.load(M.BI.CACHE); B = {tf: dict(zip(("o", "h", "l", "c"), d.arr[tf]), end=d.end[tf], atr=np.zeros(len(d.end[tf]))) for tf in ("M5", "M15", "H1", "H4", "D")}   # 足は同じ物を d から(K09_fix_wide が読むのは5分足の高安だけ。ほかは使わない形だけの値)
    P = {tf: M.BY.C.pivots(B[tf], M.BY.C.WING[tf]) for tf in ("H4", "D")}; X, S = sample(M, 200, 20270126); ck = M.rd("step_ck_items.csv.gz").set_index("id"); bad = done = 0; new = {}; i_, n_ = int(a[0]), int(a[1])
    rows = X[~X.id.isin(ck.index)].to_dict("records") + [r for r in S.to_dict("records") if r["id"] in ck.index]
    rows = rows[i_::n_]; p_, D = load_done(M, f"k09_{i_}.pkl"); print("準備", round(time.time() - M.T0), "秒", flush=True)
    for r in rows:
        if r["id"] in D: continue
        if time.time() - M.T0 > 50: break
        T_s = r["入る時刻_utc"]; Te = np.datetime64(T_s, "ns"); sg = 1 if r["向き"] == "買い" else -1
        k31, b31 = M.k31_of(d, Te, sg); f = M.facts(d, Te, sg, k31, b31); q = M.read.read_data(d, Te)["pull_low" if sg > 0 else "rally_high"]
        px, pt, _b, _o = M.CK.base_point(d, Te, sg, q)
        FT = {r["id"]: dict(sg=sg, extreme=None if px is None else float(px), extreme_t=None if pt is None else str(pt), close=f["close"], atr4=f["atr4"], h4_lines=f["h4_lines"], d_lines=f["d_lines"], dwave=f["dwave"])}
        cx = M.BY.context(B, P, FT, dict(id=r["id"], time_utc=T_s, side=r["向き"], K31=k31)); v, got = M.BY.answer(cx, set("acdef") | {"b"})
        D[r["id"]] = (v, ck.K09.get(r["id"])); p_.write_bytes(pickle.dumps(D))
    print("K09 作り直し 分け", i_, len(D), "/", len(rows), "行 違い", sum(a_ != b_ for a_, b_ in D.values() if b_ is not None), "| 表に無い行の K09", {k: a_ for k, (a_, b_) in D.items() if b_ is None})

def pics(M, a):
    ROOT = M.ROOT; sys.path.insert(0, str(ROOT / "scripts")); import picture_gate as PG
    N = M.L("d5n", "step_cz_bn.py"); P = M.L("d5p", "step_cz_pics.py"); plt = P.plt
    M.more(); src, it = M.setup_targets(); d = M.F.load(M.BI.CACHE); X = M.rd("step_dn5_k40.csv.gz"); T = M.rd("step_dw6_main.csv.gz").set_index("id")
    Y = X[(X.組 == "主") & ~X.id.isin(N.banned())]; R = np.random.RandomState(299)
    up = [str(i) for i in R.choice(Y[(Y.K40_今 == "×") & (Y.K40_z09 == "○")].id.values, 4, replace=False)]
    down = [str(i) for i in R.choice(Y[(Y.K40_今 == "○") & (Y.K40_z09 == "×")].id.values, 2, replace=False)]; print("×→○", up, "○→×", down)
    out = ROOT / "docs/research/v7_scenes/step_dn5"; out.mkdir(parents=True, exist_ok=True)
    for stem, ids in (("DN5_K40_01", up[:3]), ("DN5_K40_02", up[3:] + down)):
        fig, axs = plt.subplots(3, 1, figsize=(14, 14))
        for ax, i in zip(axs, ids):
            r = X.set_index("id").loc[i]; y = T.loc[i]; sg = 1 if y.向き == "買い" else -1; T_s = r.入る時刻_utc; Te = np.datetime64(T_s, "ns")
            E, sp, tp = float(y.入る値段), float(y.損切り), float(y.利確)
            main, bars, _n = M.bars_of(d, i, T_s, y.向き, src, it); k31, b31 = M.k31_of(d, Te, sg); f = M.facts(d, Te, sg, k31, b31); v, h = M.z09(bars, f, sg)
            assert v == r.K40_z09 and main["K40_harami"] == r.K40_今_作り直し
            if v == "○": tf, t_c = M.JT[h[2]], h[0]
            else: tf, t_c = M.JT[main["K40_harami_candle_tf"]], np.datetime64(main["K40_harami_candle_t"], "ns")
            o_, hi_, lo_, cl = d.arr[tf]; end = d.end[tf]; n = d.n_at(tf, Te); q = int(np.searchsorted(end, t_c)); lo = max(0, min(q - 18, n - 36))
            assert end[q] == t_c and end[n - 1] <= Te
            for k, j in enumerate(range(lo, n)):
                col = "#d84a3a" if cl[j] >= o_[j] else "#2b6fb3"; ax.vlines(k, lo_[j], hi_[j], color=col, lw=1); ax.add_patch(plt.Rectangle((k - .32, min(o_[j], cl[j])), .64, max(abs(cl[j] - o_[j]), .002), color=col))
            ylo, yhi = lo_[lo:n].min(), hi_[lo:n].max(); note = [f"K09 の近さ = ±{r.近さtol_pips}pips(4時間足 ATR×0.25)"]
            def arrow(txt, col, dy):
                ax.annotate(txt, (q - lo, lo_[q] if sg > 0 else hi_[q]), xytext=(0, -sg * dy), textcoords="offset points", ha="center", va="center", fontsize=10, color=col, arrowprops=dict(arrowstyle="->", color=col, lw=1.5))
            def band(a_, b_, col, al):
                nonlocal ylo, yhi
                ax.axhspan(a_, b_, color=col, alpha=al, lw=0); ylo, yhi = min(ylo, a_), max(yhi, b_)
            if v == "○":
                end_, mins, tfj, k, nm, l_, h_, dist = h
                if l_ == h_: band(l_ - f["tol"], l_ + f["tol"], "#1e88e5", .13); ax.axhline(l_, color="#0d47a1", lw=1.4); note.append(f"当たった線(青の線と近さの帯): {nm} {l_:.3f}")
                else: band(l_, h_, "#1e88e5", .2); note.append(f"当たった帯(青): {nm} {l_:.3f}〜{h_:.3f}")
                note.append(f"足の先から {100 * dist:.1f}pips。足 {tfj} {str(end_)[5:16].replace('T', ' ')} {M.name(k, sg)}"); note.append("今の主(帯は線±3pips 等): × → K40_z09: ○"); arrow("当たった足", "#0d47a1", 38)
            else:
                zl, zh = float(main["K40_harami_zone_lo"]), float(main["K40_harami_zone_hi"]); band(zl, zh, "#ffb300", .45)
                note.append(f"今の主の帯(黄): {main['K40_harami_zone_kind']} {zl:.3f}〜{zh:.3f}"); note.append(f"今の主の足 {main['K40_harami_candle_tf']} {main['K40_harami_candle_t'][5:16].replace('T', ' ')} {main['K40_harami_candle_name']}")
                tip = lo_[q] if sg > 0 else hi_[q]
                if f["lines"]:
                    lv, nm = min(f["lines"], key=lambda z: abs(z[0] - tip)); note.append(f"K09 が使う一番近い線(青点線): {nm} {lv:.3f} = 足の先から {100 * abs(lv - tip):.1f}pips")
                    if abs(lv - tip) < (yhi - ylo) * 1.2: band(lv - f["tol"], lv + f["tol"], "#1e88e5", .08); ax.axhline(lv, color="#0d47a1", ls=":", lw=1.4)
                other = "4時間足の戻りの帯" == main["K40_harami_zone_kind"]
                note.append("今の主: ○ → K40_z09: ×(" + ("K09 はこの戻りの帯を使わない)" if other else "この線は K09 の線の選び方に入らないか遠い)")); arrow("今の主の足", "#e65100", 38)
            w = yhi - ylo; ax.set_ylim(ylo - w * .12, yhi + w * .12); m = n - lo
            ax.set_xlim(-1, m + m * .75); tk = list(range(0, m, max(1, m // 6))); ax.set_xticks(tk); ax.set_xticklabels([str(end[lo + k])[5:16].replace("T", " ") for k in tk], fontsize=8); ax.grid(alpha=.15)
            ax.text(.995, .97, "\n".join(note), transform=ax.transAxes, va="top", ha="right", fontsize=9, bbox=dict(fc="#fff", alpha=.9))
            ax.set_title(f"{i} {y.向き} 入る時刻 {T_s.replace('T', ' ')} {dict(M5='5分', M15='15分')[tf]}足(入る時までに閉じた足・UTC)\n{PG.headline(sg, E, sp, tp)}", fontsize=10)
            assert str(end[n - 1])[:10] <= T_s[:10] and str(t_c)[:16] <= T_s
            print(f"  {i} 題の入る時刻 {T_s} / 描いた最後の足 {str(end[n - 1])[:16]} / 印の足 {str(t_c)[:16]}")
        fig.suptitle(f"実験・観測専用・入ってよいではない  K40 反転の足: 帯を K09(上の足の線に届いたか)の線と近さにそろえた K40_z09\n足の種類と見る範囲は今の主のまま", fontsize=12)
        fig.tight_layout(rect=(0, 0, 1, .96)); p = out / f"{stem}.png"; k = 2
        while p.exists(): p = out / f"{stem}_v{k}.png"; k += 1
        N.save(plt, fig, p)

def gap(M, a):
    """D35: ○にした足の、入る向きと逆の端(買い=安値、売り=高値)が帯(線は線そのもの)からどれだけ離れているか。帯の中は0。÷入る時の5分足ATR。○×は変えない。理由の文も足す。"""
    d = M.F.load(M.BI.CACHE); X = M.rd("step_dn5_k40.csv.gz"); D = M.rd("step_dl_detail.csv.gz").set_index("id"); out = []; src = it = None; why_down = {}
    for r in X.to_dict("records"):
        i, T_s = r["id"], r["入る時刻_utc"]; Te = np.datetime64(T_s, "ns"); sg = 1 if r["向き"] == "買い" else -1
        atr = float(d.X["atr"]["M5"][d.n_at("M5", Te) - 1]); close = float(r["終値"])
        o = dict(K40_tip_gap_pips="", K40_tip_gap_atr="", K40_今_tip_gap_pips="", K40_今_tip_gap_atr="", 今の主の帯="")
        if r["K40_z09"] == "○":
            g = float(r["足の先から_pips"]); o.update(K40_tip_gap_pips=round(g, 1), K40_tip_gap_atr=round(g / (100 * atr), 2))
        if r["K40_今"] == "○":
            if i in D.index and D.at[i, "K40_足の時刻"]:
                t, tfj, kind, lo, hi = (D.at[i, f"K40_{k}"] for k in ("足の時刻", "足の分足", "帯の種類", "帯_下", "帯_上"))
            else:
                if src is None: M.more(); src, it = M.setup_targets()
                m = M.bars_of(d, i, T_s, r["向き"], src, it)[0]; t, tfj, kind, lo, hi = (m[f"K40_harami_{k}"] for k in ("candle_t", "candle_tf", "zone_kind", "zone_lo", "zone_hi"))
            tf = M.JT[tfj]; q = int(np.searchsorted(d.end[tf], np.datetime64(str(t)[:16], "ns"))); assert d.end[tf][q] == np.datetime64(str(t)[:16], "ns") and d.end[tf][q] <= Te, (i, t)
            tip = float(d.arr[tf][2 if sg > 0 else 1][q]); lo, hi = float(lo), float(hi)
            g = 100 * max(lo - tip, tip - hi, 0.0); o.update(K40_今_tip_gap_pips=round(g, 1), K40_今_tip_gap_atr=round(g / (100 * atr), 2), 今の主の帯=f"{kind} {lo:.3f}" + ("" if lo == hi else f"〜{hi:.3f}"))
            if r["K40_z09"] == "×":
                why = "今の主の帯は戻りの帯(K09 は同じ帯を使っていない)" if kind == "4時間足の戻りの帯" else "今の主の線は入る時の終値の反対側(K09 の線の選び方で外れる)" if sg * (close - lo) < -1e-6 else "その他(今の主の線が K09 の近さでも当たらない)"
                why_down[i] = why
        if r["K40_z09"] == "○":
            text = f"○: {r['当たった線']} {r['値段']}、{r['足の分足']} {r['足の時刻'][5:]} {r['足の種類']}。足の端は線(帯)から {o['K40_tip_gap_pips']}pips=5分足ATRの{o['K40_tip_gap_atr']}倍(帯の中は0)。近さ±{r['近さtol_pips']}pips"
        else:
            text = f"×: 反転の足 {r['反転の足の数']}本のどれも K09 の線 {r['線の数']}本・帯 {r['帯の数']}個の近く(±{r['近さtol_pips']}pips)に無い" + ("。今の主は○: " + why_down[i] if i in why_down else "")
        out.append(dict(r, **o, 理由=text))
    Y = pd.DataFrame(out); M.put(Y, "step_dn5_k40.csv.gz", "線の行。K40_z09=足と範囲は今の主、帯は K09 の線・戻りの帯と近さ。K40_tip_gap_*=D35(足の端と帯の離れ。○×は変えない)。")
    for g in ("主", "重ね"):
        Z = Y[Y.組 == g]
        for nm, mask, col in (("z09○", Z.K40_z09 == "○", "K40_tip_gap"), ("今×→z09○", (Z.K40_z09 == "○") & (Z.K40_今 == "×"), "K40_tip_gap"), ("今○", Z.K40_今 == "○", "K40_今_tip_gap")):
            p = pd.to_numeric(Z[mask][col + "_pips"]); at = pd.to_numeric(Z[mask][col + "_atr"])
            print(g, nm, len(p), "端の離れ まん中", round(p.median(), 1), "pips", round(at.median(), 2), "倍 | 1倍より遠い", int((at > 1).sum()), "| 0(帯の中)", int((p == 0).sum()))
        print(g, "今○→z09× の理由", pd.Series([why_down[i] for i in Z.id if i in why_down]).value_counts().to_dict())
