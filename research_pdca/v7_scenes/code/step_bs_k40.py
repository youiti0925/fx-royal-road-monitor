"""実験。観測専用 / READY通知不可 / 売買未使用。手順BS(3): 今の K40 の列(step_bi の k40_up_b)の決まりのまま作り直し、○の足と帯を残す。はらみ足も数える形は別の列。
作り手(step_bi_table・items)の関数を呼ぶ。python -B step_bs_k40.py part i n / merge n"""
import gzip
import importlib.util
import pickle
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"
_sp = importlib.util.spec_from_file_location("v7bsbi", HERE / "code/step_bi_table.py")
BI = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(BI)
F, M, read, np, pd, I = BI.F, BI.M, BI.read, BI.np, BI.pd, BI.I
EPS = BI.EPS
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/step_bs")


def h4_px(d, T):
    """read.levels(raw=True) の4時間足の線の値段だけ(K40 は値段しか使わない。触れた回数などは数えない)。同じかは check で確かめる。"""
    off = d.off.get("H4", 0); n = d.n_at("H4", T); h, l = d.arr["H4"][1][off:n], d.arr["H4"][2][off:n]; m = len(h); a = max(0, m - read.LEVEL_LOOK["H4"])
    out = []
    for P, px in zip(read.pivots(d, "H4"), (h, l)):
        out += [dict(tf="H4", px=float(px[q - off])) for q in sorted(P) if a <= q - off and q - off + read.WING["H4"] <= m - 1]
    return out


def one(d, r):
    T = np.datetime64(r["time_utc"], "ns"); sg = 1 if r["side"] == "買い" else -1
    g = F.context.targets[r["src"]][(r["time_utc"], r["side"])]; rep = M.ranked(d, T, g, sg, M.RANK)[0]
    e, word, line_tf = M.row_line(d, T, rep, sg)
    R = dict(T=str(T)[:19], wave=dict(H4=read.wave_big(d, "H4", T)), levels_raw=h4_px(d, T))      # read_data のうち K40 が使う所だけ
    xl = dict(R=R, d=d, tf=line_tf, sg=sg, given=(e, word), flat=None if rep.type == "1" else M.CLS[rep.type])
    w = R["wave"]["H4"]
    Z = [(w["band_lo_px"], w["band_hi_px"], "4時間足の戻りの帯")] if w["ok"] and w["dir"] == sg else []
    Z += [(float(v["px"]) - read.Z, float(v["px"]) + read.Z, "4時間足の線") for v in R["levels_raw"] if v["tf"] == "H4"]
    Z += [(float(p) - read.Z, float(p) + read.Z, "日足の山谷") for p in read.upper_swings(d, T, "H4")[0]]
    bars = sorted([(np.datetime64(k["time"], "ns"), mins, tfj, k) for mins, tfj, k, skip in I._k40_bars(xl) if not skip], key=lambda q: (q[0], q[1]))

    def harami(k):
        return "はらみ足" in k["names"] and k["colour"] == sg

    def hits(ok):
        return [(end, tfj, k, z) for end, _m, tfj, k in bars if ok(k) for z in Z if k["l"] <= z[1] + EPS and k["h"] >= z[0] - EPS]

    def name(k):
        got = [n for n in k["names"]]
        if I.rev_candle(k, sg) and not got: got = ["入る向きの片側のひげ"]
        return "・".join(got) or ("入る向きの片側のひげ" if I.rev_candle(k, sg) else "")

    def cols(head, H):
        if not Z: return {head: BI.UNK, f"{head}_candle_t": "", f"{head}_candle_tf": "", f"{head}_candle_name": "", f"{head}_zone_kind": "", f"{head}_zone_lo": "", f"{head}_zone_hi": "", f"{head}_candles_n": 0}
        if not H: return {head: BI.NG, f"{head}_candle_t": "", f"{head}_candle_tf": "", f"{head}_candle_name": "", f"{head}_zone_kind": "", f"{head}_zone_lo": "", f"{head}_zone_hi": "", f"{head}_candles_n": 0}
        tip = lambda k: k["l"] if sg > 0 else k["h"]
        last = max(h[0] for h in H)                                       # 一番新しい足。帯は足の入る向きと逆の端に一番近い物
        end, tfj, k, z = min((h for h in H if h[0] == last), key=lambda h: (abs(tip(h[2]) - (h[3][0] + h[3][1]) / 2), h[3][2]))
        return {head: BI.OK, f"{head}_candle_t": str(end)[:16], f"{head}_candle_tf": tfj, f"{head}_candle_name": name(k), f"{head}_zone_kind": z[2], f"{head}_zone_lo": round(float(z[0]), 3),
                f"{head}_zone_hi": round(float(z[1]), 3), f"{head}_candles_n": len({(h[0], h[1]) for h in H})}
    o = dict(id=r["id"], time_utc=r["time_utc"], side=r["side"], line_tf=line_tf, bars_looked=len(bars))
    o.update(cols("K40_named", hits(lambda k: I.rev_candle(k, sg))))
    o.update(cols("K40_harami", hits(lambda k: I.rev_candle(k, sg) or harami(k))))
    return o


def rows_in():
    F.targets_all(); return F.both()[["id", "src", "time_utc", "side"]].to_dict("records")


if __name__ == "__main__":
    WORK.mkdir(parents=True, exist_ok=True)
    if sys.argv[1] == "check":
        d = F.load(BI.CACHE); A = rows_in()[50::159]
        bad = sum([v["px"] for v in read.levels(d, np.datetime64(r["time_utc"], "ns"), raw=True) if v["tf"] == "H4"] != [v["px"] for v in h4_px(d, np.datetime64(r["time_utc"], "ns"))] for r in A)
        print("4時間足の線の値段を read.levels と比べた", len(A), "行。違い", bad)
    elif sys.argv[1] == "part":
        i, n = int(sys.argv[2]), int(sys.argv[3]); start = time.time(); d = F.load(BI.CACHE); A = rows_in()[i::n]
        if len(sys.argv) > 4: A = A[:int(sys.argv[4])]
        t1 = time.time(); out = [one(d, r) for r in A]; (WORK / f"k40_{i}_{n}.pkl").write_bytes(pickle.dumps(out)); print(i, len(out), f"読み込み{t1 - start:.0f}秒 計算{time.time() - t1:.0f}秒", flush=True)
    else:
        n = int(sys.argv[2]); X = pd.DataFrame([o for i in range(n) for o in pickle.loads((WORK / f"k40_{i}_{n}.pkl").read_bytes())])
        cur = pd.read_csv(TAB / "step_bi_table.csv.gz", comment="#", dtype=str, keep_default_na=False, usecols=["id", "k40_up_b"])
        X = cur.merge(X, on="id", how="left", validate="one_to_one"); assert len(X) == 9585
        (TAB / "step_bs_k40.csv.gz").write_bytes(gzip.compress(("# 実験。観測専用 / READY通知不可 / 売買未使用。手順BS(3)。K40_named=今の k40_up_b の決まりのまま、○の足と帯。K40_harami=はらみ足(入る向きの色。AIの決め)も数える形。止める条件ではない。\n" + X.to_csv(index=False)).encode(), mtime=0))
        print("今の列との違い", int((X.k40_up_b != X.K40_named).sum()), X[X.k40_up_b != X.K40_named][["id", "k40_up_b", "K40_named"]].head(10).values.tolist())
        print(pd.crosstab(X.K40_named, X.K40_harami))
        for c in ("K40_named_candle_tf", "K40_named_zone_kind", "K40_named_candle_name"): print(c, X[X.K40_named == "○"][c].value_counts().head(12).to_dict())
