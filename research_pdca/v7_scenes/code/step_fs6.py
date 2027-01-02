"""実験。観測専用 / READY通知不可 / 売買未使用。手順FS6: K38 の形の決まりで × の行は K33 も ×(首・三つ・線の 3 種類で同じ)。step_fs5_cols は変えない。勝ち負けは読まない。
python -B step_fs6.py table | pics"""
import collections
import gzip
import pickle
import sys
import step_fs4 as S4
C, S2, F7, np, pd, read = S4.C, S4.S2, S4.F7, S4.np, S4.pd, S4.read
OK, NG, NA, WAIT = S4.OK, S4.NG, S4.NA, S4.WAIT
AX = ["軸_型の値段", "軸_型_距離pips", "軸_型の近さ"]


def brk_fill(Z):
    """線の「抜け失敗」で抜けた時刻が空の文に時刻を入れる(答えは変えない)。抜けの読みは K33 と同じ state。"""
    c, old, _Y = S4.inputs(); d, G = c["d"], c["G"]; n = 0
    for x in Z.index[Z.K33_理由.str.contains("抜け失敗( に", regex=False)]:
        i = Z.at[x, "id"]; r = G.loc[i].to_dict(); T, s = C.when(r); t, _rule = S4.pick(d, r, c, old[i]); assert t["kind"] == "線"; tf = t["tf"]
        if r["形"] == "e2":
            e = S4.F7.A.one(d, dict(r, 向き="買い" if s > 0 else "売り"), tf)
        else:
            D, bl, _cf = F7.TRI["v"]; y = bl.loc[i[:-3] if r["形"] == "c_cf" else i]; ln = D.line(d, y, "upper" if s > 0 else "lower")
            e = read.state_of(d, T, y.tf, ln, s, int(ln[2]) + read.WING[y.tf] + 1)
        assert e["state"] == "抜け失敗" and e["brk_t"] and e["brk_t"] <= str(T)[:16], (i, e["state"], e["brk_t"])
        Z.at[x, "K33_理由"] = Z.at[x, "K33_理由"].replace("抜け失敗( に", f"抜け失敗({S4.hm(e['brk_t'])} に"); n += 1
    print("抜け失敗の時刻を入れた", n, "残り", int(Z.K33_理由.str.contains("抜け失敗( に", regex=False).sum()))


def table():
    P = C.tab("step_fs5_cols"); Z = P.copy(); Z["K33_形を先に見る前"] = P.K33_main
    m = (P.K38_main == NG) & P.K38_理由.str.contains("形の決まり", regex=False)
    Z.loc[m, "K33_理由"] = P.K38_理由[m].str.replace("形の決まり", "形がはっきりしない", regex=False)
    ch = m & P.K33_main.isin([OK, WAIT])
    Z.loc[m, "K33_main"] = NG; Z.loc[m, "K33_根拠"] = ""
    for c in AX: Z.loc[Z.K33_main != OK, c] = NA
    brk_fill(Z)
    (C.TAB / "step_fs6_cols.csv.gz").write_bytes(gzip.compress(("# 実験。観測専用 / 売買未使用。手順FS6(code/step_fs6.py)。K38 の形の決まりで × の行は K33 も ×。勝ち負けは無い。\n" + Z.to_csv(index=False)).encode(), mtime=0))
    G = S2.ctx()["G"]["組_合わせ"].reindex(Z.id).to_numpy(); cnt = np.isin(G, ["主", "重ね"])
    print("K33 が変わった", int(ch.sum()), (P.K33_main[ch] + "→×").value_counts().to_dict(), "主", P.K33_main[ch & (G == "主")].value_counts().to_dict(), "重ね", P.K33_main[ch & (G == "重ね")].value_counts().to_dict(),
          "旗の戻り", int((ch & P.K38_理由.str.contains("戻りが")).sum()))
    print("ほかの列の違い", {c: int((P[c] != Z[c]).sum()) for c in P.columns if (P[c] != Z[c]).any()}, "列の数", len(Z.columns))
    print("K33 ○/まだ かつ K38 ×", int((Z.K33_main.isin([OK, WAIT]) & (Z.K38_main == NG)).sum()))
    w = Z[(Z.K33_main == NG) & (Z.K38_main == OK)]
    def cat(t):
        for k in ("抜け失敗", "逆の型", "崩れ", "三角が終わった", "交わった", "形がはっきりしない"):
            if k in t: return k
        return "ほか:" + t.split("。", 1)[-1][:30]
    print("K33× かつ K38○", len(w), collections.Counter(cat(t) for t in w.K33_理由))
    print("K33 値", Z.K33_main.value_counts().to_dict())


def pics():
    import importlib.util
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    from PIL import Image
    have = {f.name for f in font_manager.fontManager.ttflist}
    plt.rcParams["font.family"] = [f for f in ("Noto Sans CJK JP", "IPAGothic", "IPAexGothic", "WenQuanYi Zen Hei") if f in have] or ["sans-serif"]
    root = C.HERE.parents[1]
    sp = importlib.util.spec_from_file_location("picture_gate", root / "scripts/picture_gate.py"); gate = importlib.util.module_from_spec(sp); sp.loader.exec_module(gate)
    c, old, _Y = S4.inputs(); d, G = c["d"], c["G"]; Z = C.tab("step_fs6_cols").set_index("id"); DS = S2.DS
    rng = np.random.RandomState(1013); main = [str(i) for i in rng.permutation([i for i in Z.index if G.at[i, "組_合わせ"] == "主"])]
    def pool(v): return [i for i in main if Z.K33_形を先に見る前[i] == v and Z.K33_main[i] == NG and "本がそろった後の点が" in Z.K33_理由[i]]
    def triangle(i): return "三角" in Z.K33_理由[i].split("(")[0]
    ids = [i for i in pool(OK) if triangle(i)][:3] + [i for i in pool(WAIT) if triangle(i)][:1]
    fig = plt.figure(figsize=(14, 16), dpi=80)
    for k, i in enumerate(ids):
        r = G.loc[i].to_dict(); T, s = C.when(r); E, sl, tp = (float(r[x]) for x in ("入る値段", "損切り", "利確")); t, _rule = S4.pick(d, r, c, old[i])
        assert t["kind"] == "線"; tf = t["tf"]
        rr = dict(id=i, src="三角の行" if t["tri"] else "線の型", pattern_name=t["name"], name=t["name"], bin="なし", tf=tf, tri=t["tri"], 入る時刻_utc=r["入る時刻_utc"])
        q = DS.loose(d, rr); n = d.n_at(tf, T); first = min(min(u + a) for u, a in zip(q["used"], q["extra"]) if u + a)
        lo = max(0, first - 12); bottom = .745 - .24 * k; ax = fig.add_axes([.05, bottom, .84, .15])
        op, h, l, cl = (v[lo:n] for v in d.arr[tf]); ends = d.end[tf][lo:n]; N = n - lo; xs = np.arange(lo, n); assert ends[-1] <= T
        for j, (oo, hh, ll, cc) in enumerate(zip(op, h, l, cl)):
            col = "#e0524a" if cc >= oo else "#3b6fd1"
            ax.plot([j, j], [ll, hh], color=col, lw=.8); ax.add_patch(plt.Rectangle((j - .32, min(oo, cc)), .64, max(abs(cc - oo), .002), color=col))
        for ln in (q["U"], q["Dn"]): ax.plot(range(N), np.where(xs >= int(ln[0]), read.v6h.at(ln, xs), np.nan), color="#b26b00", lw=1.3)
        cnts = []
        for u, a, px, mark, off in ((q["used"][0], q["extra"][0], d.arr[tf][1], "上", 1), (q["used"][1], q["extra"][1], d.arr[tf][2], "下", -1)):
            num = 0
            for p in sorted(u + a):
                if p < lo: continue
                if p >= q["start"]:
                    num += 1; ax.plot(p - lo, px[p], "o", color="#111", ms=9)
                    ax.annotate(f"{mark}{num}", (p - lo, px[p]), xytext=(0, 9 * off), textcoords="offset points", ha="center", va="center", fontsize=9, fontweight="bold")
                else: ax.plot(p - lo, px[p], "o", mfc="none", mec="#999", ms=9, mew=1.4)
            cnts.append(num)
        assert cnts == [q["up_n"], q["dn_n"]], (i, cnts, q["up_n"], q["dn_n"])
        ax.axvline(q["start"] - lo, color="#555", lw=1, ls=":")
        ys = list(l) + list(h) + [E]; pad = .14 * (max(ys) - min(ys)); y0, y1 = min(ys) - pad, max(ys) + pad
        for val, label_, col in ((E, gate.entry_label(s, E, sl, tp), "black"), (sl, "損切り", "#c62828"), (tp, "利確", "#2e7d32")):
            if y0 <= val <= y1: ax.axhline(val, color=col, lw=.8, ls="--"); ax.text(N + 2, val, f"{label_} {val:.3f}", color=col, va="bottom", fontsize=8)
            else: ax.text(N + 2, y1 if val > y1 else y0, f"{label_} {val:.3f}(枠の外)", color=col, va="top" if val > y1 else "bottom", fontsize=8)
        ax.set_ylim(y0, y1); ax.set_xlim(-1, N * 1.18 + 3)
        ticks = sorted({int(v) for v in np.linspace(0, N - 1, 7)}); ax.set_xticks(ticks); ax.set_xticklabels([str(ends[v])[5:16].replace("T", " ") for v in ticks], fontsize=8)
        top = bottom + .15
        fig.text(.01, top + .048, f"{i} {r['向き']}  {t['name']}({tf}足)  K33 {Z.K33_形を先に見る前[i]}→×  そろった後の点: 上 {cnts[0]}・下 {cnts[1]}(両方 2 以上が要る)", fontsize=11)
        fig.text(.01, top + .030, "黒丸=2本がそろった後(点線より右)の点を数える。白丸=そろう前の点(数えない)。右端が入る足。", fontsize=9)
        fig.text(.01, top + .012, gate.headline(s, E, sl, tp) + f"   入る時刻 {str(T)[5:16].replace('T', ' ')}UTC(先は描かない)", fontsize=9)
    fig.text(.01, .99, "手順FS6 絵 8  茶=型の上下の線  実験・観測専用・入ってよいではない", fontsize=11)
    path = root / "docs/research/v7_scenes/step_fs/FS_08.png"; assert not path.exists(), path
    fig.savefig(path); plt.close(fig); Image.open(path).convert("RGB").quantize(96).save(path, optimize=True)
    print(path.name, path.stat().st_size // 1000, "KB", ids)


if __name__ == "__main__":
    {"table": table, "pics": pics}[sys.argv[1]]()
