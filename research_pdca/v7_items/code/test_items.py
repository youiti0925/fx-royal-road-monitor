"""実験。観測専用 / READY通知不可 / 売買未使用。14項目の試験。勝ち負けは計算しない。
python -B test_items.py                 作り物: 項目ごとに○になる場合と×になる場合、K20
python -B test_items.py real DIR [秒]   実データ: 後の足を消しても(=足しても)答えと文が変わらないか。131の時刻(何回か呼んで続きから)
python -B test_items.py star DIR [秒]   実データ: 絵が ☆ を描く足 = 表(items2_131.csv)の K40 の足か(D47)。固定した線の絵(review5)は after_break_frozen.csv と。右の文の折り方も見る"""
import pickle
import re
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
import importlib.util                                        # noqa: E402
# 前の作りにも items.py があるので、名前を変えて読み込む
_sp = importlib.util.spec_from_file_location("v7items", Path(__file__).resolve().parent / "items.py")
I = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(I)
read, np, pd, v6h, OK, NG, WAIT, UNK, NA = I.read, I.np, I.pd, I.v6h, I.OK, I.NG, I.WAIT, I.UNK, I.NA

N = 60
HERE = Path(__file__).resolve().parents[1]
END = np.datetime64("2030-01-01T00:00", "ns") + np.arange(1, N + 1) * np.timedelta64(5, "m")
T = END[-1]


def data(h=None, l=None, c=None, piv_h=(), piv_l=(), atr=0.2):
    h = np.full(N, 101.0) if h is None else h; l = np.full(N, 99.0) if l is None else l; c = np.full(N, 100.0) if c is None else c
    d = read.D({t: (c.copy(), h, l, c) for t in read.TFS}, {t: END for t in read.TFS}, {t: np.full(N, atr) for t in ("H4", "H1", "M15", "M5")})
    d.off = {}
    for t in read.TFS: d.memo[("v7piv", t)] = (set(piv_h), set(piv_l))
    return d


def entry(ln, state="抜けていない", brk=None, born=N, win=60, pat=1):
    return dict(ln=ln, born=born, N=win, a_t=str(END[ln[0]])[:16], b_t=str(END[ln[2]])[:16], state=state, brk_no=int(bool(brk)),
                brk_t="" if brk is None else str(END[brk])[:16], pat=pat,
                dec_t="" if brk is None else str(END[brk - 1])[:16])   # 0.3ATRに届いた足を1本前に置く = 確かめた足が brk


def reading(**kw):
    R = dict(T=str(T)[:19], close_px=100.0, view={t: 1 for t in read.TFS}, shape={t: 1 for t in read.TFS},
             view_deep={t: 0 for t in read.TFS}, view_deep_pct={t: 0.0 for t in read.TFS},
             pull_low=dict(found=1, px=99.5, t="x", broken=0), rally_high=dict(found=1, px=100.5, t="x", broken=0),
             levels=[], slant={t: dict(upper=[], lower=[]) for t in ("M15", "M5")},
             pattern={t: dict(name="なし") for t in ("M15", "M5")}, neck={t: dict(tops=dict(name="なし"), bottoms=dict(name="なし")) for t in ("M15", "M5")})
    R.update(kw); return R


def x(R=None, d=None, sg=1):
    return dict(R=R or reading(), d=d or data(), tf="M5", sg=sg)


def level(px=99.8, **kw):
    q = dict(px=px, tf="H1", bar_t="x", f1_upper=1, f2_touch3=1, f3_round=1, f4_breaks_lt3=1, stops=3, round_pips=10.0, breaks=1, role=0, dist_pips=20.0)
    q.update(kw); return q


def upper(line_entry, **kw):
    return reading(slant=dict(M5=dict(upper=[line_entry], lower=[]), M15=dict(upper=[], lower=[])), **kw)


# 上の線の作り物: 足10の高値105を一番外に、傾き-0.02で20・30に触れ、足40が終わり
SL = -0.02
H = np.full(N, 101.0)
for i in (10, 20, 30, 40): H[i] = 105.0 + SL * (i - 10)
LN = (10, 105.0, 40, SL, [20, 30])


def line_data(c=None, h=H, piv=(10, 20, 30, 40), **kw):
    return data(h=h, c=c, piv_h=piv, **kw)


def cases():
    yield "K07", OK, x()
    yield "K07", NG, x(reading(view=dict(D=1, H4=1, H1=1)))
    yield "K08", OK, x()
    yield "K08", NG, x(sg=-1)
    yield "K08", OK, x(reading(view=dict(W=1, D=0, H4=1, H1=1, M15=1, M5=1), shape=dict(W=0, D=-1, H4=1, H1=0, M15=0, M5=0)))   # 日足が様子見→4時間足
    piv = data(piv_h=(10, 20), piv_l=(15, 25))
    yield "K13", OK, x(d=piv)
    yield "K13", UNK, x(d=data(piv_h=(10,), piv_l=(15,)))
    yield "K14", OK, x()
    yield "K14", NG, x(reading(pull_low=dict(found=1, px=99.5, t="x", broken=1)))
    yield "K14", UNK, x(reading(pull_low=dict(found=0)))
    yield "K15", OK, x()
    yield "K15", NG, x(sg=-1)
    yield "K15", NG, x(reading(view={t: 0 for t in read.TFS}))
    yield "K17", OK, x(upper(entry(LN)), line_data())
    far = H.copy(); far[45] = 106.0
    yield "K17", NG, x(upper(entry(LN)), line_data(h=far, piv=(10, 20, 30, 40, 45)))
    yield "K18", OK, x(upper(entry(LN)), line_data())
    # 一番外(足10)の山は別の急な線(10-35)を持ち、場面の線は足20始まりで緩い
    st = np.full(N, 101.0); st[10] = 106.0; st[35] = 106.0 - .08 * 25
    for i in (18, 26): st[i] = 106.0 - .08 * (i - 10)
    yield "K18", NG, x(upper(entry((20, 101.0, 45, -0.001, [30, 38]))), data(h=st, piv_h=(10, 18, 26, 35), c=np.full(N, 90.0)))
    yield "K20", OK, x(upper(entry(LN)), line_data())
    cr = np.full(N, 100.0); cr[25] = 110.0                                     # 両端の間を終値で割る → 足した条件で消える
    yield "K20", NG, x(upper(entry(LN)), line_data(c=cr))
    yield "K22", OK, x(upper(entry(LN)))
    yield "K22", NG, x()
    yield "K23", OK, x(reading(levels=[level()]))
    yield "K23", NG, x(reading(levels=[level(f4_breaks_lt3=0, breaks=5)]))
    yield "K23", UNK, x(reading(levels=[level(px=101.0)]))
    pat = dict(M5=dict(name="対称三角"), M15=dict(name="なし"))
    two = lambda a, b: reading(pattern=pat, slant=dict(M5=dict(upper=[entry(LN, a)], lower=[entry(LN, b)]), M15=dict(upper=[], lower=[])))
    yield "K25", OK, x(two("はっきり抜けた", "抜けていない"))
    yield "K25", NG, x(two("抜けていない", "抜け失敗"))
    yield "K25", NA, x()
    low = np.full(N, 99.0); low[20], low[30] = 98.0, 98.5
    brk = entry(LN, "次の足待ち", brk=50)
    near = H.copy(); near[45] = 105.0 + SL * (49 - 10)
    yield "K27", OK, x(upper(brk), data(h=near, l=low, piv_h=(45,), piv_l=(20, 30)))
    yield "K27", NG, x(upper(brk), data(h=near, l=low[::-1].copy(), piv_h=(45,), piv_l=(29, 39)))
    yield "K27", WAIT, x(upper(entry(LN)))
    yield "K28", OK, x(upper(entry(LN, "はっきり抜けた", brk=50)))
    yield "K28", NG, x(upper(entry(LN, "終値で抜けた", brk=50)))
    yield "K28", WAIT, x(upper(entry(LN, "次の足待ち", brk=N - 1)))
    yield "K28", WAIT, x(upper(entry(LN)))
    yield "K38", OK, x(reading(pattern=dict(M5=dict(name="上昇三角"), M15=dict(name="なし"))))
    yield "K38", NG, x(reading(pattern=dict(M5=dict(name=read.NO_NAME), M15=dict(name="なし"))))


def wv(sg=1, depth=.55, ok=1):
    return dict(dir=sg, ok=ok, start_px=99.0, start_t="s", end_px=101.0, end_t=str(END[-1])[:16], depth=depth, band_lo_px=99.76, band_hi_px=100.0)


def neck(name="二つの底", kind="成立", a=99.0, b=99.05, px=99.9):
    return dict(name=name, kind=kind, neck_px=px, a_px=a, b_px=b, a_t="a", b_t="b")


def role(px=99.9, state="成立", dist=10.0):
    return level(px=px, role=1, role_state=state, role_marks=["m1", "m2"], role_brk_t="brk", conf_t="c" if state == "成立" else "", beyond_pips=0.0, dist_pips=dist)


def two_(R=None, d=None, sg=1, wave=None, necks=None, **kw):
    R = R or reading(**kw); no = dict(name="なし")
    R["wave"] = dict(H4=wave or wv(), H1=wave or wv())
    R["neck"] = {t: dict(tops=no, bottoms=necks or no) for t in ("M15", "M5")}
    return x(R, d, sg)


def bars(rows, atr=0.2, **kw):
    """最後の数本の5分足(と15分足)を (o,h,l,c) で決める。前は 100 の小さい足。"""
    o, h, l, c = np.full(N, 100.0), np.full(N, 100.02), np.full(N, 99.98), np.full(N, 100.0)
    for j, (a, b, e, f) in rows.items(): o[j], h[j], l[j], c[j] = a, b, e, f
    d = data(atr=atr, **kw)
    d.arr["M5"] = (o, h, l, c); d.arr["M15"] = (o, h, l, c); d.X["atr"]["M5"] = np.full(N, atr); d.X["atr"]["M15"] = np.full(N, atr)
    return d


def cases2():
    FLAT = (10, 100.0, 40, 0.0, [20, 30])
    big = (99.95, 100.31, 99.94, 100.3)                       # 陽線 実体0.35(ATR0.2の1.75倍)
    small = (100.0, 100.01, 99.99, 100.0)
    bear = (100.3, 100.31, 99.94, 99.95)
    yield "K31", OK, two_()
    yield "K31", NG, two_(wave=wv(depth=.3))
    yield "K31", NG, two_(wave=wv(sg=-1))
    yield "K31", UNK, two_(wave=wv(ok=0))
    yield "K33", OK, two_(necks=neck())
    yield "K33", WAIT, two_(necks=neck(kind="候補"))
    yield "K33", NG, two_()
    yield "K34", OK, two_(necks=neck(a=99.0, b=99.05))
    yield "K34", NG, two_(necks=neck(a=99.0, b=99.3))
    yield "K34", NA, two_()
    yield "K36", OK, two_(levels=[role()])
    yield "K36", WAIT, two_(levels=[role(state="候補")])
    yield "K36", NG, two_()
    yield "K36", NG, two_(levels=[role(dist=30.0)])
    yield "K30", OK, two_(necks=neck(), levels=[role()])
    yield "K30", NG, two_(wave=wv(depth=.1), necks=neck())
    yield "K29", OK, two_(necks=neck(), levels=[role()])
    yield "K29", NG, two_(necks=neck())
    broke = entry(FLAT, "抜けた後に線へ戻った", brk=50)
    yield "K24", OK, two_(upper(broke), bars({50: (99.99, 100.21, 99.98, 100.2), 51: (100.2, 100.22, 100.15, 100.2), 52: (100.2, 100.26, 100.0, 100.25)}))
    yield "K24", NG, two_(upper(broke), bars({50: (99.99, 100.21, 99.98, 100.2), 51: (100.2, 100.22, 100.15, 100.2), 52: (100.2, 100.21, 100.02, 100.03),
                                              **{j: (100.03, 100.04, 100.02, 100.03) for j in range(53, N)}}))
    yield "K24", WAIT, two_(upper(entry(FLAT, "次の足待ち", brk=N - 1)), bars({N - 1: (99.99, 100.21, 99.98, 100.2)}))
    yield "K40", OK, two_(upper(entry(FLAT)), bars({N - 1: big}))
    yield "K40", NG, two_(upper(entry(FLAT)), bars({N - 1: bear}))
    yield "K41", OK, two_(d=bars({N - 1: big}))
    yield "K41", NG, two_(d=bars({N - 2: (99.9, 100.1, 99.9, 100.1), N - 1: (100.1, 100.16, 100.08, 100.13)}))
    yield "K42", OK, two_(d=bars({N - 1: big}))
    yield "K42", NG, two_(d=bars({N - 1: small}))
    yield "K42", NG, two_(d=bars({N - 1: (100.0, 100.9, 99.99, 100.25)}))   # 逆向きの長いひげ
    back = entry(FLAT, "戻って返した", brk=50); back["back_t"] = str(END[53])[:16]; back["touch_t"] = str(END[52])[:16]
    good = {50: (99.99, 100.1, 99.98, 100.08), 51: (100.08, 100.1, 100.06, 100.08), 52: (100.06, 100.07, 99.99, 100.02), 53: (100.02, 100.15, 100.02, 100.14)}
    yield "K43", OK, two_(upper(back), bars(good))
    deep = dict(good); deep[51] = (100.08, 100.6, 100.06, 100.5)
    yield "K43", OK, two_(upper(back), bars(deep))           # 深くても、戻って返せば○(理想は×)
    yield "K43", WAIT, two_(upper(entry(FLAT, "はっきり抜けた", brk=50)))
    yield "K43", NG, two_(upper(entry(FLAT, "抜け失敗", brk=50)))


def neck_data(closes, sg):
    """D30 の作り物: 山(sg=+1)か底(sg=-1)を足20・30に置き、その後の終値を closes で決める。100を中心に下げた形を上下反転する。"""
    o = np.full(N, 100.0); h = np.full(N, 100.1); l = np.full(N, 99.9); c = np.full(N, 100.0)
    h[20], h[30] = 101.0, 101.0; l[25] = 99.5                  # 山101.0が2つ、首99.5
    for j, v in closes.items(): c[j] = v; h[j] = max(h[j], v); l[j] = min(l[j], v)
    if sg < 0: o, h, l, c = 200 - o, 200 - l, 200 - h, 200 - c
    d = data(piv_h=(20, 30) if sg > 0 else (), piv_l=() if sg > 0 else (20, 30))
    for t in read.TFS: d.arr[t] = (o, h, l, c)
    d.arr["M5"] = (o, h, l, c)
    return d


def test_d30():
    for sg, key, mark in ((1, "tops", "(山を超えた)"), (-1, "bottoms", "(底を割った)")):
        got = lambda cl: read.necks(neck_data(cl, sg), T, "M5")[key]
        assert got({})["name"] != "なし" and got({})["kind"] == "候補"
        assert got({40: 101.009})["name"] != "なし"                              # 1pip以内は越えた事にしない
        assert got({40: 101.05})["name"] == "なし"                               # 首を抜ける前に越えた → 取り消し
        a = got({35: 99.4}); assert a["kind"] == "成立" and not a["broke"]
        b = got({35: 99.4, 40: 101.05}); assert b["kind"] == "成立" and b["broke"] and b["name"].endswith(mark) and b["state"] == "抜け失敗"
        assert I._neck_answer(two_(necks=b, sg=-sg))[0] == NG


def test_wave_a():
    """K31_A: A は端より前の一番新しい確定した逆側の山谷から。B の答えは変えない。"""
    for sg in (1, -1):
        h = np.full(N, 102.0); l = np.full(N, 101.8); c = np.full(N, 101.9)
        l[10], l[30], h[50], l[55] = 98.0, 100.0, 103.0, 101.4
        o = c.copy()
        if sg < 0: o, h, l, c = 200 - o, 200 - l, 200 - h, 200 - c
        px = lambda v: v if sg > 0 else 200 - v
        w = dict(dir=sg, ok=1, start_px=px(98.0), start_t=str(END[10])[:16], end_px=px(103.0), end_t=str(END[50])[:16], depth=.32,
                 band_lo_px=min(px(100.5), px(99.91)), band_hi_px=max(px(100.5), px(99.91)))
        def ctx(*piv):
            d = data(piv_h=() if sg > 0 else piv, piv_l=piv if sg > 0 else ())
            for t in read.TFS: d.arr[t] = (o, h, l, c)
            return two_(d=d, sg=sg, wave=w)
        a = I.wave_a(ctx(10, 30, 57))                                # 57 はまだ確定していない
        assert not a["same"] and a["start_px"] == px(100.0) and abs(a["depth"] - .533) < 1e-9, a
        assert I.k31(ctx(10, 30))[0] == NG and I.k31_a(ctx(10, 30))[0] == OK
        assert I.wave_a(ctx(10))["same"] and I.wave_a(ctx())["same"] and I.k31_a(ctx(10))[0] == NG


def test_big_wave_and_pull():
    """大きい波 = 流れの向きの一番先と、そこから前 250 本の一番外。押し安値は山の足の中の安値も1分足の順で数える。上下反転で同じ。"""
    n = 300; E = np.datetime64("2030-01-01T00:00", "ns") + np.arange(1, n + 1) * np.timedelta64(5, "m")
    E1 = np.datetime64("2030-01-01T00:00", "ns") + np.arange(1, 5 * n + 1) * np.timedelta64(1, "m")
    h = np.full(n, 100.5); l = np.full(n, 100.0); c = np.full(n, 100.2); o = c.copy()
    l[20] = 90.0; l[60] = 95.0; h[290] = 110.0; l[295] = 105.0
    h1, l1 = np.repeat(h, 5), np.repeat(l, 5); o1, c1 = np.repeat(o, 5), np.repeat(c, 5)
    h1[:] = 100.3; l1[:] = 100.1
    for j in range(n): h1[5 * j + 1], l1[5 * j + 3] = h[j], l[j]                       # 高値が先、安値が後
    for sg in (1, -1):
        m = lambda a, b, cc, dd: (a, b, cc, dd) if sg > 0 else (200 - a, 200 - cc, 200 - b, 200 - dd)
        d = read.D({t: m(o, h, l, c) for t in read.TFS}, {t: E for t in read.TFS}, {})
        d.arr["M1"] = m(o1, h1, l1, c1); d.end["M1"] = E1
        S = np.full(n, sg); G = np.full(n, 30); d.memo[("flow", "H4")] = (S, G)
        real = read.flow_series; read.flow_series = lambda dd, tf: (S, G)
        try: w = read.wave_big(d, "H4", E[-1])
        finally: read.flow_series = real
        px = lambda v: v if sg > 0 else 200 - v
        assert w["end_px"] == px(110.0) and w["start_px"] == px(95.0) and w["dir"] == sg, w   # 足20(90)は250本より前
        piv = [(100, 120), ()]
        h2, l2 = h.copy(), l.copy(); h2[100], h2[120] = 101.0, 102.0; l2[100] = 99.0; l2[110] = 99.5
        for first, want in ((False, 99.0), (True, 99.5)):                                # 山の足100の安値が高値より後/前
            h1b, l1b = np.full(5 * n, 100.3), np.full(5 * n, 100.1)
            for j in range(n): h1b[5 * j + (3 if first else 1)], l1b[5 * j + (1 if first else 3)] = h2[j], l2[j]
            d = read.D({t: m(o, h2, l2, c) for t in read.TFS}, {t: E for t in read.TFS}, {})
            d.arr["M1"] = m(o1, h1b, l1b, c1); d.end["M1"] = E1
            realp = read.pivots; read.pivots = lambda dd, tf: (set(piv[0]), set()) if sg > 0 else (set(), set(piv[0]))
            try: q = read.pull(d, E[130], sg)
            finally: read.pivots = realp
            assert abs(q["px"] - px(want)) < 1e-9, (sg, first, q)


def test_void():
    """波の端の後、終値が78.6%より深い → 失効で K31 は ×(ひげだけなら失効でない)。上下反転で同じ。"""
    for sg in (1, -1):
        for close, low, dead in ((99.0, 98.9, True), (101.0, 98.9, False), (99.0715, 99.0, False)):
            h = np.full(N, 102.0); l = np.full(N, 101.8); c = np.full(N, 101.9)
            l[10], h[50], c[55], l[55] = 98.0, 103.0, close, low
            o = c.copy()
            if sg < 0: o, h, l, c = 200 - o, 200 - l, 200 - h, 200 - c
            px = lambda v: v if sg > 0 else 200 - v
            w = dict(dir=sg, ok=1, start_px=px(98.0), start_t=str(END[10])[:16], end_px=px(103.0), end_t=str(END[50])[:16], depth=.82,
                     band_lo_px=min(px(100.5), px(99.91)), band_hi_px=max(px(100.5), px(99.91)))
            d = data()
            for t in read.TFS: d.arr[t] = (o, h, l, c)
            x = two_(d=d, sg=sg, wave=w); v = I.void_at(x, w, "H4")
            assert (v is not None) == dead, (sg, close, v)
            a, t = I.k31(x); assert a == (NG if dead else OK) and ("失効" in t) == dead, (a, t)


def test_round3b():
    """K24: 終値が帯の外へ出れば離れた(ひげは帯に残ってよい)。K43: 深さは場面の足のATR。返した足の窓。"""
    FLAT = (10, 100.0, 40, 0.0, [20, 30])
    broke = entry(FLAT, "抜けた後に線へ戻った", brk=50)
    y = two_(upper(broke), bars({50: (99.99, 100.21, 99.98, 100.2), **{j: (100.2, 100.21, 100.02, 100.03) for j in range(51, N)}}))
    a, why = I.k24(y); assert a != WAIT and "に戻っ" in why and why.endswith("確かめた足から 1 本後") and I.k24_return(y) == (50, 51), (a, why)
    back = entry(FLAT, "戻って返した", brk=50); back["back_t"] = str(END[53])[:16]; back["touch_t"] = str(END[52])[:16]
    good = {50: (99.99, 100.1, 99.98, 100.08), 51: (100.08, 100.1, 100.06, 100.08), 52: (100.06, 100.07, 99.99, 100.02), 53: (100.02, 100.15, 100.02, 100.14)}
    y = two_(upper(back), bars(good)); assert I.k43_back(y)["gap_pips"] is None and "窓" not in I.k43(y)[1]
    deep = dict(good); deep[51] = (100.08, 100.6, 100.06, 100.5)
    y = two_(upper(back), bars(deep)); b = I.k43_back(y); assert I.k43(y)[0] == OK and I.k43_cols(y)["K43_ideal"] == NG and I.k43_old(y) == NG
    y = two_(upper(back), bars({**deep, 53: (100.02, 100.31, 100.02, 100.3)})); b = I.k43_back(y)   # 帯が 5 倍でも外で終わる足
    y["d"].X["atr"]["M15"] = np.full(N, 1.0); y["tf"] = "M15"; y["R"]["slant"]["M15"] = y["R"]["slant"]["M5"]
    b2 = I.k43_back(y); assert abs(b2["depth"] - b["depth"] * .2) < 1e-9 and b2["depth_m5atr"] == b["depth_m5atr"] and I.k43_cols(y)["K43_ideal"] == OK, (b, b2)
    gap = dict(good); gap[53] = (100.4, 100.45, 100.35, 100.42)
    y = two_(upper(back), bars(gap)); assert I.k43_back(y)["gap_pips"] == 38.0 and "窓 38.0 pips" in I.k43(y)[1]


def test_d35_d36():
    """K40: 足の端の離れ(0・離れた・抜けた足)。K14 の割った足。型なしの線の呼び名。"""
    FLAT = (10, 100.0, 40, 0.0, [20, 30])
    def mk(row, e=None):
        y = two_(upper(e or entry(FLAT)), bars({N - 1: row}), wave=wv(ok=0)); return y, I.k40(y), I.k40_mark(y)
    y, a, m = mk((99.96, 100.31, 99.96, 100.3))                  # 安値が帯(±0.05)の中
    assert a[0] == OK and m["gap"] == 0 and m["is_break"] == 0 and "帯から 0.0 pips" in a[1] and "抜けた足そのもの" not in a[1], (a, m)
    y, a, m = mk((99.8, 100.31, 99.75, 100.3))                   # 安値が帯の下端99.95から20pips
    assert a[0] == OK and abs(m["gap"] - .2) < 1e-9 and abs(m["atr"] - 1) < 1e-9 and "帯から 20.0 pips(ATR の 1.0 倍)" in a[1], (a, m)
    y, a, m = mk((99.96, 100.31, 99.96, 100.3), entry(FLAT, "はっきり抜けた", brk=N - 1))
    assert a[0] == NG and m is None and "数えない" in a[1] and I.k40(y, old=True)[0] == OK, (a, m)   # 抜けた足は反転の足に数えない
    y, a, m = mk((100.3, 100.31, 99.94, 99.95)); assert a[0] == NG and m is None and "pips" not in a[1]
    c_ = np.full(N, 100.0); c_[30] = c_[40] = 99.0
    R = reading(pull_low=dict(found=1, px=99.5, t=str(END[10])[:16], broken=1))
    assert I.k14_break(x(R, data(c=c_))) == (str(END[30])[:16], 99.0) and I.k14_break(x()) is None
    e = entry(LN, pat=1)
    R = upper(e, pattern=dict(M5=dict(name=read.NO_NAME), M15=dict(name="なし"))); assert I.scene_line(x(R))[1] == "線"
    assert I.scene_line(x(upper(e)))[1] == "型の線" and I.scene_line(x(upper(entry(LN, pat=0))))[1] == "斜めの線"


def test_d37_to_d40():
    """形の崩れ(終値・ひげ・1pip・下向き・後の足)、K41 の向き、波の範囲の切れ。"""
    def mk(sg, last, k=55, extra=None):
        o = np.full(N, 100.0); h = np.full(N, 100.5); l = np.full(N, 99.5); c = np.full(N, 100.0)
        h[10], h[30] = 101.0, 102.0; l[20], l[40] = 98.0, 99.0                 # 山切り上げ・谷切り上げ(最後の谷99.0)
        lo, cl = last; l[k], c[k] = lo, cl
        if extra is not None: l[extra] = c[extra] = 90.0
        if sg < 0: o, h, l, c = 200 - o, 200 - l, 200 - h, 200 - c
        d = data(piv_h=(10, 30) if sg > 0 else (20, 40), piv_l=(20, 40) if sg > 0 else (10, 30))
        for t in read.TFS: d.arr[t] = (o, h, l, c)
        return d
    for sg in (1, -1):
        px = 99.0 if sg > 0 else 101.0
        got = read.shape_info(mk(sg, (98.5, 98.8)), T, "H4"); assert got == (0, dict(px=px, dir=sg, t=str(END[55])[:16])), (sg, got)
        assert read.shape(mk(sg, (98.5, 99.4)), T, "H4") == sg                  # ひげだけ
        assert read.shape(mk(sg, (98.9, 98.99)), T, "H4") == sg                 # 1pip 以内
        early = read.shape_info(mk(sg, (99.5, 100.0), extra=58), END[50], "H4"); assert early == (sg, None), early   # T より後は見ない
    assert I.same_side(["長い下ヒゲ"], -1) == 0 and I.same_side(["長い上ヒゲ"], 1) == 0 and I.same_side(["下ヒゲピンバー"], 1) == 1
    assert I.same_side(["はらみ足"], 1) == "" and I.same_side(["陽の包み足", "長い上ヒゲ"], 1) == 1
    w = dict(dir=1, ok=1, start_px=99.0, start_t="s", have=100)
    R = dict(wave=dict(H4=w), wave_wide=dict(H4={500: dict(w), 1000: dict(w, start_px=98.995)})); assert read.wave_cut(R, "H4") == 0
    R["wave_wide"]["H4"][1000] = dict(w, start_px=98.0); assert read.wave_cut(R, "H4") == 1


def test_d41_d44():
    """K27: 線の端だけが近くにある→除くと0個。K23 の採点は4条件それぞれ境目の上下。"""
    UP = np.array([100.0])
    f = lambda px=100.2, stops=3, breaks=2, up=UP, w=.3: I.flags4(px, up, w, stops, breaks)
    assert f() == (True, True, True, True)
    assert f(w=.2)[0] is True and f(w=.19)[0] is False and f(up=np.array([]))[0] is False
    assert f(stops=2)[1] is False and f(stops=3)[1] is True
    assert f(px=100.2)[2] is True and f(px=100.201)[2] is False and f(px=99.8)[2] is True and f(px=99.799)[2] is False
    assert f(breaks=2)[3] is True and f(breaks=3)[3] is False
    low_ = np.full(N, 99.0); low_[20], low_[30] = 98.0, 98.5
    hh = H.copy(); hh[45] = 105.0 + SL * (50 - 10)
    for touches, want in (([], (1, 0)), ([45], (1, 0))):
        e = entry(LN, "次の足待ち", brk=50); a, v, b, sl, _ = e["ln"]
        e["ln"] = (45, float(v6h.at(e["ln"], 45)), b, sl, []) if not touches else (a, v, b, sl, [45])
        ctx = x(upper(e), data(h=hh, l=low_, piv_h=(45,), piv_l=(20, 30)))
        lv_at = float(v6h.at(e["ln"], 50)); ctx["d"].arr["M5"][1][45] = lv_at
        for t_ in read.TFS: ctx["d"].arr[t_][1][45] = lv_at
        assert I.k27_counts(ctx) == want, (touches, I.k27_counts(ctx))
        assert "(線の触れた点を除くと 0 個)" in I.k27(ctx)[1]
    e = entry(LN, "次の足待ち", brk=50); ctx = x(upper(e), data(h=hh, l=low_, piv_h=(45,), piv_l=(20, 30)))
    for t_ in read.TFS: ctx["d"].arr[t_][1][45] = float(v6h.at(e["ln"], 50))
    assert I.k27_counts(ctx) == (1, 1), I.k27_counts(ctx)                # 線に使っていない山は残る


def test_d45():
    """K24 の離れ: 帯の外に出た後、戻る前までの終値の一番遠い幅と本数。"""
    FLAT = (10, 100.0, 40, 0.0, [20, 30]); broke = entry(FLAT, "はっきり抜けた", brk=50)
    y = two_(upper(broke), bars({50: (99.99, 100.21, 99.98, 100.2), 51: (100.2, 100.42, 100.15, 100.4), 52: (100.4, 100.41, 100.0, 100.25)}))
    for j in range(53, N): y["d"].arr["M5"][1][j] = y["d"].arr["M5"][2][j] = y["d"].arr["M5"][3][j] = 100.3
    a = I.k24_away(y); assert a == dict(pips=40.0, atr=2.0, bars=2), a
    assert "ATR の 2.00 倍" in I.k24(y)[1]


def test_k43_k24_source():
    """深さ3ATRで戻って返す → K43 ○・理想 ×。確かめる前に帯へかかるだけ → K24 まだ。"""
    FLAT = (10, 100.0, 40, 0.0, [20, 30])
    back = entry(FLAT, "戻って返した", brk=50); back["back_t"] = str(END[53])[:16]; back["touch_t"] = str(END[52])[:16]
    rows = {50: (99.99, 100.1, 99.98, 100.08), 51: (100.08, 100.6, 100.06, 100.5), 52: (100.06, 100.07, 99.99, 100.02), 53: (100.02, 100.15, 100.02, 100.14)}
    y = two_(upper(back), bars(rows)); b = I.k43_back(y)
    assert abs(b["depth"] - 3.0) < .1 and I.k43(y)[0] == OK and I.k43_cols(y)["K43_ideal"] == NG, (b, I.k43(y))
    touch = {50: (99.99, 100.21, 99.98, 100.2), 51: (100.2, 100.22, 100.0, 100.2)}
    for st in ("次の足待ち", "終値で抜けた"):
        y = two_(upper(entry(FLAT, st, brk=50)), bars({**touch, **{j: (100.2, 100.22, 100.15, 100.2) for j in range(52, N)}}))
        assert I.k24(y)[0] == WAIT and I.confirm_bar(y) is None, (st, I.k24(y))
    e = entry(FLAT, "はっきり抜けた", brk=50); e["dec_t"] = str(END[50])[:16]               # 確かめた足 = 51。帯にかかるのは 51 だけ
    y = two_(upper(e), bars({**touch, **{j: (100.2, 100.22, 100.15, 100.2) for j in range(52, N)}}))
    assert I.confirm_bar(y) == 51 and I.k24(y)[0] == WAIT and I.k24_return(y, old=True) == (50, 51), I.k24(y)
    assert I.break_bars(y) == {50, 51}


def test_k43_colour():
    """逆の色の足で帯の外へ出ただけ → 返した足にしない(まだ)。次の入る向きの足で ○。"""
    FLAT = (10, 100.0, 40, 0.0, [20, 30])
    e = entry(FLAT, "戻って返した", brk=50); e["touch_t"] = str(END[52])[:16]; e["back_t"] = str(END[53])[:16]
    base = {50: (99.99, 100.1, 99.98, 100.08), 51: (100.08, 100.6, 100.06, 100.5), 52: (100.06, 100.07, 99.99, 100.02),
            53: (100.2, 100.21, 100.1, 100.14)}                      # 53: 直前の高値と帯を終値で越えるが陰線
    flat = {j: (100.14, 100.15, 100.12, 100.14) for j in range(54, N)}
    y = two_(upper(e), bars({**base, **flat}))
    assert I.k43(y)[0] == WAIT and I.k43_old2(y) == OK and I.k43_cols(y)["K43_ideal"] == "", I.k43(y)
    y = two_(upper(e), bars({**base, **flat, 54: (100.14, 100.3, 100.12, 100.28)}))
    f, _ = I.scene_line(y); q = I.k43_cols(y)
    assert I.k43(y)[0] == OK and f["back_t"] == str(END[54])[:16] and q["K43_pierce_pips"] == 1.0 and q["K43_cross_count"] == 0 and q["K43_bounce_pips"] == 23.0, (I.k43(y), q)


def test_rev_bars():
    """D48: 反転の足の候補。戻りなし=今の2本。戻りあり=戻った足から今まで。15分足は戻った足以降に閉じた物。抜けた足は除く。"""
    FLAT = (10, 100.0, 40, 0.0, [20, 30])
    e = entry(FLAT, "戻って返した", brk=50)
    big = (99.95, 100.31, 99.94, 100.3); flat = (100.2, 100.22, 100.15, 100.2)
    base = {50: (99.99, 100.21, 99.98, 100.2), 51: flat}
    mins = lambda y: [(m, int(np.searchsorted(END, t, "left"))) for t, m, _n, _k in I.rev_bars(y)]
    # 戻りなし: 今の5分足と最後の15分足だけ(前の足の反転は見ない)
    high = (100.3, 100.66, 100.29, 100.65)                                       # 帯に届かない陽線
    y = two_(upper(e), bars({**base, **{j: flat for j in range(52, N)}, N - 5: high, N - 1: high}))
    assert I.k24_return(y)[1] is None and mins(y) == [(5, N - 1), (15, N - 1)], (I.k24_return(y), mins(y))
    # 戻りあり(足52): 戻った足から今までの全部。戻る前の足は入らない
    after = {52: (100.2, 100.26, 100.0, 100.25), **{j: flat for j in range(53, N)}, 55: big}
    y = two_(upper(e), bars({**base, **after}))
    assert I.k24_return(y)[1] == 52 and (5, 55) in mins(y) and (15, 55) in mins(y) and min(j for _m, j in mins(y)) >= 52, (I.k24_return(y), mins(y))
    assert I.k24(y)[0] == OK and I.k40(y)[0] == OK and I.k40_star(y)["t"] and I.k41(y)[1].count("K40 が選んだ") == 1, (I.k24(y), I.k40(y))
    assert I.k40_old2(y) == NG, I.k40(y)
    # 15分足だけに反転の足がある → K24 も K40 も○(作り物: 5分足は小さい足、15分足だけ大きい足)
    d = bars({**base, 52: (100.2, 100.21, 100.02, 100.03), **{j: flat for j in range(53, N)}})
    o, h, l, c = (a.copy() for a in d.arr["M5"]); o[55], h[55], l[55], c[55] = big; d.arr["M15"] = (o, h, l, c)
    y = two_(upper(e), d)
    assert mins(y) == [(15, 55)] and I.k24(y)[0] == OK and "15分足で反転の足" in I.k24(y)[1] and I.k24(y, prev=True)[0] == NG, (mins(y), I.k24(y))
    assert I.k40(y)[0] == OK and I.k40_star(y)["tf"] == "15分足" and I.k41(y)[1].startswith("15分足"), (I.k40(y), I.k41(y))
    assert I.k41_bar(y)[0] == "15分足" and I.same_side(I.k41_bar(y)[1]["names"], 1) == 1 and I.same_side(I._last5(y)["names"], 1) != 1, I.k41_bar(y)      # 列も K41 と同じ足
    # 抜けた足・確かめた足(49・50)は入らない。帯の外の反転だけなら K24○・K40×で理由が出る
    far = (100.6, 101.01, 100.59, 101.0)
    y = two_(upper(e), bars({49: big, 50: big, 51: flat, 52: (100.2, 100.21, 100.02, 100.03), **{j: flat for j in range(53, N)}, 55: far}), wave=wv(ok=0))
    assert I.break_bars(y) == {49, 50} and all(j >= 52 for _m, j in mins(y)) and I.k24(y)[0] == OK and I.k40(y)[0] == NG and "は帯の外" in I.k40(y)[1] and I.k40_star(y) is None, (mins(y), I.k40(y))


def test_wrap():
    """右の文の折り方: 次の行が「。」で始まらない・英数字の語が割れない。"""
    pics = _load("v7items_pics_w", "item_pics.py")
    for s, cut, head in (("幅は8.0pips", 6, "8.0pips"), ("理由はFOMCの前", 5, "FOMC"), ("残り5本あり。次", 6, "り。")):
        k = pics.kinsoku(s, cut); assert s[k:].startswith(head), (s, k)
    assert pics.kinsoku("abcdefgh", 4) == 4                          # 戻せない長い語はそのまま
    assert pics.wrap("あいうえお。かきくけこ", 5) == ["あいうえ", "お。かきく", "けこ"]


def fake():
    bad = 0; seen = {}
    F = {**I.FUNCS, **I.FUNCS2}
    for k, want, ctx in list(cases()) + list(cases2()):
        got, why = F[k](ctx)
        seen.setdefault(k, set()).add(want)
        if got != want: bad += 1
        print(k, "期待", want, "結果", got, "OK" if got == want else f"違う: {why}")
    test_d30()
    test_wave_a()
    test_big_wave_and_pull()
    test_void()
    test_round3b()
    test_d35_d36()
    test_d37_to_d40()
    test_d41_d44()
    test_d45()
    test_k43_k24_source()
    test_rev_bars()
    test_k43_colour()
    test_wrap()
    # D01: 抜けた普通の線と抜けていない型の線 → 抜けた方。同時なら型の線。抜けた線が無ければ今まで通り
    def pick(*es): return I.scene_line(x(reading(slant=dict(M5=dict(upper=list(es), lower=[]), M15=dict(upper=[], lower=[])))))[0]
    quiet = entry(LN, "抜けていない", pat=1); free = entry(LN, "次の足待ち", brk=50, pat=0); both = entry(LN, "次の足待ち", brk=50, pat=1)
    older = entry(LN, "はっきり抜けた", brk=45, pat=1); failed = entry(LN, "抜け失敗", brk=55, pat=0); plain = entry(LN, "抜けていない", pat=0)
    assert pick(quiet, free) is free and pick(free, both) is both and pick(older, free) is free and pick(quiet, failed) is quiet and pick(plain, quiet) is quiet
    assert pick(plain) is plain and pick() is None
    # K23: まとめた後は前側の線だけでも、まとめる前の後ろ側の線を選ぶ
    r = I._level(x(reading(levels=[level(px=100.01)], levels_raw=[level(px=100.01), level(px=99.99)]))); assert r["px"] == 99.99
    # K27: 抜け失敗は×。日足も4時間足も様子見なら(2)は×
    low_ = np.full(N, 99.0); low_[20], low_[30] = 98.0, 98.5
    hh = H.copy(); hh[45] = 105.0 + SL * (50 - 10)
    got = I.k27(x(upper(entry(LN, "抜け失敗", brk=50)), data(h=hh, l=low_, piv_h=(45,), piv_l=(20, 30)))); assert got[0] == NG and "失敗した抜け" in got[1], got
    got = I.k27(x(upper(entry(LN, "次の足待ち", brk=50), view={t: 0 for t in read.TFS}), data(h=hh, l=low_, piv_h=(45,), piv_l=(20, 30))))
    assert got[0] == NG and "(2)上の足と同じ向き=×" in got[1]
    # K28: 状態を決めた足から抜け幅を出す
    e_ = entry(LN, "はっきり抜けた", brk=45); e_.update(dec_t=str(END[50])[:16], reached=1)
    assert f"{str(END[50])[:16]}の抜け幅" in I.k28(x(upper(e_), line_data()))[1]
    assert I.k20(x())[0] == NA                                       # 場面の線も引ける線も無い
    assert I.k20(x(d=line_data()))[0] == OK or I.k20(x(d=line_data()))[0] == UNK
    cr_ = np.full(N, 100.0); cr_[25] = 110.0
    assert I.k20(x(d=line_data(c=cr_)))[0] == NG                     # 場面の線が無くても、足した条件で消えれば×
    assert set(seen) == set(I.ITEMS + I.ITEMS2)
    assert I._pattern_break(x(reading(pattern=dict(M5=dict(name="上昇フラッグ"), M15=dict(name="なし")),
                                      slant=dict(M5=dict(upper=[entry(LN, "はっきり抜けた")], lower=[]), M15=dict(upper=[], lower=[])))))[0] == OK
    for q in I.owner_lines(line_data(), "M5", True, N, 60)[1]: assert q["b"] - q["a"] >= 20 and q["touches"] >= 2
    print("違い", bad); assert bad == 0


def real(folder, budget):
    import test_read
    p = Path(folder) / "real.pkl"; S = I.cached(folder, "real.pkl"); S.pop("_stamp")
    start = time.time(); m1, c = test_read.load(folder)
    full = I.cached(folder)
    assert len(full) - 1 == len(I.scenes()), "先に items.py run"
    for s in I.scenes():
        if s["id"] in S: continue
        cut = pd.Timestamp(s["T"])
        c2 = read.v5.C(m1[m1.t < cut].reset_index(drop=True), cut)
        ctx, A = I.answer(c2, s); got = I.row(s, ctx, A)
        S[s["id"]] = [k for k in got if str(got[k]) != str(full[s["id"]][k])]
        L = ctx["R"]["levels_raw"]
        for q in L[::max(1, len(L) // 6)]:                       # D41: 同じ値段・同じ足なら、採点の関数は読みの旗と同じ
            got4 = I.score4(ctx["d"], I.now64(ctx), q["tf"], q["px"])["f"]
            if got4 != tuple(bool(q[k]) for k in ("f1_upper", "f2_touch3", "f3_round", "f4_breaks_lt3")): S[s["id"]].append("score4")
        if time.time() - start > budget: break
    p.write_bytes(pickle.dumps({**S, "_stamp": I.stamp()}))
    bad = {k: v for k, v in S.items() if v}
    print("後の足の試験", len(S), "/", len(I.scenes()), "違う場面", len(bad), list(bad.items())[:5], flush=True)


def table_bars(why):
    """表の文だけから、K40 の○になれる足(反転の足=○・帯の中・数える)。-> [(足の名前, 'MM-DDTHH:MM')]"""
    head = why.split("。足の端は")[0]
    return [(m[1], m[2]) for part in head.split(" / ") for m in [re.match(r"(5分足|15分足)(\d\d-\d\dT\d\d:\d\d) .*?反転の足=○ 帯の中=(?!×)", part)] if m and "数えない" not in part]


def star(folder, budget):
    import test_read
    pics = _load("v7items_pics", "item_pics.py"); P = pics.I; plt = pics.plt
    ab = _load("v7items_ab", "after_break.py")
    T2 = pd.read_csv(HERE / "tables/items2_131.csv", comment="#", keep_default_na=False).set_index("id")
    FZ = pd.read_csv(HERE / "tables/after_break_frozen.csv", comment="#", keep_default_na=False).set_index("id")
    rv5 = sorted(p.stem[2:-2] for p in (pics.OUT / "review5").glob("J_*_a.png"))
    store = Path(folder) / "star.pkl"; done = pickle.loads(store.read_bytes()) if store.exists() else {}
    start = time.time(); m1, c = test_read.load(folder); S = {s["id"]: s for s in P.scenes()}
    real_mark = pics.mark_time; calls = []
    def spy(p, t, px, text, color, up, marker="o", size=13):
        ok = real_mark(p, t, px, text, color, up, marker, size)
        if marker == "*": calls.append((text, str(np.datetime64(t, "m")), float(px), ok))
        return ok
    pics.mark_time = spy; orig = P.scene_line
    def check(x, A, answer, why, gap):
        bad = []; calls.clear()
        fig = plt.figure(figsize=(26, 16)); fig.canvas.draw(); pics.chart2(fig, x); pics.panel(fig, A, P.ITEMS2, .92)
        src = " ".join([A[k][1] for k in P.ITEMS2] + [f"{k} {pics.NAME[k]} : {A[k][0]}" for k in P.ITEMS2])
        for at_ in (.615, .627):
            lines = [t.get_text().strip() for t in fig.texts if t.get_position()[0] == at_]
            for a, b in zip(lines, lines[1:]):
                if a and b and (b[0] in pics.NO_HEAD or (pics._word(a[-1]) and pics._word(b[0]) and a[-6:] + b[:6] in src)): bad.append(("折り", a[-10:], b[:10]))
        plt.close(fig)
        if A["K40"][0] != answer: bad.append(("答え", A["K40"][0], answer))
        if answer != OK:
            if calls: bad.append(("○でないのに☆", calls))
            return bad, None
        if len(calls) != 1 or not calls[0][3]: return bad + [("☆が1つ描けていない", calls)], None
        text, t, px, _ = calls[0]; bar = (text[len("反転の足"):-len("(K40)")], t[5:])
        if bar not in table_bars(why): bad.append(("足が表と違う", bar, table_bars(why)))
        d = x["d"]; big = bar[0] == "15分足"; j = int(np.searchsorted(d.end["M15" if big else "M5"], np.datetime64(t, "ns"), "left")); k = (P._m15 if big else P._m5)(x, j, j + 1)[0]
        if abs(px - (k["l"] if x["sg"] > 0 else k["h"])) > 1e-9 or str(np.datetime64(k["time"], "m")) != t: bad.append(("端の値段か時刻", px, t))
        m = P.k40_mark(x)
        if gap != "" and abs(m["gap"] * 100 - float(gap)) > .05: bad.append(("離れ", m["gap"], gap))
        return bad, bar
    todo = [(i, 0) for i in S] + [(i, 1) for i in rv5]
    for bid, frozen in todo:
        key = f"{bid}_a" if frozen else bid
        if key in done: continue
        s = S[bid]
        if not frozen:
            x, A = P.answer(c, s); why = T2.K40_why[bid]; g = re.search(r"足の端は帯から ([\d.]+) pips", why)
            done[key] = check(x, A, T2.K40[bid], why, g[1] if g else "")
        else:
            r = FZ.loc[bid]; ab.HOLD.clear(); F = ab.Frozen(c, s); _, e = F.at(int(r.bars_after_T)); ab.HOLD.clear()
            P.scene_line = lambda x, e=e, kind=F.kind: (e, kind)
            x, A = P.answer(c, dict(s, T=r.decide_t.replace("T", " ")))
            x["marks"] = None
            col = "K40" if "K40" in FZ.columns else None
            done[key] = check(x, A, r[col] if col else A["K40"][0], r["K40_why"] if "K40_why" in FZ.columns else A["K40"][1], "")
            P.scene_line = orig
        store.write_bytes(pickle.dumps(done))
        if time.time() - start > budget: break
    bad = {k: v[0] for k, v in done.items() if v[0]}; stars = {k: v[1] for k, v in done.items() if v[1]}
    n131 = [k for k in done if not k.endswith("_a")]
    print("☆の試験", len(done), "/", len(todo), "食い違い", len(bad), list(bad.items())[:4], flush=True)
    if len(done) == len(todo):
        tab = [i for i in S if T2.K40[i] == OK]
        print("131のうち☆", len([k for k in stars if k in n131]), "表のK40○", len(tab), "一致", sorted(k for k in stars if k in n131) == sorted(tab))
        print("☆", " ".join(sorted(k for k in stars if k in n131))); print("表○", " ".join(sorted(tab)))
        print("review5", len(rv5), "枚のうち☆", " ".join(sorted(k for k in stars if k.endswith("_a"))) or "無し")


def _load(name, file):
    sp = importlib.util.spec_from_file_location(name, Path(__file__).resolve().parent / file); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "star": star(sys.argv[2], float(sys.argv[3]) if len(sys.argv) > 3 else 80.0)
    elif len(sys.argv) > 1: real(sys.argv[2], float(sys.argv[3]) if len(sys.argv) > 3 else 45.0)
    else: fake()
