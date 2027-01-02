"""実験。観測専用 / 売買未使用。手順CN: 2本の数える道具を作り物の1分足だけで比べる。本物の値動きは読まない。勝ち負けの合計は出さない。
python -B step_cn_compare.py random|cases"""
import importlib.util
import sys
import tempfile
from collections import Counter
from pathlib import Path
sys.dont_write_bytecode = True
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parents[1]
SEED = 20270125


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


E = _load("cnE", "step_cn_engine.py"); D = _load("cnD", "royal_engine_by_designer.py")
COLS = [s + k for s in ("Bid", "Ask") for k in ("Open", "High", "Low", "Close")]


def both(df):
    """作り物の表から、2本の道具を作る。設計者の道具は読み込み先だけを作り物の CSV に差し替える(中身はそのまま)。"""
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / "synthetic.csv.gz"; x = df.copy(); x.insert(0, "DateTime", x.t.dt.strftime("%m/%d/%Y %H:%M:%S.%f")); x.drop(columns="t").to_csv(f, index=False)
        D.glob.glob = lambda _p: [str(f)]
        G = D.Engine()
    b = E.Bars(df, np.datetime64("2024-02-01T00:00", "ns")); F = E.five(b)
    assert len(G.t) == b.n and np.array_equal(G.t, b.t) and np.array_equal(G.e, F["end"]) and np.allclose(G.c, F["c"])
    return G, b, F


def frame(t, o, h, l, c, sp):
    o, h, l, c = (np.round(x, 3) for x in (o, h, l, c))
    v = dict(BidOpen=o, BidHigh=h, BidLow=l, BidClose=c, AskOpen=o + sp, AskHigh=h + sp, AskLow=l + sp, AskClose=c + sp)
    return pd.DataFrame({k: np.round(x, 3) for k, x in v.items()}).assign(t=t)


def synthetic(seed):
    """約5週間。週末なし、穴(数分〜1日余)、窓(始値の飛び)、大きな足、スプレッドの開き。"""
    R = np.random.RandomState(seed); t = pd.date_range("2022-03-01", "2022-04-08", freq="1min", inclusive="left")
    keep = ~(((t.dayofweek == 4) & (t.hour >= 22)) | (t.dayofweek == 5) | ((t.dayofweek == 6) & (t.hour < 22)))
    for _ in range(60):
        a = R.randint(0, len(t) - 2000); keep[a:a + int(R.choice([3, 20, 90, 600, 1600]))] = False
    t = t[keep]; n = len(t); o = np.empty(n); c = np.empty(n); px = 130.0
    for i in range(n):
        jump = R.normal(0, .25) if (i and t[i] - t[i - 1] > pd.Timedelta("1min")) or R.rand() < .002 else 0.0
        o[i] = px + jump; c[i] = o[i] + R.normal(0, .018) * (4 if R.rand() < .01 else 1); px = c[i]
    wide = np.where(R.rand(n) < .01, 6, 1)
    h = np.maximum(o, c) + R.exponential(.008, n) * wide; l = np.minimum(o, c) - R.exponential(.008, n) * wide
    spike = R.rand(n) < .008                          # 同じ足で両方に届く場面を作る: 上下に長い足
    h = h + spike * R.uniform(.1, .6, n); l = l - spike * R.uniform(.1, .6, n)
    sp = np.round(np.where(R.rand(n) < .02, R.uniform(.02, .12, n), R.uniform(.002, .012, n)), 3)
    return frame(t, o, h, l, c, sp)


def norm(k, px, why):
    if why in ("まだ", E.OPEN) or k is None: return ("まだ", "", "")
    return (int(k), f"{float(px):.3f}", why)


def run_designer(G, side, mode, k0, entry, stop, tp, line, re):
    ln = lambda j, t: line[j]
    why, k, px, j = G.sim(side, k0, stop, tp, mode, ln)
    legs = [norm(k, px, mode if why == "形" else why)]
    if re and why == "形":
        q = G.reenter(side, k0, (why, k, px, j), stop, tp)
        if q is not None:
            w2, k2, p2, _ = G.sim(side, q[0], q[2], tp, "xA" if re == "hold" else mode, ln)
            legs.append((q[0], f"{q[1]:.3f}", f"{q[2]:.3f}")); legs.append(norm(k2, p2, mode if w2 == "形" else w2))
    return legs


def run_mine(b, F, side, mode, k0, entry, stop, tp, line, atr, re):
    out = E.trade(b, F, side, mode, k0, entry, stop, tp, line, atr, re or None)
    legs = [norm(out[0]["i_out"], out[0]["px_out"], out[0]["why"])]
    if len(out) == 2:
        x = out[1]; legs.append((int(x["i_in"]), f"{x['px_in']:.3f}", f"{x['stop']:.3f}")); legs.append(norm(x["i_out"], x["px_out"], x["why"]))
    return legs


# ---- 違いの原因: 私の道具の読みを1つずつ設計者の読みに替えて、答えが一致するかを見る ----
ORIG = dict(exit_xA=E.exit_xA, touched=E.touched, last_swing=E.last_swing, run=E.run)


def swing_before(F, side, j):
    """右2本が j より前に終わった物だけ(設計者の読み)。"""
    return ORIG["last_swing"](F, side, j - 1)


def xA_fill(entry_gap_open, target_at_tp, stop_first):
    def f(b, side, i0, stop, target):
        o, h, l = (b.exit_px(side, k) for k in "ohl")
        for j in range(i0, b.n):
            adverse, favor = (l[j], h[j]) if side > 0 else (h[j], l[j])
            gap_ok = j > i0
            s_open = side * (o[j] - stop) <= 1e-9 and (gap_ok or entry_gap_open); t_open = side * (o[j] - target) >= -1e-9 and gap_ok
            s_any = side * (adverse - stop) <= 1e-9; t_any = side * (favor - target) >= -1e-9
            if s_open: return j, float(o[j]), E.STOP
            if stop_first and s_any: return j, float(stop), E.STOP
            if t_open: return j, float(target if target_at_tp else o[j]), E.TARGET
            if s_any: return j, float(stop), E.STOP
            if t_any: return j, float(target), E.TARGET
        return None, None, E.OPEN
    return f


def run_shape_first(b, F, side, mode, i0, stop, target, line, atr5):
    """合図の次の足の始値が損切り・利確を越えていても、形で降りたと書く(設計者の読み)。"""
    e = E.exit_xA(b, side, i0, stop, target)
    if mode != "xA":
        for j in E.signal(b, F, side, mode, i0, line, atr5):
            k = b.first_at(F["end"][j])
            if k >= b.n or (e[0] is not None and e[0] < k): break
            return k, float(b.exit_px(side, "o")[k]), mode, j
    return (*e, None)


PATCH = {"T 私の道具の小数の丸め(ちょうど届いたを見落とす)": dict(exit_xA=xA_fill(False, False, False)),
         "A 押し安値の確定(合図の足を右2本目に使うか)": dict(last_swing=swing_before),
         "B 入った足の始値がもう損切りの外": dict(exit_xA=xA_fill(True, False, False)),
         "C 利確を始値が越えた時の値段(始値か利確の値段か)": dict(exit_xA=xA_fill(False, True, False)),
         "D 利確の外で始まり同じ足で損切りにも届く(どちらが先か)": dict(exit_xA=xA_fill(False, False, True)),
         "E 降りる足の始値が損切り・利確の外(理由の名前)": dict(run=run_shape_first)}
ALL = dict(last_swing=swing_before, exit_xA=xA_fill(True, True, True), run=run_shape_first)


def patched(patch, fn):
    for k, v in patch.items(): setattr(E, k, v)
    try: return fn()
    finally:
        for k, v in ORIG.items(): setattr(E, k, v)


def case_defs():
    """手で作った12場面。答えは値動きを作る前に紙で決めた(PREREG 19行と SPEC 22〜28行)。値は (足の番号, 値段, 理由)。"""
    S, T, N = E.STOP, E.TARGET, ("まだ", "", "")
    buy = dict(side=1, mode="xA", re="", stop=129.9, tp=130.3, line=129.0, start="2022-03-01 00:00", edits=[], holes=[])
    c = lambda name, want, **k: dict(buy, name=name, want=want, **k)
    return [
        c("1 買い 利確に届く", [(205, "130.300", T)], edits=[(205, 205, dict(h=130.31))]),
        c("2 買い 損切りに届く", [(205, "129.900", S)], edits=[(205, 205, dict(l=129.89))]),
        c("3 同じ足で両方", [(205, "129.900", S)], edits=[(205, 205, dict(h=130.31, l=129.89))]),
        c("4 週末の窓が損切りの外", [(206, "129.700", S)], start="2022-03-04 18:39", holes=[(206, 2 * 24 * 60)], edits=[(206, 260, dict(o=129.7, h=129.7, l=129.7, c=129.7))]),
        c("5 穴の後の窓が利確の外", [(206, "130.500", T)], holes=[(206, 120)], edits=[(206, 260, dict(o=130.5, h=130.5, l=130.5, c=130.5))]),
        c("6 売り Ask だけが損切りに届く", [(205, "130.100", S)], side=-1, stop=130.1, tp=129.7, edits=[(205, 205, dict(h=130.095))]),
        c("7 買い Ask だけが利確に届く", [N], edits=[(205, 205, dict(h=130.295))]),
        c("8 入った足の始値がもう損切りの外", [(200, "130.000", S)], stop=130.005),
        c("9 穴の後で内側に開いて損切り", [(206, "129.900", S)], holes=[(206, 120)], edits=[(206, 206, dict(o=129.95, h=129.95, l=129.89, c=129.95))]),
        c("10 期間の後の足でしか届かない", [N], start="2024-01-31 20:00", edits=[(250, 260, dict(h=130.4))]),
        c("11 xB 押し安値を終値で割る", [(215, "129.940", "xB")], mode="xB", edits=[(175, 179, dict(l=129.95)), (210, 299, dict(o=129.94, h=129.94, l=129.94, c=129.94)), (210, 210, dict(o=130.0, h=130.0))]),
        c("12 xD で降りて入り直し利確", [(215, "129.940", "xD"), (230, "130.060", "129.930"), (235, "130.400", T)], mode="xD", re="hold", tp=130.4, line=129.98,
          edits=[(210, 210, dict(l=129.94, c=129.94)), (211, 214, dict(o=129.94, h=129.94, l=129.94, c=129.94)), (215, 219, dict(o=129.94, h=129.945, l=129.94, c=129.945)),
                 (220, 224, dict(o=129.96, h=129.96, l=129.96, c=129.96)), (225, 229, dict(o=129.96, h=130.05, l=129.96, c=130.05)), (230, 299, dict(o=130.05, h=130.05, l=130.05, c=130.05)), (235, 235, dict(h=130.41))]),
    ]


def case_frame(x):
    n = 300; t = pd.date_range(x["start"], periods=n, freq="1min")
    off = np.zeros(n, "timedelta64[m]")
    for at, minutes in x["holes"]: off[at:] += np.timedelta64(minutes, "m")
    t = t + pd.to_timedelta(off)
    v = {k: np.full(n, 130.0) for k in "ohlc"}
    for a, b_, d in x["edits"]:
        for k, val in d.items(): v[k][a:b_ + 1] = val
    v["h"] = np.maximum.reduce([v["h"], v["o"], v["c"]]); v["l"] = np.minimum.reduce([v["l"], v["o"], v["c"]])
    return frame(t, v["o"], v["h"], v["l"], v["c"], .01)


def cases_part():
    old = _load("cnE2", "step_cn_engine_v2.py"); out = []
    fmt = lambda legs: " → ".join("まだ" if g[0] == "まだ" else "足{} {} {}".format(*g) for g in legs)
    for x in case_defs():
        df = case_frame(x); G, b, F = both(df); k0 = 200; side = x["side"]; entry = float(b.entry_px(side, "o")[k0]); line = np.full(len(F["c"]), x["line"])
        theirs = run_designer(G, side, x["mode"], k0, entry, x["stop"], x["tp"], line, x["re"])
        mine = run_mine(b, F, side, x["mode"], k0, entry, x["stop"], x["tp"], line, G.atr, x["re"])
        now = E.trade; E.trade = old.trade
        before = run_mine(b, F, side, x["mode"], k0, entry, x["stop"], x["tp"], line, G.atr, x["re"]); E.trade = now
        want = x["want"]
        out.append(dict(場面=x["name"], 向き="買い" if side > 0 else "売り", 降り方=x["mode"], 入り直し=x["re"], 損切り=x["stop"], 利確=x["tp"], 決めた答え=fmt(want),
                        設計者の道具=fmt(theirs), 係の道具_直す前=fmt(before), 係の道具_直した後=fmt(mine), 設計者_合う="○" if theirs == want else "×",
                        直す前_合う="○" if before == want else "×", 直した後_合う="○" if mine == want else "×"))
    t = pd.DataFrame(out); t.to_csv(HERE / "tables" / "step_cn_cases.csv", index=False)
    print(t[["場面", "決めた答え", "設計者の道具", "係の道具_直す前", "係の道具_直した後"]].to_string(index=False))
    print("合う数 設計者", (t.設計者_合う == "○").sum(), "直す前", (t.直す前_合う == "○").sum(), "直した後", (t.直した後_合う == "○").sum(), "/", len(t))


def random_part():
    R = np.random.RandomState(SEED); n_try = 0; cnt = Counter(); cause = Counter(); example = {}; kinds = Counter()
    for world in range(4):
        df = synthetic(SEED + world); G, b, F = both(df); atr = G.atr
        for _ in range(110):
            k0 = int(R.randint(300, b.n - 3000)); line_off = R.uniform(-.08, .08)
            for side in (1, -1):
                entry = float(b.entry_px(side, "o")[k0]); d_s = R.uniform(.008, .3); d_t = R.uniform(.02, .9)
                stop = round(entry - side * d_s, 3); tp = round(entry + side * d_t, 3); line = round(float(b.bo[k0]) - side * abs(line_off), 3) + (k0 % 5 - 2) * .002 * (np.arange(len(F["c"])) - np.searchsorted(F["end"], b.t[k0], "right"))   # 斜めの線も混ぜる
                o, h, l = (b.exit_px(side, k) for k in "ohl"); kinds["入った足の始値が損切りの外"] += int(side * (o[k0] - stop) <= 0)
                k = E.exit_xA(b, side, k0, stop, tp)[0]
                if k is not None:
                    kinds["降りた足の前が穴・週末"] += int(k > k0 and b.t[k] - b.t[k - 1] > E.ONE)
                    kinds["始値がもう損切りの外(窓)"] += int(k > k0 and side * (o[k] - stop) <= 0); kinds["始値がもう利確の外(窓)"] += int(k > k0 and side * (o[k] - tp) >= 0)
                    kinds["同じ足で両方"] += int(side * ((l if side > 0 else h)[k] - stop) <= 0 and side * ((h if side > 0 else l)[k] - tp) >= 0)
                for mode in ("xA", "xB", "xC", "xD"):
                    for re in ("", "hold", "same"):
                        n_try += 1
                        theirs = run_designer(G, side, mode, k0, entry, stop, tp, line, re)
                        call = lambda: run_mine(b, F, side, mode, k0, entry, stop, tp, line, atr, re)
                        mine = call(); cnt["入り直しが起きた"] += len(theirs) == 3
                        if mine == theirs: continue
                        cnt["違い"] += 1
                        hit = [name for name, p in PATCH.items() if patched(p, call) == theirs]
                        key = hit[0] if hit else ("F 2つ以上が重なる" if patched(ALL, call) == theirs else "G 分からない")
                        cause[key] += 1
                        example.setdefault(key, (world, k0, side, mode, re, entry, stop, tp, mine, theirs))
    print("通した回数", n_try, dict(cnt)); print("入れた場面の数(買い売りごと)", dict(kinds))
    for k, v in sorted(cause.items()): print(v, k); print("   例", example[k])


if __name__ == "__main__":
    {"random": random_part, "cases": cases_part}[sys.argv[1]]()
