"""実験。観測専用 / READY通知不可 / 売買未使用。手順BW: 勢いの列 j1〜j6 と三角の降りる合図 after_xB_cond_t・after_xD_cond_t を別に作り直して照らす。
読んだ決まりの文は SPEC_BJ_D65.md と v7_reading/M1_PLAN.md だけ。step_bj_table.py・step_bt_tri.py は import しない(開かない)。
※書いた者は以前(手順BP)step_bj_table.py の 1〜190 行を読んでいる。勝ち負け・損益は計算しない。
PRIMARY = 照らす前に決めた自分の読み方。他は違いを分けるための別の読み方。
足は FXCM の Bid 1分足(2022-01〜2024-01)。時刻は足の始まり。入る時刻 T より前に終わった足だけ(5分足は終わり<=T)。
python3 -B step_bw_rebuild.py"""
import glob
import gzip
import sys
from pathlib import Path
sys.dont_write_bytecode = True
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]
TAB = HERE / "tables"
MIN = np.timedelta64(1, "m")
NS = lambda v: np.datetime64(v, "ns")


def read(f):
    return pd.read_csv(TAB / f, comment="#", dtype=str, keep_default_na=False)


def bars():
    parts = []
    for y in (2022, 2023, 2024):
        q = pd.read_csv(ROOT / f"data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz", encoding="utf-8-sig", usecols=["DateTime", "BidOpen", "BidHigh", "BidLow", "BidClose"])
        q["t"] = pd.to_datetime(q.DateTime, format="%m/%d/%Y %H:%M:%S.%f")
        parts.append(q[q.t < "2024-02-01"])
    m = pd.concat(parts).drop_duplicates("t").sort_values("t").set_index("t")[["BidOpen", "BidHigh", "BidLow", "BidClose"]]
    m.columns = list("ohlc")
    f = m.resample("5min").agg(dict(o="first", h="max", l="min", c="last")).dropna()
    def arr(x, n):
        s = x.index.values.astype("datetime64[ns]")
        return dict(s=s, e=s + n * MIN, o=x.o.values, h=x.h.values, l=x.l.values, c=x.c.values)
    return arr(m, 1), arr(f, 5)


def flip(b, sg, i0, i1):
    """向きをそろえた足(売りは上下を裏返す)。-> o, h, l, c"""
    o, h, l, c = (b[k][i0:i1] for k in "ohlc")
    return (o, h, l, c) if sg > 0 else (-o, -l, -h, -c)


def pivots(v, low=False):
    """左右2本より高い(低い)足の番号。"""
    x = -v if low else v
    if len(x) < 5: return np.array([], dtype=int)
    k = np.ones(len(x) - 4, bool)
    for d in (-2, -1, 1, 2): k &= x[2:-2] > x[2 + d:len(x) - 2 + d]
    return np.where(k)[0] + 2


# ---------------- 入る前の印 ----------------
def pre(m1, m5, sg, T, line, brk):
    """line: 入る時の線の値段(向きそのまま)。brk: 抜けの時刻。-> {列: 値} 読み方ごと"""
    r = {}
    n1 = int(np.searchsorted(m1["s"], T, "left"))          # 始まりが T より前の1分足
    n5 = int(np.searchsorted(m5["e"], T, "right"))         # 終わりが T 以下の5分足
    a1 = max(0, n1 - 240)
    o, h, l, c = flip(m1, sg, a1, n1); s = m1["s"][a1:n1]; L = sg * line
    # 1
    k = int((c[-5:] > L + 1e-9).sum()); r["j1"] = k >= 4; r["j1_bars"] = k
    # 2 (PRIMARY: 10分の中の足の終値が、その足より前に右2本が終わった直近の山を越えた。最後の物)
    P = pivots(h); hit, first_cross = [], []
    for i in range(len(c)):
        if s[i] < T - 10 * MIN: continue
        j = np.searchsorted(P, i - 2, "left") - 1          # p+2 < i
        if j < 0: continue
        lv = h[P[j]]
        if c[i] > lv + 1e-9:
            hit.append(i)
            if c[i - 1] <= lv + 1e-9: first_cross.append(i)
    r["j2"] = bool(hit)
    ago = lambda i: int((T - s[i]) / MIN)
    r["j2_min_ago"] = ago(hit[-1]) if hit else ""
    r["j2_alt_cross"] = ago(first_cross[-1]) if first_cross else ""
    r["j2_alt_first"] = ago(hit[0]) if hit else ""
    r["j2_alt_end"] = ago(hit[-1]) - 1 if hit else ""
    # 3 (PRIMARY: 直近15本。別: 時計で15分)
    for nm, sel in (("", slice(-15, None)), ("_alt_clock", slice(int(np.searchsorted(s, T - 15 * MIN)), None))):
        body = (c - o)[sel]; up = float(body[body > 0].sum()); dn = float(-body[body < 0].sum())
        r["j3" + nm] = up > dn; r["j3_with" + nm] = round(100 * up, 1); r["j3_against" + nm] = round(100 * dn, 1)
    # 4 (PRIMARY: 進んだ幅=始値から終値の向きの差。平均=前30分を5本ずつの |終値−始値|)
    run = c[-1] - o[-5]
    blocks = [(o[-35 + 5 * i], h[-35 + 5 * i:-30 + 5 * i].max(), l[-35 + 5 * i:-30 + 5 * i].min(), c[-31 + 5 * i]) for i in range(6)]
    base = float(np.mean([abs(b[3] - b[0]) for b in blocks])); rng = float(np.mean([b[1] - b[2] for b in blocks]))
    r["j4"] = run > base + 1e-9; r["j4_run"] = round(100 * run, 1); r["j4_base"] = round(100 * base, 1)
    r["j4r"] = run > rng + 1e-9; r["j4r_base"] = round(100 * rng, 1)
    r["j4_alt_absrun"] = abs(run) > base + 1e-9
    r["j4_alt_c2c"] = (c[-1] - c[-6]) > base + 1e-9; r["j4_alt_c2c_run"] = round(100 * (c[-1] - c[-6]), 1)
    # 5
    a5 = max(0, n5 - 400)
    o5, h5, l5, c5 = flip(m5, sg, a5, n5); s5 = m5["s"][a5:n5]
    ib = int(np.searchsorted(s5, brk, "right")) - 1       # 抜けの時刻を含む足
    if ib < 0: ib = len(c5) - 1
    ib = min(ib, len(c5) - 1)
    Lo, Hi = pivots(l5, True), pivots(h5)
    def leg(low_i, top_to, back_to_end=True):
        """low_i の安値 → その後 top_to までの一番高い所 → その後の一番安い所。戻し/上げ"""
        if low_i is None: return None
        top = low_i + int(np.argmax(h5[low_i:top_to + 1]))
        after = l5[top + 1:] if back_to_end else l5[top + 1:ib + 1]
        up = h5[top] - l5[low_i]
        if up <= 1e-9: return None
        back = h5[top] - after.min() if len(after) else 0.0
        return back / up
    cand = Lo[(Lo + 2 < ib)]
    low_p = int(cand[-1]) if len(cand) else None
    r5 = leg(low_p, len(h5) - 1)
    r["j5"] = "" if r5 is None else r5 < 0.5
    r["j5_ratio"] = "" if r5 is None else round(float(r5), 2)
    # 別: 山を抜けより前までで取る / 直近の確定した谷と山の組
    alts = {"alt_topbrk": leg(low_p, ib)}
    hh = Hi[(Hi + 2 < len(h5))]
    if len(hh):
        top = int(hh[-1]); cl = Lo[Lo < top]
        if len(cl):
            low = int(cl[-1]); up = h5[top] - l5[low]
            after = l5[top + 1:]
            alts["alt_lastpair"] = (h5[top] - after.min()) / up if up > 0 and len(after) else None
        cand2 = Hi[Hi + 2 < ib]
        if len(cand2):                                    # 抜ける前の最後の山までの上げと、その後抜けるまでの戻し
            top = int(cand2[-1]); cl = Lo[Lo < top]
            if len(cl):
                low = int(cl[-1]); up = h5[top] - l5[low]; after = l5[top + 1:ib + 1]
                alts["alt_prebreak"] = (h5[top] - after.min()) / up if up > 0 and len(after) else None
    for k_, v in alts.items(): r["j5_" + k_] = "" if v is None else round(float(v), 2)
    # 6
    body = c5[-1] - o5[-1]; wick = h5[-1] - max(o5[-1], c5[-1])
    r["j6"] = wick < abs(body) - 1e-9; r["j6_wick"] = round(100 * wick, 1); r["j6_body"] = round(100 * abs(body), 1)
    return r


# ---------------- 三角の降りる合図 ----------------
def straight(a_t, a_px, b_t, b_px, tf_min, ends_tf, t_end):
    """線(始まりの足の番号で直線)の、時刻 t_end(足の終わり)の値段。"""
    ia, ib = (int(np.searchsorted(ends_tf, NS(v), "left")) for v in (a_t, b_t))
    slope = (b_px - a_px) / (ib - ia)
    i = int(np.searchsorted(ends_tf, t_end, "left")); back = 0.0
    if 0 < i <= len(ends_tf): back = (float((ends_tf[i - 1] - t_end) / MIN) % tf_min) / tf_min
    return a_px + slope * (i - back - ia)


def exits(m5, sg, T, line_at, band_px, fixed_line):
    """T の後に終わる5分足を順に見て、最初に成り立つ足の終わり。-> {列: 時刻}"""
    n = len(m5["s"]); k0 = int(np.searchsorted(m5["e"], T, "right"))
    base = max(0, k0 - 600); end = min(n, k0 + 12000)
    o, h, l, c = flip(m5, sg, base, end); E = m5["e"][base:end]; P = pivots(l, True); j0 = k0 - base
    want = ["xB", "xB_ratchet", "xB_entryswing", "xD", "xD_fixed", "xD_noband", "xD_fixed_noband"]
    got = dict.fromkeys(want, "")
    first = np.searchsorted(P, j0 - 2, "left") - 1          # 入る前に右2本が終わった直近の谷
    sw0 = l[P[first]] if first >= 0 else None; ratchet = sw0
    for i in range(j0, len(c)):
        j = np.searchsorted(P, i - 2, "left") - 1
        sw = l[P[j]] if j >= 0 else None
        if sw is not None: ratchet = sw if ratchet is None else max(ratchet, sw)
        t = str(E[i])[:16]
        for key, v in (("xB", sw), ("xB_ratchet", ratchet), ("xB_entryswing", sw0)):
            if not got[key] and v is not None and c[i] < v - 1e-9: got[key] = t
        Ls, Lf = sg * line_at(E[i]), sg * fixed_line
        for key, lv, b in (("xD", Ls, band_px), ("xD_fixed", Lf, band_px), ("xD_noband", Ls, 0.0), ("xD_fixed_noband", Lf, 0.0)):
            if not got[key] and c[i] < lv - b - 1e-9: got[key] = t
        if all(got.values()): break
    return got


def main():
    m1, m5 = bars()
    print("1分足", len(m1["s"]), str(m1["s"][0])[:10], "〜", str(m1["s"][-1])[:16])
    main_ = read("step_bp_main.csv"); E = read("step_bj_e2.csv.gz").set_index("id"); ev = read("step_bn_events.csv.gz").set_index("id")
    out = []
    for q in main_[main_["形"] == "e2"].itertuples(index=False):
        x = E.loc[q.id]; sg = 1 if q.side == "買い" else -1
        r = pre(m1, m5, sg, NS(x.e2_t), float(x.e2_line_px), NS(ev.loc[q.id].brk_t))
        out.append(dict(id=q.id, src="主", **r))
    bt = read("step_bt_tri.csv.gz"); bl = read("step_bl_tri.csv.gz").set_index("id")
    ends = {"M5": m5["e"]}
    m15 = (pd.Series(m1["s"]).dt.floor("15min")).drop_duplicates().values.astype("datetime64[ns]"); ends["M15"] = m15 + 15 * MIN
    for x in bt.itertuples(index=False):
        y = bl.loc[x.id]; sg = 1 if x.side == "買い" else -1; T = NS(x.entry_t)
        tag = "upper" if sg > 0 else "lower"; tf = y.tf; n = 5 if tf == "M5" else 15
        line_at = lambda t, y=y, tag=tag, tf=tf, n=n: straight(y[f"{tag}_a_t"], float(y[f"{tag}_a_px"]), y[f"{tag}_b_t"], float(y[f"{tag}_b_px"]), n, ends[tf], t)
        r = pre(m1, m5, sg, T, float(x.line_at_break_px), NS(x.brk_t))
        got = exits(m5, sg, T, line_at, float(x.pre_xD_band_pips or 0) / 100, float(x.pre_line_px))
        r.update(got); r["own_line"] = round(line_at(NS(x.brk_t)), 3)
        out.append(dict(id=x.id, src="三角", **r))
    R = pd.DataFrame(out)
    for k in R.columns[2:]:
        R[k] = R[k].map(lambda v: "" if (isinstance(v, float) and pd.isna(v)) or v is None else ("○" if v else "×") if isinstance(v, (bool, np.bool_)) else v)
    head = "# 実験。観測専用 / READY通知不可 / 売買未使用。手順BW の作り直し(別の読み方の列 _alt_ を含む)。勝ち負けは計算していない。決め方 code/step_bw_rebuild.py。\n"
    (TAB / "step_bw_rebuild.csv.gz").write_bytes(gzip.compress((head + R.to_csv(index=False)).encode(), mtime=0))
    print(R.src.value_counts().to_dict())


if __name__ == "__main__":
    main()
