"""実験。観測専用。step_cu_post.py の確かめ。作り物の足と SYN の場面だけ(本物の表も値段も読まない)。答えは下の道の形から手で出した物。
python3 -B step_cu_post_test.py [作り物を置く場所(リポジトリの外)]"""
import gzip
import json
import shutil
import sys
import tempfile
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import pandas as pd
import step_cu_post as P
R, RH = P.R, P.RH

O, X, U, N = "○", "×", "分からない", "対象外"
SP = .008                                      # 買値と売値の差
START = pd.Timestamp("2030-03-04 00:00")
FLAT = (150.000, 150.002, 149.998, 150.000)    # 入る前と場面の間の足(始・高・安・終。Bid)


def q(v): return (v, v + .002, v - .002, v)    # 動かない足


# 場面ごと: 向き、損切り、利確、入った分からの足(分の番号: 足)、その後ずっと続く足
CASES = {
    # 買いは 150.020(Ask の始値)で入る。損切り 149.970(5pips)、利確 150.140(12pips)
    "SYN_quick": ("買い", 149.970, 150.140, {0: q(150.012), 1: q(150.012), 2: (150.012, 150.012, 149.960, 149.965)}, q(149.965)),
    "SYN_big": ("買い", 149.970, 150.140, {0: q(150.012), 1: q(150.012), 2: q(150.040), 3: (150.040, 150.090, 150.040, 150.080), 4: q(150.060), 5: q(150.020),
                                          6: (150.020, 150.020, 149.960, 149.965)}, q(149.965)),
    "SYN_target": ("買い", 149.970, 150.140, {0: q(150.012), 5: (150.012, 150.150, 150.012, 150.145)}, q(150.012)),
    "SYN_gap": ("買い", 149.970, 150.140, {0: q(150.012), 1: q(150.012), 2: q(150.012), 3: (149.940, 149.942, 149.930, 149.935)}, q(149.935)),
    # 売りは 149.988(Bid の始値)で入る。損切り 150.038、利確 149.868。出る側は Ask(Bid + 0.008)
    "SYN_sell": ("売り", 150.038, 149.868, {0: q(149.988), 1: q(149.988), 3: (149.988, 149.988, 149.912, 149.920),
                                           6: (150.000, 150.032, 149.999, 150.030)}, q(149.988)),       # Bid の高値は損切りの下、Ask は上
    "SYN_back": ("買い", 149.970, 150.140, {0: q(150.012), 1: q(150.012), 2: (150.012, 150.012, 149.960, 149.965), 3: q(149.980),
                                           10: (149.980, 150.150, 149.980, 150.145)}, q(150.100)),
    "SYN_open": ("買い", 149.970, 150.140, {0: q(150.012)}, q(150.012)),
}
# 手で出した答え: (理由, 何分後に出る, 出た値段) と、記録の列
WANT = {
    "SYN_quick": (("損切り", 2, 149.970), dict(post_result="負け", post_pips=-5.0, post_R=-1.0, post_hold_min=2, post_up_pips=0.0, post_down_pips=5.0, post_reached_1R=X,
                  post_after_reached_target=X, cand_timing=X, cand_exit_xB=X, cand_no_value=X, cand_unknown=O, pre_risk_pips=5.0, pre_gain_pips=12.0, pre_rr=2.4)),
    "SYN_big": (("損切り", 6, 149.970), dict(post_result="負け", post_pips=-5.0, post_up_pips=7.0, post_up_R=1.4, post_up_min=3, post_reached_1R=O, cand_timing=X)),
    "SYN_target": (("利確", 5, 150.140), dict(post_result="勝ち", post_pips=12.0, post_R=2.4, post_exit_reason="利確", cand_timing=N, cand_unknown=N)),
    "SYN_gap": (("損切り", 3, 149.940), dict(post_result="負け", post_pips=-8.0, post_R=-1.6, post_down_pips=8.0)),
    "SYN_sell": (("損切り", 6, 150.038), dict(side="売り", post_result="負け", post_pips=-5.0, post_up_pips=6.8, post_reached_1R=O, post_up_min=3)),
    "SYN_back": (("損切り", 2, 149.970), dict(post_result="負け", post_after_reached_target=O, post_depth_beyond_stop_R=0.2, cand_timing=O, cand_timing_1R=O,
                  cand_exit_xB=X, cand_unknown=X)),
    "SYN_open": (("まだ", None, None), dict(post_result="まだ", post_pips=N, post_hold_min=N, cand_timing=U, cand_unknown=U)),
}


def entry_time(k): return START + pd.Timedelta(days=1 + k, hours=12)


def make(d):
    n = int((entry_time(len(CASES) - 1) - START) / P.R.MIN) + 300
    bars = [FLAT] * n
    for k, (_s, _st, _tp, path, rest) in enumerate(CASES.values()):
        a = int((entry_time(k) - START) / R.MIN)
        last = k == len(CASES) - 1
        now = None
        for j in range(300 if not last else n - a):
            now = path[j] if j in path else rest if j > max(path) else q(now[3])
            bars[a + j] = now
    m = pd.DataFrame(bars, columns=["BidOpen", "BidHigh", "BidLow", "BidClose"])
    for c in ("Open", "High", "Low", "Close"): m["Ask" + c] = (m["Bid" + c] + SP).round(3)
    m = m.round(3); m.insert(0, "t", pd.date_range(START, periods=n, freq="min"))
    trades, scenes, pre = [], [], []
    for k, (i, (side, st, tp, _p, _r)) in enumerate(CASES.items()):
        T = entry_time(k); why, after, px = WANT[i][0]
        row = m[m.t == T].iloc[0]; E = float(row.AskOpen if side == "買い" else row.BidOpen)
        trades.append(dict(id=i, 向き=side, 入る時刻=T.strftime("%Y-%m-%dT%H:%M"), 出た時刻="" if why == "まだ" else (T + after * R.MIN).strftime("%Y-%m-%dT%H:%M"),
                           理由=why, 入る値段=f"{E:.3f}", 出た値段="" if px is None else f"{px:.3f}", 損切り=f"{st:.3f}", 利確=f"{tp:.3f}", 組="主", 三角だけの主=""))
        scenes.append(dict(id=i, line_px="150.000", brk_t=str(T - pd.Timedelta("35min")), items_ng="", looked="yes", spread="0.8"))
        cut = m[(m.t < T) & (m.t >= T - pd.Timedelta(days=40))]
        tr = dict(id=i, side=side, entry_t=T, entry_px=E, stop=st, target=tp, line=dict(px=150.0), brk_t=T - pd.Timedelta("35min"), spread_pips=0.8)
        pre.append(dict(id=i, side=side, **R.pre(tr, R.Bars(tr, cut))))
    write(d, "ROYAL1_TRADES.csv.gz", pd.DataFrame(trades)); write(d, "fake_scenes.csv", pd.DataFrame(scenes)); write(d, "fake_pre2.csv.gz", pd.DataFrame(pre))
    write(d, "fake_m1.csv.gz", m)
    (d / "ROYAL1_RESULT.json").write_text(json.dumps({"にせの結果": True}, ensure_ascii=False), encoding="utf-8")


def write(d, name, t):
    text = (RH.MARK + "(作り物)\n" + t.to_csv(index=False)).encode()
    RH.out(d, name).write_bytes(gzip.compress(text, mtime=0) if name.endswith(".gz") else text)


def run(d):
    """作って、記録を読み、手の答えと比べる。-> 違いの一覧"""
    P.main([RH.OPT, str(d)]); got = RH.read(d, P.OUT).set_index("id", drop=False); bad = []
    if set(got.index) != set(WANT): bad.append("id")
    for i, (_e, cols) in WANT.items():
        for k, v in cols.items():
            if not P.same(got.at[i, k], v): bad.append((i, k, got.at[i, k], v))
    for c in ("pre_react_by", "pre_switch", "pre_body_ratio_15", "pre_speed_pips_per_min", "pre_m6", "cand_timing", "cand_exit_xB", "cand_no_value"):
        if c not in got.columns: bad.append(c)
    return bad


def broken(base, change, word):
    """作り物を 1 か所壊して、word を含む文で止まること。"""
    d = Path(tempfile.mkdtemp(dir=base.parent)); shutil.copytree(base, d, dirs_exist_ok=True); (d / P.OUT).unlink(missing_ok=True); change(d)
    try: P.main([RH.OPT, str(d)])
    except SystemExit as e:
        assert word in str(e), (word, str(e)); assert not (d / P.OUT).exists(); shutil.rmtree(d); return 1
    raise AssertionError("止まらなかった: " + word)


def edit(name, i, col, val):
    def f(d):
        t = RH.read(d, name); t.loc[t.id == i, col] = val; write(d, name, t)
    return f


def pre2_tables():
    """照らしの試し用の小さい 3 つの表(作り物)。"""
    K = [f"K{k:02d}" for k in (1, 2, 3)]; ids = ["SYN_a", "SYN_b", "SYN_c"]
    M = pd.DataFrame(dict(id=ids, 形=["e2", "e2", "c_cf"], 向き=["買い", "売り", "買い"], 入る時刻_utc=["2030-03-05T12:00", "2030-03-06T12:00", "2030-03-07T12:00"],
                          入る値段=["150.020", "149.988", "150.020"], 損切り=["149.970", "150.038", "149.970"], 利確=["150.140", "149.868", "150.140"], 組_合わせ=["主", "重ね", "主"]))
    C = pd.DataFrame(dict(id=ids, K01=["○", "×", ""], K02=["×", "○", "○"], K03=["まだ", "対象外", "分からない"]))
    P = pd.DataFrame(dict(id=ids, side=M.向き, pre_entry_t=M.入る時刻_utc, pre_entry_form=M.形, pre_group=M.組_合わせ, pre_entry_px=["150.02", "149.988", "150.02"],
                          pre_stop_px=["149.97", "150.038", "149.97"], pre_target_px=["150.14", "149.868", "150.14"], **{"pre_" + k: C[k] for k in K}))
    return P, C, M


def test_pre2():
    """合う表は通り、5 つの壊し方は全部止まる。-> 止まった数"""
    pre, C, M = pre2_tables(); P.check_pre2(pre, C, M)

    def set_(col, val):
        t = pre.copy(); t.loc[1, col] = val; return t
    broke = {"45 項目の 1 つを替える": set_("pre_K01", "○"), "損切りを替える": set_("pre_stop_px", "150.039"), "組を替える": set_("pre_group", "主"),
             "1 行抜く": pre.iloc[:2], "1 行足す": pd.concat([pre, pre.iloc[[0]].assign(id="SYN_d")], ignore_index=True)}
    n = 0
    for name, t in broke.items():
        try: P.check_pre2(t, C, M)
        except SystemExit: n += 1; continue
        raise AssertionError("止まらなかった: " + name)
    return n


def main(argv):
    top = Path(argv[0]) if argv else Path(tempfile.mkdtemp()); base = top / "cu_post_fake"
    shutil.rmtree(base, ignore_errors=True); base.mkdir(parents=True); make(base)
    bad = run(base); assert not bad, bad
    n = 0
    # わざと壊す 1: 結果の表の出た時刻を 1 分ずらす / 2: 入る前の表の値を変える
    n += broken(base, edit("ROYAL1_TRADES.csv.gz", "SYN_big", "出た時刻", (entry_time(1) + 7 * R.MIN).strftime("%Y-%m-%dT%H:%M")), "1 分足と合わない")
    n += broken(base, edit("fake_pre2.csv.gz", "SYN_quick", "pre_risk_pips", "5.1"), "step_cu_pre2 と違う")
    n += broken(base, edit("ROYAL1_TRADES.csv.gz", "SYN_quick", "id", "R0000"), "SYN の場面だけ")
    n += broken(base, lambda d: (d / "ROYAL1_RESULT.json").unlink(), "まだ数えていない")
    # わざと壊す 3: 道具の方を壊す(出た値段を 1 pip ずらして post に渡す)と、手の答えと合わない
    old = R.post
    R.post = lambda t, b: old(dict(t, exit_px=None if t["exit_px"] is None else t["exit_px"] + .01), b)
    try:
        miss = run(base); assert any(x[1] == "post_pips" for x in miss), miss; n += 1
    finally: R.post = old
    assert not run(base)
    n += test_pre2()
    # 本物の入口は、数えた後の 2 つが無ければ最初に止まる(ある時はここでは呼ばない)
    if not any((P.TAB / x).exists() for x in P.NEED):
        try: P.main(["--許し", P.WORD, "--まとめ", "1"]); raise AssertionError("本物が止まらない")
        except SystemExit as e: assert "まだ 1 回数えていない" in str(e); n += 1
    print("手の答えの場面", len(WANT), "比べた値", sum(len(c) for _e, c in WANT.values()), "違い 0。壊して止まる・落ちる", n)


if __name__ == "__main__":
    main(sys.argv[1:])
