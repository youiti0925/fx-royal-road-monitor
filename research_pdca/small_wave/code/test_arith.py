"""arith.py の計算を作り物の足だけで確かめる。本物の値段は読まない。 python test_arith.py
48回目の点検役の失敗例(review.md の A と 3 の表)を、1つずつ試験にしてある。"""
import datetime
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import numpy as np

import arith

F = (100, 100, 100)
D = "2000-01-03T00:01"      # 判断の時。0番の足は見ない


def bars(rows, spread=0.01, t=None):
    """rows = [(始値, 高値, 安値[, 終値])](bid)。"""
    o, h, l = (np.array([r[k] for r in rows], float) for k in range(3))
    c = np.array([r[3] if len(r) > 3 else r[0] for r in rows], float)
    t = np.datetime64("2000-01-03T00:00", "ns") + np.arange(len(rows)) * np.timedelta64(60, "s") if t is None else np.array(t, "datetime64[ns]")
    q = dict(t=t, bo=o, bh=h, bl=l, bc=c)
    return dict(q, **{"a" + k[1]: q[k] + spread for k in ("bo", "bh", "bl", "bc")})


def quick(o, h, l, c):
    """費用ゼロの足を配列から作る(速くするためだけ)。"""
    q = dict(t=np.datetime64("2000-01-03T00:00", "ns") + np.arange(len(o)) * np.timedelta64(60, "s"), bo=o, bh=h, bl=l, bc=c)
    return dict(q, ao=o, ah=h, al=l, ac=c)


def go(rows, side, entry, stop, goal, spread=0.01, extra=0.0, t=None):
    x = arith.settle(bars(rows, spread, t), 1 if side == "long" else -1, D, entry, stop, goal, extra)
    return x["hit"], x["win"], round(x["r"], 4) if x["r"] == x["r"] else None


def eq(got, want):
    assert got == want, (got, want)


def close(a, b, tol=1e-9):
    assert abs(a - b) < tol, (a, b)


def test_one_trade():
    eq(go([F, (100, 102.1, 99.9)], "long", 100, 99, 102), ("goal", True, 1.99))
    eq(go([F, (100, 100.1, 98.9)], "long", 100, 99, 102), ("stop", False, -1.01))
    eq(go([(100, 103, 90), (100, 100.5, 99.5), (100.5, 102.1, 100.4)], "long", 100, 99, 102), ("goal", True, 1.99))      # 判断の前の足は見ない
    # 売りは ask で出る。bid の安値 98.00 は ask 98.01 で、まだ届かない → 最後の値段(ask 100.01)で閉じる
    eq(go([F, (100, 100, 98.0)], "short", 100, 101, 98), ("open", False, -0.01))
    eq(go([F, (100, 100, 97.99)], "short", 100, 101, 98), ("goal", True, 2.0))
    eq(go([F, (100, 100.99, 99.9)], "short", 100, 101, 98), ("stop", False, -1.0))
    eq([go([F, (100, 102.5, 98.5)], "long", 100, 99, 102)[0], go([F, (100, 101.5, 97.5)], "short", 100, 101, 98)[0]], ["stop", "stop"])  # 同じ足で両方
    # 持っている間に、始値が損切りを飛び越える → 始値で出る
    eq(go([F, F, (97.5, 97.6, 97.4)], "long", 100, 99, 102), ("stop", False, -2.51))
    eq(go([F, F, (102.5, 102.6, 102.4)], "short", 100, 101, 98), ("stop", False, -2.51))
    # 上乗せの費用
    eq(go([F, (100, 102.1, 99.9)], "long", 100, 99, 102, extra=0.01), ("goal", True, 1.98))
    eq(go([F, (100, 101.5, 99.9)], "short", 100, 101, 98, extra=0.01), ("stop", False, -1.01))
    # 判断が最後の足の後 → 入れない
    assert arith.settle(bars([F]), 1, D, 100, 99, 102)["hit"] == "none"


def test_open_beyond_target():
    """始値が利確の先で始まり、同じ足で損切りにも届く → 先に利確。前は負けにしていた。"""
    eq(go([F, F, (102.5, 102.6, 98.5)], "long", 100, 99, 102), ("goal", True, 1.99))
    eq(go([F, F, (97.0, 101.5, 96.9)], "short", 100, 101, 98), ("goal", True, 2.0))
    # 入る足の始値がもう利確か損切りの先 → 入らない
    eq(go([F, (103, 103.1, 102.9)], "long", 100, 99, 102)[0], "none")
    eq(go([F, (98.5, 98.6, 98.4)], "long", 100, 99, 102)[0], "none")


def test_weekend_gap():
    """週末に 101.9 へ飛ぶ → 101.91 で入る。得は 0.09。前は 100 で入った事にして +1.99。"""
    t = ["2000-01-03T00:00", "2000-01-05T00:00"]
    eq(go([F, (101.9, 102.1, 101.8)], "long", 100, 99, 102, t=t), ("goal", True, 0.09))
    x = arith.settle(bars([F, (101.9, 102.1, 101.8)], t=t), 1, D, 100, 99, 102)
    assert x["wait_min"] == 2879 and x["nights"] == 0


def test_cost_bigger_than_target():
    """利確 2pips、費用 3pips → 損。勝ちに数えない。"""
    hit, win, r = go([F, (100, 100.05, 100)], "long", 100, 99.99, 100.04, spread=0.03, extra=0.03)
    assert hit == "goal" and win is False and r < 0
    assert go([F, (100, 100.03, 100)], "long", 100, 99.99, 100.02, spread=0.03)[0] == "none"


def mixed(a, b):
    """比2が10回(a 勝)、比18が10回(b 勝)。"""
    return np.array([2.0] * a + [-1.0] * (10 - a) + [18.0] * b + [-1.0] * (10 - b))


def test_breakeven():
    """比が混ざっても、勝率とゼロになる勝率の大小が、損益の正負と同じになる。"""
    r = mixed(5, 0)
    close(arith.breakeven(r), 1 / 3)
    assert (r > 0).mean() < arith.breakeven(r) and r.sum() < 0                # 勝率25% < 33.3%、損
    r = mixed(0, 2)
    close(arith.breakeven(r), 1 / 19)
    assert (r > 0).mean() > arith.breakeven(r) and r.sum() > 0                # 勝率10% > 5.3%、得
    rng = np.random.default_rng(3)
    for _ in range(2000):
        r = np.where(rng.random(25) < 0.3, rng.uniform(0.5, 20, 25), -rng.uniform(1, 1.5, 25))
        if (r > 0).any() and (r <= 0).any():
            assert ((r > 0).mean() > arith.breakeven(r)) == (r.sum() > 0)
    assert arith.breakeven([-1.0, -1.0]) is None


def test_same_minute():
    """10:05 の足で出て、10:05 に次の入り → まだ持っている。10:06 なら入れる。入らない回は場所を取らない。"""
    T = lambda m: np.datetime64(f"2000-01-03T10:{m:02d}")
    eq(list(arith.one_at_a_time([T(0), T(5), T(6)], [T(5), T(9), T(9)], ["goal", "stop", "goal"])), [True, False, True])
    eq(list(arith.one_at_a_time([T(0), T(1)], [T(9), T(2)], ["none", "goal"])), [False, True])


def test_one_huge_win():
    """59敗のあと比125の1勝だけ → 平均はプラスでも、1回を除くとマイナス、真ん中も -1、幅の下はゼロより下。"""
    r = np.r_[-np.ones(59), 125.0]
    s = arith.summary(r, ["stop"] * 60, np.arange(60), np.arange(60), np.random.default_rng(0), boot=4000)
    assert s["mean"] > 0 and s["without1"] == -1 and s["without5"] == -1 and s["median"] == -1 and s["trimmed"] == -1 and s["lo"] < 0


def test_waves():
    """同じ向きで、波の端か始まりが同じ入りは1つのかたまり。"""
    row = lambda s, a, b: dict(sign=s, wave_start=a, wave_end=b)
    eq(list(arith.wave_ids([row(1, 100, 110), row(1, 101, 110), row(1, 101, 112), row(-1, 100, 110), row(1, 90, 95)])), [0, 0, 0, 1, 2])
    eq(int(np.diff(arith.week_of(["2000-01-09T23:59", "2000-01-10T00:00"]))[0]), 1)      # 日曜 → 月曜


def test_coverage():
    """30の波に5回ずつ同じ結果: 95%の幅が本当の値を含む割合。前は勝率の幅で 70%。"""
    rng, N = np.random.default_rng(0), 800
    for p in (0.15, 0.4):
        g = np.repeat(np.arange(30), 5)
        win = mean = above = 0
        for _ in range(N):
            w = (rng.random(30) < p)[g]
            a, b, _ = arith.wilson_waves(w, g)
            win += a <= p <= b
            m = arith.mean_waves(np.where(w, (1 - p) / p, -1.0), g, rng, boot=1000)
            mean += m["lo"] <= 0 <= m["hi"]
            above += m["lo"] > 0
        print(f"  本当の勝率 {p}: 勝率の幅 {100 * win / N:.1f}%、平均の幅 {100 * mean / N:.1f}%、間違って「プラス」 {100 * above / N:.1f}%(2.5%まで)")
        assert win / N > 0.92 and mean / N > 0.93 and above / N < 0.04


def test_random_shares_waves():
    """力の無い本物(30の波×5回、同じ時の近く)が、偶然より上と出る割合。前は約5%のはずが 20%。
    値動きはでたらめ。本物の入りも、でたらめに選んだ場所。"""
    rng = np.random.default_rng(5)
    N, bad, rank = 120, 0, 0
    n = 260000                                                  # 半年。偶然の入りは本物の後30日の中
    for _ in range(N):
        c = 100 + np.cumsum(rng.normal(0, 0.02, n))
        o = np.r_[100, c[:-1]]
        q = quick(o, np.maximum(o, c), np.minimum(o, c), c)
        rows = []
        for w, a in enumerate(rng.integers(100, n - 60000, 30)):
            s = int(rng.choice((-1, 1)))
            for k in range(5):
                e = float(q["bc"][a + 10 * k - 1])
                rows.append(dict(sign=s, time=q["t"][a + 10 * k], entry=e, stop=e - s * 0.3, goal=e + s * 1.5, wave_start=float(w), wave_end=float(w)))
        waves = arith.wave_ids(rows)
        one = lambda rr: np.array([arith.settle(q, r["sign"], r["time"], r["entry"], r["stop"], r["goal"], count_nights=False)["r"] for r in rr])
        ctl = arith.Random(q, rows, waves, {k: np.ones(n, bool) for k in (1, -1)})
        real, sets = one(rows), np.array([one(ctl.draw(rng)) for _ in range(40)])
        x = arith.against(real, sets, waves, waves, rng, tail=0.05, boot=1000)
        bad += x["p"] <= 0.05
        rank += x["rank"] <= 0.05
    print(f"  力の無い本物が上位5%: 差の検定 {100 * bad / N:.1f}%、組の順位 {100 * rank / N:.1f}%")
    assert bad / N < 0.11 and rank / N < 0.11


def test_random_no_lookahead():
    """向きを「それまでに動いた方」で決める入り。でたらめな値動きで費用ゼロなら、偶然の入りの平均は0のはず。
    (1) 同じ月の中で前にも動かす、(2) 入れてよい足(向きが同じ足)を先に集めて選ぶ、の2つは、どちらも平均が0からずれた。"""
    rng, out = np.random.default_rng(9), {"どこでも": [], "向きが同じ足だけ": []}
    n = 30000
    for _ in range(300):
        c = 100 + np.cumsum(rng.normal(0, 0.02, n))
        o = np.r_[100, c[:-1]]
        q = quick(o, np.maximum(o, c), np.minimum(o, c), c)
        up = np.r_[np.zeros(3001, bool), c[3000:-1] > c[:-3001]]                     # その足の始まりまでの値動きで決まる向き
        rows = []
        for w, a in enumerate(rng.integers(8000, 14000, 6)):
            e, s = float(c[a - 1]), 1 if up[a] else -1
            rows.append(dict(sign=s, time=q["t"][a], entry=e, stop=e - s * 0.5, goal=e + s * 1.5, wave_start=float(w), wave_end=float(w)))
        for name, ok in (("どこでも", {k: np.ones(n, bool) for k in (1, -1)}), ("向きが同じ足だけ", {1: up, -1: ~up})):
            ctl = arith.Random(q, rows, arith.wave_ids(rows), ok, days=5)
            got = [ctl.draw(rng) for _ in range(5)]
            assert all(x is None or x["time"] > r["time"] for d in got for x, r in zip(d, rows))
            out[name].append(np.sum([arith.settle(q, r["sign"], r["time"], r["entry"], r["stop"], r["goal"], count_nights=False)["r"] for d in got for r in d if r]) / 30)
    for name, x in out.items():
        mean, err = np.mean(x), np.std(x) / np.sqrt(len(x))
        print(f"  偶然の入り({name})の平均 {mean:+.3f}(誤差 {err:.3f})")
        assert abs(mean) < 3 * err


def test_fake_line():
    """力の無い値動き(48回目の fake_line_probe と同じ作り)で、本物とにせの線の勝率が同じ。前は 24.5% 対 38.9%。
    にせの線は必ず本物の入りより後。"""
    rg = np.random.default_rng(5)
    n, step = 3000, 0.25

    def result(c, i, stop=2.0, rr=3):
        y = c[i + 1:] - c[i]
        g, b = (y >= rr * stop), (y <= -stop)
        g, b = (int(np.argmax(v)) if v.any() else 10 ** 9 for v in (g, b))
        return None if g == b else g < b
    real, fake, later = [], [], []
    for _ in range(6000):
        c = np.cumsum(rg.normal(0, step, n))
        e = None
        for t in range(80, 400):
            w = c[t - 60:t]
            low = t - 60 + int(np.argmin(w))
            if not 5 <= t - low <= 40 or low < 10:
                continue
            lv = c[low - 10:low].max()
            if 1 <= lv - c[low] <= 4 and c[t] >= lv + .3 and not (c[low + 1:t] >= lv + .3).any():
                e = t
                break
        if e is None or (r := result(c, e)) is None:
            continue
        real.append(r)
        o = np.r_[c[0], c[:-1]]
        x = dict(o=o, c=c, h=np.maximum(o, c), l=np.minimum(o, c), atr=np.ones(n))
        for way in ("抜け", "戻り"):
            i = arith.fake_line_bar(rg, x, 1, lv, e, way)
            if i is not None and (r := result(c, i)) is not None:
                fake.append((way, r))
                later.append(i > e)
    assert all(later)
    se = lambda v: np.sqrt(np.mean(v) * (1 - np.mean(v)) / len(v))
    for way in ("抜け", "戻り"):
        v = [r for w, r in fake if w == way]
        gap, err = np.mean(real) - np.mean(v), np.hypot(se(real), se(v))
        print(f"  本物 {100 * np.mean(real):.1f}%({len(real)}回)、にせ・{way} {100 * np.mean(v):.1f}%({len(v)}回)、差は誤差の {abs(gap) / err:.1f} 倍")
        assert abs(gap) < 3 * err


def test_calendar():
    """表が期間をおおっていなければ止まる。"""
    day = lambda k: datetime.date(2024, 1, 5) + datetime.timedelta(days=k)
    ev = [("NFP", day(28 * k)) for k in range(6)]
    ok = lambda **k: arith.check_calendar(**{**dict(events=ev, kinds=["NFP"], start="2024-01-01", end="2024-06-01", cover=("2024-01-01", "2024-07-01"), max_gap={"NFP": 45}), **k})
    ok()
    for bad in (dict(end="2025-01-01"), dict(end="2025-01-01", cover=("2024-01-01", "2025-01-01")), dict(events=ev[:2] + ev[4:]), dict(events=[]), dict(start="2023-12-01")):
        try:
            ok(**bad)
        except SystemExit:
            continue
        raise AssertionError(f"止まらなかった: {bad}")


def test_fingerprints():
    """登録の後でコードや値を変えたら止まる。"""
    with tempfile.TemporaryDirectory() as f:
        s = Path(f)
        (s / "code").mkdir()
        (s / "data").mkdir()
        for name in ("code/a.py", "ASSUMPTIONS.csv", "data/calendar.csv"):
            (s / name).write_text("x = 1\n")
        text = "\n".join(f"- 指紋 {k} {v}" for k, v in arith.fingerprints(s).items())
        assert not any(ch.isdigit() for v in arith.fingerprints(s).values() for ch in v)
        arith.check_fingerprints(s, text)
        for change in (lambda: (s / "code/a.py").write_text("x = 2\n"), lambda: (s / "code/b.py").write_text(""), lambda: (s / "ASSUMPTIONS.csv").write_text("")):
            keep = {p: p.read_bytes() for p in s.rglob("*") if p.is_file()}
            change()
            try:
                arith.check_fingerprints(s, text)
            except SystemExit:
                pass
            else:
                raise AssertionError("変えたのに止まらなかった")
            (s / "code/b.py").unlink(missing_ok=True)
            for p, b in keep.items():
                p.write_bytes(b)


def test_rest():
    eq([round(x, 3) for x in arith.holm([0.01, 0.04, 0.03])], [0.03, 0.06, 0.06])
    a, b, _ = arith.wilson_waves([1] * 7 + [0] * 3, np.arange(10))
    assert 0.37 < a < 0.3968 and 0.8922 < b < 0.91          # 全部別々の10回: 普通の幅(39.7〜89.2%)より少しだけ広い
    close(arith.swap_breakeven_pips([2.0, -1.0], [2, 1], [10, 20]), 4.0)
    q = bars([F] * 3, t=["2000-01-03T00:00", "2000-01-03T00:01", "2000-01-05T00:01"])
    assert arith.settle(q, 1, D, 100, 99, 102)["nights"] == 2
    other = HERE.parents[1] / "big_wave/code/arith.py"
    assert other.read_bytes() == (HERE / "arith.py").read_bytes(), "大きい波の arith.py が写しと違う"


def test_push_states():
    """K14: 押し安値をひげだけで割っても向きは同じ。終値で割ると変わる。"""
    import pandas as pd

    import structure as S
    h = [10, 9, 8, 9, 10, 11, 12, 11, 10, 9, 10, 11, 12, 13, 14]
    d = pd.DataFrame(dict(h=h, l=[x - 1 for x in h], c=[x - 0.5 for x in h]), dtype=float)
    assert S.push_states(d, 2)[0][-1] == "up"
    wick = pd.concat([d, pd.DataFrame(dict(h=[13.0], l=[7.0], c=[12.0]))], ignore_index=True)
    body = pd.concat([d, pd.DataFrame(dict(h=[13.0], l=[7.0], c=[7.5]))], ignore_index=True)
    assert S.push_states(wick, 2)[0][-1] == "up" and S.push_states(body, 2)[0][-1] == "down"


if __name__ == "__main__":
    for name, f in list(globals().items()):
        if name.startswith("test_"):
            f()
            print("OK", name, flush=True)
