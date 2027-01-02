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


def k41(out):
    """FR7_05〜08: K41 が fr6 から替わった場面(○→× 2・×→○ 2。FINAL32 は使わない。X2925 は gb4 の決め 65・66 で替わった行)。"""
    import hashlib, re
    out = Path(out); E = R.env(); C = E["C"]; d = C["d"]; b = E["J"].b5; e5 = d.end["M5"]
    X = rd("step_fr7_cols.csv.gz").set_index("id"); O = rd("step_fr6_cols.csv.gz").set_index("id")
    K = {n: R.k40(f"step_{n}_cols.csv.gz") for n in ("gb2", "gb4")}
    ban = set(re.findall(r"(?:BL|R|X)\d{4}", (H / "FINAL32.md").read_text(encoding="utf-8")))
    order = sorted((i for i in X.index if i not in ban and X.at[i, "形"] == "e2" and X.at[i, "組"] != "比べる" and X.at[i, "K41"] != O.at[i, "K41"]),
                   key=lambda i: (i != "X2925", X.at[i, "組"] != "主", hashlib.sha256(i.encode()).hexdigest()))
    rows = [i for i in order if X.at[i, "K41"] == "×"][:2] + [i for i in order if X.at[i, "K41"] == "○"][:2]
    for num, i in enumerate(rows, 5):
        name = out / f"FR7_{num:02d}.png"; assert not name.exists(), f"上書きしない: {name}"
        p = R.core(E, i); x, o = X.loc[i], O.loc[i]; jd = lambda j: int(np.searchsorted(e5, b["end"][j])); brk, n = jd(p["brk"]), jd(p["n"] - 1) + 1; a = max(brk - 24, 0)
        fig, ax = plt.subplots(figsize=(16, 8.5)); P.base(C, ax, i, a, n); lv = [p["line"](j) for j in range(p["brk"], p["n"])]
        ax.fill_between(range(brk - a, brk - a + len(lv)), [v - p["w"] for v in lv], [v + p["w"] for v in lv], color="#a855f7", alpha=.18)
        P.box(ax, d, brk, a, "#b91c1c", "抜け始め", up=p["sg"] > 0)
        for s0, s1 in p["runs"]: ax.axvspan(jd(s0) - a - .5, jd(s1) - a + .5, color="#f59e0b", alpha=.25)
        def bar(t, mins, col, word, up):
            end = int(np.searchsorted(e5, ns(t))); k0 = max(int(np.searchsorted(e5, ns(t) - np.timedelta64(mins, "m"), "right")), a)
            lo, hi = float(d.arr["M5"][2][k0:end + 1].min()), float(d.arr["M5"][1][k0:end + 1].max()); y0, y1 = ax.get_ylim(); pad = (y1 - y0) * (.012 if up else .004)
            ax.add_patch(plt.Rectangle((k0 - a - .55, lo - pad), end - k0 + 1.1, hi - lo + 2 * pad, fill=False, ec=col, lw=2, zorder=6))
            ax.annotate(word, (end - a, hi + pad if up else lo - pad), xytext=(-90, 34 if up else -40), textcoords="offset points", color=col, fontsize=9, fontweight="bold", arrowprops=dict(arrowstyle="->", color=col))
        why = []
        for tab, row, col, word, up in (("gb2", o, "#6b7280", "前に見た足", True), ("gb4", x, "#1d4ed8", "今見た足", False)):
            g = K[tab].loc[i]; mins = 15 if row["K41_足の時刻"] and row["K41_足の時刻"] == g["足の時刻"] and g["足の分足"] == "15分足" else 5
            if row["K41_足の時刻"]: bar(row["K41_足の時刻"], mins, col, f"{word}({mins}分足 {row['K41_name']})", up)
            why.append(f"{'前' if tab == 'gb2' else '今'}: 三角・帯の反転の足(K40)={g['K40_side']} {g['足の時刻'][11:]} {g['足の分足']} / {row['K41_理由']}")
        r = C["M"].set_index("id").loc[i]; st = "" if r["損切り"] == "" else "\n" + PG.headline(p["sg"], float(r["入る値段"]), float(r["損切り"]), float(r["利確"]))
        ax.set_title(f"{i}({x['組']}・{x['向き']})  足の型(K41) 前 {o['K41']} → 今 {x['K41']}  入る {x['入る時刻_utc'].replace('T', ' ')} UTC(実験・観測専用。時刻は UTC)\n" + "\n".join(why) + st, fontsize=10, loc="left")
        fig.tight_layout(); fig.savefig(name, dpi=100); plt.close(fig); print(name, i, o["K41"], x["K41"])
    print("替わった行(比べる以外・線・FINAL32 を除く)", len(order), {v: sum(X.at[i, "K41"] == v for i in order) for v in "○×"})


if __name__ == "__main__":
    k41(sys.argv[1]) if sys.argv[2:] == ["k41"] else main(sys.argv[1])
