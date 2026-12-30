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
    for k in ("shapes", "pivots", "sr", "moves", "dwl"):
        if k in y: y[k] = [dict(q, px=-q["px"]) for q in y[k]]
    return y


def both(fn, x, want):
    for y in (x, mirror_x(x)):
        a, why = fn(dict(y))
        assert a == want, (fn.__name__, y["sg"], a, why)


def base(**kw):
    d, T = flat()
    x = dict(d=d, R=dict(T=str(T)[:19]), tf="M5", sg=1, E=100.20, S=100.10, TP=100.45, src=100.11, spread=.5, tp_name="試験", shapes=[], shape_why=["無い"],
             pivots=[], moves=[], sr=[], dw=[])
    x.update(kw); return x


def test_k03():
    def ev(*rows):                                                        # 期間の両端は遠い名前のある指標
        rows = [("2022-01-10 12:00", "米CPI", "named_in_K02"), ("2022-05-10 12:00", "米CPI", "named_in_K02")] + list(rows)
        return pd.DataFrame(dict(utc=pd.to_datetime([r[0] for r in rows]), type=[r[1] for r in rows], group=[r[2] for r in rows])).sort_values("utc").reset_index(drop=True)
    at = lambda t, e: dict(R=dict(T=t), events=e)
    named = ev(("2022-03-01 12:00", "米GDP(確定値)", "named_in_K02"))
    a, why = S.k03(at("2022-03-01 11:01:00", named)); assert a == NG and "米GDP(確定値) 59分後" in why, why
    a, why = S.k03(at("2022-03-01 12:59:00", named)); assert a == NG and "59分前" in why, why
    assert S.k03(at("2022-03-01 13:00:00", named))[0] == NG               # 60分ちょうどは中
    assert S.k03(at("2022-03-01 13:01:00", named))[0] == OK and S.k03(at("2022-03-01 10:59:00", named))[0] == OK
    other = at("2022-03-01 11:30:00", ev(("2022-03-01 12:00", "米小売", "other")))
    a, why = S.k03(other); hit = S.near_events(other)[2]
    assert a == OK and "米小売 30分後" in why and hit["other"] == ["米小売 30分後"] and not hit["ism"], why
    ism = at("2022-03-01 12:30:00", ev(("2022-03-01 12:00", "ISM製造業", "ism")))
    a, why = S.k03(ism); hit = S.near_events(ism)[2]
    assert a == OK and hit["ism"] == ["ISM製造業 30分前"] and not hit["other"], why
    assert S.k03(at("2023-01-01 00:00:00", named))[0] == UNK
    assert S.k03(at("2023-01-01 00:00:00", ev(("2023-06-01 12:00", "ISM製造業", "ism"))))[0] == UNK   # ISM の行は期間を広げない


def test_k03_real_table():
    e = S.events()
    assert {"米GDP(確定値)", "米PCE"} <= set(e[e.group == "named_in_K02"].type) and set(e[e.group == "ism"].type) == {"ISM製造業", "ISMサービス"}
    a, why = S.k03(dict(R=dict(T="2022-12-22 13:30:00"), events=e)); assert a == NG and "米GDP(確定値) 同じ時刻" in why, why


def test_k10():
    # 場面の足(5分)ATR 5pips。キリ番(101円)まで80pips -> 16倍で○。壁が10pips先 -> 2倍で×。後ろの値段は数えない
    d, T = flat()
    x = base(d=d, dw=[(100.19, "日足の山谷")])
    both(S.k10, x, OK)
    both(S.k10, dict(x, dw=[(100.30, "週足の山谷")]), NG)
    y = dict(x); S.k10(y)
    assert y["wall"]["h4_answer"] == NG                                    # 4時間足ATR 40pipsなら2倍。横の列だけ


def test_k53():
    pull = dict(key="pull", name="直近の押し安値", px=100.12)
    both(S.k53, base(shapes=[pull]), OK)                                   # 押し安値の外
    both(S.k53, base(shapes=[dict(pull, px=100.05)]), NG)                  # どの形の外でもない
    line = dict(key="line", name="場面の線", px=100.14)                     # 外へ4pips、5分ATR5pips -> 0.8ATR
    both(S.k53, base(shapes=[line]), OK)
    both(S.k53, base(shapes=[dict(line, px=100.12), pull]), NG)            # 線から0.4ATR -> D27で×(押し安値の外でも)
    both(S.k53, base(shapes=[]), UNK)


def test_k54():
    both(S.k54, base(), OK)                                                # 100.11 - (0.5+0.5pips) = 100.10
    both(S.k54, base(src=100.30), NG)                                      # 表の損切りが足の値段から作れない
    pull = dict(key="pull", name="直近の押し安値", px=100.11)
    assert S.stop_at_shape(base(shapes=[pull])) == "直近の押し安値"
    assert S.stop_at_shape(base(shapes=[dict(pull, px=100.05)])) == "無し"


def test_k56():
    both(S.k56, base(), OK)                                                # 25 / 10
    both(S.k56, base(TP=100.39), NG)                                       # 19 / 10


def test_k57():
    d, T = flat(atr=dict(H4=.4))                                           # 幅 4pips
    x = base(d=d, TP=100.45, sr=[dict(px=100.47, name="日足の山")])
    both(S.k57, x, OK)
    assert "支え・抵抗の" in S.k57(x)[1]
    y = dict(x, sr=[], moves=[dict(px=100.46, name="対称三角の値幅の先")])
    both(S.k57, y, OK)
    assert "型の値幅の先の" in S.k57(y)[1] and "支え・抵抗の" not in S.k57(y)[1]
    both(S.k57, dict(x, sr=[dict(px=100.60, name="日足の山")], pivots=[dict(px=100.45, name="4時間足の山", broken=True)]), NG)
    assert "越えられた線" in S.k57(dict(x, sr=[], pivots=[dict(px=100.45, name="4時間足の山", broken=True)]))[1]


def test_k57_near_entry():
    """利確が線より入る値段の方に近いか同じ距離なら×(幅の中でも)。"""
    d, T = flat(atr=dict(H4=1.0))                                          # 幅 10pips
    x = base(d=d, E=100.20, TP=100.24)                                     # 入る値段から4pips
    both(S.k57, dict(x, sr=[dict(px=100.27, name="日足の山")]), OK)          # 線まで3pips
    both(S.k57, dict(x, sr=[dict(px=100.28, name="日足の山")]), NG)          # 同じ4pips
    both(S.k57, dict(x, sr=[dict(px=100.31, name="日足の山")]), NG)          # 線の方が遠い
    both(S.k57, dict(x, moves=[dict(px=100.31, name="値幅の先")]), NG)
    why = S.k57(dict(x, sr=[dict(px=100.31, name="日足の山")]))[1]
    assert "4.0pips" in why and "7.0pips" in why


def test_wick_since():
    """今の足を除いて、ひげが線に1pip以内まで届いた最後の足。後の足を足しても同じ。"""
    n = 1200
    for sg in (1, -1):
        def bar(px): return (100, px, 99.9, 100) if sg > 0 else (100, 100.1, 200 - px, 100)
        line = 100.50 if sg > 0 else 99.50
        d, T = flat(bars={("M5", n - 8): bar(100.495), ("M5", n - 4): bar(100.48), ("M5", n - 1): bar(100.60)})
        x = base(d=d, sg=sg); e = dict(ln=(n - 50, line, n - 30, 0.0, []))
        assert S.wick_since(x, e) == 7                                     # n-8 の足(0.5pip手前)。2pips手前と今の足は数えない
        y = base(d=flat()[0], sg=sg); assert S.wick_since(y, e) is None
        arr = {tf: tuple(np.concatenate([a, np.full(20, v)]) for a, v in zip(d.arr[tf], (500.0, 900.0, 1.0, 700.0))) for tf in d.arr}
        end = {tf: np.concatenate([d.end[tf], T + np.arange(1, 21) * np.timedelta64(1, "D")]) for tf in d.arr}
        f = read.D(arr, end, d.X["atr"]); f.off = {}
        assert S.wick_since(dict(x, d=f), e) == 7


def test_height_atr():
    assert S.height_text(dict(height=.5, height_atr_h4=2.0)) == "高さ50.0pips=4時間足ATRの2.0倍"


def test_d27_table():
    """足りない回だけ。資料どおりの損切りは線の値から外へ0.5ATR(買いは下、売りは上)。"""
    import pandas as pd
    for sg, side in ((1, "買い"), (-1, "売り")):
        base_ = dict(id="x", side=side, tf="M5", entry=100.0, line_px=100.0 - sg * .02, stop=100.0 - sg * .04, atr_tf_pips=10.0, line_outside_pips=2.0,
                     stop_pips=4.0, tp_pips=8.0, rr=2.0, line_short_m5atr=1, line_short=1.0)
        r = S.d27_table(pd.DataFrame([base_, dict(base_, id="y", line_short=0.0)]))
        assert list(r.id) == ["x"]
        q = r.iloc[0]
        assert abs(q.stop_doc - (100.0 - sg * .07)) < 1e-9 and q.width_doc_pips == 7.0 and q.short_pips == 3.0 and q.rr_doc == 1.14


def _at(got, px):
    return [p for p in got if abs(abs(p["px"]) - px) < 1e-9]


def test_unconfirmed():
    """右がそろわない山(谷)。右に閉じた足が1本以上あり、その後で一番外のままなら入る。"""
    n = 1200
    for sg in (1, -1):
        peak = (100, 100.50, 99.9, 100) if sg > 0 else (100, 100.1, 99.50, 100)
        px = 100.50 if sg > 0 else 99.50
        higher = (100, 100.60, 99.9, 100) if sg > 0 else (100, 100.1, 99.40, 100)
        d, T = flat(bars={("H4", n - 3): peak})                            # 右に2本
        got = _at(S.pivot_lines(d, T, sg), px)
        assert got and got[0]["unconf"] and "(未確定)" in got[0]["name"] and not got[0]["broken"]
        assert not _at(S.pivot_lines(d, T, sg, False), px)                 # 確定した物には入らない
        x = base(d=d, sg=sg, E=100 + sg * .2, S=100 + sg * .1, TP=px)
        x["sr"] = S.supports(x, S.pivot_lines(d, T, sg)); x["pivots"] = []
        assert S.k57(x)[0] == OK
        x["sr"] = S.supports(x, S.pivot_lines(d, T, sg, False))
        assert S.k57(x)[0] == NG
        d, T = flat(bars={("H4", n - 1): peak})                            # 右に0本
        assert not _at(S.pivot_lines(d, T, sg), px)
        d, T = flat(bars={("H4", n - 3): peak, ("H4", n - 2): higher})     # 後でもっと外へ出た
        assert not _at(S.pivot_lines(d, T, sg), px)
        d, T = flat(bars={("H4", n - 3): peak})                            # T より後の足を足しても同じ
        one = S.pivot_lines(d, T, sg)
        arr = {tf: tuple(np.concatenate([a, np.full(20, v)]) for a, v in zip(d.arr[tf], (500.0, 900.0, 1.0, 700.0))) for tf in d.arr}
        end = {tf: np.concatenate([d.end[tf], T + np.arange(1, 21) * np.timedelta64(1, "D")]) for tf in d.arr}
        e = read.D(arr, end, {tf: np.concatenate([v, np.full(20, 9.0)]) for tf, v in d.X["atr"].items()}); e.off = {}
        assert S.pivot_lines(e, T, sg) == one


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


def test_k57_uses_k10_walls():
    """K10 が壁にする日足の山谷が利確の所にあれば、K57 も線として見る。1pip以内は1本。越えられた物は印と記録の列。"""
    for sg in (1, -1):
        px = 100.45 if sg > 0 else 99.55
        bar = (100, px, 99.9, 100) if sg > 0 else (100, 100.1, px, 100)
        cross = (100, px + .1, 99.9, px + .05) if sg > 0 else (100, 100.1, px - .1, px - .05)
        for extra, crossed in (({}, False), ({("D", 1150): cross}, True)):
            d, T = flat(atr=dict(H4=.4), bars={("D", 1100): bar, **extra})
            assert any(abs(p - px) < 1e-9 for p, _ in S.dw_levels(d, T))
            x = base(d=d, sg=sg, E=100 + sg * .2, S=100 + sg * .1, TP=px)
            x["dwl"] = S.dw_lines(d, T)
            x["sr"] = S.supports(x, [])
            line = [m for m in x["sr"] if abs(m["px"] - px) < 1e-9]
            assert len(line) == 1 and line[0].get("crossed", False) == crossed and ("(一度越えられた)" in line[0]["name"]) == crossed
            a, why = S.k57(x)
            assert a == OK and "日足の山谷" in why
            own = dict(x, sr=[m for m in x["sr"] if not m.get("crossed")])
            assert (S.k57(own)[0] != OK) == crossed
    near = dict(px=100.455, name="日足の山", broken=False, unconf=False)       # 0.5pip違いは 1本にまとめる
    d, T = flat(bars={("D", 1100): (100, 100.45, 99.9, 100)})
    x = base(d=d); x["dwl"] = S.dw_lines(d, T)
    got = [m for m in S.supports(x, [near]) if abs(m["px"] - 100.45) <= .01]
    assert [m["name"] for m in got] == ["日足の山"]
    got = [m for m in S.supports(x, [dict(near, broken=True)]) if abs(m["px"] - 100.45) <= .01]
    assert [m["name"] for m in got] == ["日足の山谷"]                          # 越えられた4時間足の物は入れず、日足の方が残る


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
