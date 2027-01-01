"""実験。観測専用 / READY通知不可 / 売買未使用。K13 の「使った山谷を絵に描く」。6 場面、6 つの足ごとに、今の列が使った確定した山 2 つ・谷 2 つに印。
山谷は v7_items/code/items.py k13 と同じ confirmed() の後ろ 2 つ。足は入る時刻までに閉じた物だけ。勝ち負けは描かない。python -B step_cz_k13pics.py"""
import importlib.util
import re
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"


def _load(n, p):
    sp = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


sys.path.insert(0, str(HERE.parents[1] / "scripts"))
for v in ("v7_reading", "v6", "v5"): sys.path.insert(0, str(HERE.parent / v / "code"))
import picture_gate as PG
P = _load("czk13_p", HERE / "code/step_cz_pics.py"); plt = P.plt
D = _load("czk13_db", HERE / "code/step_db_tri.py"); I = _load("czk13_it", HERE.parent / "v7_items/code/items.py")
np, pd, read = D.np, D.pd, I.read


def main():
    rd = lambda f: pd.read_csv(TAB / f, comment="#", dtype=str, keep_default_na=False)
    ban = set(re.findall(r"\b(?:X\d{4}|R\d{4}|BL\d{4})\b", (HERE / "FINAL32.md").read_text(encoding="utf-8"))) | set(pd.read_csv(TAB / "step_dd_blind_key_after.csv", usecols=["id"]).id)
    m = rd("step_cm_trades.csv.gz").set_index("id"); pool = sorted(i for i in m.index[m.数える組 == "主"] if i not in ban)
    ids = [str(i) for i in np.random.RandomState(20270103).choice(pool, 6, replace=False)]
    m1, c, d = D.A.load(); assert str(m1.t.max()) < "2024-02-01"
    out = HERE.parents[1] / "docs/research/v7_scenes/step_cz"
    for i in ids:
        x = m.loc[i]; T = np.datetime64(x.入る時刻_utc[:16], "ns"); R = read.read_data(d, T)
        fig, axs = plt.subplots(3, 2, figsize=(14, 11))
        for ax, t in zip(axs.ravel(), read.TFS):
            n = d.n_at(t, T); H, L = I.confirmed(d, t, True, n)[-2:], I.confirmed(d, t, False, n)[-2:]
            o, h, l, cl = (d.arr[t][k] for k in range(4)); a = max(0, min(list(H) + list(L) + [n - 60]) - 5)
            for k in range(a, n):
                col = "#c0392b" if cl[k] >= o[k] else "#1a5fb4"; q = k - a
                ax.vlines(q, l[k], h[k], color=col, lw=.6); ax.vlines(q, min(o[k], cl[k]), max(o[k], cl[k]) + 1e-4, color=col, lw=max(.8, min(5, 300 / (n - a))))
            lo, hi = l[a:n].min(), h[a:n].max(); pad = (hi - lo) * .14; ax.set_ylim(lo - pad, hi + pad)
            for idx, arr, mk, dy, nm in ((H, h, "v", 1, "山"), (L, l, "^", -1, "谷")):
                for num, k in enumerate(idx, 1):
                    ax.plot(k - a, arr[k] + dy * pad * .3, mk, color="#000" if dy > 0 else "#8e24aa", ms=7)
                    ax.annotate(f"{nm}{num} {arr[k]:.3f}", (k - a, arr[k] + dy * pad * .3), xytext=(-3 if num == 1 else 3, 5 * dy), textcoords="offset points", ha="right" if num == 1 else "left", va="bottom" if dy > 0 else "top", fontsize=8)
            enough = len(H) == 2 and len(L) == 2
            ax.set_title(f"{I.TFJ[t]}  {I.shape_word(R, t) if enough else '確定した山谷が2つ無い'}(山1→山2、谷1→谷2)", fontsize=10, loc="left")
            ax.set_xticks([0, n - a - 1]); ax.set_xticklabels([str(d.end[t][a])[:16].replace("T", " "), str(d.end[t][n - 1])[:16].replace("T", " ")], fontsize=7); ax.grid(alpha=.15)
        y = lambda v: float(v) if v not in ("", None) else None
        head = PG.headline(1 if x.向き == "買い" else -1, y(x.入る値段), y(x.損切り), y(x.利確))
        head = head if isinstance(head, str) else str(head[0])
        fig.suptitle(f"実験・観測専用・入ってよいではない  K13 で使った山谷  {i} {x.向き}  入る時刻 {x.入る時刻_utc[:16].replace('T', ' ')}(UTC)。足は入る前に閉じた物だけ\n{head}", fontsize=11)
        fig.tight_layout(rect=(0, 0, 1, .95)); p = out / f"K13_{i}.png"
        for dpi in (100, 85, 70):
            fig.savefig(p, dpi=dpi)
            if p.stat().st_size <= 300000: break
        plt.close(fig); print(p, p.stat().st_size)


if __name__ == "__main__":
    main()
