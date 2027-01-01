"""実験。観測専用 / READY通知不可 / 売買未使用。手順CZ の K24_sign2(K24_fix・K24_sign は残す)。勝ち負けは計算しない。行は減らさない。
入る直前の戻り = 抜けた足より後で帯に届いた足が、入る時刻までで最後に続いているひとかたまり(間に届かない足があれば別の戻り)。
そのかたまりの最初の足から入る時刻までに閉じた5分足で、次のどれかがあれば ○、無ければ ×。帯に届いていない → K24_fix のまま。
 (a) 帯の外(入る側)で閉じ、ひげ >= 実体の半分(K24_fix と同じ)  (a2) 帯に届いた足で、線の側のひげ > 実体 かつ > 反対側のひげ(docs/doctrine_v7.md 446〜448行)
 (b) 入る向きの包み足  (c) 入る向きの実体 ATR×2 以上(b・c は K24_sign と同じ candle())
python -B step_cz_k24t.py -> tables/step_cz_k24t.csv.gz"""
import importlib.util
from pathlib import Path
import sys
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(n, p):
    sp = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


S = _load("czt_s", HERE / "code/step_cz_k24s.py"); K, np, pd = S.K, S.np, S.pd
KIND = dict(a="帯の外で閉じたひげの足", p="ピンバー", b="包み足", c="パワームーブ")


def one(J, i, T_s):
    o = J.one(i, T_s); b = J.b5; y = J.R[i]["ev"]; sg = 1 if y["side"] == "買い" else -1
    brk, n, w, line = o["_brk"], o["_n"], o["_w"], o["_line"]; near = b["l"] if sg > 0 else b["h"]; c, op, h, l, end = b["c"], b["o"], b["h"], b["l"], b["end"]
    touch = [j for j in range(brk + 1, n) if l[j] <= line(j) + w + 1e-9 and h[j] >= line(j) - w - 1e-9]
    start = None
    if touch:
        start = touch[-1]
        for j in reversed(touch[:-1]):
            if j != start - 1: break
            start = j
    signs = []
    if start is not None:
        tset = set(touch)
        for j in range(start, n):
            body = abs(c[j] - op[j]); lo = min(op[j], c[j]) - l[j]; up = h[j] - max(op[j], c[j]); wick, other = (lo, up) if sg > 0 else (up, lo)
            if sg * (near[j] - line(j)) <= w + 1e-9 and sg * (c[j] - line(j)) > w + 1e-9 and wick > 1e-9 and wick >= 0.5 * body - 1e-9: signs.append((j, "a"))
            if j in tset and wick > body + 1e-9 and wick > other + 1e-9: signs.append((j, "p"))
            k = J.candle(j)
            if k["engulf"] == sg: signs.append((j, "b"))
            if k["colour"] == sg and k["body"] >= 2 - 1e-9: signs.append((j, "c"))
    ans = o["_o"]["K24"] if start is None else K.OK if signs else K.NG
    stamp = lambda j: str(end[j])[:16]
    return dict(K24_sign2=ans, sign2_t=stamp(signs[0][0]) if signs else "", sign2_kind="・".join(KIND[x] for j, x in signs if j == signs[0][0]),
                sign2_min_before=int((np.datetime64(T_s, "ns") - end[signs[0][0]]) / np.timedelta64(1, "m")) if signs else "",
                sign2_cluster_start=stamp(start) if start is not None else "", sign2_cluster_end=stamp(touch[-1]) if touch else "",
                _o=o, _signs=signs, _start=start, _end=touch[-1] if touch else None)


def main():
    J = S.Judge(); F = pd.read_csv(HERE / "tables/step_cz_k24s.csv.gz", dtype=str, keep_default_na=False)
    rows = []
    for r in F.itertuples():
        o = one(J, r.id, r.time_used)
        rows.append(dict(id=r.id, K24_fix=r.K24_fix, K24_sign=r.K24_sign, time_used=r.time_used, **{k: v for k, v in o.items() if not k.startswith("_")}))
    X = pd.DataFrame(rows); X.to_csv(HERE / "tables/step_cz_k24t.csv.gz", index=False, compression=dict(method="gzip", mtime=0))
    m = pd.read_csv(HERE / "tables/step_cm_trades.csv.gz", comment="#", dtype=str, keep_default_na=False); m = m[m["形"] != "c"]
    add = pd.read_csv(HERE / "tables/step_db_k23_ids.csv", dtype=str)
    for nm, ids in (("表の線の行", set(m.id)), ("主", set(m.id[m["数える組"] == "主"])), ("CYの追加55", set(add.id))):
        z = X[X.id.isin(ids)]; c = z[z.K24_sign != z.K24_sign2]
        mins = pd.to_numeric(z.sign2_min_before[z.K24_sign2 == K.OK], errors="coerce").dropna()
        print(nm, len(z), "sign", z.K24_sign.value_counts().to_dict(), "sign2", z.K24_sign2.value_counts().to_dict(), "変わる", (c.K24_sign + "→" + c.K24_sign2).value_counts().to_dict())
        print("   最初の兆しは入る何分前: まん中", mins.median(), "最大", mins.max(), "n", len(mins), "最初の足の種類", z[z.K24_sign2 == K.OK].sign2_kind.value_counts().head(5).to_dict())
    print(X.set_index("id").loc[["R0220", "X3056", "R2021", "X3231", "X5044", "X0995"], ["K24_sign", "K24_sign2", "sign2_t", "sign2_kind", "sign2_cluster_start"]].to_string())
    import random
    final = set("X2378 R2556 X5325 X1152 X1705 X5818 R2221 X0336 X1918 X3914 X1223 X3659 X1563 X4349 X2132 X5674 BL0137 BL0125 BL0184 BL0256".split())
    main_ = set(m.id[m["数える組"] == "主"]) - final - {"R0220"}; z = X[X.id.isin(main_)]
    a = sorted(z.id[(z.K24_sign == K.OK) & (z.K24_sign2 == K.NG)]); b = sorted(z.id[(z.K24_sign == K.NG) & (z.K24_sign2 == K.OK)])
    rng = random.Random(20270102); na = 3 if b else 5
    print("絵の行 ○→×", rng.sample(a, min(na, len(a))), "×→○", rng.sample(b, min(5 - na, len(b))), len(a), len(b))


if __name__ == "__main__":
    main()
