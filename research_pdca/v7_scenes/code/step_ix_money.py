"""実験。観測専用 / 売買未使用。賭け方 G1〜G9(IDEA_PLAN)。お金の決まりは step_go_money と同じ(入る時に 終わった回までの元手 × 割合、25 倍の上限は 1 回ごと、同じ分は入るのが先)。
並び q = 列 in・out(時刻)・R・幅(R の 1 = 円)・入る値段。足す列: 丸の数(G1)・重ね(bool。G4・G5)・前の含み(G5)・id(G8)・穴(bool)。R が空(まだ・できない)の行は抜いて数える。
 穴をまたぐ回は、主と同じに数える。列 穴 があれば、表の横の 穴抜き_* の列に「穴をまたぐ回を除いた数」を並べる(直し 1 の 2)。
 G4 は合計 2% まで(1・2・3 つ)と、合計 3% までの 3 つ(直し 1 の 16)。
 G8 は、主より前に入る形。e2 が来なかった場面の絵を見るまで出さない(直し 1 の 14・16)。G8(…, e2なしの絵を見た=True) を付けない限り止まる。
 賭け方は向き(買い・売り)の列を読まない。鏡の世界で作った並びでも同じ表になる(test)。
 作る: q = 並び(足, 場面の列, 形を返す関数)。G5 の列 = 前の含み(足, 場面の列, q)。G6 は G6の並び(足, 場面の列)。
 使う: G1(q) … G9(q) -> 表(組・期間・回数・元手の倍・一番大きい減り・負け続き・勝率・1回の平均R)。G8(e2の並び, 線の所の並び, e2なしの絵を見た=True)。
 確かめ: python3 -B step_ix_money.py test(作り物の並びだけ)。"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
import pandas as pd

import step_ix_base as IX

LEVERAGE, F = 25, 0.01
YEAR2 = pd.Timestamp("2023-02-01")
DAY_SHIFT = pd.Timedelta("2h")                   # 日の区切り 22:00 UTC


def 回す(q, f=F, 重み=None):
    """-> dict(元手の倍, 一番大きい減り, 回数, 入った行, 抑えた回数)。重み(S, row) が 0 なら入らない。
    列 親(行の番号)があれば、親と同じ量を持つ(親が入っていない時は入らない)。"""
    rows = q.reset_index(drop=True).to_dict("records")
    ev = sorted([(r["in"], 0, i) for i, r in enumerate(rows)] + [(r["out"], 1, i) for i, r in enumerate(rows)])
    S = dict(eq=1.0, peak=1.0, open={}, closed=[], day=None, day_eq=1.0, day_streak=0)
    dd = 0.0; taken = []; capped = 0
    for k, (t, kind, i) in enumerate(ev):
        r = rows[i]; day = (t + DAY_SHIFT).normalize()
        if day != S["day"]: S.update(day=day, day_eq=S["eq"], day_streak=0)
        if kind == 0:
            cap = LEVERAGE * r["幅"] / r["入る値段"]
            if not cap > 0: raise ValueError("数えない: 幅か入る値段が 0 以下")
            parent = r.get("親")
            if parent is not None and not pd.isna(parent):
                if int(parent) not in S["open_all"]: continue
                want = S["open_all"][int(parent)] * r["幅"] / rows[int(parent)]["幅"] / S["eq"]
            else:
                want = f * (1.0 if 重み is None else 重み(S, r))
            if want <= 0: continue
            share = min(want, cap); capped += share < want - 1e-12
            S["open"][i] = share * S["eq"]; S.setdefault("open_all", {})[i] = S["open"][i]; taken.append(i)
        elif i in S["open"]:
            gain = S["open"].pop(i) * r["R"]; S["eq"] += gain; S["closed"].append(r["R"])
            S["day_streak"] = S["day_streak"] + 1 if r["R"] < 0 else 0
            if k + 1 == len(ev) or ev[k + 1][:2] != (t, 1):
                S["peak"] = max(S["peak"], S["eq"]); dd = max(dd, (S["peak"] - S["eq"]) / S["peak"])
        S.setdefault("open_all", {})
    return dict(元手の倍=S["eq"], 一番大きい減り=dd, 回数=len(taken), 入った行=taken, 抑えた回数=capped)


def _clean(q):
    miss = [c for c in ("in", "out", "R", "幅", "入る値段") if c not in q.columns]
    if miss: raise ValueError(f"列が無い {miss}")
    ok = q["R"].notna() & q["out"].notna()
    return q[ok].sort_values("in", kind="stable").reset_index(drop=True)


G8_印 = "主より前に入る形。e2 が来なかった場面の絵を見るまで出さない"


def _穴(q):
    return q["穴"].fillna(False).astype(bool) if "穴" in q else pd.Series(False, index=q.index)


def _穴抜き(t, t2):
    """t の横に、穴をまたぐ回を除いた表 t2 の数を並べる。"""
    for c in ("回数", "元手の倍", "一番大きい減り", "1回の平均R"): t["穴抜き_" + c] = t2[c].values
    return t


def 表(組, q, f=F, 重み=None):
    """年ごと(元手 1 から)と全期間の行。横に穴をまたぐ回を除いた数。"""
    return _穴抜き(_表(組, q, f, 重み), _表(組, q[~_穴(q)].reset_index(drop=True), f, 重み))


def _表(組, q, f, 重み):
    out = []
    for name, p in (("前の年", q[q["in"] < YEAR2]), ("後の年", q[q["in"] >= YEAR2]), ("全期間", q)):
        p = p.reset_index(drop=True); r = 回す(p, f, 重み); x = p.loc[r["入った行"]].sort_values(["out", "in"])["R"]
        streak = now = 0
        for v in x: now = now + 1 if v < 0 else 0; streak = max(streak, now)
        out.append(dict(組=組, 賭ける割合=f, 期間=name, 回数=r["回数"], 元手の倍=r["元手の倍"], 一番大きい減り=r["一番大きい減り"], 負けが続いた最大=streak,
                        勝率=float((x > 0).mean()) if len(x) else np.nan, **{"1回の平均R": float(x.mean()) if len(x) else np.nan}, 抑えた回数=r["抑えた回数"]))
    return pd.DataFrame(out)


def _cat(*t): return pd.concat(t, ignore_index=True)


def _main(q):
    return q[~q["重ね"].astype(bool)].reset_index(drop=True) if "重ね" in q else q


def G1(q, f=F):
    """○ の数: 前の年の 3 分の 1・3 分の 2 の所で区切る。多い組 1.5・中 1・少ない組 0.5。"""
    q = _main(_clean(q)); first = q.loc[q["in"] < YEAR2, "丸の数"].astype(float)
    if not len(first): raise ValueError("前の年の行が無いので区切れない")
    lo, hi = np.quantile(first, [1 / 3, 2 / 3])
    w = lambda S, r: 1.5 if r["丸の数"] > hi else (0.5 if r["丸の数"] <= lo else 1.0)
    t = _cat(表("主", q, f), 表("G1", q, f, w)); t.attrs["区切り"] = (float(lo), float(hi)); return t


def G2(q, fs=(0.005, 0.01, 0.02, 0.03)):
    q = _main(_clean(q)); return _cat(*(表(f"G2 {100 * f:g}%", q, f) for f in fs))


def _rest(streak, loss):
    def w(S, r):
        if streak and S["day_streak"] >= streak: return 0
        if loss and S["eq"] / S["day_eq"] - 1 <= -loss + 1e-12: return 0
        return 1
    return w


def G3(q, f=F):
    """その日(22:00 UTC 区切り)の中で 3 連敗、または終わった分が −2% → その日はもう入らない。"""
    q = _main(_clean(q))
    return _cat(表("主", q, f), 表("G3 3連敗か1日-2%", q, f, _rest(3, .02)), 表("G3 3連敗だけ", q, f, _rest(3, 0)), 表("G3 1日-2%だけ", q, f, _rest(0, .02)))


def _limit(n, total, f):
    def w(S, r):
        if len(S["open"]) >= n: return 0
        add = min(f, LEVERAGE * r["幅"] / r["入る値段"]) * S["eq"]
        return 0 if sum(S["open"].values()) + add > total * S["eq"] + 1e-12 else 1
    return w


def G4(q, f=F):
    """主+重ねの並びに、同時に 1・2・3 つまで + 乗っている賭けの合計 2% まで(越えるなら入らない)。3 つまで・合計 3% までの版も。"""
    q = _clean(q)
    return _cat(表("主", _main(q), f), *(表(f"G4 {n}つまで", q, f, _limit(n, .02, f)) for n in (1, 2, 3)),
                表("G4 3つまで(合計3%)", q, f, _limit(3, .03, f)))


def G5(q, f=F):
    """重ねの行を、前の持ちがその時に得(前の含み>0)か損かで分ける。前の含みが空の重ねは、どちらにも入れない。"""
    q = _clean(q); k = q["重ね"].astype(bool); v = q["前の含み"].astype(float)
    pick = lambda m: q[~k | (k & m)].reset_index(drop=True)
    return _cat(表("主", pick(k & False), f), 表("主+重ね全部", q, f), 表("G5 得の時だけ重ねる", pick(v > 0), f), 表("G5 損の時だけ重ねる", pick(v <= 0), f))


def G6(q, f=F):
    """q = G6の並び() の表(元の回 = 1 倍で損切りを入った値段へ、足した回 = 列 親)。比べる相手 = 元の決まりの並び(列 主R・主out)。"""
    q = q.reset_index(drop=True); tabs = []
    if "主R" in q:
        base = q[q["親"].isna()].drop(columns=["R", "out", "親"]).rename(columns={"主R": "R", "主out": "out"})
        if "主穴" in base: base = base.assign(穴=base["主穴"])      # 元の決まりが穴をまたいだか
        tabs.append(表("主", _clean(base), f))
    q = q[q["R"].notna() & q["out"].notna()]          # ここで抜いても番号は元のまま(親が抜けた足しは下で入らない)
    q = q[q["親"].isna() | q["親"].isin(q.index)].sort_values("in", kind="stable")

    def 足す(q):                                      # 年で切ると親の番号がずれるので、期間ごとに番号を付け直す
        out = []
        for name, p in (("前の年", q[q["in"] < YEAR2]), ("後の年", q[q["in"] >= YEAR2]), ("全期間", q)):
            p = p[p["親"].isna() | p["親"].isin(p.index)]
            new = {old: i for i, old in enumerate(p.index)}; p = p.assign(親=p["親"].map(new)).reset_index(drop=True); r = 回す(p, f); x = p.loc[r["入った行"], "R"]
            out.append(dict(組="G6 足す", 賭ける割合=f, 期間=name, 回数=r["回数"], 元手の倍=r["元手の倍"], 一番大きい減り=r["一番大きい減り"],
                            勝率=float((x > 0).mean()) if len(x) else np.nan, **{"1回の平均R": float(x.mean()) if len(x) else np.nan}, 抑えた回数=r["抑えた回数"]))
        return pd.DataFrame(out)
    tabs.append(_穴抜き(足す(q), 足す(q[~_穴(q)])))
    return _cat(*tabs)


def G7(q, f=F):
    """終わった回の元手が、一番多い時から 10% 以上減っている間は半分。"""
    q = _main(_clean(q)); w = lambda S, r: 0.5 if (S["peak"] - S["eq"]) / S["peak"] >= 0.10 - 1e-12 else 1.0
    return _cat(表("主", q, f), 表("G7", q, f, w))


def G8(q, line, f=F, e2なしの絵を見た=False):
    """印: 主より前に入る形。e2 が来なかった場面の絵を見るまで出さない。
    q = e2 の並び、line = 線の所で入った並び(列は同じ)。線の所 3 分の 1・e2 で 3 分の 2(それぞれの幅で賭ける)。
    line には、後で e2 が来なかった場面も入れる事(入れないと先を見て選んだ事になる)。"""
    if not e2なしの絵を見た: raise SystemExit("G8 は出さない: " + G8_印)
    q, line = _main(_clean(q)), _clean(line)
    both = _clean(_cat(q.assign(分=2 / 3), line.assign(分=1 / 3)))
    return _cat(表("主", q, f), 表("G8 分けて入る", both, f, lambda S, r: r["分"]))


def _recent(weights):
    def w(S, r):
        if len(S["closed"]) < 5: return 1.0
        return weights[sum(v > 0 for v in S["closed"][-5:])]
    return w


def G9(q, f=F):
    """入る時までに終わった直近 5 回の勝ち数で分ける(5 回そろうまで 1)。勝ちが多い時に大きく・小さくの両方を出す。"""
    q = _main(_clean(q)); hot = {0: .5, 1: .5, 2: 1.0, 3: 1.5, 4: 1.5, 5: 1.5}; cold = {0: 1.5, 1: 1.5, 2: 1.0, 3: .5, 4: .5, 5: .5}
    return _cat(表("主", q, f), 表("G9 勝ちが多い時に大きく", q, f, _recent(hot)), 表("G9 勝ちが少ない時に大きく", q, f, _recent(cold)))


# ---- 土台から並びを作る ----
def _row(sc, r):
    return dict(id=sc.id, **{"in": pd.Timestamp(sc.入る時刻), "out": pd.Timestamp(r["出た時刻"]) if r["出た時刻"] is not None else pd.NaT,
                             "R": np.nan if r["R"] is None else r["R"], "幅": r["幅"], "入る値段": sc.入る値段, "向き": sc.s, "重ね": sc.組 == "重ね", "穴": bool(r["穴"])})


def 並び(足, scenes, make=lambda sc: None):
    return pd.DataFrame([_row(sc, IX.走らせる(足, sc, make(sc))) for sc in scenes])


def 前の含み(足, scenes, make=lambda sc: None):
    """重ねの場面ごとに、その時に持っている同じ向きの主の回の損得(R)。無ければ空。-> scenes と同じ順の列。"""
    main = [(sc, IX.走らせる(足, sc, make(sc))) for sc in scenes if sc.組 != "重ね"]; out = []
    for sc in scenes:
        v = np.nan
        if sc.組 == "重ね":
            for m, r in main:
                if m.s == sc.s and m.入る時刻 <= sc.入る時刻 and not r["できない"]:
                    x = IX.含み(足, m, r, sc.入る時刻)
                    if x is not None: v = x
        out.append(v)
    return out


def G6の並び(足, scenes):
    """元の回: 損切り幅 1 つ分の得で損切りを入った値段へ。その分に、同じ量をもう 1 つ(利確は同じ、損切り = 元の入った値段)。"""
    rows = []
    for sc in scenes:
        fired = []

        def start(c, fired=fired):
            def up(c): fired.append(c.k); c.損切りを(c.入る値段, 良くなる方だけ=True)
            c.触れたら(c.入る値段 + c.s * abs(c.入る値段 - c.損切り), up)
        r = IX.走らせる(足, sc, IX.形(始め=start)); base = IX.走らせる(足, sc)
        row = _row(sc, r) | {"親": np.nan, "主R": np.nan if base["R"] is None else base["R"], "主out": pd.Timestamp(base["出た時刻"]) if base["出た時刻"] is not None else pd.NaT, "主穴": bool(base["穴"])}
        parent = len(rows); rows.append(row)
        if not fired or r["R"] is None: continue
        k = fired[0]; s = sc.s; lv = sc.入る値段 + s * abs(sc.入る値段 - sc.損切り); p = 足.p
        ao, bo = p["AskOpen"][k], p["BidOpen"][k]; px = max(lv + (ao - bo), ao) if s > 0 else min(lv - (ao - bo), bo)
        if sc.利確 is not None and not s * (sc.利確 - px) > IX.EPS: continue
        add = IX.場面(s, 足.t[k], px, sc.入る値段, sc.利確, 途中入り=True, id=sc.id + "+")
        a = IX.走らせる(足, add)
        if a["R"] is not None: rows.append(_row(add, a) | {"親": parent, "主R": np.nan, "主out": pd.NaT, "主穴": False})
    return pd.DataFrame(rows)


# ---- 確かめ(作り物だけ)----
def _q(R, start="2023-03-01 10:00", step="1h", hold="30min", **more):
    t = pd.date_range(start, periods=len(R), freq=step)
    return pd.DataFrame({"in": t, "out": t + pd.Timedelta(hold), "R": [float(v) for v in R], "幅": 1.0, "入る値段": 150.0} | more)


def _向き(q, g6):
    """賭け方が向きによらない事。(1) 向きの列を逆にしても同じ表。(2) 値段を 1 つの軸で逆にした作り物の世界で作った並びが同じで、表も同じ。"""
    bad = []

    def all_(q, g6):
        return [G1(q), G2(q), G3(q), G4(q), G5(q), G6(g6), G7(q), G8(q, q, e2なしの絵を見た=True), G9(q)]

    def same(name, a, b):
        for i, (x, y) in enumerate(zip(a, b), 1):
            try: pd.testing.assert_frame_equal(x, y, check_dtype=False, atol=1e-6, rtol=1e-9)
            except AssertionError as e: bad.append((name, f"G{i}", str(e)[:200]))
    base = all_(q, g6)
    same("向きの列を逆", base, all_(q.assign(向き=-q["向き"]), g6))
    B = IX._mirror_base(5, 差あり=True, n=30000); rng = np.random.default_rng(2); S = []
    for i, k in enumerate(np.sort(rng.integers(100, 20000, 200))):
        s = int(rng.choice([1, -1])); E = float(B.p["AskOpen" if s > 0 else "BidOpen"][k])
        S.append(IX.場面(s, B.t[k], E, round(E - s * .1, 3), round(E + s * .3, 3), id=f"S{i}", 組="重ね" if i % 3 == 2 else "主"))
    A = 110.0; B2 = IX.足(IX.mirror_df(B.df, A), 図="Ask")
    S2 = [IX.場面(-x.s, x.入る時刻, round(2 * A - x.入る値段, 6), round(2 * A - x.損切り, 6), round(2 * A - x.利確, 6), id=x.id, 組=x.組) for x in S]
    out = []
    for W, sc in ((B, S), (B2, S2)):
        a = 並び(W, sc); a["前の含み"] = 前の含み(W, sc); a["丸の数"] = np.arange(len(a)) % 10
        g = G6の並び(W, sc)
        shift = pd.Timestamp("2023-01-20") - a["in"].min().normalize()
        for x, cols in ((a, ("in", "out")), (g, ("in", "out", "主out"))):
            for c in cols: x[c] = x[c] + shift
        out.append((a, g))
    (a, g), (a2, g2) = out
    # 入る値段は 25 倍の上限にだけ使う。鏡の世界では値段が変わるので、元の値段に戻して比べる
    g2["入る値段"] = 2 * A - g2["入る値段"]; a2["入る値段"] = 2 * A - a2["入る値段"]
    for name, x, y in (("並び", a, a2), ("G6の並び", g, g2)):
        try: pd.testing.assert_frame_equal(x.drop(columns="向き"), y.drop(columns="向き"), check_dtype=False, atol=1e-6, rtol=1e-9)
        except AssertionError as e: bad.append((name, "鏡で違う", str(e)[:300]))
    same("鏡の世界", all_(a, g), all_(a2, g2))
    print(f"向きによらないか: 鏡の場面 {len(S)}、前の含みあり {int(a['前の含み'].notna().sum())}、G6 の足し {int(g['親'].notna().sum())}、違い {len(bad)}")
    return bad


def test():
    bad = []

    def eq(name, got, want):
        if not np.allclose(got, want): bad.append((name, got, want))
    full = lambda t, g: float(t[(t.組 == g) & (t.期間 == "全期間")]["元手の倍"].iat[0])
    # step_go_money の run と同じか(でたらめの並び 400 回 × 20)
    import step_go_money as M
    rng = np.random.default_rng(1)
    for i in range(20):
        t = pd.Timestamp("2022-03-01") + pd.to_timedelta(np.sort(rng.integers(0, 600 * 1440, 400)), unit="min")
        q = pd.DataFrame({"in": t, "out": t + pd.to_timedelta(rng.integers(0, 3000, 400), unit="min"), "R": rng.choice([-1.0, 2.5], 400), "幅": rng.uniform(.01, .3, 400), "入る値段": 140.0})
        q["損切り"] = q["入る値段"] - q["幅"]
        a = M.run(q, 0.01); b = 回す(q, 0.01)
        eq(f"go_money {i}", (b["元手の倍"], b["一番大きい減り"]), a[:2])
    # G1: 丸の数 1,2,3。区切り (1.667, 2.333) → 0.5・1・1.5
    t = G1(_q([2, -1, 2], start="2022-03-01 10:00", 丸の数=[1, 2, 3]))
    eq("G1", full(t, "G1"), 1.01 * .99 * 1.03)
    eq("G2", full(G2(_q([2, -1])), "G2 2%"), 1.04 * .98)
    # G3: 同じ日に 3 連敗 → 4 回目は入らない。次の日は入る
    q = _cat(_q([-1, -1, -1, 2]), _q([2], start="2023-03-02 10:00"))
    eq("G3", full(G3(q), "G3 3連敗だけ"), .99 ** 3 * 1.02); eq("G3 -2%", full(G3(q), "G3 1日-2%だけ"), .99 ** 3 * 1.02)     # .99^2 = -1.99% はまだ入る
    # G4: 10 分おきに 30 分持つ 3 回(2 つ目・3 つ目は重ね)。1 つまで → 1 回だけ。2 つ・3 つまで → 2% の上限で 2 回
    t = G4(_q([2, 2, 2], step="10min", 重ね=[False, True, True]))
    eq("G4-1", full(t, "G4 1つまで"), 1.02); eq("G4-2", full(t, "G4 2つまで"), 1.04); eq("G4-3", full(t, "G4 3つまで"), 1.04); eq("G4-3%", full(t, "G4 3つまで(合計3%)"), 1.06)
    # 穴をまたぐ回は数える。横に除いた数
    t = 表("主", _q([2, -1], 穴=[False, True])); x = t[t.期間 == "全期間"].iloc[0]
    eq("穴", (x["回数"], x["元手の倍"], x["穴抜き_回数"], x["穴抜き_元手の倍"]), (2, 1.02 * .99, 1, 1.02))
    t = G5(_q([2, 2, -1], step="10min", 重ね=[False, True, True], 前の含み=[np.nan, .5, -.5]))
    eq("G5 得", full(t, "G5 得の時だけ重ねる"), 1.04); eq("G5 損", full(t, "G5 損の時だけ重ねる"), 1.01)
    # G6 のお金: 親 +2R(幅 1)、足し −1R(幅 1.2、同じ量)→ 1 + 0.02 − 0.012
    eq("G6 量", 回す(_q([2, -1], step="5min", 親=[np.nan, 0], 幅=[1.0, 1.2]))["元手の倍"], 1 + .02 - .012)
    # G7: 11 連敗で .99^11 = 0.895(10% 越え)→ 次は半分
    eq("G7", full(G7(_q([-1] * 11 + [2])), "G7"), .99 ** 11 * 1.01)
    try:
        G8(_q([2], id=["a"]), _q([-1], id=["a"])); bad.append(("G8 の印", "止まらない"))
    except SystemExit:
        pass
    t = G8(_q([2], id=["a"]), _q([-1], start="2023-03-01 09:00", id=["a"]), e2なしの絵を見た=True)
    eq("G8", full(t, "G8 分けて入る"), (1 - .01 / 3) * (1 + .04 / 3))
    t = G9(_q([2] * 5 + [-1]))
    eq("G9 大", full(t, "G9 勝ちが多い時に大きく"), 1.02 ** 5 * .985); eq("G9 小", full(t, "G9 勝ちが少ない時に大きく"), 1.02 ** 5 * .995)
    # 土台から並びを作る所(作り物の足)。形を変えない並びは sim と同じ事を土台の確かめで見ている
    B = IX.作り物の足(5, n=30000, 穴=False); rng = np.random.default_rng(2); S = []
    for i, k in enumerate(np.sort(rng.integers(100, 20000, 80))):
        s = int(rng.choice([1, -1])); E = float(B.p["AskOpen" if s > 0 else "BidOpen"][k])
        S.append(IX.場面(s, B.t[k], E, E - s * .1, E + s * .3, id=f"S{i}", 組="重ね" if i % 3 == 2 else "主"))
    q = 並び(B, S); q["前の含み"] = 前の含み(B, S); q["丸の数"] = rng.integers(0, 10, len(q))
    g6 = G6の並び(B, S)
    shift = pd.Timestamp("2023-01-20") - q["in"].min().normalize()          # 作り物の時刻をずらして、前の年と後の年の両方に行が入るようにする
    for x, cols in ((q, ("in", "out")), (g6, ("in", "out", "主out"))):
        for c in cols: x[c] = x[c] + shift
    for name, t in (("G1", G1(q)), ("G2", G2(q)), ("G3", G3(q)), ("G4", G4(q)), ("G5", G5(q)), ("G6", G6(g6)), ("G7", G7(q)), ("G8", G8(q, q, e2なしの絵を見た=True)), ("G9", G9(q))):
        if not (len(t) and np.isfinite(t["元手の倍"]).all()): bad.append((name, "表が出ない"))
    bad += _向き(q, g6)
    # 前の回が「まだ」で抜けても、足しの親がずれない事
    gap = _cat(_q([np.nan], start="2023-03-01 08:00"), _q([2, -1], step="5min")); gap["親"] = [np.nan, np.nan, 1.0]; gap["幅"] = [1.0, 1.0, 1.2]
    eq("G6 抜けた行", full(G6(gap), "G6 足す"), 1 + .02 - .012)
    adds = g6[g6["親"].notna()]
    for r in adds.to_dict("records"):
        p = g6.iloc[int(r["親"])]
        if not (r["in"] >= p["in"] and p["id"] + "+" == r["id"]): bad.append(("G6 親", r["id"]))
    print("作り物の並び: 行", len(q), "前の含みあり", int(q["前の含み"].notna().sum()), "G6 の足し", len(adds))
    print("賭け方の確かめ 違い", len(bad)); [print(" ", b) for b in bad[:10]]
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    if sys.argv[1:] == ["test"]: test()
    else: print(__doc__)
