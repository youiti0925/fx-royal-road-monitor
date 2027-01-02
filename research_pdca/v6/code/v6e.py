"""実験。観測専用 / READY通知不可 / 売買未使用。
v6e: 入りの集め方は v6c のまま。向きだけ v6d(M450)。増えた項目は止めずに列へ記録する。勝ち負け・出方は計算しない。入る判断の足より後は使わない。
python -B v6e.py scan A B DIR   /   python -B v6e.py cut CSV A B OUT"""
import os
import sys
from pathlib import Path
sys.dont_write_bytecode = True
os.environ["V6D"] = "M"                                     # v6d からは向きの直しだけ
sys.path.insert(0, str(Path(__file__).resolve().parent))
import v6d                                                  # noqa: E402
from v6d import v6, v6b, v5, np, pd, Z, mir, EPS, BOTTOMS, TURN_BROKE, OUT_PIPS  # noqa: E402

COLS = ["trig_dow", "m5_far_closes", "m5_crosses", "m5_far_after_break", "straight_fall", "stop_inside_base", "yen_pips", "to_2y_high_pips", "to_2y_low_pips"]


def extras(c, size, r, v, k, iL):
    """記録の列。k(判断の足)までだけで決まる。買いの向きにそろえて書く(売りは上下が逆)。"""
    sg = r["sg"]; lo, hi, cl, _ = mir(c.d, sg); L = sg * r["line"]; o = {}
    dow_ok = any(q <= k and abs(lo[j] - L) <= Z + EPS and v6d.stays(c, sg, L, k + 1, j) and not (cl[j:k + 1] < L - TURN_BROKE - EPS).any()
                 for (q, j) in v6d.dow_pairs(c, sg))
    o["trig_dow"] = "○" if dow_ok else "×"
    if r["type"] == "flip":
        t = int(np.searchsorted(c.d.end["M5"], c.ends[r["line_tf"]][r["q"]], "right")) - 1
        j0 = max(0, t)
    else:
        j0 = int(min(b for nm, b, _ in r["pts"] if nm not in BOTTOMS))

    def side(a):
        x = cl[a:k + 1]
        s = np.where(x > L + .01 + EPS, 1, np.where(x < L - .01 - EPS, -1, 0)); s = s[s != 0]
        return int((x < L - .01 - EPS).sum()), int((np.diff(s) != 0).sum())
    o["m5_far_closes"], o["m5_crosses"] = side(j0)
    brk = int(r["brk"])
    o["m5_far_after_break"] = side(brk)[0] if 0 <= brk <= k else None
    o["straight_fall"] = "○" if all(lo[k - i] < lo[k - i - 1] for i in range(1, 7)) else "×"
    base = [sg * val for nm, b, val in r["pts"] if nm in BOTTOMS]
    base = min(base) if base else (float(lo[int(iL)]) if iL is not None and iL >= 0 else None)
    o["stop_inside_base"] = "-" if base is None else "○" if sg * v["stop"] > base + EPS else "×"
    e = float(v["entry"])
    o["yen_pips"] = round(100 * abs(e - round(e)), 1)
    d, end = c.bars["D"], c.tfend["D"]
    T = c.d.end["M5"][k]; n = int(np.searchsorted(end, T, "right"))
    start = pd.Timestamp(T) - pd.Timedelta(days=730)
    w = d.iloc[int(np.searchsorted(d.t.values, start.to_datetime64())):n]
    j1 = int(np.searchsorted(c.d.end["M5"], end[n - 1], "right"))
    top = max(float(w.h.max()), float(c.d.h[j1:k + 1].max()) if k >= j1 else -1e9)
    bot = min(float(w.l.min()), float(c.d.l[j1:k + 1].min()) if k >= j1 else 1e9)
    o["to_2y_high_pips"] = round(100 * (top - e), 1); o["to_2y_low_pips"] = round(100 * (e - bot), 1)
    return o


def moment_iL(c, r, q):
    k = int(q["k"])
    if str(q["cid"])[2] == "F":
        return next(y["j"] for y in v6b.flip_turns(c, q["size"])[0] if y["k"] == k and v6.flip_r(q["size"], y["fl"])["cid"] == q["cid"])
    if q["entry_strategy"] == "breakout": return None
    return next(x[2] for x in v6.moments(c, r) if x[0] == k and x[1] == q["entry_strategy"])


def row_extras(c, q):
    r, s, ql, st, km, f, v = v6b.redo(c, q)
    return extras(c, q["size"], r, v, int(q["k"]), moment_iL(c, r, q)), (r, s, ql, st, km, f, v)


def cut_check(src, a, b, out):
    m1, c = v6.load_all()
    res = []
    for q in pd.read_csv(src, comment="#", dtype={"cid": str}).iloc[a:b].to_dict("records"):
        x1, (r, s, ql, st, km, f, v) = row_extras(c, q)
        part = m1[m1.t <= pd.Timestamp(q["time_utc"])].reset_index(drop=True)
        try:
            c2 = v5.C(part, part.t.iloc[-1] + pd.Timedelta("1min"))
            x2, (r2, s2, ql2, st2, km2, f2, v2) = row_extras(c2, q)
        except Exception as e:                                                # noqa: BLE001  (出ない = 不一致として残す)
            res.append(dict(name=q["name"], time_utc=q["time_utc"], same=0, diff=f"出ない {type(e).__name__}")); print(res[-1], flush=True); continue
        A, B = v6b.answers(f, v, r, q["size"], s), v6b.answers(f2, v2, r2, q["size"], s2)
        diff = [z for z in f if bool(f[z]) != bool(f2[z])] + [z for z in A if A[z] != B[z]]
        diff += [z for z in ("entry", "stop", "target", "rr", "stop_pips") if v[z] != v2[z]]
        diff += [z for z in COLS if x1[z] != x2[z]] + (["line"] if abs(r["line"] - r2["line"]) > EPS else [])
        res.append(dict(name=q["name"], time_utc=q["time_utc"], same=int(not diff), diff=" ".join(dict.fromkeys(diff))))
        if len(res) % 10 == 0 or diff: print(res[-1], flush=True)
    pd.DataFrame(res).to_csv(out, index=False)


if __name__ == "__main__":
    if sys.argv[1] == "cut": cut_check(sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), sys.argv[5])
    else: v6b.main(sys.argv[1:])
