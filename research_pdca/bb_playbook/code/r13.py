"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない。
第 13 回(PLAN_R13.md)。60 分足の環境を「線の向き」で測る。戦術②の条件 1 と長さ、戦術①の場所。
2022-09-01〜2023-02-28。勝ち負け・入った後の値動きは計算も表示もしない。新しい 24 本の答えは画面に出さない。
  python -B r13.py fit | new24 | shares | places | draw"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import r11                                                                   # noqa: E402
import r12                                                                   # noqa: E402
from r11 import (picture_gate, TABLES, HERE, NOTE, JST, START, END, H, load, bars, indicators, write, np, pd, r7, yn, prepare, weeks, med)   # noqa: E402

LOOK = HERE / "LOOK_R12_ENV_BY_DESIGNER.csv"
NEW_OUT = r11.OUT / "r13_env"
JA = {"parallel": "平行", "up": "上向き", "down": "下向き", "neither": "どちらでもない"}
GRID = [round(v / 10, 1) for v in range(1, 11)]


def measures(y):
    """閉じた足 i の線の傾き(n 本の動き ÷ 中心線から +2σ まで)。i までの値だけ。"""
    half = 2 * y["sd"]
    out = {}
    for n in (10, 20):
        for name, line in (("c", y["sma"]), ("u", y["u2"]), ("l", y["l2"])):
            v = np.full(len(half), np.nan)
            v[n:] = (line[n:] - line[:-n]) / half[n:]
            out[f"{name}{n}"] = v
        out[f"diff{n}"] = np.abs(out[f"u{n}"] - out[f"l{n}"])
    return out


def classify(m, a, c, n):
    """平行を先に見る(B62)。上向き=中心線が +c 以上で +2σ も上、下向きは逆。"""
    mc, mu, ml = m[f"c{n}"], m[f"u{n}"], m[f"l{n}"]
    env = np.full(len(mc), "neither", dtype=object)
    env[(mc >= c - 1e-12) & (mu > 0)] = "up"
    env[(mc <= -c + 1e-12) & (ml < 0)] = "down"
    env[(np.abs(mc) <= a) & (np.abs(mu) <= a) & (np.abs(ml) <= a)] = "parallel"
    return env


def best(m, idx, eye):
    """idx の足の答えが目(8/9/n)と一番合う a・c・n。同点は a+c が小さい → a → c → n(B63)。"""
    rows = []
    for n in (10, 20):
        for a in GRID:
            for c in GRID:
                env = classify(m, a, c, n)[idx]
                got = ["8" if e == "parallel" else "9" if e in ("up", "down") else "n" for e in env]
                rows.append((-sum(g == w for g, w in zip(got, eye)), round(a + c, 1), a, c, n, got))
    rows.sort(key=lambda r: r[:5])
    return rows


def h1():
    h = bars(load(), H)
    return h, indicators(h)


def params():
    p = pd.read_csv(TABLES / "r13_params.csv", comment="#").iloc[0]
    return float(p.a), float(p.c), int(p.n)


def fit():
    h, y = h1()
    m = measures(y)
    key = pd.read_csv(TABLES / "r12_env_key.csv", comment="#", usecols=["picture", "h1_bar_utc"], parse_dates=["h1_bar_utc"])
    look = pd.read_csv(LOOK, dtype=str).merge(key, on="picture")
    assert len(look) == 24
    idx = np.searchsorted(h.t.values, look.h1_bar_utc.values)
    eye = look.iloc[:, 1].tolist()
    rows = best(m, idx, eye)
    score, _, a, c, n, got = rows[0]
    tied = [r for r in rows if r[0] == score]
    write(pd.DataFrame([dict(a=a, c=c, n=n, matched=-score, of=24, tied_sets=len(tied))]), "r13_params.csv")
    env = classify(m, a, c, n)[idx]
    look = look.assign(program=got, program_env=env, match=[yn(g == w) for g, w in zip(got, eye)],
                       centre=m[f"c{n}"][idx], upper=m[f"u{n}"][idx], lower=m[f"l{n}"][idx])
    write(look[["picture", "h1_bar_utc", look.columns[1], "program", "program_env", "match", "centre", "upper", "lower"]], "r13_fit24.csv")
    print("a", a, "c", c, "n", n, "合った", -score, "/ 24  同点の組", len(tied), [(r[2], r[3], r[4]) for r in tied][:8])
    print("外れ", [(p, w, g) for p, w, g in zip(look.picture, eye, got) if w != g])
    print("目の答えの内訳", {k: f"{sum(1 for w, g in zip(eye, got) if w == k and g == k)}/{eye.count(k)}" for k in ("8", "9", "n")})
    print("9 の向き", [(p, e) for p, w, e in zip(look.picture, eye, env) if w == "9"])
    print("n を変えた時の最高", {v: -min(r[0] for r in rows if r[4] == v) for v in (10, 20)})


def new24():
    """決めた数字のまま、時刻順に等間隔で新しい 24 本(第 12 回の 24 本と前後 30 本は除く)。答えは表にだけ書く。"""
    import draw as D
    plt, Image = D.plt, D.Image
    a, c, n = params()
    h, y = h1()
    m = measures(y)
    env = classify(m, a, c, n)
    old = pd.read_csv(TABLES / "r12_env_key.csv", comment="#", usecols=["h1_bar_utc"], parse_dates=["h1_bar_utc"])
    used = np.searchsorted(h.t.values, old.h1_bar_utc.values)
    idx = np.flatnonzero((h.t >= START) & (h.t < END) & np.isfinite(y["sd"]))
    pool = np.array([i for i in idx if np.min(np.abs(used - i)) > 30])
    picked = [int(pool[int(len(pool) / 48 + q * len(pool) / 24)]) for q in range(24)]
    number = np.random.RandomState(13).permutation(24)
    NEW_OUT.mkdir(parents=True, exist_ok=True)
    key = []
    for q, num in enumerate(number):
        i, name = picked[q], f"F{num + 1:02d}"
        key.append(dict(picture=name, h1_bar_utc=h.t.iat[i], h1_bar_jst=h.t.iat[i] + JST, program_env=env[i],
                        centre10=m["c10"][i], upper10=m["u10"][i], lower10=m["l10"][i], centre20=m["c20"][i], upper20=m["u20"][i], lower20=m["l20"][i]))
        s = i - 59
        fig = plt.figure(figsize=(14, 8), dpi=100)
        ax = fig.add_axes([.07, .1, .9, .82])
        x = np.arange(60)
        D.bands(ax, x, y, s, i + 1)
        D.candles(ax, x, *(h[k].values[s:i + 1] for k in "ohlc"), "#1a9850", "#d73027")
        ticks = [0, 12, 24, 36, 48, 59]
        ax.set_xticks(ticks, [f"{h.t.iat[s + t] + JST:%m/%d\n%H:%M}" for t in ticks], fontsize=11)
        ax.set_xlim(-1, 61)
        fig.text(.07, .965, f"{name}  ドル円 60分足 60本(日本時間)。実線=±2σ 点線=±3σ 桃=中心線", fontsize=14, va="center")
        fig.text(.07, .935, NOTE, fontsize=11, color="#8b0000", va="center")
        path = NEW_OUT / f"{name}.png"
        fig.savefig(path)
        plt.close(fig)
        Image.open(path).convert("RGB").quantize(64, dither=Image.Dither.NONE).save(path, optimize=True)
    write(pd.DataFrame(key).sort_values("picture"), "r13_env_key.csv")
    print("24 枚。除いた後の母数", len(pool), "最大", max(p.stat().st_size for p in NEW_OUT.glob("F*.png")), "バイト")


def shares():
    a, c, n = params()
    h, y = h1()
    m = measures(y)
    env = classify(m, a, c, n)
    ok = ((h.t >= START) & (h.t < END) & np.isfinite(y["sd"])).values
    t = pd.DataFrame(dict(h1_bar_utc=h.t, env_r13=env, **m, B45_squeeze=[yn(i >= 41 and r7.squeeze(y, i)[0]) for i in range(len(h))],
                          B05_expansion=np.where(y["exp_up"], "上", np.where(y["exp_down"], "下", "無し"))))[ok]
    write(t, "r13_h1.csv")
    print("全部の足", len(t), {JA[k]: f"{int((t.env_r13 == k).sum())} ({(t.env_r13 == k).mean() * 100:.1f}%)" for k in JA})
    mc, mu, ml = m[f"c{n}"][ok], m[f"u{n}"][ok], m[f"l{n}"][ok]
    par = (np.abs(mc) <= a) & (np.abs(mu) <= a) & (np.abs(ml) <= a)
    print("平行と上下の両方に当たる足(平行を先にした)", int((par & (((mc >= c) & (mu > 0)) | ((mc <= -c) & (ml < 0)))).sum()),
          "上下で反対側の線が逆向き", int((((t.env_r13 == "up") & (t[f"l{n}"] < 0)) | ((t.env_r13 == "down") & (t[f"u{n}"] > 0))).sum()))
    e = t.env_r13.values
    runs = np.diff(np.flatnonzero(np.r_[True, e[1:] != e[:-1], True]))
    print("同じ答えが続く長さ 中央値", float(np.median(runs)), "平均", round(float(runs.mean()), 1))


def t1_places(h, y, env, look_back=10, near=0.2, need_low=True):
    """戦術①の場所:平行の時、閉じた 60 分足の安値が -2σ 付近以下で、直前 look_back 本の安値を割らない。続く足は 1 回。"""
    rows = []
    for sg, side in ((1, "buy"), (-1, "sell")):
        lo = h.l.values if sg > 0 else -h.h.values
        m, s = sg * y["sma"], y["sd"]
        last = -9
        for i in range(60, len(h)):
            hit = env[i] == "parallel" and lo[i] <= m[i] - 2 * s[i] + near * s[i] and (not need_low or lo[i] >= lo[i - look_back:i].min())
            if not hit:
                continue
            if i - last > 1 and h.t.iat[i] >= START and h.t.iat[i] < END:
                rows.append(dict(tactic="T1", side=side, h1_i=i, h1_bar_utc=h.t.iat[i], h1_bar_jst=h.t.iat[i] + JST,
                                 touched="3σ付近" if lo[i] <= m[i] - 2.8 * s[i] else "2σ付近", here_sigma=(h.c.iat[i] - y["sma"][i]) / s[i]))
            last = i
    t = pd.DataFrame(rows, columns=["tactic", "side", "h1_i", "h1_bar_utc", "h1_bar_jst", "touched", "here_sigma"])
    return t.sort_values(["h1_bar_utc", "side"]).reset_index(drop=True)


def t2_places(prep, a, c, n, touch_limit=20):
    """戦術②:条件 1 は「① の前の閉じた足が順向き(新しい測り方)」。②③・合図・損切り・利確は第 12 回のまま。"""
    b, h, x, y = prep[:4]
    env = classify(measures(y), a, c, n)
    t = r12.places(prep, trends={1: env == "up", -1: env == "down"}, touch_limit=touch_limit)
    dip = np.searchsorted(h.t.values, t.dip_h1_utc.values) if "dip_h1_utc" in t else t.dip_h.values
    before = [env[i - 1] for i in dip]
    t["env_before_dip"] = before
    t["c2_r12"] = t.c2                                                       # 第 12 回:合図の時の 60 分足が逆向きの拡散でなければ ○
    t["b15_r12"] = [yn(y["exp_up" if s == "buy" else "exp_down"][i - 1]) for s, i in zip(t.side, dip)]
    t["c2"] = [yn(e == ("up" if s == "buy" else "down")) for e, s in zip(before, t.side)]
    t["enter"] = [yn(r.c1 == r.c2 == r.c3 == r.c4 == "○") for r in t.itertuples()]
    hour = prep[4] + 1
    t["bars_dip_to_3"] = [int(hour[i] - d) if i >= 0 else -1 for i, d in zip(t.touch_i, dip)]
    return t


def places():
    a, c, n = params()
    prep = prepare(load())
    b, h, x, y = prep[:4]
    env = classify(measures(y), a, c, n)
    t, t42 = t2_places(prep, a, c, n), t2_places(prep, a, c, n, 42)
    old = pd.read_csv(TABLES / "r12_places.csv", comment="#", parse_dates=["signal_utc"])
    sig = lambda z: set(zip(z.side[z.c4 == "○"], z.signal_utc[z.c4 == "○"]))   # noqa: E731
    t["same_signal_42"] = [yn((s, u) in sig(t42)) for s, u in zip(t.side, t.signal_utc)]
    t["same_signal_r12"] = [yn((s, u) in sig(old)) for s, u in zip(t.side, t.signal_utc)]
    write(t, "r13_places_t2.csv")
    nw = weeks(load())
    for name, z in (("第13回(20本)", t), ("同(42本)", t42)):
        s, e = z[z.c4 == "○"], z[z.enter == "○"]
        print("B", name, "場所", len(z), z.side.value_counts().to_dict(), "③まで", int((z.reached3 == "○").sum()), "合図", len(s),
              "○", {f"c{i}": int((s[f"c{i}"] == "○").sum()) for i in (1, 2, 3, 4)}, "4つ", len(e), e.side.value_counts().to_dict())
    s, e = t[t.c4 == "○"], t[t.enter == "○"]
    cols = ["stop_pips", "centre_pips", "far_pips", "rr_centre", "rr_far"]
    for name, z in (("合図", s), ("入る", e)):
        if len(z):
            dip_stop = z.stop_pips_dip_low
            print(" ", name, "中央値", med(z, cols), "スプレッド÷損切り", round(float((z.spread_pips / z.stop_pips).median()), 3),
                  "中心線で2倍", int((z.rr_centre >= 2).sum()), "損切りを急落の安値にしたら2倍", int(((z.far_pips / dip_stop >= 2) | (z.centre_pips / dip_stop >= 2)).sum()),
                  "①→③ 中央値", float(z.bars_dip_to_3.median()))
    print("  週あたり 場所", round(len(t) / nw, 2), "入る", round(len(e) / nw, 2), "状態", t.status.value_counts().to_dict(),
          "第12回と同じ合図の足", int((t.same_signal_r12 == "○").sum()), "入るのうち第12回の②の見方で○", int((e.c2_r12 == "○").sum()), "第12回の①(拡散)も○", int((e.b15_r12 == "○").sum()))
    every = r12.places(prep, trends={1: np.ones(len(h), bool), -1: np.ones(len(h), bool)}, touch_limit=20)
    dip = np.searchsorted(h.t.values, every.dip_h1_utc.values)
    print("  参考:条件1なしの場所", len(every), "うち直前が順向き", sum(env[i - 1] == ("up" if s == "buy" else "down") for s, i in zip(every.side, dip)))
    z = t1_places(h, y, env)
    write(z, "r13_places_t1.csv")
    print("C 場所", len(z), z.side.value_counts().to_dict(), z.touched.value_counts().to_dict(), "週あたり", round(len(z) / nw, 2))
    print("  別の読み:直近=21本", len(t1_places(h, y, env, 21)), "安値の条件なし", len(t1_places(h, y, env, need_low=False)),
          "-2σぴったり以下", len(t1_places(h, y, env, near=0.0)))


def even(z, k):
    return z.iloc[[int(len(z) / k / 2 + i * len(z) / k) for i in range(k)]] if len(z) > k else z


def draw_b(prep):
    b, h = prep[0], prep[1]
    t = pd.read_csv(TABLES / "r13_places_t2.csv", comment="#", parse_dates=["start_utc", "signal_utc", "signal_jst", "entry_utc", "dip_h1_utc"])
    todo = even(t[t.enter == "○"].sort_values(["signal_utc", "side"]), 6)
    if not len(todo):
        return print("B:入る回が無いので絵なし")
    todo = todo.assign(picture=[f"R13_{i + 1:03d}" for i in range(len(todo))], start_i=todo.touch_i,
                       env_text=["急落の前が上向き" if s == "buy" else "急騰の前が下向き" for s in todo.side])
    for c in ("touch_i", "low_i", "start_i", "k", "dip_h", "bounce_h"):
        todo[c] = todo[c].astype(int)

    for r in todo.itertuples():                                              # 「入る」と描く回は、利確が損切りの 2 倍以上の物だけ
        assert picture_gate.check(1 if r.side == "buy" else -1, r.entry, r.stop, r.target_far)[0]

    def marks(it):
        buy = it.side == "buy"
        ext5, ext1 = (b.l.values, h.l.values) if buy else (b.h.values, h.h.values)
        far = "-" if buy else "+"
        return [(it.dip_h, ext1[it.dip_h], f"① {far}3σ付近(急{'落' if buy else '騰'})"), (it.bounce_h, h.c.values[it.bounce_h], "② 反発(終値)"),
                (int(prep[4][it.low_i]) + 1, ext5[it.low_i], f"③ もう一度{far}2σ")]

    r11.draw(todo, prep, marks)


def draw_c(prep):
    import draw as D
    plt, Image = D.plt, D.Image
    h, y = prep[1], prep[3]
    z = even(pd.read_csv(TABLES / "r13_places_t1.csv", comment="#", parse_dates=["h1_bar_utc", "h1_bar_jst"]), 6)
    for q, it in enumerate(z.itertuples()):
        name, buy, i = f"R13C_{q + 1:03d}", it.side == "buy", int(it.h1_i)
        s = i - 59
        fig = plt.figure(figsize=(14, 8), dpi=100)
        ax = fig.add_axes([.07, .1, .9, .78])
        x = np.arange(60)
        D.bands(ax, x, y, s, i + 1)
        D.candles(ax, x, *(h[k].values[s:i + 1] for k in "ohlc"), "#1a9850", "#d73027")
        val = h.l.iat[i] if buy else h.h.iat[i]
        ax.plot(59, val, "o", ms=12, mfc="none", mec="black", mew=2, zorder=6)
        ax.annotate(f"{'-' if buy else '+'}{it.touched}に届いた足", (59, val), xytext=(.72, .05 if buy else .95), textcoords="axes fraction", fontsize=13,
                    ha="center", va="center", bbox=dict(fc="white", ec="black", pad=3), arrowprops=dict(arrowstyle="->", lw=1.2))
        lo, hi = ax.get_ylim()
        ax.set_ylim(lo - (hi - lo) * (.12 if buy else 0), hi + (hi - lo) * (0 if buy else .12))
        ticks = [0, 12, 24, 36, 48, 59]
        ax.set_xticks(ticks, [f"{h.t.iat[s + t] + JST:%m/%d\n%H:%M}" for t in ticks], fontsize=11)
        ax.set_xlim(-1, 61)
        fig.text(.07, .965, f"{name}  ドル円 60分足  戦術①の場所({'買い' if buy else '売り'})  {it.h1_bar_jst:%Y-%m-%d %H:%M} の足(日本時間)", fontsize=14, va="center")
        fig.text(.07, .932, "平行の時に端へ届き、直前10本の安値・高値を越えていない所。場所だけで、入る形はまだ作っていない。", fontsize=12, va="center")
        fig.text(.07, .902, NOTE + "。王道の検証ではない。この足より後は描いていない。", fontsize=11, color="#8b0000", va="center")
        path = r11.OUT / f"{name}.png"
        fig.savefig(path)
        plt.close(fig)
        Image.open(path).convert("RGB").quantize(64, dither=Image.Dither.NONE).save(path, optimize=True)
        print(name, it.side, path.stat().st_size)


def draw():
    prep = prepare(load())
    draw_b(prep)
    draw_c(prep)


if __name__ == "__main__":
    {"fit": fit, "new24": new24, "shares": shares, "places": places, "draw": draw}[sys.argv[1]]()
