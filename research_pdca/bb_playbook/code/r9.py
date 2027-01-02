"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない。
第 9 回(PLAN_R9.md の順番 1・2)。2022-09-01〜2023-02-28。勝ち負け・入った後の値動きは計算も表示もしない。
直しは 2 つ:60 分足の向き(B50)、戦術③を 19 項目と 4 つの確認に入れる(B49)。ほかは第 8 回のまま。
  python -B r9.py items | cut 開始 終了 | draw"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import r7                                                                    # noqa: E402
import r8                                                                    # noqa: E402
from signals import TABLES, HERE, load, context, attach, gap_starts, write, np, pd   # noqa: E402

OUT = HERE.parent.parent / "docs" / "research" / "bb_playbook_r9"
yn = r7.yn


def h1_move(y, j):
    """閉じた 60 分足 j の、中心線の直近 5 本の動き ÷ 今の 1σ(B50)。-> (値, 向き)"""
    v = float((y["sma"][j] - y["sma"][j - 5]) / y["sd"][j])
    return v, "up" if v > 0.1 else "down" if v < -0.1 else "flat"


def build(m1):
    """戦術①②③の合図(③も同じ入る値段・損切り B21・利確)。"""
    b, h, x, y, rows = context(m1, "M5H1")
    s = attach(b, rows, gap_starts(m1[["t"]]), "M5H1")
    s["release_types"] = s.release_types.fillna("")
    return b, h, x, y, s


def t3_items(s, b, x):
    rows = []
    for r in s.itertuples():
        k, ci, sg = int(r.k), int(r.cross_i), 1 if r.side == "buy" else -1
        sq, rng = r7.squeeze(x, k)
        env = "squeeze" if sq else "up" if x["exp_up"][k] else "down" if x["exp_down"][k] else "neither"
        opp = x["exp_down"][k] if sg > 0 else x["exp_up"][k]
        c, m, e = sg * b.c.values, sg * x["sma"], sg * x["ema"]
        a = dict.fromkeys(r7.P, "対象外")
        a["P01"] = yn(np.isfinite(x["sma"][k]) and x["sd"][k] > 0)
        a["P02"] = yn(sg * r.slope > 0.1)
        a["P03"] = "分からない" if env == "neither" else "○"
        a["P04"] = yn(not sq and not opp)
        a["P12"] = yn(c[ci - 1] <= m[ci - 1] and np.all(c[ci:k + 1] > m[ci:k + 1]) and e[k - 1] <= m[k - 1] and e[k] > m[k])
        a["P15"] = yn(sg * (r.swing - r.stop) > 0)
        a["P16"] = yn(r.center_pips > 0 or r.band2_pips > 0)
        a["P17"] = yn(r.rr_2sigma >= 2)
        a["P19"] = "対象外" if sg > 0 else "○"
        rows.append(dict(id=r.id, tactic=r.tactic, side=r.side, signal_utc=r.signal_utc, signal_jst=r.signal_jst, k=k, **a,
                         env=env, centre_range=rng["sma"], stop_pips=r.stop_pips, target2_pips=r.band2_pips, rr_2sigma=r.rr_2sigma, cross_bars=k - ci))
    return pd.DataFrame(rows)


def fourth(tactic):
    return "P12" if tactic == "T3" else "P13"


def items(s, b, x, h, y):
    parts = []
    old = s[s.tactic != "T3"]
    if len(old):
        parts.append(r8.items(old, b, x).set_index(old.index))
    new = s[s.tactic == "T3"]
    if len(new):
        parts.append(t3_items(new, b, x).set_index(new.index))
    t = pd.concat(parts).sort_index()
    ht = h.t.values
    moves = [h1_move(y, int(np.searchsorted(ht, np.datetime64(r.ctx_bar_utc)))) for r in s.itertuples()]
    t["ctx_move5"], t["ctx_dir5"] = [v for v, _ in moves], [d for _, d in moves]
    t["P14_old"] = [yn(d != ("down" if side == "buy" else "up")) for d, side in zip(s.ctx_dir, s.side)]
    t["P14"] = [yn(d != ("down" if side == "buy" else "up")) for d, side in zip(t.ctx_dir5, t.side)]
    for col, p14 in (("P18", "P14"), ("P18_oldP14", "P14_old")):
        t[col] = [yn(all(r[p] == "○" for p in (p14, "P04", "P17", fourth(r["tactic"])))) for r in t.to_dict("records")]
    t["enter"], t["enter_old"] = t.P18, t.P18_oldP14
    return t


def make_items():
    m1 = load()
    b, h, x, y, s = build(m1)
    assert s.ctx_slope.notna().all()
    t = items(s, b, x, h, y)
    t = t.drop(columns=[c for c in t.columns if c.endswith("_b45") or c in ("enter_b44",)])
    t["after_gap"], t["entry"], t["stop"], t["target_2sigma"], t["entry_utc"] = s.after_gap, s.entry, s.stop, s.target_2sigma, s.entry_utc
    write(t, "items_r9.csv")
    r8t = pd.read_csv(TABLES / "items_r8.csv", comment="#")
    m = r8t.merge(t, on="id", suffixes=("_8", ""))
    assert len(m) == len(r8t) == int((t.tactic != "T3").sum())
    print("第 8 回と違う(①②・P14 と P18 以外)", {p: int((m[f"{p}_8"] != m[p]).sum()) for p in r7.P if p not in ("P14", "P18") and (m[f"{p}_8"] != m[p]).any()},
          "P14_old が第 8 回の P14 と違う", int((m.P14_8 != m.P14_old).sum()))
    for tac, z in t.groupby("tactic"):
        n = {"①60分足": z.P14, "②形": z.P04, "③2倍": z.P17, "④合図": z[fourth(tac)]}
        print(tac, "合図", len(z), z.side.value_counts().to_dict(), {k: int((v == "○").sum()) for k, v in n.items()},
              "全部○", int((z.enter == "○").sum()), z[z.enter == "○"].side.value_counts().to_dict(), "前の P14 なら", int((z.enter_old == "○").sum()),
              "P14 変化 ○→×", int(((z.P14_old == "○") & (z.P14 == "×")).sum()), "×→○", int(((z.P14_old == "×") & (z.P14 == "○")).sum()))
    e = t[t.enter == "○"]
    print("入る", len(e), "前の P14", int((t.enter_old == "○").sum()), "月ごと", e.signal_utc.dt.strftime("%y-%m").value_counts().sort_index().to_dict())
    z = t[t.tactic != "T3"]
    print("①②で ④ を「平均足か5EMA」にすると増える分", int(((z.P14 == "○") & (z.P04 == "○") & (z.P17 == "○") & (z.P13 == "×")).sum()))
    z = t[t.tactic == "T3"]
    print("③ 抜けてから合図までの本数", z.cross_bars.describe().round(1).to_dict())
    print("入る回:スプレッドが損切りの2割超", int((e.merge(s[["id", "spread_pips"]], on="id").eval("spread_pips > 0.2*stop_pips")).sum()),
          "窓の後", int((e.after_gap == "○").sum()), "損切り中央値", round(e.stop_pips.median(), 1))


def picks():
    """入る回を時刻順に等間隔で 6 枚。③が 3 回以上あれば ③ を 3 枚以上(③ 3 + ①② 3。足りない側は他で埋める)。"""
    t = pd.read_csv(TABLES / "items_r9.csv", comment="#")
    e = t[t.enter == "○"].sort_values(["signal_utc", "tactic", "side"])
    even = lambda z, n: z.iloc[[int(len(z) / n / 2 + j * len(z) / n) for j in range(n)]] if len(z) > n else z   # noqa: E731
    got = even(e, 6)
    a, o = e[e.tactic == "T3"], e[e.tactic != "T3"]
    if (got.tactic == "T3").sum() < 3 <= len(a):
        no = min(3, len(o))
        got = pd.concat([even(a, min(6 - no, len(a))), even(o, no)]).sort_values(["signal_utc", "tactic", "side"])
    if not (got.tactic == "T3").any():                  # ③の入る回が無い時は、ほかの 3 つが ○ の ③(絵には「見送り」と出る)を足して 6 枚にする
        w = t[(t.tactic == "T3") & (t.P14 == "○") & (t.P04 == "○") & (t.P12 == "○")].sort_values(["signal_utc", "side"])
        got = pd.concat([got, even(w, 6 - len(got))])
    got = got.sort_values(["signal_utc", "tactic", "side"])
    return got.assign(picture=[f"R9_{i + 1:03d}" for i in range(len(got))])


def top(it):
    t3 = it["tactic"] == "T3"
    names = (("P14", "① 60分足が逆でない"), ("P04", "② バンドの形が入り方と合う"), ("P17", "③ 利確が損切りの2倍以上"),
             (fourth(it["tactic"]), "④ 5EMAが中心線を抜けた" if t3 else "④ 足の色が変わった"))
    return [("4つの確認", it["enter"])] + [(f"{n}  {it[p]}", it[p]) for p, n in names]


def extra_fn(p, it, old):
    if p == "P14":
        return f" 直近5本 {it['ctx_move5']:+.2f}(前の見方 {it['P14_old']})"
    if p == "P12" and it["tactic"] == "T3":
        return f" 足が抜けて{int(it['cross_bars'])}本後"
    if p == "P02" and it["tactic"] == "T3":
        return old
    return r8.extra_fn(p, it, old)


def draw():
    m1 = load()
    b, h, x, y, s = build(m1)
    z = picks()
    d5 = pd.read_csv(TABLES / "items_r9.csv", comment="#").set_index("id")
    s["ctx_dir"], s["ctx_slope"] = d5.loc[s.id, "ctx_dir5"].values, d5.loc[s.id, "ctx_move5"].values   # 絵の 60 分足の見出しも新しい向き
    r7.draw_all(z, s, (b, h, x, y, None), OUT, top, extra_fn)


def cut(lo, hi):
    """合図の足が閉じた所(+入る足の最初の 1 分の始値)でデータを切って作り直し、答えと値段が同じか。"""
    ref = pd.read_csv(TABLES / "items_r9.csv", comment="#", parse_dates=["signal_utc", "entry_utc"])
    t3 = ref.index[ref.tactic == "T3"]
    ref = ref.drop(t3.difference(t3[::10])).reset_index(drop=True)          # ③は多いので 10 回に 1 回。①②は全部
    m1 = load()
    mt = m1.t.values
    keys = r7.P + ["P14_old", "enter", "enter_old", "ctx_move5", "stop_pips", "rr_2sigma", "entry", "stop", "target_2sigma"]
    bad, done = [], 0
    for o in ref.iloc[lo:hi].itertuples():
        i0 = int(np.searchsorted(mt, np.datetime64(o.signal_utc - pd.Timedelta(days=15))))
        i1 = int(np.searchsorted(mt, np.datetime64(o.entry_utc + pd.Timedelta(minutes=5))))
        part = m1.iloc[i0:i1]
        part = part.drop(part.index[part.t >= o.entry_utc][1:]).reset_index(drop=True)
        b, h, x, y, rows = context(part, "M5H1")
        got = [g for g in rows if g["signal_utc"] == o.signal_utc and g["tactic"] == o.tactic and g["side"] == o.side]
        done += 1
        if not got:
            bad.append((o.id, "合図が出ない"))
            continue
        a = attach(b, got, gap_starts(part[["t"]]), "M5H1")
        a["id"] = o.id
        new = items(a, b, x, h, y)
        new["entry"], new["stop"], new["target_2sigma"] = a.entry, a.stop, a.target_2sigma
        new = new.iloc[0]
        diff = [c for c in keys if not (new[c] == getattr(o, c) if isinstance(new[c], str) else abs(new[c] - getattr(o, c)) < 1e-4)]
        if diff:
            bad.append((o.id, diff))
    print("後を切った点検", lo, "〜", lo + done, "/", len(ref), "違う", len(bad), bad[:8])


if __name__ == "__main__":
    mode, *args = sys.argv[1:]
    {"items": make_items, "cut": cut, "draw": draw}[mode](*map(int, args))
