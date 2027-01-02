"""実験。観測専用。K45 の文の材料(決まりの通った枝)を作り直す。決まりは draft_count/items_text_indi.csv の K45。
入る時刻までに閉じた足だけ。5分と15分の両方で計算し、理由の表の RSI・MACD・シグナル・ヒストと合う足を採る。勝ち負けは読まない。
code/ で python3 -B - < step_wd5_k45.py -> tables/step_wd5_k45.csv"""
import importlib.util, sys, re
sys.dont_write_bytecode = True
import numpy as np, pandas as pd


def load(n, f):
    sp = importlib.util.spec_from_file_location(n, f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


CV = load("cv", "step_cv_build.py"); MI = load("mi", "../../missing_items/code/items.py")
J = load("j", "step_ck_join3.py")
m1 = CV.A.load()[0]; m1 = m1[m1.t < pd.Timestamp("2024-02-01")]
m1 = m1[m1.t >= pd.Timestamp("2022-02-11")]
TF = {}
for tf, mins in (("5分", 5), ("15分", 15)):
    g = m1.groupby(m1.t.dt.floor(f"{mins}min"))["BidClose"].last()
    TF[tf] = ((g.index + pd.Timedelta(minutes=mins)).values.astype("datetime64[ns]"), g.values)
W = load("w", "step_wd_words.py")
got, _bad = W.load([])
rows, nomatch = [], []
V = {}
for q in pd.read_csv("../tables/step_wd2_values.csv.gz", comment="#", dtype=str, keep_default_na=False).itertuples():
    if q.項目 == "K45": V.setdefault(q.id, {})[q.値の名前] = q.値
cache = {}
for i, a in got["K45"].items():
    T = np.datetime64(got["入る時刻_utc"][i], "ns"); sg = 1 if got["向き"][i] == "買い" else -1
    text = got.get("K45_内訳", {}).get(i, "") + " " + got.get("K45_理由", {}).get(i, "")
    num = {k: re.search(k + r"=?([+-]?[0-9.]+)", text) for k in ("RSI", "MACD")}
    sig = re.search(r"シグナル=?([+-]?[0-9.]+)", text)
    if not (num["RSI"] and num["MACD"] and sig):
        v = V.get(i, {}); num = {k: re.search("(.+)", v.get(k, "")) for k in ("RSI", "MACD")}; sig = re.search("(.+)", v.get("シグナル", ""))
    cand = []
    for tf, (t, c) in TF.items():
        n = int(np.searchsorted(t, T, "right")); x = pd.DataFrame(dict(c=c[max(0, n - 1000):n]))
        if len(x) < 140: cand.append((tf, None, None)); continue
        I = MI.indicators(x); r = float(I["rsi"].iat[-1]); mac = float(I["mac"].iat[-1]); sl = float(I["sig"].iat[-1])
        hit = bool(num["RSI"] and num["MACD"] and sig and abs(round(r, 1) - float(num["RSI"][1])) < .051
                   and abs(mac - float(num["MACD"][1])) < .00051 and abs(sl - float(sig[1])) < .00051)
        cand.append((tf, x, hit))
    hits = [c for c in cand if c[2]]
    if not hits:
        nomatch.append((i, a, text.strip()[:60])); continue
    tf, x, _ = hits[0]
    I = MI.indicators(x); st = MI.market_state(x)["state"]; cl = x.c
    r = float(I["rsi"].iat[-1]); m = MI.macd_votes(I, sg)
    s20 = I["s20"]
    side = int(np.sign(cl.iat[-1] - s20.iat[-1])); slope = int(np.sign(s20.iat[-1] - s20.iat[-4]))
    band = (I["dn1"] if sg > 0 else I["up1"]).iloc[-5:].values
    walk = int((sg * (cl.iloc[-5:].values - band) < 0).sum()) >= 3
    diff = float(I["mac"].iat[-1] - I["sig"].iat[-1])
    if st == "トレンド":
        A = sg * side > 0 and sg * slope > 0; B = sum(m.values()) >= 2
        ans = "○" if A and B else "×" if (not A) and (not B) else "分からない"
        if A and B and walk: ans = "分からない"
    elif st == "レンジ":
        ans = ("○" if (r <= 30) == (sg > 0) else "×") if (r >= 70 or r <= 30) else "○" if m["クロスの側"] else "×"
    else:
        ans = "まだ" if st == "スクイーズ" else "分からない"
    rows.append(dict(id=i, 足=tf, 状態=st, RSI=f"{r:.1f}", RSI帯="70以上" if r >= 70 else "30以下" if r <= 30 else "真ん中",
                     MACD差=int(np.sign(diff)), 終値の側=side, 平均の向き=slope, MACD味方数=sum(m.values()), 逆の帯歩き=int(walk), 枝の答え=ans, 表の答え=a, 合う足の数=len(hits)))
X = pd.DataFrame(rows); X.to_csv("../tables/step_wd5_k45.csv", index=False)
print("行", len(X), "値の合う足が無い", len(nomatch), "答えの違い", int((X.枝の答え != X.表の答え).sum()))
print(X.状態.value_counts().to_dict(), "2つの足が合う", int((X.合う足の数 > 1).sum()))
for n in nomatch[:12]: print(n)
print(X[X.枝の答え != X.表の答え].head(10).to_string())
