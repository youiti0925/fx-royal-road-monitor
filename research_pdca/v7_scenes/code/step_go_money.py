"""実験。観測専用 / READY通知不可 / 売買未使用。手順 GO(2): 数えた後の結果から、目標(1 年で元手 2 倍・勝率 70%・月 1,100 pips・年 500 万円)までの距離。
  python3 -B step_go_money.py --試し                       手で答えを出した 5 回の例
  python3 -B step_go_money.py --作り物                     主の場面の時刻と幅 + 作り物の結果(1 回の平均が 0 と +0.1)
  python3 -B step_go_money.py --許し 王道を1回数えた後      本物(ROYAL1_RESULT.json が無ければ止まる)
決め:主の回だけ。入る時に、その時の元手(終わった回まで)× f を賭ける。結果 R = 取れた pips ÷ 損切り幅。出た時に元手へ足す(同じ分は、入るのが先)。「まだ」の回は入れない。
  年は 2022-02-11〜2023-01-31 と 2023-02-01〜2024-01-31。年ごとに元手 1 から。減り = 終わった回で見た元手の、一番高い所からの下がり。
  週を選び直す幅と 2 倍に届いた割合は、週ごとの Σln(1+f·R) を 52 週ぶん選び直して作る(重ねて持つ分の順番は見ない)。過去の選び直しで、先の保証ではない。"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
import numpy as np
import pandas as pd
import step_go_need as N
import step_rh_fake as RH

FOLDER, TAB = N.FOLDER, N.TAB
FRACTIONS, BOOT, SEED = (0.01, 0.02), 10000, 20270103          # 1%(主)と 2% だけ
GOAL_PIPS, GOAL_WIN, GOAL_YEN = 1100, 0.70, 5_000_000
SCRATCH = Path("/tmp/claude-0/s/297670254253/scratchpad/go")


def run(q, f):
    """q = 列 in(入る時刻)・out(出た時刻)・R。-> 元手の倍、一番大きい減り、同時に持った最大の数、同時に乗っていた賭けの最大(元手の割合)、持っている時に入った回数"""
    ev = sorted([(t, 0, i) for i, t in enumerate(q["in"])] + [(t, 1, i) for i, t in enumerate(q["out"])])
    eq = peak = 1.0; dd = risk = 0.0; stake = {}; most = over = 0
    for _, kind, i in ev:
        if kind == 0:
            over += bool(stake); stake[i] = f * eq; most = max(most, len(stake)); risk = max(risk, sum(stake.values()) / eq)
        else:
            eq += stake.pop(i) * q["R"].iat[i]; peak = max(peak, eq); dd = max(dd, (peak - eq) / peak)
    return eq, dd, most, risk, over


def losses(q):
    """出た順で、負けが続いた最大の回数"""
    best = now = 0
    for r in q.sort_values(["out", "in"])["R"]:
        now = now + 1 if r < 0 else 0; best = max(best, now)
    return best


def boot(q, f, rng):
    """-> (52 週を選び直した 1 年の倍率の 5%・50%・95%, 2 倍に届いた割合)"""
    weeks = pd.date_range(N.START - pd.Timedelta(days=N.START.weekday()), N.END, freq="W-MON", inclusive="left")
    g = np.log1p(np.maximum(f * q["R"], -0.999999)).groupby((q["in"] - pd.to_timedelta(q["in"].dt.weekday, unit="D")).dt.normalize()).sum()
    w = g.reindex(weeks, fill_value=0.0).to_numpy()
    s = np.exp(w[rng.integers(0, len(w), (BOOT, 52))].sum(1))
    return np.quantile(s, [0.05, 0.5, 0.95]), float((s >= 2).mean())


def report(q):
    """q = 終わった主の回(in・out・R・pips)。-> (賭け方ごとの表, 月ごとの表, まとめ)"""
    rng = np.random.default_rng(SEED)
    parts = [("2022-02〜2023-01", q[q["in"] < "2023-02-01"]), ("2023-02〜2024-01", q[q["in"] >= "2023-02-01"]), ("全期間(約2年)", q)]
    rows = []
    for f in FRACTIONS:
        (lo, mid, hi), reach = boot(q, f, rng)
        for name, p in parts:
            p = p.reset_index(drop=True); eq, dd, most, risk, over = run(p, f)
            row = {"1回に賭ける割合": f, "期間": name, "回数": len(p), "元手の倍": round(eq, 3), "2倍までの差": round(2 - eq, 3), "一番大きい減り": round(dd, 3), "負けが続いた最大": losses(p),
                   "勝率": round(float((p.pips > 0).mean()), 4) if len(p) else np.nan, "70%までの差": round(GOAL_WIN - float((p.pips > 0).mean()), 4) if len(p) else np.nan,
                   "同時に持った最大": most, "同時に乗った賭けの最大(元手の割合)": round(risk, 3), "持っている時に入った回数": over}
            if name.startswith("全"): row |= {"週を選び直した1年の倍_下5%": round(float(lo), 3), "同_まん中": round(float(mid), 3), "同_上95%": round(float(hi), 3), "2倍に届いた割合(過去の選び直し。先の保証ではない)": round(reach, 4)}
            else: row["年500万円に要る元手_円"] = int(round(GOAL_YEN / (eq - 1))) if eq > 1 else "増えていないので届かない"
            rows.append(row)
    months = pd.period_range(N.START, N.END - pd.Timedelta(days=1), freq="M")
    mo = q.groupby(q["in"].dt.to_period("M")).agg(回数=("pips", "size"), pips=("pips", "sum"), 勝ち=("pips", lambda v: int((v > 0).sum()))).reindex(months, fill_value=0)
    mo["目安1100との差"] = (GOAL_PIPS - mo.pips).round(1); mo["pips"] = mo.pips.round(1); mo.index.name = "月"
    w = (q["in"] - pd.to_timedelta(q["in"].dt.weekday, unit="D")).dt.normalize()
    ws = q.groupby(w).agg(n=("R", "size"), R=("R", "sum"), win=("pips", lambda v: int((v > 0).sum())), pips=("pips", "sum"))
    ix = rng.integers(0, len(ws), (BOOT, len(ws))); a = ws.to_numpy(float)[ix].sum(1)
    ci = lambda v: [round(float(x), 4) for x in np.quantile(v, [0.05, 0.95])]
    summary = {"回数": len(q), "1回の平均(損切り幅の倍)": round(float(q.R.mean()), 4), "同_週を選び直した幅90%": ci(a[:, 1] / a[:, 0]),
               "勝率": round(float((q.pips > 0).mean()), 4), "勝率_幅90%": ci(a[:, 2] / a[:, 0]),
               "月の平均pips(端の月も1か月)": round(float(mo.pips.mean()), 1), "1100pips以上の月": f"{int((mo.pips >= GOAL_PIPS).sum())}/{len(mo)}",
               "注": "2022-02 は 11 日から。過去の値の選び直しは先の保証ではない"}
    t = pd.DataFrame(rows); t.insert(0, "組", RH.MAIN_NAME); mo.insert(0, "組", RH.MAIN_NAME)
    return t, mo, {"組": RH.MAIN_NAME} | summary


def from_trades(T):
    T = T[T["組"] == "主"]; done = T[T["出た値段"] != ""]
    s = np.where(done["向き"] == "買い", 1, -1); E, x, st = (done[c].astype(float).to_numpy() for c in ("入る値段", "出た値段", "損切り"))
    pips = 100 * s * (x - E); q = pd.DataFrame({"in": pd.to_datetime(done["入る時刻"]), "out": pd.to_datetime(done["出た時刻"]), "R": pips / (100 * np.abs(E - st)), "pips": pips})
    return q.reset_index(drop=True), len(T) - len(done)


def test():
    """手の例:f = 1%。損切り幅 10pips。
    ①10:00→10:30 +2 ②10:10→10:40 −1(①と重なる。賭けは元手1の1%) ③11:00→11:10 −1 ④12:00→12:10 −1 ⑤13:00→13:10 +3
    元手:1.02 → 1.01 → 0.9999 → 0.989901 → 1.01959803。減り (1.02−0.989901)/1.02。続いた負け 3。勝率 2/5。pips +20。"""
    t = lambda a: pd.to_datetime(["2023-03-01 " + v for v in a])
    q = pd.DataFrame({"in": t(["10:00", "10:10", "11:00", "12:00", "13:00"]), "out": t(["10:30", "10:40", "11:10", "12:10", "13:10"]), "R": [2.0, -1, -1, -1, 3], "pips": [20.0, -10, -10, -10, 30]})
    eq, dd, most, risk, over = run(q, 0.01); _, mo, sm = report(q)
    got = (round(eq, 8), round(dd, 6), most, round(risk, 4), over, losses(q), sm["勝率"], float(mo.pips.sum()), sm["1回の平均(損切り幅の倍)"])
    want = (1.01959803, round((1.02 - 0.989901) / 1.02, 6), 2, 0.02, 1, 3, 0.4, 20.0, 0.4)
    print("手の例", "合" if got == want else f"違 {got} {want}")
    # 必要な勝率の手の例:利確÷損切り=2、1 年 100 回、1% → p = (ln2/100 − ln0.99) / (ln1.02 − ln0.99)
    p = N.need_p(np.full(100, 2.0), 100, 0.01); mu, wr = N.need_mu(np.full(100, 2.0), 100, 0.01)
    print("必要な勝率の手の例", "合" if abs(p - 0.5688) < 5e-4 and abs(wr - p) < 1e-9 and abs(mu - (3 * p - 1)) < 1e-9 else f"違 {p} {mu} {wr}")


def fake():
    t, w, g, _ = N.scenes(); m = g / w; t = t.reset_index(drop=True); SCRATCH.mkdir(parents=True, exist_ok=True)
    for mu in (0.0, 0.1):
        rng = np.random.default_rng(int(mu * 10) + 5)
        win = rng.random(len(m)) < (1 + mu) / (1 + m); R = np.where(win, m, -1.0)
        q = pd.DataFrame({"in": t, "out": t + pd.to_timedelta(np.ceil(rng.exponential(60, len(m))), unit="min"), "R": R, "pips": R * w}).sort_values("in").reset_index(drop=True)
        o, mo, sm = report(q); o.to_csv(SCRATCH / f"money_fake_{mu}.csv", index=False); mo.to_csv(SCRATCH / f"money_fake_{mu}_month.csv")
        print(f"--- 作り物 平均 {mu:+}", sm); print(o[["1回に賭ける割合", "期間", "元手の倍", "一番大きい減り", "負けが続いた最大", "勝率", "同時に持った最大", "同時に乗った賭けの最大(元手の割合)", "2倍に届いた割合(過去の選び直し。先の保証ではない)"]].to_string(index=False))


def main():
    d, argv = RH.place(sys.argv[1:])
    if d:
        T = RH.read(d, "ROYAL1_TRADES.csv.gz"); q, open_n = from_trades(T); o, mo, sm = report(q)
        o.to_csv(RH.out(d, "step_go_money.csv"), index=False); mo.to_csv(RH.out(d, "step_go_money_month.csv"))
        print(sm | {"まだ終わらない回(入れていない)": open_n}); print(o[["組", "1回に賭ける割合", "期間", "回数", "元手の倍", "勝率"]].to_string(index=False)); return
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
