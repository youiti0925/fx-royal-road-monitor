"""実験。観測専用 / READY通知不可 / 売買未使用。決め 68 の絵 2 枚: 前(15分足)と今(5分足)の K14 の点と K45 の数字。入る時刻までに閉じた足だけ。
描く線は山谷の値段だけ(出る所の線は描かない)。勝ち負けは読まない。python3 -B code/step_fr8_pics.py 出力先(同じ名前は上書きしない)"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(H / "code"))
import step_fr8 as R
np, pd = R.np, R.pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
fam = next((f.name for f in fm.fontManager.ttflist if any(k in f.name for k in ("Noto Sans CJK", "Noto Sans JP", "IPAGothic", "IPAexGothic", "WenQuanYi"))), None)
assert fam, "日本語の字が無い"; plt.rcParams["font.family"] = fam; plt.rcParams["axes.unicode_minus"] = False


def main(out):
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    m = R.raw_m1(); m["o"] = m.BidClose.shift(1); Rw = {r["id"]: r for r in R.rows()}
    for num, i in enumerate(("X3092", "X5320"), 1):
        name = out / f"FR8_{num:02d}.png"; assert not name.exists(), f"上書きしない: {name}"
        r = Rw[i]; T = np.datetime64(r["T"], "ns"); sg = r["sg"]
        fig, axes = plt.subplots(2, 1, figsize=(15, 11)); t0 = pd.Timestamp(r["T"]) - pd.Timedelta(hours=7)
        for ax, (tf, mins, lab) in zip(axes, (("M15", 15, "前(15分足。入る時刻で選び直した足)"), ("M5", 5, "今(5分足。場面を見つけた時の表の足 = 決め68)"))):
            B = R.raw_bars(m, mins); end, start, h, l, c = B; n = int(np.searchsorted(end, T, "right")); a = int(np.searchsorted(end, np.datetime64(t0, "ns")))
            opens = m.BidClose.groupby(m.index.floor(f"{mins}min")).first().values
            for k in range(a, n):
                col = "#15803d" if c[k] >= opens[k] else "#b91c1c"; x = (end[k] - np.datetime64(t0, "ns")) / np.timedelta64(1, "m") - mins / 2
                ax.plot([x, x], [l[k], h[k]], color=col, lw=1); ax.add_patch(plt.Rectangle((x - mins * .35, min(opens[k], c[k])), mins * .7, abs(c[k] - opens[k]) or .002, color=col))
            xt = lambda t: (np.datetime64(t, "ns") - np.datetime64(t0, "ns")) / np.timedelta64(1, "m") - mins / 2
            q = R.raw_k14(m, B, r["T"], sg, mins); st = R.raw_k45(B, r["T"], sg)
            word = "戻り高値" if sg < 0 else "押し安値"
            ax.axhline(q["px"], color="#2563eb", lw=1.4, ls="--"); ax.plot([xt(q["t"])], [q["px"]], "o", ms=11, mfc="none", mec="#2563eb", mew=2.5)
            ax.annotate(f"{word} {q['px']}({q['t'][11:]} の足)", (xt(q["t"]), q["px"]), xytext=(0, 18), textcoords="offset points", color="#2563eb", fontsize=10, ha="center")
            note = ""
            if q["brk"]:
                ax.plot([xt(q["brk"])], [c[int(np.searchsorted(end, np.datetime64(q['brk'], 'ns')))]], "x", ms=13, mec="black", mew=3); note = f"({q['brk'][11:]} の足の終値で越えた)"
            ax.set_xlim(-8, 7 * 60 + 25); lo, hi = float(l[a:n].min()), float(h[a:n].max()); ax.set_ylim(lo - .02, max(hi, q["px"]) + .06)
            ax.axvline(xt(r["T"]) + mins / 2, color="gray", ls=":"); ax.text(xt(r["T"]) + mins / 2, lo - .015, " 入る時刻", color="gray", fontsize=9)
            ticks = np.arange(0, 7 * 60 + 1, 60); ax.set_xticks(ticks); ax.set_xticklabels([(t0 + pd.Timedelta(minutes=int(v))).strftime("%H:%M") for v in ticks])
            rsi, mac, sig = st[2]
            ax.set_title(f"{lab}   K14 = {q['ans']}{note}   K45 = {st[0]}({st[1]}。RSI {float(rsi):.1f} / MACD {float(mac):+.3f} / シグナル {float(sig):+.3f})", fontsize=11, loc="left")
        fig.suptitle(f"{i}({r['組']}・{r['side']}) 入る {r['T'].replace('T', ' ')} UTC  実験・観測専用。入る時刻までに閉じた足だけ(Bid)", fontsize=12)
        fig.tight_layout(); fig.savefig(name, dpi=100); plt.close(fig); print(name)


if __name__ == "__main__":
    main(sys.argv[1])
