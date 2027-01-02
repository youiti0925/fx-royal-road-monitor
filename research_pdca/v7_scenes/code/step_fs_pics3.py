"""手順FS の絵 3 枚目(設計が指定した 3 場面)。入る時刻まで。勝ち負けは無い。 python -B step_fs_pics3.py"""
import importlib.util
import pickle
import step_fb_common as C
import step_fb_a as A
import step_fb2 as F
np, pd, read = C.np, C.pd, C.read
IDS = ["X0705", "X5012", "R1187"]


def main():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    from PIL import Image
    have = {f.name for f in font_manager.fontManager.ttflist}
    plt.rcParams["font.family"] = [f for f in ("Noto Sans CJK JP", "IPAGothic", "IPAexGothic", "WenQuanYi Zen Hei") if f in have] or ["sans-serif"]
    root = C.HERE.parents[1]; sp = importlib.util.spec_from_file_location("picture_gate", root / "scripts/picture_gate.py"); gate = importlib.util.module_from_spec(sp); sp.loader.exec_module(gate)
    d, _ = C.DN.load(); G = C.main_rows().set_index("id", drop=False); TF = C.tfs()
    Y = C.tab("step_fs_cols").set_index("id"); O = C.tab("step_ck_items").set_index("id"); D3 = C.tab("step_dn3_k33").set_index("id"); D4 = C.tab("step_dn3_k34").set_index("id")
    Q = pickle.loads((C.WORK.parent / "fs" / "q.pkl").read_bytes())
    at = lambda tf, t: int(np.searchsorted(d.end[tf], np.datetime64(t, "ns"), "left"))
    atr = lambda tf, n: float(d.X["atr"][tf][n - 1 - d.off.get(tf, 0)])
    fig = plt.figure(figsize=(14, 14), dpi=80)
    for k, i in enumerate(IDS):
        r = G.loc[i].to_dict(); T, s = C.when(r); E, sl, tp = (float(r[c]) for c in ("入る値段", "損切り", "利確"))
        pts, necks, lines, brk, extra = [], [], [], "", []
        if i == "X0705":
            q = Q[i]; tf = q["tf"]; pts = [(p, v) for p, v, _k in q["pts"]]; necks = [q["neck"]]; brk = q["brk"]; A_ = q["atr"]
            extra = [f"見た型 = 場面の首の型 二つの山({tf}足)。型の高さ {100 * q['depth'] * A_:.1f}pips = {q['depth']:.2f}ATR(ATR {100 * A_:.1f}pips)。2つの山の差 {100 * q['diff'] * A_:.1f}pips",
                     "K33 ○: 首を抜けて確かめ、崩れていない。K34 ×: 間 1.45ATR は 1.5ATR に少し足りない"]
        elif i == "X5012":
            p = A.one(d, r, TF[i] if TF[i] in ("M15", "M5") else "M15"); tf = p["tf"]; n = d.n_at(tf, T); up, dn = (p["ln"], p["other_ln"]) if s > 0 else (p["other_ln"], p["ln"])
            lines = [up, dn]; brk = p["brk_t"]; left = max(int(up[0]), int(dn[0])); H = float(read.v6h.at(up, left) - read.v6h.at(dn, left)); A_ = atr(tf, n)
            t3 = D3.loc[i]; pts = [(at(tf, t), float(d.arr[tf][1][at(tf, t)])) for t in t3.tri_pts.split("|")]; necks = [float(t3.tri_neck)]
            extra = [f"K33 ○ の根拠 = 上昇三角({tf}足)の下の線の抜け。型の高さ(2本がそろった所の幅) {100 * H:.1f}pips = {H / A_:.2f}ATR(ATR {100 * A_:.1f}pips)",
                     f"丸と紫は別の型 三つの山(○の根拠ではない・次の足待ち): 山の間の下げ {t3.tri_d1_pips}pips={t3.tri_d1_atr}ATR と {t3.tri_d2_pips}pips={t3.tri_d2_atr}ATR"]
        else:
            x = D4.loc[i]; tf = x.型の足; pts = [(at(tf, x.a_t), float(x.a_px)), (at(tf, x.b_t), float(x.b_px))]; necks = [float(x.首)]
            n = d.n_at(tf, T); A_ = atr(tf, n); after = np.flatnonzero(d.arr[tf][3][pts[-1][0] + 1:n] < necks[0]); brk = str(d.end[tf][pts[-1][0] + 1 + after[0]])[:16] if len(after) else ""
            extra = [f"見た型 = 二つの山({tf}足)。型の高さ {float(x.depth_pips):.1f}pips = {float(x.depth_atr):.2f}ATR(深さを足す前の K34 は ○)",
                     f"K34 ×: 間 {float(x.depth_atr):.2f}ATR は 1.5ATR に足りない。黒ひし形=首を最初に終値で割った足(K33 は次の足待ちで まだ)"]
        n = d.n_at(tf, T); first = min([p[0] for p in pts] + [int(ln[0]) for ln in lines]); lo = max(0, min(first - 20, n - 70))
        ax = fig.add_axes([.05, .685 - .32 * k, .84, .19]); op, h, l, c = (v[lo:n] for v in d.arr[tf]); ends = d.end[tf][lo:n]; N = n - lo; xs = np.arange(lo, n)
        assert ends[-1] <= T
        for j, (oo, hh, ll, cc) in enumerate(zip(op, h, l, c)):
            col = "#e0524a" if cc >= oo else "#3b6fd1"
            ax.plot([j, j], [ll, hh], color=col, lw=.8); ax.add_patch(plt.Rectangle((j - .32, min(oo, cc)), .64, max(abs(cc - oo), .002), color=col))
        ax.plot([p - lo for p, _v in pts], [v for _p, v in pts], "o", mfc="none", mec="#222", ms=12, mew=1.8)
        for v in necks: ax.axhline(v, color="#7b2fbf", lw=1.4); ax.text(0, v, f"首 {v:.3f}", color="#7b2fbf", fontsize=9, va="bottom")
        for ln in lines: ax.plot(range(N), np.where(xs >= int(ln[0]), read.v6h.at(ln, xs), np.nan), color="#b26b00", lw=1.4)
        if brk:
            i5 = at("M5", brk); b = d.n_at(tf, read.prev5(d, i5)) - lo if lines else at(tf, brk) - lo
            if 0 <= b <= N: ax.plot([b], [d.arr["M5"][3][i5] if lines else d.arr[tf][3][at(tf, brk)]], "D", mfc="none", mec="black", ms=12, mew=2)
        ys = list(l) + list(h) + [E]; pad = .14 * (max(ys) - min(ys)); y0, y1 = min(ys) - pad, max(ys) + pad
        for v, label, col in ((E, gate.entry_label(s, E, sl, tp), "black"), (sl, "損切り", "#c62828"), (tp, "利確", "#2e7d32")):
            if y0 <= v <= y1: ax.axhline(v, color=col, lw=.8, ls="--"); ax.text(N + 2, v, f"{label} {v:.3f}", color=col, va="bottom", fontsize=8)
            else: ax.text(N + 2, y1 if v > y1 else y0, f"{label} {v:.3f}(枠の外)", color=col, va="top" if v > y1 else "bottom", fontsize=8)
        ax.set_ylim(y0, y1); ax.set_xlim(-1, N * 1.18 + 3)
        ticks = sorted({int(v) for v in np.linspace(0, N - 1, 7)}); ax.set_xticks(ticks); ax.set_xticklabels([str(ends[v])[5:16].replace("T", " ") for v in ticks], fontsize=8)
        y = .685 - .32 * k
        fig.text(.01, y + .266, f"{i} {r['向き']}  " + "  ".join(f"{kk} 最初の表 {O.at[i, kk]} → 今 {Y.at[i, kk + '_main']}" for kk in ("K33", "K34", "K38")), fontsize=11)
        fig.text(.01, y + .248, extra[0], fontsize=10, color="#7b2fbf"); fig.text(.01, y + .231, extra[1], fontsize=9)
        fig.text(.01, y + .214, gate.headline(s, E, sl, tp) + f"   入る時刻 {str(T)[5:16].replace('T', ' ')}UTC(先は描かない)" + (f"   抜けた足 {brk[5:].replace('T', ' ')}" if brk else ""), fontsize=9)
    fig.text(.01, .987, "手順FS 03  丸=型の点 紫=首 茶=型の線 黒ひし形=抜けた足  実験・観測専用・入ってよいではない", fontsize=11)
    path = root / "docs/research/v7_scenes/step_fs/FS_03.png"
    fig.savefig(path); plt.close(fig); Image.open(path).convert("RGB").quantize(96).save(path, optimize=True)
    print(path.name, path.stat().st_size // 1000, "KB")


if __name__ == "__main__":
    main()
