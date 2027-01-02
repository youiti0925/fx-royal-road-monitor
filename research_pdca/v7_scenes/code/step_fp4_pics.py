"""実験。観測専用 / READY通知不可 / 売買未使用。手順FP4 の絵の下書き:D48 の種類ごとに 2 場面。5 分足に、場面の線の帯(K24)・K40 の根拠の帯・2 つの足・入る所。
損切りの線は描かない(見出しの損切り・利確の幅だけ picture_gate)。入る時刻より後の足と勝ち負けは描かない。同じ名前は上書きしない。
python3 -B code/step_fp4_pics.py [出すフォルダ]"""
import importlib.util, sys
from pathlib import Path
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(H / "code")); sys.path.insert(0, str(H.parents[1] / "scripts"))
import step_fr5_pics as P
import step_fr7_cols as R
import picture_gate as PG
np, rd, ns, plt = P.np, P.rd, P.ns, P.plt
NAMES = ("K40が後・5分足", "K40が後・15分足がK24の足を含む", "K40が後・後の15分足", "K40が前")


def main(out):
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    E = R.env(); C = E["C"]; d = C["d"]; b = E["J"].b5; e5 = d.end["M5"]
    s = importlib.util.spec_from_file_location("sw", H / "code/step_ck_swap.py"); SW = importlib.util.module_from_spec(s); s.loader.exec_module(SW)
    D = rd("step_fp4_d48.csv.gz").set_index("id"); W = rd(f"{SW.WK}.csv.gz").set_index("id"); G = rd(f"{SW.GB}.csv.gz").set_index("id"); M = C["M"].set_index("id")
    # 主の行を先に。種類ごとに id の順で 2 つ
    pick = [i for k in NAMES for i in sorted(D.index[D.D48_型 == k], key=lambda i: (M.at[i, "組_合わせ"] != "主", i))[:2]]
    for num, i in enumerate(pick, 1):
        name = out / f"FP4_{num:02d}_v2.png"; assert not name.exists(), f"上書きしない: {name}"
        p = R.core(E, i); w, g, r = W.loc[i], G.loc[i], M.loc[i]; ix = lambda t: int(np.searchsorted(e5, ns(t)))
        T = ns(r["入る時刻_utc"][:16]); n = int((e5 <= T).sum()); j24, j40 = ix(w["K24_時刻"][:16]), ix(g["K40_足の時刻"][:16])
        jd = lambda j: int(np.searchsorted(e5, b["end"][j])); st = jd(p["runs"][-1][0]) if p["runs"] else j24
        a = max(min(st, j24, j40) - 36, 0); m15 = g["K40_足の分足"] == "15分足"
        lo, hi = float(g["K40_帯_下"]), float(g["K40_帯_上"])
        fig, ax = plt.subplots(figsize=(13, 7))
        P.base(C, ax, i, a, n)
        js = [j for j in range(p["brk"], p["n"]) if a <= jd(j) < n]; lv = [p["line"](j) for j in js]
        ax.fill_between([jd(j) - a for j in js], [v - p["w"] for v in lv], [v + p["w"] for v in lv], color="#f59e0b", alpha=.22, label="K24 の帯(場面の線)")
        ax.axhspan(lo - .03, hi + .03, color="#a855f7", alpha=.10, label=f"K40 の届く幅(帯の前後 3 pips)"); ax.axhspan(lo, max(hi, lo + .004), color="#7c3aed", alpha=.45, label=f"K40 の帯 {g['K40_帯の名前']}")
        if m15: ax.axvspan(j40 - a - 2.5, j40 - a + .5, color="#1d4ed8", alpha=.13, label="K40 の 15 分足の幅")
        P.box(ax, d, j24, a, "#b45309", "K24 の足", up=False)
        if m15:                                  # 15 分足は 5 分足 3 本をまとめた枠にする
            h40, l40 = float(d.arr["M5"][1][j40 - 2:j40 + 1].max()), float(d.arr["M5"][2][j40 - 2:j40 + 1].min())
            ax.add_patch(plt.Rectangle((j40 - a - 2.6, l40), 3.2, h40 - l40, fill=False, ec="#1d4ed8", lw=2, zorder=5))
            ax.annotate("K40 の足(15分足)", (j40 - a - 1, h40), xytext=(-40, 22), textcoords="offset points", color="#1d4ed8", fontsize=9, arrowprops=dict(arrowstyle="->", color="#1d4ed8"))
        else:
            P.box(ax, d, j40, a, "#1d4ed8", "K40 の足", up=True)
        ax.legend(loc="upper left", fontsize=8)
        x = D.loc[i]; head = "" if r["損切り"] == "" else "\n" + PG.headline(1 if r["向き"] == "買い" else -1, float(r["入る値段"]), float(r["損切り"]), float(r["利確"]))
        ax.set_title(f"{i}({r['組_合わせ']}・{r['向き']})入る {r['入る時刻_utc'][:16].replace('T', ' ')} UTC  実験・観測専用(下の文の時刻は日本時間、横軸は UTC)  K40 の帯の幅 {100 * (hi - lo):.1f} pips\n{x['D48_型']}\n"
                     f"K24: {x['D48_K24']}\nK40: {x['D48_K40']}" + head, fontsize=8.5, loc="left")
        fig.tight_layout(); fig.savefig(name, dpi=85); plt.close(fig); print(name, i, x["D48_型"], name.stat().st_size // 1000, "KB")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else H.parents[1] / "docs/research/v7_scenes/step_fp4")
