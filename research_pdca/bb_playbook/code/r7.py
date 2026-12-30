"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない。
第 7 回(PLAN_R7.md の順番 1・2)。合図 190 回を 1 回も捨てず、資料の 19 項目を ○ / × / 分からない / 対象外 で記録する。
勝ち負け・出方は計算しない。   python -B r7.py items | cut | draw"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE_CODE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE_CODE))
sys.path.insert(0, str(HERE_CODE.parents[2] / "scripts"))
import picture_gate                                                          # noqa: E402
from signals import (PAIRS, TABLES, HERE, NOTE, JST, REGIME_JA, load, context, attach, gap_starts, write, np, pd)   # noqa: E402

OUT = HERE.parent.parent / "docs" / "research" / "bb_playbook_r7"
P = [f"P{i:02d}" for i in range(1, 20)]
DATES = ["signal_utc", "signal_jst", "entry_utc", "entry_jst", "ctx_bar_utc"]
yn = lambda v: "○" if v else "×"                                             # noqa: E731

# 項目: (使った列, 決め方, 種類)
ALWAYS, REAL = "作り方で必ず○(見分けにならない)", "場面で答えが分かれる"
SOURCE = {
    "P01": ("sma21, sd", "B02", ALWAYS),
    "P02": ("slope, tactic, side", "B12 B44", REAL),
    "P03": ("env", "B05 B45(スクイーズは P05 と同じ関数)", REAL),
    "P04": ("env, exp_up/exp_down, tactic", "B05 B45", REAL),
    "P05": ("flat_u2 flat_l2 flat_u3 flat_l3 centre_range", "B26 B40 B41 B45。戦術②は対象外", REAL),
    "P06": ("touch_i, low_i, swing, k", "B06 B14。合図を作る条件そのもの。戦術②は対象外", ALWAYS),
    "P07": ("center_pips, band2_pips", "B42。戦術②は対象外", REAL),
    "P08": ("(なし)", "入った後に見る(B34 B45)。撤退の動きは test_exits.py で確かめる", "対象外"),
    "P09": ("p09_bar_i, p09_bars", "B05 B45。戦術①は対象外", REAL),
    "P10": ("dip_i, p10_bars", "B07 B45。戦術①は対象外", REAL),
    "P11": ("p11_rise_sigma, p11_bars_bounce_to_3, p11_third_dist", "B17 B40 B43。戦術①は対象外", REAL),
    "P12": ("(なし)", "戦術③の条件。190 回に戦術③は入っていない", "対象外"),
    "P13": ("ha_o, ha_c, low_i, k", "B13 B44", REAL),
    "P14": ("ctx_dir(60 分足の傾き)", "B11 B24", REAL),
    "P15": ("stop, swing", "B37。損切りをその決まりで置いている", ALWAYS),
    "P16": ("center_pips, band2_pips", "B10 B42", "190 回全部 ○(見分けになっていない)"),
    "P17": ("rr_2sigma(P17_2sigma)", "B10。反対の 2σ まで ÷ 損切り ≥ 2", REAL),
    "P18": ("P14, P04, P17, P13", "B44", REAL),
    "P19": ("side", "買いの決まりを上下反転して同じコードで見ている。買いは対象外", ALWAYS),
}


def squeeze(x, k):
    """B45:スクイーズの決め方はこの 1 つ(P03・P04・P05 と両方の戦術で同じ)。-> (当たるか, 各線の動き÷今の幅)"""
    rng = {n: (x[n][k - 20:k + 1].max() - x[n][k - 20:k + 1].min()) / (4 * x["sd"][k]) for n in ("u2", "l2", "u3", "l3", "sma")}
    return max(rng[n] for n in ("u2", "l2", "u3", "l3")) <= 0.25 and rng["sma"] <= 0.1, rng


def items(s, b, x):
    """合図の足 k まで(と入る値段)だけで 19 項目の答えと数字を作る。"""
    rows = []
    for r in s.itertuples():
        k, sg, t1 = int(r.k), 1 if r.side == "buy" else -1, r.tactic == "T1"
        assert b.t.iat[k] == r.signal_utc
        sq, rng = squeeze(x, k)
        env = "squeeze" if sq else "up" if x["exp_up"][k] else "down" if x["exp_down"][k] else "neither"
        lo = b.l.values if sg > 0 else -b.h.values
        c, m, sd = sg * b.c.values, sg * x["sma"], x["sd"]
        blue = sg * x["ha_c"] > sg * x["ha_o"]
        low_i = int(r.low_i)
        a = dict.fromkeys(P, "対象外")
        q = dict(flat_u2=rng["u2"], flat_l2=rng["l2"], flat_u3=rng["u3"], flat_l3=rng["l3"], centre_range=rng["sma"],
                 exp_signal=yn(x["exp_up"][k] if sg > 0 else x["exp_down"][k]),
                 p11_rise_sigma=np.nan, p11_bars_bounce_to_3=np.nan, p11_third_dist=np.nan, p11_peak_i=-1, env=env, p09_bar_i=-1, p09_bars=0, p10_bars=np.nan,
                 bars_3_to_signal=k - low_i)
        opp = x["exp_down"][k] if sg > 0 else x["exp_up"][k]
        a["P01"] = yn(np.isfinite(x["sma"][k]) and x["sd"][k] > 0)
        a["P02"] = yn(abs(r.slope) <= 0.1 if t1 else sg * r.slope > 0.1)
        a["P03"] = "分からない" if env == "neither" else "○"
        if t1:
            a["P04"] = yn(sq)
            a["P05"] = yn(sq)
            i = int(r.touch_i)
            a["P06"] = yn(lo[i] <= m[i] - 2 * sd[i] and low_i < k and lo[low_i:k + 1].min() >= lo[low_i])
            a["P07"] = yn(r.center_pips > 0 and r.band2_pips > 0)
        else:
            a["P04"] = yn(not opp)
            d, bi = int(r.dip_i), int(r.bounce_i)
            trend = x["exp_up"] if sg > 0 else x["exp_down"]
            near = [i for i in range(d - 42, bi) if lo[i] <= m[i] - 2.8 * sd[i]]   # -3σ 付近(B07)に着いた足
            side_bars = np.flatnonzero(c[:d + 1] > m[:d + 1])               # 終値が中心線の入る向き側にあった足
            last = int(side_bars[-1])
            good = [i for i in range(d - 21, min(last + 1, d)) if trend[i] and c[i] - m[i] >= sd[i]]
            q.update(p09_bar_i=good[-1] if good else -1, p09_bars=len(good), p10_bars=d - last)
            a["P09"] = yn(bool(good))
            a["P10"] = yn(bool(near) and d - last <= 5)
            pos = (c[bi:low_i] - (m[bi:low_i] - 2 * sd[bi:low_i])) / sd[bi:low_i]
            p = bi + int(np.argmax(pos))
            dist = (lo[low_i] - (m[low_i] - 2 * sd[low_i])) / (4 * sd[low_i])
            q.update(p11_rise_sigma=pos.max(), p11_bars_bounce_to_3=low_i - bi, p11_third_dist=dist, p11_peak_i=p)
            a["P11"] = yn(pos.max() >= 1.0 and abs(dist) <= 0.1 and lo[low_i] >= lo[d])
        a["P13"] = yn(blue[k] and any(blue[i] and not blue[i - 1] for i in range(low_i + 1, k + 1)))
        a["P14"] = yn(r.ctx_dir != ("down" if sg > 0 else "up"))
        a["P15"] = yn(sg * (r.swing - r.stop) > 0)
        a["P16"] = yn(r.center_pips > 0 or r.band2_pips > 0)
        a["P17"] = yn(r.rr_2sigma >= 2)
        four = [a[n] for n in ("P14", "P04", "P17", "P13")]
        a["P18"] = "×" if "×" in four else "○" if all(v == "○" for v in four) else "分からない"
        a["P19"] = "対象外" if sg > 0 else "○"
        rows.append(dict(id=r.id, tactic=r.tactic, side=r.side, signal_utc=r.signal_utc, signal_jst=r.signal_jst, k=k, **a, **q,
                         stop_pips=r.stop_pips, target2_pips=r.band2_pips, rr_2sigma=r.rr_2sigma))
    return pd.DataFrame(rows)


def base():
    s = pd.read_csv(TABLES / "signals_6_M5H1.csv", comment="#", parse_dates=DATES)
    s["release_types"] = s.release_types.fillna("")
    assert len(s) == 190
    return s


def make_items():
    s = base()
    b, _, x, _, _ = context(load(), "M5H1")
    t = items(s, b, x)
    assert len(t) == 190 and (t.P17 == s.P17_2sigma).all()
    write(t, "items_r7.csv")
    text = {a[0]: a[1].split(",「")[0] for a in (ln.split(",", 1) for ln in (HERE / "ITEMS.csv").read_text(encoding="utf-8").splitlines()[1:]) if len(a) == 2}
    write(pd.DataFrame([dict(id=p, 項目=text[p], 使った列=v[0], 決め方=v[1], 種類=v[2],
                             **{n: int((t[p] == n).sum()) for n in ("○", "×", "分からない", "対象外")}) for p, v in SOURCE.items()]),
          "items_r7_source.csv")
    print(pd.DataFrame({p: t[p].value_counts() for p in P}).T.fillna(0).astype(int).to_string())
    for tac in ("T1", "T2"):
        print(tac, len(t[t.tactic == tac]), t[(t.tactic == tac)].groupby("side").size().to_dict())
    z = t[t.P17 == "○"]
    print("35:", len(z), z.groupby(["tactic", "side"]).size().to_dict(), "P18", z.P18.value_counts().to_dict())
    t2 = t[t.tactic == "T2"]
    print("P11 rise 四分位", t2.p11_rise_sigma.quantile([.25, .5, .75]).round(2).tolist(), "反発→③", t2.p11_bars_bounce_to_3.median())
    t1 = t[t.tactic == "T1"]
    print("P05 中心も0.25なら ○", int((t1[["flat_u2", "flat_l2", "flat_u3", "flat_l3", "centre_range"]].max(axis=1) <= .25).sum()))


def cut():
    """1 回ずつ、合図の足が閉じた所(+入る足の最初の 1 分の始値)でデータを切って作り直し、19 項目と数字が同じか。"""
    s, m1 = base(), load()
    ref = pd.read_csv(TABLES / "items_r7.csv", comment="#")
    gaps = gap_starts(m1)
    keys = P + ["flat_u2", "flat_l2", "flat_u3", "flat_l3", "centre_range", "p11_rise_sigma", "p11_bars_bounce_to_3", "p11_third_dist", "stop_pips", "target2_pips", "rr_2sigma"]
    bad = []
    for r, o in zip(s.itertuples(), ref.itertuples()):
        part = m1[(m1.t < r.entry_utc + pd.Timedelta(minutes=5)) & (m1.t >= r.signal_utc - pd.Timedelta(days=15))]
        part = part.drop(part.index[part.t >= r.entry_utc][1:]).reset_index(drop=True)     # 入る足は最初の 1 分だけ
        b, _, x, _, rows = context(part, "M5H1")
        got = [g for g in rows if g["signal_utc"] == r.signal_utc and g["tactic"] == r.tactic and g["side"] == r.side]
        if not got:
            bad.append((r.id, "合図が出ない"))
            continue
        a = attach(b, got, gaps[gaps <= np.datetime64(r.entry_utc)], "M5H1")
        a["id"] = r.id
        new = items(a, b, x).iloc[0]
        diff = [c for c in keys if not (new[c] == getattr(o, c) if isinstance(new[c], str) else
                                        (pd.isna(new[c]) and pd.isna(getattr(o, c))) or abs(new[c] - getattr(o, c)) < 1e-5)]
        if diff:
            bad.append((r.id, diff))
    print("後を切った点検", len(s), "回 / 違う", len(bad), bad[:10])


SHORT = {"P01": "21本平均と±2σ±3σ", "P02": "中心線の向き", "P03": "収縮か拡散か決まる", "P04": "環境と手法が合う", "P05": "①全部の線が平行",
         "P06": "①±2σで止まった", "P07": "①利確の線が先にある", "P08": "①急拡大で撤退(後の話)", "P09": "②拡散の中", "P10": "②±3σ付近へ急落/急騰",
         "P11": "②一度戻って再び±2σ", "P12": "③5EMAの手法", "P13": "平均足の色が変わった", "P14": "60分足が逆でない", "P15": "損切りは直近の先",
         "P16": "利確の線が先にある", "P17": "利確が損切りの2倍以上", "P18": "4つの確認", "P19": "売りは買いの逆"}


def picks():
    t = pd.read_csv(TABLES / "items_r7.csv", comment="#")
    ok = t[t.P17 == "○"].sort_values(["signal_utc", "tactic", "side"]).reset_index(drop=True)
    pick = lambda z: z.iloc[[int(len(z) / 6 / 2 + j * len(z) / 6) for j in range(6)]]       # noqa: E731
    first = pick(ok)
    return pd.concat([first, pick(ok.drop(first.index))]).assign(picture=[f"R7_{i:03d}" for i in range(1, 13)])


def draw_all(todo=None, sig=None, ctx=None, out=OUT, top=None, extra_fn=None):
    """引数なし=第 7 回の 12 枚。第 8 回(r8.py)は回の表・合図・足・置き場所・4 つの確認を渡す。"""
    import draw as D                                                          # matplotlib の設定と足の描き方
    plt, Image = D.plt, D.Image
    out.mkdir(parents=True, exist_ok=True)
    s = (base() if sig is None else sig).set_index("id")
    b, h, x, y, _ = context(load(), "M5H1") if ctx is None else ctx
    for it in (picks() if todo is None else todo).to_dict("records"):
        r = s.loc[it["id"]]
        buy = r.side == "buy"
        sg, k, t1, t3 = 1 if buy else -1, int(r.k), r.tactic == "T1", r.tactic == "T3"
        fig = plt.figure(figsize=(19.2, 10.8), dpi=100)
        head = picture_gate.headline(sg, r.entry, r.stop, r.target_2sigma)
        ok = picture_gate.check(sg, r.entry, r.stop, r.target_2sigma)[0]
        fig.text(.01, .977, f"{it['picture']}  ドル円  {D.NAMES[r.tactic]}  {'買い' if buy else '売り'}  合図 {r.signal_jst:%Y-%m-%d %H:%M}(日本時間)",
                 fontsize=17, va="center")
        fig.text(.64, .977, head, fontsize=17 if ok else 15.5, va="center", color="#006400" if ok else "#d00000")
        fig.text(.01, .946, NOTE + "。王道の検証ではない。勝ち負けは計算していない。合図の足が閉じた後の足は描いていない。", fontsize=12, color="#8b0000", va="center")
        left = fig.add_axes([.035, .065, .215, .815])
        ax = fig.add_axes([.285, .065, .475, .815])
        j = int(h.index[h.t == r.ctx_bar_utc][0])
        h0 = max(0, j - 79)
        i = np.arange(j + 1 - h0)
        D.bands(left, i, y, h0, j + 1)
        D.candles(left, i, *(h[n].values[h0:j + 1] for n in "ohlc"), "#1a9850", "#d73027")
        left.axhline(r.close, color="black", lw=.9, ls=":")
        left.text(1, r.close, "合図の時の値段", fontsize=11, va="bottom", bbox=dict(fc="white", ec="none", pad=0, alpha=.8))
        left.set_title(f"60分足  中心線 {D.DIR_JA[r.ctx_dir]}(傾き {r.ctx_slope:+.2f})\n実線=±2σ 点線=±3σ 桃=21本平均", fontsize=12)
        left.set_xticks([0, (j - h0) // 2, j - h0], [f"{h.t.iat[h0 + t] + JST:%m/%d\n%H:%M}" for t in (0, (j - h0) // 2, j - h0)], fontsize=10)
        first = int(r.cross_i if t3 else r.touch_i if t1 else r.dip_i)
        start = min(k - 74, first - 8)
        n = k - start + 1
        i = np.arange(n)
        D.bands(ax, i, x, start, k + 1, ema=True)
        ax.vlines(i, b.l.values[start:k + 1], b.h.values[start:k + 1], color="#999999", lw=.7, zorder=2.5)
        ho, hc = x["ha_o"][start:k + 1], x["ha_c"][start:k + 1]
        ax.bar(i, np.maximum(np.abs(hc - ho), .0015), bottom=np.minimum(ho, hc), width=.65, color=np.where(hc > ho, "#2b6fe0", "#e0453a"), zorder=3)
        ax.set_title("5分足(平均足 青=上げ 赤=下げ。灰の細線=本当の高値安値。茶=5EMA)\n黄色=平行かを見る 21 本。紫の◆=P09 で数えた拡散の足(最後の 1 本)", fontsize=12)
        vals = [b.l.values[start:k + 1].min(), b.h.values[start:k + 1].max(), r.stop, r.target_2sigma, r.entry, ho.min(), ho.max(),
                x["l3"][start:k + 1].min(), x["u3"][start:k + 1].max()]
        lo, hi = min(vals), max(vals)
        pad = (hi - lo) * .06
        ax.set_ylim(lo - pad * (3.6 if buy else 1.5), hi + pad * (1.5 if buy else 3.6))
        xmax = n + 1 + .5 * n
        ax.set_xlim(-1, xmax)
        ax.axvline(n - .5, color="gray", lw=1, ls=":")
        ax.axvspan(n - 21.5, n - .5, color="#ffd54a", alpha=.18, lw=0, zorder=0)
        ticks = list(range(n - 1, -1, -max(12, n // 6)))[::-1]
        ax.set_xticks(ticks, [f"{b.t.iat[start + t] + JST:%H:%M}" for t in ticks], fontsize=10)
        real = b.l.values if buy else b.h.values
        low, far = ("安値", "-") if buy else ("高値", "+")
        if t3:
            side = "上" if buy else "下"
            marks = [(first, f"① 足が中心線を{side}へ抜けた"), (k, f"② 5EMAが{side}へ抜けた(合図)"), (int(r.low_i), f"直近の{low}(10本)")]
            ax.plot(first - start, b.c.values[first], "s", ms=10, mfc="none", mec="#7b1fa2", mew=2, zorder=7)
            ax.plot(k - start, x["ema"][k], "o", ms=10, mfc="none", mec="#8d6e00", mew=2, zorder=7)
        elif t1:
            marks = [(first, f"① {far}2σに到達"), (int(r.low_i), f"② 直近の{low}"), (k, "③ 合図の足")]
        else:
            marks = [(first, f"① {far}3σ付近"), (int(r.bounce_i), "② 反発"),
                     (int(it["p11_peak_i"]), f"戻り {it['p11_rise_sigma']:.1f}σ"), (int(r.low_i), f"③ もう一度{far}2σ"), (k, "④ 合図の足")]
        marks.sort(key=lambda m: m[0])
        xs = np.linspace(.09, .62, len(marks))
        for q, (bar, text) in enumerate(marks):
            yy = (.04 + .06 * (q % 2)) if buy else (.96 - .06 * (q % 2))
            px = bar - start
            val = b.c.values[bar] if text.startswith("戻り") or (t3 and text.startswith("①")) else x["ema"][bar] if t3 and text.startswith("②") else real[bar]
            ax.annotate(text, (px, val), xytext=(xs[q], yy), textcoords="axes fraction", ha="center", va="center", fontsize=12.5, zorder=9,
                        bbox=dict(fc="white", ec="black", pad=2), arrowprops=dict(arrowstyle="->", color="black", lw=1))
        if not t1 and not t3 and it["p09_bar_i"] >= start:
            pb = int(it["p09_bar_i"])
            ax.plot(pb - start, b.c.values[pb], "D", ms=8, color="#7b1fa2", mec="white", zorder=7)
        ax.plot(int(r.low_i) - start, r.swing, "o", ms=11, mfc="none", mec="black", mew=1.8, zorder=6)
        ax.plot(n, r.entry, "*", ms=21, color="gold", mec="black", zorder=8)
        labels = [(r.entry, "★" + picture_gate.entry_label(sg, r.entry, r.stop, r.target_2sigma).replace("(", "\n(") + f" {r.entry:.3f}\n(次の足の始値)", "black"),
                  (r.stop, f"損切り {r.stop:.3f}\n{r.stop_pips:.1f} pips", "#8b0000"),
                  (r.target_2sigma, f"利確 {'+' if buy else '-'}2σ {r.target_2sigma:.3f}\n{r.band2_pips:.1f} pips = {r.rr_2sigma:.1f}倍", "#006400"),
                  (r.target_center, f"(中心線 {r.target_center:.3f}\n{r.center_pips:+.1f} pips = {r.rr_center:.1f}倍)", "#c2185b")]
        for val, _, color in labels[1:]:
            ax.hlines(val, n - 14, n + 3, colors=color, lw=2, ls="--", zorder=5)
        labels.sort(key=lambda v: v[0])
        y0, y1 = ax.get_ylim()
        gap, pos = (y1 - y0) * .075, []
        for val, *_ in labels:
            pos.append(max(val, pos[-1] + gap) if pos else val)
        shift = max(0, pos[-1] - (y1 - gap))
        for p, (val, text, color) in zip(pos, labels):
            ax.annotate(text, (n if text.startswith("★") else n + 3, val), xytext=(n + .12 * n, p - shift), textcoords="data", fontsize=11.5, color=color,
                        va="center", arrowprops=dict(arrowstyle="-", color=color, lw=.8), bbox=dict(fc="white", ec=color, pad=2), zorder=8)
        lines = []
        for p in P:
            extra = ""
            if p == "P02":
                extra = f" {r.slope:+.2f}"
            elif p == "P03":
                extra = f" {REGIME_JA[it['env']].replace('エクスパンション', '拡散')}"
            elif p == "P05" and t1:
                extra = f" 線の動き{max(it[c] for c in ('flat_u2', 'flat_l2', 'flat_u3', 'flat_l3')):.2f} 中心{it['centre_range']:.2f}"
            elif p == "P09" and not t1 and not t3:
                extra = f" 数えた足 {int(it['p09_bars'])}本"
            elif p == "P10" and not t1 and not t3:
                extra = f" 中心線から{int(it['p10_bars'])}本"
            elif p == "P11" and not t1 and not t3:
                extra = f" 戻り{it['p11_rise_sigma']:.1f}σ {int(it['p11_bars_bounce_to_3'])}本 ③差{it['p11_third_dist']:+.2f}"
            if extra_fn:
                extra = extra_fn(p, it, extra)
            lines.append((f"{p} {it[p]:　<1} {SHORT[p]}{extra}", it[p]))
        y0_list, step = (.862, .0315) if not top else (.732, .028)
        if top:
            for q, (text, ans) in enumerate(top(it)):
                fig.text(.772, .915 - q * .028, text, fontsize=14 if q == 0 else 13, va="top", color="#006400" if ans == "○" else "#d00000")
        fig.text(.772, .895 if not top else .762, "資料の 19 項目", fontsize=14, va="top")
        for q, (text, ans) in enumerate(lines):
            fig.text(.772, y0_list - q * step, text, fontsize=11.5, va="top", color={"×": "#d00000", "分からない": "#a05a00", "対象外": "#888888"}.get(ans, "black"))
        num = [f"損切り {r.stop_pips:.1f}pips・利確 {r.band2_pips:.1f}pips・{r.rr_2sigma:.1f}倍",
               f"バンド幅 {r.band_width_pips:.1f}pips・スプレッド {r.spread_pips:.1f}pips",
               *([f"注意:発表±60分 {r.release_types}"] if r.release_60m == "○" else []), *(["注意:窓・空きの後60分以内"] if r.after_gap == "○" else [])]
        fig.text(.772, y0_list - 19 * step - .012, "\n".join(num), fontsize=11.5, va="top", linespacing=1.6)
        path = out / f"{it['picture']}.png"
        fig.savefig(path)
        plt.close(fig)
        for colors in (128, 64, 32):
            Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
            if path.stat().st_size <= 300_000:
                break
        print(it["picture"], it["id"], it["side"], path.stat().st_size)


if __name__ == "__main__":
    {"items": make_items, "cut": cut, "draw": draw_all}[sys.argv[1]]()
