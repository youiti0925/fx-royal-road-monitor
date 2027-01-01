"""実験。観測専用。手順FC の確かめ。勝ち負けは読まない。
python -B step_fc_check.py cut    … 入る時刻より後の足を消した 30 行で、全部の列が同じか
python -B step_fc_check.py other  … 別の書き方で 200 行(逆向きの足・問4・SMA20・ダイバ・K20 の抜け)"""
import copy, importlib.util, pickle, sys, time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sp = importlib.util.spec_from_file_location("fcc", HERE / "code/step_fc_cols.py"); F = importlib.util.module_from_spec(sp); sp.loader.exec_module(F)
np, pd, rd, read, OK, NG, UNK = F.np, F.pd, F.rd, F.read, F.OK, F.NG, F.UNK


def cut(d, T):
    arr, end = {}, {}
    for tf in d.arr:
        n = d.n_at(tf, T); arr[tf] = tuple(v[:n] for v in d.arr[tf]); end[tf] = d.end[tf][:n]
    atr = {tf: a[:len(arr[tf][0]) - d.off.get(tf, 0)] for tf, a in d.X["atr"].items()}
    e = type(d)(arr, end, atr); e.off = d.off
    return e


def same(a, b):
    return [k for k in a if str(a[k]) != str(b.get(k))]


def lines_on(X, d):
    Y = copy.copy(X); Y.d = d; Y.J = copy.copy(X.J); o, h, l, c = d.arr["M5"]; Y.J.b5 = dict(o=o, h=h, l=l, c=c, end=d.end["M5"])
    Y.J.atr = F.Q.Q.S.CD.atr(pd.DataFrame(dict(o=o, h=h, l=l, c=c, t=d.end["M5"]))); Y.b = Y.J.b5
    return Y


def cut_test():
    t0 = time.time(); p = F.WORK / "cut.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}
    X = F.Lines(); ctx = F.context(); ids = [str(i) for i in np.random.RandomState(302).choice(sorted(X.main.id), 30, replace=False)]
    for i in ids:
        if i in done: continue
        if time.time() - t0 > 45: break
        T = np.datetime64(X.main.at[i, "入る時刻_utc"][:16], "ns"); full = F.row(X, i, *ctx)
        Y = lines_on(X, cut(X.d, T)); assert all(len(Y.d.end[t]) == 0 or Y.d.end[t][-1] <= T for t in Y.d.end)
        done[i] = same(full, F.row(Y, i, *ctx))
    p.write_bytes(pickle.dumps(done)); bad = {i: k for i, k in done.items() if k}
    print("後の足を消した", len(done), "/", len(ids), "行 違い", len(bad), list(bad.items())[:4])


def ewm(v, al):
    out = np.empty(len(v)); s = np.nan
    for k, x in enumerate(v):
        s = x if np.isnan(s) else s + al * (x - s) if not np.isnan(x) else s; out[k] = s
    return out


def other():
    T_ = rd("step_fc_cols.csv.gz").set_index("id"); X = F.Lines(); d = X.d
    ids = [str(i) for i in np.random.RandomState(303).choice(sorted(T_.index), 200, replace=False)]; bad = {}
    o5, h5, l5, c5 = d.arr["M5"]; a5 = d.X["atr"]["M5"]
    for i in ids:
        r = T_.loc[i]; T = np.datetime64(r.入る時刻_utc[:16], "ns"); sg = 1 if r.向き == "買い" else -1; tf = r.場面の足
        miss = lambda k: bad.setdefault(k, []).append(i)
        j = int(np.searchsorted(d.end["M5"], T, "right")) - 1
        body = abs(c5[j] - o5[j]) / a5[j]; col = np.sign(c5[j] - o5[j]); up, dn = h5[j] - max(o5[j], c5[j]), min(o5[j], c5[j]) - l5[j]
        against = (col != sg and float(f"{body:.2f}") >= 1) or (up if sg > 0 else dn) > abs(c5[j] - o5[j]) + 1e-12
        if ("有" if against else "無し") != r.逆向きの足_line: miss("逆向き")
        n = int(np.searchsorted(d.end[tf], T, "right")); c = d.arr[tf][3][max(0, n - 1000):n]; h = d.arr[tf][1][:n]; l = d.arr[tf][2][:n]; o = d.arr[tf][0][:n]
        sma = lambda k: c[k - 19:k + 1].mean(); N = len(c); sdv = lambda k: c[k - 19:k + 1].std()
        ma = sg * (c[-1] - sma(N - 1)) > 0 and sg * (sma(N - 1) - sma(N - 4)) > 0
        walk = 1 if sum(c[k] > sma(k) + sdv(k) + 1e-12 for k in range(N - 5, N)) >= 3 else -1 if sum(c[k] < sma(k) - sdv(k) - 1e-12 for k in range(N - 5, N)) >= 3 else 0
        want = UNK if r.問4_BB == "スクイーズ" else OK if ma and walk != -sg else NG
        if want != r.問4: miss("問4")
        atr = d.X["atr"][tf][n - 1 - d.off.get(tf, 0)]
        if abs(float(r["SMA20まで_場面足_ATR"]) - sg * (c[-1] - sma(N - 1)) / atr) > .006: miss("SMA距離")
        s = [sma(N - 6 + k) for k in range(6)]; t = [k for k in range(6) if l[n - 6 + k] <= s[k] <= h[n - 6 + k]]
        left = bool(t) and sg * (c[-1] - s[-1]) > 0 and any(sg * (c[N - 6 + k] - s[k]) > 0 and sg * (c[-6 + k] - o[n - 6 + k]) > 0 for k in range(t[0], 6))
        if (OK if left else NG) != r["SMA20に触れて離れた_場面足"]: miss("SMA触れ")
        if r.ダイバ_警戒 != UNK:
            a, b = (int(np.searchsorted(d.end[tf], np.datetime64(r[k], "ns"), "left")) - (n - N) for k in ("ダイバ_t1", "ダイバ_t2"))
            df = np.r_[np.nan, np.diff(c)]; up_ = ewm(np.where(np.isnan(df), np.nan, np.maximum(df, 0)), 1 / 14); dn_ = ewm(np.where(np.isnan(df), np.nan, np.maximum(-df, 0)), 1 / 14)
            with np.errstate(all="ignore"): rs = 100 - 100 / (1 + up_ / dn_)
            mac = ewm(c, 2 / 13) - ewm(c, 2 / 27); px = l if sg > 0 else h; new = (-sg) * (px[b + n - N] - px[a + n - N]) > 1e-9
            want = OK if new and (not (-sg) * (rs[b] - rs[a]) > 0 or not (-sg) * (mac[b] - mac[a]) > 0) else NG
            if want != r.ダイバ_警戒: miss("ダイバ")
        q, mm = X.cands(i)
        if q:
            tfl, sign, y, Te = mm["tf"], mm["sign"], mm["y"], mm["Te"]; got = False
            last = int(np.searchsorted(d.end["M5"], Te, "right"))
            for z in q:
                if not z["near"]: continue
                a, b, sl = z["a"], z["b"], z["slope"]
                i0 = int(np.searchsorted(d.end["M5"], d.end[tfl][a], "right"))
                m = np.searchsorted(d.end[tfl], np.array([read.prev5(d, k) for k in range(i0, last)]), "right")
                out_ = sign * c5[i0:last] - (y[a] + sl * (m - a))
                nxt = np.r_[sign * np.diff(c5[i0:last]), -1]
                if bool(((out_ > 0) & (out_ >= .3 * a5[i0:last] - read.EPS) & (nxt > read.EPS)).any()): continue
                k = np.arange(a, b + 1); f = np.arange(b + 1, mm["n"]); yc = mm["yc"]; v = lambda w: y[a] + sl * (w - a)
                if z["touches"] < 2 or (yc[k] - v(k) > .001).any() or (yc[f] - v(f) > .001).any() or sign * c5[last - 1] - v(mm["n"]) > .001: got = True
            want = NG if got else OK
        else: want = "対象外"
        if want != r.K20_k28: miss("K20")
    print("別の書き方", len(ids), "行 違い", {k: (len(v), v[:4]) for k, v in bad.items()} or 0)


if __name__ == "__main__":
    dict(cut=cut_test, other=other)[sys.argv[1]]()
