"""実験。観測専用 / READY通知不可 / 売買未使用。手順 GO(2): 数えた後の結果から、目標(1 年で元手 2 倍・勝率 70%・月 1,100 pips・年 500 万円)までの距離。
  python3 -B step_go_money.py --試し                       手で答えを出した 5 回の例
  python3 -B step_go_money.py --作り物                     主の場面の時刻と幅 + 作り物の結果(1 回の平均が 0 と +0.1)
  python3 -B step_go_money.py --許し 王道を1回数えた後      本物(ROYAL1_RESULT.json が無ければ止まる)
決め:主の回だけ。入る時に、その時の元手(終わった回まで)× 賭ける割合を賭ける。結果 R = 取れた pips ÷ 損切り幅。出た時に元手へ足す(同じ分は、入るのが先)。「まだ」の回は入れない。
  賭ける割合(追記25) = min(f, 25 × 損切り幅(円) ÷ 入る値段)。持つ量は1回ごとに元手の25倍まで(同時に持つ分は合わせて見ない)。抑えない数は _上限なし の列に並べ、抑えた回も数える。週の選び直しは抑えた割合で。
  同じ分に終わった回は、まとめて足してから一番高い所と減りを見る(step_ed_report と同じ)。
  「2倍までの差」は年ごとの行だけ。全期間の行は「1年あたりの倍」= 元手の倍 ** (365 / 期間の日数) と「1年で2倍までの差」。
  年は 2022-02-11〜2023-01-31 と 2023-02-01〜2024-01-31。年ごとに元手 1 から。減り = 終わった回で見た元手の、一番高い所からの下がり。
  幅(90%)は週を選び直した物と 4 週のまとまりを選び直した物の広い方(追記 27 の足し)。30 回・20 週に足りなければ「足りない」。2 倍に届いた割合は週と 4 週を並べる。週ごとの Σln(1+f·R) を 52 週ぶん選び直して作る(重ねて持つ分の順番は見ない)。過去の選び直しで、先の保証ではない。"""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
import numpy as np
import pandas as pd
import step_go_need as N
import step_rh_fake as RH

FOLDER, TAB = N.FOLDER, N.TAB
FRACTIONS, BOOT, SEED = (0.01, 0.02), 10000, 20270103          # 1%(主)と 2% だけ
LEVERAGE = 25                                                 # 追記25
GOAL_PIPS, GOAL_WIN, GOAL_YEN = 1100, 0.70, 5_000_000
SCRATCH = Path("/tmp/claude-0/s/297670254253/scratchpad/go")
_sp_bn = importlib.util.spec_from_file_location("go_bn", Path(__file__).resolve().parent / "step_bn_common.py"); BN = importlib.util.module_from_spec(_sp_bn); _sp_bn.loader.exec_module(BN)
_sp = importlib.util.spec_from_file_location("go_boot2", Path(__file__).resolve().parent / "step_boot2.py")
B2 = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(B2)          # 4 週の分け方・20 週 30 回の線


def enough(times):
    """30 回と 20 週がそろい、4 週のまとまりが 2 つ以上に割れる時だけ、幅を出す。"""
    return len(times) >= B2.MIN_N and B2.weeks(times) >= B2.MIN_WEEKS and len(np.unique(four(times))) >= 2


def four(times):
    return B2.FT.blocks(pd.DataFrame({"t_in": pd.to_datetime(np.asarray(times))}))


def wider(a, b):
    return min(a[0], b[0]), max(a[1], b[1])


def cap_ratio(q):
    """持つ量が元手の25倍になる時の、1回に賭ける割合(1回ごと)。列 入る値段・損切り が要る。"""
    miss = [c for c in ("入る値段", "損切り") if c not in q.columns]
    if miss: raise ValueError(f"数えない: 25倍の上限を出す列が無い {miss}")
    r = (LEVERAGE * (q["入る値段"] - q["損切り"]).abs() / q["入る値段"]).to_numpy(float)
    if not (r > 0).all(): raise ValueError("数えない: 入る値段・損切りに欠けか、損切り幅 0 がある")
    return r


def shares(q, f, cap=True):
    return np.minimum(f, cap_ratio(q)) if cap else np.full(len(q), f)


def run(q, f, cap=True):
    """q = 列 in(入る時刻)・out(出た時刻)・R(cap の時は 入る値段・損切り も)。-> 元手の倍、一番大きい減り、同時に持った最大の数、同時に乗っていた賭けの最大(元手の割合)、持っている時に入った回数"""
    ev = sorted([(t, 0, i) for i, t in enumerate(q["in"])] + [(t, 1, i) for i, t in enumerate(q["out"])])
    eq = peak = 1.0; dd = risk = 0.0; stake = {}; most = over = 0; share = shares(q, f, cap)
    for k, (t, kind, i) in enumerate(ev):
        if kind == 0:
            over += bool(stake); stake[i] = share[i] * eq; most = max(most, len(stake)); risk = max(risk, sum(stake.values()) / eq)
        else:
            eq += stake.pop(i) * q["R"].iat[i]
            if k + 1 == len(ev) or ev[k + 1][:2] != (t, 1): peak = max(peak, eq); dd = max(dd, (peak - eq) / peak)     # 同じ分の出を全部足してから
    return eq, dd, most, risk, over


def losses(q):
    """出た順で、負けが続いた最大の回数"""
    best = now = 0
    for r in q.sort_values(["out", "in"])["R"]:
        now = now + 1 if r < 0 else 0; best = max(best, now)
    return best


def boot(q, f, rng):
    """-> (52 週を選び直した 1 年の倍率の 5%・50%・95%, 2 倍に届いた割合(週), 同(4 週のまとまり))。
    幅(5%・95%)は週と 4 週のまとまりの広い方。まん中は週。足りない・割れない時は全部 None。"""
    if not enough(q["in"].values): return (None, None, None), None, None
    weeks = pd.date_range(N.START - pd.Timedelta(days=N.START.weekday()), N.END, freq="W-MON", inclusive="left")
    g = np.log1p(np.maximum(shares(q, f) * q["R"], -0.999999)).groupby((q["in"] - pd.to_timedelta(q["in"].dt.weekday, unit="D")).dt.normalize()).sum()
    w = g.reindex(weeks, fill_value=0.0).to_numpy()
    s = np.exp(w[rng.integers(0, len(w), (BOOT, 52))].sum(1))
    code = four(weeks.values); blocks = [w[code == k] for k in range(code.max() + 1)]      # 最後のまとまりは 4 週より短い事がある
    picks = np.random.default_rng(SEED + 1).integers(0, len(blocks), (BOOT, 20))           # 52 週になるまでつなぐ
    s4 = np.exp(np.array([np.concatenate([blocks[k] for k in row])[:52].sum() for row in picks]))
    lo, hi = wider(np.quantile(s, [0.05, 0.95]), np.quantile(s4, [0.05, 0.95]))
    return (lo, float(np.quantile(s, 0.5)), hi), float((s >= 2).mean()), float((s4 >= 2).mean())


def be(q):  # K65
    """勝率の横の損益分岐(K65)。式は step_bn_common.breakeven。"""
    return {k: None if v is None else round(v, 4) for k, v in BN.breakeven(q).items()}


def report(q):
    """q = 終わった主の回(in・out・R・pips・入る値段・損切り)。-> (賭け方ごとの表, 月ごとの表, まとめ)"""
    rng = np.random.default_rng(SEED)
    parts = [("2022-02〜2023-01", q[q["in"] < "2023-02-01"]), ("2023-02〜2024-01", q[q["in"] >= "2023-02-01"]), ("全期間(約2年)", q)]
    rows = []
    for f in FRACTIONS:
        (lo, mid, hi), reach, reach4 = boot(q, f, rng)
        r3 = lambda v, d=3: "足りない" if v is None else round(float(v), d)
        for name, p in parts:
            p = p.reset_index(drop=True); eq, dd, most, risk, over = run(p, f)
            row = {"1回に賭ける割合": f, "期間": name, "回数": len(p), "元手の倍": round(eq, 3), "一番大きい減り": round(dd, 3), "負けが続いた最大": losses(p),
                   "勝率": round(float((p.pips > 0).mean()), 4) if len(p) else np.nan, **be(p), "70%までの差": round(GOAL_WIN - float((p.pips > 0).mean()), 4) if len(p) else np.nan,
                   "同時に持った最大": most, "同時に乗った賭けの最大(元手の割合)": round(risk, 3), "持っている時に入った回数": over}
            free = run(p, f, cap=False)
            row |= {"元手の倍_上限なし": round(free[0], 3), "一番大きい減り_上限なし": round(free[1], 3), "25倍で抑えた回数": int((cap_ratio(p) < f - 1e-12).sum())}
            if name.startswith("全"):
                per = max(eq, 0.0) ** (365 / (N.END - N.START).days); row |= {"1年あたりの倍": round(per, 3), "1年で2倍までの差": round(2 - per, 3)}
            else: row["2倍までの差"] = round(2 - eq, 3)
            if name.startswith("全"): row |= {"週を選び直した1年の倍_下5%": r3(lo), "同_まん中": r3(mid), "同_上95%": r3(hi), "2倍に届いた割合(過去の選び直し。先の保証ではない)": r3(reach, 4), "同_4週のまとまりで": r3(reach4, 4)}
            else: row["年500万円に要る元手_円"] = int(round(GOAL_YEN / (eq - 1))) if eq > 1 else "増えていないので届かない"
            rows.append(row)
    months = pd.period_range(N.START, N.END - pd.Timedelta(days=1), freq="M")
    mo = q.groupby(q["in"].dt.to_period("M")).agg(回数=("pips", "size"), pips=("pips", "sum"), 勝ち=("pips", lambda v: int((v > 0).sum()))).reindex(months, fill_value=0)
    mo["目安1100との差"] = (GOAL_PIPS - mo.pips).round(1); mo["pips"] = mo.pips.round(1); mo.index.name = "月"
    w = (q["in"] - pd.to_timedelta(q["in"].dt.weekday, unit="D")).dt.normalize()
    ws = q.groupby(w).agg(n=("R", "size"), R=("R", "sum"), win=("pips", lambda v: int((v > 0).sum())), pips=("pips", "sum"))
    if enough(q["in"].values):
        def ratio(a, r):                                                       # a = まとまりごとの [回数, R, 勝ち, pips]
            x = a[r.integers(0, len(a), (BOOT, len(a)))].sum(1); return x[:, 1] / x[:, 0], x[:, 2] / x[:, 0]
        a = ws.to_numpy(float); code = four(ws.index.values); a4 = np.array([a[code == k].sum(0) for k in np.unique(code)])
        got = [ratio(a, rng), ratio(a4, np.random.default_rng(SEED + 2))]
        ci = lambda j: [round(float(x), 4) for x in wider(*(np.quantile(g[j], [0.05, 0.95]) for g in got))]
        ci_r, ci_w = ci(0), ci(1)
    else:
        ci_r = ci_w = "足りない"
    summary = {"回数": len(q), "1回の平均(損切り幅の倍)": round(float(q.R.mean()), 4), "同_週と4週の広い方の幅90%": ci_r,
               "勝率": round(float((q.pips > 0).mean()), 4), **be(q), "勝率_幅90%": ci_w, "70%の注": BN.K66_NOTE,  # K66
               "月の平均pips(端の月も1か月)": round(float(mo.pips.mean()), 1), "1100pips以上の月": f"{int((mo.pips >= GOAL_PIPS).sum())}/{len(mo)}",
               "注": "2022-02 は 11 日から。過去の値の選び直しは先の保証ではない"}
    t = pd.DataFrame(rows); t.insert(0, "組", RH.MAIN_NAME); mo.insert(0, "組", RH.MAIN_NAME)
    return t, mo, {"組": RH.MAIN_NAME} | summary


def from_trades(T):
    if T.id.duplicated().any(): sys.exit("止まる: 同じ回が 2 行ある")
    T = T[T["組"] == "主"]; done = T[T["出た値段"] != ""]
    s = np.where(done["向き"] == "買い", 1, -1); E, x, st = (done[c].astype(float).to_numpy() for c in ("入る値段", "出た値段", "損切り"))
    pips = 100 * s * (x - E); q = pd.DataFrame({"in": pd.to_datetime(done["入る時刻"]), "out": pd.to_datetime(done["出た時刻"]), "R": pips / (100 * np.abs(E - st)), "pips": pips, "入る値段": E, "損切り": st})
    if "利確" in done.columns: q["利確"] = done["利確"].astype(float).to_numpy()
    return q.reset_index(drop=True), len(T) - len(done)


def test():
    """手の例:f = 1%。損切り幅 10pips。
    ①10:00→10:30 +2 ②10:10→10:40 −1(①と重なる。賭けは元手1の1%) ③11:00→11:10 −1 ④12:00→12:10 −1 ⑤13:00→13:10 +3
    元手:1.02 → 1.01 → 0.9999 → 0.989901 → 1.01959803。減り (1.02−0.989901)/1.02。続いた負け 3。勝率 2/5。pips +20。
    この 5 回は入る値段 150・損切り 149(25倍に届かない)ので、抑えても抑えなくても同じ。
    抑える例:入る値段 150・損切り 149.98(2pips)、1% → 25×0.02÷150 = 1/300。+3 の後に −1:元手 1.01 → 1.01×(1−1/300)。上限なし 1.03 → 1.0197。
    同じ分の例:+2 と −1 が同じ分に出る → まとめて 1.01、減り 0(別々に足すと減りが出る)。"""
    t = lambda a: pd.to_datetime(["2023-03-01 " + v for v in a])
    q = pd.DataFrame({"in": t(["10:00", "10:10", "11:00", "12:00", "13:00"]), "out": t(["10:30", "10:40", "11:10", "12:10", "13:10"]), "R": [2.0, -1, -1, -1, 3], "pips": [20.0, -10, -10, -10, 30], "入る値段": 150.0, "損切り": 149.0})
    eq, dd, most, risk, over = run(q, 0.01); _, mo, sm = report(q)
    got = (round(eq, 8), round(dd, 6), most, round(risk, 4), over, losses(q), sm["勝率"], float(mo.pips.sum()), sm["1回の平均(損切り幅の倍)"])
    want = (1.01959803, round((1.02 - 0.989901) / 1.02, 6), 2, 0.02, 1, 3, 0.4, 20.0, 0.4)
    print("手の例", "合" if got == want else f"違 {got} {want}")
    eq2, dd2, most2, risk2, over2 = run(q, 0.01, cap=False)
    print("上限なしでも同じ", "合" if (round(eq2, 8), round(dd2, 6), most2, round(risk2, 4), over2) == want[:5] else f"違 {eq2} {dd2}")
    c = pd.DataFrame({"in": t(["10:00", "11:00"]), "out": t(["10:30", "11:30"]), "R": [3.0, -1.0], "pips": [6.0, -2.0], "入る値段": 150.0, "損切り": 149.98})
    got = [round(v, 8) for v in (*run(c, 0.01)[:2], *run(c, 0.01, cap=False)[:2])] + [int((cap_ratio(c) < 0.01).sum())]
    want = [round(v, 8) for v in (1.01 * (1 - 1 / 300), 1 / 300, 1.03 * 0.99, 0.01)] + [2]
    print("25倍で抑える例", "合" if got == want else f"違 {got} {want}")
    s = pd.DataFrame({"in": t(["10:00", "10:05"]), "out": t(["10:30", "10:30"]), "R": [2.0, -1.0], "pips": [20.0, -10.0], "入る値段": 150.0, "損切り": 149.0})
    got = [tuple(round(v, 8) for v in run(x, 0.01)[:2]) for x in (s, s.iloc[::-1].reset_index(drop=True))]
    print("同じ分の出の例", "合" if got == [(1.01, 0.0)] * 2 else f"違 {got}")
    # 幅の手の例:5 回では足りない。40 回(1 週に 1 回、4 週のまとまり 10 個)で前の 20 回が +2、後の 20 回が 0。
    # 4 週で選び直すと +2 のまとまりが 10 個中 2〜8 個 → 平均 0.4〜1.6(週だけの約 0.74〜1.26 より広い)
    w = pd.date_range("2023-02-06 10:00", periods=40, freq="7D"); b = pd.DataFrame({"in": w, "out": w + pd.Timedelta("1h"), "R": [2.0] * 20 + [0.0] * 20, "入る値段": 150.0, "損切り": 149.0})
    b["pips"] = 10 * b.R
    o40, _, s40 = report(b)
    got = (sm["同_週と4週の広い方の幅90%"], s40["同_週と4週の広い方の幅90%"])
    print("幅の手の例", "合" if got == ("足りない", [0.4, 1.6]) and o40["同_上95%"].notna().any() else f"違 {got}")
    # 必要な勝率の手の例:利確÷損切り=2、1 年 100 回、1% → p = (ln2/100 − ln0.99) / (ln1.02 − ln0.99)
    p = N.need_p(np.full(100, 2.0), 100, 0.01); mu, wr = N.need_mu(np.full(100, 2.0), 100, 0.01)
    print("必要な勝率の手の例", "合" if abs(p - 0.5688) < 5e-4 and abs(wr - p) < 1e-9 and abs(mu - (3 * p - 1)) < 1e-9 else f"違 {p} {mu} {wr}")


def fake():
    t, w, g, _ = N.scenes(); m = g / w; t = t.reset_index(drop=True); SCRATCH.mkdir(parents=True, exist_ok=True)
    x = pd.read_csv(TAB / "step_dw7_main.csv.gz", comment="#", dtype=str); E = x.loc[x["組_合わせ"] == "主", "入る値段"].astype(float).to_numpy()     # 場面の入る値段(結果ではない)。scenes() と同じ順
    for mu in (0.0, 0.1):
        rng = np.random.default_rng(int(mu * 10) + 5)
        win = rng.random(len(m)) < (1 + mu) / (1 + m); R = np.where(win, m, -1.0)
        q = pd.DataFrame({"in": t, "out": t + pd.to_timedelta(np.ceil(rng.exponential(60, len(m))), unit="min"), "R": R, "pips": R * w, "入る値段": E, "損切り": E - w / 100}).sort_values("in").reset_index(drop=True)
        o, mo, sm = report(q); o.to_csv(SCRATCH / f"money_fake_{mu}.csv", index=False); mo.to_csv(SCRATCH / f"money_fake_{mu}_month.csv")
        print(f"--- 作り物 平均 {mu:+}", sm); print(o[["1回に賭ける割合", "期間", "元手の倍", "一番大きい減り", "負けが続いた最大", "勝率", "損益分岐の勝率", "同時に持った最大", "同時に乗った賭けの最大(元手の割合)", "2倍に届いた割合(過去の選び直し。先の保証ではない)"]].to_string(index=False))


def main():
    d, argv = RH.place(sys.argv[1:])
    if d:
        T = RH.read(d, "ROYAL1_TRADES.csv.gz"); q, open_n = from_trades(T); o, mo, sm = report(q)
        o.to_csv(RH.out(d, "step_go_money.csv"), index=False); mo.to_csv(RH.out(d, "step_go_money_month.csv"))
        print(sm | {"まだ終わらない回(入れていない)": open_n}); print(o[["組", "1回に賭ける割合", "期間", "回数", "元手の倍", "勝率", "損益分岐の勝率", "先に決めた幅の損益分岐"]].to_string(index=False)); return
    if "--試し" in sys.argv: return test()
    if "--作り物" in sys.argv: return fake()
    import step_rv_tables as R
    R.mode(sys.argv[1:])
    out = TAB / "step_go_money_real.csv"
    if out.exists(): sys.exit(f"止まる: もうある {out}")
    q, open_n = from_trades(R.read(TAB / "ROYAL1_TRADES.csv.gz")); o, mo, sm = report(q)
    o.to_csv(out, index=False, encoding="utf-8"); mo.to_csv(TAB / "step_go_money_real_month.csv", encoding="utf-8")
    print(sm | {"まだ終わらない回(入れていない)": open_n}); print(o.to_string(index=False)); print(mo.to_string())


if __name__ == "__main__":
    main()
