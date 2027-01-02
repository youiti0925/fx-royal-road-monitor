"""実験。観測専用 / READY通知不可 / 売買未使用。手順FR7 の絵(決め 64): ○→まだ 2、○→× 1、○ のまま 1。5 分足・線・帯・確かめた足・離れた足・戻りの始まり・反転の足・入る所。
損切りの線は描かない(見出しの損切り・利確の幅だけ picture_gate)。入る時刻より後の足は描かない。勝ち負けは読まない。python3 -B code/step_fr7_pics.py 出すフォルダ"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(H / "code")); sys.path.insert(0, str(H.parents[1] / "scripts"))
import step_fr5_pics as P
import step_fr7_cols as R
import picture_gate as PG
np, rd, ns, plt = P.np, P.rd, P.ns, P.plt
ROWS = (("R0101", "○→まだ"), ("X3407", "○→まだ"), ("X2673", "○→×"), ("X0097", "○のまま"))


def main(out):
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    E = R.env(); C = E["C"]; d = C["d"]; b = E["J"].b5; e5 = d.end["M5"]
    X = rd("step_fr7_cols.csv.gz").set_index("id"); O = rd("step_fr6_cols.csv.gz").set_index("id")
    for num, (i, word) in enumerate(ROWS, 1):
        name = out / f"FR7_{num:02d}.png"; assert not name.exists(), f"上書きしない: {name}"
        p = R.core(E, i); x, o = X.loc[i], O.loc[i]; ix = lambda t: int(np.searchsorted(e5, ns(t)))
        jd = lambda j: int(np.searchsorted(e5, b["end"][j])); brk, n = jd(p["brk"]), jd(p["n"] - 1) + 1; a = max(brk - 24, 0)
        fig, ax = plt.subplots(figsize=(16, 8.5))
        P.base(C, ax, i, a, n); lv = [p["line"](j) for j in range(p["brk"], p["n"])]
        ax.fill_between(range(brk - a, brk - a + len(lv)), [v - p["w"] for v in lv], [v + p["w"] for v in lv], color="#a855f7", alpha=.18)
        P.box(ax, d, brk, a, "#b91c1c", "抜け始め", up=p["sg"] > 0)
        if p["ok"]: P.box(ax, d, ix(x["確かめた足"]), a, "#15803d", "確かめた足", up=p["sg"] < 0)
        if x["離れた足"]: P.box(ax, d, ix(x["離れた足"]), a, "#0e7490", "離れた足", up=p["sg"] > 0)
        if o["戻りの始まり"] and o["戻りの始まり"] != x["戻りの始まり"]:
            k = ix(o["戻りの始まり"]) - a; ax.axvline(k, color="#6b7280", ls=":", lw=2); ax.text(k, ax.get_ylim()[0], " 前の数え方の戻りの始まり", color="#4b5563", fontsize=9, va="bottom")
        for m, (s0, s1) in enumerate(p["runs"]):
            ax.axvspan(jd(s0) - a - .5, jd(s1) - a + .5, color="#f59e0b", alpha=.25)
            ax.text(jd(s0) - a, ax.get_ylim()[1], f"戻り{m + 1}" + ("(始まり)" if m == len(p["runs"]) - 1 else ""), color="#b45309", fontsize=9, va="top")
        if x["K24_時刻"]: P.box(ax, d, ix(x["K24_時刻"]), a, "#1d4ed8", "反転の足", up=p["sg"] < 0)
        r = C["M"].set_index("id").loc[i]
        st = "" if r["損切り"] == "" else "\n" + PG.headline(p["sg"], float(r["入る値段"]), float(r["損切り"]), float(r["利確"]))
        ax.set_title(f"{i}({x['組']}・{x['向き']}){word}  入る {x['入る時刻_utc'].replace('T', ' ')} UTC(実験・観測専用)\n"
                     f"帯へ戻って反転(K24) 前 {o['K24']} → 今 {x['K24']}   戻りの回数と深さ(K43) 前 {o['K43']} → 今 {x['K43']}   紫=線の帯 ±{x['帯の幅_pips']} pips、橙=帯へ戻った足\n"
                     f"{x['K24_理由']}\n{x['K43_理由']}" + st, fontsize=10, loc="left")
        fig.tight_layout(); fig.savefig(name, dpi=100); plt.close(fig); print(name)


if __name__ == "__main__":
    main(sys.argv[1])
