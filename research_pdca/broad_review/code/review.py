"""python -B review.py [r01 ...]   pick 10 BIG scenes of broad_outcome (first run writes ../tables/picked.csv) and draw one sheet each.
実験 / EXPERIMENT. Drawing only: no totals, no rule change, no judgement. Panels 1-4 use only minutes before the decision time."""
import io, sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / p) for p in ("scripts", "research_pdca/broad_outcome/code", "research_pdca/broad_scenes/code",
                                        "research_pdca/zone_scenes/code", "research_pdca/sheet20/code")]
import conditions_gate                                   # noqa: E402
BANNER = conditions_gate.require(ROOT / "research_pdca/broad_outcome")      # first: the trade table holds outcomes
import run                                               # noqa: E402  (broad_outcome, read only: trade walk)
import broad, gen, dow                                   # noqa: E402  (read only)
from gen import (np, pd, plt, JST, Rectangle, Image, Sheet, Wpx, candles, ticks, hline, now, rlabels, marks, strips, ylim, wrap,  # noqa: E402
                 RED, BLUE, GRN, ORG, PUR)

H = pd.Timedelta
OUT = ROOT / "docs/research/broad_review"
PICK = HERE / "tables/picked.csv"
SEED = 20261230

# ---------------- plain Japanese for every fact column ----------------
GROUPS = [
    ("場面そのもの", [("time_utc", "判断の時刻（UTC）"), ("time_jst", "判断の時刻（日本時間）"), ("side", "向き"), ("price", "今の値段"),
                ("atr_dir_pips", "4時間足1本のふだんの値幅 pips"), ("counter_move_atr", "逆向きの動きの大きさ（その何倍）"), ("pullback_extreme", "戻しの端の値段"),
                ("pullback_extreme_time_jst", "戻しの端の時刻"), ("trigger_body_atr", "合図の足の実体（1時間の値幅の何倍）"), ("K42_trigger_body_ge_1atr", "合図の足が大きい（1倍以上）"),
                ("hour_jst", "時刻（日本時間の時）"), ("weekday_jst", "曜日"), ("scene_no_same_leg_end", "同じ波の先で何回目の場面")]),
    ("上の足の向き（今の向きと比べて）", [("K07_weekly_dir", "週足の向き"), ("K07_daily_dir", "日足の向き"), ("K07_h4_dir", "4時間足の向き"), ("K07_h1_dir", "1時間足の向き")]),
    ("戻しの深さ", [("whole_leg_start", "流れ全体の波の始まり"), ("whole_leg_end", "流れ全体の波の先"), ("K31_depth_whole_pct", "流れ全体の何%戻したか"), ("K31_reached_50", "半分まで戻した"),
               ("K31_in_50_618", "半分〜6割の中"), ("K53_beyond_786", "78.6%より深い"), ("depth_last_pct", "直前の小さい波の戻し%"), ("last_in_50_618", "直前の波で半分〜6割の中")]),
    ("帯・線", [("K36_flip_at_pullback", "戻しの端に天井と床の入れ替わり"), ("flip_lo", "入れ替わりの帯の下"), ("flip_hi", "入れ替わりの帯の上"), ("flip_position", "その帯の位置"),
             ("K23_band_touches", "戻しの端の帯の当たり回数"), ("K23_band_3plus", "当たり3回以上"), ("K17_line_exists", "斜めの線が引ける"), ("K17_line_touched", "戻しの端が斜めの線に当たった"),
             ("K17_line_broken", "斜めの線は抜けている"), ("round_ahead_pips", "先のきりのいい円まで pips"), ("pullback_to_round_or_half_pips", "戻しの端から円・半円まで pips")]),
    ("先の壁（日足・週足の山谷、4時間の帯）", [("K10_wall_level_pips", "壁まで pips"), ("K10_wall_level_kind", "壁の種類"), ("K10_wall_level_atr_h1", "壁まで（1時間の値幅の何倍）"),
                              ("K10_wall_level_atr_h4", "壁まで（4時間の何倍）"), ("K10_wall_level_atr_d", "壁まで（日足の何倍）"), ("K10_wall_level_within3_h1", "1時間の3倍より近い"),
                              ("K10_wall_level_within3_h4", "4時間の3倍より近い"), ("K10_wall_level_within3_d", "日足の3倍より近い")]),
    ("先の壁（きりのいい円も入れた一番近い所）", [("K10_wall_any_pips", "壁まで pips"), ("K10_wall_any_kind", "壁の種類"), ("K10_wall_any_atr_h1", "壁まで（1時間の何倍）"),
                               ("K10_wall_any_within3_h1", "1時間の3倍より近い"), ("K10_wall_any_atr_h4", "壁まで（4時間の何倍）"), ("K10_wall_any_within3_h4", "4時間の3倍より近い"),
                               ("K10_wall_any_atr_d", "壁まで（日足の何倍）"), ("K10_wall_any_within3_d", "日足の3倍より近い")]),
    ("損切りと利確（判断の時の値段で）", [("stop", "損切り"), ("risk_pips", "損の幅 pips"), ("target1", "利確①"), ("rr1", "利確①のもうけ÷損"), ("K56_rr1_ge_2", "①が2倍以上"),
                           ("target2", "利確②（流れ全体の波の先）"), ("rr2", "利確②のもうけ÷損"), ("K56_rr2_ge_2", "②が2倍以上"), ("target1_from", "利確①の元")]),
    ("5分足の形と根拠の数", [("K34_double_at_pullback", "戻しの端に二つ底・二つ天井"), ("K28_neck_broken_03atr", "首の線を実体で抜けた"), ("K28_next_bar_continued", "次の足も同じ向き"),
                     ("K43_retest_gap_atr", "抜けた後の戻りと首の線の差"), ("K43_returned_to_neck", "首の線まで戻った"), ("break_body_atr_m5", "抜けた足の実体（何倍）"),
                     ("next_body_atr_m5", "次の足の実体（何倍）"), ("K29_axis_A_zone", "根拠A 戻しが半分〜6割"), ("K29_axis_B_shape", "根拠B 反転の形"), ("K29_axis_C_flip", "根拠C 入れ替わり"),
                     ("K30_axis_count", "そろった根拠の数（3つ中）")]),
    ("平均線・MACD・RSI（向きに沿うか）", [(f"{p}_{k}", f"{n} {t}") for p, n in (("h1", "1時間"), ("h4", "4時間")) for k, t in (("sma20", "値段と20本平均線"), ("sma75", "値段と75本平均線"),
                                  ("macd_sign", "MACDが0より上か下か"), ("macd_slope", "MACDの傾き"), ("macd_hist_slope", "MACDの棒の傾き"), ("rsi", "RSIの値"), ("rsi_zone", "RSIの場所"))]),
    ("危ない時・材料", [("K06_range24h_over_daily_atr", "直近24時間の値幅（日足の何倍）"), ("range24h_ge_2_daily_atr", "2倍以上"), ("move24h_vs_side", "直近24時間の動き"),
                 ("K03_us_event_60min", "前後60分に米の発表"), ("us_events", "その発表"), ("K03_japan_event_60min", "前後60分に日本の発表・日銀"), ("K05_in_158_162", "158〜162の中（介入）"),
                 ("yield_gap", "米と日本の金利差"), ("yield_gap_change20", "金利差の20日の変化"), ("K01_yield_gap_dir", "金利差の動き")]),
]
VAL = {"yes": "はい", "no": "いいえ", "same": "同じ向き", "opposite": "逆向き", "unknown": "不明", "with": "向きに沿う", "against": "逆", "flat": "横", "middle": "30〜70の間",
       "over70": "70より上", "under30": "30より下", "buy": "買い", "sell": "売り", "no shape": "形なし", "not broken": "抜けていない", "no line": "線なし", "none": "なし",
       "behind": "後ろ（背中側）", "ahead": "先（じゃまな側）", "at price": "今の値段の所", "Mon": "月", "Tue": "火", "Wed": "水", "Thu": "木", "Fri": "金", "round yen": "きりのいい円",
       "daily swing": "日足の山谷", "weekly swing": "週足の山谷"}
FROM = {"H4 near band": "4時間足5週の帯", "H4 far band": "4時間足半年の帯", "D swing": "日足の山谷", "H4 swing": "4時間足の山谷"}


def ja(col, v):
    if v == "": return "出せない"
    if col in ("time_utc", "time_jst", "pullback_extreme_time_jst"): return v[:16]
    if col in ("K10_wall_level_kind", "K10_wall_any_kind", "target1_from"):
        for k, q in FROM.items(): v = v.replace(k, q)
        return VAL.get(v, v)
    if col == "us_events":
        return "なし" if v == "none" else "・".join(gen.EV_NAMES.get(e, e) for e in v.split("+"))
    return VAL.get(v, v)


def reasons_ja(s):
    tr = {"direction rule has no first break yet": "向きの決まりがまだ一度も出ていない", "no level ahead inside the data": "データの中に先の壁がない",
          "no major level ahead inside the data": "データの中に先の大きな線がない", "fewer than 75 bars": "足が75本に足りない", "fewer than 35 bars": "足が35本に足りない",
          "fewer than 20 bars": "足が20本に足りない", "fewer than 15 bars for ATR": "足が15本に足りない", "fewer than 15 completed days": "日足が15本に足りない",
          "Japan releases / BOJ not collected": "日本の指標・日銀は集めていない", "no whole-flow leg before the pullback": "戻しの前に流れ全体の波がない",
          "no confirmed last swing before the extreme": "直前の小さい波が決まらない", "price is already beyond the leg extreme": "値段はもう波の先を超えている",
          "pullback is before the line start": "戻しの端が線の始まりより前", "no whole-flow leg": "流れ全体の波がない", "the break bar is the last closed bar": "抜けた足がまだ最後の足"}
    names = {c: f"{g.split('（')[0]}「{n}」" for g, q in GROUPS for c, n in q}
    out = []
    for part in s.split("; "):
        if not part: continue
        cols, why = part.split(": ", 1)
        q = cols.split("/")
        out.append(names.get(q[0], q[0]) + (f" ほか{len(q) - 1}項目" if len(q) > 1 else "") + f"＝{tr.get(why, why)}")
    return "　".join(out) or "なし"


# ---------------- pick ----------------
def table(name):
    return pd.read_csv(ROOT / f"research_pdca/broad_outcome/tables/{name}", comment="#")


def legs_of(M, s, t, days=10):
    """the X3 halves with their own times and prices; same walk as broad_outcome run.trade, checked against its pips."""
    r = run.trade(M, s, days); assert abs(r["X3_pips"] - float(t.X3_pips)) < 1e-6 and r["X3_exit"] == t.X3_exit, (r, t)
    sg = 1 if s["side"] == "buy" else -1; tm = M["t"]
    i0 = int(np.searchsorted(tm, np.datetime64(pd.Timestamp(s["time_utc"])), "left")); dl = run.deadline(pd.Timestamp(tm[i0]), days)
    i1 = int(np.searchsorted(tm, np.datetime64(dl), "left"))
    X, O_ = (M["bid"], M["ask"]) if sg > 0 else (M["ask"], M["bid"])
    e = sg * float(O_["Open"][i0]); op = sg * X["Open"][i0:i1]; cl = sg * X["Close"][i0:i1]
    fav = X["High"][i0:i1] if sg > 0 else -X["Low"][i0:i1]; adv = X["Low"][i0:i1] if sg > 0 else -X["High"][i0:i1]
    stop = sg * float(s["stop"]); tg = {k: sg * float(s[f"target{k}"]) if s[f"target{k}"] != "" else None for k in (1, 2)}
    a = run.first(adv <= stop + 1e-9); b = {k: run.first(fav >= tg[k] - 1e-9) if tg[k] is not None else 10 ** 9 for k in (1, 2)}
    out = []
    for w in t.X3_exit.split("+"):
        if w == "stop": k, p = a, min(stop, op[a])
        elif w == "time": k, p = len(cl) - 1, cl[-1]
        elif w == "breakeven":
            be = max(stop, e); k = run.first(adv <= be + 1e-9, b[1] + 1); p = min(be, op[k])
        else:
            n = int(w[-1]); k, p = b[n], tg[n]
        out.append(dict(how=w, t=pd.Timestamp(tm[i0 + k]), price=float(sg * p), pips=float(100 * (p - e))))
    assert abs(np.mean([q["pips"] for q in out]) - run.COST - float(t.X3_pips)) < 0.011, (out, t.X3_pips)
    return out, float(sg * e), pd.Timestamp(tm[i0])


HOW = {"stop": "損切り", "target1": "利確①", "target2": "利確②", "breakeven": "入る値段で出た", "time": "10日の時間切れ"}


def how_text(w):
    q = w.split("+")
    if len(q) == 1: return f"全部: {HOW[q[0]]}"
    if q[0] == q[1]: return f"2つの半分とも: {HOW[q[0]]}"
    return f"半分: {HOW[q[0]]}／残り半分: {HOW[q[1]]}"


def note(entry, sg, T1, T2):
    """why there is one leg, or why target 2 comes first."""
    ok = lambda v: v is not None and sg * (v - entry) > 0
    if not ok(T1): return "利確①は出せる線がないので、全部が利確②をねらう"
    if not ok(T2): return "利確②は使えないので、全部が利確①をねらう"
    if sg * (T2 - T1) < 0: return "利確②の方が利確①より手前にある"
    return ""


def pick():
    T = table("trades_BIG.csv"); S = run.scenes("BIG")
    d = T[np.isfinite(T.X3_pips)]
    one = d.sort_values("scene").drop_duplicates("cluster", keep="first").reset_index(drop=True)      # first scene of each leg end
    rng = np.random.default_rng(SEED); chosen = []
    for q in (one[one.X3_pips <= 0], one[one.X3_pips > 0]):
        chosen += list(q.scene.values[rng.choice(len(q), 5, replace=False)])
    chosen = sorted(chosen, key=lambda k: S.time_utc.iat[k])
    M = run.market(); rows = []
    for n, k in enumerate(chosen, 1):
        t = T[T.scene == k].iloc[0]; s = S.iloc[k].to_dict()
        legs, entry, et = legs_of(M, s, t)
        rows.append(dict(id=f"r{n:02d}", scene=k, decision_time_jst=s["time_jst"], side=s["side"], entry_time_jst=str(et + JST), entry=round(entry, 3), stop=s["stop"],
                         target1=s["target1"], target2=s["target2"], exit_time_jst=str(pd.Timestamp(t.X3_exit_time) + JST), how_ended=t.X3_exit,
                         how_ended_ja=how_text(t.X3_exit),
                         note_ja=note(entry, 1 if s["side"] == "buy" else -1, *(float(s[f"target{q}"]) if s[f"target{q}"] != "" else None for q in (1, 2))), pips=t.X3_pips, truncated=t.truncated, **{f"fact_{c}": v for c, v in s.items()}))
    PICK.parent.mkdir(parents=True, exist_ok=True)
    with open(PICK, "w", encoding="utf-8") as f:
        f.write(f"# {BANNER}\n# 実験・振り返り(王道の検証ではない)。観測専用 / READY通知不可 / 売買未使用。seed {SEED}: 波の先ごとに最初の1場面の中から、負け5・勝ち5を無作為。\n")
        pd.DataFrame(rows).to_csv(f, index=False)


# ---------------- drawing ----------------
def draw(P, m1, M):
    s = run.scenes("BIG").iloc[int(P.scene)].to_dict(); t = table("trades_BIG.csv"); t = t[t.scene == int(P.scene)].iloc[0]
    T = pd.Timestamp(s["time_utc"]); NOW = T + JST; sg = 1 if s["side"] == "buy" else -1; word = "買い" if sg > 0 else "売り"
    X = broad.prepare(m1[m1.t < T].reset_index(drop=True), T)                    # nothing after the decision time
    sc = broad.scan(X, "BIG")[1][-1]
    H4, H1, D, W = (X[k] for k in ("H4", "H1", "D", "W"))
    assert all(v.end.iloc[-1] <= T for v in (H4, H1, D, W)) and sc["i"] == len(H1) - 1 and sc["sg"] == sg
    pb, pbi, A4, E, Ei = sc["pb"], sc["pbi"], sc["A"], sc["E"], sc["Ei"]
    assert abs(pb - float(s["pullback_extreme"])) < 6e-4
    num = lambda k: float(s[k]) if s[k] != "" else None
    price, stop, T1, T2 = num("price"), num("stop"), num("target1"), num("target2")
    legs, entry, entry_t = legs_of(M, s, t)
    pips = lambda v: sg * (v - entry) * 100
    wall = lambda tag: None if s[f"K10_wall_{tag}_pips"] == "" else price + sg * num(f"K10_wall_{tag}_pips") / 100
    flip = (num("flip_lo"), num("flip_hi")) if s["flip_lo"] != "" else None
    walls = []
    for tag, nm in (("level", "壁"), ("any", "一番近い壁")):
        v = wall(tag)
        if v is not None and not any(abs(v - q[0]) < .002 for q in walls): walls.append((v, f"{nm} {v:.3f}（{ja('K10_wall_%s_kind' % tag, s['K10_wall_%s_kind' % tag])}）"))
    S_, F_ = num("whole_leg_start"), num("whole_leg_end")
    leg = None
    if S_ is not None:
        lo_ = (H1.l if sg > 0 else H1.h).values; hi_ = (H1.h if sg > 0 else H1.l).values
        s0 = int(np.flatnonzero(np.abs(lo_[:pbi] - S_) < 6e-4)[-1]); e0 = s0 + int(np.argmax(sg * hi_[s0:pbi + 1]))
        leg = dict(S=S_, F=F_, s0=s0, e0=e0, fib={r: F_ - (F_ - S_) * r for r in (.382, .5, .618, .786)})

    sh = Sheet(6400)
    sh.txt(800, 14, "観測専用 / READY通知不可 / 売買未使用　【実験・振り返り】", 17, "#a00000", ha="center", bbox=dict(fc="#fff2f2", ec="#a00000"))
    sh.txt(800, 56, f"{P.id}　ドル円　{NOW.year}年{NOW.month}月{NOW.day}日 {NOW.hour}時{NOW.minute:02d}分（日本時間）　{word}の場面（大きい波）", 26, ha="center")
    tt = lambda v, nm: f"{nm} なし" if v is None else f"{nm} {v:.3f}（{pips(v):+.1f}）"
    sh.txt(800, 106, f"{word}で入る {entry:.3f}　損切り {stop:.3f}（{pips(stop):+.1f} pips）　{tt(T1, '利確①')}　{tt(T2, '利確②')}", 16, ha="center", bbox=dict(fc="#eef6ff", ec="#0b2a6b"))
    sh.txt(800, 144, BANNER, 11.5, "#555", ha="center")

    def title(y, head, subs):
        sh.txt(40, y, head, 21, "#0b2a6b"); lines = [l for q in subs for l in wrap(q, 79)]
        for k, l in enumerate(lines): sh.txt(40, y + 36 + 23 * k, l, 13.5, "#333")
        return y + 36 + 23 * len(lines) + 26
    di = {k: dow.describe(X[k]) for k in ("W", "D", "H4", "H1")}
    dayx = lambda i: int(np.searchsorted(D.t.values, np.datetime64((H1.t.iat[i] - H("7h")).normalize()), "left"))

    # 1 weekly
    n = len(W)
    y = title(185, "① 週足（橙＝20週の平均線。HH・HL・LH・LL＝山と谷）", [f"データは2022年2月11日から　終わった週だけ {n}本　{dow.text(W, di['W'])}"])
    ax = sh.axes(y, 250); candles(ax, W); W20 = W.c.rolling(20).mean(); ax.plot(np.arange(n), W20, color="#f09000", lw=1.8, zorder=5)
    ylim(ax, W.l.min(), W.h.max()); ax.set_xlim(-1, max(n + max(14, n // 5), 24)); marks(ax, W, di["W"]["P"], 0); ticks(ax, W.t, 9, "{y}年{m}/{d}"); now(ax, n)
    rlabels(ax, n - .5, [(price, f"今 {price:.3f}", RED)] + ([(W20.iloc[-1], f"平均線20週 {W20.iloc[-1]:.2f}", ORG)] if np.isfinite(W20.iloc[-1]) else []))
    y += 250 + 45

    # 2 daily
    a = max(0, len(D) - 110)
    if leg: a = max(0, min(a, dayx(leg["s0"]) - 5))
    x = D.iloc[a:].reset_index(drop=True); n = len(x)
    sub = [f"終わった日だけ　橙＝20日・紫＝50日の平均線　{dow.text(D, di['D'])}"]
    sub.append("青い矢印＝流れ全体の波（4時間足の向きの決まりで取った波）。茶色の点線＝その38.2・50・61.8・78.6%。黄色＝50〜61.8%。"
               f"戻しの端は {s['K31_depth_whole_pct']}%" if leg else "流れ全体の波: 出せない")
    y = title(y, "② 日足（流れ全体の波と戻しの線）", sub)
    ax = sh.axes(y, 340); candles(ax, x); xr = n + max(34, int(n * .3))
    for per, col in ((20, "#f09000"), (50, "#8a4fd0")): ax.plot(np.arange(n), D.c.rolling(per).mean().values[a:], color=col, lw=1.8, zorder=5)
    lo, hi = x.l.min(), x.h.max()
    if leg: lo, hi = min(lo, leg["S"], leg["F"]), max(hi, leg["S"], leg["F"])
    ylim(ax, lo, hi); ax.set_xlim(-1, max(xr, 60)); items = [(price, f"今 {price:.3f}", RED)]
    if leg:
        x0, x1 = dayx(leg["s0"]) - a, dayx(leg["e0"]) - a; fb = leg["fib"]
        ax.annotate("", (x1, leg["F"]), (x0, leg["S"]), arrowprops=dict(arrowstyle="-|>,head_length=.9,head_width=.45", color=BLUE, lw=3, alpha=.5), zorder=2)
        left = min(x1, n - 6)
        ax.add_patch(Rectangle((left, min(fb[.5], fb[.618])), n - left, abs(fb[.5] - fb[.618]), color="#ffb000", alpha=.3, zorder=1))
        for r, nm in ((.382, "38.2%"), (.5, "50%"), (.618, "61.8%"), (.786, "78.6%")):
            hline(ax, fb[r], left, n, "#a06000", 1.4, "--"); items.append((fb[r], f"{nm} {fb[r]:.3f}", "#8a4a00"))
        items += [(leg["F"], f"波の先 {leg['F']:.3f}", BLUE), (leg["S"], f"波の始まり {leg['S']:.3f}", BLUE)]
    marks(ax, x, di["D"]["P"], a); ticks(ax, x.t, 10, "{m}/{d}"); now(ax, n); rlabels(ax, n - .5, items, 12)
    y += 340 + 45

    # 3 H4
    nd = len(H4)
    wl = H4[H4.t >= (NOW - H("35D")).normalize()].reset_index(drop=True); w4a = nd - len(wl)
    L = gen.trendline(wl, sg, A4) if len(wl) > 25 else None
    assert bool(L) == (s["K17_line_exists"] == "yes")
    start = max(0, min(w4a, int(np.searchsorted(H4.end.values, H1.end.values[leg["s0"]])) - 6 if leg else w4a)); start = max(start, nd - 260)
    w = H4.iloc[start:].reset_index(drop=True); n = len(w); off4 = w4a - start
    bands = [q for q in broad.fastbands(wl, .25 * A4) if q["n"] >= 3]
    ls = "紫の斜めの線（持ち主の決まり・直近5週で引く）: " + ("引ける線なし" if not L else f"あり。丸＝途中の当たり{len(L['touches'])}回。" + ("実体で抜けている（×）" if L["broke"] is not None else "実体では抜けていない"))
    y = title(y, "③ 4時間足（帯・斜めの線・先の壁）", [f"{dow.text(H4, di['H4'])}", ls,
                                          "緑＝戻しの端の入れ替わりの帯　灰色＝直近5週で当たり3回以上の帯　赤の点線＝先の壁　黄色＝戻し50〜61.8%　青い矢印＝流れ全体の波"])
    ax = sh.axes(y, 430); candles(ax, w)
    near = [v for v, _ in walls] + [price, stop]
    lo, hi = min([w.l.min()] + near), max([w.h.max()] + near); ylim(ax, lo, hi); ax.set_xlim(-1, n + max(46, n // 4))
    for q in bands: ax.axhspan(q["lo"] - .008, q["hi"] + .008, color="#777", alpha=.18, zorder=1)
    items = [(price, f"今 {price:.3f}", RED), (stop, f"損切り {stop:.3f}", RED)]
    hline(ax, stop, n - 14, n, RED, 1.8)
    if flip:
        ax.axhspan(flip[0] - .01, flip[1] + .01, color=GRN, alpha=.3, zorder=1)
        items.append((sum(flip) / 2, f"入れ替わりの帯\n{flip[0]:.3f}〜{flip[1]:.3f}", GRN))
    else:
        items.append((pb, f"戻しの端 {pb:.3f}\n（入れ替わりの帯なし）", "#444"))
    if leg:
        z = sorted((leg["fib"][.5], leg["fib"][.618]))
        ax.add_patch(Rectangle((-1, z[0]), n + 1, z[1] - z[0], color="#ffb000", alpha=.16, zorder=0))
    if leg:
        h4x = lambda i: int(np.searchsorted(H4.end.values, H1.end.values[i])) - start
        ax.annotate("", (h4x(leg["e0"]), leg["F"]), (h4x(leg["s0"]), leg["S"]), arrowprops=dict(arrowstyle="-|>,head_length=.9,head_width=.45", color=BLUE, lw=3, alpha=.4), zorder=2)
    for v, nm in walls:
        hline(ax, v, n - 40, n, RED, 1.8, ":"); items.append((v, nm, "#a00000"))
    if L:
        xs = np.array([L["s0"], len(wl) + 2]); ax.plot(xs + off4, L["v0"] + L["sl"] * (xs - L["s0"]), color=PUR, lw=2.4, zorder=8)
        px = (wl.l if sg > 0 else wl.h).values
        for i in L["touches"]: ax.plot(i + off4, px[i], "o", ms=13, mfc="none", mec=PUR, mew=2.2, zorder=11)
        for i in (L["s0"], L["e"]): ax.plot(i + off4, px[i], "s", ms=11, mfc="none", mec=PUR, mew=2.2, zorder=11)
        if L["broke"] is not None: ax.plot(L["broke"] + off4, wl.c[L["broke"]], "X", ms=13, color=PUR, mec="white", zorder=12)
        ax.set_ylim(ax.get_ylim())
    b = di["H4"]["base"]
    if b is not None and b[1] >= start:
        hline(ax, b[2], b[1] - start, n, BLUE, 1.6, "--"); items.append((b[2], f"{'押し安値' if di['H4']['sign'] > 0 else '戻り高値'} {b[2]:.3f}", BLUE))
    marks(ax, w, di["H4"]["P"], start, 11); ticks(ax, w.t, 12, "{m}/{d}"); now(ax, n); rlabels(ax, n - .5, items, 12)
    y += 464; strips(sh, y, gen.macd_rsi(H4.c), start, n, n + max(46, n // 4), "4時間"); y += 140 + 45

    # 4 H1
    a = max(0, min(len(H1) - 120, Ei - 30)); a = max(a, len(H1) - 280)
    x = H1.iloc[a:].reset_index(drop=True); n = len(x); xr = n + int(n * .36); end = n + max(8, int(n * .08))
    cm = float(s["counter_move_atr"])
    y = title(y, "④ 1時間足（逆向きの動き・合図の足・入る所・損切り・利確）",
              [f"終わった足だけ　橙＝20本・紫＝75本の平均線　{dow.text(H1, di['H1'])}",
               f"紫の矢印＝逆向きの動き（4時間足の値幅の{cm:.1f}倍）　合図＝{word}の向きの足で、前の足の{'高値' if sg > 0 else '安値'}（点線）を{'上' if sg > 0 else '下'}に抜けて終わった"])
    ax = sh.axes(y, 430); candles(ax, x)
    for per, col in ((20, "#f09000"), (75, "#8a4fd0")): ax.plot(np.arange(n), H1.c.rolling(per).mean().values[a:], color=col, lw=1.8, zorder=5)
    core = [x.l.min(), x.h.max(), stop, entry]; lo, hi = min(core), max(core); r = hi - lo
    for v in (T1, T2):
        if v is not None and min(core) - .6 * r <= v <= max(core) + .6 * r: lo, hi = min(lo, v), max(hi, v)
    ylim(ax, lo, hi, .1); ax.set_xlim(-1, xr)
    i = n - 1
    if Ei >= a: ax.annotate("", (pbi - a, pb), (Ei - a, E), arrowprops=dict(arrowstyle="-|>,head_length=.8,head_width=.4", color=PUR, lw=2.5, alpha=.6), zorder=8)
    ax.annotate("戻しの端", (pbi - a, pb), xytext=(-42, -34 * sg), textcoords="offset points", fontsize=14, color=PUR, ha="center", va="center", zorder=13,
                bbox=dict(fc="white", ec=PUR, pad=1.5), arrowprops=dict(arrowstyle="->", color=PUR))
    ax.annotate("合図", (i, x.h[i] if sg > 0 else x.l[i]), xytext=(-22, 34 * sg), textcoords="offset points", fontsize=15, color=ORG, ha="center", va="center", zorder=13,
                bbox=dict(fc="white", ec=ORG, pad=1.5), arrowprops=dict(arrowstyle="->", color=ORG, lw=1.3))
    prev = float((x.h if sg > 0 else x.l)[i - 1]); hline(ax, prev, i - 8, i, ORG, 1.8, ":")
    hline(ax, entry, n - 4, end, BLUE, 2.6); hline(ax, stop, max(pbi - a - 2, 0), end, RED, 2.4)
    ax.add_patch(Rectangle((n - .5, min(entry, stop)), end - n, abs(entry - stop), color=gen.DN, alpha=.22, zorder=1))
    items = [(entry, f"入る {entry:.3f}", BLUE), (stop, f"損切り {stop:.3f}（{pips(stop):+.1f}）", RED)]
    for v, nm in ((T1, "利確①"), (T2, "利確②")):
        if v is not None: hline(ax, v, n - .5, end, GRN, 2.2); items.append((v, f"{nm} {v:.3f}（{pips(v):+.1f}）", GRN))
    marks(ax, x, di["H1"]["P"], a, 11); ticks(ax, x.t, 10, "{m}/{d} {H}時"); now(ax, n); rlabels(ax, end - .5, items, 12.5)
    y += 464; strips(sh, y, gen.macd_rsi(H1.c), a, n, xr, "1時間"); y += 140 + 45

    # 5 after (the only panel with later bars)
    last_exit = max(q["t"] for q in legs)
    tf = "1h" if last_exit - entry_t > H("36h") else "15min"
    g = m1.set_index("t").resample(tf, label="left", closed="left").agg({"BidOpen": "first", "BidHigh": "max", "BidLow": "min", "BidClose": "last"}).dropna()
    bx = lambda u: int(g.index.searchsorted(u, "right")) - 1
    before, after = (30, 24) if tf == "1h" else (40, 96)
    g0 = max(bx(entry_t) - before, 0); g1 = min(bx(last_exit) + after + 1, len(g))
    short = g1 - bx(last_exit) - 1 < after
    q = g.iloc[g0:g1]
    x = pd.DataFrame(dict(t=q.index + JST, o=q.BidOpen.values, h=q.BidHigh.values, l=q.BidLow.values, c=q.BidClose.values))
    n = len(x); xr = n + int(n * .36); kx = lambda u: bx(u) - g0
    total = float(t.X3_pips)
    side_note = "足は買値（Bid）。買いの出る値段もBid。" if sg > 0 else "足はBid。売りの出る値段はAsk（Bid＋差）なので、足が線に届く前に当たることがある。"
    lines = [f"{'1時間足' if tf == '1h' else '15分足'}　入る {entry_t + JST:%m/%d %H:%M} から 最後に出た {last_exit + JST:%m/%d %H:%M} と、その後1日分" + ("（データの終わりまで）" if short else "") + f"　{side_note}",
             "　".join(f"{('半分①（利確①ねらい）' if k == 0 else '半分②（利確②ねらい）') if len(legs) == 2 else '全部'}: {HOW[l['how']]} {l['price']:.3f}（{l['t'] + JST:%m/%d %H:%M}、{l['pips']:+.1f} pips）" for k, l in enumerate(legs)) + (f"　※{note(entry, sg, T1, T2)}" if note(entry, sg, T1, T2) else ""),
             f"この回の結果: {total:+.1f} pips（{'半分ずつの平均から' if len(legs) == 2 else ''}費用0.5 pipsを引いた数。1万通貨で {total * 100:+,.0f}円）"]
    y = title(y, "⑤ その後（ここだけは判断の時より後の足）", lines)
    ax = sh.axes(y, 480); candles(ax, x, .72)
    core = [x.l.min(), x.h.max(), stop, entry]; lo, hi = min(core), max(core); r = hi - lo
    for v in (T1, T2):
        if v is not None and min(core) - .5 * r <= v <= max(core) + .5 * r: lo, hi = min(lo, v), max(hi, v)
    ylim(ax, lo, hi, .12); ax.set_xlim(-1, xr)
    ke = kx(entry_t); kl = kx(last_exit)
    ax.axvline(ke - .5, color=BLUE, lw=1.4, zorder=2); ax.text(ke - .5, 1.003, "入る", transform=ax.get_xaxis_transform(), ha="center", va="bottom", fontsize=14, color=BLUE)
    hline(ax, entry, ke, n, BLUE, 2); hline(ax, stop, ke, n, RED, 2)
    items = [(entry, f"入る {entry:.3f}", BLUE), (stop, f"損切り {stop:.3f}", RED)]
    for v, nm in ((T1, "利確①"), (T2, "利確②")):
        if v is not None: hline(ax, v, ke, n, GRN, 2); items.append((v, f"{nm} {v:.3f}", GRN))
    ya, yb = ax.get_ylim(); ax.set_ylim(ya - (yb - ya) * .14, yb + (yb - ya) * .14)          # empty strips for the exit labels
    groups = {}
    for k, l in enumerate(legs): groups.setdefault((l["how"], l["t"], round(l["price"], 3)), []).append(k + 1)
    used = {}
    for (how, u, p), ks in groups.items():
        k = kx(u); ax.plot(k, p, "X", ms=17, color="#000", mec="white", mew=1.5, zorder=13)
        top = p > sum(ax.get_ylim()) / 2
        fy = (.94 - .075 * used.get(top, 0)) if top else (.06 + .075 * used.get(top, 0)); used[top] = used.get(top, 0) + 1
        nm = ("全部" if len(ks) == len(legs) else "半分" + "①②"[ks[0] - 1]) + f"が出た: {HOW[how]}"
        ax.annotate(nm, (k, p), xytext=(min(max(k, n * .09), n * .86), fy), textcoords=("data", "axes fraction"), fontsize=13.5, ha="center", va="center", zorder=14,
                    bbox=dict(fc="white", ec="#000", pad=2), arrowprops=dict(arrowstyle="->", color="#000", lw=.9))
    ticks(ax, x.t, 10, "{m}/{d} {H}時" if tf == "1h" else "{d}日{H}:{M:02d}"); rlabels(ax, n - .5, items, 12.5)
    y += 480 + 55

    # facts
    sh.txt(40, y, "⑥ この場面で記録した事実（判断の時点で分かる数。「出せない」は調べられなかった意味で、問題なしではない）", 21, "#0b2a6b"); y += 44
    cols = [c for _, q in GROUPS for c, _ in q]
    missing = set(s) - set(cols) - {"unknown_reasons"}; assert not missing and len(cols) == len(set(cols)), missing
    blocks = [[("h", g_)] + [("v", f"{nm}: {ja(c, s[c])}") for c, nm in q] for g_, q in GROUPS]
    total_rows = sum(len(b) for b in blocks); colx, cy, top, used = 40, y, y, 0
    for blk in blocks:
        if colx == 40 and used + len(blk) / 2 > total_rows / 2: colx, cy = 820, top
        for kind, txt in blk:
            if kind == "h":
                sh.txt(colx, cy, txt, 14, "#0b2a6b", bbox=dict(fc="#e8eef8", ec="none", pad=2.5)); cy += 29
            else:
                for k, l in enumerate(wrap(txt, 38)): sh.txt(colx + (12 if k == 0 else 34), cy, l, 13.5, "#222"); cy += 22
        cy += 8; used += len(blk)
        if colx == 40: left_end = cy
    y = max(left_end, cy) + 6
    for l in wrap("出せなかった理由: " + reasons_ja(s["unknown_reasons"]), 79): sh.txt(40, y, l, 13, "#444"); y += 22
    y += 8
    for l in wrap("見ている: 週・日・4時間・1時間の向き、波の戻り、入れ替わりの帯、帯の当たり、持ち主の斜め線、壁、きりのいい値段、5分足の二つ底・二つ天井、もうけ÷損、平均線・MACD・RSI、24時間の値幅、米の発表、158-162、米日金利差、時刻・曜日。"
                  "　見ていない: 三尊などほかの型、狭まる形、抜けの3サイン、ローソク足の名前、日銀・日本の指標・要人発言、中銀の姿勢、ボリンジャー。", 79):
        sh.txt(40, y, l, 12.5, "#333"); y += 21
    sh.txt(40, y + 4, "山と谷の取り方・帯の幅・合図や出方の決め方などはAIの仮定。王道の検証ではない。study_gate は通していない。", 12.5, "#333"); y += 34
    assert y < sh.H, y
    sh.fig.canvas.draw(); rend = sh.fig.canvas.get_renderer(); bad = []
    for q in list(sh.fig.texts) + [q for a_ in sh.fig.axes for q in a_.texts]:
        if not q.get_text() or not q.get_visible(): continue
        e = q.get_window_extent(rend)
        if e.x1 > Wpx - 2 or e.x0 < 0: bad.append((q.get_text()[:30], round(e.x0), round(e.x1)))
    if bad: print("TEXT OUTSIDE", P.id, bad)
    buf = io.BytesIO(); sh.fig.savefig(buf, format="png", metadata={"Software": None}); plt.close(sh.fig); buf.seek(0)
    im = Image.open(buf).convert("RGB").crop((0, 0, Wpx, int(y) + 8)).quantize(200, dither=Image.Dither.NONE)
    out = io.BytesIO(); im.save(out, format="PNG", optimize=True)
    return out.getvalue()


def main(argv):
    if not PICK.is_file(): pick()
    R = pd.read_csv(PICK, comment="#")
    print(R[["id", "scene", "decision_time_jst", "side", "how_ended", "pips", "truncated"]].to_string(index=False), flush=True)
    todo = [r for r in R.itertuples() if not argv or r.id in argv]
    m1 = gen.load_m1(); M = run.market()
    broad.CAL = gen.calendar()[["utc", "Event"]]
    OUT.mkdir(parents=True, exist_ok=True)
    for P in todo:
        png = draw(P, m1, M); (OUT / f"{P.id}.png").write_bytes(png); print(P.id, "bytes", len(png), flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
