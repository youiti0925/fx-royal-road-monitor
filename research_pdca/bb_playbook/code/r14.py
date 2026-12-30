"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない。
第 14 回(PLAN_R14.md)。環境の線の動きを 60 分足の ATR(14 本、TR の単純平均)で割る。戦術②・①は数え直さない。
2022-09-01〜2023-02-28。勝ち負け・後の値動きは計算しない。新しい 24 本の答えは画面に出さない。
  python -B r14.py fit | new24 | shares"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from signals import (TABLES, HERE, NOTE, JST, START, END, load, bars, indicators, write, np, pd)   # noqa: E402

OUT = HERE.parent.parent / "docs" / "research" / "bb_playbook" / "r14_env"
JA = {"parallel": "平行", "up": "上向き", "down": "下向き", "neither": "どちらでもない"}
EYE = {"8": "parallel", "9": "up", "9d": "down", "n": "neither"}
GRID = [round(v / 10, 1) for v in range(1, 31)]
H1 = pd.Timedelta(hours=1)


def atr(h, length=14):
    pc = h.c.shift(1)
    tr = pd.concat([h.h - h.l, (h.h - pc).abs(), (h.l - pc).abs()], axis=1).max(axis=1)
    return tr.rolling(length).mean().values


def measures(h, y):
    """閉じた足 i:中心線・+2σ・−2σ が n 本で動いた量 ÷ i の ATR。i までの値だけ。"""
    a = atr(h)
    out = {"atr": a}
    for n in (5, 10):
        for name, line in (("c", y["sma"]), ("u", y["u2"]), ("l", y["l2"])):
            v = np.full(len(a), np.nan)
            v[n:] = (line[n:] - line[:-n]) / a[n:]
            out[f"{name}{n}"] = v
    return out


def classify(m, a, c, n):
    """平行を先に。"""
    mc, mu, ml = m[f"c{n}"], m[f"u{n}"], m[f"l{n}"]
    env = np.full(len(mc), "neither", dtype=object)
    env[(mc >= c - 1e-12) & (mu >= c - 1e-12)] = "up"
    env[(mc <= -c + 1e-12) & (ml <= -c + 1e-12)] = "down"
    env[(np.abs(mu) <= a + 1e-12) & (np.abs(ml) <= a + 1e-12)] = "parallel"
    return env


def best(m, idx, eye):
    """同点は n が小さい → a が小さい → c が小さい。"""
    want = np.array([EYE[e] for e in eye], dtype=object)
    sub = {k: v[idx] for k, v in m.items()}
    rows = [(-int((classify(sub, a, c, n) == want).sum()), n, a, c) for n in (5, 10) for a in GRID for c in GRID]
    return sorted(rows)


def h1():
    h = bars(load(), H1)
    return h, indicators(h)


def looked(h):
    """前の 48 枚(目の答え+足の番号)。第 12 回の 9 は E16・E20 が下向き、ほかは上向き(PLAN_R14)。"""
    parts = []
    for rnd, look in (("r12", "LOOK_R12_ENV_BY_DESIGNER.csv"), ("r13", "LOOK_R13_ENV_BY_DESIGNER.csv")):
        key = pd.read_csv(TABLES / f"{rnd}_env_key.csv", comment="#", usecols=["picture", "h1_bar_utc"], parse_dates=["h1_bar_utc"])
        t = pd.read_csv(HERE / look, dtype=str)
        t = t.rename(columns={t.columns[1]: "eye"})[["picture", "eye"]]
        t.loc[t.picture.isin(["E16", "E20"]) & (t.eye == "9"), "eye"] = "9d"
        parts.append(t.merge(key, on="picture"))
    t = pd.concat(parts, ignore_index=True)
    assert len(t) == 48 and t.eye.isin(list(EYE)).all()
    t["i"] = np.searchsorted(h.t.values, t.h1_bar_utc.values)
    assert (h.t.values[t.i] == t.h1_bar_utc.values).all()
    return t


def params():
    p = pd.read_csv(TABLES / "r14_params.csv", comment="#").iloc[0]
    return float(p.a), float(p.c), int(p.n)


def fit():
    h, y = h1()
    m = measures(h, y)
    t = looked(h)
    rows = best(m, t.i.values, t.eye.tolist())
    score, n, a, c = rows[0]
    tied = [r for r in rows if r[0] == score]
    write(pd.DataFrame([dict(n=n, a=a, c=c, matched=-score, of=48, tied_sets=len(tied))]), "r14_params.csv")
    env = classify(m, a, c, n)[t.i]
    t = t.assign(program=[{v: k for k, v in EYE.items()}[e] for e in env])
    t["match"] = np.where(t.eye == t.program, "○", "×")
    t["centre"], t["upper"], t["lower"], t["atr_pips"] = m[f"c{n}"][t.i], m[f"u{n}"][t.i], m[f"l{n}"][t.i], m["atr"][t.i] * 100
    write(t[["picture", "h1_bar_utc", "eye", "program", "match", "centre", "upper", "lower", "atr_pips"]], "r14_fit48.csv")
    print("n", n, "a", a, "c", c, "合った", -score, "/ 48  同点の組", len(tied),
          "a の範囲", min(r[2] for r in tied), max(r[2] for r in tied), "c の範囲", min(r[3] for r in tied), max(r[3] for r in tied), "n", sorted({r[1] for r in tied}))
    print("n ごとの最高", {v: -min(r[0] for r in rows if r[1] == v) for v in (5, 10)})
    print("第12回の24枚", int((t.match[:24] == "○").sum()), "第13回の24枚", int((t.match[24:] == "○").sum()))
    print("目→プログラム", t.groupby(["eye", "program"]).size().to_dict())
    print("外れ", [(p, e, g) for p, e, g, ok in zip(t.picture, t.eye, t.program, t.match) if ok == "×"])
    print("指定の組 (5, 0.7, 0.2)", int((classify({k: v[t.i] for k, v in m.items()}, .7, .2, 5) == np.array([EYE[e] for e in t.eye], dtype=object)).sum()))


def new24():
    import draw as D
    plt, Image = D.plt, D.Image
    a, c, n = params()
    h, y = h1()
    m = measures(h, y)
    env = classify(m, a, c, n)
    used = looked(h).i.values
    idx = np.flatnonzero((h.t >= START) & (h.t < END) & np.isfinite(y["sd"]) & np.isfinite(m[f"c{n}"]))
    pool = np.array([i for i in idx if np.min(np.abs(used - i)) > 30])
    picked = [int(pool[int(len(pool) / 48 + q * len(pool) / 24)]) for q in range(24)]
    number = np.random.RandomState(14).permutation(24)
    OUT.mkdir(parents=True, exist_ok=True)
    key = []
    for q, num in enumerate(number):
        i, name = picked[q], f"G{num + 1:02d}"
        key.append(dict(picture=name, h1_bar_utc=h.t.iat[i], h1_bar_jst=h.t.iat[i] + JST, program_env=env[i],
                        centre=m[f"c{n}"][i], upper=m[f"u{n}"][i], lower=m[f"l{n}"][i], atr_pips=m["atr"][i] * 100))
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
        path = OUT / f"{name}.png"
        fig.savefig(path)
        plt.close(fig)
        Image.open(path).convert("RGB").quantize(64, dither=Image.Dither.NONE).save(path, optimize=True)
    write(pd.DataFrame(key).sort_values("picture"), "r14_env_key.csv")
    gaps = np.diff(sorted(picked))
    print("24 枚。除いた後の母数", len(pool), "選んだ足の間隔の最小", int(gaps.min()), "最大のバイト", max(p.stat().st_size for p in OUT.glob("G*.png")))


def shares():
    a, c, n = params()
    h, y = h1()
    m = measures(h, y)
    env = classify(m, a, c, n)
    ok = ((h.t >= START) & (h.t < END) & np.isfinite(y["sd"])).values
    t = pd.DataFrame(dict(h1_bar_utc=h.t, env_r14=env, **m))[ok]
    write(t, "r14_h1.csv")
    print("全部の足", len(t), {JA[k]: f"{int((t.env_r14 == k).sum())} ({(t.env_r14 == k).mean() * 100:.1f}%)" for k in JA})
    mc, mu, ml = t[f"c{n}"], t[f"u{n}"], t[f"l{n}"]
    par = t.env_r14 == "parallel"
    print("平行のうち、上向き/下向きの条件にも当たる足", int((par & (((mc >= c) & (mu >= c)) | ((mc <= -c) & (ml <= -c)))).sum()),
          "平行のうち中心線の動きが c 以上", int((par & (mc.abs() >= c)).sum()))
    print("上下のうち反対側の線が逆向きに a 超", int((((t.env_r14 == "up") & (ml < -a)) | ((t.env_r14 == "down") & (mu > a))).sum()))
    e = t.env_r14.values
    runs = np.diff(np.flatnonzero(np.r_[True, e[1:] != e[:-1], True]))
    print("同じ答えが続く長さ 中央値", float(np.median(runs)), "平均", round(float(runs.mean()), 1))


if __name__ == "__main__":
    {"fit": fit, "new24": new24, "shares": shares}[sys.argv[1]]()
