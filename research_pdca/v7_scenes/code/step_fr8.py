"""実験。観測専用 / 売買未使用。決め 68: 「場面の足」はどの項目も、場面を見つけた時の表(items45)の tf の足 1 つ(三角は三角の足。後で足した 4 行は今の表のまま)。
K14 -> tables/step_fa4_k14.csv.gz(step_fa2_cols と同じ列) / K45・平均線・問4 -> tables/step_it4_k45.csv.gz(step_it3_cols と同じ列 + K45 の内訳)。今の表は変えない。勝ち負けは読まない。
code/ で python3 -B step_fr8.py k14 秒 | k45 秒 | check 秒 | blind | two(k14・k45・check は途中から続く)"""
import gzip, importlib.util, pickle, sys, time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"; ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE / "code"), str(HERE.parent / "v7_reading/code")]
import numpy as np, pandas as pd
import step_marks as SM
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/fr8"); ADDED = ("R0625", "R2410", "R2444", "X5027")
K14C = ("K14_足", "K14_足の決め方", "K14_main", "K14_前の作り", "K14_main_値段", "K14_前の値段", "K14_main_山谷の足", "K14_main_割った足", "K14_main_理由", "K14_抜けた幅pips", "K14_割った足", "K14_main_理由_前")
T0 = time.time()


def load(n, p):
    sp = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(sp); sys.modules[n] = m; sp.loader.exec_module(m); return m


rd = lambda n: pd.read_csv(TAB / f"{n}.csv.gz", comment="#", dtype=str, keep_default_na=False)


def rows():
    M = rd("step_dw7_main"); it = pd.concat([rd(f"items45_{p}") for p in ("halfyear", "2y_extra")]).set_index("id").tf.to_dict()
    old = rd("step_fa2_cols").set_index("id"); out = []
    for r in M.to_dict("records"):
        i = r["id"]; own = r["形"] == "e2" and i not in ADDED
        out.append(dict(id=i, 形=r["形"], sg=1 if r["向き"] == "買い" else -1, T=r["入る時刻_utc"][:16], side=r["向き"], tf=it[i] if own else old.at[i, "K14_足"], own=own, 組=r["組_合わせ"]))
    assert max(x["T"] for x in out) < "2024-02-01"
    return out


def k14_one(A, W, d, r):  # K14
    T = np.datetime64(r["T"], "ns"); sg, tf = r["sg"], r["tf"]; old, new = A.both(d, T, sg, tf)
    diff = old["px"] != new["px"]; word = "安値" if sg > 0 else "高値"
    o = dict(K14_足=tf, K14_main=new["ans"], K14_前の作り=old["ans"], K14_main_値段=str(new["px"]), K14_前の値段=str(old["px"]), K14_main_山谷の足=new["t"], K14_main_割った足=new["brk"],
             K14_main_理由_前=f"{tf}の両端の足の中を1分足の順番で見て{word}を足した: {old['px']}→{new['px']}" if diff else "")
    o["K14_抜けた幅pips"] = o["K14_割った足"] = ""
    if new["px"] != "":
        v, t = W.width(d, tf, float(new["px"]), new["t"], T, sg); o["K14_抜けた幅pips"], o["K14_割った足"] = str(v), t if v > 0 else ""
    low, verb = ("押し安値", "割") if sg > 0 else ("戻り高値", "越え"); foot = dict(M5="5分足", M15="15分足")[tf]
    s = ""
    if new["ans"] == "○": s = f"{low} {new['px']}({new['t']} UTC の足)を、{foot}の終値で" + ("割っていない" if sg > 0 else "越えていない")
    elif new["ans"] == "×":
        t = pd.Timestamp(new["brk"]); s = f"{low} {new['px']}({new['t']} UTC の足)を、{foot}の終値で{t.month}月{t.day}日{t.hour}時{t.minute:02d}分(UTC)に{'割った' if sg > 0 else '越えた'}"
    o["K14_main_理由"] = s + (f"。{o['K14_main_理由_前']}" if o["K14_main_理由_前"] else "")
    return o


def resumable(name, R, budget, make):
    p = WORK / f"{name}.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}
    todo = [r for r in R if r["id"] not in done]
    if todo:
        f = make()
        t = time.time()
        for r in todo:
            done[r["id"]] = f(r)
            if time.time() - t > budget: break
        p.write_bytes(pickle.dumps(done))
    print(name, len(done), "/", len(R), f"{time.time() - T0:.0f}s", flush=True)
    return done if len(done) == len(R) else None


def save(name, X, used, note):
    head = SM.write_head(TAB, used) + " / 実験。観測専用 / 売買未使用。決め68。勝ち負けは無い。" + note
    p = TAB / f"{name}.csv.gz"; data = gzip.compress((head + "\n" + X.to_csv(index=False)).encode(), mtime=0)
    assert not p.exists() or p.read_bytes() == data, f"{name} が別の中身である"
    p.write_bytes(data)


def table_k14(budget):
    R = rows(); A = load("fa2", HERE / "code/step_fa2_cols.py")

    def make():
        W = load("k14w", HERE / "code/step_fa2_k14w.py"); m1, c = A.S.load(A.A.CACHE); assert str(m1.t.max()) < "2024-02-01"; d = A.read.prep(c)
        return lambda r: k14_one(A, W, d, r)
    done = resumable("k14", R, budget, make)
    if not done: return
    old = rd("step_fa2_cols"); X = old.copy().set_index("id"); O = old.set_index("id")
    for r in R:
        o = done[r["id"]]
        for k, v in o.items(): X.at[r["id"], k] = v
        if O.at[r["id"], "K14_足"] != r["tf"]: X.at[r["id"], "K14_足の決め方"] = "場面を見つけた時の表の足(決め68)"
    X = X.reset_index()
    save("step_fa4_k14", X, [("step_fa2_cols", list(old.columns[1:])), ("step_dw7_main", ["形", "向き", "入る時刻_utc", "組_合わせ"])], "作り方 code/step_fr8.py k14")
    G = X.set_index("id"); bad = {r["id"]: [(k, O.at[r["id"], k], G.at[r["id"], k]) for k in O.columns if O.at[r["id"], k] != G.at[r["id"], k]] for r in R}
    bad = {i: v for i, v in bad.items() if v}
    print("step_fa2_cols と違う行", len(bad), {r["id"]: r["組"] for r in R if r["id"] in bad})
    for i, v in bad.items():
        for q in v: print(" ", i, q[0], "|", q[1][:70], "→", q[2][:70])


def k45_env():
    T2 = load("step_it2", HERE / "code/step_it2.py"); MI = load("mi", HERE.parent / "missing_items/code/items.py")
    m = T2.m1_bid(); return T2, MI, {tf: T2.closes(m, k) for tf, k in (("M5", 5), ("M15", 15))}


def k45_one(MI, bars, r):  # K45
    """step_it2 の K45 と step_it3 の平均線・問4 を、足 r['tf'] 1 つで。"""
    T = pd.Timestamp(r["T"]); sg, tf, side = r["sg"], r["tf"], r["side"]
    c = bars[tf]; c = c[c.index <= T].iloc[-1000:]; x = pd.DataFrame(dict(o=c, h=c, l=c, c=c))
    k = MI.k45(x, sg) if len(x) >= 140 else None; ms = MI.market_state(x); st = ms["state"]
    conv = lambda v: "まだ" if st == "スクイーズ" else {"yes": "○", "no": "×", "unknown": "分からない"}[v]
    ans = "分からない" if k is None else conv(k["value"]); foot = dict(M5="5分足", M15="15分足")[tf]; head = f"{foot}。"
    if st == "不明" and len(x) < 140: text = head + "足が140本に足りない → 分からない"
    elif st == "スクイーズ": text = head + "ボリンジャーの幅が直近120本の中で狭い(下から20%以内)。狭い間は待つ → まだ"
    elif st == "不明": text = head + "平均線はそろわず、レンジとも言えない(相場の状態が決まらない) → 分からない"
    elif st == "レンジ":
        rsi = float(MI.indicators(x)["rsi"].iat[-1])
        if rsi >= 70 or rsi <= 30: text = head + f"レンジ。RSI {rsi:.1f} を逆張りで読むと{side}に{'味方' if ans == '○' else '逆'} → {ans}"
        else: text = head + f"レンジ。RSI は中間なので MACD がシグナルの{side}の側にあるかで読むと{'ある' if ans == '○' else 'ない'} → {ans}"
    else:
        trend = 1 if ms["平均線の並び"] == "上向きにそろう" else -1; votes = sum(k["n"]["MACDの3点"].values()); ma = bool(k["n"]["平均線が向き"]); word = "上向き" if trend > 0 else "下向き"
        if trend != sg:
            ans = "分からない" if votes >= 2 else "×"
            text = head + f"平均線は{word}のトレンドで、{side}はその逆。平均線は味方に数えない。MACD は3点のうち{votes}点が味方 → {ans}"
        else:
            text = head + f"{word}のトレンドに{side}。終値と20本平均の傾きは{'味方' if ma else '味方でない'}、MACD は3点のうち{votes}点が味方"
            if ma and votes >= 2 and ans == "分からない": text += "。ただし値段は逆側のボリンジャーに沿って動いている"
            text += f" → {ans}"
    I = MI.indicators(x); g = lambda n: float(I[n].iat[-1])
    o = dict(K45_新=ans, K45_理由=text, K45_足=tf, K45_状態=st, K45_RSI=f"{g('rsi'):.1f}", K45_MACD=f"{g('mac'):+.3f}", K45_シグナル=f"{g('sig'):+.3f}", K45_ヒスト=f"{g('his'):+.3f}")
    order = {"上向きにそろう": 1, "下向きにそろう": -1, "そろわない": 0}[ms["平均線の並び"]] if "平均線の並び" in ms else None
    ma = MI.ma_side(x, sg); bb = MI.k45(x, sg)["n"]["ボリンジャー"] if len(x) >= 140 else ""
    walk = {"上へバンドウォーク": 1, "下へバンドウォーク": -1}.get(bb, 0)
    was_m = "分からない" if ma is None else "○" if ma else "×"
    was_q = "分からない" if ma is None or bb == "スクイーズ" else "○" if ma and walk != -sg else "×"
    if order is not None and order == -sg:
        t = f"{foot}。平均線の並びは{'上向き' if order > 0 else '下向き'}で、{side}はその逆。平均線は味方に数えない → ×"
        o.update(平均線_新="×", 平均線_理由=t, 問4_新="×", 問4_理由=t)
    else:
        how = "平均線の並びは入る向きと同じ" if order == sg else "平均線の並びはそろっていない(逆ではない)" if order == 0 else "足が足りず並びは読めない"
        h2 = f"{foot}。{how}。"
        tm = {"○": "終値が20本平均の入る向きの側で、傾きも入る向き → ○", "×": "終値の側か20本平均の傾きが入る向きでない → ×", "分からない": "足が足りない → 分からない"}[was_m]
        if was_q == "分からない": tq = "ボリンジャーが狭い間は待つ → 分からない" if bb == "スクイーズ" else "足が足りない → 分からない"
        elif was_q == "×" and ma: tq = "値段が逆側のボリンジャーに沿って動いている → ×"
        else: tq = tm
        o.update(平均線_新=was_m, 平均線_理由=h2 + tm, 問4_新=was_q, 問4_理由=h2 + tq)
    return o


def table_k45(budget):
    R = rows()

    def make():
        _T2, MI, bars = k45_env(); return lambda r: k45_one(MI, bars, r)
    done = resumable("k45", R, budget, make)
    if not done: return
    old = rd("step_it3_cols"); X = old.set_index("id").copy(); O = old.set_index("id"); extra = ["K45_足", "K45_状態", "K45_RSI", "K45_MACD", "K45_シグナル", "K45_ヒスト"]
    for k in extra: X[k] = ""
    for r in R:
        for k, v in done[r["id"]].items(): X.at[r["id"], k] = v
    X = X.reset_index()
    save("step_it4_k45", X, [("step_it3_cols", list(old.columns[1:])), ("step_dw7_main", ["形", "向き", "入る時刻_utc", "組_合わせ"]), ("step_fa4_k14", ["K14_足"])], "作り方 code/step_fr8.py k45")
    G = X.set_index("id"); bad = {r["id"]: [k for k in O.columns if O.at[r["id"], k] != G.at[r["id"], k]] for r in R}; bad = {i: v for i, v in bad.items() if v}
    print("step_it3_cols と違う行", len(bad), {r["id"]: r["組"] for r in R if r["id"] in bad})
    for i, v in bad.items():
        for k in v: print(" ", i, k, "|", O.at[i, k][:90], "→", G.at[i, k][:90])


# ---- 別の書き方(生の 1 分足から。items_text の K14・K45 の文のとおり) ----
def raw_m1():
    parts = []
    for y in (2022, 2023, 2024):
        x = pd.read_csv(ROOT / f"data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz", usecols=["DateTime", "BidHigh", "BidLow", "BidClose"])
        x.index = pd.to_datetime(x.pop("DateTime"), format="%m/%d/%Y %H:%M:%S.%f")
        parts.append(x[(x.index >= "2022-02-11") & (x.index < "2024-02-01")])
    return pd.concat(parts).sort_index()


def raw_bars(m, mins):
    g = m.groupby(m.index.floor(f"{mins}min")).agg(h=("BidHigh", "max"), l=("BidLow", "min"), c=("BidClose", "last"))
    return ((g.index + pd.Timedelta(minutes=mins)).values, g.index.values, g.h.values, g.l.values, g.c.values)


def raw_k14(m, B, T, sg, mins):
    end, start, h, l, c = B; n = int(np.searchsorted(end, np.datetime64(T, "ns"), "right"))
    hi, lo, cl = (h, l, c) if sg > 0 else (-l, -h, -c)
    P = [q for q in range(max(2, n - 500), n - 2) if hi[q] >= hi[q - 2:q + 3].max()]
    pair = None
    if P and n - 1 - P[-1] >= 2 and cl[n - 1] > hi[P[-1]] + 1e-9: pair = (P[-1], n - 1)
    else:
        for k in range(len(P) - 1, 0, -1):
            if hi[P[k]] > hi[P[k - 1]] + 1e-9 and P[k] - P[k - 1] >= 2: pair = (P[k - 1], P[k]); break
    if pair is None: return dict(ans="分からない", px="", t="", brk="")
    p, t = pair; cand = []
    for j in ([p] if True else []) + list(range(p + 1, t)) + [t]:
        if j in (p, t):
            a = np.searchsorted(m.index.values, start[j]); z = np.searchsorted(m.index.values, end[j]); s = m.iloc[a:z]
            if len(s) < 2: continue
            top = (s.BidHigh if sg > 0 else -s.BidLow).values; bot = (s.BidLow if sg > 0 else -s.BidHigh).values
            i_top, i_bot = int(top.argmax()), int(bot.argmin())
            if not (i_bot > i_top if j == p else i_bot < i_top): continue
        cand.append((float(lo[j]), j))
    v, j = min(cand); br = [k for k in range(j + 1, n) if cl[k] < v - 1e-9]
    ts = lambda k: str(end[k])[:16]
    return dict(ans="×" if br else "○", px=round(sg * v, 3), t=ts(j), brk=ts(br[0]) if br else "")


def raw_k45(B, T, sg):
    end, _s, _h, _l, c = B; n = int(np.searchsorted(end, np.datetime64(T, "ns"), "right")); x = c[max(0, n - 1000):n]; N = len(x)
    if N < 140: return "分からない", "足不足", None
    def ema(v, a):
        out = [v[0]]
        for y in v[1:]: out.append(out[-1] + a * (y - out[-1]))
        return np.array(out)
    mac = ema(x, 2 / 13) - ema(x, 2 / 27); sig = ema(mac, 2 / 10); his = mac - sig
    df = np.diff(x); up = ema(np.where(df > 0, df, 0), 1 / 14)[-1]; dn = ema(np.where(df < 0, -df, 0), 1 / 14)[-1]
    rsi = 100.0 if dn == 0 else 100 - 100 / (1 + up / dn)
    mean = lambda k, w: x[k - w + 1:k + 1].mean(); sd = lambda k: x[k - 19:k + 1].std()
    width = [4 * sd(k) / mean(k, 20) for k in range(N - 120, N)]
    num = (round(rsi, 1), round(float(mac[-1]), 3), round(float(sig[-1]), 3))
    if sum(w < width[-1] for w in width) <= 24: return "まだ", "スクイーズ", num
    m20, m75, p20, p75 = mean(N - 1, 20), mean(N - 1, 75), mean(N - 11, 20), mean(N - 11, 75)
    trend = 1 if m20 > p20 and m75 > p75 and m20 > m75 else -1 if m20 < p20 and m75 < p75 and m20 < m75 else 0
    if trend:
        A = trend == sg and sg * (x[-1] - m20) > 0 and sg * (m20 - mean(N - 4, 20)) > 0
        Bn = sum([sg * mac[-1] > 0, sg * his[-1] > 0, sg * (his[-1] - his[-2]) > 0]) >= 2
        if trend != sg: return ("分からない" if Bn else "×"), "トレンド", num
        walk = sum(sg * (x[k] - (mean(k, 20) - sg * sd(k))) < 0 for k in range(N - 5, N)) >= 3
        return ("分からない" if A and Bn and walk else "○" if A and Bn else "×" if not A and not Bn else "分からない"), "トレンド", num
    y = x[-49:]
    if abs(y[-1] - y[0]) / (np.abs(np.diff(y)).sum() or 1e-9) <= 0.20:
        if rsi >= 70 or rsi <= 30: return ("○" if (rsi <= 30) == (sg > 0) else "×"), "レンジ", num
        return ("○" if sg * his[-1] > 0 else "×"), "レンジ", num
    return "分からない", "不明", num


def check(budget):
    R = rows(); F = rd("step_fa4_k14").set_index("id"); K = rd("step_it4_k45").set_index("id")

    def make():
        m = raw_m1(); B = {tf: raw_bars(m, k) for tf, k in (("M5", 5), ("M15", 15))}

        def one(r):
            i = r["id"]; a = raw_k14(m, B[r["tf"]], r["T"], r["sg"], dict(M5=5, M15=15)[r["tf"]]); b = raw_k45(B[r["tf"]], r["T"], r["sg"]); bad = []
            if (a["ans"], str(a["px"]), a["t"], a["brk"]) != (F.at[i, "K14_main"], F.at[i, "K14_main_値段"], F.at[i, "K14_main_山谷の足"], F.at[i, "K14_main_割った足"]): bad.append("K14")
            if (b[0], b[1]) != (K.at[i, "K45_新"], K.at[i, "K45_状態"] if b[2] else "足不足"): bad.append("K45")
            if b[2] and b[2] != (float(K.at[i, "K45_RSI"]), float(K.at[i, "K45_MACD"]), float(K.at[i, "K45_シグナル"])): bad.append("数字")
            return bad
        return one
    done = resumable("check", R, budget, make)
    if done:
        bad = {i: v for i, v in done.items() if v}
        print("別の書き方と違う行", len(bad), list(bad.items())[:12])


def blind():
    """入る時刻以後の 1 分足を、でたらめな値段に替えて 40 行。K14(表を作った関数)と K45 が変わらないか。"""
    R = rows(); pick = sorted(set(np.random.RandomState(68).choice(len(R), 38, replace=False)) | {j for j, r in enumerate(R) if r["id"] in ("X3092", "X5320")})
    F = rd("step_fa4_k14").set_index("id"); K = rd("step_it4_k45").set_index("id")
    A = load("fa2", HERE / "code/step_fa2_cols.py"); W = load("k14w", HERE / "code/step_fa2_k14w.py"); _T2, MI, _b = k45_env()
    m1, _c = A.S.load(A.A.CACHE); raw = raw_m1(); bad = []; moved = 0; rs = np.random.RandomState(1)
    for j in pick:
        r = R[j]; i = r["id"]; Tp = pd.Timestamp(r["T"])
        late = m1[m1.t >= Tp].iloc[:3000].copy(); cols = [k for k in late.columns if k != "t" and late[k].dtype.kind == "f"]
        late[cols] = late[cols] + 5 + rs.rand(len(late), 1)
        d = A.read.prep(A.read.v5.C(pd.concat([m1[m1.t < Tp], late]).reset_index(drop=True), late.t.iloc[-1] + pd.Timedelta(minutes=1)))
        p = raw.copy(); p.loc[p.index >= Tp, "BidClose"] += 5 + rs.rand(int((p.index >= Tp).sum()))
        bars = {tf: _T2.closes(p, k) for tf, k in (("M5", 5), ("M15", 15))}
        o = k14_one(A, W, d, r); q = k45_one(MI, bars, r)
        bad += [(i, k) for k, v in o.items() if v != F.at[i, k]] + [(i, k) for k, v in q.items() if v != K.at[i, k]]
        moved += float(d.arr["M5"][3].max()) > float(m1[m1.t < Tp].iloc[-3000:].BidClose.max()) + 3
        if time.time() - T0 > 600: break
    print("40行のはず", len(pick), "後の値段が替わっていた", moved, "違い", len(bad), bad[:8])


def two():
    R = {r["id"]: r for r in rows()}; m = raw_m1(); B = {tf: raw_bars(m, k) for tf, k in (("M5", 5), ("M15", 15))}
    for i in ("X3092", "X5320"):
        r = R[i]
        for tf, k in (("M15", 15), ("M5", 5)):
            a = raw_k14(m, B[tf], r["T"], r["sg"], k); b = raw_k45(B[tf], r["T"], r["sg"]); n = int(np.searchsorted(B[tf][0], np.datetime64(r["T"], "ns"), "right"))
            print(i, r["side"], r["T"], tf, "K14", a, "| 今の終値", round(float(B[tf][4][n - 1]), 3), "| K45", b[0], b[1], "RSI,MACD,シグナル", b[2])


if __name__ == "__main__":
    WORK.mkdir(parents=True, exist_ok=True); mode = sys.argv[1]; budget = float(sys.argv[2]) if len(sys.argv) > 2 else 40
    {"k14": lambda: table_k14(budget), "k45": lambda: table_k45(budget), "check": lambda: check(budget), "blind": blind, "two": two}[mode]()
