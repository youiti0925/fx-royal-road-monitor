"""実験。観測専用 / READY通知不可 / 売買未使用。
6 回目の直し(B40)。5 回目の表は残し、直し C(戦術①の平ら)と D(戦術②の順番と新しさ)を足して ○ を付け直す。
勝ち負け・出方は計算しない。  python -B round6.py tables | draw"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from signals import PAIRS, TABLES, HERE, START, END, load, bars, indicators, mark, write, np, pd   # noqa: E402
import round5   # noqa: E402

RANGE_MAX, NEAR2, WINDOW = 0.1, 0.1, 21


def apply(s, b, x):
    lo_b, hi_b = b.l.values, b.h.values
    rows = []
    for r in s.itertuples():
        k, sg = int(r.k), 1 if r.side == "buy" else -1
        assert b.t.iat[k] == r.signal_utc
        width = 4 * x["sd"][k]
        mid = x["sma"][k - 20:k + 1]
        rng = (mid.max() - mid.min()) / width
        lo = lo_b if sg > 0 else -hi_b
        m, sd = sg * x["sma"], x["sd"]
        q = dict(centre_range=rng, sustained_against=mark(r.walk >= 7), stop_vs_spread=r.stop_pips / r.spread_pips,
                 third_bars_ago=k - int(r.low_i), third_dist=np.nan, D_window="", D_near2="")
        fail_c = r.tactic == "T1" and not rng <= RANGE_MAX
        if r.tactic == "T2":
            j, first = int(r.low_i), k - (WINDOW - 1)
            near3 = any(lo[i] <= m[i] - 3 * sd[i] + 0.2 * sd[i] for i in range(first, int(r.bounce_i)))
            q["D_window"] = mark(int(r.dip_i) >= first and near3)
            q["third_dist"] = (lo[j] - (m[j] - 2 * sd[j])) / (4 * sd[j])          # ③ の足の -2σ からの差 ÷ その足の幅
            q["D_near2"] = mark(abs(q["third_dist"]) <= NEAR2)
        why = []
        if fail_c:
            why.append("直しC centre_range")
        if q["D_window"] == "×":
            why.append("直しD 21本に収まらない")
        if q["D_near2"] == "×":
            why.append("直しD ③が-2σに届かない/離れすぎ")
        rows.append(dict(q, why6=" / ".join(why)))
    out = pd.concat([s, pd.DataFrame(rows, index=s.index)], axis=1)
    out["all_steps_r5"] = out.all_steps
    out.loc[out.why6.str.startswith("直しC"), ["step2", "P04_ok"]] = "×"
    out.loc[out.why6 != "", ["all_steps", "all_steps_center"]] = "×"
    return out


def read6(pair):
    s = pd.read_csv(TABLES / f"signals_6_{pair}.csv", comment="#", parse_dates=round5.DATES)
    for c in ("why", "why6", "release_types", "D_window", "D_near2"):
        s[c] = s[c].fillna("")
    return s


def grades():
    """私(設計した AI)の見た答えを、組と合図の番号に結び付ける。"""
    g = pd.read_csv(HERE / "LOOK_R4_BY_DESIGNER.csv", comment="#")[["picture", "grade"]]
    ls = pd.read_csv(TABLES / "look_set_4.csv", comment="#")[["picture", "pair", "id"]]
    r5 = pd.concat([ok.assign(pair=pair)[["picture", "pair", "id"]] for pair, ok in round5.picks()])
    return g.merge(pd.concat([ls, r5]), on="picture")


def tables():
    m1 = load()
    mins = m1.t[(m1.t >= START) & (m1.t < END)]
    nw = int((mins.dt.to_period("W-SAT").value_counts() >= 1440).sum())
    gr = grades()
    compare, changed, cache = [], [], {}
    for pair, (tf, _) in PAIRS.items():
        if tf not in cache:
            b = bars(m1, pd.Timedelta(minutes=tf))
            cache[tf] = b, indicators(b)
        s = apply(round5.read5(pair), *cache[tf])
        write(s, f"signals_6_{pair}.csv")
        for tac in ("T1", "T2", "all"):
            for side in ("buy", "sell", "both"):
                z = s if tac == "all" else s[s.tactic == tac]
                z = z if side == "both" else z[z.side == side]
                n = {f"ok_round{i}": int((z[c] == "○").sum()) for i, c in ((4, "all_steps_r4"), (5, "all_steps_r5"), (6, "all_steps"))}
                was = z[z.all_steps_r5 == "○"]
                compare.append(dict(pair=pair, tactic=tac, side=side, **n, **{f"per_week_round{i}": n[f"ok_round{i}"] / nw for i in (4, 5, 6)},
                                    dropped_A=int(((z.all_steps_r4 == "○") & z.why.str.startswith("直しA")).sum()),
                                    dropped_B=int(((z.all_steps_r4 == "○") & z.why.str.startswith("直しB")).sum()),
                                    dropped_C=int(was.why6.str.contains("直しC").sum()),
                                    dropped_D=int(was.why6.str.contains("直しD").sum()),
                                    dropped_D_window=int(was.why6.str.contains("21本").sum()),
                                    dropped_D_near2=int(was.why6.str.contains("③").sum()), weeks=nw))
        for r in s[s.all_steps_r4 == "○"].itertuples():
            g = gr[(gr.pair == pair) & (gr.id == r.id)]
            g4 = g[~g.picture.str.startswith("R5")]
            g5 = g[g.picture.str.startswith("R5")]
            changed.append(dict(pair=pair, id=r.id, tactic=r.tactic, side=r.side, signal_jst=r.signal_jst,
                                ok_round5=r.all_steps_r5, ok_round6=r.all_steps, why_round5=r.why, why_round6=r.why6,
                                slope=r.slope, centre_range=r.centre_range, third_bars_ago=r.third_bars_ago, third_dist=r.third_dist,
                                walk=r.walk, sustained_against=r.sustained_against, stop_vs_spread=r.stop_vs_spread, after_gap=r.after_gap,
                                r4_picture=" ".join(g4.picture), r4_grade=" ".join(g4.grade),
                                r5_picture=" ".join(g5.picture), r5_grade=" ".join(g5.grade)))
    c, ch = pd.DataFrame(compare), pd.DataFrame(changed)
    write(c, "round6_compare.csv")
    write(ch, "round6_changed.csv")
    pd.set_option("display.width", 250)
    print(c[c.side == "both"].drop(columns=["side", "weeks"]).round(2).to_string(index=False))
    print(c[(c.tactic == "all") & (c.side != "both")][["pair", "side", "ok_round4", "ok_round5", "ok_round6"]].to_string(index=False))
    for col in ("r4_grade", "r5_grade"):
        g = ch[ch[col] != ""]
        print(col, g.groupby([col, "ok_round6"]).size().to_dict())
    print(ch[ch.r5_grade != ""][["r5_picture", "tactic", "side", "r5_grade", "ok_round6", "centre_range", "third_bars_ago", "third_dist", "why_round6"]].round(2).to_string(index=False))
    print(ch[ch.r4_grade.str.contains("yes")][["r4_picture", "ok_round6", "why_round5", "why_round6", "slope", "centre_range", "third_bars_ago", "third_dist"]].round(3).to_string(index=False))


def picks():
    """M5/H1 は全部。M1/M15 は 20 回以下なら全部、多ければ時刻順に等間隔で 18 回。"""
    out = []
    for pair, prefix, stem in (("M5H1", "R6O_", "contact_r6o"), ("M1M15", "R6M_", "contact_r6m")):
        s = read6(pair)
        ok = s[s.all_steps == "○"].sort_values(["signal_utc", "tactic", "side"]).reset_index(drop=True)
        if pair != "M5H1" and len(ok) > 20:
            step = len(ok) / 18
            ok = ok.iloc[[int(step / 2 + j * step) for j in range(18)]].reset_index(drop=True)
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
    {"tables": tables, "draw": draw_all}[sys.argv[1]]()
