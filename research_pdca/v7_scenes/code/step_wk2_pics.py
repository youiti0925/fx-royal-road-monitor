"""実験。観測専用 / READY通知不可 / 売買未使用。決め 76 で答えが替わる主から 6 場面の絵。入る時刻までに閉じた足だけ。注文の値段の線は描かない。勝ち負けは読まない。
python3 -B code/step_wk2_pics.py 出力の道(同じ名前は上書きしない)"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(H / "code"))
import step_wk2 as R
np, pd, rd, ns = R.np, R.pd, R.rd, R.ns
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
fam = next((f.name for f in fm.fontManager.ttflist if any(k in f.name for k in ("Noto Sans CJK", "Noto Sans JP", "IPAGothic", "IPAexGothic", "WenQuanYi"))), None)
assert fam; plt.rcParams["font.family"] = fam; plt.rcParams["axes.unicode_minus"] = False


def main(out):
    out = Path(out); assert not out.exists(), f"上書きしない: {out}"; out.parent.mkdir(parents=True, exist_ok=True)
    U = R.L("wk2_fu", "step_fu_cut.py"); M = U.jrd("step_dw7_main.csv.gz"); Fh = U.jrd("step_fh_index.csv")
    ban = set(Fh[Fh["伏せ"] == "○"]["id"]) | set(__import__("re").findall(r"\b(?:BL|R|X)\d{4}\b", (H / "FINAL32.md").read_text())); ban = {b.replace("_cf", "") for b in ban}
    X = rd(str(R.OUT)).set_index("id"); O = rd("step_wk1_cols.csv.gz").set_index("id")
    order = sorted((i for i in X.index if X.at[i, "組"] == "主" and i.replace("_cf", "") not in ban), key=lambda i: R.hashlib.sha256(i.encode()).hexdigest())
    ag = [i for i in order if X.at[i, "逆向きの足"] != O.at[i, "逆向きの足"]][:2]
    k41 = [i for i in order if X.at[i, "K41"] != O.at[i, "K41"] and i not in ag]
    pick = ([i for i in k41 if X.at[i, "向き"] == "売り"][:2] + [i for i in k41 if X.at[i, "向き"] == "買い"][:2])
    pick += [i for i in k41 if i not in pick][: 6 - len(ag) - len(pick)]; pick += ag
    print("選んだ", pick)
    E = R.env(); d = E["V"]; e = d.end["M5"]; o, h, l, c = (d.arr["M5"][q] for q in range(4))
    fig, axes = plt.subplots(3, 2, figsize=(18, 15))
    for ax, i in zip(axes.flat, pick):
        x, w = X.loc[i], O.loc[i]; sg = 1 if x.向き == "買い" else -1; T = ns(x.入る時刻_utc); n = int((e <= T).sum())
        marks = []
        if x.K41 != w.K41:
            # 前の決まりが数えていた足と、今の決まりが見る足
            if w.K41_足の時刻: marks.append((w.K41_足の時刻, f"前は数えた:{w.K41_name}", "#b45309"))
            title = f"K41 前 {w.K41} → 今 {x.K41}"
        else: title = f"逆向きの足 前 {w.逆向きの足} → 今 {x.逆向きの足}"; marks.append((str(e[n - 1])[:16], "入る直前の足", "#b45309"))
        first = n - 1
        for t, *_ in marks: first = min(first, int(np.searchsorted(e, ns(t))))
        a = max(first - 20, 0)
        for k in range(a, n):
            col = "#15803d" if c[k] >= o[k] else "#b91c1c"; ax.plot([k - a] * 2, [l[k], h[k]], color=col, lw=1)
            ax.add_patch(plt.Rectangle((k - a - .35, min(o[k], c[k])), .7, abs(c[k] - o[k]) or .002, color=col))
        line = R.F.line_for(E, i, sg); vals = [line(k) for k in []]
        bi = E["J"].b5["end"]; lv = [line(int(np.searchsorted(bi, e[k]))) for k in range(a, n)]; br = E["br"]; wd = R.F7.F5.band(E["C"], "M5" if br.at[i, "線の種類"] == "水平" else br.at[i, "線の足"], T)
        ax.plot(range(n - a), lv, color="#7c3aed", lw=1.6); ax.fill_between(range(n - a), [v - wd for v in lv], [v + wd for v in lv], color="#a855f7", alpha=.15)
        lo, hi = float(l[a:n].min()), float(h[a:n].max()); pad = (hi - lo) * .22 + .01; ax.set_ylim(lo - pad, hi + pad); ax.set_xlim(-1, n - a + 2)
        notes = []
        for t, lab, col in marks:
            k = int(np.searchsorted(e, ns(t))); 
            if str(e[k])[:16] != t: continue
            ax.add_patch(plt.Rectangle((k - a - .6, l[k] - pad * .08), 1.2, h[k] - l[k] + pad * .16, fill=False, ec=col, lw=2.2))
            A = float(d.X["atr"]["M5"][k]); lw_ = R.wick(o[k], h[k], l[k], c[k], 1) / 100; uw_ = R.wick(o[k], h[k], l[k], c[k], -1) / 100
            notes.append(f"{lab}(橙の枠 {pd.Timestamp(e[k] + np.timedelta64(9, 'h')):%H:%M}):下ひげ {lw_:.1f} / 実体 {abs(c[k] - o[k]) * 100:.1f} / 上ひげ {uw_:.1f} pips、普段の値幅 {A * 100:.1f}")
        ticks = list(range(0, n - a, max((n - a) // 6, 1))); ax.set_xticks(ticks); ax.set_xticklabels([f"{pd.Timestamp(e[a + k] + np.timedelta64(9, 'h')):%H:%M}" for k in ticks], fontsize=8)
        why = x.K41_理由 if x.K41 != w.K41 else x.逆向きの足_理由
        ax.set_title(f"{i}({x.向き}) {title}  入る {pd.Timestamp(T + np.timedelta64(9, 'h')):%Y-%m-%d %H:%M} 日本時間\n" + "\n".join(notes) + f"\n今: {why[:90]}", fontsize=9, loc="left")
    fig.suptitle("決め 76:片側の長いひげを 1 つの形に(実験・観測専用。5 分足、入る時刻まで。緑=上げ・赤=下げ。紫=場面の線と帯)", fontsize=13)
    fig.tight_layout(); fig.savefig(out, dpi=90); print(out)


if __name__ == "__main__":
    main(sys.argv[1])
