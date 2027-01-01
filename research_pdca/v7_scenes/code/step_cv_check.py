"""実験。観測専用 / READY通知不可 / 売買未使用。手順CV の点検: 別の書き方で全行。5分足は1分足から自分で作り、山谷・損切り・2倍・持っているかを作り直して表と比べる。
線の値段の式(J.scene の fn)だけは同じ物を使う。勝ち負けは出さない。python -B step_cv_check.py"""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sp = importlib.util.spec_from_file_location("cvchk", HERE / "code/step_cv_build.py"); V = importlib.util.module_from_spec(sp); sp.loader.exec_module(V)
np, pd, rd, NS = V.np, V.pd, V.rd, V.NS


def main():
    m1, c, d = V.A.load(); e2, S = V.scenes()
    g = m1.set_index("t").resample("5min", label="left", closed="left").agg({"BidHigh": "max", "BidLow": "min"}).dropna()
    end = g.index.values.astype("datetime64[ns]") + np.timedelta64(5, "m")
    px = {1: g.BidLow.values, -1: g.BidHigh.values}
    piv = {}
    for sg in (1, -1):
        x = pd.Series(-px[sg] * sg)                                       # 買いは安値、売りは高値を「上向き」にそろえる
        top = (x == pd.concat([x.shift(k) for k in (-2, -1, 0, 1, 2)], axis=1).max(axis=1)) & x.shift(2).notna() & x.shift(-2).notna()
        piv[sg] = np.flatnonzero(top.values)
    e5 = d.end["M5"]; miss = set()

    def stop_of(sg, T, fn):
        p = piv[sg]; n = int(np.searchsorted(end, T, "right"))
        for q in p[:np.searchsorted(p, n - 2, "left")][::-1]:              # q+2 の足が T までに閉じている
            j = int(np.searchsorted(e5, end[q]))
            if j >= len(e5) or e5[j] != end[q]: miss.add(str(end[q])); continue
            v = float(px[sg][q])
            if sg * (fn(j) - v) > 1e-9: return round(v - sg * .01, 3)
        return None

    t = rd("step_cv_trades.csv.gz").set_index("id"); pre = rd("step_bj_pre.csv.gz").set_index("id"); t10 = rd("step_ba5_t10.csv.gz").set_index("id")
    st = rd("step_cv_stops.csv.gz").set_index("id")
    bad_stop, sel, n = [], {}, 0
    for i, (x, G, B3) in S.items():
        s = V.J.scene(d, x, G, B3[x.id]); sg = s["sg"]; E = float(e2.e2_px[i]); q = stop_of(sg, NS(e2.e2_t[i]), s["fn"])
        if q is not None and sg * (E - q) <= 1e-9: q = None
        want = None if st.stop_s6[i] == "" else float(st.stop_s6[i]); n += 1
        if q != want: bad_stop.append((i, q, want))
        tp = t10.t10_px.get(i, "")
        if q is None or tp == "": continue
        risk = int(round(1000 * sg * (E - q))); gain = int(round(1000 * sg * (float(tp) - E)))      # 0.1pips の整数
        if risk > 0 and gain >= 2 * risk: sel[i] = q
    have = t[(t["形"] == "e2") & (t.CV != "落ちた")]
    print("線: 損切り 別の書き方で", n, "行、違う", len(bad_stop), bad_stop[:5], "5分足の時刻が合わない", len(miss))
    print("2倍以上の行: 私", len(sel), "表", len(have), "私だけ", len(set(sel) - set(have.index)), "表だけ", len(set(have.index) - set(sel)))
    print("表の損切りの値が違う", sum(abs(float(have["損切り"][i]) - sel[i]) > 1e-6 for i in set(sel) & set(have.index)))
    bad_tri = []
    y = rd("step_bl_tri.csv.gz").set_index("id")
    for i, r in t[t["形"] == "c"].iterrows():
        q = y.loc[i]; sg = 1 if r["向き"] == "買い" else -1; k = "upper" if sg > 0 else "lower"; te = d.end[q.tf]
        ia, ib = (int(np.searchsorted(te, NS(q[f"{k}_{a}_t"]))) for a in "ab"); va, vb = float(q[f"{k}_a_px"]), float(q[f"{k}_b_px"])
        v = stop_of(sg, NS(r["入る時刻_utc"]), lambda j: va + (vb - va) * (int(np.searchsorted(te, e5[j])) - ia) / (ib - ia))
        if v is None or abs(v - float(r["損切り"])) > 1e-6: bad_tri.append((i, v, r["損切り"]))
    print("三角: 損切り", int((t["形"] == "c").sum()), "行、違う", len(bad_tri), bad_tri[:5])
    # 持っているか(上の足の線→先に抜けた→id の順。前の分は損切りか利確に届くまで)
    ev = rd("step_bn_events.csv.gz").set_index("id"); rank = dict(W=0, D=1, H4=2, H1=3, M15=4, M5=5)
    mt = m1.t.values.astype("datetime64[ns]"); bl, bh, al, ah = (m1[k].values for k in ("BidLow", "BidHigh", "AskLow", "AskHigh"))
    live = t[t.CV != "落ちた"]
    order = sorted(live.index, key=lambda i: (live["入る時刻_utc"][i], rank[ev.line_tf[i]], ev.brk_t[i], i))
    open_, held = [], {}
    for i in order:
        r = live.loc[i]; sg = 1 if r["向き"] == "買い" else -1; T = NS(r["入る時刻_utc"])
        open_ = [o for o in open_ if o[1] > T]
        held[i] = "○" if any(o[0] == sg for o in open_) else "×"
        if held[i] == "×":
            stp, tp = float(r["損切り"]), float(r["利確"]); a = int(np.searchsorted(mt, T)); out = np.datetime64("2100-01-01", "ns")
            lo, hi = (bl, bh) if sg > 0 else (ah, al)
            while a < len(mt):
                b = a + 3000
                hit = np.flatnonzero((sg * (lo[a:b] - stp) <= 1e-9) | (sg * (hi[a:b] - tp) >= -1e-9))
                if len(hit): out = mt[a + hit[0]] + np.timedelta64(1, "m"); break
                a = b
            open_.append((sg, out))
    print("held_main 違う", sum(held[i] != live.held_main[i] for i in live.index), "/", len(live))
    # 入る瞬間に損切りの外
    bo = dict(zip(mt, m1.BidOpen.values)); ao = dict(zip(mt, m1.AskOpen.values)); bad = 0
    for i, r in live.iterrows():
        sg = 1 if r["向き"] == "買い" else -1; T = NS(r["入る時刻_utc"]).astype("datetime64[ns]")
        k = int(np.searchsorted(mt, T)); o = m1.BidOpen.values[k] if sg > 0 else m1.AskOpen.values[k]
        bad += ("○" if sg * (o - float(r["損切り"])) <= 1e-9 else "×") != r.stop_at_open
    print("stop_at_open 違う", bad)


if __name__ == "__main__":
    main()
