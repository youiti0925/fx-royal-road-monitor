"""実験。観測専用 / READY通知不可 / 売買未使用。手順BJ の 12 行の確かめ。step_bj_out と別の書き方(1分足から pandas で 5分足を作り直す)で降りる時刻と値段を出して合わせ、
決め手の足の値を書き出す(手で読むため)。12 行以外は読まない。線の値と ATR は同じ関数を使う。
python -B step_bj_check.py"""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
_sp = importlib.util.spec_from_file_location("v7bjo", HERE / "code/step_bj_out.py")
O = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(O)
B, np, pd, TAB = O.B, O.np, O.pd, O.TAB


def main():
    U = pd.read_csv(O.USED, comment="#", dtype=str)
    R = pd.read_csv(TAB / "step_bj_check12.csv", comment="#", dtype=str, keep_default_na=False).set_index("id")
    m1 = O.A.load()[0]; q = m1.set_index("t")
    five = q.resample("5min").agg({"BidOpen": "first", "BidHigh": "max", "BidLow": "min", "BidClose": "last"}).dropna()
    end = (five.index + pd.Timedelta("5min")).values.astype("datetime64[ns]"); C, H, L = (five[f"Bid{k}"].values for k in ("Close", "High", "Low"))
    sma = five.BidClose.rolling(20).mean().values; mt = m1.t.values.astype("datetime64[ns]")
    hh = lambda v: str(v)[5:16].replace("T", " ")
    total = bad = 0; text = []
    for (i, c, y), no in zip(O.context(list(U.id)), U.no):
        s = c.s; sg = s["sg"]
        assert np.allclose(c.C[-len(C):], C) if len(C) <= len(c.C) else False, (len(C), len(c.C))
        off = len(c.C) - len(C)
        for e, ke in O.entries(c, y):
            r = R.loc[i]
            if r.get(f"{e}_status") != "確かめた": continue
            stop, tp = s["stop"], s["tp"]; bid = sg > 0
            worst = m1["BidLow" if bid else "AskHigh"].values; best = m1["BidHigh" if bid else "AskLow"].values
            opn = m1["BidOpen" if bid else "AskOpen"].values
            hs = np.flatnonzero(sg * (worst[ke:] - stop) <= 1e-9); ht = np.flatnonzero(sg * (best[ke:] - tp) >= -1e-9)
            kh = min([ke + int(a[0]) for a in (hs, ht) if len(a)] or [len(mt)])
            j0 = int(np.searchsorted(end, mt[ke], "right"))
            x = (L if sg > 0 else H) * sg
            piv = np.array([p for p in range(max(j0 - 3000, 2), min(j0 + 2000, len(x) - 2)) if x[p] < min(x[p - 1], x[p - 2]) and x[p] <= min(x[p + 1], x[p + 2])])
            text.append(f"## {no} {i} {r.side} {e}: 入る {hh(mt[ke])} {r[e + '_entry_px']}(その足の{'Ask' if bid else 'Bid'}始値 {m1['AskOpen' if bid else 'BidOpen'].values[ke]:.3f}) 損切り {stop} 利確 {tp}")
            for style in ("xA", "xB", "xC", "xD"):
                kf, jf, why = len(mt), None, ""
                if style != "xA":
                    armed = sg * (C[j0 - 1] - sma[j0 - 1]) >= 0
                    for j in range(j0, len(C)):
                        if end[j] > mt[min(kh, len(mt) - 1)]: break
                        if style == "xB":
                            p = int(piv[piv <= j - 3][-1]); v = sg * x[p]; ok = sg * (C[j] - v) < -1e-9; why = f"終値 {C[j]:.3f} と押し安値/戻り高値 {v:.3f}({hh(end[p])} の足) 前の足の終値 {C[j - 1]:.3f}"
                        elif style == "xC":
                            if not armed:
                                armed = sg * (C[j] - sma[j]) >= 0; continue
                            ok = sg * (C[j] - sma[j]) < -1e-9; why = f"終値 {C[j]:.3f} と 20本平均 {sma[j]:.3f} 前の足 {C[j - 1]:.3f} / {sma[j - 1]:.3f}"
                        else:
                            lv = s["fn"](j + off); band = .25 * c.atr[j + off]; ok = sg * (C[j] - lv) < -band - 1e-9; why = f"終値 {C[j]:.3f} と 線 {lv:.3f} 帯 {band:.3f}"
                        if ok:
                            kf = int(np.searchsorted(mt, end[j], "left")); jf = j; break
                k = min(kh, kf)
                if kf <= kh and kf < len(mt):
                    reason, px = "形", opn[kf]; ev = f"{hh(end[jf])} に閉じた5分足: {why} → 次の1分足 {hh(mt[kf])} 始値 {opn[kf]:.3f}"
                elif kh < len(mt):
                    stopped = sg * (worst[kh] - stop) <= 1e-9
                    reason = "損切り" if stopped else "利確"; px = (min(stop, opn[kh]) if sg > 0 else max(stop, opn[kh])) if stopped else tp
                    ev = f"{hh(mt[kh])} の1分足: 逆の端 {worst[kh]:.3f} 順の端 {best[kh]:.3f} 始値 {opn[kh]:.3f}(前の分の逆の端 {worst[kh - 1] if kh > ke else float('nan'):.3f})"
                else: reason, px, ev = "まだ", None, ""
                got = (r[f"{e}_{style}_reason"], r[f"{e}_{style}_t"], r[f"{e}_{style}_px"])
                mine = (reason, str(mt[k])[:16], None if px is None else round(float(px), 3))
                total += 1; same = got[0] == mine[0] and got[1] == mine[1] and (mine[2] is None or abs(float(got[2]) - mine[2]) < 1e-6); bad += not same
                text.append(f"{style}: {reason} {hh(mt[k])} {'' if px is None else f'{px:.3f}'} [{'合う' if same else '違う ' + str(got)}] {ev}")
                if style != "xA" and r.get(f"{e}_{style}_re") not in ("", "対象外"):
                    ref = max(sg * C[j0:jf + 1]) * sg; n2 = None; cancel = None
                    for j in range(jf + 1, len(C)):
                        a = kf; b = int(np.searchsorted(mt, end[j], "left"))
                        h = np.flatnonzero((sg * (worst[a:b] - stop) <= 1e-9) | (sg * (best[a:b] - tp) >= -1e-9))
                        if len(h): cancel = a + int(h[0]); break
                        if sg * (C[j] - ref) > 1e-9: n2 = j; break
                    if cancel is not None:
                        mine_s = "無し(先に元の利確か損切りに届いた)"; ev = f"降りた中の一番良い終値 {ref:.3f}。越える前に {hh(mt[cancel])} で届いた(端 {worst[cancel]:.3f} / {best[cancel]:.3f})"
                    else:
                        k2 = int(np.searchsorted(mt, end[n2], "left")); E2 = m1["AskOpen" if bid else "BidOpen"].values[k2]; p = int(piv[piv <= n2 - 3][-1]); st2 = sg * x[p] - sg * .01
                        rr = sg * (tp - E2) / (sg * (E2 - st2)); mine_s = "入り直す" if rr >= 2 else "無し(2倍に足りない)"
                        ev = f"一番良い終値 {ref:.3f} を {hh(end[n2])} の終値 {C[n2]:.3f} が越えた → {hh(mt[k2])} 入り {E2:.3f} 損切り {st2:.3f}({hh(end[p])} の山谷) 倍率 {rr:.2f}"
                    total += 1; same = r[f"{e}_{style}_re"] == mine_s; bad += not same
                    text.append(f"   入り直し: {mine_s} [{'合う' if same else '違う ' + r[f'{e}_{style}_re']}] {ev}")
                    if r.get(f"{e}_{style}_re") == "入り直す":
                        text.append(f"     持つ: {r[f'{e}_{style}_re_hold_reason']} {r[f'{e}_{style}_re_hold_t']} {r[f'{e}_{style}_re_hold_px']} / 同じ降り方: {r[f'{e}_{style}_re_same_reason']} {r[f'{e}_{style}_re_same_t']} {r[f'{e}_{style}_re_same_px']}")
    (TAB / "step_bj_check12_trace.txt").write_text(O.HEAD + "\n".join(text) + "\n")
    print("\n".join(text)); print("別の書き方と比べた", total, "違う", bad)


if __name__ == "__main__":
    main()
