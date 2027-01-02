"""実験。観測専用 / 売買未使用。直し 3 の 33 の絵(作りは step_ix_fix3_pics.py)。主の入る時までに閉じた足だけ。結果は描かない。
IX_L8_01_v4.png     = L8 が替わった場面 4 つ(買い 2・売り 2)。数えた段の山と谷に時刻(日本時間)。右に、山と谷が同じ 5 分足にある所の 1 分足。
IX_L10_M16_01_v2.png = L10 が「有」の買い・売り 1 つずつ、M16 が × の買い・売り 1 つずつ。
最後に見る 20 場面(FINAL20B.md)は使わない。前の絵は上書きしない(前の版 IX_L8_01・_v2・_v3 と IX_L10_M16_01 は字が重なったので次の版を作った)。
python3 -B step_ix_l8_pics.py"""
import io
import sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
import step_ix_fix3_pics as F                             # noqa: E402
from step_ix_fix3_pics import L, I, plt, pd, Image, headline, NOTICE, NS, jst, candles, mark, entry_lines, yfit, OUT, LAST20, BLUE, ORG, PUR  # noqa: E402

L.WORK = I.WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/ix_l8")
L8_IDS = ["R0321", "X3428", "X1705", "X6223"]
MIN1 = np.timedelta64(1, "m")


def l8(c, i, ax, ax2):
    T, sg, E, SL, TP = c.scene(i); o = c.Lt.loc[i]; q = c.Q[i]; m5 = c.B["M5"]; e5 = m5["end"]
    at_k, at_j, ia, sl = L.line_fns(c.B, q); n5 = L.nclosed(m5, T)
    brk = int(np.searchsorted(e5, NS(q["brk"]), "left")); tch = int(np.searchsorted(e5, NS(q["ret"]), "left"))
    p = int(np.searchsorted(e5, NS(o["L7_進んだ時刻"]), "left")); a = max(p - 5, 0)
    candles(ax, m5["o"][a:n5], m5["h"][a:n5], m5["l"][a:n5], m5["c"][a:n5], e5[a:n5], 4); n = n5 - a
    ax.plot(np.arange(n), [at_j(k) for k in range(a, n5)], color=BLUE, lw=1.2); ax.text(0, at_j(a), "線", color=BLUE, fontsize=8, va="bottom")
    ax.axvspan(p - a, tch - a, color="#fff2b3", alpha=.5, zorder=0)
    first_w, second_w = ("谷", "山") if sg > 0 else ("山", "谷")
    mt = c.B["m1"][0]; mh, ml = c.B["m1hl"]

    def one_min(j):
        i0, i1 = int(np.searchsorted(mt, e5[j] - L.MIN5, "left")), int(np.searchsorted(mt, e5[j], "left"))
        return i0, i1, i0 + int(np.argmax(mh[i0:i1])), i0 + int(np.argmin(ml[i0:i1]))

    # 同じ 5 分足に山と谷の両方がある足(道具と同じ数え方で探す)
    H, Lw = L.pivots(m5, 2, n5); both = sorted(j for j in set(H) & set(Lw) if p < j < tch)
    pairs, used, names = o["L8_点"].split(), [], []
    for num, pair in enumerate(pairs, 1):
        pts = []
        for hm, w, col, key in zip(pair.split("/"), (first_w, second_w), (ORG, PUR), (("l", "h") if sg > 0 else ("h", "l"))):
            j = next(k for k in range(p + 1, tch) if str(e5[k])[11:16] == hm); y = float(m5[key][j])
            when = e5[j]
            if j in both:
                i0, i1, ih, il = one_min(j); when = mt[ih if w == "山" else il] + MIN1
            pts.append((j - a, y, when)); used.append((j, w))
            mark(ax, j - a, y, f"{w}{num}\n{jst(when, '%H:%M')}", col, key == "h", 22 if num % 2 else 44, 8)
        ax.plot([pts[0][0], pts[1][0]], [pts[0][1], pts[1][1]], color=PUR, lw=1, ls=":")
        names.append(f"{num}段目: {first_w} {jst(pts[0][2], '%H:%M')} → {second_w} {jst(pts[1][2], '%H:%M')}")
    for w, ids, key, col_up in (("山", H, "h", True), ("谷", Lw, "l", False)):   # 組にならなかった山谷は灰色
        for j in (int(x) for x in ids if p < x < tch and (int(x), w) not in used):
            when = e5[j]
            if j in both:
                i0, i1, ih, il = one_min(j); when = mt[ih if w == "山" else il] + MIN1
            mark(ax, j - a, float(m5[key][j]), f"{w}\n{jst(when, '%H:%M')}", "#777777", col_up, 22, 7.5)
    entry_lines(ax, n, E); ax.set_xlim(-1, n * 1.34)
    lo, hi = float(min(m5["l"][a:n5].min(), E)), float(max(m5["h"][a:n5].max(), E))
    ax.set_ylim(lo - (hi - lo) * .42, hi + (hi - lo) * .42)
    ax.set_title("5分足(足の終わりの時刻)。黄 = 数える区間(一番進んだ所〜線に触れる足)", fontsize=8.5)
    # 右: 1 分足(段の端になった足を先に。無ければ区間の中の 1 つ目)
    cand = [j for j in both if any(u == j for u, _ in used)] or both
    odd = [j for j in cand if one_min(j)[2] == one_min(j)[3]]
    j = (odd or cand)[0]
    i0, i1, ih, il = one_min(j); x = c.m1[(c.m1.index >= pd.Timestamp(e5[j] - L.MIN5)) & (c.m1.index < pd.Timestamp(e5[j]))]
    assert len(x) == i1 - i0
    candles(ax2, x.BidOpen.values, x.BidHigh.values, x.BidLow.values, x.BidClose.values, (x.index + pd.Timedelta("1min")).values, 2)
    ax2.set_xlim(-.8, len(x) - .2); ax2.set_xticks(range(len(x))); ax2.set_xticklabels([jst(t + pd.Timedelta("1min"), "%M") for t in x.index], fontsize=7.5)
    ax2.set_xlabel("分(足の終わり)", fontsize=7.5)
    mark(ax2, ih - i0, float(mh[ih]), f"山 {jst(mt[ih] + MIN1, '%H:%M')}", PUR, True, 20, 8)
    mark(ax2, il - i0, float(ml[il]), f"谷 {jst(mt[il] + MIN1, '%H:%M')}", ORG, False, 20, 8)
    lo2, hi2 = float(ml[i0:i1].min()), float(mh[i0:i1].max()); ax2.set_ylim(lo2 - (hi2 - lo2) * .25, hi2 + (hi2 - lo2) * .25)
    ax2.set_title(f"{jst(e5[j], '%H:%M')} の5分足の中の1分足", fontsize=8.5)
    order = "同じ1分" if ih == il else ("山が先、谷が後" if ih < il else "谷が先、山が後")
    return [f"答え L8 = {o['L8']} 段(直し3の前 {o['L8_前3']})", "多いほど良いはず", f"{first_w}→{second_w}の組を数える", ""] + (names or ["数える組は無い"]) + \
           ["灰色 = 組にならない山・谷", "", f"右の1分足: {order}"] + (["先後が分からないので", "この足の山と谷の組は数えない"] if ih == il else [])


def spread(ax):
    """右端に並ぶ線の名前(hl が書いた字)が重ならないように、上下にずらす。"""
    ts = sorted((t for t in ax.texts if t.get_va() == "center" and t.get_position()[0] > .5 * ax.get_xlim()[1] and t.get_transform() == ax.transData),
                key=lambda t: t.get_position()[1])
    lo, hi = ax.get_ylim(); gap = (hi - lo) * .038; last = None
    for t in ts:
        x, y = t.get_position()
        if last is not None and y - last < gap: y = last + gap; t.set_position((x, y))
        last = y


def page(c, name, cells, title):
    assert not (OUT / name).exists(), "絵は上書きしない"
    fig = plt.figure(figsize=(19, 12)); grid = fig.add_gridspec(2, 2, wspace=.08, hspace=.26, left=.03, right=.995, top=.895, bottom=.045)
    for cell, (col, i, fn) in zip(grid, cells):
        assert i not in LAST20
        parts = 3 if col == "L8" else 2
        g = cell.subgridspec(1, parts, width_ratios=[2.05, .55, 1.0] if parts == 3 else [2.6, 1.05], wspace=.28)
        ax = fig.add_subplot(g[0]); ax2 = fig.add_subplot(g[1]) if parts == 3 else None; tx = fig.add_subplot(g[parts - 1]); tx.axis("off")
        lines = fn(c, i, ax, ax2); spread(ax)
        T, sg, E, SL, TP = c.scene(i)
        ax.text(0, 1.075, f"{col}  {i}  {'買い' if sg > 0 else '売り'}  入る {jst(T, '%Y-%m-%d %H:%M')}(日本時間) {E:.3f}   {headline(sg, E, SL, TP)}",
                transform=ax.transAxes, fontsize=10, fontweight="bold")
        tx.text(0, 1, "\n".join(x for x in lines if x is not None), va="top", fontsize=9.3, linespacing=1.6, transform=tx.transAxes)
    fig.suptitle(f"実験・観測専用。{title}。{NOTICE}。入る時までに閉じた足だけ。緑=上げ・赤=下げ。時刻は日本時間", fontsize=11)
    b = io.BytesIO(); fig.savefig(b, format="png", dpi=80); plt.close(fig); b.seek(0)
    Image.open(b).convert("RGB").quantize(48).save(OUT / name, optimize=True); print(name, (OUT / name).stat().st_size // 1000, "KB", [(x[0], x[1]) for x in cells])


def main():
    c = F.C(); rs = np.random.RandomState(20270102)

    def pick(ids, sg):
        pool = [i for i in ids if i not in LAST20 and i in c.M.index and c.M.at[i, "向き"] == sg]
        return str(pool[rs.randint(len(pool))])
    yes = c.Lt.index[c.Lt.L10 == "有"]; no = c.m2.index[c.m2.M16 == "×"]
    if not (OUT / "IX_L8_01_v4.png").exists(): page(c, "IX_L8_01_v4.png", [("L8", i, l8) for i in L8_IDS], "直し3の33 L8(戻りの段の数)。山と谷が同じ5分足の時は1分足で先後を見る")
    if not (OUT / "IX_L10_M16_01_v2.png").exists(): page(c, "IX_L10_M16_01_v2.png", [("L10", pick(yes, "買い"), F.l10), ("L10", pick(yes, "売り"), F.l10), ("M16", pick(no, "買い"), F.m16), ("M16", pick(no, "売り"), F.m16)],
         "L10 が「有」と M16 が × の絵")


if __name__ == "__main__":
    main()
