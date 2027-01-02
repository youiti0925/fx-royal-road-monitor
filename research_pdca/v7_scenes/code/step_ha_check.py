"""実験。観測専用 / 売買未使用。手順HA の確かめ。勝ち負けは作らない。
check: 作る道具の部品を使わず(pandas の時刻の並びで)150場面を計算し直して比べる。
cut: 時点より後の1分足を全部消して、作る道具で60場面を作り直し A1〜A6 が替わらないか見る。
python3 -B step_ha_check.py check / cut"""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
import numpy as np
import pandas as pd

CODE = Path(__file__).resolve().parent; TAB = CODE.parent / "tables"; ROOT = CODE.parents[2]
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/step_ha")
UNK = "分からない"
PAIRS = ("USDJPY", "EURJPY", "EURUSD", "GBPUSD", "AUDUSD")
MIN = pd.Timedelta(minutes=1)
COMPARE = ["時点_utc", "時点なし", "A1", "A2", "A4", "A5", "A6", "A2_付いてきた組", "A2_最後の更新_utc", "一番長い足踏み分", "今の足踏み分",
           "A6_進む本数", "A6_戻す本数", "記録_時点までの分", "記録_もうけ割る損切り幅", "記録_更新の回数"]
NUM = ["A4", "A5", "A6", "記録_もうけ割る損切り幅"]


def frames():
    f = WORK / "check_frames.pkl"
    if f.exists(): return pd.read_pickle(f)
    F = {}
    for p in PAIRS:
        L = []
        for y in (2022, 2023, 2024):
            x = pd.read_csv(ROOT / f"data/ohlc/fxcm_m1/{p}_m1_{y}.csv.gz")
            x.index = pd.to_datetime(x.pop("DateTime"), format="%m/%d/%Y %H:%M:%S.%f"); x = x[x.index < "2024-02-01"]
            L.append(x[["BidOpen", "BidHigh", "BidLow", "BidClose", "AskOpen", "AskHigh", "AskLow", "AskClose"]])
        x = pd.concat(L); F[p] = x[~x.index.duplicated()].sort_index()
    for p, b in (("GBPJPY", "GBPUSD"), ("AUDJPY", "AUDUSD")):
        F[p] = (F[b].BidClose * F["USDJPY"].BidClose).dropna().to_frame("BidClose")
    pd.to_pickle(F, f)
    return F


def window(c, now, L):
    """now までに閉じた最後の足と、その L 分前の足までの終値の並び。足が足りなければ None。"""
    c = c[now - (L + 600) * MIN:now - MIN]
    if not len(c) or now - MIN - c.index[-1] > 3 * MIN: return None
    old = c[:c.index[-1] - L * MIN]
    if not len(old) or c.index[-1] - L * MIN - old.index[-1] > 3 * MIN: return None
    w = c[old.index[-1]:]
    return w if len(w) - 1 >= 0.8 * L else None


def beats(c, t, sg):
    prev = c[t - 60 * MIN:t - MIN]
    return None if len(prev) < 48 else bool(sg * c[t] > (sg * prev).max() + 1e-9)


def scene(F, r):
    u = F["USDJPY"]; T = pd.Timestamp(r["入る時刻_utc"]); sg = 1 if r["向き"] == "買い" else -1
    E, S, G = float(r["入る値段"]), float(r["損切り"]), float(r["利確"]); R = abs(E - S); side = "Bid" if sg > 0 else "Ask"
    v = u[T:T + pd.Timedelta(days=9)]
    # 見る範囲: 穴の手前、損切りか利確に触れた分の手前まで
    gap = np.flatnonzero((v.index.to_series().diff() > 60 * MIN).values)
    if len(gap): v = v.iloc[:gap[0]]
    if sg > 0: done = (v.BidLow <= S + 1e-9) | (v.BidHigh >= G - 1e-9); half = v.BidHigh >= E + R / 2 - 1e-9
    else: done = (v.AskHigh >= S - 1e-9) | (v.AskLow <= G + 1e-9); half = v.AskLow <= E - R / 2 + 1e-9
    if done.any(): v = v.iloc[:int(np.argmax(done.values))]; half = half.iloc[:len(v)]
    close = v[side + "Close"]
    edge = (sg * close).cummax().clip(lower=sg * E); before = edge.shift(1, fill_value=sg * E)
    is_up = sg * close > before + 1e-9
    closed = close.index + MIN
    at = {}
    if half.any(): at["P1"] = closed[int(np.argmax(half.values))]
    ups = []
    for now, up in zip(closed, is_up.values):
        if up: ups.append(now); continue
        if len(ups) >= 3:
            marks = [T] + ups
            gaps = sorted((b - a) / MIN for a, b in zip(marks[:-1], marks[1:]))
            n = len(gaps); mid = (gaps[(n - 1) // 2] + gaps[n // 2]) / 2
            stall = (now - ups[-1]) / MIN
            if stall >= max(5, 3 * mid - 1e-9): at["P2"] = now; break
    out = {}
    for name in ("P1", "P2"):
        o = {c: "" for c in COMPARE}; out[name] = o
        if name not in at: o["時点なし"] = "時点なし"; continue
        tau = at[name]; o["時点_utc"] = str(tau)[:16].replace(" ", "T")
        mine = [x for x in ups if x <= tau] if name == "P2" else [n for n, up in zip(closed, is_up.values) if up and n <= tau]
        seen = v[:tau - MIN]
        o["記録_時点までの分"] = int((tau - T) / MIN); o["記録_更新の回数"] = len(mine)
        o["記録_もうけ割る損切り幅"] = round(sg * (seen[side + "Close"].iloc[-1] - E) / R, 3)
        marks = [T] + mine + [tau]; gaps = [int((b - a) / MIN) for a, b in zip(marks[:-1], marks[1:])]
        o["一番長い足踏み分"] = max(gaps); o["今の足踏み分"] = gaps[-1]
        mins = int((tau - T) / MIN)
        # A1: 5通貨の強さ
        ws = {p: window(F[p].BidClose, tau, 15) for p in ("USDJPY", "EURUSD", "GBPUSD", "AUDUSD")}
        if any(w is None for w in ws.values()): o["A1"] = UNK
        else:
            lr = {p: np.log(w.iloc[-1]) - np.log(w.iloc[0]) for p, w in ws.items()}
            val = {"usd": 0.0, "jpy": -lr["USDJPY"], "eur": lr["EURUSD"], "gbp": lr["GBPUSD"], "aud": lr["AUDUSD"]}
            m = sum(val.values()) / len(val)
            a, b = sg * (val["usd"] - m) > 1e-12, sg * (m - val["jpy"]) > 1e-12
            o["A1"] = {(True, True): "両方", (True, False): "ドルだけ", (False, True): "円だけ", (False, False): "どちらも逆"}[a, b]
        # A2
        if not mine: o["A2"] = UNK
        else:
            tb = mine[-1] - MIN; hi = min(tb + 15 * MIN, tau - MIN); got = []
            o["A2_最後の更新_utc"] = str(mine[-1])[:16].replace(" ", "T")
            for p in ("EURJPY", "GBPJPY", "AUDJPY"):
                c = F[p].BidClose; ts = c[tb - 15 * MIN:hi].index
                res = [beats(c, t, sg) for t in ts]
                if len(res) < 0.8 * ((hi - tb) / MIN + 16) or None in res: got = None; break
                if True in res: got.append(p)
            if got is None: o["A2"] = UNK
            else: o["A2"] = len(got); o["A2_付いてきた組"] = "・".join(got) or "なし"
        # A4
        o["A4"] = UNK if mins < 5 or mins - len(seen) > 10 else round(max(gaps) / mins, 3)
        # A5 A6
        o["A5"] = o["A6"] = UNK
        if mins > 30:
            w = window(u.BidClose, tau, 30)
            if w is None: continue
            bars = u.loc[w.index[1]:w.index[-1]]
        else:
            prior = u[T - 400 * MIN:T - MIN]
            if len(seen) < 5 or T - prior.index[-1] > 3 * MIN: continue
            w = pd.concat([prior.BidClose.iloc[-1:], seen.BidClose]); bars = seen
        step = w.diff().dropna()
        if step.abs().sum() > 1e-9: o["A5"] = round(sg * (w.iloc[-1] - w.iloc[0]) / step.abs().sum(), 3)
        body = sg * (bars.BidClose - bars.BidOpen); up = body[body > 1e-9]; dn = -body[body < -1e-9]
        o["A6_進む本数"] = len(up); o["A6_戻す本数"] = len(dn)
        if len(up) >= 2 and len(dn) >= 2: o["A6"] = round(up.mean() / dn.mean(), 3)
    return out


def same(c, a, b):
    a, b = str(a), str(b)
    if a == b: return True
    try: return abs(float(a) - float(b)) <= (1.01e-3 if c in NUM else 1e-9)
    except ValueError: return False


def table():
    return pd.read_csv(TAB / "step_ha_after.csv.gz", dtype=str, keep_default_na=False)


def scenes():
    M = pd.read_csv(TAB / "step_dw7_main.csv.gz", comment="#", dtype=str, keep_default_na=False)
    return M[M["組_合わせ"] == "主"].set_index("id", drop=False)


def check():
    M = scenes(); X = table().set_index(["id", "時点の種類"]); F = frames()
    assert len(X) == 2 * len(M) and X.index.is_unique
    pick = np.random.RandomState(4101).choice(M.index.values, 150, replace=False)
    diff = []; n = 0; close = 0
    for i in pick:
        got = scene(F, M.loc[i])
        for name, o in got.items():
            for c in COMPARE:
                n += 1; b = X.at[(i, name), c]
                if not same(c, o[c], b): diff.append((i, name, c, "別" + str(o[c]), "表" + b))
                elif str(o[c]) != b and c in NUM: close += 1
    print("150場面", n, "か所を比べて違い", len(diff), "(小数の丸めだけの差を同じとした所", close, ")")
    for d in diff[:20]: print(d)


def cut():
    sp = importlib.util.spec_from_file_location("hab", CODE / "step_ha_build.py"); H = importlib.util.module_from_spec(sp); sp.loader.exec_module(H)
    M = scenes(); X = table().set_index(["id", "時点の種類"]); raw = H.load_raw()
    has = X[X["時点なし"] == ""].index.get_level_values(0).unique()
    pick = np.random.RandomState(4102).choice(has.values, 60, replace=False)
    n = 0; bad = []
    for i in pick:
        for name in ("P1", "P2"):
            row = X.loc[(i, name)]
            if row["時点なし"]: continue
            tau = H.MINS(row["時点_utc"]); few = H.B.cut_raw(raw, tau)
            assert all(v["t"].max() < tau for v in few.values())
            o = {a["時点の種類"]: a for a in H.one(H.B.Book(few), M.loc[i].to_dict())}[name]
            n += 1
            d = [c for c in ("時点_utc", "A1", "A2", "A4", "A5", "A6") if not same(c, "" if o.get(c) is None else o.get(c, ""), row[c])]
            if d: bad.append((i, name, d))
    print("後の足を消して作り直し 60場面", n, "時点、違う時点", len(bad), bad[:10])


if __name__ == "__main__":
    {"check": check, "cut": cut}[sys.argv[1]]()
