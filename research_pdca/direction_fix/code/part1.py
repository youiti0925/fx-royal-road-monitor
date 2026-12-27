"""python -B part1.py   late flips of the old filter: pictures in docs/research/round86 (rules: ../PLAN.md)."""
from common import *
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from own import PIP

F = "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"
fm.fontManager.addfont(F); plt.rcParams["font.family"] = fm.FontProperties(fname=F).get_name()
OUT = HERE.parents[1] / "docs/research/round86"
DB, t, N = T.DB, T.t, len(T.t)


def waited(b, k=5):
    """own.direction() loop again: after each bar, the price a close must cross to turn the state."""
    h, l, c = b["h"], b["l"], b["c"]
    st, _, lows, snap = own.direction(b)
    highs, s, ext, out, at = [], 0, 0, [], []
    for i in range(len(c)):
        p = i - k
        if p >= k and h[p] > h[p-k:p].max() and h[p] >= h[p+1:i+1].max(): highs.append(p)
        lo = lows[:snap[i]]
        lev, q = np.nan, -1
        if s == 0:
            if highs and c[i] > h[highs[-1]]: s, ext = 1, i
            elif lo and c[i] < l[lo[-1]]: s, ext = -1, i
        elif s == 1:
            if h[i] > h[ext]: ext = i
            d = next((x for x in reversed(lo) if x < ext), None)
            if d is not None:
                lev, q = l[d], d
                if c[i] < l[d]: s, ext = -1, ext + int(np.argmin(l[ext:i+1]))
        else:
            if l[i] < l[ext]: ext = i
            d = next((x for x in reversed(highs) if x < ext), None)
            if d is not None:
                lev, q = h[d], d
                if c[i] > h[d]: s, ext = 1, ext + int(np.argmax(h[ext:i+1]))
        assert s == st[i]
        out.append(lev); at.append(q)
    return st, np.array(out), at


def main():
    ST = T.states()
    e3, s3 = ST["R3"]
    dst, lev, at = waited(DB)
    s1 = state_on("D", DB["end"])
    turns, last, lastheld = [], 0, {1: None, -1: None}
    for j in range(len(s3)):
        s = int(s3[j])
        if s == 0: continue
        if last and s == -last:
            i = int(T.fillmin(e3[j]))
            if i < N and e3[j] > np.datetime64(T.START):
                a = lastheld[s]
                a = int(np.searchsorted(t, a)) if a is not None else 0
                seg = T.BL[a:i] if s > 0 else T.BH[a:i]
                x = a + int(seg.argmin() if s > 0 else seg.argmax())
                ext = float((T.BL if s > 0 else T.BH)[x]); px = float(T.BO[i])
                # F1: first daily close after the extreme where F1 becomes the side
                ds = np.flatnonzero((DB["end"] > t[x]) & (s1 == s) & (np.r_[0, s1[:-1]] != s))
                jf = int(ds[0]); i1 = int(T.fillmin(DB["end"][jf])); px1 = float(T.BO[i1])
                back = int(((np.r_[0, s1[:-1]] == s) & (s1 != s) & (DB["end"] > DB["end"][jf]) & (DB["end"] <= e3[j])).sum())
                jd = int(np.searchsorted(DB["end"], e3[j], side="right")) - 1
                k = jd                          # latest daily turn to s
                while k > 0 and dst[k-1] == s: k -= 1
                turns.append(dict(s=s, x=x, ext=ext, i=i, px=px, late=s * (px - ext) / PIP, i1=i1, px1=px1,
                                  late1=s * (px1 - ext) / PIP, f1_back=back, level=float(lev[k]), level_bar=at[k], dturn=k,
                                  last_to_agree="daily" if DB["end"][k] >= e3[j] - np.timedelta64(4, "h") else "H4"))
        last = s; lastheld[s] = e3[j]
    R = pd.DataFrame(turns)
    R["extreme_time"] = t[R.x]; R["F0_time"] = t[R.i]; R["F1_time"] = t[R.i1]
    R["days_F0"] = (R.F0_time - R.extreme_time).dt.days; R["days_F1"] = (R.F1_time - R.extreme_time).dt.days
    R.drop(columns=["x", "i", "i1"]).to_csv(HERE / "tables/late_flips.csv", index=False, float_format="%.3f")
    print(R[["s", "extreme_time", "ext", "F0_time", "px", "late", "days_F0", "F1_time", "late1", "days_F1", "f1_back", "level", "dturn", "last_to_agree"]].round(2).to_string(index=False))
    sma = pd.Series(DB["c"]).rolling(20).mean().values
    top = R.sort_values("late", ascending=False).head(6).reset_index(drop=True)
    for n, r in top.iterrows():
        jx = int(np.searchsorted(DB["end"], t[r.x], side="right"))
        j0 = int(np.searchsorted(DB["end"], t[r.i], side="right"))
        j1 = int(np.searchsorted(DB["end"], t[r.i1], side="right"))
        lo = max(0, min(jx - 25, r.level_bar - 5)); hi = min(len(DB["c"]), j0 + 30)
        ix = np.arange(lo, hi)
        o, h, l, c = (DB[q][ix] for q in "ohlc")
        fig, ax = plt.subplots(figsize=(15, 8))
        col = np.where(c >= o, "#d62728", "#1f77b4")
        ax.vlines(ix, l, h, color=col, lw=0.9)
        ax.bar(ix, np.maximum(np.abs(c - o), 0.04), bottom=np.minimum(o, c), color=col, width=0.65)
        ax.plot(ix, sma[ix], color="#e69500", lw=1.6, label="20日の平均線")
        word, peak = ("底", "山") if r.s > 0 else ("天井", "谷")
        newword = "買い" if r.s > 0 else "売り"
        ax.hlines(r.level, r.level_bar, r.dturn, color="black", ls="--", lw=1.4, label=f"今までの決まりが待っていた線(日足の{peak} {r.level:.2f})")
        span = h.max() - l.min()
        for jj, price, text, colr, dy in (
                (jx, r.ext, f"本当の{word} {r.ext:.2f}", "black", -0.16 if r.s > 0 else 0.14),
                (j1, r.px1, f"20日平均の決まりが「{newword}」に変えた\n{word}から {r.late1:.0f} pips / {r.days_F1} 日後" + (f"(その後 {r.f1_back} 回いったん戻した)" if r.f1_back else ""), "#b35c00", 0.22 if r.s > 0 else -0.24),
                (j0, r.px, f"今までの決まりが「{newword}」に変えた\n{word}から {r.late:.0f} pips / {r.days_F0} 日後", "#6a0dad", -0.24 if r.s > 0 else 0.22)):
            ax.plot(jj, price, "o", ms=11, color=colr, zorder=5)
            ax.annotate(text, (jj, price), xytext=(jj, price + dy * span), fontsize=12, color=colr, ha="center",
                        arrowprops=dict(arrowstyle="->", color=colr), bbox=dict(fc="white", ec=colr, alpha=0.9))
        ax.set_ylim(l.min() - 0.3 * span, h.max() + 0.3 * span); ax.set_xlim(lo - 4, hi + 3)
        tick = ix[::15]
        ax.set_xticks(tick); ax.set_xticklabels([pd.Timestamp(DB["end"][q]).strftime("%y/%m/%d") for q in tick])
        ax.set_ylabel("円"); ax.legend(loc="upper left", fontsize=12)
        ax.set_title(f"遅れ {n+1}番目: {word}から {r.late:.0f} pips 動いてから気づいた(ドル円 日足)", fontsize=15)
        fig.text(0.5, 0.965, "観測専用 / READY通知不可 / 売買未使用", ha="center", fontsize=16, color="white", backgroundcolor="#b00000")
        fig.text(0.01, 0.012, "実験(study_gate 未通過・絵は未承認)", fontsize=11)
        fig.tight_layout(rect=(0, 0.03, 1, 0.945))
        fig.savefig(OUT / f"late_{n+1}.png", dpi=100); plt.close(fig)
    print("pictures", len(top), "of turns", len(R))
    print("median late F0", round(R.late.median()), "F1", round(R.late1.median()), "| top6 F0", round(top.late.median()), "F1", round(top.late1.median()))


if __name__ == "__main__":
    main()
