"""4: 直しで変わった場面(消えた・増えた)の絵。伏せた番号で、どちら側かが分からないように描く。どの絵も判断の足まで。
首の線は、元(水平)と直し(斜め)で形が違い、どちら側かが分かってしまうので、伏せた絵には描かない。答えを付けた後の絵(open)には描く。
python draw42.py list / blind <開始> <終わり> / open <開始> <終わり> / check"""
import sys
import lib42 as Z
from lib42 import B, F, T, np, pd, mirror
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from PIL import Image
import io

FONT = "/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf"
font_manager.fontManager.addfont(FONT)
plt.rcParams["font.family"] = "IPAGothic"
plt.rcParams["axes.unicode_minus"] = False
MAXN, CONTROL, SEED = 34, 6, 42                              # 変わった場面は最大34、物差しに所有者が○の三尊6(合わせて40まで)
PNG = Z.OUT / "pictures"
BLUE, BLACK, RED = "#1457c8", "#111111", "#d40000"


def changed():
    a, b = (pd.read_pickle(Z.SCR / f"sel_{n}.pkl") for n in ("none", "alt+line"))
    out = []
    for w, tf in (("big_M5", "M5"), ("leg_M5", "M5"), ("leg_M5_near", "M5"), ("big_M15", "M15"), ("big_M15_old", "M15")):
        key = lambda d: list(zip(d.side, d.time, d.kind))
        ka, kb = key(a[w]), key(b[w])
        for d, other, name in ((a[w], set(kb), "消えた"), (b[w], set(ka), "増えた")):
            q = d[[k not in other for k in key(d)]]
            out.append(q.assign(what=w, tf=tf, change=name))
    d = pd.concat(out, ignore_index=True)
    g = d.groupby(["tf", "side", "time", "kind", "change"]).what.agg(lambda x: "・".join(sorted(set(x)))).reset_index(name="versions")
    d = d.drop_duplicates(["tf", "side", "time", "kind", "change"]).drop(columns="what").merge(g, on=["tf", "side", "time", "kind", "change"])
    return d.sort_values(["change", "tf", "time", "side", "kind"]).reset_index(drop=True)


def pick():
    d = changed()
    n = len(d)
    if n > MAXN:
        d = d.sample(MAXN, random_state=SEED)
    o = pd.read_csv(Z.OUT / "owner24_points.csv")
    o = o[o.form == "hs"].sample(CONTROL, random_state=SEED)
    c = pd.DataFrame([dict(tf="M5", side=r.side, time=r.time, kind="A", change="物差し(所有者○)", versions=f"2回目{r.number}番", form="hs", i=r.brk, brk_i=r.brk, test1_i=int(r.pts.split(";")[0]), anchor_i=int(r.pts.split(";")[1]),
                           low2_i=int(r.pts.split(";")[2]), neck1_i=int(r.necks.split(";")[0]), neck_i=int(r.necks.split(";")[1])) for r in o.itertuples()])
    d = pd.concat([d, c], ignore_index=True).sample(frac=1, random_state=SEED + 1).reset_index(drop=True)
    d.insert(0, "blind", range(1, len(d) + 1))
    d.to_csv(Z.OUT / "changed_key.csv", index=False, encoding="utf-8-sig")
    print("変わった場面", n, "描く", len(d), d.change.value_counts().to_dict())


def upto(b, i, base, tf):
    e = b[base]
    d = b[tf]
    n = int(np.searchsorted(d.end.values, e.end.values[i], side="right"))
    q = d.iloc[:n][["t", "o", "h", "l", "c"]]
    part = e.iloc[int(np.searchsorted(e.t.values, d.end.values[n - 1])):i + 1]
    if len(part):
        q = pd.concat([q, pd.DataFrame([dict(t=part.t.iloc[0], o=part.o.iloc[0], h=part.h.max(), l=part.l.min(), c=part.c.iloc[-1])])])
    return q.astype({k: float for k in "ohlc"}).reset_index(drop=True)


def candles(ax, d):
    x = np.arange(len(d))
    ax.vlines(x, d.l, d.h, color="#777777", lw=0.9)
    ax.bar(x, np.maximum(abs(d.c - d.o), 0.001), bottom=np.minimum(d.o, d.c), width=0.72, color=np.where(d.c >= d.o, "#ffffff", "#8c8c8c"), edgecolor="#777777", lw=0.5)
    ax.set_xticks([])
    ax.tick_params(labelsize=13)


def draw(b, r, path, open_):
    e = b[r.tf]
    i, up = int(r.i), r.side == "long"
    assert str(pd.Timestamp(e.end.values[i])) == str(pd.Timestamp(r.time))
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(15, 7), dpi=80, gridspec_kw=dict(width_ratios=[1, 1.5], left=0.05, right=0.985, top=0.9, bottom=0.03, wspace=0.1))
    fig.suptitle(f"{r.blind}番 {'買い' if up else '売り'}" + (f" {r.change} {'抜けてすぐ' if r.kind in 'AS' else '戻ってから'}" if open_ else ""), fontsize=22)
    d = upto(b, i, r.tf, "H4").iloc[-90:].reset_index(drop=True)
    candles(a1, d)
    a1.plot([len(d) - 1], [e.c.values[i]], "o", color=BLACK, ms=10)
    a1.set_title("4時間足(黒い点=判断の時)", fontsize=15)
    v = mirror(e) if not up else e
    s = 1 if up else -1
    if r.form in ("hs", "double"):
        pts = [int(r.test1_i), int(r.anchor_i), int(r.low2_i)] if r.form == "hs" else [int(r.test1_i), int(r.low2_i)]
        col = "l" if up else "h"
        left = max(0, min(pts[0] - 35, i - 90))
        q = e.iloc[left:i + 1]
        candles(a2, q)
        a2.plot([p - left for p in pts], [e[col].values[p] for p in pts], "o", color=BLUE, ms=13, mec="white")
        if open_:
            n1, n2 = int(r.neck1_i) if r.neck1_i == r.neck1_i else int(r.neck_i), int(r.neck_i)
            nh = lambda k: s * v.h.values[k]
            if r.change == "消えた" or n1 == n2:
                k = max((n1, n2), key=lambda z: v.h.values[z])
                a2.plot([pts[0] - left, i - left], [nh(k)] * 2, color=BLACK, lw=3)
            else:
                m = (nh(n2) - nh(n1)) / (n2 - n1)
                a2.plot([n1 - left, i - left], [nh(n1), nh(n1) + m * (i - n1)], color=BLACK, lw=3)
    else:
        first, brk = int(r.s), int(r.brk_i)
        left = max(0, min(first - 35, i - 90))
        candles(a2, e.iloc[left:i + 1])
        a2.plot([first - left, brk - left], [r.up0, r.up1], color=BLUE, lw=3)
        a2.plot([int(r.c1) - left, brk - left], [r.lo0, r.lo1], color=BLACK, lw=3)
    a2.plot([i - left], [e.c.values[i]], "o", color=BLACK, ms=12)
    a2.set_title(f"{'5' if r.tf == 'M5' else '15'}分足の形(青=印の点、黒=判断の足)", fontsize=15)
    buf = io.BytesIO()
    fig.savefig(buf, format="png")
    plt.close(fig)
    Image.open(buf).convert("RGB").quantize(64, dither=Image.Dither.NONE).convert("RGB").save(path, "WEBP", lossless=True, method=6)
    return dict(file=path.name, decision_utc=r.time, last_bar_end=str(pd.Timestamp(e.end.values[i])), bar_after_decision=False)


if __name__ == "__main__":
    if sys.argv[1] == "list":
        pick()
    else:
        _, b = Z.bars()
        k = pd.read_csv(Z.OUT / "changed_key.csv", encoding="utf-8-sig")
        d = PNG / sys.argv[1]
        d.mkdir(parents=True, exist_ok=True)
        x, y = (int(sys.argv[2]), int(sys.argv[3])) if len(sys.argv) > 3 else (1, len(k))
        log = []
        for r in k[k.blind.between(x, y)].itertuples():
            # 判断の足より後を、描く前に切る
            t = np.datetime64(pd.Timestamp(r.time))
            cut = {tf: b[tf][b[tf].end.values <= t] for tf in ("M5", "M15", "H4")}
            log.append(draw(cut, r, d / f"{r.blind:02d}.webp", sys.argv[1] == "open"))
        pd.DataFrame(log).to_csv(Z.OUT / f"check_pictures_{sys.argv[1]}.csv", index=False)
        print(len(log))
