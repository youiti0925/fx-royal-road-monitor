"""実験。観測専用 / READY通知不可 / 売買未使用。
5 回目の直し(B39)。4 回目の合図(signals_4_*.csv)はそのまま残し、確認2 に 2 つの決まりを足して ○ を付け直す。
勝ち負け・出方は計算しない。  python -B round5.py tables | check | draw"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from signals import PAIRS, NOTE, TABLES, HERE, START, END, load, bars, indicators, mark, write, np, pd   # noqa: E402

FLAT = 0.1
DATES = ["signal_utc", "signal_jst", "entry_utc", "ctx_bar_utc"]


def read4(pair):
    return pd.read_csv(TABLES / f"signals_4_{pair}.csv", comment="#", parse_dates=DATES)


def measures(b, x, k, sg):
    """足 k までの値だけで決まる列。"""
    width = 4 * x["sd"][k]
    ratio = width / np.median(4 * x["sd"][k - 60:k])
    c, m, s = b.c.values[k - 9:k + 1], x["sma"][k - 9:k + 1], x["sd"][k - 9:k + 1]
    return dict(centre_against=mark(sg * x["slope"][k] < -FLAT), width_ratio=ratio, width_stable=mark(0.67 <= ratio <= 1.5),
                walk=int((sg * (c - (m - sg * s)) < 0).sum()),
                counter_exp=mark(x["exp_down" if sg > 0 else "exp_up"][k]), centre_flat=mark(abs(x["slope"][k]) <= FLAT))


def apply(s, b, x):
    rows = []
    for r in s.itertuples():
        assert b.t.iat[r.k] == r.signal_utc
        q = measures(b, x, r.k, 1 if r.side == "buy" else -1)
        why = []
        if r.tactic == "T2" and q["counter_exp"] == "○":
            why.append("直しA 逆向きの拡散")
        if r.tactic == "T1" and q["centre_flat"] == "×":
            why.append(f"直しB 中心線が横ばいでない({r.slope:+.2f})")
        rows.append(dict(q, why=" / ".join(why)))
    out = pd.concat([s, pd.DataFrame(rows, index=s.index)], axis=1)
    stop = out.why != ""
    out["all_steps_r4"] = out.all_steps
    out.loc[stop, ["step2", "P04_ok", "all_steps", "all_steps_center"]] = "×"
    return out


def read5(pair):
    s = pd.read_csv(TABLES / f"signals_5_{pair}.csv", comment="#", parse_dates=DATES)
    s["why"] = s.why.fillna("")
    s["release_types"] = s.release_types.fillna("")
    return s


def tables():
    m1 = load()
    mins = m1.t[(m1.t >= START) & (m1.t < END)]
    weeks = mins.dt.to_period("W-SAT").value_counts()
    nw = int((weeks >= 1440).sum())
    look = pd.read_csv(HERE / "LOOK_R4_BY_DESIGNER.csv", comment="#")
    ls = pd.read_csv(TABLES / "look_set_4.csv", comment="#")[["picture", "pair", "id"]]
    look = ls.merge(look, on="picture")
    compare, changed, cache = [], [], {}
    for pair, (tf, _) in PAIRS.items():
        if tf not in cache:
            b = bars(m1, pd.Timedelta(minutes=tf))
            cache[tf] = b, indicators(b)
        s = apply(read4(pair), *cache[tf])
        write(s, f"signals_5_{pair}.csv")
        for tac in ("T1", "T2", "all"):
            for side in ("buy", "sell", "both"):
                z = s if tac == "all" else s[s.tactic == tac]
                z = z if side == "both" else z[z.side == side]
                a, c = int((z.all_steps_r4 == "○").sum()), int((z.all_steps == "○").sum())
                compare.append(dict(pair=pair, tactic=tac, side=side, signals=len(z), ok_round4=a, ok_round5=c,
                                    per_week_round4=a / nw, per_week_round5=c / nw, weeks=nw))
        ok = s[s.all_steps_r4 == "○"]
        for r in ok.itertuples():
            g = look[(look.pair == pair) & (look.id == r.id)]
            changed.append(dict(pair=pair, id=r.id, tactic=r.tactic, side=r.side, signal_jst=r.signal_jst,
                                round5="○のまま" if r.all_steps == "○" else "×になった", why=r.why,
                                slope=r.slope, centre_against=r.centre_against, counter_exp=r.counter_exp,
                                width_ratio=r.width_ratio, width_stable=r.width_stable, walk=r.walk,
                                r4_picture=g.picture.iat[0] if len(g) else "", r4_grade=g.grade.iat[0] if len(g) else "",
                                r4_reason=g.reason.iat[0] if len(g) else ""))
    write(pd.DataFrame(compare), "round5_compare.csv")
    ch = pd.DataFrame(changed)
    write(ch, "round5_changed.csv")
    pd.set_option("display.width", 250)
    c = pd.DataFrame(compare)
    print(c[c.side == "both"][["pair", "tactic", "signals", "ok_round4", "ok_round5", "per_week_round4", "per_week_round5"]].round(2).to_string(index=False))
    print(c[(c.tactic == "all") & (c.side != "both")][["pair", "side", "ok_round4", "ok_round5"]].to_string(index=False))
    print(ch.groupby(["pair", "round5", "why"]).size().to_string())
    g = ch[ch.r4_grade != ""]
    print(g.groupby(["r4_grade", "round5"]).size().to_string())
    print(g[["r4_picture", "tactic", "side", "r4_grade", "round5", "slope", "counter_exp", "centre_against", "width_ratio", "walk", "why"]]
          .sort_values("r4_picture").round(2).to_string(index=False))


def check(n=30, seed=1):
    """足した列が、合図の足で切ったデータでも同じになるか。"""
    m1 = load()
    for pair, (tf, _) in PAIRS.items():
        s = read5(pair)
        ok = same = 0
        for j in np.random.RandomState(seed).choice(len(s), n, replace=False):
            r = s.iloc[j]
            end = r.signal_utc + pd.Timedelta(minutes=tf)
            part = m1[(m1.t < end) & (m1.t >= r.signal_utc - pd.Timedelta(days=15))]
            b = bars(part, pd.Timedelta(minutes=tf))
            q = measures(b, indicators(b), len(b) - 1, 1 if r.side == "buy" else -1)
            same += b.t.iat[-1] == r.signal_utc and all(np.isclose(q[c], r[c], atol=1e-5) if c in ("width_ratio", "walk") else q[c] == r[c] for c in q)
            ok += 1
        print(pair, "cut same", same, "/", ok)


def picks():
    """M5/H1 は全部、M1/M15 は時刻順に等間隔で 12 回(見た目で選ばない)。"""
    out = []
    for pair, prefix, stem, count in (("M5H1", "R5O_", "contact_r5o", None), ("M1M15", "R5M_", "contact_r5m", 12)):
        s = read5(pair)
        ok = s[s.all_steps == "○"].sort_values(["signal_utc", "tactic", "side"]).reset_index(drop=True)
        if count and len(ok) > count:
            step = len(ok) / count
            ok = ok.iloc[[int(step / 2 + j * step) for j in range(count)]].reset_index(drop=True)
        ok["picture"] = [f"{prefix}{i + 1:03d}" for i in range(len(ok))]
        ok["sheet"] = [f"{stem}_{i // 6 + 1:02d}" for i in range(len(ok))]
        out.append((pair, ok))
    return out


def draw_all():
    import draw
    from signals import context
    m1 = load()
    for pair, ok in picks():
        b, h, x, y, _ = context(m1, pair)
        for r in ok.itertuples():
            assert b.t.iat[r.k] == r.signal_utc
            draw.draw(b, h, x, y, r, r.picture, "", compact=True, pair=pair)
            path = draw.OUT / f"{r.picture}.png"
            draw.Image.open(path).convert("RGB").quantize(256, dither=draw.Image.Dither.NONE).save(path, optimize=True)
        for name, g in ok.groupby("sheet"):
            draw.sheet(list(g.picture), name)
        print(pair, len(ok), [(r.picture, r.id, r.side) for r in ok.itertuples()])


if __name__ == "__main__":
    {"tables": tables, "check": check, "draw": draw_all}[sys.argv[1]]()
