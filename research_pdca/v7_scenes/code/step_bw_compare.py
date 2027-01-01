"""実験。観測専用 / READY通知不可 / 売買未使用。手順BW の照らし合わせ。step_bw_rebuild.py(先に固定した読み方)の後に回す。
今の列を再現できる読み方(THEIRS: 照らして分かった物)を作り、違いを分ける。(イ)= 戻しに高値より前の安値が入る、を 1分足で順を確かめて直した列 j5_fix・j5b_fix を足す。勝ち負けは計算しない。
python3 -B step_bw_compare.py"""
import gzip
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sp = importlib.util.spec_from_file_location("v7bw", HERE / "code/step_bw_rebuild.py"); W = importlib.util.module_from_spec(sp); sp.loader.exec_module(W)
np, pd, NS, MIN, TAB = W.np, W.pd, W.NS, W.MIN, W.TAB
m1, m5 = W.bars()
M15 = pd.Series(m1["s"]).dt.floor("15min").drop_duplicates().values.astype("datetime64[ns]") + 15 * MIN


def piv(v, low=False):
    """山: 左2本より高く、右2本以上(同じ高さ可)。"""
    x = -v if low else v
    k = (x[2:-2] > x[1:-3]) & (x[2:-2] > x[:-4]) & (x[2:-2] >= x[3:-1]) & (x[2:-2] >= x[4:])
    return np.where(k)[0] + 2


def j2(sg, T):
    n = int(np.searchsorted(m1["s"], T)); o, h, l, c = W.flip(m1, sg, n - 240, n); s = m1["s"][n - 240:n]; P = piv(h); hit = []
    for i in range(int(np.searchsorted(s, T - 10 * MIN)), len(c)):
        j = np.searchsorted(P, i - 2) - 1
        if j >= 0 and c[i] > h[P[j]] + 1e-9 and c[i - 1] <= h[P[j]] + 1e-9: hit.append(i)
    return ("○", str(int((T - s[hit[-1]]) / MIN))) if hit else ("×", "")


def j5(sg, T, brk, top_until):
    """-> (今と同じ値, 直した値)。top_until: 高値を探す足の終わり(この番号の足は含まない)を返す時刻。"""
    n = int(np.searchsorted(m5["e"], T, "right")); base = n - 700
    o, h, l, c = W.flip(m5, sg, base, n); s = m5["s"][base:n]
    X = int(np.searchsorted(m5["s"], brk, "right")) - 1 - base          # 抜けの足の次の足(三角は窓の外でもよい)
    P = piv(l, True); a = P[P < X - 1]
    if not len(a): return None, None
    lo = int(a[-1]); t1 = min(max(int(np.searchsorted(m5["s"], top_until, "right")) - 1 - base, lo + 1), len(h))
    top = lo + int(np.argmax(h[lo:t1])); H = h[top]
    up = H - l[lo]
    if up <= 0: return None, None
    now = (H - l[top:].min()) / up
    i0, i1 = np.searchsorted(m1["s"], [s[top], s[top] + 5 * MIN])
    _o, mh, ml, mc = W.flip(m1, sg, int(i0), int(i1))
    k = int(np.argmax(mh))                           # 一番高い1分。その分は終値だけを後とする
    after = [mc[k]] + list(ml[k + 1:]) + list(l[top + 1:])
    return float(now), float(max(H - min(after), 0) / up)


def main():
    R = W.read("step_bw_rebuild.csv.gz").set_index("id"); E = W.read("step_bj_e2.csv.gz").set_index("id")
    B = W.read("step_bt_tri.csv.gz").set_index("id"); ev = W.read("step_bn_events.csv.gz").set_index("id")
    bl = W.read("step_bl_tri.csv.gz").set_index("id"); main_ = W.read("step_bp_main.csv").set_index("id")
    h5, l5, c5 = m5["h"], m5["l"], m5["c"]; pc = np.r_[c5[0], c5[:-1]]
    atr = pd.Series(np.maximum(h5 - l5, np.maximum(abs(h5 - pc), abs(l5 - pc)))).ewm(alpha=1 / 14, adjust=False).mean().values
    out = []
    for i, q in R.iterrows():
        tri = q.src == "三角"; S = B if tri else E; p = "" if tri else "e2_"; x = S.loc[i]
        sg = 1 if (B.side[i] if tri else main_.side[i]) == "買い" else -1
        T = NS(x.entry_t if tri else x.e2_t); brk = NS(x.brk_t if tri else ev.brk_t[i])
        o = dict(id=i, src=q.src)
        o["j2_now"], o["j2_now_min"] = j2(sg, T)
        o["j5b_now"], o["j5b_fix"] = j5(sg, T, brk, brk)
        o["j5_now"], o["j5_fix"] = j5(sg, T, brk, brk) if tri else j5(sg, T, brk, NS(x.e2_bottom_t) + 5 * MIN)   # 主は底の足まで
        if tri:
            y = bl.loc[i]; tag = "upper" if sg > 0 else "lower"; ends = m5["e"] if y.tf == "M5" else M15
            ia, ib = (int(np.searchsorted(ends, NS(y[f"{tag}_{k}_t"]))) for k in "ab")
            pa, pb = float(y[f"{tag}_a_px"]), float(y[f"{tag}_b_px"]); k0 = int(np.searchsorted(m5["e"], T, "right")); got = ""
            for k in range(k0, min(len(c5), k0 + 12000)):
                L = pa + (pb - pa) / (ib - ia) * (int(np.searchsorted(ends, m5["e"][k])) - ia)
                if sg * (c5[k] - L) < -0.25 * atr[k] - 1e-9: got = str(m5["e"][k])[:16]; break
            o["xD_now"] = got
        out.append(o)
    C = pd.DataFrame(out).set_index("id")
    for src, S, p in (("主", E, "e2_"), ("三角", B, "")):
        r, c, s = R[R.src == src], C[C.src == src], S.loc[R[R.src == src].index]
        print("=====", src, len(r))
        for k in ("j1", "j3", "j4", "j4r", "j6"): print(k, "違う", int((r[k] != s[p + k]).sum()))
        d = r.j2 != s[p + "j2"]; left = c.j2_now != s[p + "j2"]
        print("j2 最初の読み方と違う", int(d.sum()), "→ 今の読み方でも残る(未確認)", int(left.sum()), list(left[left].index)[:5], "分も一致", int((c.j2_now_min == s[p + "j2_min_ago"]).sum()))
        strict_cross = np.where(r.j2_alt_cross != "", "○", "×")
        print("  同じ高さを山にしない(左右とも「より高い」)読み方だと今の○×と違う", int((strict_cross != s[p + "j2"]).sum()), "うち今○→×", int(((strict_cross == "×") & (s[p + "j2"] == "○")).sum()))
        for k in ("j5", "j5b"):
            now = pd.to_numeric(c[k + "_now"]); fix = pd.to_numeric(c[k + "_fix"]); th = pd.to_numeric(s[p + k + "_ratio"], errors="coerce")
            same = (now - th).abs() <= 0.0051; same |= now.isna() & th.isna()
            first = r[k if k == "j5" else "j5"] != s[p + k]
            mark = np.where(fix.isna(), "", np.where(fix < 0.5, "○", "×"))
            ch = (mark != s[p + k]) & same
            print(k, "最初の読み方と○×が違う", int(first.sum()), "今の値を再現", int(same.sum()), "再現できない(未確認)", int((~same).sum()), "直すと○×が変わる", int(ch.sum()), "×→○", int((ch & (mark == "○")).sum()), "直すと比が変わる", int((((fix - now).abs() > 0.0051) & same).sum()))
            C.loc[c.index, k + "_same"] = np.where(same, "○", "×")
            C.loc[c.index, k + "_fix_mark"] = np.where(same, mark, "未確認")
        if src == "三角":
            for k, col in (("xB", "after_xB_cond_t"), ("xD", "after_xD_cond_t")):
                print(k, "最初の読み方と違う", int((r[k] != s[col]).sum()), end="")
                if k == "xD": print(" → 帯と線の読み方を合わせて残る", int((c.xD_now != s[col]).sum()))
                else: print()
    head = "# 実験。観測専用 / READY通知不可 / 売買未使用。手順BW。*_now = 今の列を再現する読み方、j5_fix・j5b_fix = 戻しから高値より前の値段を除いた直し(_fix_mark が ○×。今の値を再現できない行は 未確認)。勝ち負けは計算していない。code/step_bw_compare.py。\n"
    (TAB / "step_bw_fix.csv.gz").write_bytes(gzip.compress((head + C.to_csv()).encode(), mtime=0))


if __name__ == "__main__":
    main()
