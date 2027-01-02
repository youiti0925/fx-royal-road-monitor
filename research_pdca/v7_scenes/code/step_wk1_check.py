"""実験。観測専用。手順WK1 の確かめ:step_wk1 の式を呼ばずに、足を 1 本ずつ読み直す(線の値と帯の幅だけ借りる。普段の値幅も自分で計算)。
python3 -B step_wk1_check.py run 秒 / sum / two X2115"""
import importlib.util, pickle, sys, time
from pathlib import Path
T0 = time.time(); sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]; W = Path("/tmp/claude-0/s/297670254253/scratchpad/wk1")
s_ = importlib.util.spec_from_file_location("wkc_f7", H / "code/step_fr7_cols.py"); F7 = importlib.util.module_from_spec(s_); s_.loader.exec_module(F7)
F = F7.F; np, rd, ns = F.np, F.rd, F.ns
OK, NG, WAIT = F.OK, F.NG, F.WAIT
px = lambda v: int(round(float(v) * 10000))


def atr_own(h, l, c):
    out = np.empty(len(c)); a = None
    for j in range(len(c)):
        pc = c[j - 1] if j else c[0]; tr = max(h[j], pc) - min(l[j], pc); a = tr if a is None else a + (tr - a) / 14; out[j] = a
    return out


def bars(E):
    d = E["C"]["d"]; out = {}
    for tf in ("M5", "M15"):
        o, h, l, c = d.arr[tf]; out[tf] = dict(o=o, h=h, l=l, c=c, end=d.end[tf], A=atr_own(h, l, c))
    j5 = E["J"].b5; out["J"] = dict(j5, A=atr_own(j5["h"], j5["l"], j5["c"]))      # 線の値は J の足の番号
    return out


def shape(B, m, s):
    o, h, l, c = (float(B[k][m]) for k in "ohlc"); po, pc = float(B["o"][m - 1]), float(B["c"][m - 1]); A = float(B["A"][m]) * 10000
    O, H_, L_, C, PO, PC = map(px, (o, h, l, c, po, pc)); body = abs(C - O); col = (C > O) - (C < O); pcol = (PC > PO) - (PC < PO)
    down = min(O, C) - L_; up = H_ - max(O, C); mine, other = (down, up) if s > 0 else (up, down)
    inner = H_ <= max(PO, PC) and L_ >= min(PO, PC)
    return dict(mine=mine, opp=other, body=body, col=col * s, A=A, full=mine >= 0.5 * A - 1e-6, ofull=other >= 0.5 * A - 1e-6,
                eng=col == s and pcol == -s and max(O, C) >= max(PO, PC) and min(O, C) <= min(PO, PC) and body > abs(PC - PO) and body >= 0.5 * A - 1e-6,
                inner=inner, big=col == s and body >= 2 * A - 1e-6, o=O, h=H_, l=L_, c=C)


def one(E, B, K40, i):
    r = E["M"].loc[i]; s = 1 if r["向き"] == "買い" else -1; b = B["J"]; end = b["end"]; line = F.line_for(E, i, s); br = E["br"]; T = ns(r["入る時刻_utc"][:16])
    w = F.F5.band(E["C"], "M5" if br.at[i, "線の種類"] == "水平" else br.at[i, "線の足"], T); n = int((end <= T).sum())
    start = j = int(np.searchsorted(end, ns(br.at[i, "抜けの始まり"]))); strong = False; conf = None; left = False; run = []; inside = False
    while j < n:
        gap = s * (b["c"][j] - line(j))
        if conf is None:
            if strong and s * (b["c"][j] - b["c"][j - 1]) > 1e-9: conf = j
            strong = conf is None and gap >= 0.3 * b["A"][j] - 1e-9
        t = left and j > conf and j > start and b["l"][j] <= line(j) + w + 1e-9 and b["h"][j] >= line(j) - w - 1e-9
        if t: run = run + [j] if inside else [j]
        inside = t
        if conf is not None and not left and gap > w + 1e-9: left = True
        j += 1
    o = dict(K24=WAIT, K24_時刻="")
    st = lambda k, q: str(B[k]["end"][q])[:16]
    at5 = lambda t: int(np.searchsorted(B["M5"]["end"], t)); n5 = int((B["M5"]["end"] <= T).sum())
    if run:
        o["K24"] = NG
        for m in range(run[0], n):
            x = shape(b, m, s); v = line(m); near = b["l"][m] if s > 0 else b["h"][m]
            out = s * (near - v) <= w + 1e-9 and s * (b["c"][m] - v) > w + 1e-9
            touched = b["l"][m] <= v + w + 1e-9 and b["h"][m] >= v - w - 1e-9
            wk = out and x["mine"] > 0 and 2 * x["mine"] >= x["body"] and x["full"]
            pin = touched and x["mine"] > x["body"] and x["mine"] > x["opp"] and x["full"]
            har = out and x["col"] > 0 and x["inner"]
            if wk or pin or har or x["eng"] or x["big"]: o.update(K24=OK, K24_時刻=st("J", m)); break
    g = K40.loc[i]
    if g["K40_新"] == OK:
        tf = {"5分足": "M5", "15分足": "M15"}.get(g["K40_足の分足"], g["K40_足の分足"]); js = [int(np.searchsorted(B[tf]["end"], ns(g["K40_足の時刻"])))]
    elif o["K24"] == OK: tf, js = "M5", list(range(at5(end[run[0]]), n5))
    else: tf, js = "M5", [n5 - 1]
    hit = []
    for m in js:
        x = shape(B[tf], m, s); long_ = round(x["mine"] / 10) > round(x["body"] / 10) and x["full"]
        if long_ or x["eng"] or (x["col"] > 0 and x["inner"]) or x["big"]: hit.append(m)
    o.update(K41=OK if hit else NG, K41_足の時刻=st(tf, hit[-1]) if hit else "")
    b = B["M5"]; x = shape(b, n5 - 1, s)
    big = x["col"] < 0 and float(f"{x['body'] / x['A']:.2f}") >= 1.0
    o["逆向きの足"] = "有" if big or (x["opp"] / x["A"] > x["body"] / x["A"] + 1e-6 and x["ofull"]) else "無し"
    if not run: o["K42_戻りの後"] = WAIT
    else:
        q = [shape(b, m, s) for m in range(at5(end[run[0]]), n5)]
        o["K42_戻りの後"] = OK if any(z["col"] > 0 and z["body"] >= z["A"] - 1e-6 and not z["opp"] > z["body"] for z in q) else NG
    return o


def load():
    E = F7.env(); return E, bars(E), rd(F7.GB).set_index("id")


def run(sec):
    E, B, K40 = load(); p = W / "check.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}
    for i in E["M"].index:
        if i in done: continue
        if time.time() - T0 > float(sec): break
        done[i] = one(E, B, K40, i)
    p.write_bytes(pickle.dumps(done)); print("済", len(done), "/", len(E["M"]))


def sum():
    done = pickle.loads((W / "check.pkl").read_bytes()); X = rd("step_wk1_cols.csv.gz").set_index("id"); assert len(done) == len(X) == 2892
    for k in next(iter(done.values())):
        bad = [i for i, v in done.items() if v[k] != X.at[i, k]]; print(k, "違い", len(bad), bad[:8])


def two(i):
    E, B, K40 = load(); r = E["M"].loc[i]; s = 1 if r["向き"] == "買い" else -1; T = ns(r["入る時刻_utc"][:16]); n = int((B["M5"]["end"] <= T).sum())
    print(i, r["向き"], "入る", r["入る時刻_utc"][:16], "K40", K40.at[i, "K40_新"], one(E, B, K40, i))
    for m in range(n - 4, n):
        x = shape(B["M5"], m, s); b = B["M5"]
        print(str(b["end"][m])[:16], "始高安終", " ".join(f"{float(b[k][m]):.3f}" for k in "ohlc"), f"入る側ひげ {x['mine'] / 100:.1f} 逆ひげ {x['opp'] / 100:.1f} 実体 {x['body'] / 100:.1f} pips / A {x['A'] / 100:.1f} → ひげ {x['mine'] / x['A']:.2f}・逆 {x['opp'] / x['A']:.2f} 本分")


if __name__ == "__main__":
    globals()[sys.argv[1]](*sys.argv[2:])
