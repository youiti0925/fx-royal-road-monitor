"""python -B pics.py : descriptor c only. 6 lottery "old" trades of HH+HL and 6 of LH+LL (seed 112). 「実験」."""
from where import *
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.patches import Rectangle
from PIL import Image
import count                                    # sma_1h, imported read-only

fm.fontManager.addfont("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf")
plt.rcParams.update({"font.family": "IPAGothic", "axes.unicode_minus": False})
OUT = ROOT / "docs/research/round112"
PIP, BANNER = 0.01, "観測専用 / READY通知不可 / 売買未使用"
B = count.Book(); W = B.W


def jst(t):
    return pd.Timestamp(t) + pd.Timedelta("9h")


def draw(r, t, name, num):
    i, s = int(r.i), int(r.s); x = W.S[1]; q = describe(s, i)
    buy_px = float(t.px); width = float(t.width) * PIP
    res = B.trade(s, i, buy_px - width, None)
    assert abs(res["pips"] - r.pips) < 1e-6 and res["how"] == t.how
    ex = int(np.searchsorted(W.start, W.D.t[res["k"]], side="right")) - 1
    a = max(0, min(i - 90, min(q["hi"] + q["lo"]) - 8)); b = min(W.n, max(i + 30, ex + 8), i + 70)
    n = b - a; xs = np.arange(n)
    fig, ax = plt.subplots(figsize=(24, 14), dpi=100)
    fig.subplots_adjust(left=.05, right=.855, top=.77, bottom=.13)
    for k, j in enumerate(range(a, b)):
        o, h, l, c = (x[z][j] for z in "ohlc")
        ax.plot([k, k], [l, h], color="#777", lw=1.2)
        ax.add_patch(Rectangle((k - .32, min(o, c)), .64, max(abs(c - o), .004), fc="white" if c >= o else "#777", ec="#777", zorder=2))
    ax.plot(xs, x["s75"][a:b], color="#d8363f", lw=3); ax.plot(xs, x["s20"][a:b], color="#1f6fd0", lw=3)
    at = i - a + .5
    ax.axvline(at, color="#007a30", lw=2.5, ls="--")
    px = s * buy_px; stop = s * (buy_px - width); tp = s * (buy_px + width)
    for price, col, lab in ((px, "#b07d00", "入る"), (stop, "#c00000", "損切り"), (tp, "#007a30", "利確")):
        ax.hlines(price, at, n + .5, color=col, lw=3)
        ax.text(1.008, price, f"{lab} {price:.3f}", transform=ax.get_yaxis_transform(), color=col, fontsize=27, va="center")
    if ex < b:
        ax.plot(ex - a, s * (buy_px + (r.pips + 0.5) * PIP), "o", ms=24, mfc="none", mec="black", mew=4, zorder=7)
    # real highs and lows (for a sell the buy-form high is the real low)
    peaks, troughs = (q["hi"], q["lo"]) if s > 0 else (q["lo"], q["hi"])
    for idx, col, lab, side, z in ((peaks, "#7b1fa2", "山", 1, "h"), (troughs, "#e65100", "谷", -1, "l")):
        ax.plot([j - a for j in idx], x[z][idx], color=col, lw=4, ls="-", zorder=5)
        for m, j in enumerate(idx, 1):
            ax.plot(j - a, x[z][j], "v" if side > 0 else "^", ms=24, color=col, zorder=6)
            ax.annotate(f"{lab}{m}", (j - a, x[z][j]), xytext=(0, 24 * side), textcoords="offset points", ha="center",
                        va="bottom" if side > 0 else "top", fontsize=32, color=col, zorder=7)
    ax.set_xlim(-1, n + .5); ax.margins(y=.14); ax.tick_params(labelsize=23)
    tk = np.arange(0, n, max(1, n // 7))
    ax.set_xticks(tk, [f"{jst(W.start[a+k]):%m/%d %H時}" for k in tk], fontsize=22)
    up = (x["h"][peaks[1]] > x["h"][peaks[0]], x["l"][troughs[1]] > x["l"][troughs[0]])
    word = lambda u: "切り上げ" if u else "切り下げ"
    way = "と同じ向き" if q["c"] == "HH+HL" else "と逆向き"
    side = "買い" if s > 0 else "売り"
    how = dict(stop="損切りにかかった", target="利確に届いた", end="期間の終わりで決済")[t.how]
    fig.text(.5, .988, BANNER, ha="center", va="top", fontsize=30, color="#a00000", bbox=dict(fc="#fff2f2", ec="#a00000"))
    fig.text(.015, .925, f"{num}  {jst(W.end[i]):%Y/%m/%d %H時}  {side} → {'勝ち' if r.pips > 0 else '負け'} {r.pips:+.0f}pips({r.pips*100:+,.0f}円)  {how} (実験)",
             fontsize=36, va="top")
    fig.text(.015, .875, f"入る時点の形: 山は{word(up[0])}、谷は{word(up[1])} = {side}{way}", fontsize=34, va="top", color="#4a0072")
    far = "いちばん高い所" if s > 0 else "いちばん安い所"
    fig.text(.015, .825, f"直近75本の{far}から {q['a']}本あと、値幅の目安(ATR)の {q['b']:.1f}倍 戻った所で入った", fontsize=29, va="top")
    fig.text(.015, .03, "紫=直前の山2つ 橙=直前の谷2つ(左右5本より高い/安い所。入る時に分かる物だけ) 赤=75本平均 青=20本平均\n緑の縦点線=入った時(右はその後) 黒丸=決済 1時間足ドル円・日本時間", fontsize=24)
    fig.savefig(OUT / name, dpi=100); plt.close(fig)


o = D[D.method == "old"]; old = T[T.method == "old"]
rng = np.random.default_rng(SEED)
log = []
for cls, tag in (("HH+HL", "with"), ("LH+LL", "against")):
    pool = o[o.c == cls]
    pick = sorted(rng.choice(len(pool), 6, replace=False))
    sheet = Image.new("RGB", (2400, 2100), "white")
    for num, j in enumerate(pick, 1):
        r = pool.iloc[j]; name = f"{tag}_{num}.png"
        draw(r, old.loc[r.name], name, f"{'向きが同じ' if tag == 'with' else '向きが逆'}{num}")
        sheet.paste(Image.open(OUT / name).convert("RGB").resize((1200, 700), Image.LANCZOS), (((num - 1) % 2) * 1200, ((num - 1) // 2) * 700))
        log.append(dict(pic=name, cls=cls, signal_close_jst=jst(r.signal_close), side=int(r.s), pips=round(float(r.pips), 1), a=int(r.a), b=round(float(r.b), 2)))
    sheet.save(OUT / f"sheet_{tag}.png")
    print(tag, "pool", len(pool))
pd.DataFrame(log).to_csv(HERE / "tables/picture_trades.csv", index=False)
print(pd.DataFrame(log).to_string(index=False))
