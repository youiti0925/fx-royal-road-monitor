"""実験。観測専用 / READY通知不可 / 売買未使用。前からある道具の鏡の試し(IDEA_PLAN 直し 1 の 3)と追記 29 の道具(step_rc_run_r29)の作り物の試し。
鏡 = 値段 p -> 2A−p、Bid と Ask・高値と安値・買いと売りを入れ替える。道具そのものは直さない。

使い方(リポジトリの根で。1 つ 1 分以内):
  python3 -B step_ix_mirror19.py syn royal|pm|pm8|tw|ej|r29     作り物だけ(R を出してよい。本物は読まない)
  python3 -B step_ix_mirror19.py real 秒                    本物の主 1,693 場面の 入る所・損切り・利確(rc2 の形)。勝ち負けは計算しない。終了コード 3 = 続きあり
  python3 -B step_ix_mirror19.py s5 秒                      s5 の元を作る側(step_ba_table.one・step_ba2_table.more)。同上
  python3 -B step_ix_mirror19.py j 秒                       勢いの印 j1〜j6(step_bj_table.signs)と step_ej_j5・j5c の j5。同上
  python3 -B step_ix_mirror19.py blind 秒                   step_ej_j5_blind の j5。同上
本物の表の値段は入る時刻までの足から作る物だけ(損切り・利確に着いたかは見ない)。鏡の写しはメモリの中だけ(ファイルに書かない)。
本物の側は売り買いの差を 0 にして(Ask = Bid)比べる(AI の仮: 主の道具は売りも Bid の足で形を見るので、差があると向き以外の違いが混じる)。
"""
import importlib.util
import pickle
import sys
import time
import types
from pathlib import Path

sys.dont_write_bytecode = True
import numpy as np
import pandas as pd

CODE = Path(__file__).resolve().parent
FOLDER = CODE.parent
ROOT = FOLDER.parents[1]
TAB = FOLDER / "tables"
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/ixf_mirror19")
A0 = 140.0                      # 軸は整数(1 円の節目が節目に写る)
TOL = 1e-6
START = time.time()
FLIP = {"買い": "売り", "売り": "買い"}


def _load(name, f):
    sp = importlib.util.spec_from_file_location(name, CODE / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


IX = _load("m19_base", "step_ix_base.py")


def mp(p, A=A0):
    return None if p is None else round(2 * A - float(p), 6)


def ms(v, A=A0):
    """値段の文字。空は空。"""
    return "" if v in ("", None) else str(mp(v, A))


def same(a, b):
    if isinstance(a, float) and isinstance(b, float) and np.isnan(a) and np.isnan(b): return True
    if isinstance(a, dict): return isinstance(b, dict) and a.keys() == b.keys() and all(same(a[k], b[k]) for k in a)
    if isinstance(a, (list, tuple)): return isinstance(b, (list, tuple)) and len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    if a is None or b is None: return a is None and b is None
    if isinstance(a, (float, np.floating)) or isinstance(b, (float, np.floating)): return bool(abs(float(a) - float(b)) <= 1e-5)
    return bool(a == b)


def zero_spread(df):
    d = df.copy()
    for k in ("Open", "High", "Low", "Close"): d["Ask" + k] = d["Bid" + k]
    return d


# ======================= 作り物 =======================
def royal_engine(m, chart="Bid"):
    R = _load(f"m19_royal_{chart}", "royal_engine_by_designer.py")
    g = m.set_index("t").resample("5min", label="right", closed="left").agg(
        {chart + "Open": "first", chart + "High": "max", chart + "Low": "min", chart + "Close": "last"}).dropna()
    g.columns = ["BidOpen", "BidHigh", "BidLow", "BidClose"]
    R.load = lambda: (m, g)
    return R.Engine()


def syn_royal():
    """royal_engine_by_designer の sim(xA・xB・xC・xD)と reenter(入り直し)。作り物 200 場面 × 2 通り。"""
    for 差あり in (False, True):
        base = IX.作り物の足(5, n=60000)
        df = base.df if 差あり else zero_spread(base.df)
        base = IX.足(df)
        A = 110.0
        md = IX.mirror_df(df, A)
        G = royal_engine(df); H = royal_engine(md, "Ask" if 差あり else "Bid")     # 差あり: 形の足は元の Bid の鏡(図を保つ)
        diff = {}; seen = {}
        for i, sc in enumerate(IX.鏡の場面(base, 200, seed=5)):
            k0 = base.index(sc.入る時刻); s, E, st, tp = sc.s, sc.入る値段, sc.損切り, sc.利確
            a0, a1 = sc.値["線0"], sc.値["線1"]; t0 = sc.入る時刻

            def line(j, t, a0=a0, a1=a1, t0=t0): return a0 + (a1 - a0) * ((t - t0) / np.timedelta64(1000, "m"))

            def mline(j, t, line=line): return 2 * A - line(j, t)
            for style in ("xA", "xB", "xC", "xD"):
                x = G.sim(s, k0, st, tp, style, line); y = H.sim(-s, k0, mp(st, A), mp(tp, A), style, mline)
                ok = x[0] == y[0] and x[1] == y[1] and (x[2] is None) == (y[2] is None) and (x[2] is None or abs(x[2] - mp(y[2], A)) < TOL) and x[3] == y[3]
                seen[style + ":" + x[0]] = seen.get(style + ":" + x[0], 0) + 1
                if not ok: diff.setdefault(style, []).append((i, s, x, y))
                if x[0] == "形" and y[0] == "形":
                    u = G.reenter(s, k0, x, st, tp); v = H.reenter(-s, k0, y, mp(st, A), mp(tp, A))
                    seen["入り直し:" + ("入る" if u else "入らない")] = seen.get("入り直し:" + ("入る" if u else "入らない"), 0) + 1
                    if not ((u is None and v is None) or (u is not None and v is not None and u[0] == v[0] and abs(u[1] - mp(v[1], A)) < TOL and abs(u[2] - mp(v[2], A)) < TOL)):
                        diff.setdefault("入り直し", []).append((i, s, u, v))
        print("royal", "差あり(図を保つ)" if 差あり else "差なし", "200 場面: 違い", {k: len(v) for k, v in diff.items()} or 0)
        for k, v in diff.items(): print("  ", k, "例", v[:2])
        print("   中身", dict(sorted(seen.items())))


def pm_trades(base, n=200, seed=7):
    R = np.random.RandomState(seed); rows = []
    for i, sc in enumerate(IX.鏡の場面(base, n, seed)):
        rows.append(dict(id=f"SYN{i:04d}", 向き="買い" if sc.s > 0 else "売り", 入る時刻_utc=str(sc.入る時刻)[:16],
                         入る値段=sc.入る値段, 損切り=sc.損切り, 利確=sc.利確))
    return pd.DataFrame(rows)


def pm_with_chart_best():
    """原因の突き止め用:step_pm_prob の入り直しの「一番先の値段」(仮8)の 1 行だけを、形の足(M.best)から読むようにした写しをメモリの中で作る。"""
    src = (CODE / "step_pm_prob.py").read_text()
    old = "best = float((s * (b.bh if s > 0 else b.bl)[i0:k]).max())"
    assert src.count(old) == 1
    m = types.ModuleType("m19_pm_patched"); m.__file__ = str(CODE / "step_pm_prob.py")
    exec(compile(src.replace(old, "best = float((s * M.best[s][i0:k]).max())"), "pm_patched", "exec"), m.__dict__)
    return m


def syn_pm(patched=False):
    """step_pm_prob の states・hold_value・fit・apply・ride・compare。作り物 200 場面。patched = 仮8 の 1 行を形の足にした写し(原因の突き止め用)。"""
    PM = pm_with_chart_best() if patched else _load("m19_pm", "step_pm_prob.py")
    for 差あり in (False, True):
        base = IX.作り物の足(11, n=60000, 穴=False)
        df = base.df if 差あり else zero_spread(base.df); base = IX.足(df); A = 110.0
        T = pm_trades(base); T2 = T.copy(); T2["向き"] = T.向き.map(FLIP)
        for c in ("入る値段", "損切り", "利確"): T2[c] = [mp(v, A) for v in T[c]]
        md = IX.mirror_df(df, A)
        M = PM.Market(df); N = PM.Market(md)
        if 差あり:                                   # 5 分足(形が見る足)は元の Bid の鏡にする(図を保つ)
            N.F = dict(M.F, o=2 * A - M.F["o"], h=2 * A - M.F["l"], l=2 * A - M.F["h"], c=2 * A - M.F["c"], atr=M.F["atr"])
            N.ma = 2 * A - M.ma
            b = M.b2
            N.b2 = {1: b[-1], -1: b[1]}

        M.best = {1: M.b.bh, -1: M.b.bl}
        N.best = {1: 2 * A - M.b.bl, -1: 2 * A - M.b.bh} if 差あり else {1: N.b.bh, -1: N.b.bl}

        def exits(M_, tr):
            out = []
            for r in tr.to_dict("records"):
                s, i0, e, st, tp, _ = PM._scene(M_, r); k, px, why = PM.E2.exit_xA(M_.b, s, i0, st, tp)
                out.append(dict(id=r["id"], 出た時刻="" if k is None else str(M_.b.t[k])[:16], 出た値段="" if px is None else px, 理由=why))
            return pd.DataFrame(out)
        diff = {}

        def eq_frames(name, a, b, price=(), flip_side=False):
            b = b.copy()
            for c in price: b[c] = [np.nan if pd.isna(v) or v == "" else 2 * A - float(v) for v in b[c]]
            if flip_side and "向き" in b: b["向き"] = b.向き.map(FLIP)
            if len(a) != len(b) or list(a.columns) != list(b.columns): diff[name] = ("行か列の数が違う", len(a), len(b)); return
            for c in a.columns:
                x, y = a[c].tolist(), b[c].tolist()
                bad = [i for i, (u, v) in enumerate(zip(x, y)) if not same(u, None if c in price and v != v and u != u and False else v) and not (u != u and v != v)
                       and not (c in price and u == "" and v != v)]
                if bad: diff[f"{name}.{c}"] = (len(bad), [(x[i], y[i]) for i in bad[:2]])
        s1, s2 = PM.states(T, M), PM.states(T2, N)
        eq_frames("states", s1, s2, ("入る値段", "損切り", "利確", "now", "次の始値"), True)
        x1, x2 = exits(M, T), exits(N, T2)
        eq_frames("xA の出口", x1, x2, ("出た値段",))
        h1, h2 = PM.hold_value(s1, x1), PM.hold_value(s2, x2)
        eq_frames("hold_value", h1, h2)
        span = (pd.Timestamp("1990-01-01"), pd.Timestamp("2030-01-01"))
        c1, c2 = PM.fit(s1, h1, span, boot=200), PM.fit(s2, h2, span, boot=200)
        eq_frames("fit", c1, c2)
        rng = np.random.RandomState(3); legs_n = {}
        for table in PM.TABLES:
            cells = c1[c1.表 == table].copy(); cells["降りる"] = rng.rand(len(cells)) < .35          # 降りる道も通すため、降りるマスをでたらめに決める
            for re_ in (None, "once"):
                l1, l2 = PM.apply(T, M, cells, re_), PM.apply(T2, N, cells, re_)
                name = f"apply {table} {'入り直し' if re_ else '無し'}"; eq_frames(name, l1, l2, ("入った値段", "出た値段", "損切り", "利確"), True)
                legs_n[name] = (len(l1), int((l1.理由 == "降りる").sum()), int((l1.何回目 == 2).sum()))
        r1, r2 = PM.ride(T, M), PM.ride(T2, N); eq_frames("ride(xR)", r1, r2, ("入った値段", "出た値段", "損切り", "利確"), True)
        legs_n["ride"] = (len(r1), int((r1.何回目 > 1).sum()))
        a = PM.main_legs(T, x1); b = PM.main_legs(T2, x2)
        q1, q2 = PM.compare(a, r1), PM.compare(b, r2)
        if not same(q1, q2): diff["compare"] = (q1, q2)
        print("pm", "差あり(図を保つ)" if 差あり else "差なし", "200 場面: 違い", diff or 0)
        print("   中身 状態の行", len(s1), "hold", len(h1), "回の行(行・降りる・入り直し)", legs_n)


def syn_tw():
    """step_tw_both の place・outcome。Bid と Ask を入れ替える鏡は差があってもそのまま成り立つ。作り物 200 計画 × 2 種。"""
    TW = _load("m19_tw", "step_tw_both.py")
    total, diff, cover = 0, [], {}
    A = 140.0
    for seed in (1, 2):
        m1 = TW.synth(seed); P = TW.synth_plans(m1, seed)
        A = float(round(m1.BidClose.mean()))
        P2 = P.copy()
        for k in ("線", "損切り", "利確"):
            P2[f"up_計画_{k}"] = [ms(v, A) for v in P[f"down_計画_{k}"]]; P2[f"down_計画_{k}"] = [ms(v, A) for v in P[f"up_計画_{k}"]]
        P2["up_計画_2倍以上"], P2["down_計画_2倍以上"] = P["down_計画_2倍以上"], P["up_計画_2倍以上"]
        md = IX.mirror_df(m1, A)
        bad1, bad2 = TW.plan_problems(P), TW.plan_problems(P2)
        if len(bad1) != len(bad2): diff.append(("plan_problems", len(bad1), len(bad2)))
        a = TW.outcome(TW.place(P, m1), m1); b = TW.outcome(TW.place(P2, md), md)
        swap = {"up": "down", "down": "up"}
        for x, y in zip(a.to_dict("records"), b.to_dict("records")):
            total += 1
            for pre in ("", "片_"):
                y[pre + "当たった側"] = swap.get(y[pre + "当たった側"], y[pre + "当たった側"])
                for k in ("入った値段", "損切り", "利確", "出た値段"):
                    if y[pre + k] != "": y[pre + k] = 2 * A - float(y[pre + k])
            price = {p + k for p in ("", "片_") for k in ("入った値段", "損切り", "利確", "出た値段")}
            bad = {k: (x[k], y[k]) for k in x if not (same(float(x[k]), float(y[k])) if k in price and x[k] != "" and y[k] != "" else x[k] == y[k])}
            if bad: diff.append((seed, x["id"], bad))
            key = (x["当たった側"], x["理由"]); cover[key] = cover.get(key, 0) + 1
    print("tw 計画", total, "違い", len(diff), diff[:3]); print("   中身", cover)


def syn_ej():
    """step_ej2_check.prepare(向きから pips と R を作る所)・table、step_ej_before.main_lines・table。作り物。"""
    EJ2 = _load("m19_ej2", "step_ej2_check.py"); EJ = _load("m19_ej", "step_ej_before.py")
    A = 140.0; diff = []; n = 0
    for seed in (1, 2):
        m = EJ2.make_bars(seed)
        m = dict(m, ao=m["bo"], ah=m["bh"], al=m["bl"], ac=m["bc"])
        T, E = EJ2.make_scenes(m, seed, n=200)
        T = T.drop(columns=["pips", "R"]); T2 = T.copy(); T2["向き"] = T.向き.map(FLIP)
        for c in ("入る値段", "出た値段", "損切り", "利確"): T2[c] = [np.nan if pd.isna(v) else mp(v, A) for v in T[c]]
        j = EJ2.fake_j5(E)
        x, y = EJ2.prepare(T, E, j), EJ2.prepare(T2, E, j); n += len(x)
        for c in ("R", "pips"):
            if not np.allclose(x[c], y[c], equal_nan=True, atol=1e-6): diff.append(("ej2.prepare", seed, c))
        a, b = EJ2.table(T, E, j), EJ2.table(T2, E, j)
        if not np.allclose(a.select_dtypes("number"), b.select_dtypes("number"), equal_nan=True, atol=1e-6): diff.append(("ej2.table", seed))
        # main_lines は結果の値段を ±5e-4 で照らすだけ
        ids = T.id
        scenes = pd.DataFrame(dict(id=ids, 形="e2", 組_合わせ="主"))
        e2 = pd.DataFrame(dict(id=ids, e2_status="入る", e2_t=T.入る時刻, e2_px=[str(v) for v in T.入る値段]))
        for c in EJ.COLS: e2[c] = E.set_index("id").loc[ids, c].values
        res = T.assign(組="主", 出た値段=["" if pd.isna(v) else str(v) for v in T.出た値段])
        res2 = res.assign(向き=res.向き.map(FLIP), 入る値段=[mp(v, A) for v in res.入る値段], 損切り=[mp(v, A) for v in res.損切り],
                          出た値段=["" if v == "" else str(mp(v, A)) for v in res.出た値段])
        q1 = EJ.main_lines(res, scenes, e2, j)
        q2 = EJ.main_lines(res2, scenes, e2.assign(e2_px=[ms(v, A) for v in e2.e2_px]), j)
        if not (np.allclose(q1[0][["pips", "R"]], q2[0][["pips", "R"]], equal_nan=True, atol=1e-6) and q1[1].equals(q2[1])): diff.append(("ej.main_lines", seed))
        x1, x2 = EJ.table(q1[0], q1[1]), EJ.table(q2[0], q2[1])
        if not np.allclose(x1.select_dtypes("number"), x2.select_dtypes("number"), equal_nan=True, atol=1e-6): diff.append(("ej.table", seed))
    print("ej 取引", n, "違い", len(diff), diff)


def syn_r29():
    """step_rc_run_r29:e0・e1 は差も回も出さず、主より前に入った回の数だけ。ほかの形は前の版と同じ。作り物。"""
    NEW = _load("m19_rc_new", "step_rc_run_r29.py"); OLD = _load("m19_rc_old", "step_rc_run.py")
    R = _load("m19_rcf", "step_rc_forms.py")
    ng = 0

    def check(label, ok):
        nonlocal ng
        ng += not ok; print("  合" if ok else "  違", label)
    M = pd.DataFrame([dict(id=f"SYN{k}", 向き="買い" if k % 2 else "売り", 入る時刻_utc="2022-03-01T10:00", 形="e2") for k in range(6)])
    rows = []
    # e0: SYN0 前・SYN1 同じ・SYN2 前(2 倍に足りない)・SYN3 後・SYN4 作れない(時刻あり、前)・SYN5 入らない(時刻なし)
    e0 = [("09:50", "○", ""), ("10:00", "○", ""), ("09:00", "×", ""), ("10:05", "○", ""), ("09:30", "", "損切りが置けない"), ("", "", "e0 では入らない")]
    for k, (t, two, why) in enumerate(e0):
        rows.append(dict(id=f"SYN{k}", 形="e0", 入る時刻_utc=t and "2022-03-01T" + t, **{"2倍以上": two}, 作れない理由=why))
        rows.append(dict(id=f"SYN{k}", 形="e1", 入る時刻_utc="2022-03-01T10:00", **{"2倍以上": "○"}, 作れない理由=""))
    c = NEW.early_counts(M, pd.DataFrame(rows)).set_index("形")
    check("e0 の数:入る所がある 5・主より前 3・そのうち 2 倍以上 1・主と同じ 1・後 1", tuple(c.loc["e0", ["入る所がある回", "主より前", "主より前で2倍以上", "主と同じ時刻", "主より後"]]) == (5, 3, 1, 1, 1))
    check("e1 の数:主より前 0", c.loc["e1", "主より前"] == 0 and c.loc["e1", "主と同じ時刻"] == 6)
    check("値動きで比べる形に e0・e1 が無い", not set(NEW.COMPARE_FORMS) & set(NEW.HELD) and set(NEW.COMPARE_FORMS) | set(NEW.HELD) == set(OLD.PRICE_FORMS))
    F = []
    for k in range(80):
        when = (pd.Timestamp("2022-03-01 10:00") if k < 40 else pd.Timestamp("2023-03-01 10:00")) + pd.Timedelta(days=(k % 40) * 4)
        for f, r in (("xA", -1.0 + 2 * (k % 2)), ("s6h", -.5 + 2 * (k % 2)), ("t7", -1.0 + 2 * (k % 2))):
            F.append(dict(id=f"SYN{k}", 形=f, 入り直し="無し", 何回目=1, 入った時刻=str(when), 入った値段=100.0, 損切り=99.9, R=r))
    F = pd.DataFrame(F); early = NEW.early_counts(M, pd.DataFrame(rows))
    marks = pd.DataFrame(dict(id=F.id.unique()))
    text, C = NEW.report(R, F, marks, None, fake=True, boot=500, early=early)
    otext, oC = OLD.report(R, F, marks, None, fake=True, boot=500)
    check("ほかの形の差と幅は前の版と同じ", C.reset_index(drop=True).equals(oC.reset_index(drop=True)))
    check("前の版は e0・e1 を「比べる場面が無い」と書き、新しい版は書かない", "[e0 無し]" in otext and "[e0 無し]" not in text and "[e1 無し]" not in text)
    check("新しい版は「先の足が混じる。判定しない」と主より前の回の数を書く", "先の足が混じる。判定しない" in text and "主より前" in text)
    for f in NEW.HELD:
        bad = pd.concat([F, F[F.形 == "t7"].assign(形=f)], ignore_index=True)
        try: NEW.report(R, bad, marks, None, fake=True, boot=500, early=early); check(f"{f} の回を渡すと止まる", False)
        except SystemExit: check(f"{f} の回を渡すと止まる", True)
    seen = []

    class _R:
        @staticmethod
        def forms(rows, G, B, E2, lines, trades=None, only=None):
            seen.append(None if only is None else rows.tag.iloc[0])
            if only is None: return pd.DataFrame([dict(id="SYN0", 形="xA")])
            return pd.DataFrame([dict(id="SYN0", 形="xA")])
    X = NEW.all_forms(_R, None, {f: pd.DataFrame(dict(tag=[f])) for f in OLD.PRICE_FORMS}, None, None, None, None, None)
    check("all_forms は e0・e1 の値段の行をたどらない", set(X.形) == {"xA", *NEW.COMPARE_FORMS} and not set(seen) & set(NEW.HELD))
    print("r29 違い", ng)


# ======================= 本物(値段だけ。勝ち負けは無い) =======================
class Real:
    def __init__(self, need_ef=True):
        self.R2 = _load("m19_rc2", "step_rc2_forms.py"); R2 = self.R2
        self.EI, self.F, self.J, self.A, self.NS = R2.EI, R2.F, R2.J, R2.A, R2.NS
        m1, c, d = self.A.load(); assert str(m1.t.max()) < "2024-02-01"
        self.c = c
        self.m1 = zero_spread(m1); self.d = d
        md = IX.mirror_df(self.m1, A0); md["t"] = self.m1.t.values; self.m1m = md
        arr = {tf: (np.round(2 * A0 - o, 6), np.round(2 * A0 - l, 6), np.round(2 * A0 - h, 6), np.round(2 * A0 - cl, 6)) for tf, (o, h, l, cl) in d.arr.items()}
        self.dm = type(d)(arr, d.end, d.X["atr"]); self.dm.off = dict(d.off)
        self.m = self.EI.arrays(self.m1); self.mm = self.EI.arrays(self.m1m)
        self.mj = self.J.arrays(self.m1); self.mjm = self.J.arrays(self.m1m)
        self.S = self.F.scenes(); self.E = self.F.entries()
        M = R2.main_rows(); self.M = M.to_dict("records")

    def mirror_scene(self, i):
        x, G, B3, B2 = self.S[i]
        key = (x.time_utc, x.side, x.rep_line_id); g = G[key].copy(); g["side"] = g["side"].map(FLIP)
        for c in ("line_px", "a_px", "b_px", "close"): g[c] = [ms(v) for v in g[c]]
        x2 = x._replace(side=FLIP[x.side])
        G2 = {(x.time_utc, x2.side, x.rep_line_id): g}
        b3 = dict(B3[i]); b3["s6_px"], b3["t7_px"] = ms(b3["s6_px"]), ms(b3["t7_px"])
        b2 = dict(B2[i]); b2["s5_px"] = ms(b2["s5_px"])
        return x2, G2, {i: b3}, {i: b2}

    def mirror_row(self, r):
        r2 = dict(r, 向き=FLIP[r["向き"]])
        for c in ("入る値段", "損切り", "利確"): r2[c] = str(mp(r[c]))
        return r2


def _resume(name, sec, ids, one):
    WORK.mkdir(parents=True, exist_ok=True); p = WORK / f"{name}.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}; t0 = time.time()
    for i in ids:
        if i in done: continue
        if time.time() - t0 > sec or time.time() - START > 50: break
        done[i] = one(i)
        if len(done) % 25 == 0: p.write_bytes(pickle.dumps(done))
    p.write_bytes(pickle.dumps(done)); print(name, "済み", len(done), "/", len(ids), f"{time.time() - t0:.0f}秒")
    return done


def _summary(done, ids):
    cnt, ex = {}, {}
    for i in ids:
        for k, v in done[i]["diff"].items():
            cnt[k] = cnt.get(k, 0) + 1; ex.setdefault(k, []).append((i, v))
    print("違いのある行", sum(bool(done[i]["diff"]) for i in ids), "/", len(ids), "項目ごと", cnt or 0)
    for k, v in ex.items(): print("  ", k, "例", v[:3])
    seen = {}
    for i in ids:
        for k, v in done[i].get("seen", {}).items(): seen[k] = seen.get(k, 0) + v
    print("中身(比べた数)", seen)


def real(sec):
    """rc2 の pieces と make(s5・s6b・t7・t9・円の節目・e0・e1)と、入る足を探す関数(e1_find・e2_find)と場面の線の値段。"""
    X = Real(); R2, J, NS, d, dm = X.R2, X.J, X.NS, X.d, X.dm
    E2 = _load("m19_e2", "step_bj_e2.py")
    Em = {e: {i: (t, ms(px)) for i, (t, px) in v.items()} for e, v in X.E.items()}
    old = R2.forms_table().set_index(["id", "形"])
    rows = {r["id"]: r for r in X.M}; ids = list(rows)

    def one(i):
        r = rows[i]; r2 = X.mirror_row(r); diff, seen = {}, {}
        sg = 1 if r["向き"] == "買い" else -1

        def note(k, n=1): seen[k] = seen.get(k, 0) + n
        if r["形"] == "e2":
            x2, G2, B3m, B2m = X.mirror_scene(i)
            a = R2.pieces(d, X.m, i, X.S, X.E, r)
            b = R2.pieces(dm, X.mm, i, {i: (x2, G2, B3m, B2m)}, Em, r2)
        else:
            T, E = NS(r["入る時刻_utc"]), float(r["入る値段"])
            a = dict(e2=dict(T=str(T)[:16], E=E, tp=R2.targets(d, T, sg, E)))
            b = dict(e2=dict(T=str(T)[:16], E=mp(E), tp=R2.targets(dm, T, -sg, mp(E))))
        for e in ("e2", "e0", "e1"):
            u, v = a.get(e), b.get(e)
            if u is None and v is None: continue
            if (u is None) != (v is None): diff[f"{e}.有無"] = (u, v); continue
            note(e)
            if u["T"] != v["T"] or not same(u["E"], mp(v["E"])): diff[f"{e}.入る所"] = (u["T"], v["T"])
            for k in ("s6", "s6b"):
                if k in u and not same(u[k], mp(v[k])): diff[f"{e}.{k}"] = (u[k], mp(v[k]))
            for k, t in u["tp"].items():
                w = v["tp"][k]; w = None if w is None else (mp(w[0]), w[1])
                if not same(t, w): diff[f"{e}.利確{k}"] = (t, w)
        if "s5" in a:
            u, v = a["s5"], b["s5"]; v = (mp(v[0]), mp(v[1]), v[2], v[3]); note("s5")
            if not same(u, v): diff["s5_stop"] = (u, v)
        ma, mb = R2.make(r, a), R2.make(r2, b)
        for u, v in zip(ma, mb):
            v = dict(v, 向き=FLIP[v["向き"]])
            for k in ("入る値段", "損切り", "利確", "s5の直し前の損切り"):
                if v[k] not in ("", None): v[k] = mp(v[k])
            note("make の行")
            if not same(u, v): diff[f"make.{u['形']}"] = {k: (u[k], v[k]) for k in u if not same(u[k], v[k])}
            # 前の表(step_rc2_forms.csv.gz)と、差を 0 にした元の側が同じか
            o = old.loc[(i, u["形"])]
            bad = {k: (o[k], u[k]) for k in ("入る値段", "損切り", "利確") if not ((o[k] == "" and u[k] is None) or (o[k] != "" and u[k] is not None and abs(float(o[k]) - float(u[k])) < 5e-4))}
            if o["作れない理由"] != u["作れない理由"] or o["2倍以上"] != u["2倍以上"] or bad: diff[f"前の表と違う.{u['形']}"] = (bad, o["作れない理由"], u["作れない理由"])
        if r["形"] == "e2":                                   # 場面の線の値段と、入る足を探す関数
            x, G, B3, _ = X.S[i]; s = J.scene(d, x, G, B3[i]); s2 = J.scene(dm, x2, G2, B3m[i])
            n = d.n_at("M5", NS(r["入る時刻_utc"]))
            u = [s["fn"](j) for j in (s["jt"], n - 1)]; v = [mp(s2["fn"](j)) for j in (s["jt"], n - 1)]; note("線の値段")
            if not same(u, v): diff["線の値段"] = (u, v)
            for e in ("e0", "e1", "e2"):
                res = []
                for ss, dd, mj in ((s, d, X.mj), (s2, dm, X.mjm)):
                    k0 = int(np.searchsorted(mj["t"], ss["T"], "left"))
                    if e == "e0": res.append((k0, float(mj["ao" if ss["sg"] > 0 else "bo"][k0])))
                    elif e == "e1": res.append(J.e1_find(dd, mj, ss, k0))
                    else: res.append(E2.e2_find(dd, mj, ss, k0))
                u, v = res
                if e == "e0": v = (v[0], mp(v[1]))
                note(f"{e} を探す")
                if not same(list(u), list(v)): diff[f"{e}_find"] = (u, v)
        return dict(diff=diff, seen=seen)
    done = _resume("real", sec, ids, one)
    if len(done) < len(ids): raise SystemExit(3)
    _summary(done, ids)


def s5(sec):
    """s5 の値段を作る側:step_ba_table.one -> step_ba2_table.more の損切りの列(s2・s3・s4・s5)。
    one の中の c.swinglevels(利確 t1〜t4 用)は鏡にしていないので、利確の列は比べない。"""
    X = Real(); A3 = X.EI.A3; B2_, A_ = A3.B, A3.B.A
    ids = [r["id"] for r in X.M if r["形"] == "e2"]
    tab = {n: X.J.rows_of(n) for n in X.J.A.NAMES}
    xs = {x.id: (x, G, B2) for X_, G, _b, B2, _c in tab.values() for x in X_.itertuples(index=False)}

    def one(i):
        x, G, B2t = xs[i]; x2, G2, _b3, _b2 = X.mirror_scene(i); diff = {}
        res = []
        for xx, gg, dd, m1 in ((x, G, X.d, X.m1), (x2, G2, X.dm, X.m1m)):
            b = A_.one(m1, X.c, dd, xx, gg); res.append((b, B2_.more(m1, X.c, dd, xx, gg, b)))
        (a, a2), (b, b2) = res
        for k in ("line_now", "s1_px", "s2_px", "s3_px", "s4_px"):
            if not same("" if a[k] == "" else float(a[k]), "" if b[k] == "" else mp(b[k])): diff[k] = (a[k], b[k])
        for k in ("s1_ok", "s2_ok", "s3_ok", "s4_ok", "K53_s2", "K53_s3"):
            if a[k] != b[k]: diff[k] = (a[k], b[k])
        if not same("" if a2["s5_px"] == "" else float(a2["s5_px"]), "" if b2["s5_px"] == "" else mp(b2["s5_px"])): diff["s5_px"] = (a2["s5_px"], b2["s5_px"])
        for k in ("s5_ok", "s5_src", "K53_s5"):
            if a2[k] != b2[k]: diff[k] = (a2[k], b2[k])
        t = B2t[i]
        if str(a2["s5_ok"]) != t["s5_ok"] or a2["s5_src"] != t["s5_src"] or (t["s5_px"] != "" and abs(float(a2["s5_px"]) - float(t["s5_px"])) > 5e-4):
            diff["前の表(step_ba2)の s5 と違う"] = (t["s5_px"], a2["s5_px"], t["s5_src"], a2["s5_src"])
        return dict(diff=diff, seen={"s5": 1})
    done = _resume("s5", sec, ids, one)
    if len(done) < len(ids): raise SystemExit(3)
    _summary(done, ids)


def jsigns(sec):
    """勢いの印。step_bj_table.signs(j1〜j6)、step_ej_j5c.judge、step_ej_j5.py の j5 を比べ直す行(その行の文をそのまま動かす)。"""
    X = Real(); J, NS, d, dm = X.J, X.NS, X.d, X.dm
    C5 = _load("m19_j5c", "step_ej_j5c.py")
    WORK.mkdir(parents=True, exist_ok=True); qp = WORK / "j5c_inputs.pkl"
    if not qp.exists():                                   # 入力の行を作るのは時間がかかるので、1 回だけ(控えはスクラッチ)
        qp.write_bytes(pickle.dumps(C5.inputs()[0])); print("j5c の入力の行を控えた。もう 1 回動かす"); raise SystemExit(3)
    Q = {q["id"]: q for q in pickle.loads(qp.read_bytes())}
    src = (CODE / "step_ej_j5.py").read_text().split("\n")
    a = next(i for i, l in enumerate(src) if l.strip().startswith('if got["j5"] in ("○", "×"):'))
    z = next(i for i, l in enumerate(src) if l.strip().startswith("done[x.id] = dict("))
    block = "\n".join(l[8:] for l in src[a:z]); code = compile(block, "step_ej_j5.py", "exec")
    I = lambda v: np.rint(np.asarray(v) * 1000).astype(np.int64)
    e2t = pd.read_csv(TAB / "step_bj_e2.csv.gz", comment="#", dtype=str, keep_default_na=False).drop_duplicates("id").set_index("id")
    rows = {r["id"]: r for r in X.M if r["形"] == "e2"}; ids = list(rows)
    A3 = X.EI.A3

    def one(i):
        x, G, B3, _ = X.S[i]; x2, G2, B3m, _ = X.mirror_scene(i); diff = {}
        s, s2 = J.scene(d, x, G, B3[i]), J.scene(dm, x2, G2, B3m[i])
        ba2 = A3._tables("step_ba2", "halfyear" if i[0] == "R" else "2y_extra")
        brk = ba2[i]["break_t"] if np.datetime64(s["r"].time_utc, "ns") <= np.datetime64(s["r"].after_touch_t, "ns") else ""
        res, res5 = [], []
        for ss, dd, mj in ((s, d, X.mj), (s2, dm, X.mjm)):
            ke = int(np.searchsorted(mj["t"], np.datetime64(e2t.at[i, "e2_t"], "ns"), "left"))
            got = J.signs(dd, mj, ss, ke, brk); res.append(got)
            env = dict(got=got, new="", back="", rise="", s=ss, sg=ss["sg"], m=mj, ke=ke, np=np, I=I, brk=brk, d=dd, end5=dd.end["M5"], x=x,
                       r=types.SimpleNamespace(e2_j5=""))
            exec(code, env); res5.append((env.get("new", ""), env["back"], env["rise"]))
        u, v = res
        bad = {k: (u[k], v[k]) for k in u if not same(u[k], v[k])}
        if bad: diff["signs"] = bad
        if res5[0] != res5[1]: diff["ej_j5 の比べ直し"] = tuple(res5)
        q = Q[i]
        c1, c2 = C5.judge(d, X.mj, q), C5.judge(dm, X.mjm, dict(q, sg=-q["sg"]))
        if c1 != c2: diff["ej_j5c.judge"] = (c1, c2)
        return dict(diff=diff, seen={"signs": 1, "j5c": 1})
    done = _resume("j", sec, ids, one)
    if len(done) < len(ids): raise SystemExit(3)
    _summary(done, ids)


def blind(sec):
    """step_ej_j5_blind.Bars.j5(別の書き方の j5)。"""
    BL = _load("m19_blind", "step_ej_j5_blind.py")
    D = BL.load_m1(); m = BL.load_rows(); m = m[~m.id.isin(BL.SKIP)]
    main = pd.read_csv(TAB / "step_dw7_main.csv.gz", comment="#", dtype=str, keep_default_na=False)
    main = set(main.id[(main.形 == "e2") & (main.組_合わせ == "主")]); m = m[m.id.isin(main)]
    D2 = D.copy(); D2["BidHigh"] = np.round(2 * A0 - D.BidLow, 6); D2["BidLow"] = np.round(2 * A0 - D.BidHigh, 6); D2["BidClose"] = np.round(2 * A0 - D.BidClose, 6)
    B1, B2_ = BL.Bars(D), BL.Bars(D2)
    rows = {r.id: r for r in m.itertuples(index=False)}; ids = list(rows)

    def one(i):
        r = rows[i]; r2 = r._replace(side=FLIP[r.side]); diff = {}
        for key in (("touch", "all5"), ("touch", "close"), ("bot", "close"), ("brk", "close")):
            out = []
            for bars, rr in ((B1, r), (B2_, r2)):
                try: out.append(bars.j5(rr, *key))
                except (AssertionError, ValueError, IndexError) as e: out.append(type(e).__name__)
            if out[0] != out[1]: diff["_".join(key)] = tuple(out)
        return dict(diff=diff, seen={"j5_blind": 4})
    done = _resume("blind", sec, ids, one)
    if len(done) < len(ids): raise SystemExit(3)
    _summary(done, ids)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["syn"] and len(a) == 2: dict(royal=syn_royal, pm=syn_pm, pm8=lambda: syn_pm(True), tw=syn_tw, ej=syn_ej, r29=syn_r29)[a[1]]()
    elif a[:1] in (["real"], ["s5"], ["j"], ["blind"]) and len(a) == 2: dict(real=real, s5=s5, j=jsigns, blind=blind)[a[0]](float(a[1]))
    else: sys.exit(__doc__)
