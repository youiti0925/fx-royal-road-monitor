"""実験。観測専用 / READY通知不可 / 売買未使用。手順FB5: 骨組みの直し。old_port.zigzag は間が gap 本未満の逆の点を捨てるので、谷と谷の間の一番高い山(逆も)を通らない事がある。
old_port.py は書き換えず、zigzag の後で「残した隣どうしの間の確定した山(swings の点)のうち一番高い物」に置き換える(谷は逆。動かなくなるまで)。直すのは K39 の列だけ。勝ち負けは読まない。
python -B step_fb5.py table | cut | other | pics"""
import gzip
import pickle
import sys
import time
from types import SimpleNamespace
from pathlib import Path
import step_fb_common as C
import step_fb2 as F
from step_fb_check import cut_d, spread
np, pd, read = C.np, C.pd, C.read
OK, NG, NA = C.OK, C.NG, C.NA
ROOT = C.HERE.parents[1]; OUT = ROOT / "docs/research/v7_scenes/step_fb"
WD = C.WORK.parent / "fb5"


def repair(kept, sw, n):
    """kept = zigzag の点、sw = swings の点(どちらも窓の中の添字)。最初の点は始め〜次の点、最後は前の点〜窓の終わり。"""
    kept = list(kept)
    while True:
        moved = False
        for m, (_i, p, k) in enumerate(kept):
            lo = kept[m - 1][0] if m else -1; hi = kept[m + 1][0] if m + 1 < len(kept) else n
            s = 1 if k == "H" else -1
            c = [q for q in sw if q[2] == k and lo < q[0] < hi and s * (q[1] - p) > 0]
            if c: kept[m] = max(c, key=lambda q: s * q[1]); p = kept[m][1]; moved = True
        if not moved: return kept


def skel(DR, d, tf, n, first, k):  # K39
    """-> (直した骨組み, 直す前, 確定した山谷, ATR)。添字は足の番号。"""
    s = max(0, first - 20); _, h, l, c = (v[s:n] for v in d.arr[tf])
    pr = DR.old_port.Prep(SimpleNamespace(h=np.asarray(h, float), l=np.asarray(l, float), c=np.asarray(c, float)), lb=k)
    atr = float(pr.tr[-14:].mean()); sw = DR.old_port.swings(pr, 0, n - s, lb=k); old = DR.old_port.zigzag(sw, atr, gap=k)
    new = repair(old, sw, n - s)
    f = lambda z: [(s + i, float(p), kd) for i, p, kd in z]
    return f(new), f(old), f(sw), atr


def flags(zz, pts, atr):
    return [any(kd == kk and abs(i - j) <= 2 and abs(p - pp) <= .25 * atr + 1e-9 for j, pp, kk in zz) for i, p, kd in pts]


def missed(zz, sw):
    """残した点より高い山(低い谷)が、両隣の逆の点の間(端は窓の端まで)にある数。"""
    n = 0
    for m, (_i, p, k) in enumerate(zz):
        lo = zz[m - 1][0] if m else -1; hi = zz[m + 1][0] if m + 1 < len(zz) else 10 ** 9; s = 1 if k == "H" else -1
        n += any(kk == k and lo < j < hi and s * (pp - p) > 0 for j, pp, kk in sw)
    return n


def rows_pts(d):
    """K39 を点で照らせる行 -> id -> (足, 点)。"""
    v = F.got("k39", F.WD); out = {i: (q["tf"], q["pts"]) for i, q in v.items() if "pts" in q}
    p = WD / "r0667.pkl"
    if not p.exists():
        DS = C.load("fb5ds", "step_ds_cols.py"); DR = C.load("fbdr", "step_dr_cols.py"); r = next(q for q in DS.rows() if q["id"] == "R0667")
        _n, U, Dn = DS.entry_lines(d, r); WD.mkdir(parents=True, exist_ok=True); p.write_bytes(pickle.dumps((r["tf"], DR.line_points(d, r["tf"], U, Dn))))
    out["R0667"] = pickle.loads(p.read_bytes())
    return out


def load():
    Z = pd.read_csv(C.TAB / "step_fb4_k39.csv.gz", comment="#", dtype=str, keep_default_na=False)
    Y = pd.read_csv(C.TAB / "step_fb2_cols.csv.gz", comment="#", dtype=str, keep_default_na=False).set_index("id")
    return Z, Y, F.base().set_index("id"), C.main_rows().set_index("id", drop=False)


def table():
    t0 = time.time(); d, _ = C.DN.load(); DR = C.load("fbdr", "step_dr_cols.py"); Z, Y, X, M = load(); P = rows_pts(d)
    out = []; info = {}
    for z in Z.to_dict("records"):
        i = z["id"]; a2, a3 = z["K39_左右2本"], z["K39_左右3本"]
        o = {"id": i, "K39_左右2本_山谷": a2, "K39_左右2本_山谷_合った点": "", "K39_左右3本_山谷": a3, "K39_左右3本_山谷_合った点": "", "置き換えた点の数": "", "理由": "型の点が無い(step_fb4 のまま)"}
        if i in P:
            tf, pts = P[i]; T, _s = C.when(M.loc[i].to_dict()); n = d.n_at(tf, T); first = min(q[0] for q in pts); by = Y.K38_fb2[i] == OK or X.K39_fb[i] == OK
            rec = {}
            for k in (2, 3):
                new, old, sw, atr = skel(DR, d, tf, n, first, k)
                h = sum(flags(new, pts, atr)); h0 = sum(flags(old, pts, atr))
                assert f"{h0}/{len(pts)}" == z[f"K39_左右{k}本_合った点"], (i, k, h0, z[f"K39_左右{k}本_合った点"])
                nm = f"K39_左右{k}本_山谷"; o[nm + "_合った点"] = f"{h}/{len(pts)}"
                if by and o[nm] in (OK, NG): o[nm] = OK if 4 * h >= 3 * len(pts) else NG
                rec[k] = dict(before=missed(old, sw), after=missed(new, sw), moved=sum(x != y for x, y in zip(old, new)))
            o["置き換えた点の数"] = str(rec[2]["moved"]); o["理由"] = ("谷と谷の間の一番高い山(逆も)を通る骨組みで型の点を照らし、4分の3以上で○" if by else "K38 が ○ でないので ×(合った点は直した骨組み)")
            info[i] = rec
        out.append(o)
    W = pd.DataFrame(out); assert len(W) == 2892
    head = "# 実験。観測専用 / 売買未使用。手順FB5。骨組みを直した K39 の列(土台 step_fb4_k39)。置き換えた点の数は左右2本。止める条件ではない。勝ち負けは無い。作り方 code/step_fb5.py。\n"
    (C.TAB / "step_fb5_k39.csv.gz").write_bytes(gzip.compress((head + W.to_csv(index=False)).encode(), mtime=0))
    for k in (2, 3):
        print(f"左右{k}本: 高い山を通らない行 前", sum(v[k]["before"] > 0 for v in info.values()), "後", sum(v[k]["after"] > 0 for v in info.values()), "/", len(info), "置き換えた行", sum(v[k]["moved"] > 0 for v in info.values()))
        grp = Z.id.map(X["組_合わせ"]); a, b = Z[f"K39_左右{k}本"], W[f"K39_左右{k}本_山谷"]
        for lab in ("主", "重ね"): print("   ", lab, "○→×", int(((grp == lab) & (a == OK) & (b == NG)).sum()), "×→○", int(((grp == lab) & (a == NG) & (b == OK)).sum()), "○の数", int(((grp == lab) & (a == OK)).sum()), "→", int(((grp == lab) & (b == OK)).sum()))
        c = a != b; print("    全部 ○→×", int((c & (a == OK)).sum()), "×→○", int((c & (a == NG)).sum()), "他", int((c & ~a.isin([OK, NG])).sum()))
    q = W.set_index("id").loc["R0667"].to_dict(); print("R0667", q["K39_左右2本_山谷"], q["K39_左右2本_山谷_合った点"], "3本", q["K39_左右3本_山谷"], q["K39_左右3本_山谷_合った点"])
    flag = C.tab("step_dl2d_k38"); f = flag[flag.K38_name.str.contains("フラッグ")]
    print("旗の行(K38)", len(f), "主", int((f.id.map(X["組_合わせ"]) == "主").sum()), f"{time.time() - t0:.0f}秒")


def picks():
    Z = pd.read_csv(C.TAB / "step_fb5_k39.csv.gz", comment="#", dtype=str, keep_default_na=False).set_index("id")
    d, _ = C.DN.load(); P = rows_pts(d); ids = sorted(P)
    return d, Z, P, ids


def cut():
    t0 = time.time(); d, Z, P, ids = picks(); DR = C.load("fbdr", "step_dr_cols.py"); _z, _y, _x, M = load()
    moved = [i for i in ids if Z["置き換えた点の数"][i] not in ("", "0")]; S = spread(moved, 20) + spread([i for i in ids if i not in moved], 10); bad = []
    for i in S:
        tf, pts = P[i]; T, _s = C.when(M.loc[i].to_dict()); x = cut_d(d, T); first = min(q[0] for q in pts)
        for k in (2, 3):
            new, _o, _sw, atr = skel(DR, x, tf, x.n_at(tf, T), first, k)
            if f"{sum(flags(new, pts, atr))}/{len(pts)}" != Z[f"K39_左右{k}本_山谷_合った点"][i]: bad.append((i, k))
            if new != skel(DR, d, tf, d.n_at(tf, T), first, k)[0]: bad.append((i, k, "骨組み"))
    print("後の足を消して作り直し", len(S), "行 違い", len(bad), bad[:6], f"{time.time() - t0:.0f}秒")


def skel_other(d, tf, n, first, k, swings2):
    """old_port を呼ばない書き方: 山谷・折れ線・置き換えを書き直し。置き換えは「区間の一番」を全部の点で一度に決め直す。"""
    s = max(0, first - 20); _o, h, l, c = (np.asarray(v[s:n], float) for v in d.arr[tf])
    pc = np.r_[c[0], c[:-1]]; atr = float(np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))[-14:].mean())
    sw = swings2(h, l, c, k); kept = []
    for j, p, kind in sw:
        if not kept: kept.append((j, p, kind)); continue
        pj, pp, pk = kept[-1]; more = p > pp if kind == "H" else p < pp
        if j - pj >= k and kind != pk:
            if abs(p - pp) >= .8 * atr: kept.append((j, p, kind))
        elif kind == pk and more: kept[-1] = (j, p, kind)
    for _round in range(1000):
        moved = False
        for m in range(len(kept)):
            j, p, kind = kept[m]; lo = kept[m - 1][0] if m else -1; hi = kept[m + 1][0] if m + 1 < len(kept) else len(h)
            span = [q for q in sw if q[2] == kind and lo < q[0] < hi]
            if not span: continue
            top = sorted(span, key=lambda q: (-q[1] if kind == "H" else q[1], q[0]))[0]
            if (top[1] > p) if kind == "H" else (top[1] < p): kept[m] = top; moved = True
        if not moved: break
    return [(s + j, p, kind) for j, p, kind in kept], atr


def other():
    t0 = time.time(); d, Z, P, ids = picks(); _z, _y, _x, M = load(); CK = C.load("fb2ck", "step_fb2_check.py")
    moved = [i for i in ids if Z["置き換えた点の数"][i] not in ("", "0")]; S = spread(moved, 120) + spread([i for i in ids if i not in moved], 80); bad = []
    for i in S:
        tf, pts = P[i]; T, _s = C.when(M.loc[i].to_dict()); n = d.n_at(tf, T)
        for k in (2, 3):
            z, atr = skel_other(d, tf, n, min(q[0] for q in pts), k, CK.swings2)
            if f"{sum(flags(z, pts, atr))}/{len(pts)}" != Z[f"K39_左右{k}本_山谷_合った点"][i]: bad.append((i, k, Z[f"K39_左右{k}本_山谷_合った点"][i]))
    print("別の書き方", len(S), "行(うち置き換えあり", min(120, len(moved)), ") 違い", len(bad), bad[:8], f"{time.time() - t0:.0f}秒")


def pics():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    from PIL import Image
    sys.path.insert(0, str(ROOT / "scripts"))
    import picture_gate as gate
    have = {f.name for f in font_manager.fontManager.ttflist}
    plt.rcParams["font.family"] = [f for f in ("Noto Sans CJK JP", "IPAGothic", "IPAexGothic", "WenQuanYi Zen Hei") if f in have] or ["sans-serif"]
    d, Z, P, ids = picks(); DR = C.load("fbdr", "step_dr_cols.py"); Z4, _y, X, M = load(); Z4 = Z4.set_index("id")
    ch = [i for i in ids if X["組_合わせ"][i] == "主" and Z4["K39_左右2本"][i] != Z["K39_左右2本_山谷"][i]]
    S = spread(ch, 6); print("変わった主", len(ch), S)
    for page in (0, 1):
        fig = plt.figure(figsize=(14, 14), dpi=80)
        for k, i in enumerate(S[3 * page:3 * page + 3]):
            r = M.loc[i].to_dict(); T, s = C.when(r); E, sl, tp = (float(r[c]) for c in ("入る値段", "損切り", "利確"))
            tf, pts = P[i]; n = d.n_at(tf, T); first = min(q[0] for q in pts); a = max(0, min(first - 20, n - 50)); N = n - a
            new, old, _sw, atr = skel(DR, d, tf, n, first, 2); ax = fig.add_axes([.05, .685 - .32 * k, .84, .21])
            op, h, l, c = (v[a:n] for v in d.arr[tf]); ends = d.end[tf][a:n]; assert ends[-1] <= T
            for j, (oo, hh, ll, cc) in enumerate(zip(op, h, l, c)):
                col = "#f0908a" if cc >= oo else "#8fb0ea"
                ax.plot([j, j], [ll, hh], color=col, lw=.8); ax.add_patch(plt.Rectangle((j - .32, min(oo, cc)), .64, max(abs(cc - oo), .002), color=col))
            ax.plot([j - a for j, _p, _k in new if j >= a], [p for j, p, _k in new if j >= a], color="#0b3fd6", lw=1.3, zorder=3)
            ax.plot([j - a for j, _p, _k in old if j >= a], [p for j, p, _k in old if j >= a], color="#333", lw=1.4, ls=":", zorder=4)
            for (p, px, kd), ok in zip(pts, flags(new, pts, atr)):
                ax.plot([p - a], [px], "o", mfc="none", mec="black", ms=10, mew=1.5)
                if not ok: ax.annotate("×", (p - a, px), xytext=(0, 15 if kd == "H" else -15), textcoords="offset points", ha="center", va="center", fontsize=17, fontweight="bold", color="#0b3fd6")
            ys = list(l) + list(h) + [E]; pad = .14 * (max(ys) - min(ys)); y0, y1 = min(ys) - pad, max(ys) + pad
            for val, label, col in ((E, gate.entry_label(s, E, sl, tp), "black"), (sl, "損切り", "#c62828"), (tp, "利確", "#2e7d32")):
                if y0 <= val <= y1: ax.axhline(val, color=col, lw=.7, ls="--"); ax.text(N + 2, val, f"{label} {val:.3f}", color=col, va="bottom", fontsize=8)
                else: ax.text(N + 2, y1 if val > y1 else y0, f"{label} {val:.3f}(枠の外)", color=col, va="top" if val > y1 else "bottom", fontsize=8)
            ax.set_ylim(y0, y1); ax.set_xlim(-1, N * 1.18 + 3)
            ticks = sorted({int(x) for x in np.linspace(0, N - 1, 7)}); ax.set_xticks(ticks); ax.set_xticklabels([str(ends[x])[5:16].replace("T", " ") for x in ticks], fontsize=8)
            y = .685 - .32 * k
            fig.text(.01, y + .267, f"{i} {r['向き']}  型={X.K38_型の名前[i]}({tf}足)  合った点(左右2本) {Z4['K39_左右2本_合った点'][i]} → {Z['K39_左右2本_山谷_合った点'][i]}  K39 {Z4['K39_左右2本'][i]} → {Z['K39_左右2本_山谷'][i]}  置き換えた点 {Z['置き換えた点の数'][i]}", fontsize=11)
            fig.text(.01, y + .247, f"入る時刻 {str(T)[:10]} {str(T)[11:16]}UTC(その先は描かない)  黒丸=型の点  黒の点線=前の骨組み  青=新しい骨組み  青の×=新しい骨組みに無い点", fontsize=9)
            fig.text(.01, y + .227, gate.headline(s, E, sl, tp), fontsize=9)
        fig.text(.01, .985, f"手順FB5 骨組みの直し {page + 1}  実験・観測専用・入ってよいではない", fontsize=12)
        path = OUT / f"FB5_K39_0{page + 1}.png"; assert not path.exists(), path
        fig.savefig(path); plt.close(fig); Image.open(path).convert("RGB").quantize(128).save(path, optimize=True)
        print(path.name, path.stat().st_size // 1000, "KB")


if __name__ == "__main__":
    {"table": table, "cut": cut, "other": other, "pics": pics}[sys.argv[1]]()
