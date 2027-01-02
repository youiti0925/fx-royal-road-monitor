"""実験。観測専用 / READY通知不可 / 売買未使用。手順BH の絵。行の時刻までに閉じた足だけ(後の足は描かない)。
python -B step_bh_pics.py DIR q   -> BH_01〜12_q.png(答え無し。先に目で読んで書く)
python -B step_bh_pics.py DIR a   -> BH_01〜12.png(同じ絵に列の答え)"""
import importlib.util
import re
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sp = importlib.util.spec_from_file_location("v7bht", HERE / "code/step_bh_table.py"); B = importlib.util.module_from_spec(sp); sp.loader.exec_module(B)
np, pd, F, TAB = B.np, B.pd, B.F, B.TAB
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams["font.family"] = "WenQuanYi Zen Hei"
OUT = HERE.parents[1] / "docs/research/v7_scenes/step_bh"
JST = np.timedelta64(9, "h")
SEED = 20270106


def picks(T):
    rng = np.random.RandomState(SEED); used, out = [], []
    o, s, w = T.K08_orig, T.K08_strict_fs, T.K08_w_fs
    pools = (("元○ strict×", T[(o == "○") & (s == "×")], 3), ("元○ strict○", T[(o == "○") & (s == "○")], 2),
             ("元× strict×", T[(o == "×") & (T.K08_strict_flow == "×")], 2), ("strict○ 週足で×", T[(s == "○") & (w == "×")], 2),
             ("5日の大下げで買い", T[(T.k06_big5d_x3 == "大下げ") & (T.side == "買い")], 2), ("24時間の急落中", T[T.k06_24h == "急落"], 1))
    for word, pool, n in pools:
        got = 0
        for i in rng.permutation(len(pool)):
            r = pool.iloc[i]; t = np.datetime64(r.time_utc, "ns")
            if any(abs(t - u) < np.timedelta64(72, "h") for u in used): continue
            used.append(t); out.append((word, r.id)); got += 1
            if got == n: break
    return [(f"BH_{i + 1:02d}", w_, rid) for i, (w_, rid) in enumerate(out)]


def candles(ax, d, tf, T, count, title):
    n = d.n_at(tf, T); a = max(0, n - count); o, h, l, c = d.arr[tf]
    for j in range(a, n):
        col = "#e0524a" if c[j] >= o[j] else "#3b6fd1"
        ax.plot([j, j], [l[j], h[j]], color=col, lw=.7)
        ax.add_patch(plt.Rectangle((j - .33, min(o[j], c[j])), .66, max(abs(c[j] - o[j]), .003), color=col))
    ticks = list(range(a, n, max(1, (n - a) // 6)))
    ax.set_xticks(ticks); ax.set_xticklabels([str(np.datetime64(d.end[tf][j] + JST, "D"))[2:] for j in ticks], fontsize=8)
    ax.set_title(title, fontsize=11, loc="left"); ax.grid(alpha=.25); ax.set_xlim(a - 1, n + 1)
    return n


def main(folder, mode):
    d = F.load(B.CACHE); A = B.base().set_index("id", drop=False)
    T_ = pd.read_csv(TAB / "step_bh_table.csv.gz", comment="#", dtype=str, keep_default_na=False)
    OUT.mkdir(parents=True, exist_ok=True); key = []
    for name, word, rid in picks(T_):
        r = A.loc[rid]; x = T_[T_.id == rid].iloc[0]; T = np.datetime64(r.time_utc, "ns")
        fig, ax = plt.subplots(2, 2, figsize=(15, 9.6), dpi=80)
        candles(ax[0, 0], d, "W", T, 60, "週足(閉じた足だけ)"); candles(ax[0, 1], d, "D", T, 90, "日足")
        candles(ax[1, 0], d, "H4", T, 100, "4時間足"); n = candles(ax[1, 1], d, "H1", T, 150, "1時間足(点線=3日前・5日前。1日=24本)")
        for bars in (72, 120): ax[1, 1].axvline(n - bars - .5, color="gray", ls=":", lw=1.2)
        when = str(np.datetime64(T + JST, "m")).replace("T", " ")
        fund = re.sub(r" → 入る向きに(味方|逆)", "", r.K01_why.split("。集めていない: ")[0].replace("−", "-")).split(" / 通貨の強さ:")
        fig.suptitle(f"{name}  {rid}  {r.side}  {when}(日本時間)", fontsize=15, x=.01, ha="left")
        fig.text(.01, .945, fund[0], fontsize=10)
        fig.text(.01, .925, "通貨の強さ:" + fund[1], fontsize=10)
        bottom = .04
        if mode == "a":
            bottom = .13
            lines = [
                "向き(流れ/形) " + "  ".join(f"{j}={x[f'k08_{k}_flow']}/{x[f'k08_{k}_shape']}" for j, k in (("週", "w"), ("日", "d"), ("4時間", "h4"), ("1時間", "h1")))
                + f"  逆の足 流れ{x.k08_opp_n_flow}・流れか形{x.k08_opp_n_fs}  様子見{x.k08_neutral_n}",
                f"K08 元={x.K08_orig}  strict(流れか形)={x.K08_strict_fs}  strict(流れ)={x.K08_strict_flow}  週足も(流れか形)={x.K08_w_fs}  週足も(流れ)={x.K08_w_flow}",
                f"K01 金利={x.k01_rate} 中銀={x.k01_cb} 通貨={x.k01_fx} リスク={x.k01_risk} → K01_agree={x.K01_agree}   K05 印={x.K05_yen_flag or 'なし'}",
                f"K06 24時間={x.k06_24h}  3日の下げ {x.k06_fall3d_pips}pips(日足ATRの{x.k06_fall3d_datr}倍 2倍={x.k06_big3d_x2} 3倍={x.k06_big3d_x3})"
                f"  5日 {x.k06_fall5d_pips}pips({x.k06_fall5d_datr}倍 2倍={x.k06_big5d_x2} 3倍={x.k06_big5d_x3})"]
            for i, t in enumerate(lines): fig.text(.01, .095 - .025 * i, t, fontsize=11)
        fig.subplots_adjust(left=.04, right=.99, top=.89, bottom=bottom, hspace=.25, wspace=.1)
        p = OUT / (f"{name}_q.png" if mode == "q" else f"{name}.png"); fig.savefig(p); plt.close(fig)
        assert p.stat().st_size <= 300_000, (p, p.stat().st_size)
        key.append(dict(pic=name, id=rid, why_picked=word, time_utc=r.time_utc, side=r.side))
    pd.DataFrame(key).to_csv(TAB / "step_bh_key.csv", index=False); print("pics", len(key), mode)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
