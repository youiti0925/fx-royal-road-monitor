"""実験・観測専用。DN4 (5) 線の場面の K40 を、CORE K40・K41 の文だけから別に書いた計算で 300 行照らす。勝ち負けは読まない。
step_bs_k40.py・items.py の K40 は読んでいない。下の数字は CORE に無い = AI の仮(比べる前に決めた。主に合わせて直していない)。
K40「上位足の根拠ゾーンで下位足の反転が出ているか/ライン付近でのローソク足反応」
 上位足の帯: 1時間足(直近100本)と4時間足(直近60本)の確定した山と谷(左右2本ずつ。入る時刻までに閉じた足)の値段 ± その足の ATR×0.25
 下位足: 5分足の直近12本と15分足の直近4本(入る時刻までに閉じた足)。当たる = 買いは安値、売りは高値が帯の中
 反転の足(K41。入る向き): ピン=支える側のひげが実体の2倍以上で足の幅の半分以上 / 包み=向きの色で、逆色の前の実体を全部包む /
 大陽線・大陰線=向きの色で実体が ATR×1.0 以上 / はらみ=向きの色で高安が前の足の中
使い方: python3 -B step_dn4_k40.py table | cut"""
import sys, gzip, importlib.util
from pathlib import Path
import numpy as np, pandas as pd
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]; T = H / "tables"
def L(n, f):
    s = importlib.util.spec_from_file_location(n, H / "code" / f); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
def rd(f): return pd.read_csv(T / f, comment="#", dtype=str, keep_default_na=False)
def put(df, f, head): (T / f).write_bytes(gzip.compress(("# 実験・観測専用。勝ち負けは読んでいない。" + head + "\n" + df.to_csv(index=False)).encode(), mtime=0))
LOOK = dict(H1=100, H4=60); LOOK2 = dict(H4=60, D=60); BAND, LAST, BIG, PIN = .25, dict(M5=12, M15=4), 1.0, 2.0

def atr(d, tf, q):
    if tf != "D": return float(d.X["atr"][tf][q - d.off.get(tf, 0)])
    _, h, l, c = d.arr[tf]; pc = c[q - 14:q]; return float(np.maximum(h[q - 13:q + 1], pc).__sub__(np.minimum(l[q - 13:q + 1], pc)).mean())   # 日足は14本の値幅の平均

def zones(d, Te, look=LOOK):
    out = []
    for tf, k in look.items():
        n = d.n_at(tf, Te); _, h, l, _ = d.arr[tf]; a = atr(d, tf, n - 1) * BAND
        for q in range(max(2, n - k), n - 2):
            if h[q] == h[q - 2:q + 3].max(): out.append((float(h[q]) - a, float(h[q]) + a, tf + "の山", float(h[q])))
            if l[q] == l[q - 2:q + 3].min(): out.append((float(l[q]) - a, float(l[q]) + a, tf + "の谷", float(l[q])))
    return out

def kinds(d, tf, q, sg):
    o, h, l, c = (float(v[q]) for v in d.arr[tf]); po, ph, pl, pc = (float(v[q - 1]) for v in d.arr[tf])
    body = abs(c - o); rng = h - l; tail = (min(o, c) - l) if sg > 0 else (h - max(o, c)); col = sg * (c - o) > 0
    out = []
    if rng > 0 and tail >= PIN * body - 1e-9 and tail >= .5 * rng - 1e-9: out.append("ピン")
    if col and sg * (pc - po) < 0 and max(o, c) >= max(po, pc) - 1e-9 and min(o, c) <= min(po, pc) + 1e-9: out.append("包み")
    if col and body >= BIG * atr(d, tf, q) - 1e-9: out.append("大陽線" if sg > 0 else "大陰線")
    if col and h <= ph + 1e-9 and l >= pl - 1e-9: out.append("はらみ")
    return out

def candles(d, Te, sg):
    for tf, k in LAST.items():
        n = d.n_at(tf, Te)
        for q in range(n - k, n):
            ks = kinds(d, tf, q, sg)
            if ks: yield tf, q, ks, float(d.arr[tf][2 if sg > 0 else 1][q])

def answer(d, Te, sg, Z=None):
    """-> (○×, 当たった足の一覧[(足, 終わり時刻, 型, 帯の値段, 帯の種類)] 新しい順)"""
    Z = zones(d, Te) if Z is None else Z; got = []
    for tf, q, ks, px in candles(d, Te, sg):
        z = [x for x in Z if x[0] - 1e-9 <= px <= x[1] + 1e-9]
        if z:
            b = min(z, key=lambda x: abs(x[3] - px)); got.append((tf, str(d.end[tf][q])[:16], "・".join(ks), round(b[3], 3), b[2]))
    got.sort(key=lambda x: x[1], reverse=True)
    return ("○" if got else "×"), got

def rows():
    it = rd("step_ck_items.csv.gz"); m = rd("step_dw5_main.csv.gz").set_index("id")
    X = it[(it["形"] == "e2") & (it.id.map(m["組_合わせ"]) == "主")]
    pick = X.id.values[np.sort(np.random.RandomState(20270117).choice(len(X), 300, replace=False))]
    return pick, it.set_index("id"), m, len(X)

def why(d, Te, sg, mine, got, main, D, i):
    zl, zh = D.at[i, "K40_帯_下"], D.at[i, "K40_帯_上"]; mt, mtf = D.at[i, "K40_足の時刻"], D.at[i, "K40_足の分足"]
    if main == "○" and mine == "×":
        if not mt: return "主の足の記録が無い"
        tf = {"5分": "M5", "15分": "M15"}.get(mtf.replace("足", ""), mtf); t = np.datetime64(mt[:16], "ns")
        if tf not in LAST: return f"下位足が違う(主は{mtf})"
        q = int(np.searchsorted(d.end[tf], t)); n = d.n_at(tf, Te)
        inwin = n - LAST[tf] <= q < n
        if not inwin: return "見る範囲(主の足は私の直近1時間より前)"
        if not kinds(d, tf, q, sg): return "足の型の数字(主の足は私の型に入らない): " + D.at[i, "K40_足の種類"]
        return "帯の違い(主の帯: " + D.at[i, "K40_帯の種類"] + ")"
    ks = {k for g in got for k in g[2].split("・")}
    if ks == {"はらみ"}: return "当たったのは はらみ足だけ(主ははらみを別の列: 記録180)"
    return "主に無い帯か足(1時間足の山谷)" if all(g[4].startswith("H1") for g in got) else "主に無い帯か足(4時間足の山谷)"

def table():
    d = L("u", "step_du_build.py").load_all()[2]; pick, it, m, N = rows(); D = rd("step_dl_detail.csv.gz").set_index("id"); out = []
    for i in pick:
        Te = np.datetime64(m.at[i, "入る時刻_utc"][:16], "ns"); sg = 1 if m.at[i, "向き"] == "買い" else -1
        mine, got = answer(d, Te, sg); main = it.at[i, "K40"]
        o = dict(id=i, 向き=m.at[i, "向き"], 入る時刻=m.at[i, "入る時刻_utc"][:16], 主=main, 別の計算=mine, 主の足=D.at[i, "K40_足の分足"] + " " + D.at[i, "K40_足の時刻"] + " " + D.at[i, "K40_足の種類"],
                 主の帯=f"{D.at[i, 'K40_帯の種類']} {D.at[i, 'K40_帯_下']}〜{D.at[i, 'K40_帯_上']}", 別の当たり=" | ".join(" ".join(map(str, g)) for g in got[:3]))
        o["版2_帯を4時間と日足だけ(比べた後に足した)"] = answer(d, Te, sg, zones(d, Te, LOOK2))[0]; o["違いの理由"] = "" if mine == main else why(d, Te, sg, mine, got, main, D, i) if main in "○×" else "主が○×でない"
        out.append(o)
    X = pd.DataFrame(out); put(X, "step_dn4_k40.csv.gz", f"K40 の別の計算。主の線(e2)の主 {N} 行から 300 行(種 20270117)。")
    print("主の線", N, "行から", len(X)); print(X.groupby(["主", "別の計算"]).size().to_string())
    print("版2", X.groupby(["主", X.columns[-2]]).size().to_dict()); print(X[X.違いの理由 != ""].groupby(["主", "違いの理由"]).size().sort_values(ascending=False).to_string())

def cut():
    B2 = L("b2", "step_bi2_table.py"); m1, c = B2.S.load(B2.CACHE); read = B2.read; d = read.prep(c); pick, it, m, _ = rows()
    K = rd("step_dn4_k27.csv.gz").set_index("id"); K4 = L("k27", "step_dn4_k27.py"); bad = 0; t0 = __import__("time").time(); done = 0
    sel = np.random.RandomState(20270118).choice(pick, 30, replace=False); part, n_ = int(sys.argv[2]), int(sys.argv[3])
    for i in sel[part::n_]:
        Ts = m.at[i, "入る時刻_utc"][:16]; Te = np.datetime64(Ts, "ns"); sg = 1 if m.at[i, "向き"] == "買い" else -1
        d2 = read.prep(read.v5.C(m1[m1.t < pd.Timestamp(Ts)].reset_index(drop=True), pd.Timestamp(Ts)))
        a, b = answer(d, Te, sg), answer(d2, Te, sg)
        k = K.loc[i]; x = K4.ratios(d2, k.足, k.抜けた足)
        same = a == b and float(k.比_足の幅の平均) == x[2] and float(k.比_値幅) == x[1]
        bad += not same; done += 1
        if not same: print("違う", i, a[0], b[0], k.比_足の幅の平均, x[2])
    print("後の足を消す試し 分け", part, "確かめた", done, "違う", bad)

if __name__ == "__main__":
    table() if sys.argv[1] == "table" else cut()
