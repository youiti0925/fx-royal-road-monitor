"""実験。観測専用 / READY通知不可 / 売買未使用。14項目の試験。勝ち負けは計算しない。
python -B test_items.py                 作り物: 項目ごとに○になる場合と×になる場合、K20
python -B test_items.py real DIR [秒]   実データ: 後の足を消しても(=足しても)答えと文が変わらないか。131の時刻(何回か呼んで続きから)"""
import pickle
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
                brk_t="" if brk is None else str(END[brk])[:16], pat=pat)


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
    yield "K38", OK, x(reading(pattern=dict(M5=dict(name="上昇三角"), M15=dict(name="なし"))))
    yield "K38", NG, x(reading(pattern=dict(M5=dict(name=read.NO_NAME), M15=dict(name="なし"))))


def fake():
    bad = 0; seen = {}
    for k, want, ctx in cases():
        got, why = I.FUNCS[k](ctx)
        seen.setdefault(k, set()).add(want)
        if got != want: bad += 1
        print(k, "期待", want, "結果", got, "OK" if got == want else f"違う: {why}")
    assert set(seen) == set(I.ITEMS)
    for q in I.owner_lines(line_data(), "M5", True, N, 60)[1]: assert q["b"] - q["a"] >= 20 and q["touches"] >= 2
    print("違い", bad); assert bad == 0


def real(folder, budget):
    import test_read
    p = Path(folder) / "real.pkl"; S = pickle.loads(p.read_bytes()) if p.exists() else {}
    start = time.time(); m1, c = test_read.load(folder)
    full = pickle.loads((Path(folder) / "items.pkl").read_bytes())
    for s in I.scenes():
        if s["id"] in S: continue
        cut = pd.Timestamp(s["T"])
        c2 = read.v5.C(m1[m1.t < cut].reset_index(drop=True), cut)
        ctx, A = I.answer(c2, s); got = I.row(s, ctx, A)
        S[s["id"]] = [k for k in got if str(got[k]) != str(full[s["id"]][k])]
        if time.time() - start > budget: break
    p.write_bytes(pickle.dumps(S))
    bad = {k: v for k, v in S.items() if v}
    print("後の足の試験", len(S), "/", len(I.scenes()), "違う場面", len(bad), list(bad.items())[:5], flush=True)


if __name__ == "__main__":
    if len(sys.argv) > 1: real(sys.argv[2], float(sys.argv[3]) if len(sys.argv) > 3 else 45.0)
    else: fake()
