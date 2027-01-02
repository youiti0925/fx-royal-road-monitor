"""実験・点検用。python -B draw.py [場面名...] : upper.py の値をそのまま絵にする。判断の時刻より後は描かない。結果は数えない。"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE / "code"))
import upper                                             # noqa: E402
from upper import np, pd, gen, WORD, DIR_TF, ASSUME      # noqa: E402
import matplotlib.pyplot as plt                          # noqa: E402

OUT = ROOT / "docs/research/upper_fix"
FOOT = "【実験・点検用】結果は描いていません　観測専用 / READY通知不可 / 売買未使用"
NAME = dict(W="週足", D="日足", H4="4時間足", H1="1時間足")
JP = {"buy": "買い", "sell": "売り", 1: "買い", -1: "売り"}
SCV2 = ROOT / "research_pdca/scenes_v2/tables"
SEED = 20261231
plt.rcParams.update({"font.size": 17})


def scene_list():
    T = {s: pd.read_csv(SCV2 / f"scenes_{s}.csv", dtype=str, keep_default_na=False) for s in ("BIG", "SMALL")}
    out = []

    def add(tag, size, k, group):
        r = T[size].iloc[k]
        out.append(dict(tag=tag, size=size, k=int(k), group=group, T=pd.Timestamp(r.time_utc), sg=1 if r.side == "buy" else -1,
                        price=float(r.price), old=r.to_dict()))
    for n, k in enumerate((53, 287, 354), 1): add(f"BIG{n}", "BIG", k, "A")
    for n, k in enumerate((221, 1189, 1467), 1): add(f"SMALL{n}", "SMALL", k, "A")
    rng = np.random.default_rng(SEED)
    for size in ("BIG", "SMALL"):
        for n, k in enumerate(np.sort(rng.choice(len(T[size]), 3, replace=False)), 1): add(f"NEW_{size}{n}", size, k, "B")
    for tag, size, k in (("V2_BIG4", "BIG", 104), ("V2_BIG5", "BIG", 597), ("V2_BIG6", "BIG", 648),
                         ("V2_SMALL4", "SMALL", 787), ("V2_SMALL5", "SMALL", 2514), ("V2_SMALL6", "SMALL", 2657)):
        add(tag, size, k, "leg")
    return out


def candles(ax, x, a, b):
    s = x.iloc[a:b]; k = np.arange(a, a + len(s)); o, h, l, c = (s[q].values for q in "ohlc"); up = c >= o
    ax.vlines(k, l, h, color="#666", lw=1, zorder=2)
    mn = (h.max() - l.min()) * .002
    ax.bar(k[up], np.maximum(c - o, mn)[up], .7, o[up], color="white", edgecolor="#333", lw=.8, zorder=3)
    ax.bar(k[~up], np.maximum(o - c, mn)[~up], .7, c[~up], color="#555", edgecolor="#333", lw=.8, zorder=3)
    ax.set_xlim(a - 1, b + max(3, (b - a) * .02))
    t = x.t; daily = t.diff().median() >= pd.Timedelta("20h")
    fmt = (lambda v: f"{v.year % 100}/{v.month}/{v.day}") if daily else (lambda v: f"{v.month}/{v.day} {v.hour}時")
    ticks = list(range(a, b, max(1, (b - a) // 8)))
    ax.set_xticks(ticks, [fmt(t.iloc[i]) for i in ticks], fontsize=14)
    ax.grid(axis="y", alpha=.25)
    lo, hi = l.min(), h.max(); pad = (hi - lo) * .09; ax.set_ylim(lo - pad, hi + pad)


def rlabels(ax, items):
    """right-margin labels spread so they do not overlap. [(y, text, color)]"""
    if not items: return
    lo, hi = ax.get_ylim(); hpx = ax.get_position().height * ax.figure.get_figheight() * 72
    items = sorted(items, key=lambda q: q[0]); gap = 19 / hpx * (hi - lo)
    pos = [min(max(q[0], lo), hi) for q in items]
    for i in range(1, len(pos)): pos[i] = max(pos[i], pos[i - 1] + gap)
    if pos[-1] > hi:
        pos[-1] = hi
        for i in range(len(pos) - 2, -1, -1): pos[i] = min(pos[i], pos[i + 1] - gap)
    tr = ax.get_yaxis_transform()
    for (y, s, col), p in zip(items, pos):
        ax.annotate(s, xy=(1.0, min(max(y, lo), hi)), xycoords=tr, xytext=(1.015, p), textcoords=tr, va="center", ha="left", fontsize=15, color=col,
                    arrowprops=dict(arrowstyle="-", color=col, lw=.8, relpos=(0, .5), shrinkA=0, shrinkB=0), annotation_clip=False)


def figure(sc, height, title):
    fig = plt.figure(figsize=(20, height), dpi=80)
    NOW = sc["T"] + pd.Timedelta("9h")
    fig.text(.5, 1 - .2 / height, f"{sc['tag']}　{JP[sc['sg']]}の場面　判断 {NOW:%Y-%m-%d %H:%M}（日本時間）　値段 {sc['price']:.3f}", ha="center", va="top", fontsize=26, weight="bold")
    fig.text(.5, 1 - .7 / height, title, ha="center", va="top", fontsize=19)
    fig.text(.5, .12 / height, FOOT, ha="center", va="bottom", fontsize=17, color="#a00000")
    return fig


def axes(fig, top, h):
    H = fig.get_figheight()
    return fig.add_axes([.055, 1 - (top + h) / H, .765, h / H])


def save(fig, name):
    fig.savefig(OUT / f"{name}.png"); plt.close(fig)


def old_leg(sc, x):
    """old leg = broad.py (scenes_v2 table: whole_leg_start -> whole_leg_end)."""
    r, sg = sc["old"], sc["sg"]
    if r["whole_leg_start"] == "": return None
    S, E = float(r["whole_leg_start"]), float(r["whole_leg_end"])
    hi, lo = (x.h, x.l) if sg > 0 else (x.l, x.h)
    e = int(np.argmin(np.abs(hi.values - E)[::-1])); e = len(x) - 1 - e
    s = int(np.argmin(np.abs(lo.values[:e + 1] - S)[::-1])); s = e - s
    return s, S, e, E


def leg_panel(ax, sc, F):
    tf = DIR_TF[sc["size"]]; x = F[tf]; n = len(x); L = upper.leg(x); O = old_leg(sc, x)
    a = max(0, min(n - 120, L["s"] - 15, (O[0] - 15) if O else n))
    a = max(0, a)
    candles(ax, x, a, n); lab = []
    if O:
        ax.annotate("", (O[2], O[3]), (O[0], O[1]), arrowprops=dict(arrowstyle="-|>", color="#e07000", lw=3, ls="--"), zorder=7)
        lab += [(O[1], f"前の波の始点 {O[1]:.3f}", "#b85800"), (O[3], f"前の波の終点 {O[3]:.3f}", "#b85800")]
    ax.annotate("", (L["e"], L["E"]), (L["s"], L["S"]), arrowprops=dict(arrowstyle="-|>", color="#0044dd", lw=4), zorder=8)
    lab += [(L["S"], f"新しい始点 {L['S']:.3f}", "#0044dd"), (L["E"], f"新しい終点 {L['E']:.3f}", "#0044dd")]
    if L["depth"] > .005:
        lab.append((L["deepest"], f"一番の戻り {L['deepest']:.3f}", "#c00000")); ax.axhline(L["deepest"], color="#c00000", lw=1.2, ls=":")
    for k in L["clipped"]:
        if k >= a: ax.plot(k, x.h.iat[k], "x", ms=14, mew=3, color="#7a00cc", zorder=9)
    rlabels(ax, lab)
    same = L["up"] == sc["sg"]
    old_txt = f"前={'上げ' if sc['sg'] > 0 else '下げ'} {abs(O[3]-O[1])*100:.0f}pips(橙点線)" if O else "前=なし"
    ax.set_title(f"K31 波（{NAME[tf]}）：新しい(青)={'上げ' if L['up'] > 0 else '下げ'} {abs(L['E']-L['S'])*100:.0f}pips・戻り{L['depth']*100:.0f}%　{old_txt}\n"
                 f"今回の売買の向きと波の向き：{'同じ' if same else '逆（この向きの押し目・戻りではない）'}" + ("　紫×=1本の長いヒゲは実体で読んだ" if L["clipped"] else ""), fontsize=19, loc="left")


def dir_sheet(sc, F):
    sg = sc["sg"]; D = upper.directions(F); G = upper.higher_tf_gate(D, sg, sc["size"]); C = upper.sharp_move(F)
    fig = figure(sc, 40, "向き（K07 K13 K14 K08 K06）と 波（K31）　数字=確定した山と谷(左右5本)の順番　青線=実体で超えたら向きが変わる値段　紫の縦線=最後に向きが変わった足")
    ax = axes(fig, 1.8, 6.6); leg_panel(ax, sc, F)
    for p, (tf, nbar) in enumerate((("W", 110), ("D", 160), ("H4", 170), ("H1", 170))):
        x = F[tf]; n = len(x); ow = D[tf]["owner"]; st = D[tf]["structure"]
        a = max(0, n - nbar)
        if ow["state"]: a = max(0, min(a, ow["flip_bar"] - 15, ow["base_bar"] - 15 if ow["base_bar"] >= 0 else a))
        ax = axes(fig, 10.0 + p * 7.0, 5.4); candles(ax, x, a, n); rg = np.diff(ax.get_ylim())[0]
        z = upper.swings(x)
        for num, (kind, j, v) in enumerate(z, 1):
            if j >= a:
                ax.text(j, v + kind * rg * .015, str(num), ha="center", va="bottom" if kind > 0 else "top", fontsize=15,
                        color="#c00000" if kind > 0 else "#007a00", zorder=9, weight="bold")
        lab = [(float(x.c.iloc[-1]), f"最後の終値 {x.c.iloc[-1]:.3f}", "black")]
        if ow["state"]:
            ax.axvline(ow["flip_bar"], color="#7a00cc", lw=2, ls="--")
            if ow["base"] is not None:
                ax.hlines(ow["base"], ow["base_bar"], n + 2, color="#0044dd", lw=2.2, zorder=4)
                lab.append((ow["base"], f"{'押し安値' if ow['state'] > 0 else '戻り高値'} {ow['base']:.3f}", "#0044dd"))
        rlabels(ax, lab)
        last = "　".join(f"{'山' if k > 0 else '谷'}{num} {v:.2f}" for num, (k, j, v) in list(enumerate(z, 1))[-4:]) or "山と谷なし"
        oldw = WORD[ow["state"]]
        ax.set_title(f"{NAME[tf]}：持ち主の決まり(M166)＝{oldw}　／　山と谷の形(K13)＝{st['word']}　／　前のコード＝{oldw}\n{st['why']}　｜　最後の4つ：{last}", fontsize=18, loc="left")
    ax = axes(fig, 38.0, 0.1); ax.axis("off")
    names = "・".join(NAME[k] for k in G["against"]) or "なし"
    txt = (f"K08：{JP[sg]}に逆らう上位足＝{names} → {'入れる' if G['allowed'] else '入れない（場面を落とす）'}（週足が逆＝{'はい' if G['weekly_against'] else 'いいえ'}、記録だけ）\n"
           f"K06：24時間の下げ最大 {C['fall']*100:.0f}pips（4時間足ATRの{C['fall_atr']:.1f}倍）・上げ最大 {C['rise']*100:.0f}pips（{C['rise_atr']:.1f}倍） → {C['crisis']}"
           + (f"（{JP[C['block']]}は禁止）" if C["block"] else ""))
    fig.text(.055, 1 - 37.7 / 40, txt, fontsize=21, va="top", ha="left", linespacing=1.8, bbox=dict(fc="#fff6d0", ec="#999"))
    save(fig, f"{sc['tag']}_dir")


def lines_sheet(sc, F):
    sg, price = sc["sg"], sc["price"]; W = upper.walls(F, price, sg)
    fig = figure(sc, 29, "線（K23 K17 K18 K22 K10）　横の帯の数字=触れた回数　青=下を支える斜め線　赤=上を抑える斜め線　実線=まだ割れていない　点線=最後に割れた線")
    A = W["atr"]
    for p, (tf, nbar) in enumerate((("D", 160), ("H4", 230))):
        x = F[tf]; n = len(x); a = max(0, n - nbar); TL = upper.trendlines(x, tf)
        a = max(0, min([a] + [q["s0"] - 5 for v in TL.values() for q in (v["live"], v["broken"]) if q]))
        ax = axes(fig, 1.9 + p * 10.9, 7.3); candles(ax, x, a, n); yl = ax.get_ylim()
        LV = upper.levels(F, tf)
        above = sorted([q for q in LV if (q["lo"] + q["hi"]) / 2 > price and q["n"] >= 2], key=lambda q: q["lo"])[:3]
        below = sorted([q for q in LV if (q["lo"] + q["hi"]) / 2 <= price and q["n"] >= 2], key=lambda q: -q["hi"])[:3]
        lab = [(price, f"今 {price:.3f}", "black")]; table = []
        for q in sorted(above + below, key=lambda q: -q["hi"]):
            mid = (q["lo"] + q["hi"]) / 2
            if not yl[0] - 1 < mid < yl[1] + 1: continue
            strong = q["n"] >= 3
            ax.axhspan(q["lo"] - .02, q["hi"] + .02, color="#d08000" if strong else "#bbbbbb", alpha=.35, zorder=1)
            vis = [b for b in q["bars"] if b >= a]
            ax.plot(vis, [mid] * len(vis), "D", ms=6, color="#9a5a00" if strong else "#777", zorder=8)
            d = (q["lo"] - price) if mid > price else (q["hi"] - price)
            lab.append((mid, f"{mid:.2f}　{q['n']}回", "#9a5a00" if strong else "#666"))
            yn = lambda v: "○" if v else "×"
            table.append(f"{mid:7.2f}　{d*100:+5.0f}pips（ATR{d/A[tf]:+.1f}）　触れた{q['n']}回・抜け{q['breaks']}回　①上の足{yn(q['f1_higher'])} ②3回以上{yn(q['f2_touch3'])} ③キリ番{yn(q['f3_round'])} ④抜け3回未満{yn(q['f4_fresh'])}")
        ax.set_ylim(yl)
        rn = [v for v in range(int(np.ceil(yl[0])), int(yl[1]) + 1)]
        if len(rn) <= 8:
            for v in rn: ax.axhline(v, color="#999", lw=.8, ls=(0, (2, 6)), zorder=1)
        desc = []
        for s_, col, word in ((1, "#0044dd", "下の支え線"), (-1, "#d00000", "上の抵抗線")):
            v = TL[s_]; got = []
            for q, ls, what in ((v["live"], "-", "生きている線"), (v["broken"], ":", "割れた線")):
                if not q: continue
                k = np.arange(q["s0"], n); ax.plot(k, q["v0"] + q["sl"] * (k - q["s0"]), color=col, ls=ls, lw=3, zorder=6)
                src = x.l if s_ > 0 else x.h
                ax.plot([q["s0"], q["e"]], src.iloc[[q["s0"], q["e"]]], "s", ms=12, color=col, zorder=7)
                ax.plot(q["touches"], src.iloc[q["touches"]], "o", ms=16, mfc="none", mec=col, mew=2.5, zorder=7)
                d = q["now"] - price
                got.append(f"{what} 今の値 {q['now']:.2f}（値段から{d*100:+.0f}pips・ATR{d/A[tf]:+.1f}）タッチ{len(q['touches'])}回")
                if yl[0] < q["now"] < yl[1]: lab.append((q["now"], f"{'支え' if s_ > 0 else '抵抗'}{'(割れ)' if ls == ':' else ''} {q['now']:.2f}", col))
            desc.append(f"{word}：" + ("　／　".join(got) if got else "条件に合う線なし"))
        ax.set_ylim(yl); rlabels(ax, lab)
        ax.set_title(f"{NAME[tf]}　■=線の両端　○=タッチ　帯の上の◆=その帯に触れた足（{('4時間足は直近60日' if tf=='H4' else '日足は直近240日')}で数える）\n" + "\n".join(desc), fontsize=17, loc="left")
        H = fig.get_figheight()
        fig.text(.055, 1 - (1.9 + p * 10.9 + 7.75) / H, f"{NAME[tf]}の横線（近い順に上下3本まで。薄い灰=2回だけ=弱い）\n" + ("\n".join(table) or "　2回以上触れた帯なし"), fontsize=16, va="top", ha="left", linespacing=1.4)
    lv = W["level"]
    f = lambda t: "" if W[t + "_pips"] is None else f"{W[t+'_pips']:.0f}pips（ATR 1時間{W[t+'_atr_H1']:.1f}・4時間{W[t+'_atr_H4']:.1f}・日足{W[t+'_atr_D']:.1f}倍）"
    txt = (f"K10 {JP[sg]}の先の日足・週足の壁：" + (f"{lv[0]:.3f}（{lv[1]} {lv[2]}）まで {f('level')}" if lv else "データの中に無い（データは2022年2月から）")
           + f"\n　　先のキリ番：{W['round']:.0f}円 まで {f('round')}　※『ATR×3以内なら入らない』のどの足のATRかは資料にない")
    fig.text(.055, 1 - 25.5 / 29 - .0, txt, fontsize=20, va="top", ha="left", linespacing=1.8, bbox=dict(fc="#fff6d0", ec="#999"))
    save(fig, f"{sc['tag']}_lines")


def main(want):
    m1 = gen.load_m1()
    for sc in scene_list():
        if want and sc["tag"] not in want: continue
        F = upper.frames(m1, sc["T"])
        if sc["group"] == "leg":
            fig = figure(sc, 11, "波（K31）の見直しだけ"); leg_panel(axes(fig, 2.2, 7.6), sc, F); save(fig, f"{sc['tag']}_leg")
        else:
            dir_sheet(sc, F); lines_sheet(sc, F)
        print(sc["tag"], "done", flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
