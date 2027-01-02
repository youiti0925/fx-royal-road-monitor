"""実験。観測専用 / 売買未使用。形 BX の X1〜X18(IDEA_SPEC_BY_DESIGNER.csv)。土台 = step_ix_base.py(直していない)。数字は全部 AI の仮。
使い方: r = X<番号>(足, 場面, env, ...)。env = dict(指標=[時刻], 場面=[主の場面], K08={id: ○/×}, A1=fn(時刻, 向き), ふだんの差=fn(時刻))。
本物の足では動かさない(土台が止める)。本物で出すのは table(入る時までに決まる物だけ)。
穴と休みの決めは土台(step_ix_base.py)だけ。持っている間の穴は次の足で続ける(r['穴']、除く数は r['R_穴抜き'])。
IDEA_PLAN 直し 1 の 11: X3・X10 の山谷は、右の 2 本が閉じた次の 5 分足の終わりから使う(xB と同じ)。X3 の「新しく」は、右の 2 本が閉じたのが触れた後の物だけ。
 X6・X13 は、入る時にもう時刻を過ぎている回は主と同じ(r['入る時もう過ぎ'] が印)。X11 で比べるのは反対を持たない版だけ(持ち替え=True は比べに使わない)。
  python3 -B step_ix_bx.py test [手|鏡0|鏡1|後]   作り物だけの確かめ(省くと全部)
  python3 -B step_ix_bx.py cut    本物の表の行を、後の足を消して作り直す
  python3 -B step_ix_bx.py table  tables/step_ix_bx.csv.gz
  python3 -B step_ix_bx.py fig    作り物の例の図 1 枚"""
import importlib.util
import sys
from pathlib import Path

sys.dont_write_bytecode = True
import numpy as np
import pandas as pd

CODE = Path(__file__).resolve().parent; FOLDER = CODE.parent; ROOT = FOLDER.parents[1]; TAB = FOLDER / "tables"


def _load(name, file):
    sp = importlib.util.spec_from_file_location(name, CODE / file); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


B = _load("ixbx_base", "step_ix_base.py")
EPS, PIP = 1e-6, .01
M1 = np.timedelta64(1, "m")
INF = float("inf")
MUT = set()                 # 試験でわざと間違える時だけ: "向き逆"・"先を見る"


# ---------------- 共通 ----------------
def S(c):
    return -c.s if "向き逆" in MUT else c.s


def V(c, tf):
    """閉じた足。わざと間違える時は 1 本先まで。"""
    return c.B.view(tf, c.今 + np.timedelta64(tf, "m")) if "先を見る" in MUT else c.足(tf)


def P(c):
    """出る側の今の値段(閉じた 1 分足の終値)。"""
    if "先を見る" not in MUT: return c.今の値段()
    return float(c.B.p["BidClose" if c.s > 0 else "AskClose"][min(c.k, c.B.n - 1)])


def AT(T):
    T = np.datetime64(T, "ns")
    return T + M1 if "先を見る" in MUT else T


def W(c):
    """主の損切り幅。"""
    return abs(c.場面.入る値段 - c.場面.損切り)


def touch(c, px, fn):
    """得の側で px に触れたら fn。わざと間違える時は、後で触れると知っていたら最初から。"""
    if "先を見る" in MUT:
        good = c.B.side(c.s)[2][c.k0:]
        if np.any(c.s * (good - px) >= -EPS): fn(c)
        return
    c.触れたら(px, fn)


def run(足, sc, **kw):
    return B.走らせる(足, sc, B.形(**kw))


# ---------------- X1〜X4: 触れたら損切りを上げる ----------------
def X1(足, sc, env=None, k=1.0):
    """損切り幅 k 個分の得に触れたら、損切りを入った値段へ。"""
    def start(c):
        if np.isfinite(k): touch(c, c.入る値段 + S(c) * k * W(c), lambda c: c.損切りを(c.入る値段, 良くなる方だけ=True))
    return run(足, sc, 始め=start)


def X2(足, sc, env=None, a=1.5, b=0.5):
    """a 倍に触れたら損切りを +b 倍へ。"""
    def start(c):
        if np.isfinite(a): touch(c, c.入る値段 + S(c) * a * W(c), lambda c: c.損切りを(c.入る値段 + c.s * b * W(c), 良くなる方だけ=True))
    return run(足, sc, 始め=start)


def _last_swing(low):
    """j 本目で見えている一番新しい山(low=False)・谷(True)の足の番号(土台の _swing_last と同じ決まり)。"""
    def fn(o, h, l, c):
        x = l if low else -h; n = len(x); ok = np.zeros(n, bool); i = np.arange(2, max(n - 2, 2))
        ok[i] = (x[i] < x[i - 1]) & (x[i] < x[i - 2]) & (x[i] <= x[i + 1]) & (x[i] <= x[i + 2])
        last = np.maximum.accumulate(np.where(ok, np.arange(n), -1))
        return np.r_[[-1] * 3, last[:-3]][:n].astype(float)
    return fn


def X3(足, sc, env=None, k=1.0, 利確なし=False):
    """k 倍に触れた後に新しく決まった(右の 2 本が閉じたのが触れた後。使い始めるのはその次の 5 分足の終わり)5 分足の押し安値・戻り高値の外 1 pip へ、良くなる方だけ。"""
    def start(c):
        if 利確なし: c.利確を(None)
        if np.isfinite(k): touch(c, c.入る値段 + S(c) * k * W(c), lambda c: c.状態.__setitem__("触", c.今))

    def five(c):
        t0 = c.状態.get("触")
        if t0 is None: return
        v = V(c, 5); low = S(c) > 0; idx = int(v.列("swing_lo" if low else "swing_hi", _last_swing(low))[-1])
        if idx < 0 or not v.t[idx + 2] > t0: return              # 右の 2 本目が閉じた時が触れた後
        px = (v.l[idx] if low else v.h[idx]) - S(c) * PIP
        c.損切りを(float(px), 良くなる方だけ=True)
    return run(足, sc, 始め=start, 判断={5: five})


def X4(足, sc, env=None, f=0.8, g=0.5):
    """利確までの道の f に触れたら、損切りを道の g へ。"""
    def start(c):
        道 = abs(c.場面.利確 - c.入る値段)
        if np.isfinite(f): touch(c, c.入る値段 + S(c) * f * 道, lambda c: c.損切りを(c.入る値段 + c.s * g * 道, 良くなる方だけ=True))
    return run(足, sc, 始め=start)


# ---------------- X5・X7・X8: 足の形・伸び・平均線 ----------------
def X5(足, sc, env=None, 倍=1.0, 包み=0.5):
    """5 分足の逆向きの実体が ATR×倍 以上、か 逆の包み足(実体が前の実体を包み、包み×ATR 以上)。ATR はその足まで。"""
    def f(c):
        v = V(c, 5)
        if v.n < 2: return
        s = S(c); o, cl, po, pc = v.o[-1], v.c[-1], v.o[-2], v.c[-2]; body = s * (o - cl); atr = v.atr[-1]
        if body <= EPS: return
        big = body >= 倍 * atr - EPS
        wrap = max(o, cl) >= max(po, pc) - EPS and min(o, cl) <= min(po, pc) + EPS and body >= 包み * atr - EPS
        if big or wrap: c.降りる(理由="X5")
    return run(足, sc, 判断={5: f} if np.isfinite(倍) else {})


def X7(足, sc, env=None, 余り=0.0):
    """入ってからの 5 分足終値の端(始まりは入る値段)を更新した足の RSI14 が、前の端の足より 余り を超えて低い(売りは高い)、かつ得。"""
    def f(c):
        v = V(c, 5); s = S(c); x = s * v.c[-1]
        if x <= c.状態.get("端", s * c.入る値段) + EPS: return
        r = s * v.rsi(14)[-1]; prev = c.状態.get("rsi")
        c.状態["端"], c.状態["rsi"] = x, r
        if prev is not None and r < prev - 余り - 1e-9 and s * (P(c) - c.入る値段) > EPS: c.降りる(理由="X7")
    return run(足, sc, 判断={5: f})


def X8(足, sc, env=None, tf=60, 余り=0.0):
    """tf(60 か 240)の足の終値が 20 本平均の逆側で閉じたら降りる。入った時に逆側なら、一度戻ってから。"""
    def start(c):
        v = c.足(tf); c.状態["arm"] = bool(v.n and S(c) * (v.c[-1] - v.ma20[-1]) >= 0)

    def f(c):
        v = V(c, tf); d = S(c) * (v.c[-1] - v.ma20[-1])
        if d >= 0: c.状態["arm"] = True
        if d < -余り - EPS and c.状態["arm"]: c.降りる(理由="X8")
    return run(足, sc, 始め=start, 判断={tf: f})


# ---------------- X6・X11・X13・X14・X15: 時刻 ----------------
def X6_もう過ぎ(指標, T, 前=60):
    """入る時刻 T にもう「指標の 前 分前」を過ぎている指標があるか(指標の時刻 a が T ≦ a ≦ T+前)。"""
    T = np.datetime64(T, "ns")
    return any(T <= np.datetime64(a, "ns") <= T + 前 * M1 for a in 指標)


def X6_at(指標, T, 前=60):
    """持っている間に「指標の 前 分前」が来る最初の時刻。入る時にもう過ぎている回(主と同じにする)と、指標が無い時は None。"""
    T = np.datetime64(T, "ns")
    if X6_もう過ぎ(指標, T, 前): return None
    got = [np.datetime64(a, "ns") - 前 * M1 for a in 指標 if np.datetime64(a, "ns") >= T]
    return min(got) if got else None


def X6(足, sc, env, 前=60):
    T = X6_at(env["指標"], sc.入る時刻, 前)
    if "向き逆" in MUT and T is not None: T = T + 2 * 前 * M1          # 指標の「後」に降りる間違い
    r = run(足, sc, 時刻=[] if T is None else [(AT(T), lambda c: c.降りる(理由="X6"))])
    return dict(r, 入る時もう過ぎ=X6_もう過ぎ(env["指標"], sc.入る時刻, 前))


def X11(足, sc, env, 持ち替え=False):
    """反対向きの主の場面の入る時刻で降りる。持ち替え = その場面を主の降り方で持った R も足す(主の表と二重に数える事になる)。"""
    want = sc.s if "向き逆" in MUT else -sc.s
    later = [x for x in env["場面"] if x.s == want and x.入る時刻 > sc.入る時刻]
    o = min(later, key=lambda x: x.入る時刻) if later else None
    r = run(足, sc, 時刻=[] if o is None else [(AT(o.入る時刻), lambda c: c.降りる(理由="X11"))])
    if 持ち替え and r["理由"] == "X11":
        r2 = B.走らせる(足, o, B.xA())
        add = lambda k: None if r[k] is None or r2[k] is None else r[k] + r2[k]
        r = dict(r, 持ち替え先=o.id, R=add("R"), R_穴抜き=add("R_穴抜き"), 穴=r["穴"] or r2["穴"])
    return r


def X13_at(T):
    """入る時刻 T の後で最初の「金曜の最後の 1 時間の始め」(ニューヨーク金曜 16:00)。
    入る時にもうその時刻を過ぎている(最後の 1 時間の中)回は None(主と同じにする)。"""
    T = pd.Timestamp(np.datetime64(T, "ns")); ny = T.tz_localize("UTC").tz_convert("America/New_York").tz_localize(None)
    fri = ny.normalize() + pd.Timedelta(days=(4 - ny.dayofweek) % 7, hours=16)
    if ny >= fri:
        if ny < fri + pd.Timedelta("1h"): return None
        fri += pd.Timedelta("7D")
    return np.datetime64(fri.tz_localize("America/New_York").tz_convert("UTC").tz_localize(None), "ns")


def X13(足, sc, env=None, 閉じる=True):
    T = X13_at(sc.入る時刻); 過ぎ = T is None
    if "向き逆" in MUT and T is not None: T = T - np.timedelta64(24, "h")              # 木曜に閉じる間違い
    r = run(足, sc, 時刻=[(AT(T), lambda c: c.降りる(理由="X13"))] if 閉じる and T is not None else [])
    return dict(r, 入る時もう過ぎ=過ぎ)


def X14(足, sc, env=None, frac=0.5, 分=60):
    """入って 分 の間は損切り幅の frac、その後は主の損切り。R の 1 は主の損切り幅。"""
    def start(c):
        c.幅 = W(c); c.損切りを(c.入る値段 - S(c) * frac * W(c))
    back = AT(sc.入る時刻 + 分 * M1)
    return run(足, sc, 始め=start, 時刻=[(back, lambda c: c.損切りを(c.場面.損切り))])


def X15(足, sc, env=None, 分=24 * 60, 得でなければ=False):
    """分 たった所で損なら(得でなければ=True は、得でなければ)次の始値で降りる。"""
    def f(c):
        d = S(c) * (P(c) - c.入る値段)
        if (d <= EPS) if 得でなければ else (d < -EPS): c.降りる(理由="X15")
    return run(足, sc, 時刻=[] if not np.isfinite(分) else [(sc.入る時刻 + int(分) * M1, f)])


# ---------------- X9・X10・X12 ----------------
def X9(足, sc, env=None, 倍=3.0, 得でも損でも=False):
    """step_ha_build の時点 P2(更新 3 回以上の後、足踏みが間隔のまん中の 倍・5 分以上になった分)で、得なら降りる。損なら持つ。"""
    def one(c):
        st = c.状態
        if st.get("終"): return
        v = V(c, 1); now = int(v.t[-1].astype("datetime64[m]").astype(np.int64)); start = now - 1
        if "prev" in st and start - st["prev"] > 60: st["終"] = True; return      # 足の無い所が 60 分を超えたら見ない
        st["prev"] = start
        s = S(c); x = s * P(c); T = int(c.入る時刻.astype("datetime64[m]").astype(np.int64))
        ups = st.setdefault("ups", []); up = x > st.get("端", s * c.入る値段) + 1e-9
        if up: st["端"] = x; ups.append(now); return
        if len(ups) >= 3:
            stall = now - ups[-1]
            if stall >= 5 and stall >= 倍 * float(np.median(np.diff([T] + ups))) - 1e-9:
                st["終"] = True; st["P2"] = now
                if 得でも損でも or s * (P(c) - c.入る値段) > EPS: c.降りる(理由="X9")
    r = run(足, sc, 判断={1: one} if np.isfinite(倍) else {})
    return r


def X10(足, sc, env=None, 本=2, 半=0.5):
    """損切り幅の 半 の得に一度も触れないまま、入った後に閉じた 5 分足の山(買い)が前の山より低いのが 本 回続いたら降りる。"""
    def start(c):
        touch(c, c.入る値段 + S(c) * 半 * W(c), lambda c: c.状態.__setitem__("触", True))

    def five(c):
        if c.状態.get("触"): return
        v = V(c, 5); low = S(c) < 0                                   # 買いは山(高値)、売りは谷(安値)
        col = v.列("swing_lo" if low else "swing_hi", _last_swing(low)); idx = int(col[-1])
        if idx < 0 or idx == c.状態.get("idx") or not v.t[idx] > c.入る時刻: return
        c.状態["idx"] = idx; prev = int(col[idx + 2])                  # その山の前に見えていた山
        if prev < 0: return
        x = v.l if low else v.h
        c.状態["数"] = c.状態.get("数", 0) + 1 if S(c) * (x[idx] - x[prev]) < -EPS else 0
        if c.状態["数"] >= 本: c.降りる(理由="X10")
    return run(足, sc, 始め=start, 判断={5: five} if np.isfinite(本) else {})


def X12(足, sc, env):
    """入った後に閉じた 5 分足の終わりごとに env["A1"](時刻(分の番号), 向き) を見て、"どちらも逆" なら降りる。"""
    def f(c):
        now = c.今 + (5 * M1 if "先を見る" in MUT else 0 * M1)
        if env["A1"](int(now.astype("datetime64[m]").astype(np.int64)), S(c)) == "どちらも逆": c.降りる(理由="X12")
    return run(足, sc, 判断={5: f})


def A1_from_book(bk):
    """step_ha_build(step_hn_build.parts)と同じ A1。bk = step_hn_build.Book。"""
    HN = _load("ixbx_hn", "step_hn_build.py")

    def f(tau, sg):
        v, _ = HN.parts(bk, tau, 15)
        if v is None: return "分からない"
        usd, yen, _m = v; a, b = sg * usd > 1e-12, sg * yen > 1e-12
        return "両方" if a and b else "ドルだけ" if a else "円だけ" if b else "どちらも逆"
    return f


# ---------------- X16・X17・X18 ----------------
def X16(足, sc, env):
    """K08 が × なら xB、ほか(○・対象外・まだ)は主の降り方(xA)。"""
    k08 = env["K08"].get(sc.id)
    use_b = (k08 == "○") if "向き逆" in MUT else (k08 == "×")
    if not use_b: return B.走らせる(足, sc, B.xA())

    def five(c):
        v = V(c, 5); p = v.押し[-1] if c.s > 0 else v.戻り[-1]
        if c.s * (v.c[-1] - p) < -EPS: c.降りる(理由="形")
    return run(足, sc, 判断={5: five})


def _xC():
    def start(c):
        v = c.足(5); c.状態["arm"] = bool(v.n and S(c) * (v.c[-1] - v.ma20[-1]) >= 0)

    def f(c):
        v = V(c, 5); d = S(c) * (v.c[-1] - v.ma20[-1])
        if d >= 0: c.状態["arm"] = True
        if d < -EPS and c.状態["arm"]: c.降りる(理由="xC")
    return B.形(始め=start, 判断={5: f})


def xR(足, sc):
    """MOMENTUM_EXIT_PLAN の xR(step_pm_prob.ride と同じ決まり): xC で降り、20 本平均の入る向きの側へ戻ったら次の始値で同じ損切り・利確で入り直す。何度でも。"""
    s, stop, tp = sc.s, sc.損切り, sc.利確; risk = abs(sc.入る値段 - stop)
    f = 足.frame(5); c5, ma, end = f.col("c"), f.col("ma20"), f.end
    opn, bad, good = 足.side(s); ask = 足.p["AskOpen" if s > 0 else "BidOpen"]
    now = sc; legs = []; total = 0.0; hole = False
    while True:
        r = B.走らせる(足, now, _xC())
        if r["できない"]: return dict(id=sc.id, R=None, R_穴抜き=None, 終わった=False, 穴=False, 回=legs, できない=r["できない"])
        legs.append(r); hole |= r["穴"]
        if not r["終わった"]: return dict(id=sc.id, R=None, R_穴抜き=None, 終わった=False, 穴=hole, 回=legs, できない=None)
        total += r["R_穴込み"] * r["幅"]
        if r["理由"] != "xC": break
        k = r["部分"][-1]["足"]
        hit = np.flatnonzero((s * (bad[k:] - stop) <= EPS) | (s * (good[k:] - tp) >= -EPS))
        ih = k + int(hit[0]) if len(hit) else None
        g = int(np.searchsorted(end, 足.t[k], "right"))           # 降りる判断をした足の次
        armed, again = True, None
        while g < len(c5) and (ih is None or 足.t[ih] >= end[g]):
            gap = s * (c5[g] - ma[g])
            if armed and gap > EPS:
                n = int(np.searchsorted(足.t, end[g], "left"))
                if n >= 足.n: break
                o = float(opn[n])
                if s * (o - stop) <= EPS or s * (o - tp) >= -EPS: break
                new = float(ask[n]); danger, gain = s * (new - stop), s * (tp - new)
                if danger > EPS and gain > EPS and gain >= 2 * danger - EPS:
                    again = B.場面(s, 足.t[n], new, stop, tp, id=sc.id); break
                armed = False                                       # 2 倍に足りない: 一度反対側へ出てから
            elif gap < -EPS:
                armed = True
            g += 1
        if again is None: break
        now = again
    k0 = 足.index(sc.入る時刻); k1 = legs[-1]["部分"][-1]["足"]
    hole = B.穴にかかる(足.t[k0], 足.t[k1] + M1, 足.穴)              # 降りている間の穴も。主と同じに続けて、印を付ける
    return dict(id=sc.id, R=total / risk, R_穴抜き=None if hole else total / risk, 終わった=True, 穴=hole, 回=legs, できない=None)


def X17(足, sc, env=None, parts=None):
    """xA・xB・xR を 3 分の 1 ずつ(3 つの R の平均)。1 つでも分からなければ分からない。"""
    parts = parts or (lambda: B.走らせる(足, sc, B.xA()), lambda: B.走らせる(足, sc, B.xB()), lambda: xR(足, sc))
    rs = [p() for p in parts]; R = [x["R"] for x in rs]
    ok = all(v is not None for v in R)
    hole = any(x["穴"] for x in rs); mean = float(np.mean(R)) if ok else None
    return dict(id=sc.id, R=mean, R_穴抜き=None if hole else mean, 終わった=all(x["終わった"] for x in rs), 穴=hole, 中=rs, 理由="X17", 部分=[], できない=None)


def usual_spread(足):
    """step_bj_table と同じ「ふだんの差」: 前の 1〜40 日の同じ時計の分の始値の差のまん中(最大 20 個)。無ければ None。"""
    d = 足.p["AskOpen"] - 足.p["BidOpen"]; day = np.timedelta64(1, "D")

    def f(T):
        q = []
        for back in range(1, 41):
            i = int(np.searchsorted(足.t, T - back * day, "left"))
            if i < 足.n and 足.t[i] == T - back * day: q.append(d[i])
            if len(q) == 20: break
        return float(np.median(q)) if q else None
    return f


def X18(足, sc, env, 倍=3.0):
    """損切りに触れた分の始値の差が ふだん×倍 を超えていたら切らない。差が戻った分でまだ触れていれば切る(始値が外なら始値)。"""
    def hit(c):
        k = c.k + 1 if "先を見る" in MUT else c.k
        k = min(k, c.B.n - 1); usual = env["ふだんの差"](c.B.t[k]); now = float(c.B.p["AskOpen"][k] - c.B.p["BidOpen"][k])
        if usual is None or not np.isfinite(倍): return True
        wide = now > 倍 * usual + 1e-9
        if "向き逆" in MUT: wide = not wide
        return not wide
    return run(足, sc, 損切りに触れた時=hit)


ALL = {f"X{i}": globals()[f"X{i}"] for i in range(1, 19)}


# ================ 確かめ(作り物だけ) ================
def m(o, h, l, c, sp=0.0):
    return [(o, h, l, c, sp)]


def flat(p, n, sp=0.0):
    return [(p, p, p, p, sp)] * n


def bar(o, h, l, c, n=5):
    """n 分の足 1 本を 1 分足で(始値→高値→安値→終値の順。切れ目なし)。"""
    return [(o, o, o, o, 0.), (o, h, o, h, 0.), (h, h, l, l, 0.), (l, c, l, c, 0.)] + flat(c, n - 4)


def gap(days):
    return [("gap", days)]


def make(items, start="2001-03-05 10:00", mirror=False):
    t = pd.Timestamp(start); rows = []
    for it in items:
        if it[0] == "gap": t += pd.Timedelta(days=it[1]); continue
        o, h, l, c, sp = it; bid = (o, h, l, c); ask = tuple(x + sp for x in bid)
        if mirror:
            bid, ask = (200 - ask[0], 200 - ask[2], 200 - ask[1], 200 - ask[3]), (200 - o, 200 - l, 200 - h, 200 - c)
        rows.append((t,) + tuple(round(x, 4) for x in bid + ask)); t += pd.Timedelta("1min")
    cols = ["t"] + [s + k for s in ("Bid", "Ask") for k in ("Open", "High", "Low", "Close")]
    return B.足(pd.DataFrame(rows, columns=cols))


# 例 = dict(名, x=番号, 足=並び, at=入る足の番号, stop, tp, kw, env, R=期待(("穴", R)=穴をまたいで続けた R), 出=(分の番号, 値段) か None, start)
def ex(x, name, items, R, out=None, at=0, stop=99.90, tp=100.30, start="2001-03-05 10:00", env=None, **kw):
    return dict(x=x, name=name, items=items, R=R, out=out, at=at, stop=stop, tp=tp, start=start, env=env or {}, kw=kw)


def examples():
    E = []
    up = m(100, 100.05, 99.99, 100.04)                     # 入る分
    hit = m(100.04, 100.12, 100.03, 100.08)                # +1.2 倍
    # X1
    E += [ex("X1", "普通: 1 倍の後、入った値段で切る", up + hit + m(100.08, 100.09, 99.99, 100.0), 0.0, (2, 100.0)),
          ex("X1", "窓: 次の始値が入った値段の下", up + hit + m(99.95, 99.96, 99.94, 99.95), -0.5, (2, 99.95)),
          ex("X1", "同じ分に 1 倍と元の損切り → 損切り", up + m(100.04, 100.12, 99.89, 100.0) + flat(100.0, 3), -1.0, (1, 99.90)),
          ex("X1", "同じ分に新しい損切りと利確 → 損切り", up + hit + m(100.08, 100.31, 99.99, 100.2), 0.0, (2, 100.0)),
          ex("X1", "穴", up + hit + gap(3) + m(100.4, 100.41, 100.39, 100.4), ("穴", 3.0))]
    # X2
    hit15 = m(100.04, 100.16, 100.03, 100.10)
    E += [ex("X2", "普通: 1.5 倍の後 0.5 倍で切る", up + hit15 + m(100.10, 100.11, 100.04, 100.05), 0.5, (2, 100.05)),
          ex("X2", "1.4 倍では動かない", up + m(100.04, 100.14, 100.03, 100.10) + m(100.10, 100.11, 100.04, 100.05) + m(100.05, 100.05, 99.89, 99.89), -1.0, (3, 99.90)),
          ex("X2", "窓", up + hit15 + m(100.0, 100.01, 99.99, 100.0), 0.0, (2, 100.0)),
          ex("X2", "同じ分に両方 → 損切り", up + hit15 + m(100.10, 100.31, 100.04, 100.2), 0.5, (2, 100.05)),
          ex("X2", "穴", up + hit15 + gap(3) + m(100.4, 100.4, 100.4, 100.4), ("穴", 3.0))]
    # X3: 5 分足 0 で 1.2 倍。3 が谷(安値 100.05)。6 が閉じて決まる → 100.04
    head = bar(100.0, 100.12, 100.0, 100.10) + bar(100.10, 100.11, 100.08, 100.10) + bar(100.10, 100.11, 100.09, 100.10) + bar(100.10, 100.11, 100.05, 100.10)
    head += bar(100.10, 100.13, 100.08, 100.10) + bar(100.10, 100.13, 100.09, 100.10) + bar(100.10, 100.12, 100.09, 100.10)          # 35 分
    平 = bar(100.0, 100.02, 99.99, 100.0); 谷足 = bar(100.0, 100.02, 99.95, 100.0); 右 = bar(100.0, 100.03, 99.98, 100.0)
    早谷 = bar(100.0, 100.01, 99.98, 100.0) * 2 + bar(100.0, 100.02, 99.95, 100.0) + bar(100.0, 100.03, 99.98, 100.0) * 2 + bar(100.0, 100.05, 99.99, 100.02)
    E += [ex("X3", "普通: 押し安値の下 1 pip で切る", head + m(100.10, 100.10, 100.02, 100.02), 0.4, (35, 100.04)),
          ex("X3", "窓", head + m(99.98, 99.99, 99.97, 99.98), -0.2, (35, 99.98)),
          ex("X3", "同じ分に両方 → 損切り", head + m(100.10, 100.31, 100.02, 100.2), 0.4, (35, 100.04)),
          ex("X3", "1 倍に触れる前に決まった谷へは動かさない", bar(100.0, 100.02, 99.99, 100.0) * 2 + 早谷 + bar(100.02, 100.12, 100.02, 100.10) + bar(100.10, 100.10, 99.93, 99.93) + m(99.93, 99.93, 99.89, 99.89), -1.0, (50, 99.90)),
          ex("X3", "右の 2 本が触れる前に閉じた谷へは動かさない", 平 * 2 + 谷足 + 右 * 2 + bar(100.0, 100.12, 99.99, 100.10) + bar(100.10, 100.10, 99.93, 99.93) + m(99.93, 99.93, 99.89, 99.89), -1.0, (35, 99.90)),
          ex("X3", "右の 2 本目の中で触れた谷は使う(99.94)", 平 * 2 + 谷足 + 右 + bar(100.0, 100.12, 99.99, 100.10) + bar(100.10, 100.10, 100.08, 100.10) + bar(100.10, 100.10, 99.93, 99.93), -0.6, (32, 99.94)),
          ex("X3", "利確なし: 利確を越えて持ち、押し安値で切る", head + m(100.10, 100.45, 100.09, 100.40) + m(100.40, 100.40, 100.02, 100.02), 0.4, (36, 100.04), 利確なし=True),
          ex("X3", "穴", head + gap(3) + m(100.4, 100.4, 100.4, 100.4), ("穴", 3.0))]
    # X4: 道 0.30、8 割 100.24、半分 100.15
    hit8 = m(100.04, 100.25, 100.03, 100.20)
    E += [ex("X4", "普通: 8 割の後、半分で切る", up + hit8 + m(100.20, 100.21, 100.14, 100.15), 1.5, (2, 100.15)),
          ex("X4", "7 割では動かない", up + m(100.04, 100.23, 100.03, 100.20) + m(100.20, 100.21, 100.14, 100.15) + m(100.15, 100.15, 99.89, 99.89), -1.0, (3, 99.90)),
          ex("X4", "窓", up + hit8 + m(100.05, 100.06, 100.04, 100.05), 0.5, (2, 100.05)),
          ex("X4", "同じ分に 8 割と元の損切り → 損切り", up + m(100.04, 100.25, 99.89, 100.0), -1.0, (1, 99.90)),
          ex("X4", "穴", up + hit8 + gap(3) + m(100.4, 100.4, 100.4, 100.4), ("穴", 3.0))]
    # X5: ならしの 5 分足は幅 0.10 → ATR 0.10。入るのは 60 分の所
    warm = bar(100.0, 100.05, 99.95, 100.0) * 12
    K5 = dict(at=60, stop=99.70, tp=100.90)
    big = bar(100.02, 100.02, 99.89, 99.90)
    E += [ex("X5", "普通: 大きい陰線の次の始値", warm + bar(100.0, 100.07, 99.97, 100.02) + big + m(99.90, 99.91, 99.89, 99.90), -1 / 3, (70, 99.90), **K5),
          ex("X5", "大きい陽線では降りない", warm + bar(100.0, 100.14, 99.99, 100.13) + bar(100.13, 100.15, 100.11, 100.14) + flat(100.14, 5), "まだ", **K5),
          ex("X5", "包み足(実体が前を包み 0.5ATR 以上)", warm + bar(100.0, 100.07, 99.97, 100.04) + bar(100.05, 100.06, 99.97, 99.98) + m(99.98, 99.99, 99.97, 99.98), -1 / 15, (70, 99.98), **K5),
          ex("X5", "包まない小さい陰線では降りない", warm + bar(100.0, 100.07, 99.97, 100.06) + bar(100.05, 100.06, 99.97, 99.98) + m(99.98, 99.99, 99.97, 99.98), "まだ", **K5),
          ex("X5", "窓: 次の始値が下へ飛ぶ", warm + bar(100.0, 100.07, 99.97, 100.02) + big + m(99.85, 99.86, 99.84, 99.85), -0.5, (70, 99.85), **K5),
          ex("X5", "穴", warm + bar(100.0, 100.07, 99.97, 100.02) + gap(3) + m(101.0, 101.0, 101.0, 101.0), ("穴", 3.0), **K5)]
    # X6: 指標の 60 分前
    t0 = pd.Timestamp("2001-03-05 10:00"); mi = lambda n: np.datetime64(t0 + pd.Timedelta(minutes=n), "ns")
    base6 = up + flat(100.04, 9) + m(100.02, 100.03, 100.01, 100.02) + flat(100.02, 80)
    E += [ex("X6", "普通: 60 分前の分の始値", base6, 0.2, (10, 100.02), env=dict(指標=[mi(70)])),
          ex("X6", "窓: その分の足が無く、次の足の始値", up + flat(100.04, 5) + gap(1) + m(99.95, 99.96, 99.94, 99.95), -0.5, (6, 99.95), env=dict(指標=[mi(70)])),
          ex("X6", "入った時もう 60 分を切っている → 主と同じ(持って利確)", up + flat(100.03, 5) + m(100.03, 100.31, 100.02, 100.3), 3.0, (6, 100.30), env=dict(指標=[mi(30)])),
          ex("X6", "もう過ぎた指標がある回は、後の指標でも降りない(主と同じ)", up + flat(100.03, 150) + m(100.03, 100.04, 99.89, 99.9), -1.0, (151, 99.90), env=dict(指標=[mi(30), mi(200)])),
          ex("X6", "ちょうど 60 分前に入った → 過ぎた(主と同じ)", up + flat(100.03, 5) + m(100.03, 100.31, 100.02, 100.3), 3.0, (6, 100.30), env=dict(指標=[mi(60)])),
          ex("X6", "61 分前に入った → 1 分後の始値で降りる", up + m(100.02, 100.03, 100.01, 100.02) + flat(100.02, 5), 0.2, (1, 100.02), env=dict(指標=[mi(61)])),
          ex("X6", "入る前の指標は見ない", up + m(100.04, 100.31, 100.04, 100.3), 3.0, (1, 100.30), env=dict(指標=[mi(-5)])),
          ex("X6", "同じ分に損切りの下で開く → 始値", up + flat(100.04, 9) + m(99.80, 99.85, 99.79, 99.8), -2.0, (10, 99.80), env=dict(指標=[mi(70)])),
          ex("X6", "穴", up + gap(3) + m(100.4, 100.4, 100.4, 100.4), ("穴", 3.0), env=dict(指標=[mi(70)]))]
    # X7: 端の足の RSI が前の端より低い
    w7 = (bar(100.0, 100.0, 99.99, 99.99) + bar(99.99, 100.0, 99.99, 100.0)) * 8      # 80 分
    a7 = bar(100.0, 100.05, 100.0, 100.05) + bar(100.05, 100.10, 100.05, 100.10) + bar(100.10, 100.10, 100.03, 100.04) + bar(100.04, 100.11, 100.04, 100.11)
    E += [ex("X7", "普通: 高値を更新、RSI は下がる", w7 + a7 + m(100.11, 100.12, 100.10, 100.11), 1.1, (100, 100.11), at=80),
          ex("X7", "RSI も上がる更新では降りない", w7 + bar(100.0, 100.03, 99.99, 100.02) + bar(100.02, 100.02, 100.0, 100.01) + bar(100.01, 100.20, 100.01, 100.20) + flat(100.2, 5), "まだ", at=80),
          ex("X7", "窓", w7 + a7 + m(100.0, 100.01, 99.99, 100.0), 0.0, (100, 100.0), at=80),
          ex("X7", "同じ分に両方が後の分に来ても、その前の始値で降りる", w7 + a7 + m(100.11, 100.31, 99.89, 100.0), 1.1, (100, 100.11), at=80),
          ex("X7", "穴", w7 + bar(100.0, 100.05, 100.0, 100.05) + gap(3) + m(100.4, 100.4, 100.4, 100.4), ("穴", 3.0), at=80)]
    # X8: 1 時間足 20 本平均
    h = lambda o, c: bar(o, max(o, c), min(o, c), c, 60)
    w8 = flat(100.0, 1200); K8 = dict(at=1200, stop=99.70, tp=100.90)
    low8 = flat(100.0, 1140) + h(100.0, 99.90)          # 入る時、平均の逆側
    E += [ex("X8", "普通: 1 時間足が平均の下で閉じる", w8 + h(100.0, 99.95) + m(99.95, 99.96, 99.94, 99.95), -1 / 6, (1260, 99.95), **K8),
          ex("X8", "入った時に逆側: 一度戻るまで降りない", low8 + h(99.90, 99.92) + h(99.92, 100.05) + h(100.05, 99.91) + m(99.91, 99.92, 99.90, 99.91), -0.09 / 0.40, (1380, 99.91), at=1200, stop=99.60, tp=101.0),
          ex("X8", "窓", w8 + h(100.0, 99.95) + m(99.80, 99.81, 99.79, 99.8), -2 / 3, (1260, 99.80), **K8),
          ex("X8", "同じ分に両方が後の分に来ても、その前の始値で降りる", w8 + h(100.0, 99.95) + m(99.95, 100.95, 99.65, 100.0), -1 / 6, (1260, 99.95), **K8),
          ex("X8", "穴", w8 + flat(100.0, 30) + gap(3) + m(101.0, 101.0, 101.0, 101.0), ("穴", 3.0), **K8),
          ex("X8", "4 時間足版", flat(100.0, 4800) + bar(100.0, 100.0, 99.95, 99.95, 240) + m(99.95, 99.96, 99.94, 99.95), -1 / 6, (5040, 99.95), at=4800, stop=99.70, tp=100.90, tf=240)]
    # X9
    up3 = m(100.0, 100.01, 100.0, 100.01) + m(100.01, 100.02, 100.01, 100.02) + m(100.02, 100.03, 100.02, 100.03)
    stall = flat(100.025, 5)                                            # 8 本目で 5 分の足踏み
    E += [ex("X9", "普通: 得なので降りる", up3 + stall + m(100.025, 100.03, 100.02, 100.025) + flat(100.02, 5), 0.25, (8, 100.025)),
          ex("X9", "足踏み 4 分ではまだ", up3 + flat(100.025, 4) + m(100.025, 100.31, 100.02, 100.3), 3.0, (7, 100.30)),
          ex("X9", "損なら持つ", up3 + flat(99.98, 5) + flat(99.98, 3) + m(99.98, 99.98, 99.89, 99.89), -1.0, (11, 99.90)),
          ex("X9", "損でも降りる版", up3 + flat(99.98, 5) + m(99.98, 99.99, 99.97, 99.98), -0.2, (8, 99.98), 得でも損でも=True),
          ex("X9", "窓", up3 + stall + m(99.95, 99.96, 99.94, 99.95), -0.5, (8, 99.95)),
          ex("X9", "足の無い所が 60 分を超えたら見ない(2 時間の切れ目)", up3 + gap(1 / 12) + flat(100.025, 10) + m(100.025, 100.31, 100.02, 100.3), 3.0, (13, 100.30)),
          ex("X9", "穴: 足の無い所の後は時点を見ず持つ(主と同じ)", up3 + gap(3) + flat(100.025, 10) + m(100.025, 100.31, 100.02, 100.3), ("穴", 3.0))]
    # X10: 入る前に山 100.08、入った後に 100.06、100.04
    f5 = bar(100.0, 100.0, 99.98, 100.0); pk = lambda v: bar(100.0, v, 99.98, 100.0)
    w10 = f5 * 3 + pk(100.08) + f5 * 3; K10 = dict(at=35, stop=99.70, tp=100.90)
    two = f5 * 2 + pk(100.06) + f5 * 3 + pk(100.04) + f5 * 3
    E += [ex("X10", "普通: 切り下がる山が 2 つ", w10 + two + m(100.0, 100.0, 99.99, 100.0) + f5, 0.0, (85, 100.0), **K10),
          ex("X10", "先に半分の得に触れたら降りない", w10 + bar(100.0, 100.16, 99.98, 100.0) + two + f5, "まだ", **K10),
          ex("X10", "2 つ目が高ければ降りない", w10 + f5 * 2 + pk(100.06) + f5 * 3 + pk(100.07) + f5 * 4, "まだ", **K10),
          ex("X10", "窓", w10 + two + m(99.9, 99.91, 99.89, 99.9), -1 / 3, (85, 99.90), **K10),
          ex("X10", "同じ分に両方が後の分に来ても、その前の始値で降りる", w10 + two + m(100.0, 100.95, 99.65, 100.0), 0.0, (85, 100.0), **K10),
          ex("X10", "穴", w10 + f5 * 2 + gap(3) + m(101.0, 101.0, 101.0, 101.0), ("穴", 3.0), **K10)]
    # X11
    def opp(n, side=-1): return B.場面(side, mi(n), 100.0, 100.0 - side * .1, 100.0 + side * .3, id="o%d" % n)
    E += [ex("X11", "普通: 反対の場面の分の始値(同じ向きは見ない)", base6, 0.2, (10, 100.02), env=dict(opp=[(5, 1), (10, -1)])),
          ex("X11", "窓: その分の足が無い", up + flat(100.04, 5) + gap(1) + m(99.95, 99.96, 99.94, 99.95), -0.5, (6, 99.95), env=dict(opp=[(10, -1)])),
          ex("X11", "同じ分に損切りにも触れる: 始値が先", up + flat(100.04, 9) + m(99.95, 99.96, 99.85, 99.9), -0.5, (10, 99.95), env=dict(opp=[(10, -1)])),
          ex("X11", "先に損切り", up + m(100.04, 100.05, 99.85, 99.9) + flat(99.9, 12), -1.0, (1, 99.90), env=dict(opp=[(10, -1)])),
          ex("X11", "穴", up + gap(3) + m(100.4, 100.4, 100.4, 100.4), ("穴", 3.0), env=dict(opp=[(10, -1)]))]
    # X12: A1 が n 分目から「どちらも逆」(入る向きで聞いた時だけ。run_example が作る)
    base12 = up + flat(100.04, 9) + m(100.02, 100.03, 100.01, 100.02) + flat(100.02, 10)
    E += [ex("X12", "普通: その 5 分足の終わりの次の始値", base12, 0.2, (10, 100.02), env=dict(a1=(10, "どちらも逆"))),
          ex("X12", "ドルだけでは降りない", up + flat(100.04, 12) + m(100.04, 100.31, 100.04, 100.3), 3.0, (13, 100.30), env=dict(a1=(0, "ドルだけ"))),
          ex("X12", "窓", up + flat(100.04, 9) + m(99.93, 99.94, 99.92, 99.93), -0.7, (10, 99.93), env=dict(a1=(10, "どちらも逆"))),
          ex("X12", "同じ分に両方が後に来ても、始値で降りる", up + flat(100.04, 9) + m(100.02, 100.31, 99.89, 100.0), 0.2, (10, 100.02), env=dict(a1=(10, "どちらも逆"))),
          ex("X12", "穴", up + gap(3) + m(100.4, 100.4, 100.4, 100.4), ("穴", 3.0), env=dict(a1=(10, "どちらも逆")))]
    # X13: 2001-03-09(金)。NY 16:00 = 21:00 UTC。6 月は 20:00 UTC
    fri = up + flat(100.04, 9) + m(100.02, 100.03, 100.01, 100.02) + flat(100.02, 5)
    E += [ex("X13", "普通(冬): 21:00 の始値", fri, 0.2, (10, 100.02), start="2001-03-09 20:50"),
          ex("X13", "夏: 20:00 の始値", fri, 0.2, (10, 100.02), start="2001-06-08 19:50"),
          ex("X13", "もう最後の 1 時間で入った → 主と同じ(持って利確)", up + flat(100.03, 3) + m(100.03, 100.31, 100.02, 100.3), 3.0, (4, 100.30), start="2001-03-09 21:05"),
          ex("X13", "ちょうど 21:00 に入った → 過ぎた(主と同じ)", up + m(100.03, 100.04, 99.89, 99.9), -1.0, (1, 99.90), start="2001-03-09 21:00"),
          ex("X13", "20:59 に入った → 次の 1 分の始値", up + m(100.02, 100.03, 100.01, 100.02) + flat(100.02, 3), 0.2, (1, 100.02), start="2001-03-09 20:59"),
          ex("X13", "窓: 21:00 の足が無く週明けの始値", up + gap(2) + m(99.95, 99.96, 99.94, 99.95), -0.5, (1, 99.95), start="2001-03-09 20:50"),
          ex("X13", "同じ分に両方が後に来ても、始値で降りる", up + flat(100.04, 9) + m(100.02, 100.31, 99.89, 100.0), 0.2, (10, 100.02), start="2001-03-09 20:50"),
          ex("X13", "穴", up + gap(5) + m(100.4, 100.4, 100.4, 100.4), ("穴", 3.0), start="2001-03-09 20:50")]
    # X14
    dip = lambda n, o=100.0, l=99.94: up + flat(100.0, n - 1) + m(o, o, l, o)
    E += [ex("X14", "普通: 60 分の中は半分で切る", dip(5), -0.5, (5, 99.95)),
          ex("X14", "60 分の後は主の損切り", dip(70) + m(100.0, 100.0, 99.89, 99.89), -1.0, (71, 99.90)),
          ex("X14", "窓", up + flat(100.0, 4) + m(99.92, 99.93, 99.91, 99.92), -0.8, (5, 99.92)),
          ex("X14", "同じ分に両方 → 損切り", up + flat(100.0, 4) + m(100.0, 100.31, 99.94, 100.2), -0.5, (5, 99.95)),
          ex("X14", "ちょうど 60 分目はもう主の損切り", up + flat(100.0, 59) + m(100.0, 100.0, 99.94, 99.94) + m(99.94, 100.31, 99.94, 100.3), 3.0, (61, 100.30)),
          ex("X14", "穴", up + gap(3) + m(100.4, 100.4, 100.4, 100.4), ("穴", 3.0))]
    # X15
    day = lambda p, n=1439: up + flat(p, n)
    E += [ex("X15", "普通: 24 時間で損", day(99.97) + m(99.97, 99.98, 99.96, 99.97), -0.3, (1440, 99.97)),
          ex("X15", "得なら持つ", day(100.02) + m(100.02, 100.31, 100.01, 100.3), 3.0, (1440, 100.30)),
          ex("X15", "窓: 始値がもっと下", day(99.97) + m(99.92, 99.93, 99.91, 99.92), -0.8, (1440, 99.92)),
          ex("X15", "30 分版: ちょうど同じ値は得でない", up + flat(100.0, 29) + m(100.0, 100.01, 99.99, 100.0), 0.0, (30, 100.0), 分=30, 得でなければ=True),
          ex("X15", "30 分版: 得なら持つ", up + flat(100.01, 29) + m(100.01, 100.31, 100.01, 100.3), 3.0, (30, 100.30), 分=30, 得でなければ=True),
          ex("X15", "同じ分に両方が後に来ても、始値で降りる", day(99.97) + m(99.97, 100.31, 99.89, 100.0), -0.3, (1440, 99.97)),
          ex("X15", "穴", day(99.97, 100) + gap(3) + m(99.97, 99.97, 99.97, 99.97), ("穴", -0.3))]
    # X16: 入る前の谷 99.96 を 5 分足の終値が割る
    w16 = bar(100.0, 100.01, 99.99, 100.0) * 2 + bar(100.0, 100.0, 99.96, 100.0) + bar(100.0, 100.01, 99.99, 100.0) * 3       # 30 分
    brk = bar(100.0, 100.0, 99.95, 99.95)
    E += [ex("X16", "K08 ×: 押し安値を割ったら降りる", w16 + brk + m(99.95, 99.96, 99.94, 99.95), -0.5, (35, 99.95), at=30, env=dict(k08="×")),
          ex("X16", "K08 ○: 持つ", w16 + brk + m(99.95, 100.31, 99.95, 100.3), 3.0, (35, 100.30), at=30, env=dict(k08="○")),
          ex("X16", "K08 ×・窓", w16 + brk + m(99.92, 99.93, 99.91, 99.92), -0.8, (35, 99.92), at=30, env=dict(k08="×")),
          ex("X16", "K08 ×・同じ分に両方が後に来ても、始値で降りる", w16 + brk + m(99.95, 100.31, 99.89, 100.0), -0.5, (35, 99.95), at=30, env=dict(k08="×")),
          ex("X16", "K08 ×・穴", w16 + m(100.0, 100.01, 99.99, 100.0) + gap(3) + m(100.4, 100.4, 100.4, 100.4), ("穴", 3.0), at=30, env=dict(k08="×"))]
    # X17: ならし 100.00 を 20 本(谷 99.96 が 1 つ)
    w17 = bar(100.0, 100.0, 100.0, 100.0) * 15 + bar(100.0, 100.0, 99.96, 100.0) + bar(100.0, 100.0, 100.0, 100.0) * 4          # 100 分
    go = bar(100.0, 100.02, 100.0, 100.02) + bar(100.02, 100.02, 99.95, 99.95)
    xr = bar(99.95, 100.05, 99.95, 100.05) + bar(100.05, 100.05, 99.95, 99.95) + bar(99.95, 100.01, 99.95, 100.01)
    E += [ex("X17", "普通: xA +3、xB −0.5、xR は 100.05 を見送り 100.01 で入り直して +2.4", w17 + go + xr + m(100.01, 100.01, 100.0, 100.01) + m(100.01, 100.31, 100.01, 100.3), (3 - .5 + 2.4) / 3, None, at=100),
          ex("X17", "窓: xB と xR が下で出る", w17 + go + m(99.92, 99.93, 99.91, 99.92) + m(99.92, 99.92, 99.89, 99.89), (-1 - .8 - .8) / 3, None, at=100),
          ex("X17", "同じ分に両方 → 3 つとも損切り", w17 + m(100.0, 100.31, 99.89, 100.0), -1.0, None, at=100),
          ex("X17", "穴", w17 + go + gap(3) + m(100.4, 100.4, 100.4, 100.4), ("穴", 3.0), at=100)]
    # X18: ふだんの差 0.01
    usual = dict(ふだんの差=lambda T: 0.01)
    wide = m(100.0, 100.0, 99.89, 99.9, 0.08)
    E += [ex("X18", "普通: 差が広い分は切らず、戻った分の始値が外なら始値", up + wide + m(99.88, 99.89, 99.87, 99.88, .01), -1.2, (2, 99.88), env=usual),
          ex("X18", "戻った時に内側なら持つ", up + wide + m(99.95, 99.96, 99.93, 99.95, .01) + m(99.95, 100.31, 99.95, 100.3), 3.0, (3, 100.30), env=usual),
          ex("X18", "ふだんの差ならすぐ切る", up + m(100.0, 100.0, 99.89, 99.9, .01), -1.0, (1, 99.90), env=usual),
          ex("X18", "ちょうど 3 倍は切る", up + m(100.0, 100.0, 99.89, 99.9, .03) + flat(99.95, 2, .01), -1.0, (1, 99.90), env=usual),
          ex("X18", "差が広い分に両方 → 切らないので利確", up + m(100.0, 100.31, 99.89, 100.2, .08) + flat(100.2, 2, .01), 3.0, (1, 100.30), env=usual),
          ex("X18", "穴", up + wide + gap(3) + m(100.4, 100.4, 100.4, 100.4), ("穴", 3.0), env=usual)]
    return E


def run_example(e, mirror):
    足 = make(e["items"], e["start"], mirror); s = -1 if mirror else 1
    mp = (lambda p: 200 - p) if mirror else (lambda p: p)
    sc = B.場面(s, 足.t[e["at"]], mp(100.0), mp(e["stop"]), mp(e["tp"]), id="例")
    env = dict(e["env"])
    if "opp" in env:
        t0 = 足.t[0]
        env["場面"] = [B.場面(s * d, t0 + n * M1, mp(100.0), mp(100.0 - d * .1), mp(100.0 + d * .3), id=f"o{n}") for n, d in env["opp"]]
    if "k08" in env: env["K08"] = {"例": env["k08"]}
    if "a1" in env:
        n, lab = env["a1"]; T = int((足.t[0] + n * M1).astype("datetime64[m]").astype(np.int64))
        env["A1"] = lambda tau, sg: lab if tau >= T and sg == s else "両方"
    return ALL[e["x"]](足, sc, env, **e["kw"])


def check_example(e, mirror):
    """-> None か、違いの文。"""
    try:
        r = run_example(e, mirror)
    except Exception as x:                              # わざと間違えた作りが落ちるのも「違い」
        if MUT: return "例外"
        raise
    if r["できない"]: return f"できない {r['できない']}"
    want = e["R"]
    if want == "まだ": return None if not r["終わった"] else f"出た {r['理由']} R={r['R']}"
    hole = isinstance(want, tuple)
    if hole: want = want[1]
    if r["穴"] != hole or (hole and r["R_穴抜き"] is not None): return f"穴の印 {r['穴']} R_穴抜き={r.get('R_穴抜き')}"
    if r["R"] is None or abs(r["R"] - want) > 1e-6: return f"R={r['R']} 手={want:.4f}"
    if e["out"]:
        k, px = e["out"]; last = r["部分"][-1]; px = 200 - px if mirror else px
        if last["足"] != k or abs(last["値段"] - px) > 1e-6: return f"出た所 {last['足']} {last['値段']:.3f} 手={k} {px:.3f}"
    return None


NEUTRAL = {"X1": dict(k=INF), "X2": dict(a=INF), "X3": dict(k=INF), "X4": dict(f=INF), "X5": dict(倍=INF), "X6": {}, "X7": dict(余り=INF), "X8": dict(余り=INF),
           "X9": dict(倍=INF), "X10": dict(本=INF), "X11": {}, "X12": {}, "X13": dict(閉じる=False), "X14": dict(frac=1.0), "X15": dict(分=INF), "X16": {}, "X17": {}, "X18": dict(倍=INF)}


def neutral_env(B_):
    return dict(指標=[], 場面=[], K08={}, A1=lambda tau, sg: "両方", ふだんの差=usual_spread(B_))


def random_scene(足, rng, k0=None):
    k0 = int(rng.randint(3000, 足.n - 2000)) if k0 is None else k0
    s = int(rng.choice([1, -1])); E = float(足.p["AskOpen" if s > 0 else "BidOpen"][k0])
    stop = round(E - s * rng.uniform(.05, .3), 3); tp = round(E + s * abs(E - stop) * rng.uniform(2, 4), 3)
    return B.場面(s, 足.t[k0], E, stop, tp, id=f"SYN{k0}")


def test_neutral(count=30, seeds=(1, 2)):
    """(3) 形が何もしない決まりにすると、royal_engine_by_designer の sim(xA)と全部同じ。"""
    diff, n = [], 0
    for seed in seeds:
        足 = B.作り物の足(seed, n=30000); G = B._royal(足); rng = np.random.RandomState(seed + 10); env = neutral_env(足)
        for i in range(count):
            k0 = None if i >= 8 or not len(足.holes) else int(足.holes[i % len(足.holes)]) - int(rng.randint(1, 200))
            sc = random_scene(足, rng, k0); env["K08"] = {sc.id: "○"}
            why, k, got, _ = G.sim(sc.s, 足.index(sc.入る時刻), sc.損切り, sc.利確, "xA", None)
            for x, fn in ALL.items():
                if x == "X17":
                    one = lambda: B.走らせる(足, sc, B.xA())
                    r = fn(足, sc, env, parts=(one, one, one)); r0 = one()
                    same = r["終わった"] == (why != "まだ") and (r["R"] is None) == (r0["R"] is None) and (r["R"] is None or abs(r["R"] - sc.s * (got - sc.入る値段) / r0["幅"]) < 1e-6)
                else:
                    r = fn(足, sc, env, **NEUTRAL[x])
                    mine = ("まだ",) if not r["終わった"] else (r["理由"], r["部分"][-1]["足"], round(r["部分"][-1]["値段"], 6))
                    same = mine == (("まだ",) if why == "まだ" else (why, k, round(got, 6)))
                n += 1
                if not same: diff.append((seed, i, x))
    return diff, n


def _mirror_env(env, A, sc):
    m = lambda p: round(2 * A - p, 6)
    return dict(env, 場面=[B.場面(-x.s, x.入る時刻, m(x.入る値段), m(x.損切り), m(x.利確), id=x.id) for x in env["場面"]])


def test_mirror(n=200, 版=(False, True), names=None):
    """形の鏡の試し(200 場面)。値段 p -> 2×入る値段 − p、Bid と Ask を入れ替え、向きも逆。R・降りた分・理由が同じか。-> {(番号, 版): 違いの数}"""
    out = {}
    for 差あり in 版:
        足 = B._mirror_base(0, 差あり); L = B.鏡の場面(足, n, 0); T = 足.t; rng = np.random.RandomState(1)
        指標 = [T[i] for i in range(500, 足.n, 900)]; others = [random_scene_at(足, rng, i) for i in range(1500, 足.n - 200, 300)]
        env0 = dict(指標=指標, 場面=others, A1=lambda tau, sg: "どちらも逆" if (tau // 5) % 97 == 0 else "両方", ふだんの差=usual_spread(足))
        pairs = []
        for sc in L:
            足2, sc2, A = B.mirror(足, sc, 図を保つ=差あり)
            pairs.append((sc, 足2, sc2, A))
        for x in names or ALL:
            cnt = moved = 0; sample = None
            for sc, 足2, sc2, A in pairs:
                env = dict(env0, K08={sc.id: "×"})
                env2 = dict(_mirror_env(env, A, sc), ふだんの差=usual_spread(足2))
                a, b = ALL[x](足, sc, env), ALL[x](足2, sc2, env2)

                def key(r, back):
                    legs = [l for z in r.get("中", []) for l in (z.get("回") or [z])] or r.get("回") or [r]
                    return (r["終わった"], r["穴"], None if r["R"] is None else float(r["R"]),
                            [(p["足"], p["理由"], float(p["割合"]), float(2 * A - p["値段"] if back else p["値段"])) for l in legs for p in l["部分"]])
                ka, kb = key(a, False), key(b, True)
                if not B._same(ka, kb): cnt += 1; sample = sample or (sc.id, sc.s, ka, kb)
                base = B.走らせる(足, sc, B.xA())
                moved += not (a["R"] is None and base["R"] is None) and (a["R"] is None or base["R"] is None or abs(a["R"] - base["R"]) > 1e-9)
            out[(x, "差あり" if 差あり else "差なし")] = cnt
            print(f"  {x} {'差あり' if 差あり else '差なし'}: 違い {cnt} / {n}(主の降り方と違う結果になった場面 {moved})", "" if not cnt else sample, flush=True)
    return out


def test_cut(n_scenes=60, seed=3, first=0):
    """出た分より後を消しても結果が同じ(先の足を見ていない)。X11 の持ち替えは除く。"""
    足 = B.作り物の足(seed, n=20000, 穴=False); rng = np.random.RandomState(seed); diff, n, moved = [], 0, {}
    T = 足.t
    指標 = [T[i] for i in range(500, 足.n, 900)]
    場面 = [random_scene_at(足, rng, i) for i in range(1500, 足.n - 200, 700)]
    usual = usual_spread(足)
    scenes = [random_scene(足, rng) for _ in range(first + n_scenes)][first:]
    for i, sc in enumerate(scenes, first):
        env = dict(指標=指標, 場面=場面, K08={sc.id: "×"}, A1=lambda tau, sg: "どちらも逆" if (tau // 5) % 97 == 0 else "両方", ふだんの差=usual)
        for x, fn in ALL.items():
            r = fn(足, sc, env)
            if not r["終わった"] or r["できない"]: continue
            if x == "X17":
                ks = [p["足"] for a in r["中"] for leg in (a.get("回") or [a]) for p in leg["部分"]]
            else: ks = [p["足"] for p in r["部分"]]
            cut = B.足(足.df.iloc[:max(ks) + 1]); r2 = fn(cut, sc, env); n += 1
            same = (r["R"] is None and r2["R"] is None) or (r["R"] is not None and r2["R"] is not None and abs(r["R"] - r2["R"]) < 1e-9)
            if not same: diff.append((i, x, r["R"], r2["R"]))
            base = B.走らせる(足, sc, B.xA())
            if x != "X17" and r["部分"] and base["部分"] and r["部分"][-1]["足"] != base["部分"][-1]["足"]: moved[x] = moved.get(x, 0) + 1
    return diff, n, moved


def random_scene_at(足, rng, k0):
    return random_scene(足, rng, k0)


def test_ha(count=150, seed=4):
    """X9 の時点 P2 が step_ha_build.points と同じ。"""
    HA = _load("ixbx_ha", "step_ha_build.py")
    足 = B.作り物の足(seed, n=30000); rng = np.random.RandomState(seed); p = 足.p
    x = dict(t=足.t.astype("datetime64[m]").astype(np.int64), o=p["BidOpen"], h=p["BidHigh"], l=p["BidLow"], c=p["BidClose"], ao=p["AskOpen"], ah=p["AskHigh"], al=p["AskLow"], a=p["AskClose"])
    diff, got_n = [], 0
    for i in range(count):
        k0 = int(rng.randint(100, 足.n - 3000)); s = int(rng.choice([1, -1])); E = float(p["AskOpen" if s > 0 else "BidOpen"][k0])
        stop, tp = E - s * 5.0, E + s * 10.0                                   # 損切り・利確に当たらない
        got = HA.points(x, int(x["t"][k0]), s, E, stop, tp)
        sc = B.場面(s, 足.t[k0], E, stop, tp, id=f"SYN{i}")
        r = X9(足, sc, 得でも損でも=True)
        mine = None if r["理由"] != "X9" else r["部分"][-1]["足"]
        want = None if "P2" not in got else got["P2"][1] + 1
        got_n += want is not None
        if mine != want: diff.append((i, mine, want))
    return diff, got_n


def test_ride(count=60, seed=5):
    """xR が step_pm_prob.ride(別に作られた物)と同じ。作り物だけ。"""
    PM = _load("ixbx_pm", "step_pm_prob.py")
    足 = B.作り物の足(seed, n=30000, 穴=False); rng = np.random.RandomState(seed); diff, legs, n = [], 0, 0
    M = PM.market(足.df)
    for i in range(count):
        sc = random_scene(足, rng)
        row = pd.DataFrame([dict(id=f"SYN{i}", 向き="買い" if sc.s > 0 else "売り", 入る時刻_utc=str(sc.入る時刻)[:16], 入る値段=str(sc.入る値段), 損切り=str(sc.損切り), 利確=str(sc.利確))])
        t = PM.ride(row, M)
        if (t["理由"] == "まだ").any(): continue
        r = xR(足, sc); n += 1; legs += len(t) - 1
        want = t["pips"].sum() / (100 * abs(sc.入る値段 - sc.損切り))
        if r["R"] is None or abs(r["R"] - want) > 1e-4 or len(r["回"]) != len(t): diff.append((i, r["R"], want, len(r["回"]), len(t)))
    return diff, n, legs


def test_a1(seed=6):
    """A1_from_book が step_ha_after を作った式(step_hn_build.parts と同じ分け)で動く。手の例。"""
    HN = _load("ixbx_hn2", "step_hn_build.py")
    T0 = HN.MINS("2001-03-05T10:00"); t = np.arange(T0, T0 + 120)
    def ser(p0, drift): return dict(t=t.copy(), c=p0 * np.exp(drift * np.arange(120)))

    def lab(uj, eur, gbp, aud, ej, sg):
        raw = dict(USDJPY=ser(100, uj), EURUSD=ser(1.1, eur), GBPUSD=ser(1.3, gbp), AUDUSD=ser(.7, aud), EURJPY=ser(110, ej))
        return A1_from_book(HN.Book(raw))(T0 + 60, sg)
    bad = []
    for name, got, want in (("ドルも円も上げ: 買いは両方", lab(2e-4, -1e-4, -1e-4, -1e-4, 1e-4, 1), "両方"),
                            ("同じ動き: 売りはどちらも逆", lab(2e-4, -1e-4, -1e-4, -1e-4, 1e-4, -1), "どちらも逆"),
                            ("ドルは上げ、円も強い: 買いはドルだけ", lab(0, -3e-4, -3e-4, -3e-4, -3e-4, 1), "ドルだけ")):
        if got != want: bad.append((name, got, want))
    return bad


def test(部="全部", *rest):
    """部 = 手(手の例とわざと間違え・主と同じ・X9・xR・A1) / 鏡0 / 鏡1 [番号…] / 後 / 全部。1 分を超えないように分けて回せる。"""
    if 部 in ("鏡0", "鏡1"):
        d = test_mirror(版=(部 == "鏡1",), names=list(rest) or None); bad = sum(d.values()); print("違い", bad); sys.exit(1 if bad else 0)
    if 部 == "後":
        d4, n4, moved = test_cut(); print(f"(4) 出た分より後を消しても同じか 60 場面、{n4} 回。違い {len(d4)}", d4[:5]); print("    中で xA と違う所で出た回の数", dict(moved)); sys.exit(1 if d4 else 0)
    E = examples(); cnt = {}
    bad = []
    for e in E:
        for mirror in (False, True):
            d = check_example(e, mirror)
            if d: bad.append((e["x"], e["name"], "売り" if mirror else "買い", d))
        cnt[e["x"]] = cnt.get(e["x"], 0) + 1
    print(f"(1) 手の例 {len(E)} 個(買いと、鏡に写した売り)。違い {len(bad)}。番号ごとの数 {min(cnt.values())}〜{max(cnt.values())}、番号 {len(cnt)}")
    for d in bad[:30]: print("   ", d)
    miss = []
    for mut in ("向き逆", "先を見る"):
        MUT.clear(); MUT.add(mut); caught = {}
        for x in ALL:
            caught[x] = sum(check_example(e, mirror) is not None for e in E if e["x"] == x for mirror in (False, True))
        MUT.clear()
        miss += [(mut, x) for x, v in caught.items() if not v]
        print(f"(2) わざと間違え「{mut}」: 落ちた例の数 " + " ".join(f"{x}:{v}" for x, v in caught.items()))
    print("    落ちなかった番号:", miss or "無し")
    d3, n3 = test_neutral(); print(f"(3) 何もしない決まりと royal の sim(xA)の比べ {n3} 回。違い {len(d3)}", d3[:5])
    d4 = []
    if 部 == "全部":
        d4, n4, moved = test_cut(); print(f"(4) 出た分より後を消しても同じか {n4} 回。違い {len(d4)}", d4[:5]); print("    中で xA と違う所で出た回の数", dict(moved))
        print("鏡の試し"); bad += [k for k, v in test_mirror().items() if v]
    d5, n5 = test_ha(); print(f"(5) X9 の時点と step_ha_build.points: 150 場面、時点あり {n5}。違い {len(d5)}", d5[:5])
    d6, n6, legs = test_ride(); print(f"(6) xR と step_pm_prob.ride: {n6} 場面、入り直し {legs} 回。違い {len(d6)}", d6[:5])
    d7 = test_a1(); print("(7) A1 の手の例 3 個。違い", len(d7), d7)
    sys.exit(1 if bad or miss or d3 or d4 or d5 or d6 or d7 else 0)


# ================ 本物: 入る時までに決まる物だけ ================
def read(name):
    return pd.read_csv(TAB / name, comment="#", dtype=str, keep_default_na=False)


def k08_map(main):
    """45 項目の表の元(step_ck_plan3 の K08: e2・c = step_ck_items(+add4)、c_cf = step_cx2_trirows5)。"""
    it = read("step_ck_items.csv.gz").set_index("id").K08.to_dict(); it.update(read("step_dw6_add4__step_ck_items.csv").set_index("id").K08.to_dict())
    tr = read("step_cx2_trirows5.csv.gz").set_index("id").K08.to_dict()
    return {x.id: (tr if x.形 == "c_cf" else it).get(x.id, "分からない") for x in main}


def load_m1():
    """1 分足(2022〜2024-01)。2024-02-01 以後は読んだらすぐ捨てる。"""
    L = []
    cols = ["DateTime", "BidOpen", "BidHigh", "BidLow", "BidClose", "AskOpen"]
    for y in (2022, 2023, 2024):
        x = pd.read_csv(ROOT / f"data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz", usecols=cols)
        x["t"] = pd.to_datetime(x.DateTime, format="%m/%d/%Y %H:%M:%S.%f")
        L.append(x[x.t < pd.Timestamp("2024-02-01")].drop(columns="DateTime"))
    return pd.concat(L).sort_values("t").drop_duplicates("t").reset_index(drop=True)


def closes(m1, tf):
    """足の (閉じた時刻, 終値)。区切りは土台と同じ。"""
    if tf == 60:
        g = m1.groupby(m1.t.dt.floor("60min").values).BidClose.last()
        end = pd.DatetimeIndex(g.index) + pd.Timedelta("1h")
    else:
        ny = m1.t.dt.tz_localize("UTC").dt.tz_convert("America/New_York").dt.tz_localize(None)
        g = m1.groupby((ny + pd.Timedelta("7h")).dt.floor("4h").values).BidClose.last()
        start = pd.DatetimeIndex(g.index); local = start - pd.Timedelta("7h"); keep = ~np.asarray((local.dayofweek == 4) & (local.hour >= 17))
        g, start = g[keep], start[keep]
        end = (start + pd.Timedelta("4h") - pd.Timedelta("7h")).tz_localize("America/New_York", ambiguous=True, nonexistent="shift_forward").tz_convert("UTC").tz_localize(None)
    return end.values.astype("datetime64[ns]"), g.values.astype(float)


def 前を残す(X, out):
    """前の表と答えが違う列は、前の答えを `_前` の名前で残す(IDEA_PLAN 直し 1)。"""
    import io
    if not out.exists(): return X
    old = pd.read_csv(out, comment="#", dtype=str, keep_default_na=False)
    new = pd.read_csv(io.StringIO(X.to_csv(index=False)), dtype=str, keep_default_na=False)
    assert list(old.id) == list(new.id)
    add = {}
    for c in old.columns:
        if c.endswith("_前"): add[c] = old[c]
        elif c + "_前" not in old.columns and (c not in new.columns or (old[c] != new[c]).any()): add[c + "_前"] = old[c]
    return pd.concat([X.reset_index(drop=True), pd.DataFrame(add)], axis=1)


def rows_of(main, 指標, K08, m1):
    """入る時までに決まる物だけの行。m1 は入る時より後を消してあってよい(test の後を消す確かめ)。"""
    t = m1.t.values.astype("datetime64[ns]"); spread = (m1.AskOpen - m1.BidOpen).values
    usual = usual_spread(type("_", (), dict(p=dict(AskOpen=m1.AskOpen.values, BidOpen=m1.BidOpen.values), t=t, n=len(t))))
    H = {}
    for tf in (60, 240):
        end, c = closes(m1, tf); H[tf] = (end, c, pd.Series(c).rolling(20).mean().values)
    rows = []
    for sc in main:
        T, s, E = sc.入る時刻, sc.s, sc.入る値段; W_ = abs(E - sc.損切り); 道 = abs(sc.利確 - E); pips = lambda v: round(100 * v, 1)
        o = dict(id=sc.id, 向き="買い" if s > 0 else "売り", 入る時刻_utc=str(T)[:16], 主_損切りpips=pips(W_), 主_利確pips=pips(道), 主_倍率=round(道 / W_, 2))
        o.update(X1_合図の値段=round(E + s * W_, 3), X1_合図pips=pips(W_), X1_後の損切り=round(E, 3), X1_後の損切りが主より近いpips=pips(W_))
        o.update(X2_合図の値段=round(E + s * 1.5 * W_, 3), X2_合図pips=pips(1.5 * W_), X2_後の損切り=round(E + s * .5 * W_, 3), X2_後の損切りが主より近いpips=pips(1.5 * W_))
        o.update(X3_合図の値段=round(E + s * W_, 3), X3b_利確="無し")
        o.update(X4_合図の値段=round(E + s * .8 * 道, 3), X4_合図pips=pips(.8 * 道), X4_後の損切り=round(E + s * .5 * 道, 3), X4_後の損切りが主より近いpips=pips(W_ + .5 * 道))
        at6 = X6_at(指標, T)
        o.update(X6_降りる予定_utc="" if at6 is None or at6 - T > np.timedelta64(7, "D") else str(at6)[:16], X6_入った時もう60分内="○" if X6_もう過ぎ(指標, T) else "×")
        for tf, nm in ((60, "X8_1時間足"), (240, "X8_4時間足")):
            end, c, ma = H[tf]; j = int(np.searchsorted(end, T, "right")) - 1
            o[nm + "_入る時の側"] = "分からない" if j < 19 else ("同じ側" if s * (c[j] - ma[j]) >= 0 else "逆側")
        o.update(X10_半分の値段=round(E + s * .5 * W_, 3))
        a13 = X13_at(T)
        o.update(X13_降りる予定_utc="" if a13 is None else str(a13)[:16], X13_入った時もう最後の1時間="○" if a13 is None else "×")
        o.update(X14_60分の損切り=round(E - s * .5 * W_, 3), X14_60分の損切りpips=pips(.5 * W_), X14_主より近いpips=pips(.5 * W_), X14_60分の倍率=round(道 / (.5 * W_), 2))
        k = int(np.searchsorted(t, T)); assert t[k] == T, sc.id
        u = usual(T)
        o.update(X16_K08=K08[sc.id], X16_使う降り方="xB" if K08[sc.id] == "×" else "主", X18_ふだんの差pips="" if u is None else pips(u), X18_入る時の差pips=pips(spread[k]))
        o["利確が主の損切りの2倍に足りない"] = "○" if 道 < 2 * W_ - 1e-9 else "×"
        rows.append(o)
    return rows


def table():
    out = TAB / "step_ix_bx.csv.gz"
    sys.path.insert(0, str(CODE))
    from step_dw6_k03_by_designer import windows
    指標 = sorted({np.datetime64(a, "ns") for _, _, a, _ in windows()})
    main = B.主の場面(); K08 = k08_map(main); m1 = load_m1()
    rows = rows_of(main, 指標, K08, m1)
    X = 前を残す(pd.DataFrame(rows), out)
    with pd.io.common.get_handle(out, "w", compression={"method": "gzip", "mtime": 0}) as f:
        f.handle.write("# 実験。観測専用 / 売買未使用。手順IX BX。形 X1〜X18 の、入る時までに決まる物だけ(勝ち負け・降りた所は無い)。作り方 code/step_ix_bx.py table\n"); X.to_csv(f.handle, index=False)
    print("場面", len(X), "(入る所は主と同じ。作れる場面の数は主と同じ)")
    q = lambda s: "最小 %.1f / 4分の1 %.1f / まん中 %.1f / 4分の3 %.1f / 最大 %.1f" % tuple(np.percentile(s.astype(float), [0, 25, 50, 75, 100]))
    for c in ("主_損切りpips", "主_利確pips", "X1_合図pips", "X2_合図pips", "X4_合図pips", "X4_後の損切りが主より近いpips", "X14_60分の損切りpips", "X18_ふだんの差pips"):
        v = X[c][X[c].astype(str) != ""]; print(c, len(v), q(v))
    for c in ("X6_入った時もう60分内", "X8_1時間足_入る時の側", "X8_4時間足_入る時の側", "X13_入った時もう最後の1時間", "X16_K08", "X16_使う降り方", "利確が主の損切りの2倍に足りない"):
        print(c, X[c].value_counts().to_dict())
    print("X6 降りる予定が7日以内にある", int((X.X6_降りる予定_utc != "").sum()))


def cut(budget=45):
    """入る時より後の分足を消して(入る分は始値だけ残す)、表の行が同じか。本物の入る時までの物だけ。60 行以上。"""
    import time
    t0 = time.time(); sys.path.insert(0, str(CODE))
    from step_dw6_k03_by_designer import windows
    指標 = sorted({np.datetime64(a, "ns") for _, _, a, _ in windows()})
    main = B.主の場面(); K08 = k08_map(main); m1 = load_m1(); t = m1.t.values.astype("datetime64[ns]")
    old = pd.read_csv(TAB / "step_ix_bx.csv.gz", comment="#", dtype=str, keep_default_na=False).set_index("id")
    rng = np.random.RandomState(20270103); by = {x.id: x for x in main}
    pick = list(rng.choice(sorted(by), 60, replace=False))
    for col in ("X6_入った時もう60分内", "X13_入った時もう最後の1時間"):
        on = [i for i in old.index[old[col] == "○"] if i not in pick]; pick += list(rng.choice(on, min(5, len(on)), replace=False)) if on else []
    bad = []; n = 0
    for i in pick:
        if time.time() - t0 > budget: break
        sc = by[i]; k = int(np.searchsorted(t, sc.入る時刻)); assert t[k] == sc.入る時刻
        part = m1.iloc[max(0, k - 70000):k + 1].copy()            # 約 2 か月前から、入る分まで
        part.loc[part.index[-1], ["BidHigh", "BidLow", "BidClose"]] = np.nan
        o = rows_of([sc], 指標, K08, part)[0]; n += 1
        diff = [c for c, v in o.items() if c != "id" and str(v) != old.loc[i][c]]
        if diff: bad.append((i, [(c, o[c], old.loc[i][c]) for c in diff]))
    print("後の足を消して作り直し", n, "/", len(pick), "行で違い", len(bad), bad[:5])


# ================ 作り物の例の図 ================
def fig():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    sys.path.insert(0, str(ROOT / "scripts"))
    import picture_gate
    plt.rcParams["font.family"] = "IPAGothic"; plt.rcParams["axes.unicode_minus"] = False
    out = ROOT / "docs/research/v7_scenes/step_ix/IX_BX_01.png"
    if out.exists(): out = out.with_name("IX_BX_01_v2.png")
    if out.exists(): raise SystemExit(f"もうある {out}")
    E = examples(); pick = {x: next(e for e in E if e["x"] == x) for x in ALL}
    fg, axes = plt.subplots(6, 3, figsize=(15, 19), dpi=85)
    titles = dict(X1="1倍で入った値段へ", X2="1.5倍で0.5倍を守る", X3="5分足の押し安値へ追う", X4="利確の8割で半分を守る", X5="大きい逆の足", X6="指標の60分前", X7="伸びの食い違い",
                  X8="1時間足の20本平均の逆", X9="足踏みが長い(得なら降りる)", X10="切り下がる山が2つ", X11="反対向きの場面", X12="円とドルが両方逆", X13="週末の前",
                  X14="60分だけ損切り半分", X15="24時間で損なら降りる", X16="K08が×なら押し安値割れ", X17="3つに分けて持つ", X18="差が広い分は待つ")
    log = []; orig = B._C.損切りを

    def spy(c, px, 良くなる方だけ=False):
        before = c._later_stop if c._later_stop is not None else c.損切り
        orig(c, px, 良くなる方だけ)
        after = c._later_stop if c._later_stop is not None else c.損切り
        if after != before: log.append((c.k + (1 if c._intrabar else 0), after))
    for ax, x in zip(axes.flat, ALL):
        e = pick[x]; log.clear(); B._C.損切りを = spy
        try: r = run_example(e, False)
        finally: B._C.損切りを = orig
        足 = make(e["items"], e["start"]); p = 足.p; at = e["at"]
        if x == "X17":
            ends = [(n, leg) for n, rr in zip(("xA", "xB", "xR"), r["中"]) for leg in [rr.get("回") or [rr]]]
            last = max(pt["足"] for _, legs in ends for l in legs for pt in l["部分"])
        else: last = r["部分"][-1]["足"] if r["部分"] else 足.n - 1
        a = max(at - {"X8": 300, "X15": 0}.get(x, 25), 0); b = min(last + 6, 足.n)
        step = max(1, int(np.ceil((b - a) / 80)))
        pos = lambda k: (k - a) / step
        for i, k in enumerate(range(a, b, step)):
            o_, c_ = p["BidOpen"][k], p["BidClose"][min(k + step, b) - 1]; hi = p["BidHigh"][k:min(k + step, b)].max(); lo = p["BidLow"][k:min(k + step, b)].min()
            col = "#138a36" if c_ >= o_ else "#c62828"
            ax.vlines(i + .5, lo, hi, color=col, lw=.8); ax.add_patch(plt.Rectangle((i + .15, min(o_, c_)), .7, max(abs(c_ - o_), .0015), color=col))
        n = (b - a) / step
        ax.axvline(pos(at), color="#999999", lw=.8, ls=":")
        ax.hlines(e["tp"], pos(at), n, color="#7a00cc", lw=1.2); ax.text(n, e["tp"], "利確", color="#7a00cc", fontsize=8, va="center")
        ax.hlines(e["stop"], pos(at), n, color="#888888", lw=1.0, ls="--"); ax.text(n, e["stop"], "主の損切り", color="#666666", fontsize=8, va="center")
        path = [(at, e["stop"])] + log
        if log:
            xs = [pos(k) for k, _ in path] + [pos(last + 1)]; ys = [v for _, v in path]
            ax.step(xs, ys + [ys[-1]], where="post", color="#d96c00", lw=1.8)
            ax.annotate("形の損切り", (pos(path[1][0]), path[1][1]), xytext=(-3, 2), textcoords="offset points", color="#d96c00", fontsize=8, ha="right", va="bottom")
        ax.plot(pos(at) + .5, 100.0, "*", ms=11, color="black"); ax.text(pos(at) + 1, 100.0, picture_gate.entry_label(1, 100.0, e["stop"], e["tp"]), fontsize=8, va="top")
        if x == "X17":
            seen = {}
            for name, legs in ends:
                for j, l in enumerate(legs):
                    for pt in l["部分"]:
                        key = (pt["足"], pt["値段"]); seen.setdefault(key, []).append(name + (f"の{j + 1}回目" if name == "xR" else ""))
            for (k, px), names in seen.items():
                ax.plot(pos(k) + .5, px, "o", ms=7, mfc="none", mec="#0050c8", mew=1.8); ax.text(pos(k), px, "・".join(names) + "が出る", color="#0050c8", fontsize=7.5, va="bottom", ha="right")
            if len(ends[2][1]) > 1:
                l0 = ends[2][1][0]["部分"][-1]["足"]
                k2 = next(k for k in range(l0 + 1, 足.n) if p["BidOpen"][k] == 100.01 and p["BidClose"][k - 1] == 100.01)
                ax.plot(pos(k2) + .5, 100.01, "^", ms=8, color="#0050c8"); ax.text(pos(k2), 100.01, "xR入り直し", color="#0050c8", fontsize=7.5, va="top", ha="right")
            res = f"3つの平均 {r['R']:+.2f}R"
        else:
            pt = r["部分"][-1]
            ax.plot(pos(pt["足"]) + .5, pt["値段"], "o", ms=9, mfc="none", mec="#0050c8", mew=2)
            ax.annotate(f"ここで降りる {pt['値段']:.2f}", (pos(pt["足"]) + .5, pt["値段"]), xytext=(-4, -15), textcoords="offset points", color="#0050c8", fontsize=8.5, ha="right")
            res = f"{r['R']:+.2f}R"
        if x == "X6": ax.text(pos(pt["足"]), .04, "指標の60分前", transform=ax.get_xaxis_transform(), fontsize=8, rotation=90, va="bottom")
        if x == "X11": ax.text(pos(pt["足"]), .04, "反対の場面が出た", transform=ax.get_xaxis_transform(), fontsize=8, rotation=90, va="bottom")
        if x == "X12": ax.text(pos(pt["足"]), .04, "円もドルも逆", transform=ax.get_xaxis_transform(), fontsize=8, rotation=90, va="bottom")
        ticks = [0, n - 1]
        jst = lambda i: (pd.Timestamp(足.t[min(int(a + i * step), 足.n - 1)]) + pd.Timedelta("9h")).strftime("%m/%d %H:%M")
        ax.set_xticks(ticks); ax.set_xticklabels([jst(i) for i in ticks], fontsize=7.5); ax.tick_params(axis="y", labelsize=7.5)
        ax.ticklabel_format(axis="y", useOffset=False); ax.set_xlim(-n * .04 - .5, n * 1.16)
        extra = {"X9": "", "X18": "(差が広い分の安値は切らない)", "X8": ""}.get(x, "")
        ax.set_title(f"{x} {titles[x]}{extra}  結果 {res}", fontsize=10)
    fg.suptitle("作り物の値段で描いた X1〜X18 の動き方の例(本物の相場ではない。買いの例。時刻は日本時間。緑=上げ・赤=下げ)\n黒い星=入る  紫=利確  灰の点線=主の損切り  橙=形が動かした損切り  青丸=降りる所\n"
                + picture_gate.headline(1, 100.0, 99.90, 100.30), fontsize=12)
    fg.tight_layout(rect=(0, 0, 1, .958))
    import io
    from PIL import Image
    buf = io.BytesIO(); fg.savefig(buf, format="png"); plt.close(fg)          # 色の数を減らして 300KB 以下にする
    out.parent.mkdir(parents=True, exist_ok=True); Image.open(buf).convert("RGB").quantize(64, dither=Image.Dither.NONE).save(out, optimize=True)
    print(out, out.stat().st_size)


if __name__ == "__main__":
    {"test": test, "table": table, "fig": fig, "cut": cut}.get((sys.argv[1:] or [""])[0], lambda *a: print(__doc__))(*sys.argv[2:])
