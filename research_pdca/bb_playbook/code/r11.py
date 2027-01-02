"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない。
第 11 回(PLAN_R11.md)。バンド・届いたか・スクイーズ/拡散・現在地・利確の線は 60 分足。5 分足は合図と損切りだけ。戦術①②、M5+H1 だけ。
2022-09-01〜2023-02-28。勝ち負け・入った後の値動きは計算も表示もしない。
  python -B r11.py places | compare | cut 開始 終了 | draw [開始 終了]"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
CODE = Path(__file__).resolve().parent
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE.parents[2] / "scripts"))
from numpy.lib.stride_tricks import sliding_window_view                      # noqa: E402
import picture_gate                                                          # noqa: E402
from signals import (TABLES, HERE, NOTE, JST, PIP, START, END, STOP_BUF, load, bars, indicators, gap_starts, write, np, pd)   # noqa: E402
import r7                                                                    # noqa: E402
import r8                                                                    # noqa: E402
import r9                                                                    # noqa: E402

OUT = HERE.parent.parent / "docs" / "research" / "bb_playbook"
H = pd.Timedelta(hours=1)
M5 = pd.Timedelta(minutes=5)
yn = r7.yn


def prepare(m1):
    """b=5 分足, h=60 分足。j=その 5 分足がある時間より前の最後の 60 分足, jc=5 分足が閉じた時に閉じている最後の 60 分足。
    v=5 分足ごとの「今見える」60 分足の線(閉じた 20 本の終値 + 今の 5 分足の終値)。"""
    b, h = bars(m1, M5), bars(m1, H)
    x, y = indicators(b), indicators(h)
    ht = h.t.values
    j = np.searchsorted(ht, b.t.dt.floor("60min").values) - 1
    jc = np.searchsorted((h.t + H).values, (b.t + M5).values, side="right") - 1
    v = {n: np.full(len(b), np.nan) for n in ("sma", "sd", "u2", "l2", "u3", "l3")}
    ok = j >= 19
    w = np.c_[sliding_window_view(h.c.values, 20)[j[ok] - 19], b.c.values[ok]]
    v["sma"][ok], v["sd"][ok] = w.mean(axis=1), w.std(axis=1)
    for n, m in (("u2", 2), ("l2", -2), ("u3", 3), ("l3", -3)):
        v[n] = v["sma"] + m * v["sd"]
    sq = np.zeros(len(h), bool)
    for i in range(41, len(h)):
        sq[i] = r7.squeeze(y, i)[0]
    return b, h, x, y, j, jc, v, sq


def detect(lo, c, m, sd, lo2, lo3, blue, flip, cross, hour, j, squeeze_at, trend_h):
    """買いの向きの値で、場所を全部返す。hour=その 5 分足がある 60 分足の番号(期限の本数)。
    squeeze_at=5 分足ごとの「閉じた 60 分足がスクイーズ」, trend_h=60 分足ごとの順向きの拡散。足 i は i までの値だけ。"""
    out, t1, t2 = [], None, None

    def close(p, i, status, k=-1):
        out.append(dict(p, k=k, end_i=i, status=status))

    valid = np.flatnonzero(np.isfinite(lo2) & (j >= 60))
    for i in range(int(valid[0]) if len(valid) else len(c), len(c)):
        trig = flip[i] or cross[i]
        # 戦術①(B06 B14)
        if t1 and hour[i] - hour[t1["low_i"]] > 21:
            close(t1, i, "期限切れ")
            t1 = None
        if t1 is None:
            if lo[i] <= lo2[i] and squeeze_at[i]:
                t1 = dict(tactic="T1", start_i=i, low_i=i, low=lo[i], dip_i=-1, bounce_i=-1, dip=np.nan)
        elif lo[i] < t1["low"]:
            t1.update(low=lo[i], low_i=i)
        if t1 and trig and i > t1["low_i"]:
            close(t1, i, "合図", i)
            t1 = None
        # 戦術②(B07 B15-B19)
        near3 = lo[i] <= lo3[i] + 0.2 * sd[i]
        if t2 and hour[i] - hour[t2["dip_i"]] > 42:
            close(t2, i, "期限切れ")
            t2 = None
        if t2 and lo[i] <= t2["dip"]:
            if near3 or t2["stage"] == "dip":
                t2.update(stage="dip", dip=lo[i], dip_i=i, low=lo[i], low_i=i, bounce_i=-1)
            else:
                close(t2, i, "急落の安値を割った")
                t2 = None
        elif t2 is None:
            if near3 and trend_h[j[i]]:                                      # B15:1 本前の 60 分足が順向きの拡散
                t2 = dict(tactic="T2", stage="dip", start_i=i, dip=lo[i], dip_i=i, low=lo[i], low_i=i, bounce_i=-1)
        elif t2["stage"] == "dip":
            if blue[i] and c[i] > lo2[i]:
                t2.update(stage="bounced", bounce_i=i, low=np.inf, low_i=-1, touch2=False)
        else:
            if lo[i] < t2["low"]:
                t2.update(low=lo[i], low_i=i)
            if lo[i] <= lo2[i] + 0.2 * sd[i]:
                t2["touch2"] = True
            if trig and t2["touch2"] and i > t2["low_i"]:
                close(t2, i, "合図", i)
                t2 = None
    for p in (t1, t2):
        if p:
            close(p, len(c) - 1, "期間の終わり")
    return out


def places(prep, buf_h1=False):
    """場所 1 つ = 1 行。合図があれば 4 つの確認・値段・幅。buf_h1=True は損切りの「少し下」を 60 分足の幅にした場合(比べるだけ)。"""
    b, h, x, y, j, jc, v, sq = prep
    trend = {1: y["exp_up"], -1: y["exp_down"]}
    rows = []
    n = len(b)
    for sg, side in ((1, "buy"), (-1, "sell")):
        lo = b.l.values if sg > 0 else -b.h.values
        c, m, e = sg * b.c.values, sg * x["sma"], sg * x["ema"]
        hc, ho = sg * x["ha_c"], sg * x["ha_o"]
        blue = hc > ho
        flip = np.r_[False, blue[1:] & ~blue[:-1]]
        cross = np.r_[False, (e[1:] > m[1:]) & (e[:-1] <= m[:-1])]
        vm, vl2, vl3 = sg * v["sma"], sg * v["sma"] - 2 * v["sd"], sg * v["sma"] - 3 * v["sd"]
        found = detect(lo, c, vm, v["sd"], vl2, vl3, blue, flip, cross, j + 1, j, sq[jc], trend[sg])
        for p in found:
            si, k = p["start_i"], p["k"]
            if b.t.iat[si] + M5 < START:
                continue
            at = k if k >= 0 else si
            q = int(jc[at])
            t1 = p["tactic"] == "T1"
            move, direction = r9.h1_move(y, q)
            opp = bool(trend[-sg][q])
            a1 = yn(direction != ("down" if sg > 0 else "up"))
            a2 = yn(bool(sq[q]) if t1 else not opp)
            row = dict(tactic=p["tactic"], side=side, status=p["status"], start_utc=b.t.iat[si], start_jst=b.t.iat[si] + JST,
                       signal_utc=b.t.iat[k] if k >= 0 else pd.NaT, signal_jst=b.t.iat[k] + JST if k >= 0 else pd.NaT,
                       h1_bar_utc=h.t.iat[q], h1_env="squeeze" if sq[q] else "up" if y["exp_up"][q] else "down" if y["exp_down"][q] else "neither",
                       h1_move5=move, h1_dir=direction, here_sigma=(b.c.iat[at] - y["sma"][q]) / y["sd"][q],
                       c1=a1, c2=a2, c3="分からない", c4="×", enter="×",
                       start_i=si, low_i=p["low_i"], dip_i=p["dip_i"], bounce_i=p["bounce_i"], k=k, end_i=p["end_i"])
            if k >= 0 and k + 1 < n:
                width = 4 * (y["sd"][q] if buf_h1 else x["sd"][k])            # B54
                entry = b.ao.iat[k + 1] if sg > 0 else b.o.iat[k + 1]
                spread = b.ao.iat[k + 1] - b.o.iat[k + 1]
                swing = sg * p["low"]
                buf = STOP_BUF * width + spread
                stop = swing - sg * buf
                centre, far = v["sma"][k], v["u2" if sg > 0 else "l2"][k]
                risk = sg * (entry - stop) / PIP
                d1, d2 = sg * (centre - entry) / PIP, sg * (far - entry) / PIP
                r1, r2 = (d1 / risk, d2 / risk) if risk > 0 else (np.nan, np.nan)
                a3 = yn(r1 >= 2 - 1e-9 or r2 >= 2 - 1e-9)
                dip_stop = sg * (entry - (sg * p["dip"] - sg * buf)) / PIP if not t1 else np.nan
                row.update(c3=a3, c4="○", enter=yn(a1 == a2 == a3 == "○"), entry_utc=b.t.iat[k + 1], entry=entry, stop=stop, swing=swing,
                           target_centre=centre, target_far=far, stop_pips=risk, centre_pips=d1, far_pips=d2, rr_centre=r1, rr_far=r2,
                           spread_pips=spread / PIP, stop_pips_dip_low=dip_stop, trigger="both" if flip[k] and cross[k] else "heikin_flip" if flip[k] else "ema_cross",
                           p11_back=np.nan, p09=np.nan)
                if not t1:
                    bi, li = p["bounce_i"], p["low_i"]
                    back = bool(li > bi and np.max((c[bi:li] - vl2[bi:li]) / v["sd"][bi:li]) >= 1)        # B43
                    third = abs(lo[li] - vl2[li]) / (4 * v["sd"][li]) <= 0.1
                    row["p11_back"] = yn(back and third)
                    row["p09"] = yn(r8.p09(h, y, sg, int(j[p["dip_i"]]) + 1)[0])     # 急落の時間より前の 60 分足だけを見る(記録)
            rows.append(row)
    t = pd.DataFrame(rows).sort_values(["start_utc", "tactic", "side"]).reset_index(drop=True)
    t.insert(0, "id", [f"{a}-{i:04d}" for i, a in enumerate(t.tactic)])
    return t


def weeks(m1):
    mins = m1.t[(m1.t >= START) & (m1.t < END)]
    w = mins.dt.to_period("W-SAT").value_counts()
    return int((w >= 1440).sum())


def med(z, cols):
    return {c: (round(float(z[c].median()), 2) if len(z) else None) for c in cols}


def make_places():
    m1 = load()
    prep = prepare(m1)
    t = places(prep)
    gaps = gap_starts(m1)
    t["after_gap"] = ["" if pd.isna(e) else yn(np.any((gaps <= np.datetime64(e)) & (np.datetime64(e) - gaps < np.timedelta64(60, "m")))) for e in t.entry_utc]
    write(t, "r11_places.csv")
    nw = weeks(m1)
    alt = places(prep, buf_h1=True)
    cols = ["stop_pips", "centre_pips", "far_pips", "rr_centre", "rr_far"]
    print("週の数", nw)
    for tac, z in t.groupby("tactic"):
        s = z[z.c4 == "○"]
        e = z[z.enter == "○"]
        print(tac, "場所", len(z), z.side.value_counts().to_dict(), z.status.value_counts().to_dict())
        print("  合図", len(s), "○の数", {f"c{i}": int((s[f"c{i}"] == "○").sum()) for i in (1, 2, 3, 4)}, "4つ全部", len(e), e.side.value_counts().to_dict(),
              "週あたり 場所", round(len(z) / nw, 1), "合図", round(len(s) / nw, 1), "入る", round(len(e) / nw, 2))
        print("  合図の中央値", med(s, cols), "スプレッド÷損切り", round(float((s.spread_pips / s.stop_pips).median()), 3))
        print("  入るの中央値", med(e, cols), "スプレッド÷損切り", round(float((e.spread_pips / e.stop_pips).median()), 3) if len(e) else None)
        print("  利確2倍:中心線で", int((s.rr_centre >= 2).sum()), "反対の2σで", int((s.rr_far >= 2).sum()), "中心線がもう後ろ", int((s.centre_pips <= 0).sum()),
              "損切り≤0", int((s.stop_pips <= 0).sum()))
        print("  引き金", s.trigger.value_counts().to_dict(), "入る回の引き金", e.trigger.value_counts().to_dict())
        print("  場所のあった別々の時間(60分足)", z.assign(hh=z.start_utc.dt.floor("60min")).drop_duplicates(["side", "hh"]).shape[0],
              "入るの別々の日(側ごと)", e.assign(d=e.start_jst.dt.date).drop_duplicates(["side", "d"]).shape[0])
        a = alt[(alt.tactic == tac) & (alt.enter == "○")]
        print("  比べ:少し下を60分足の幅にすると入る", len(a))
        if tac == "T2":
            print("  記録:入るのうち P11(戻り)○", int((e.p11_back == "○").sum()), "P09○", int((e.p09 == "○").sum()))
        print("  入る回:窓の後", int((e.after_gap == "○").sum()), "現在地(σ)", med(e, ["here_sigma"]), "60分足", e.h1_env.value_counts().to_dict())


def compare():
    """第 9 回(5 分足のバンド)の数。"""
    m1 = load()
    _, _, _, _, s = r9.build(m1)
    old = pd.read_csv(TABLES / "items_r9.csv", comment="#")
    nw = weeks(m1)
    for tac in ("T1", "T2"):
        z = s[s.tactic == tac]
        e = z[z.id.isin(old.id[old.enter == "○"])]
        print("第9回", tac, "合図", len(z), "入る", len(e), "週あたり 合図", round(len(z) / nw, 1), "中央値(合図)",
              med(z, ["stop_pips", "center_pips", "band2_pips", "rr_center", "rr_2sigma"]), "スプレッド÷損切り", round(float((z.spread_pips / z.stop_pips).median()), 3))
        print("     中央値(入る)", med(e, ["stop_pips", "center_pips", "band2_pips", "rr_center", "rr_2sigma"]))


def cut(lo, hi):
    """合図の足が閉じた所(+入る足の最初の 1 分)で後を全部切って作り直し、その場所の答えと値段が同じか。"""
    ref = pd.read_csv(TABLES / "r11_places.csv", comment="#", parse_dates=["start_utc", "signal_utc", "entry_utc"])
    sig = ref[ref.c4 == "○"]
    pick = sig.sort_values("signal_utc")                                  # 合図は全部
    m1 = load()
    mt = m1.t.values
    keys = ["tactic", "side", "start_utc", "h1_env", "h1_move5", "here_sigma", "c1", "c2", "c3", "c4", "enter", "entry", "stop",
            "target_centre", "target_far", "stop_pips", "rr_centre", "rr_far"]
    bad, done = [], 0
    for o in pick.iloc[lo:hi].itertuples():
        i1 = int(np.searchsorted(mt, np.datetime64(o.entry_utc + M5)))
        part = m1.iloc[:i1]
        part = part.drop(part.index[part.t >= o.entry_utc][1:]).reset_index(drop=True)
        new = places(prepare(part))
        got = new[(new.tactic == o.tactic) & (new.side == o.side) & (new.signal_utc == o.signal_utc)]
        done += 1
        if len(got) != 1:
            bad.append((o.id, "合図の数", len(got)))
            continue
        g = got.iloc[0]
        diff = [c for c in keys if not (g[c] == getattr(o, c) if isinstance(g[c], (str, pd.Timestamp)) else abs(g[c] - getattr(o, c)) < 1e-4)]
        if diff:
            bad.append((o.id, diff))
    print("後を切った点検", lo, "〜", lo + done, "/", len(pick), "違う", len(bad), bad[:8])


def picks(t):
    e = t[t.enter == "○"].sort_values(["signal_utc", "tactic", "side"])
    if len(e) > 6:
        e = e.iloc[[int(len(e) / 12 + i * len(e) / 6) for i in range(6)]]
    return e.assign(picture=[f"R11_{i + 1:03d}" for i in range(len(e))])


def draw(todo=None, prep=None, marks_fn=None):
    """引数なし=第 11 回。第 12 回は回の表・足・60 分足の印(番号, 値段, 文)を渡す。"""
    import draw as D
    plt, Image = D.plt, D.Image
    b, h, x, y, j, jc, v, sq = prepare(load()) if prep is None else prep
    if todo is None:
        todo = picks(pd.read_csv(TABLES / "r11_places.csv", comment="#", parse_dates=["start_utc", "signal_utc", "signal_jst", "h1_bar_utc"]))
    env_ja = {"squeeze": "スクイーズ", "up": "上向きの拡散", "down": "下向きの拡散", "neither": "どちらでもない"}
    for it in todo.itertuples():
        buy = it.side == "buy"
        sg, k, si, t1 = 1 if buy else -1, int(it.k), int(it.start_i), it.tactic == "T1"
        fig = plt.figure(figsize=(19.2, 10.8), dpi=100)
        ok = picture_gate.check(sg, it.entry, it.stop, it.target_far)[0] and it.enter == "○"
        fig.text(.01, .975, f"{it.picture}  ドル円  {D.NAMES[it.tactic]}  {'買い' if buy else '売り'}  合図 {it.signal_jst:%Y-%m-%d %H:%M}(日本時間)", fontsize=17, va="center")
        head = picture_gate.headline(sg, it.entry, it.stop, it.target_far)
        if not ok and not head.startswith("見送り"):
            head = "見送り(4つの確認がそろわない)"
        fig.text(.60, .975, head, fontsize=16 if ok else 15, va="center", color="#006400" if ok else "#d00000")
        fig.text(.01, .944, NOTE + "。王道の検証ではない。勝ち負けは計算していない。合図の足より後の足は描いていない。", fontsize=12, color="#8b0000", va="center")
        four = (f"① 60分足の中心線が逆でない {it.c1}(直近5本 {it.h1_move5:+.2f})   ② 環境が合う {it.c2}({getattr(it, 'env_text', env_ja[it.h1_env])})   "
                f"③ 利確が損切りの2倍以上 {it.c3}   ④ 5分足の合図 ○({D.TRIG[it.trigger].replace('中心線', '5分足の平均線')})   現在地 60分足の {it.here_sigma:+.1f}σ")
        fig.text(.01, .912, four, fontsize=13, va="center")
        left = fig.add_axes([.035, .075, .39, .77])
        ax = fig.add_axes([.475, .075, .375, .77])
        # 左:60 分足。閉じた足 + 今作っている足(合図の 5 分足まで)
        jj = int(j[k])
        hs = min([int(j[si]) + 1] + ([m[0] for m in marks_fn(it)] if marks_fn else []))
        h0 = max(0, min(jj - 70, hs - 12))
        part = np.flatnonzero((j[:k + 1] == jj))
        forming = (b.o.values[part[0]], b.h.values[part].max(), b.l.values[part].min(), b.c.values[k])
        ohlc = [np.r_[h[n].values[h0:jj + 1], f] for n, f in zip("ohlc", forming)]
        lines = {n: np.r_[y[n][h0:jj + 1], v[n][k]] for n in ("sma", "u2", "l2", "u3", "l3")}
        i = np.arange(len(lines["sma"]))
        D.bands(left, i, lines, 0, len(i))
        D.candles(left, i, *ohlc, "#1a9850", "#d73027")
        far = "-" if buy else "+"
        word = "安値" if buy else "高値"
        ext = b.l.values if buy else b.h.values
        if marks_fn:
            marks = []
        elif t1:
            marks = [(si, f"① 60分足の{far}2σに届いた"), (int(it.low_i), f"② 一番の{word}")]
        else:
            marks = [(int(it.dip_i), f"① {far}3σ付近(急{'落' if buy else '騰'})"), (int(it.bounce_i), "② 反発"), (int(it.low_i), f"③ もう一度{far}2σ")]
        pts = marks_fn(it) if marks_fn else [(int(j[bar]) + 1, ext[bar], text) for bar, text in marks]
        order = sorted(pts, key=lambda m: m[1], reverse=True)                # 上にある点ほど上の札(線が交差しない)
        for q, (hx, val, text) in enumerate(order):
            px = hx - h0
            left.plot(px, val, "o", ms=10, mfc="none", mec="black", mew=1.8, zorder=6)
            yy = .05 + .07 * (len(order) - 1 - q) if buy else .95 - .07 * q
            left.annotate(text, (px, val), xytext=(.2, yy), textcoords="axes fraction", fontsize=12.5, ha="center", va="center",
                          bbox=dict(fc="white", ec="black", pad=2), arrowprops=dict(arrowstyle="->", lw=1, relpos=(1, .5)), zorder=9)
        yl = left.get_ylim()
        room = (yl[1] - yl[0]) * .22
        left.set_ylim(yl[0] - (room if buy else 0), yl[1] + (0 if buy else room))
        left.set_title("60分足(バンドはこちら。実線=±2σ 点線=±3σ 桃=中心線)\n右端の足は作りかけ(合図の時まで)", fontsize=12.5)
        ticks = [0, len(i) // 3, 2 * len(i) // 3, len(i) - 1]
        left.set_xticks(ticks, [f"{(h.t.iat[h0 + q] if h0 + q <= jj else b.t.iat[k].floor('60min')) + JST:%m/%d\n%H:%M}" for q in ticks], fontsize=10)
        # 右:5 分足
        start = max(0, min(k - 74, si - 8))
        n = k - start + 1
        i = np.arange(n)
        side2, side3 = ("l2", "l3") if buy else ("u2", "u3")
        ax.plot(i, v[side2][start:k + 1], color=D.NAVY, lw=1.6)
        ax.plot(i, v[side3][start:k + 1], color=D.NAVY, lw=1.3, ls="--")
        ax.plot(i, v["sma"][start:k + 1], color=D.PINK, lw=1.8)
        D.candles(ax, i, *(b[q].values[start:k + 1] for q in "ohlc"), "#1a9850", "#d73027")
        ax.plot(n, it.entry, "*", ms=21, color="gold", mec="black", zorder=8)
        low_x = int(it.low_i) - start
        ax.plot(low_x, ext[int(it.low_i)], "o", ms=11, mfc="none", mec="black", mew=1.8, zorder=6)
        vals = [b.l.values[start:k + 1].min(), b.h.values[start:k + 1].max(), it.stop, it.entry, it.target_far, it.target_centre,
                np.nanmin(v[side3][start:k + 1]), np.nanmax(v[side3][start:k + 1])]
        lo, hi = min(vals), max(vals)
        pad = (hi - lo) * .08
        ax.set_ylim(lo - pad, hi + pad)
        ax.set_xlim(-1, n + 1 + .55 * n)
        ax.axvline(n - .5, color="gray", lw=1, ls=":")
        rr1 = picture_gate.check(sg, it.entry, it.stop, it.target_centre)[3]   # 見出しと同じ丸め方
        rr2 = picture_gate.check(sg, it.entry, it.stop, it.target_far)[3]
        labels = [(it.entry, f"★{picture_gate.entry_label(sg, it.entry, it.stop, it.target_far) if ok else '見送り'} {it.entry:.3f}\n(次の5分足の始値)", "black"),
                  (it.stop, f"損切り {it.stop:.3f}\n{it.stop_pips:.1f} pips", "#8b0000"),
                  (it.target_centre, f"利確1 60分足の中心線\n{it.target_centre:.3f}  {it.centre_pips:+.1f} pips = {rr1:.1f}倍", "#c2185b"),
                  (it.target_far, f"利確2 60分足の{'+' if buy else '-'}2σ\n{it.target_far:.3f}  {it.far_pips:.1f} pips = {rr2:.1f}倍", "#006400")]
        for val, _, color in labels[1:]:
            ax.hlines(val, max(0, n - n // 4), n * 1.04, colors=color, lw=2, ls="--", zorder=5)
        labels.sort(key=lambda q: q[0])
        y0, y1 = ax.get_ylim()
        gap, pos = (y1 - y0) * .08, []
        for val, *_ in labels:
            pos.append(max(val, pos[-1] + gap) if pos else max(val, y0 + gap / 2))
        shift = max(0, pos[-1] - (y1 - gap / 2))
        for p, (val, text, color) in zip(pos, labels):
            ax.annotate(text, (n if text.startswith("★") else n * 1.04, val), xytext=(n * 1.09, p - shift), textcoords="data", fontsize=12, color=color, va="center",
                        bbox=dict(fc="white", ec=color, pad=2), arrowprops=dict(arrowstyle="-", color=color, lw=.8), zorder=8)
        ax.annotate(f"直近の{word}(丸)", (low_x, ext[int(it.low_i)]), xytext=(.2, .04 if buy else .96), textcoords="axes fraction", fontsize=12, va="center",
                    bbox=dict(fc="white", ec="black", pad=2), arrowprops=dict(arrowstyle="->", lw=1), zorder=9)
        ax.annotate("合図の足", (n - 1, b.c.values[k]), xytext=(.55, .96 if buy else .04), textcoords="axes fraction", fontsize=12, va="center", ha="center",
                    bbox=dict(fc="white", ec="black", pad=2), arrowprops=dict(arrowstyle="->", lw=1), zorder=9)
        ax.set_title(f"5分足(合図と損切り)。青と桃の線は60分足の {far}2σ・{far}3σ(点線)・中心線", fontsize=12.5)
        ticks = list(range(n - 1, -1, -max(1, n // 6)))[::-1][-7:]
        ax.set_xticks(ticks, [f"{b.t.iat[start + q] + JST:%m/%d\n%H:%M}" for q in ticks], fontsize=10)
        path = OUT / f"{it.picture}.png"
        fig.savefig(path)
        plt.close(fig)
        for colors in (128, 64, 32):
            Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
            if path.stat().st_size <= 300_000:
                break
        print(it.picture, it.id, it.side, path.stat().st_size)


if __name__ == "__main__":
    mode, *args = sys.argv[1:]
    {"places": make_places, "compare": compare, "cut": cut, "draw": draw}[mode](*map(int, args))
