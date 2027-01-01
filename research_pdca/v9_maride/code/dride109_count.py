"""別ルートの実験。観測専用 / READY通知不可 / 売買未使用。dride109:損切りの置き方だけを変えた前と後。決まりは PREREG_dride109.md。
係のコードは使わず、足と山谷を 1 分足から作り直す。最初に T001〜T024 を係の表と突き合わせ、合わなければ止まる。
  python -B research_pdca/v9_maride/code/dride109_count.py"""
import sys
from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[3]; TAB = ROOT / "research_pdca/v9_maride/tables"
sys.path.insert(0, str(ROOT / "research_pdca/v8_timing116/code"))
import pic_first  # noqa: E402
CUT = pd.Timestamp("2024-02-01")


def load_m1():
    o = []
    for y in (2022, 2023, 2024):
        for ch in pd.read_csv(ROOT / f"data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz", chunksize=20000):
            ch["t"] = pd.to_datetime(ch.DateTime, format="%m/%d/%Y %H:%M:%S.%f"); o.append(ch[ch.t < CUT])
            if (ch.t >= CUT).any(): break
    return pd.concat(o).drop_duplicates("t").sort_values("t").reset_index(drop=True)


def main():
    pic_first.require("dride108_tend"); pic_first.require("dride109")
    m = load_m1(); t = m.t.values; BH, BL, AH, AL, BC, AC = (m[c].values for c in ("BidHigh", "BidLow", "AskHigh", "AskLow", "BidClose", "AskClose"))
    b = m.groupby(m.t.dt.floor("5min")).agg(bh=("BidHigh", "max"), bl=("BidLow", "min"), ah=("AskHigh", "max"))
    bt = b.index.values; bh, bl, ah = b.bh.values, b.bl.values, b.ah.values

    def pivot(T, buy, e):
        j = np.searchsorted(bt, np.datetime64(T - pd.Timedelta(minutes=5)), side="right") - 1    # T までに閉じた最後の足
        for i in range(j - 2, max(2, j - 2000), -1):
            if buy and bl[i] < min(bl[i-2], bl[i-1], bl[i+1], bl[i+2]) and bl[i] - 0.01 < e: return bl[i] - 0.01
            if not buy and bh[i] > max(bh[i-2], bh[i-1], bh[i+1], bh[i+2]) and ah[i] + 0.01 > e: return ah[i] + 0.01
        return np.nan

    def run(T, buy, e, w):
        """w = 損切り幅(円)。利確 2 倍。返り値:結果、pips"""
        a = np.searchsorted(t, np.datetime64(T)); z = np.searchsorted(t, np.datetime64(T + pd.Timedelta(hours=24)))
        if buy: sl, tp = BL[a:z] <= e - w + 1e-9, BH[a:z] >= e + 2 * w - 1e-9
        else: sl, tp = AH[a:z] >= e + w - 1e-9, AL[a:z] <= e - 2 * w + 1e-9
        i = np.argmax(sl) if sl.any() else 10**9; k = np.argmax(tp) if tp.any() else 10**9
        if i == k == 10**9: return "none", 100 * ((BC[z-1] - e) if buy else (e - AC[z-1]))
        return ("loss", -100 * w) if i <= k else ("win", 200 * w)

    def table(d):
        r = []
        for x in d.itertuples():
            T = pd.Timestamp(x.time_utc); buy = x.side == "買い"; s = pivot(T, buy, x.entry); w = abs(x.entry - s)
            r.append((T, x.side, x.entry, *run(T, buy, x.entry, .2), s, 100 * w, *run(T, buy, x.entry, w)))
        return pd.DataFrame(r, columns="time_utc side entry b_res b_pips stop width a_res a_pips".split())

    pk = pd.read_csv(TAB / "dride108t_pick.csv"); ck = pd.read_csv(TAB / "dride109_before_after.csv"); me = table(pk)
    jp = {"勝ち": "win", "負け": "loss", "届かず": "none"}
    bad = [(ck.name[i], me.stop[i], ck.after_stop[i], me.a_res[i], ck.after_result[i], me.b_res[i]) for i in range(24)
           if abs(me.stop[i] - ck.after_stop[i]) > .0006 or me.a_res[i] != jp[ck.after_result[i]] or me.b_res[i] != jp[ck.before_result[i]]]
    print("T001〜T024 を別の計算で:合わない", len(bad), bad)
    if bad: sys.exit("止める")
    med = None; keep = []
    for y, f in (("2022", "dride108_tend_2022.csv"), ("2023", "dride108_confirm_trades.csv")):
        d = pd.read_csv(TAB / f); r = table(d); assert r.width.notna().all()
        print(f"\n{y} 年 {len(r)} 回。前の結果が dride108 と違う行 {(r.b_res.values != d.s20_result.values).sum()}。後の損切り幅 まん中 {r.width.median():.1f}(25% {r.width.quantile(.25):.1f} / 75% {r.width.quantile(.75):.1f} / 一番遠い {r.width.max():.1f})、20 pips 以下 {(r.width <= 20).sum()} 回")
        if med is None: med = r.width.median()
        c = [run(x.time_utc, x.side == "買い", x.entry, med / 100) for x in r.itertuples()]; r["c_res"] = [a for a, _ in c]; r["c_pips"] = [p for _, p in c]
        def show(n, g, res, pips, w):
            W, L, N = ((g[res] == k).sum() for k in ("win", "loss", "none")); net = g[pips] - .5; R = net / w
            print(f"  {n:<26} {len(g):>3} 回 {W:>3} 勝 {L:>3} 敗 届かず {N:>2} 勝率 {100*W/max(W+L,1):4.1f}% {g[pips].sum():+7.0f} pips 費用引き {net.sum():+7.0f} | 1 回あたり R {R.mean():+.3f}(±{R.std()/len(g)**.5:.3f})")
        show("前 20/40", r, "b_res", "b_pips", 20); show("後 押し安値の外", r, "a_res", "a_pips", r.width); show(f"くらべる相手 固定 {med:.1f}", r, "c_res", "c_pips", med)
        for n, g in (("幅 20 以下", r[r.width <= 20]), ("幅 20 超", r[r.width > 20])):
            show(n + " の前", g, "b_res", "b_pips", 20); show(n + " の後", g, "a_res", "a_pips", g.width)
        print("  前→後:", {f"{a}→{b}": int(v) for (a, b), v in r.groupby(["b_res", "a_res"]).size().items()})
        keep.append(r.assign(year=y))
    pd.concat(keep).round(3).to_csv(TAB / "dride109_trades.csv", index=False)


if __name__ == "__main__":
    main()
