"""実験。観測専用 / READY通知不可 / 売買未使用。手順BY: K09 の今の表と作り直し(BX)の違いを、原因を1つずつ今の表の決まりに合わせて分ける。勝ち負けは計算しない。
python -B step_by_k09.py  (1分足は step_br_check の作り、今の表の部品は step_be_facts と step_bm_items)"""
import gzip
import importlib.util
import json
from pathlib import Path
import sys
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"
_sp = importlib.util.spec_from_file_location("v7bx_by", HERE / "code/step_bx_check.py")
C = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(C)
R, np, pd, read_csv = C.R, C.np, C.pd, C.read_csv
OK, NG = "○", "×"
EPS = 1e-9
STEPS = ["0 行き過ぎて戻した形も数える", "a 4時間の線の山谷", "b 見る足の本数", "c 近さの幅", "d 戻りの帯(K31C・日足の帯)", "e 日足の線", "f 終値の側", "g 端の値段だけ(今の形)"]


def load():
    m = R.minutes(); B = {tf: R.bars(m, tf) for tf in ("M5", "M15", "H1", "H4", "D")}; P = {tf: C.pivots(B[tf], C.WING[tf]) for tf in ("H4", "D")}
    F = {}
    for p in ("halfyear", "2y_extra"):
        with gzip.open(TAB / f"step_be_facts_{p}.jsonl.gz", "rt", encoding="utf-8") as z:
            for s in z:
                r = json.loads(s); f = r["facts"]
                F[r["id"]] = {k: f.get(k) for k in ("sg", "extreme", "extreme_t", "close", "atr4", "h4_lines", "d_lines", "dwave")}
    return B, P, F


def mine_lines(B, P, T, tf, look):
    b = B[tf]; n = R.n_at(b, T); H, L = P[tf]
    return [float(v) for idx, x in ((H, b["h"]), (L, b["l"])) for v in x[idx[(idx >= n - look) & (idx + C.WING[tf] <= n - 1)]]]


def context(B, P, F, r):
    T = np.datetime64(r["time_utc"], "ns"); sg = 1 if r["side"] == "買い" else -1; f = F[r["id"]]; assert f["sg"] == sg
    m5, m15, h1 = B["M5"], B["M15"], B["H1"]; n15 = R.n_at(m15, T); n5 = R.n_at(m5, T)
    c = dict(T=T, sg=sg, f=f, K31=r["K31"])
    c["win24"] = (m15, n15 - C.SPAN, n15)
    if f["extreme"] is None: c["winx"] = (m5, n5, n5)
    else:
        t = np.datetime64(f["extreme_t"], "ns"); a = int(np.searchsorted(m5["end"], t, "left")); c["winx"] = (m5, min(a, n5 - 1), n5)
    c["win1"] = (m5, n5, n5); c["ext_gap"] = None
    if f["extreme"] is not None:                                    # 戻りの先の5分足1本(extreme_t の前後)
        _b, a, _n = c["winx"]; idx = np.arange(max(a - 1, 0), min(a + 3, n5)); v = m5["l"][idx] if sg > 0 else m5["h"][idx]
        j = int(np.argmin(np.abs(v - f["extreme"]))); c["win1"] = (m5, int(idx[j]), int(idx[j]) + 1); c["ext_gap"] = float(abs(v[j] - f["extreme"])); c["ago_ext"] = int(n5 - 1 - idx[j])
    c["h4_mine"] = mine_lines(B, P, T, "H4", 200); c["d_mine"] = mine_lines(B, P, T, "D", 250)
    c["tol_mine"] = C.TOL * h1["atr"][R.n_at(h1, T) - 1]; c["close_mine"] = m5["c"][n5 - 1]
    # BX の戻りの帯
    b = B["H4"]; n = R.n_at(b, T); H, L = P["H4"]; end, start = (H, L) if sg > 0 else (L, H); end = end[end + C.WING["H4"] <= n - 1]; z = None
    if len(end):
        e = int(end[-1]); s = start[start < e]
        if len(s):
            pe = b["h"][e] if sg > 0 else b["l"][e]; ps = b["l"][s[-1]] if sg > 0 else b["h"][s[-1]]
            z = sorted(pe - (pe - ps) * k for k in C.LEG)
    c["zone"] = z
    return c


def touch(win, lv, tol, sg):
    """窓の足が線に届いたか: 端が線の近く、または足の高値と安値の間に線。-> 一番新しく届いた足が何本前か(0=直近)、届かなければ None。"""
    b, a, n = win
    if n <= a: return None
    l, h = b["l"][a:n], b["h"][a:n]
    hit = np.flatnonzero((l <= lv + EPS) & (h >= lv - EPS))
    if len(hit): return int(n - a - 1 - hit[-1])
    ext = l.min() if sg > 0 else h.max()
    if abs(ext - lv) <= tol + EPS: return int(n - a - 1 - (np.argmin(l) if sg > 0 else np.argmax(h)))
    return None


# K09 の答え
def answer(c, on):
    """on = 今の表の決まりに合わせた原因の集合。-> (答え, 届いた物の並び(名前, 値段, 何本前))"""
    f, sg = c["f"], c["sg"]
    h4 = f["h4_lines"] if "a" in on else c["h4_mine"]
    d = f["d_lines"] if "e" in on else c["d_mine"]
    tol = .25 * f["atr4"] if "c" in on else c["tol_mine"]
    close = f["close"] if "f" in on else c["close_mine"]
    win = c["win1"] if "1" in on else c["winx"] if "b" in on else c["win24"]
    got = []
    for name, lines in (("4時間足の線", h4), ("日足の線", d)):
        for lv in lines:
            if sg * (close - lv) < -EPS: continue
            if "g" in on:
                if f["extreme"] is not None and abs(f["extreme"] - lv) <= tol + EPS: got.append((name, float(lv), None))
            else:
                ago = touch(win, lv, tol, sg)
                if ago is not None: got.append((name, float(lv), ago))
    if "d" in on:
        if c["K31"] == OK: got.append(("戻りの帯(K31 C)", None, None))
        if f["dwave"] and f["dwave"]["ans"] == OK: got.append(("日足の戻りの帯", None, None))
    elif c["zone"]:
        z = c["zone"]; b, a, n = win; far = z[0] if sg > 0 else z[1]
        if n > a and sg * (close - far) >= -EPS:
            l, h = b["l"][a:n], b["h"][a:n]
            ok = ((l <= z[1] + EPS) & (h >= z[0] - EPS)).any() if "g" not in on else (f["extreme"] is not None and z[0] - tol <= f["extreme"] <= z[1] + tol)
            if ok: got.append(("戻りの帯(H4の波)", None, None))
    return (OK if got else NG), got


def best(got, extreme):
    """届いた物のうち、名前を1つ: 線があれば一番新しく届いた線(同じなら端に近い物)。"""
    lines = [g for g in got if g[1] is not None]
    if not lines: return (got[0][0], "", "") if got else ("", "", "")
    g = min(lines, key=lambda g: (g[2] if g[2] is not None else 0, abs(g[1] - extreme) if extreme is not None else 0))
    return g[0], round(g[1], 3), "" if g[2] is None else g[2]


def main():
    B, P, F = load()
    X = read_csv(TAB / "step_bm_items.csv.gz")[["id", "time_utc", "side", "K09", "K31"]]
    bx = read_csv(TAB / "step_bx_check.csv.gz")[["id", "bx_K09"]]
    X = X.merge(bx, on="id", validate="one_to_one"); assert len(X) == 9585 and X.time_utc.max() < "2024-02-01"
    order = "abcdefg"; rows = []
    for r in X.to_dict("records"):
        c = context(B, P, F, r); o = dict(id=r["id"], time_utc=r["time_utc"], side=r["side"], K09_now=r["K09"], K09_bx=r["bx_K09"])
        on = set(); o["s0"] = answer(c, on)[0]
        for k in order: on.add(k); o["s" + k] = answer(c, on)[0]
        for head, on2 in (("K09_fix_wide", set("acdef") | {"b"}), ("K09_fix24", set("acdef"))):
            v, got = answer(c, on2); nm, px, ago = best(got, c["f"]["extreme"])
            o.update({head: v, f"{head}_name": nm, f"{head}_px": px, f"{head}_bars_ago": ago, f"{head}_bar": "" if ago == "" else ("M5" if head == "K09_fix_wide" else "M15")})
        v, got = answer(c, set("abcdefg")); nm, px, _ = best(got, c["f"]["extreme"]); o.update(K09_now_rebuilt=v, K09_now_name=nm, K09_now_px=px, K09_now_extreme=c["f"]["extreme"] if c["f"]["extreme"] is not None else "", K09_now_bars_ago_M5=c.get("ago_ext", ""), extreme_bar_gap_pips="" if c["ext_gap"] is None else round(100 * c["ext_gap"], 2))
        v, got = answer(c, set("acdef1")); nm, px, ago = best(got, c["f"]["extreme"]); o.update(K09_fix=v, K09_fix_name=nm, K09_fix_px=px, K09_fix_bars_ago_M5=c.get("ago_ext", "") if v == OK and px != "" else "")
        rows.append(o)
    Y = pd.DataFrame(rows)
    # 原因: 今の表と違う行が、どの段で同じになるか(最後まで違えば未確認)
    seq = ["K09_bx", "s0"] + ["s" + k for k in order]
    Y["cause"] = ""
    diff = Y.K09_bx != Y.K09_now
    prev = diff.copy()
    for col, label in zip(seq[1:], STEPS):
        now = Y[col] != Y.K09_now
        gone = prev & ~now; new = ~prev & now
        Y.loc[gone, "cause"] = label; Y.loc[new, "cause"] = ""
        print(f"{label}: 消えた {int(gone.sum())} / 新しく違った {int(new.sum())} / 残り {int(now.sum())} / ○の行 {int((Y[col] == OK).sum())}")
        prev = now
    Y.loc[prev, "cause"] = "未確認"
    print("BXの違い", int(diff.sum()), "| 最後の段で今の表を作り直せたか 違い", int((Y.K09_now_rebuilt != Y.K09_now).sum()))
    print("違った3732行が、最後に同じになった段", Y[diff].cause.value_counts().sort_index().to_dict())
    g = pd.to_numeric(Y.extreme_bar_gap_pips, errors="coerce"); print("戻りの先の足の値が合う(差0.1pips以内)", int((g <= .1).sum()), "/", int(g.notna().sum()))
    new = (Y.K09_now == NG) & (Y.K09_fix_wide == OK); print("fix で新しく○", int(new.sum()), "そのうち戻りの先の足1本が線をまたぐ", int((new & (Y.K09_fix == OK)).sum()), "先の後の足だけ", int((new & (Y.K09_fix != OK)).sum()), "| 今○→1bar×", int(((Y.K09_now == OK) & (Y.K09_fix != OK)).sum()))
    for k in ("K09_now", "K09_fix", "K09_fix_wide", "K09_fix24"): print(k, "○", int((Y[k] == OK).sum()), f"{100 * (Y[k] == OK).mean():.1f}%")
    print("今×→fix○", int(((Y.K09_now == NG) & (Y.K09_fix == OK)).sum()), "今○→fix×", int(((Y.K09_now == OK) & (Y.K09_fix == NG)).sum()), "fix の届いた物", Y[Y.K09_fix == OK].K09_fix_name.value_counts().to_dict())
    (TAB / "step_by_k09.csv.gz").write_bytes(gzip.compress(("# 実験。観測専用 / READY通知不可 / 売買未使用。手順BY。K09_now=今の表。K09_fix=今の表の決まり+戻りの先の5分足1本が線をまたぐ。K09_fix_wide=戻りの先から場面の時刻までの5分足。K09_fix24=直近24本の15分足。s0〜sg は原因を順に合わせた答え。\n" + Y.to_csv(index=False)).encode(), mtime=0))


if __name__ == "__main__":
    main()
