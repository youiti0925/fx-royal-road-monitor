"""実験。観測専用 / READY通知不可 / 売買未使用。手順BJ(D65、設計 ../SPEC_BJ_D65.md)の 1・2・5: 入る前の列(9,585行)。入った後の動きは読まない。勝ち負けは計算しない。
使う足: 入る足の始値まで(e1 を決める時は T から30分までの足を、入る前の足として順に読む)。
python -B step_bj_table.py part 名前 i n / merge / cut i n"""
import gzip
import importlib.util
import pickle
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
_sp = importlib.util.spec_from_file_location("v7bjba3", HERE / "code/step_ba3_table.py")
A3 = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(A3)
A, V, M, read, np, pd, TAB, gate = A3.A, A3.V, A3.M, A3.read, A3.np, A3.pd, A3.TAB, A3.picture_gate
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/step_bj")
MIN = np.timedelta64(1, "m")
PIP, EPS, WAIT_MIN = .01, 1e-9, 30
UNK = "分からない"


def rows_of(name):
    """-> (items の行, 線の表, ba の行, ba2 の行, ba3 の行)"""
    X, G = A.source(name)
    return X, G, A3._tables("step_ba", name), A3._tables("step_ba2", name), A3._tables("step_ba3", name)


def arrays(m1):
    return dict(t=m1.t.values.astype("datetime64[ns]"), **{k: m1[f"{s}{n}"].values.astype(float) for k, s, n in
                (("bo", "Bid", "Open"), ("bh", "Bid", "High"), ("bl", "Bid", "Low"), ("bc", "Bid", "Close"), ("ao", "Ask", "Open"), ("ah", "Ask", "High"), ("al", "Ask", "Low"), ("ac", "Ask", "Close"))})


def scene(d, x, G, ba3):
    T = np.datetime64(x.time_utc, "ns"); sg = 1 if x.side == "買い" else -1
    r = next(G[(x.time_utc, x.side, x.rep_line_id)].sort_values(["after_touch_t", "time_utc"], kind="stable").itertuples(index=False))
    num = lambda v: None if v in ("", None) else float(v)
    return dict(id=x.id, T=T, sg=sg, r=r, fn=A3.line_fn(d, T, r, sg), stop=num(ba3["s6_px"]) if ba3["s6_ok"] == "置ける" else None, tp=num(ba3["t7_px"]),
                jt=int(np.searchsorted(d.end["M5"], np.datetime64(r.after_touch_t, "ns"), "left")))


def m1_pivot(m, sg, last):
    """番号 last 以下で一番新しい1分足の山(売りは谷)。左右2本ずつ。右の2本が last+2 までに終わっている物。"""
    x = m["bh"] if sg > 0 else -m["bl"]
    for p in range(last, max(last - 2000, 1), -1):
        if x[p] > x[p - 1] and x[p] > x[p - 2] and x[p] >= x[p + 1] and x[p] >= x[p + 2]: return p
    return None


def e1_find(d, m, s, k0):
    """-> (状態, 越えた足の番号)。入るのは次の1分足の始値。"""
    sg, fn, T = s["sg"], s["fn"], s["T"]; end5 = d.end["M5"]
    for k in range(k0, len(m["t"])):
        close_t = m["t"][k] + MIN
        if close_t > T + np.timedelta64(WAIT_MIN, "m"): return "入らない(来ない)", None
        j = int(np.searchsorted(end5, close_t, "left"))
        if j < len(end5) and end5[j] == close_t and close_t > T and sg * (d.arr["M5"][3][j] - fn(j)) < -EPS: return "入らない(戻された)", None
        p = m1_pivot(m, sg, k - 3)
        if p is not None and sg * (m["bc"][k] - (m["bh"] if sg > 0 else m["bl"])[p]) > EPS:
            if k + 1 >= len(m["t"]): return "まだ", None
            return "入る", k
    return "まだ", None


def signs(d, m, s, ke, brk):
    """入る足 ke の始値の時点の 6 つの印。brk = 抜けた時刻(空なら分からない)。"""
    sg, fn = s["sg"], s["fn"]; o = {}; Te = m["t"][ke]
    end5 = d.end["M5"]; n = int(np.searchsorted(end5, Te, "right")); O, H, L, C = (v for v in d.arr["M5"])
    mk = lambda v: "○" if v else "×"
    n1 = sum(sg * (m["bc"][k] - fn(int(np.searchsorted(end5, m["t"][k], "right")))) > EPS for k in range(ke - 5, ke))
    o.update(j1=mk(n1 >= 4), j1_bars=int(n1))
    ago = ""
    for k in range(ke - 1, ke - 11, -1):
        p = m1_pivot(m, sg, k - 3)
        if p is None: continue
        lv = (m["bh"] if sg > 0 else m["bl"])[p]
        if sg * (m["bc"][k] - lv) > EPS and sg * (m["bc"][k - 1] - lv) <= EPS: ago = int(ke - k); break
    o.update(j2=mk(ago != ""), j2_min_ago=ago)
    body = sg * (m["bc"][ke - 15:ke] - m["bo"][ke - 15:ke]); up, dn = float(body[body > 0].sum()), float(-body[body < 0].sum())
    o.update(j3=mk(up > dn + EPS), j3_with_pips=round(100 * up, 1), j3_against_pips=round(100 * dn, 1))
    prog = float(sg * (m["bc"][ke - 1] - m["bo"][ke - 5]))
    chunk = [(ke - 35 + 5 * i, ke - 30 + 5 * i) for i in range(6)]
    base = float(np.mean([abs(m["bc"][b - 1] - m["bo"][a]) for a, b in chunk]))
    rng = float(np.mean([m["bh"][a:b].max() - m["bl"][a:b].min() for a, b in chunk]))
    o.update(j4=mk(prog > base + EPS), j4_run_pips=round(100 * prog, 1), j4_base_pips=round(100 * base, 1), j4r=mk(prog > rng + EPS), j4r_base_pips=round(100 * rng, 1))
    o.update(j5=UNK, j5_ratio="", j5b=UNK, j5b_ratio="")
    ib = None if brk == "" else int(np.searchsorted(end5, np.datetime64(brk, "ns"), "left"))
    if ib is not None and ib < n and end5[ib] == np.datetime64(brk, "ns"):
        x = (L if sg > 0 else H) * sg; hi = (H if sg > 0 else L) * sg
        p = next((p for p in range(min(ib - 1, n - 3), max(ib - 2000, 2), -1) if x[p] < x[p - 1] and x[p] < x[p - 2] and x[p] <= x[p + 1] and x[p] <= x[p + 2]), None)
        if p is not None:
            for col, last in (("j5", max(min(s["jt"], n - 1), ib)), ("j5b", ib)):
                a = p + int(np.argmax(hi[p:last + 1])); rise = float(hi[a] - x[p])
                if rise <= EPS: continue
                back = float(hi[a] - x[a:n].min()) / rise
                o.update({col: mk(back < .5), f"{col}_ratio": round(back, 2)})
    i = n - 1; wick = float(H[i] - max(O[i], C[i]) if sg > 0 else min(O[i], C[i]) - L[i]); bd = float(abs(C[i] - O[i]))
    o.update(j6=mk(wick < bd - EPS), j6_wick_pips=round(100 * wick, 1), j6_body_pips=round(100 * bd, 1))
    return o


def price_cols(d, m, s, ke):
    """入る値段(買いは Ask、売りは Bid の始値)と、線・損切り・利確までの距離。"""
    sg = s["sg"]; Te = m["t"][ke]; E = round(float(m["ao" if sg > 0 else "bo"][ke]), 3)
    n = int(np.searchsorted(d.end["M5"], Te, "right")); line = float(s["fn"](n - 1)); atr = float(d.X["atr"]["M5"][n - 1])
    o = dict(t=str(Te)[:16], px=E, spread_pips=round(100 * float(m["ao"][ke] - m["bo"][ke]), 1))
    day = np.timedelta64(1, "D"); q = []
    for back in range(1, 41):
        i = int(np.searchsorted(m["t"], Te - back * day, "left"))
        if i < len(m["t"]) and m["t"][i] == Te - back * day: q.append(m["ao"][i] - m["bo"][i])
        if len(q) == 20: break
    o.update(spread_usual_pips="" if not q else round(100 * float(np.median(q)), 1), line_px=round(line, 3), line_pips=round(100 * sg * (E - line), 1), line_atr=round(sg * (E - line) / atr, 2))
    stop, tp = s["stop"], s["tp"]
    o.update(stop_pips="" if stop is None else round(100 * sg * (E - stop), 1), tp_pips="" if tp is None else round(100 * sg * (tp - E), 1), rr="")
    if stop is None or sg * (E - stop) <= EPS: o["judge"] = "損切りが置けない"
    elif tp is None or sg * (tp - E) <= EPS: o["judge"] = "利確が無い"
    else:
        ok, _r, _g, rr = gate.check(sg, E, stop, tp); o.update(rr=round(rr, 2), judge="倍率合格" if ok else "見送り")
    return o


def triangle(d, s):
    """5: 三角の型の線の場面だけ。T までの足で、2本の線のどちらを先に終値で抜けたか。w1 はその線の値段で入る形(記録だけ)。"""
    r = s["r"]
    if not (r.type == "1" and r.name.startswith("型の線:") and r.name.endswith("三角")): return dict(w_tri="対象外")
    q = read.pattern(d, np.datetime64(r.time_utc, "ns"), r.tf)
    if q.get("U") is None or not r.name.endswith(q["name"]): return dict(w_tri="型を作り直せない", w_name=q["name"])
    tf = r.tf; U, Dn = q["U"], q["Dn"]; n = d.n_at(tf, s["T"]); C = d.arr[tf][3]; at = read.v6h.at
    born = d.n_at(tf, np.datetime64(r.time_utc, "ns")) - q["ago"]; o = dict(w_tri="○", w_name=q["name"])
    for i in range(max(int(U[2]), int(Dn[2])) + 1, n):
        up, lo = float(at(U, i)), float(at(Dn, i))
        side = 1 if C[i] > up + EPS else (-1 if C[i] < lo - EPS else 0)
        if not side: continue
        px, other = (up, lo) if side > 0 else (lo, up); Tb = d.end[tf][i]
        o.update(w_first="上" if side > 0 else "下", w_t=str(Tb)[:16], w_upper_px=round(up, 3), w_lower_px=round(lo, 3), w1_px=round(px, 3),
                 w_other_pips=round(100 * side * (px - other), 1), w_same_side_as_row="○" if side == s["sg"] else "×", w_known_then="○" if i >= born - 1 else "×")
        ib = int(np.searchsorted(d.end["M5"], Tb, "left"))
        sw = A3.swing_stop(d, Tb, side, lambda j, v=px: v, 2, ib)
        if sw is not None:
            st = round(sw[1] - side * PIP, 3)
            o.update(w1_stop_px=st, w1_stop_pips=round(100 * side * (px - st), 1))
        return o
    o["w_first"] = "どちらも抜けていない"
    return o


def one(d, m, x, G, ba2, ba3):
    s = scene(d, x, G, ba3); T = s["T"]; brk = ba2["break_t"] if np.datetime64(s["r"].time_utc, "ns") <= np.datetime64(s["r"].after_touch_t, "ns") else ""
    o = dict(id=x.id, time_utc=x.time_utc, side=x.side, tf=x.tf, line_name=s["r"].name, stop_s6="" if s["stop"] is None else s["stop"], target_t7="" if s["tp"] is None else s["tp"])
    k0 = int(np.searchsorted(m["t"], T, "left"))
    if k0 >= len(m["t"]): o.update(e0_status="まだ", e1_status="まだ")
    else:
        o.update(e0_status="入る", e0_gap_min=int((m["t"][k0] - T) / MIN))
        o.update({f"e0_{k}": v for k, v in {**price_cols(d, m, s, k0), **signs(d, m, s, k0, brk)}.items()})
        st, k = e1_find(d, m, s, k0); o["e1_status"] = st
        if st == "入る": o.update({f"e1_{k_}": v for k_, v in {**price_cols(d, m, s, k + 1), **signs(d, m, s, k + 1, brk)}.items()})
    o.update(triangle(d, s))
    return o


if __name__ == "__main__":
    WORK.mkdir(parents=True, exist_ok=True); mode = sys.argv[1]
    if mode == "part":
        name, i, n = sys.argv[2], int(sys.argv[3]), int(sys.argv[4]); m1, c, d = A.load(); m = arrays(m1); X, G, _b, B2, B3 = rows_of(name)
        rows = [one(d, m, x, G, B2[x.id], B3[x.id]) for x in list(X.itertuples(index=False))[i::n]]
        (WORK / f"{name}_{i}_{n}.pkl").write_bytes(pickle.dumps(rows)); print(name, i, len(rows))
    elif mode == "merge":
        rows = [r for f in sorted(WORK.glob("*_*_*.pkl")) for r in pickle.loads(f.read_bytes())]
        R = pd.DataFrame(rows).set_index("id"); ids = [i for name in A.NAMES for i in rows_of(name)[0].id]
        assert len(R) == len(ids) == 9585 and R.index.is_unique
        R = R.loc[ids].reset_index()
        for c_ in [c_ for c_ in R.columns if c_.endswith(("_bars", "_min_ago", "gap_min"))]: R[c_] = R[c_].map(lambda v: "" if v == "" or pd.isna(v) else int(v))
        head = "# 実験。観測専用 / READY通知不可 / 売買未使用。手順BJ(D65)の入る前の列。止める条件ではない。勝ち負けは計算していない。境目と測り方は AI の仮(../notes/step_bj.md)。\n"
        (TAB / "step_bj_pre.csv.gz").write_bytes(gzip.compress((head + R.to_csv(index=False)).encode(), mtime=0))
        cnt = []
        for c_ in ["e0_status", "e1_status", "e0_judge", "e1_judge", "w_tri", "w_first", "w_same_side_as_row", "w_known_then"] + [f"{e}_{j}" for e in ("e0", "e1") for j in ("j1", "j2", "j3", "j4", "j4r", "j5", "j5b", "j6")]:
            for v, k in R[c_].fillna("").value_counts().items(): cnt.append(dict(column=c_, value=v, rows=int(k)))
        for c_ in ["e0_spread_pips", "e0_line_pips", "e1_line_pips", "e0_stop_pips", "e1_stop_pips", "e0_tp_pips", "e1_tp_pips"]:
            v = pd.to_numeric(R[c_], errors="coerce").dropna()
            for nm, q in (("中央値", .5), ("下から1割", .1), ("上から1割", .9)): cnt.append(dict(column=c_, value=nm, rows=round(float(v.quantile(q)), 2)))
        pd.DataFrame(cnt).to_csv(TAB / "step_bj_counts.csv", index=False); print(pd.DataFrame(cnt).to_string(index=False))
    else:
        i, n = int(sys.argv[2]), int(sys.argv[3]); m1, c, d = A.load()
        R = pd.read_csv(TAB / "step_bj_pre.csv.gz", comment="#", dtype=str, keep_default_na=False)
        pick = R.iloc[[int((j + .5) * len(R) / 30) for j in range(30)]]; bad = []; done = 0
        tab = {name: rows_of(name) for name in A.NAMES}
        for y in pick.iloc[i::n].to_dict("records"):
            name = "halfyear" if y["id"][0] == "R" else "2y_extra"; X, G, _b, B2, B3 = tab[name]; x = next(X[X.id == y["id"]].itertuples(index=False))
            T = pd.Timestamp(y["time_utc"])
            last = pd.Timestamp(y["e1_t"]) if y["e1_status"] == "入る" else T + pd.Timedelta(minutes=WAIT_MIN)
            m2 = m1[m1.t <= last].reset_index(drop=True).copy()
            if len(m2) and m2.t.iat[-1] == last:      # 入る足は始値だけ残す
                for side in ("Bid", "Ask"):
                    for k in ("High", "Low", "Close"): m2.loc[m2.index[-1], side + k] = m2[side + "Open"].iat[-1]
            d2 = read.prep(read.v5.C(m2, last)); got = one(d2, arrays(m2), x, G, B2[x.id], B3[x.id])
            got = {k: str(v) for k, v in got.items()}; done += 1

            def same(a, b):
                if a == b: return True
                try: return abs(float(a) - float(b)) < 1e-9
                except ValueError: return False
            diff = [(k, y[k], got.get(k, "")) for k in y if not same(y[k], got.get(k, ""))]
            if diff: bad.append((y["id"], diff[:5]))
        print("後の足を消して作り直し", done, "違う行", len(bad), bad[:5])
