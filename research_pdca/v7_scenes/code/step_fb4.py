"""実験。観測専用 / READY通知不可 / 売買未使用。手順FB4: R0667 の K39(型があるのに対象外)を直した列と絵。勝ち負けは読まない。step_fb2_cols は書き換えない。
原因: step_ds_cols.rows() が点の出どころ src を cy_trades の pattern_name(空)で決め「型なし」にしていた。K38 は理由の文の line_name を使う。ここでは K38 が使った2本(DS.entry_lines)の点を渡す。
python -B step_fb4.py"""
import gzip
import sys
from pathlib import Path
import step_fb_common as C
import step_fb2 as F
np, pd, read = C.np, C.pd, C.read
OK, NG, NA = C.OK, C.NG, C.NA
ROOT = C.HERE.parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import picture_gate as gate  # noqa: E402
ID = "R0667"


def main():
    d, _ = C.DN.load(); DS = C.load("fb4ds", "step_ds_cols.py"); DR = C.load("fbdr", "step_dr_cols.py"); M = C.main_rows().set_index("id", drop=False)
    X = F.base(); Y = pd.read_csv(C.TAB / "step_fb2_cols.csv.gz", comment="#", dtype=str, keep_default_na=False); assert list(X.id) == list(Y.id)
    K = C.tab("step_dl2d_k38").set_index("id"); v = F.got("k39", F.WD)
    r = next(q for q in DS.rows() if q["id"] == ID); T, s = C.when(M.loc[ID].to_dict())
    assert K.K38_kind[ID] == "線の型" and r["src"] == "型なし" and r["name"] == K.K38_name[ID]
    name, U, Dn = DS.entry_lines(d, r); tf = r["tf"]; n = d.n_at(tf, T); pts = DR.line_points(d, tf, U, Dn); first = min(p[0] for p in pts)
    h = {k: F.hits(*F.skel(DR, d, tf, n, first, k), pts) for k in (3, 2)}
    from step_fb_check import cut_d
    x = cut_d(d, T); _n, U2, D2 = DS.entry_lines(x, r); p2 = DR.line_points(x, tf, U2, D2)
    assert p2 == pts and all(F.hits(*F.skel(DR, x, tf, x.n_at(tf, T), first, k), p2) == h[k] for k in (3, 2)), "後の足を消すと違う"
    out = []
    for i, k38, old3, old2 in zip(X.id, Y.K38_fb2, X.K39_fb, Y["K39_左右2本"]):
        q = v.get(i, {}); m3, m2 = (f"{q['h3']}/{q['n']}", f"{q['h2']}/{q['n']}") if "h3" in q else ("", "")
        a3, a2 = old3, old2
        why = ("型の点の4分の3以上が骨組みにあれば○" if k38 == OK else "K38 が ○ でないので ×") if a2 in (OK, NG) else "型の点が無い(step_fb2 のまま)"
        if i == ID:
            a3, a2, m3, m2 = (OK if 4 * h[3] >= 3 * len(pts) else NG), (OK if 4 * h[2] >= 3 * len(pts) else NG), f"{h[3]}/{len(pts)}", f"{h[2]}/{len(pts)}"
            why = f"K38 が読んだ線の型({name}、{tf}足)の2本の端と触れを骨組みと照らした。前は点の出どころが「型なし」になり渡っていなかった"
        out.append({"id": i, "K39_左右2本": a2, "K39_左右2本_合った点": m2, "K39_左右3本": a3, "K39_左右3本_合った点": m3, "理由": why})
    Z = pd.DataFrame(out); assert len(Z) == 2892
    head = "# 実験。観測専用 / 売買未使用。手順FB4。step_fb2_cols との違いは R0667 の K39 だけ。止める条件ではない。勝ち負けは無い。作り方 code/step_fb4.py。\n"
    (C.TAB / "step_fb4_k39.csv.gz").write_bytes(gzip.compress((head + Z.to_csv(index=False)).encode(), mtime=0))
    # 確かめ
    d2 = Z.id[(Z["K39_左右2本"] != Y["K39_左右2本"])].tolist(); d3 = Z.id[Z["K39_左右3本"] != X.K39_fb].tolist()
    old38 = Y.id.map(K.K38).fillna("")
    mis = [(i, a, b) for i, a, b in zip(Y.id, Y.K38_fb2, old38) if b and a != b]; only = Y.id[old38 == ""].tolist()
    bad = {lab: Z.id[(k == OK).values & ~(Z["K39_左右2本"].isin([OK, NG]) & Z["K39_左右3本"].isin([OK, NG]))].tolist() for lab, k in (("K38_fb2", Y.K38_fb2), ("dl2d", old38))}
    print("違う行 2本", d2, "3本", d3, "| K38○で○×でない", bad, "| K38の食い違い", mis, "dl2d に無い", only, "|", ID, "3本", h[3], "2本", h[2], "/", len(pts))
    draw(d, M.loc[ID].to_dict(), DR, name, tf, U, Dn, pts, h, Z.set_index("id").loc[ID])


def draw(d, r, DR, name, tf, U, Dn, pts, h, z):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    from PIL import Image
    have = {f.name for f in font_manager.fontManager.ttflist}
    plt.rcParams["font.family"] = [f for f in ("Noto Sans CJK JP", "IPAGothic", "IPAexGothic", "WenQuanYi Zen Hei") if f in have] or ["sans-serif"]
    T, s = C.when(r); E, sl, tp = (float(r[c]) for c in ("入る値段", "損切り", "利確")); n = d.n_at(tf, T); first = min(p[0] for p in pts)
    a = max(0, min(first - 20, n - 60)); N = n - a; fig = plt.figure(figsize=(14, 7), dpi=80); ax = fig.add_axes([.06, .08, .82, .68])
    op, hi, lo, c = (x[a:n] for x in d.arr[tf]); ends = d.end[tf][a:n]; assert ends[-1] <= T
    for j, (oo, hh, ll, cc) in enumerate(zip(op, hi, lo, c)):
        col = "#f0908a" if cc >= oo else "#8fb0ea"
        ax.plot([j, j], [ll, hh], color=col, lw=.8); ax.add_patch(plt.Rectangle((j - .32, min(oo, cc)), .64, max(abs(cc - oo), .002), color=col))
    for ln, col in ((U, "#7b2fbf"), (Dn, "#b26b00")):
        j0 = max(int(ln[0]), a); ax.plot(range(j0 - a, N), read.v6h.at(ln, np.arange(j0, n)), color=col, lw=1.3)
    zz, atr = F.skel(DR, d, tf, n, first, 2)
    ax.plot([j - a for j, _p, _k in zz if j >= a], [p for j, p, _k in zz if j >= a], color="#0b3fd6", lw=1.2)
    for p, px, kd in pts:
        ax.plot([p - a], [px], "o", mfc="none", mec="black", ms=10, mew=1.5)
        if not any(kd == kk and abs(p - j) <= 2 and abs(px - pp) <= .25 * atr + 1e-9 for j, pp, kk in zz):
            ax.annotate("×", (p - a, px), xytext=(0, 15 if kd == "H" else -15), textcoords="offset points", ha="center", va="center", fontsize=17, fontweight="bold", color="#0b3fd6")
    ax.plot([N - 1], [E], ">", color="black", ms=11)
    ys = list(lo) + list(hi) + [E, sl, tp]; pad = .08 * (max(ys) - min(ys)); ax.set_ylim(min(ys) - pad, max(ys) + pad)
    for val, label, col in ((E, gate.entry_label(s, E, sl, tp), "black"), (sl, "損切り", "#c62828"), (tp, "利確", "#2e7d32")):
        ax.axhline(val, color=col, lw=.9, ls="--"); ax.text(N + 2, val, f"{label} {val:.3f}", color=col, va="bottom", fontsize=9)
    ax.set_xlim(-1, N * 1.18 + 3)
    ticks = sorted({int(x) for x in np.linspace(0, N - 1, 8)}); ax.set_xticks(ticks); ax.set_xticklabels([str(ends[x])[5:16].replace("T", " ") for x in ticks], fontsize=8)
    fig.text(.01, .94, f"{ID} {r['向き']}  線の型:{name}({tf}足)  合った点 左右2本 {h[2]}/{len(pts)}(3本 {h[3]}/{len(pts)})  K39 対象外 → {z['K39_左右2本']}", fontsize=12)
    fig.text(.01, .89, f"入る時刻 {str(T)[:10]} {str(T)[11:16]}UTC(その先は描かない)  紫=型の上の線 茶=下の線 黒丸=型の点 青=左右2本の骨組み 青の×=2本に無い点 黒三角=入る所", fontsize=9)
    fig.text(.01, .845, gate.headline(s, E, sl, tp), fontsize=9)
    fig.text(.01, .80, "手順FB4  実験・観測専用・入ってよいではない", fontsize=9)
    path = ROOT / "docs/research/v7_scenes/step_fb/FB4_K39_R0667.png"; assert not path.exists(), path
    fig.savefig(path); plt.close(fig); Image.open(path).convert("RGB").quantize(128).save(path, optimize=True)
    print(path.name, path.stat().st_size // 1000, "KB")


if __name__ == "__main__":
    main()
