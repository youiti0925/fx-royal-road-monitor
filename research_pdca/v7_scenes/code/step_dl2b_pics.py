"""実験。観測専用 / READY通知不可 / 売買未使用。手順DL2b: 三つの山・底が「はっきり」で主の K38_main が × の場面を全部絵にする(1枚6場面)。入る時刻までに閉じた足だけ。勝ち負けは描かない。
python -B code/step_dl2b_pics.py  -> docs/research/v7_scenes/step_dl2/DL2_TRI3_0n.png(同じ名前は上書きしない)"""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import picture_gate  # noqa: E402
sp = importlib.util.spec_from_file_location("dsc", HERE / "code/step_ds_cols.py"); C = importlib.util.module_from_spec(sp); sp.loader.exec_module(C)
np, pd = C.np, C.pd
OK, NG = "○", "×"
OUT = ROOT / "docs/research/v7_scenes/step_dl2"


def why_x(d, r, s):
    """K38_main が × の理由(1行)。"""
    if s.K38_kind == "首の型":
        u = C.DR_BU.neck_cols(d, dict(id=r["id"], time_utc=r["入る時刻_utc"][:16], side=r["向き"], tf=r["tf"], k38_name=r["bin"]))
        bad = (["型の山谷が一番外でない(左にもっと外がある)"] if u["neck_is_extreme"] != OK else []) + (["真ん中の頭が肩より出ていない"] if u["neck_head_out"] == NG else [])
        assert bad, (r["id"], u)
        return f"首の型「{r['bin']}」として調べて: " + "・".join(bad)
    if s.K38_kind == "型なし": return "型の名前が付かない(首の型=なし・線の型=なし)"
    if s.flag_back and float(s.flag_back) > 100: return f"{s.K38_name}の旗の戻りが柱の{s.flag_back}%(100%超は×)"
    return f"{s.K38_name}の線に触れた点が 上{s.K38_up_n}・下{s.K38_dn_n}(上下2点以上が要る)"


def main():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    from PIL import Image
    have = {f.name for f in font_manager.fontManager.ttflist}
    plt.rcParams["font.family"] = [f for f in ("Noto Sans CJK JP", "IPAGothic", "IPAexGothic", "WenQuanYi Zen Hei") if f in have] or ["sans-serif"]
    X = C.rd("step_dl2b_k38.csv.gz").fillna("")
    X = X[(~X.数える組.str.startswith("落ちた")) & (X.組 != "三角") & (X["K38_三つの型_はっきり"] == OK) & (X.K38_main != OK)]
    assert len(X) == 18
    ds = C.rd("step_ds_cols.csv.gz").set_index("id"); d, _d2 = C.DN.load(); R = {r["id"]: r for r in C.rows()}
    sp_ = importlib.util.spec_from_file_location("bu", HERE / "code/step_bu_neck.py"); C.DR_BU = importlib.util.module_from_spec(sp_); sp_.loader.exec_module(C.DR_BU)
    OUT.mkdir(parents=True, exist_ok=True); recs = X.to_dict("records"); seen = []
    for p in range(3):
        fig, axes = plt.subplots(2, 3, figsize=(21, 12), dpi=75)
        for ax, x in zip(axes.flat, recs[6 * p:6 * p + 6]):
            i = x["id"]; r = R[i]; tf = x["足_場"]; T = np.datetime64(r["入る時刻_utc"][:16], "ns"); sg = 1 if r["向き"] == "買い" else -1
            te = C.CG.triple(d, T, tf, -sg); assert te and te["name"] == x["K38_三つの型"] and te["extreme"] == OK and te["broke"], (i, te)
            why = why_x(d, dict(r, tf=r["tf"]), ds.loc[i])
            n = d.n_at(tf, T); end = d.end[tf]; assert end[n - 1] <= T
            a = max(0, te["pts"][0] - 30); op, hi, lo, cl = (v[a:n] for v in d.arr[tf])
            for j, (o, h, l, c) in enumerate(zip(op, hi, lo, cl)):
                col = "#e0524a" if c >= o else "#3b6fd1"
                ax.plot([j, j], [l, h], color=col, lw=.6); ax.add_patch(plt.Rectangle((j - .34, min(o, c)), .68, max(abs(c - o), .002), color=col))
            top = sg < 0; xe = len(op) - 1
            span = hi.max() - lo.min()
            for k, q in enumerate(te["pts"], 1):
                v = d.arr[tf][1 if top else 2][q]
                ax.annotate(str(k), (q - a, v), xytext=(0, 9 if top else -9), textcoords="offset points", ha="center", va="bottom" if top else "top", fontsize=13, fontweight="bold", color="#7b2fbf")
                ax.plot([q - a], [v], marker="v" if top else "^", color="#7b2fbf", ms=6, ls="none")
            ax.plot([te["pts"][0] - a, xe + 1], [te["neck_px"]] * 2, color="#b26b00", lw=1.4); ax.text(te["pts"][0] - a, te["neck_px"], f"首の線 {te['neck_px']:.3f}", color="#b26b00", fontsize=8, va="bottom" if top else "top")
            px, sl, tp = (float(r[k]) for k in ("入る値段", "損切り", "利確"))
            ax.plot([xe + 1], [px], marker="*", color="black", ms=12, ls="none")
            ys = [lo.min(), hi.max(), px, sl]; y0, y1 = min(ys) - .1 * span, max(ys) + .1 * span
            if y0 - .5 * span <= tp <= y1 + .5 * span: y0, y1 = min(y0, tp - .05 * span), max(y1, tp + .05 * span)
            for v, label, col in ((px, picture_gate.entry_label(sg, px, sl, tp), "black"), (sl, "損切り", "#c62828"), (tp, "利確", "#2e7d32")):
                if y0 <= v <= y1:
                    ax.axhline(v, color=col, lw=.8, ls="--"); ax.text(xe + 2, v, f"{label} {v:.3f}", color=col, va="bottom", fontsize=8)
                else:
                    ax.text(xe + 2, y1 if v > y1 else y0, f"{label} {v:.3f}(枠の外)", color=col, va="top" if v > y1 else "bottom", fontsize=8)
            ax.set_ylim(y0, y1); ax.set_xlim(-1, xe * 1.3 + 4)
            ticks = sorted({int(j) for j in np.linspace(0, xe, 4)}); ax.set_xticks(ticks); ax.set_xticklabels([str(end[a + j])[5:16].replace("T", " ") for j in ticks], fontsize=8); ax.tick_params(axis="y", labelsize=8)
            kind = "三つの山" if top else "三つの底"; foot = {"M5": "5分足", "M15": "15分足", "H1": "1時間足"}[tf]
            ax.set_title(f"{i}  {r['向き']}で入る  型を見る足: {foot}  {kind}・はっきり\nK38_main × : {why}\n{picture_gate.headline(sg, px, sl, tp)}  入る時刻 {str(T)[:16].replace('T', ' ')} UTC", fontsize=10)
            seen.append((i, te["name"], why))
        for ax in axes.flat[len(recs[6 * p:6 * p + 6]):]: ax.axis("off")
        fig.suptitle(f"DL2_TRI3_{p + 1:02d} 実験・観測専用・入ってよいではない  三つの山・底がはっきりで、主の K38 が × の場面(入る時刻より後は描かない。紫1〜3=三つの山/底、茶=首の線、★=入る値段)", fontsize=13)
        fig.tight_layout(rect=(0, 0, 1, .96))
        path = OUT / f"DL2_TRI3_{p + 1:02d}.png"; assert not path.exists(), path
        fig.savefig(path); plt.close(fig)
        Image.open(path).convert("RGB").quantize(96).save(path, optimize=True)
        print(path.name, path.stat().st_size // 1000, "KB")
    for s in seen: print(*s)


if __name__ == "__main__":
    main()
