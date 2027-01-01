"""実験・観測専用。勝ち負けは読まない。step_fd_cols の確かめ。
alt: 線の行 200 を別の書き方で(抜けを確かめた足の時刻は K28 の理由の文から。帯・戻り・印を足の配列から書き直す)。
cut: 後の足を消して 30 行。trace: 例の行を 1 本ずつ。
python3 -B code/step_fd_check.py alt | cut 秒 | trace"""
import hashlib
import importlib.util
import pickle
import re
import sys
import time
from types import SimpleNamespace
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


F = _load("fdc_cols", "step_fd_cols.py"); np, rd, OK, NG, WAIT, S, WORK = F.np, F.rd, F.OK, F.NG, F.WAIT, F.S, F.WORK
sha = lambda i: hashlib.sha256(i.encode()).hexdigest()


def alt_one(J, i, T_s, why):
    y = J.R[i]["ev"]; sg = 1 if y["side"] == "買い" else -1; b = J.b5; T = np.datetime64(T_s, "ns"); n = int((b["end"] <= T).sum())
    atf = "M5" if y["type"] == "4" else y["tf"]; tfb = J.B[atf]; w = max(0.25 * float(tfb["w"][int((tfb["end"] <= T).sum()) - 1]), 0.01)
    ln = J.line(y); line = np.array([np.nan] + [float(ln(j)) for j in range(1, n)])
    brk = int((b["end"] < np.datetime64(re.search(F.K28_OUT, why)[1], "ns")).sum()); dec = int((b["end"] < np.datetime64(re.search(F.K28_DEC, why)[1], "ns")).sum())
    # K.one の抜けの足は、線の抜けを 5 分足で読み直した物。外へ出た足は J.one の _brk
    brk = J.one(i, T_s)["_brk"]
    o, h, l, c = (b[k][:n] for k in "ohlc")
    inband = (l <= line + w + 1e-9) & (h >= line - w - 1e-9)
    out_ = sg * (c - line) > w + 1e-9
    lefts = [j for j in range(brk, n) if out_[j]]
    q = [j for j in range(brk + 1, n) if inband[j] and j > dec and lefts and j > lefts[0]]
    if not q: return WAIT, "", ""
    s = q[-1]
    while s - 1 in q: s -= 1
    near = l if sg > 0 else h; body = np.abs(c - o); low = np.minimum(o, c) - l; up = h - np.maximum(o, c); wick, other = (low, up) if sg > 0 else (up, low)
    a = (sg * (near - line) <= w + 1e-9) & out_ & (wick > 1e-9) & (wick >= 0.5 * body - 1e-9)
    p = np.isin(np.arange(n), q) & (wick > body + 1e-9) & (wick > other + 1e-9)
    for j in range(s, n):
        k = J.candle(j)
        if a[j] or p[j] or k["engulf"] == sg or (k["colour"] == sg and k["body"] >= 2 - 1e-9): return OK, str(b["end"][j])[:16], str(b["end"][s])[:16]
    return NG, "", str(b["end"][s])[:16]


def lines_why():
    R = rd("step_ck_reasons.csv.gz"); R = R[R["item"] == "K28"].drop_duplicates("id"); return dict(zip(R.id, R.numbers))


def alt_k41(d, atrs, sg, T_s, k40, t40, tf40, k24, start):
    """K41 を足の配列から書き直す(型の関数 candle は呼ばない。ATR だけ同じ部品)。-> (答え, 満たす一番新しい足の時刻, 本数)"""
    at = lambda tf, t: int(np.searchsorted(d.end[tf], np.datetime64(t, "ns"), "left")); n = int((d.end["M5"] <= np.datetime64(T_s, "ns")).sum())
    tf, js = (F.JT[tf40], [at(F.JT[tf40], t40)]) if k40 == OK else ("M5", list(range(at("M5", start), n)) if k24 == OK else [n - 1])
    o, h, l, c = d.arr[tf]; hit = []
    for j in js:
        A = float(atrs[tf][j]); body = abs(c[j] - o[j]); pb = abs(c[j - 1] - o[j - 1])
        wick = (min(o[j], c[j]) - l[j]) if sg > 0 else (h[j] - max(o[j], c[j]))
        col = int(np.sign(c[j] - o[j])); pcol = int(np.sign(c[j - 1] - o[j - 1])); hi, lo = max(o[j], c[j]), min(o[j], c[j]); phi, plo = max(o[j - 1], c[j - 1]), min(o[j - 1], c[j - 1])
        long_ = int(round(wick * 1000)) > int(round(body * 1000))
        engulf = col == sg and pcol == -sg and hi >= phi - 1e-9 and lo <= plo + 1e-9 and body > pb and body >= .5 * A - 1e-9
        harami = col == sg and hi <= phi + 1e-9 and lo >= plo - 1e-9
        big = col == sg and body >= 2 * A
        if long_ or engulf or harami or big: hit.append(j)
    return (OK if hit else NG), (str(d.end[tf][hit[-1]])[:16] if hit else ""), len(hit)


def alt():
    X = rd("step_fd_cols.csv.gz").set_index("id"); M = rd("step_dw6_main.csv.gz"); W = lines_why()
    ids = sorted((i for i in M.id[M.形 == "e2"] if i in W), key=sha)[:200]; T = dict(zip(M.id, M.入る時刻_utc.str[:16])); J = S.Judge(); bad = []; bad41 = []
    E = F.Env(); d = E.d; K40 = rd(F.K40_TABLE).set_index("id"); B = F.Bars(d); atrs = {tf: B.tf(tf)[1] for tf in ("M5", "M15")}
    for i in ids:
        a, t, st = alt_one(J, i, T[i], W[i])
        if (a, t) != (X.at[i, "K24_main"], X.at[i, "K24_bar_t"]): bad.append((i, a, t, X.at[i, "K24_main"], X.at[i, "K24_bar_t"]))
        sg = 1 if J.R[i]["ev"]["side"] == "買い" else -1; g = K40.loc[i]
        r = alt_k41(d, atrs, sg, T[i], g[F.K40_COL], g["足の時刻"], g["足の分足"], a, st)
        want = (X.at[i, "K41_main"], X.at[i, "K41_bar_t"], int(X.at[i, "K41_本数"]))
        if r != want: bad41.append((i, r, want, X.at[i, "K41_name"]))
    print("別の書き方", len(ids), "行 K24 違い", len(bad), bad[:6], "K41 違い", len(bad41), bad41[:6])


def cut_judge(J, T):
    """入る時刻より後に閉じる足を、全部の足の長さで消した Judge。"""
    C = object.__new__(S.Judge); C.__dict__.update(J.__dict__)
    C.B = {tf: {k: (v[b["end"] <= T] if hasattr(v, "__len__") and len(v) == len(b["end"]) else v) for k, v in b.items()} for tf, b in J.B.items()}
    b = C.b5 = C.B["M5"]; assert all(x["end"][-1] <= T for x in C.B.values())
    C.df = J.df.iloc[:len(b["end"])].reset_index(drop=True); C.atr = J.atr[:len(b["end"])]; C.memo = {}
    return C


def cut(budget):
    X = rd("step_fd_cols.csv.gz").set_index("id"); M = rd("step_dw6_main.csv.gz").set_index("id", drop=False)
    pool = [i for i in M.id[M.形 == "e2"]]; changed = [i for i in pool if X.at[i, "K24_change"] != "変わらない"]
    ids = sorted(changed, key=sha)[:15]; ids += sorted((i for i in pool if i not in ids), key=sha)[:15]
    p = WORK / "cut.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}
    E = F.Env(); J = F.judge_new(); G = F.K28(E, J); t0 = time.time()
    keys = "K24_main K24_bar_t K24_bar_name K24_start_t K24_away_pips K24_away_atr K41_main K41_source K41_bar_t K41_name K41_本数 K41_ひげ対実体 k28_out_t k28_gap_pips k28_gap_atr".split()
    K40 = rd(F.K40_TABLE).set_index("id")
    for i in ids:
        if i in done: continue
        if time.time() - t0 > float(budget): break
        T_s = M.at[i, "入る時刻_utc"][:16]; T = np.datetime64(T_s, "ns"); C = cut_judge(J, T)
        o = E.row(C, dict(M.loc[i].to_dict(), 向き="")); sg = o.pop("sg"); g = K40.loc[i]
        d2 = SimpleNamespace(arr={}, end={})
        for tf in ("M5", "M15"):
            m = int((E.d.end[tf] <= T).sum()); d2.end[tf] = E.d.end[tf][:m]; d2.arr[tf] = tuple(v[:m] for v in E.d.arr[tf])
        o.update(F.Bars(d2).k41(sg, T_s, g[F.K40_COL], g["足の時刻"], g["足の分足"], o["K24_main"], o["K24_start_t"]))
        full_J = G.J; G.J = C; o.update(G.one(i, "e2", T_s, sg)); G.J = full_J
        done[i] = [k for k in keys if str(o[k]) != X.at[i, k]]; p.write_bytes(pickle.dumps(done)); print(i, done[i], flush=True)
    print("消して作り直し", len(done), "/", len(ids), "違う行", sum(bool(v) for v in done.values()), {k: v for k, v in done.items() if v})


def trace():
    X = rd("step_fd_cols.csv.gz").set_index("id"); M = rd("step_dw6_main.csv.gz").set_index("id"); J = F.judge_new(); P = rd("step_cz_k24t.csv.gz").set_index("id")
    for i in "R0101 R0108 R0270 R0504 R0705".split():
        T_s = M.at[i, "入る時刻_utc"][:16]; r = F.T.one(J, i, T_s); o = r["_o"]; b = J.b5; line = o["_line"]; w = o["_w"]; sg = 1 if J.R[i]["ev"]["side"] == "買い" else -1
        brk, dec = o["_brk"], o["_o"]["_dec"]; s = r["_start"]; x = X.loc[i]
        print(f"== {i} {'買い' if sg > 0 else '売り'} 入る{T_s} 帯±{100 * w:.1f}p 抜けた足{str(b['end'][brk])[11:16]} 確かめた足{str(b['end'][dec])[11:16]} 前の戻り始まり{str(b['end'][s])[11:16]} → 前{P.at[i, 'K24_sign2']} 今{x.K24_main} {x.K24_bar_t[11:]} ({x.K24_change})")
        a = max(brk, min(s, dec) - 1); z = o["_n"]
        for j in list(range(a, min(a + 9, z))) + (["…"] + list(range(max(z - 3, a + 9), z)) if z > a + 9 else []):
            if j == "…": print("  …"); continue
            ln = line(j); near = b["l"][j] if sg > 0 else b["h"][j]
            print(f"  {str(b['end'][j])[11:16]} 線の先まで{100 * sg * (near - ln):+.1f}p 終値{100 * sg * (b['c'][j] - ln):+.1f}p {'帯に届く' if b['l'][j] <= ln + w + 1e-9 and b['h'][j] >= ln - w - 1e-9 else ''}")


if __name__ == "__main__":
    globals()[sys.argv[1]](*sys.argv[2:])
