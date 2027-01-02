"""実験。観測専用 / READY通知不可 / 売買未使用。手順DD の続きの絵(隠した時点の後)。私の答えを書いた後に開く物。
48場面(tables/step_dd_blind_key_after.csv)を 8 場面ずつ 6 枚。勝ち負けの合計・割合は出さない。
先に着いた方: 隠した時点の後の1分足で、利確・損切り・隠した時点の値段から損切り幅1個分の得/戻り の4本のうち最初に着いた物。
絵は 5分足(出る側の値段)。隠した時点の24本前から、着いた足の12本後まで(隠した時点より後は 96 本で切る)。
python -B step_dd_after.py"""
import importlib.util
from pathlib import Path
import sys
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(n, p):
    sp = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


A = _load("dda", HERE / "code/step_dd_all.py"); M, np, pd = A.M, A.np, A.pd


def main():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    from PIL import Image
    have = {f.name for f in font_manager.fontManager.ttflist}
    plt.rcParams["font.family"] = [f for f in ("Noto Sans CJK JP", "IPAGothic", "IPAexGothic", "WenQuanYi Zen Hei") if f in have] or ["sans-serif"]
    gate = _load("picture_gate", M.ROOT / "scripts/picture_gate.py")
    m1 = M.load_m1(); T = A.all_trades().set_index("id")
    K = pd.read_csv(M.TAB / "step_dd_blind_key_after.csv").sort_values("name").to_dict("records")
    assert len(K) == 48
    for page in range(6):
        fig, axes = plt.subplots(2, 4, figsize=(20, 11), dpi=100)
        for ax, k in zip(axes.flat, K[8 * page:8 * page + 8]):
            r = T.loc[k["id"]]; s = 1 if r["向き"] == "買い" else -1
            t0, S = pd.Timestamp(r["入る時刻_utc"]), pd.Timestamp(k["S"])
            px, sl, tp = (float(r[c]) for c in ("入る値段", "損切り", "利確"))
            entry, stop, target = s * px, s * sl, s * tp; risk = entry - stop
            a, b = m1.t.searchsorted(t0 - pd.Timedelta(days=4)), m1.t.searchsorted(S + pd.Timedelta(days=20))
            q = M.side_frame(m1.iloc[a:b], s)
            i = int(q.t.searchsorted(S)); now = float(q.c.iat[i - 1])
            up, dn = min(target, now + risk), max(stop, now - risk)
            post = q.iloc[i:]
            hit = np.flatnonzero((post.h.values >= up - 1e-9) | (post.l.values <= dn + 1e-9))
            five = M.bars(q, "5min"); j0 = int((five.end <= S).sum())
            if len(hit):
                h = post.iloc[hit[0]]; u, d = h.h >= up - 1e-9, h.l <= dn + 1e-9
                first = ("同じ1分足で上と下の両方" if u and d else
                         ("利確" if target <= now + risk + 1e-9 else "1個分さらに得") if u else ("損切り" if stop >= now - risk - 1e-9 else "1個分戻る"))
                jh = int(five.end.searchsorted(h.t, "right"))
                j1 = min(jh + 13, j0 + 96)
                if jh >= j0 + 96: first += "(絵の外)"
            else:
                first, j1 = "どれにも着かず", j0 + 96
            f = five.iloc[j0 - 24:j1]
            for j, b_ in enumerate(f.itertuples()):
                o, hi_, lo_, c = (s * v for v in (b_.o, b_.h, b_.l, b_.c))
                col = "#e0524a" if c >= o else "#3b6fd1"
                ax.plot([j, j], [min(hi_, lo_), max(hi_, lo_)], color=col, lw=.6)
                ax.add_patch(plt.Rectangle((j - .32, min(o, c)), .64, max(abs(c - o), .002), color=col))
            for v, label, col, ls in ((px, gate.entry_label(s, px, sl, tp), "black", "--"), (sl, "損切り", "#c62828", "--"), (tp, "利確", "#2e7d32", "--"),
                                      (s * (now + risk), "1個分さらに得", "#ef8c00", ":"), (s * (now - risk), "1個分戻る", "#7b2fbf", ":")):
                ax.axhline(v, color=col, lw=1, ls=ls)
                ax.annotate(label, (.01, v), xycoords=("axes fraction", "data"), color=col, fontsize=8, va="bottom")
            prev = five.end.iat[j0 - 1]
            ax.axvline(23.5 + min(1.0, (S - prev).total_seconds() / 300), color="black", lw=.9)
            ax.set_xlim(-1, len(f))
            ticks = sorted({int(j) for j in np.linspace(0, len(f) - 1, 4)})
            ax.set_xticks(ticks); ax.set_xticklabels([str(f.end.iat[j])[5:16] for j in ticks], fontsize=8); ax.tick_params(labelsize=8)
            ax.set_title(f"{k['name']} {r['向き']}  先に: {first}", fontsize=12)
        fig.suptitle(f"DD 続き {page + 1}/6  実験・観測専用・入ってよいではない  縦線=隠した時点  5分足(出る側の値段・UTC)", fontsize=13)
        fig.tight_layout()
        path = M.PICS / f"DD_BA_after_{page + 1}.png"; fig.savefig(path); plt.close(fig)
        Image.open(path).convert("RGB").quantize(64).save(path, optimize=True)
        print(path.name, path.stat().st_size // 1000, "KB", Image.open(path).size)


if __name__ == "__main__":
    main()
