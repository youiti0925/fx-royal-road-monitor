"""実験。観測専用 / READY通知不可 / 売買未使用。
stops.py の試験。1項目ずつ ○ と × の作り物、買いと売り、後の足を足しても答えが変わらないこと。勝ち負けは見ない。
python -B test_stops.py [DIR]   DIR を付けると、実際の足で「後の足を足しても同じ」も確かめる(DIR は stops.py run と同じ控え)。"""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent

sp = importlib.util.spec_from_file_location("v7stops", HERE / "stops.py"); S = importlib.util.module_from_spec(sp); sp.loader.exec_module(S)
read, np, pd = S.read, S.np, S.pd
OK, NG, UNK = S.OK, S.NG, S.UNK
T0 = np.datetime64("2000-01-01T00:00", "ns")
STEP = dict(W=10080, D=1440, H4=240, H1=60, M15=15, M5=5, M1=1)


def flat(px=100.0, n=1200, atr=None, bars=None):
    """平らな足の作り物。bars={(足, 番号): (o,h,l,c)} で1本ずつ変える。最後の足が閉じた時刻はどの足も同じ T。-> (d, T)"""
    T = T0 + np.timedelta64(n * 10080, "m")
    arr, end = {}, {}
    for tf, m in STEP.items():
        a = [np.full(n, px), np.full(n, px + .001), np.full(n, px - .001), np.full(n, px)]
        for (t, i), v in (bars or {}).items():
            if t == tf:
                for k in range(4): a[k][i] = v[k]
        arr[tf] = tuple(a); end[tf] = T - np.arange(n - 1, -1, -1) * np.timedelta64(m, "m")
    size = {**dict(H4=.4, H1=.2, M15=.1, M5=.05), **(atr or {})}
    d = read.D(arr, end, {t: np.full(n, v) for t, v in size.items()}); d.off = {}
    return d, T


def mirror_x(x):
    """値段の符号を返し、買いと売りを入れ替えた同じ場面。"""
    d = x["d"].mirror(); d.off = x["d"].off
    y = dict(x, sg=-x["sg"], d=d)
    for k in ("E", "S", "TP", "src"):
        if k in y: y[k] = -y[k]
    if "dw" in y: y["dw"] = [(-p, n) for p, n in y["dw"]]
    for k in ("shapes", "pivots", "majors", "moves"):
        if k in y: y[k] = [dict(q, px=-q["px"]) for q in y[k]]
    return y


def both(fn, x, want):
    for y in (x, mirror_x(x)):
        a, why = fn(dict(y))
        assert a == want, (fn.__name__, y["sg"], a, why)


def base(**kw):
    d, T = flat()
    x = dict(d=d, R=dict(T=str(T)[:19]), tf="M5", sg=1, E=100.20, S=100.10, TP=100.45, src=100.11, spread=.5, tp_name="試験", shapes=[], shape_why=["無い"],
             pivots=[], moves=[], majors=[], dw=[])
    x.update(kw); return x


def test_k03():
    ev = pd.DataFrame(dict(utc=pd.to_datetime(["2022-01-10 12:00", "2022-03-01 12:00", "2022-05-10 12:00"]), type=["米CPI"] * 3, high=[True] * 3))
    at = lambda t: dict(R=dict(T=t), events=ev)
    assert S.k03(at("2022-03-01 14:00:00"))[0] == OK
    assert S.k03(at("2022-03-01 11:00:00"))[0] == NG and S.k03(at("2022-03-01 13:00:00"))[0] == NG   # 前後とも60分ちょうどは中
    assert S.k03(at("2023-01-01 00:00:00"))[0] == UNK


def test_k10():
    # キリ番(101円)まで80pips、4時間足ATR 10pips -> 8倍で○。壁が20pips先 -> 2倍で×。後ろの値段は数えない
    d, T = flat(atr=dict(H4=.1))
    x = base(d=d, E=100.20, S=100.10, dw=[(100.19, "日足の山谷")])
    both(S.k10, x, OK)
    both(S.k10, dict(x, dw=[(100.40, "週足の山谷")]), NG)


def test_k53():
    pull = dict(key="pull", name="直近の押し安値", px=100.12)
    both(S.k53, base(shapes=[pull]), OK)                                   # 押し安値の外
    both(S.k53, base(shapes=[dict(pull, px=100.05)]), NG)                  # どの形の外でもない
    line = dict(key="line", name="場面の線", px=100.14)                     # 外へ4pips、5分ATR5pips -> 0.8ATR
    both(S.k53, base(shapes=[line]), OK)
    both(S.k53, base(shapes=[dict(line, px=100.12), pull]), NG)            # 線から0.4ATR -> D27で×(押し安値の外でも)
    both(S.k53, base(shapes=[]), UNK)


def test_k54():
    pull = dict(key="pull", name="直近の押し安値", px=100.11)
    both(S.k54, base(shapes=[pull]), OK)
    both(S.k54, base(shapes=[dict(pull, px=100.05)]), NG)
    both(S.k54, base(src=100.30), UNK)                                     # 表の損切りが抜けた足から作れない


def test_k56():
    both(S.k56, base(), OK)                                                # 25 / 10
    both(S.k56, base(TP=100.39), NG)                                       # 19 / 10


def test_k57():
    d, T = flat(atr=dict(H4=.4))                                           # 幅 4pips
    x = base(d=d, TP=100.45, majors=[dict(px=100.47, name="日足の山")])
    both(S.k57, x, OK)
    both(S.k57, dict(x, majors=[dict(px=100.60, name="日足の山")], pivots=[dict(px=100.45, name="4時間足の山", broken=True)]), NG)
    assert "越えられた線" in S.k57(dict(x, majors=[], pivots=[dict(px=100.45, name="4時間足の山", broken=True)]))[1]


def test_pivot_lines():
    """越えられていない山は主要な線。後で終値が越えたら外れる。ひげだけでは外れない。"""
    peak = {("H4", 1100): (100, 100.50, 99.9, 100)}
    d, T = flat(bars=peak)
    got = [p for p in S.pivot_lines(d, T, 1) if abs(p["px"] - 100.50) < 1e-9]
    assert got and not got[0]["broken"]
    d, T = flat(bars={**peak, ("H4", 1150): (100, 100.70, 99.9, 100)})     # ひげだけ
    assert not [p for p in S.pivot_lines(d, T, 1) if abs(p["px"] - 100.50) < 1e-9][0]["broken"]
    d, T = flat(bars={**peak, ("H4", 1150): (100, 100.70, 99.9, 100.60)})  # 終値が越えた
    assert [p for p in S.pivot_lines(d, T, 1) if abs(p["px"] - 100.50) < 1e-9][0]["broken"]


def test_dw_levels_match_read():
    bars = {("D", 1100): (100, 100.40, 99.9, 100), ("W", 1190): (100, 100.90, 99.9, 100)}
    d, T = flat(bars=bars)
    got = S.dw_levels(d, T)
    assert {round(p, 2) for p, _ in got} >= {100.40, 100.90}
    w = read.walls(d, T)["above"]
    assert w["px"] <= min(p for p, _ in got if p > 100) + 1e-9             # read の壁は、直近5日の高値が足される分だけ近いか同じ


def real(folder):
    """実際の足: T より後の足を、とんでもない値の足に差し替えても、6項目と数の列が同じ。"""
    m1, c = S.I.test_read.load(folder); d = read.prep(c); ev = S.events()
    want = {"B001", "B003", "B011"}
    for s in [s for s in S.scenes() if s["id"] in want]:
        T = np.datetime64(s["T"], "ns")
        x, A = S.answer(d, read.read_data(d, T), s, ev); one = S.row(s, x, A)
        arr, end = {}, {}
        for tf in d.arr:
            k = d.n_at(tf, T); junk = [np.full(50, v) for v in (500.0, 900.0, 1.0, 700.0)]
            arr[tf] = tuple(np.concatenate([a[:k], j]) for a, j in zip(d.arr[tf], junk))
            end[tf] = np.concatenate([d.end[tf][:k], T + np.arange(1, 51) * np.timedelta64(1, "D")])
        atr = {tf: np.concatenate([d.X["atr"][tf][:d.n_at(tf, T) - d.off.get(tf, 0)], np.full(50, 9.0)]) for tf in d.X["atr"]}
        e = read.D(arr, end, atr); e.off = d.off
        y, B = S.answer(e, read.read_data(e, T), s, ev); two = S.row(s, y, B)
        diff = [k for k in one if str(one[k]) != str(two[k])]
        assert not diff, (s["id"], diff)
        print("後の足を足しても同じ", s["id"], flush=True)


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"): fn(); print("通った", name)
    if len(sys.argv) > 1: real(sys.argv[1])
