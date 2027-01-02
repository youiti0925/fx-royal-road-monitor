"""実験。観測専用 / 売買未使用。比べる形の確率と幅(PREREG_ROYAL1.md の追記 27 = 追記 25 と同じ決まり)。手順 PM・19 の形・手順 EJ が使う。
「日を選び直した物」と「4 週のまとまりを選び直した物」の 2 つ。確率は大きい方、幅(90%)は広い方。10,000 回・種 20270102・両側。
4 週の分け方と週の数え方は、主の判定(step_ft_judge.py)の blocks・weeks をそのまま使う。式は step_ed_report.item_compare と同じ
(4 週の種も item_compare と同じ 種 + 2。同じ入力なら同じ数になる)。"""
import importlib.util
import sys
from functools import lru_cache
from pathlib import Path

sys.dont_write_bytecode = True
import numpy as np
import pandas as pd

_sp = importlib.util.spec_from_file_location("boot2_ft", Path(__file__).resolve().parent / "step_ft_judge.py")
FT = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(FT)
REPS, SEED = 10000, 20270102
MIN_WEEKS, MIN_N = FT.MIN_WEEKS, FT.MIN_YEAR          # 20 週・30 回


def _frame(times):
    return pd.DataFrame({"t_in": pd.to_datetime(np.asarray(times))})


def weeks(times):
    """回がある週の数。"""
    return len(np.unique(FT.weeks(_frame(times)))) if len(times) else 0


@lru_cache(maxsize=64)
def _draws(D, reps, seed):
    W = np.random.RandomState(seed).multinomial(D, np.full(D, 1 / D), size=reps).astype(float); W.setflags(write=False); return W


def two(R, a, b, times, reps=REPS, seed=SEED):
    """R の平均。b があれば (a の平均 − b の平均)、無ければ a の平均。times = 全部の回の入った時刻(選び直すまとまりは全部の回から作る)。
    -> dict(p_日, p_4週, p, 幅下, 幅上)。a か b が空なら全部 None。回数が足りるかは呼ぶ側が見る。"""
    out = dict(p_日=None, p_4週=None, p=None, 幅下=None, 幅上=None)
    R = np.asarray(R, float); a = np.asarray(a, bool); b = None if b is None else np.asarray(b, bool)
    if not a.any() or (b is not None and not b.any()): return out
    z = _frame(times)
    day = np.unique(z.t_in.values.astype("datetime64[D]"), return_inverse=True)[1]
    lows, highs = [], []
    for unit, code, s in (("p_日", day, seed), ("p_4週", FT.blocks(z), seed + 2)):
        D = int(code.max()) + 1; W = _draws(D, reps, s)
        def sums(m): return W @ np.bincount(code, weights=np.where(m, R, 0.0), minlength=D), W @ np.bincount(code, weights=m.astype(float), minlength=D)
        SA, NA = sums(a)
        if b is None:
            ok = NA > 0; d = SA[ok] / NA[ok]
        else:
            SB, NB = sums(b); ok = (NA > 0) & (NB > 0); d = SA[ok] / NA[ok] - SB[ok] / NB[ok]
        n = len(d); out[unit] = min(1.0, 2 * min((int((d <= 1e-12).sum()) + 1) / (n + 1), (int((d >= -1e-12).sum()) + 1) / (n + 1)))
        if n: lows.append(float(np.quantile(d, .05))); highs.append(float(np.quantile(d, .95)))
    out.update(p=max(out["p_日"], out["p_4週"]), 幅下=min(lows) if lows else None, 幅上=max(highs) if highs else None)
    return out


def test():
    """(a) 主の判定の道具(item_compare)と同じ入力なら、どの比べの道具も同じ確率・幅。(b) 足りない時は出ない。作り物だけ。"""
    import types
    keep = sys.modules.get("study_gate")
    stub = types.ModuleType("study_gate"); stub.SYNTHETIC_ONLY = True; stub.require = lambda *_: None
    sys.modules["study_gate"] = stub
    def load(name, file):
        sp = importlib.util.spec_from_file_location(name, Path(__file__).resolve().parent / file); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m
    try:
        S, PM, PM2 = load("t_ed", "step_ed_report.py"), load("t_pm", "step_pm_prob.py"), load("t_pm2", "step_pm2_check.py")
        RC, EJ, EJ2 = load("t_rc", "step_rc_forms.py"), load("t_ej", "step_ej_before.py"), load("t_ej2", "step_ej2_check.py")

        def data(n, start="2022-02-14", end="2024-01-29", seed=3):
            g = np.random.RandomState(seed)
            t = pd.to_datetime(start) + pd.to_timedelta(np.sort(g.choice((pd.Timestamp(end) - pd.Timestamp(start)).days, n)), unit="D") + pd.Timedelta(hours=10)
            d = np.round(g.randn(n) + .08 + .3 * np.sin(np.arange(n) / 40), 3)
            mark = np.where(g.rand(n) < .5, "○", "×")
            return pd.DataFrame(dict(id=[f"SYN{i:04d}" for i in range(n)], t_in=t, R=d, pips=d, done=True, c=mark))

        def main_tool(q):
            r = S.item_compare(q, ["c"], judge=False)["項目"]["c"]
            return [r["p_日"], r["p_4週"], r["p"], r["幅下"], r["幅上"]]

        def paired_as_item(q):      # 1 場面を ○(R = 差)と ×(R = 0)の 2 行にすると、○-× は差の平均そのもの
            return pd.concat([q.assign(c="○"), q.assign(c="×", R=0.0, pips=0.0)], ignore_index=True)

        K = ("p_日", "p_4週", "p", "幅下", "幅上")
        def ej_rows(q):
            trades = pd.DataFrame(dict(id=q.id, 入る時刻=q.t_in.dt.strftime("%Y-%m-%dT%H:%M"), pips=q.pips, R=q.R))
            marks = pd.DataFrame(dict(id=q.id, **{c: q.c for c in EJ.COLS}))
            a = EJ.judge(EJ.table(trades, marks)).set_index("列").loc["e2_j3"]
            j5 = pd.DataFrame(dict(id=q.id, 前の答え=q.c, 新しい答え=q.c))
            b = EJ2.judge(EJ2.table(trades, marks, j5)).set_index("列").loc["e2_j3"]
            return [a[k] for k in K], [b[k] for k in K]

        def forms(q):
            T = q.t_in.dt.strftime("%Y-%m-%dT%H:%M")
            base = pd.DataFrame(dict(id=q.id, 入った時刻=T, R=0.0, pips=0.0, 理由="利確", 入った値段=130.0, 損切り=129.9))
            other = base.assign(R=q.R.values, pips=q.pips.values)
            rc = RC.compare(pd.concat([base.assign(形="xA", 入り直し="無し"), other.assign(形="xB", 入り直し="無し")]), q[["id"]]).iloc[0]
            four = PM.holm_four(base, {k: other for k in "abcd"})[0]; c = PM.compare(base, other); c2 = PM2.compare(base, other)
            return [rc["幅下"], rc["幅上"]], [four[k] for k in K], [c["差R下"], c["差R上"]], [c2["p"], c2["下"], c2["上"]]

        checked = 0
        for seed in (3, 4, 5):
            q = data(600, seed=seed); want = main_tool(q)
            for got in ej_rows(q):
                assert np.allclose(np.array(got, float), want, atol=1e-12), (got, want); checked += 1
            want = main_tool(paired_as_item(q)); rc, four, pm, pm2 = forms(q)
            for got, w in ((rc, want[3:]), (four, want), (pm, want[3:]), (pm2, want[2:])):
                assert np.allclose(np.array(got, float), w, atol=1e-12), (got, w); checked += 1
            assert want[0] != want[1]
        print(f"(a) 主の判定の道具と同じ確率・幅: {checked} 通り全部合った")

        # (b) 20 週か 30 回に足りない
        none = lambda v: all(x is None or np.isnan(x) for x in v)
        short = data(600, "2022-02-14", "2022-06-20")          # 19 週より少ない
        short2 = pd.concat([data(300, "2022-06-01", "2022-07-01"), data(300, "2023-06-01", "2023-07-01", 9)], ignore_index=True).assign(id=lambda x: [f"SYN{i:04d}" for i in range(len(x))])
        few = data(29)                                           # 30 回より少ない
        for q in (short, short2, few):
            assert weeks(q.t_in.values) < MIN_WEEKS or len(q) < MIN_N
            for got in (*ej_rows(q), *forms(q)):
                assert none(got), got
        print("(b) 足りない時はどの道具も出さない: 通った")
    finally:
        if keep is None: sys.modules.pop("study_gate", None)
        else: sys.modules["study_gate"] = keep


if __name__ == "__main__":
    test()
