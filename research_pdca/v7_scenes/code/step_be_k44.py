"""実験。観測専用 / READY通知不可 / 売買未使用。K44: 指標を全部外しても、場面が同じ時刻に出るかを線1本ずつ確かめる。勝ち負けは計算しない。
「外す」の中身: (1) 探し直しに渡す足は、始値・高値・安値・終値と ATR(値幅の物差し)だけの新しい入れ物。読みの控えも空。
(2) 指標の関数(RSI・MACD・平均線・BB・相場の状態・K45)は、呼んだら止まる物に差し替える。(3) 追う部分に渡す c は、その入れ物を返す事しかできない物。
python -B step_be_k44.py DIR 期間 何本目 本数   -> DIR/k44_期間_kofn.pkl(途中で止まっても続きから)"""
import importlib.util
import pickle
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
_sp = importlib.util.spec_from_file_location("v7scenes", HERE / "code/scenes.py")
S = importlib.util.module_from_spec(_sp); sys.modules["v7scenes"] = S; _sp.loader.exec_module(S)
read, np, pd = S.read, S.np, S.pd
NAMES = ("indicators", "market_state", "ma_side", "macd_votes", "k45", "rsi", "_rsi", "macd", "sma", "ema", "bollinger", "indicator_votes")


class Indicator(Exception):
    pass


def block():  # K44
    """読み込んだ全部のモジュールから、指標の関数を「呼んだら止まる物」に差し替える。-> 差し替えた名前"""
    def stop(*a, **k):
        raise Indicator("指標の関数が呼ばれた")
    got = []
    for name, m in list(sys.modules.items()):
        f = getattr(m, "__file__", None)
        if not f or not ("research_pdca" in f): continue
        for n in NAMES:
            if callable(getattr(m, n, None)):
                setattr(m, n, stop); got.append(f"{name}.{n}")
    return sorted(got)


class OnlyPrices:
    """追う部分(scenes.follow)に渡す c の代わり。read.prep が控えを引く事だけに答える。"""
    def __init__(self, d): self.d2 = d

    def m(self, key, fn):
        if key != ("v7prep",): raise Indicator(f"値段の足と ATR の外を見ようとした: {key}")
        return self.d2


def stripped(d):
    d2 = read.D(dict(d.arr), dict(d.end), {k: v for k, v in d.X["atr"].items()}); d2.off = dict(d.off)
    return d2


def same(e, r):
    return (e["type"] == int(r.type) and e["tf"] == r.tf and str(e["a_t"]) == str(r.a_t) and str(e["b_t"]) == str(r.b_t) and S.SIDE[e["sg"]] == r.side
            and abs(e["a_px"] - float(r.a_px)) < .0005)           # 同じ足の山と谷の線を取り違えない


def one_time(d2, fake, T, rows):
    """抜けの時刻 T の線の行 -> {line_id: (場面が同じに出たか, 返した足の時刻)}"""
    n5 = d2.n_at("M5", np.datetime64(T, "ns")); T64 = d2.end["M5"][n5 - 1]
    assert str(T64)[:16] == T[:16]
    found = []
    if any(r.type in ("1", "2", "3") for r in rows): found += S.slant_neck(d2, T64, n5)[0]
    if any(r.type == "4" for r in rows): found += S.level_events(d2, T64, n5)[0]
    out = {}
    for r in rows:
        e = next((e for e in found if same(e, r)), None)
        if e is None: out[r.line_id] = (False, ""); continue
        a = S.follow(fake, dict(e, T=str(T64)[:16], i5=n5 - 1))
        out[r.line_id] = (True, a["after_back_t"])
    return out


# K44 の確かめ
def table(suffix):
    L = pd.read_csv(HERE / f"tables/scene_lines_{suffix}.csv", comment="#", keep_default_na=False, dtype=str)
    return L[L.after_outcome == "戻って返した"]


def main(folder, suffix, k, n):
    L = table(suffix); groups = [(t, list(g.itertuples(index=False))) for t, g in L.groupby("time_utc", sort=True)][k::n]
    p = Path(folder) / f"k44_{suffix}_{k}of{n}.pkl"; K = pickle.loads(p.read_bytes()) if p.exists() else {}
    todo = [(t, rows) for t, rows in groups if t not in K]
    print("残り", len(todo), flush=True)
    if not todo: return
    _, c = S.load(folder); d2 = stripped(read.prep(c)); del c
    got = block(); print("差し替えた指標の関数", got, flush=True)
    assert got, "指標の関数が1つも見つからない"
    fake = OnlyPrices(d2); start = last = time.time()
    for i, (t, rows) in enumerate(todo, 1):
        K[t] = one_time(d2, fake, t, rows)
        if time.time() - last > 120:
            p.write_bytes(pickle.dumps(K)); last = time.time(); print(i, "/", len(todo), f"{(last - start) / i:.2f}秒/時刻", flush=True)
    p.write_bytes(pickle.dumps(K)); print("終わり", len(todo), f"{time.time() - start:.0f}秒", flush=True)


if __name__ == "__main__":
    a = sys.argv[1:]
    main(a[0], a[1], int(a[2]), int(a[3]))
