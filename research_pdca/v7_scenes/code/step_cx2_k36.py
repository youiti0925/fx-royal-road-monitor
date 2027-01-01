"""実験。観測専用 / READY通知不可 / 売買未使用。手順CX-2 の K36 の直し(後ろに 1 つ足すだけ。帯の選び方などは変えない)。
抜けた後に、帯の反対側へ、今の K36 が「抜け」と数えるのと同じ決まり(step_as_table.break_v6 の足)で抜け返されていたら × (抜け返された)。
そのあと もう一度 抜け(同じ決まり)→止め2回以上→戻り(step_ar_table.band_v5 の決まり)がそろえば 元の答えのまま。新しい数字は作らない。
止め2回は「抜け返しの足から、次の抜けの足まで」で数える(AI の読み方)。K36_v8=今の答え、K36_kept=この直しを足した答え。勝ち負けは計算しない。
python -B step_cx2_k36.py  -> tables/step_cx2_k36.csv.gz(数える表の全行・入る時刻)"""
import gzip
import importlib.util
import sys
from collections import Counter
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


AU = _load("cx2kau", "step_au_table.py")
np, pd, read, Z, EPS = AU.np, AU.pd, AU.read, AU.Z, AU.EPS
AS = _load("cx2kas", "step_as_table.py")
RAW = "step_cy_trades.csv.gz"


def breaks(d, T, tf, lo, hi, first, sg):
    """step_as_table.break_v6 の候補を全部返す(同じ足・同じ決まり)。-> [(抜けの前に反対側にいた足, 抜けの1時間足, 時刻, 決まり)]"""
    _o, _h, _l, c = d.arr["H1"]; n1 = d.n_at("H1", T); e1 = d.end["H1"]; edge = hi if sg > 0 else lo; conf = d.end[tf][first + read.WING[tf]]
    n5 = d.n_at("M5", T); o5, _h5, _l5, c5 = d.arr["M5"]; a5 = d.X["atr"]["M5"]; a0 = max(d.n_at("M5", conf), 1); C = []
    if a0 < n5 - 1:
        op, cl = sg * o5, sg * c5; thr = sg * edge + read.BREAK_ATR * a5[a0:n5 - 1]
        for z in np.flatnonzero((cl[a0:n5 - 1] >= thr) & (cl[a0:n5 - 1] > op[a0:n5 - 1]) & (cl[a0 + 1:n5] > cl[a0:n5 - 1]) & (cl[a0 - 1:n5 - 2] < thr)):
            z = a0 + int(z)
            if ((sg * (c5[z:z + 2] - o5[z:z + 2])) >= read.STRONG * a5[z:z + 2] - EPS).any():
                C.append((int(np.searchsorted(e1, d.end["M5"][z], "left")), d.end["M5"][z], "5分足"))
    h0 = max(d.n_at("H1", conf), 1)
    if h0 < n1 - 3:
        b = sg * (c[h0 - 1:n1] - edge) > Z + EPS
        C += [(h0 + int(i), e1[h0 + int(i)], "1時間足4本") for i in np.flatnonzero(~b[:-4] & b[1:-3] & b[2:-2] & b[3:-1] & b[4:])]
    old = np.flatnonzero((c[:n1] < lo - Z - EPS) if sg > 0 else (c[:n1] > hi + Z + EPS))
    K = []
    for bi, t, by in C:
        k = int(np.searchsorted(old, bi, "left")) - 1
        if k >= 0: K.append((int(old[k]), bi, t, by))
    return K


def stop_bars(d, T, sg, s, i0, end):
    """step_aq_table.answer の止めの数え方を、区間 [i0, end) に当てる。"""
    _o, h, l, c = d.arr["H1"]; lo, hi = s["lo"], s["hi"]
    near = lambda q: (q >= lo - Z - EPS) & (q <= hi + Z + EPS)
    q = (near(l[i0:end]) & (c[i0:end] > hi + EPS)) if sg < 0 else (near(h[i0:end]) & (c[i0:end] < lo - EPS))
    ix = np.flatnonzero(q) + i0
    return [int(j) for k, j in enumerate(ix) if k == 0 or j - ix[k - 1] >= 3]


def kept(d, T, sg):
    """-> dict(v8, kept, reason, rp, rev=(1時間足, 時刻, 決まり) か None, again=dict か None)"""
    new, _L, rp, *_ = AU.read_all(d, T, sg); v8 = new["k36_v8"]
    out = dict(v8=v8, kept=v8, reason="", rp=rp, rev=None, again=None, no_stop_rule=v8)
    if rp is None or not (v8.startswith("○") or v8 == "まだ"): return out
    v = rp["v6"]; tf, lo, hi = rp["tf"], rp["lo"], rp["hi"]
    first = next(q for a, b, q in AS.Q.A.zones(d, T, tf, 60 if tf == "H4" else read.LEVEL_LOOK["H1"])[0] if a == lo and b == hi)   # 帯が最初に現れた足(step_as_table.read_all と同じ引き方)
    K = breaks(d, T, tf, lo, hi, first, sg)
    last = max(x[0] for x in K); _l, bi, t, _by = min((x for x in K if x[0] == last), key=lambda x: (x[1], x[2]))
    assert t == v["brk_t"], ("抜けの足が表の関数と合わない", t, v["brk_t"])
    R = [x for x in breaks(d, T, tf, lo, hi, first, -sg) if x[2] > v["brk_t"]]
    if not R: return out
    _l, rbi, rt, rby = max(R, key=lambda x: x[2]); out.update(rev=(rbi, rt, rby), kept="×", reason="抜け返された", no_stop_rule="×")
    again = sorted((x for x in K if x[2] > rt), key=lambda x: (x[1], x[2]))
    if not again: return out
    _l, bi2, t2, by2 = again[0]; n1 = d.n_at("H1", T)
    stops = stop_bars(d, T, sg, rp, rbi, min(bi2, n1))
    atr4 = 100 * read.atr_i(d, "H4", d.n_at("H4", T) - 1 - d.off.get("H4", 0))
    got = AS.R_.band_v5(d, T, sg, dict(rp, brk_t=t2, stops=max(len(stops), 2)), atr4)
    out["again"] = dict(bi=bi2, t=t2, by=by2, stops=stops, kr=got["kr"], base=got["base"])
    if got["base"] == "○":
        out["no_stop_rule"] = v8
        if len(stops) >= 2: out.update(kept=v8, reason="抜け返された後、もう一度そろった")
    return out


def table_word(a):
    return "○" if a == "○" else "まだ" if a == "まだ" else "×"


def context():
    m1, c = AU.S.load(AU.CACHE); assert str(m1.t.max()) < AU.END
    return read.prep(c)


def main():
    d = context(); X = pd.read_csv(TAB / RAW, comment="#", dtype=str, keep_default_na=False); rows = []
    for k, r in enumerate(X.itertuples()):
        T = np.datetime64(r.入る時刻_utc, "ns"); sg = 1 if r.向き == "買い" else -1; o = kept(d, T, sg)
        rp = o["rp"]; g = o["again"]
        rows.append(dict(id=r.id, 形=r.形, 入る時刻_utc=r.入る時刻_utc, K36=r.K36, K36_v8=o["v8"], K36_kept=table_word(o["kept"]), K36_kept_raw=o["kept"], reason=o["reason"],
                         K36_kept_nostop=table_word(o["no_stop_rule"]), band_tf="" if rp is None else rp["tf"], band_lo="" if rp is None else round(float(rp["lo"]), 3), band_hi="" if rp is None else round(float(rp["hi"]), 3),
                         rev_t="" if o["rev"] is None else str(o["rev"][1])[:16], again_t="" if g is None else str(g["t"])[:16], again_stops="" if g is None else len(g["stops"]), again_base="" if g is None else g["base"]))
        if k % 500 == 0: print(k, flush=True)
    R = pd.DataFrame(rows)
    head = "# 実験。観測専用 / READY通知不可 / 売買未使用。手順CX-2 K36 の直し。数える表の全行・入る時刻。作り方 code/step_cx2_k36.py。勝ち負けは計算していない。\n"
    (TAB / "step_cx2_k36.csv.gz").write_bytes(gzip.compress((head + R.to_csv(index=False)).encode(), mtime=0))
    same = R.K36_v8.map(table_word) == R.K36
    print("全行", len(R), "表の K36 と今の作り直しが違う", int((~same).sum()), R[~same].groupby(["形", "K36"]).size().to_dict())
    print("今の答え→直した答え(今の作り直しどうし)", Counter((table_word(a), b) for a, b in zip(R.K36_v8, R.K36_kept)))
    ch = R[R.K36_v8.map(table_word) != R.K36_kept]; print("変わる行", ch.groupby("形").size().to_dict())
    print("抜け返しの後にもう一度そろい○のまま", R[R.reason.str.contains("もう一度")].groupby("K36_kept").size().to_dict(),
          "止め2回を求めない読み方なら変わる行", int((R.K36_kept != R.K36_kept_nostop).sum()))


if __name__ == "__main__":
    main()
