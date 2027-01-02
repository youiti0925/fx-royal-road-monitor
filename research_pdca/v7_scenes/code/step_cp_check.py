"""実験。観測専用 / READY通知不可 / 売買未使用。手順CP: 入る所・損切り・利確を本物の1分足で作り直して、数える表(step_cd_trades)と比べる。表は書き換えない。
入る時刻より後の足は読まない(cut で切る。入る分は始値だけ残す)。勝ち負け・pipsの損益は計算しない。
python -B step_cp_check.py run"""
import gzip
import importlib.util
import pickle
import sys
from collections import Counter
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/cp"); WORK.mkdir(parents=True, exist_ok=True)


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


B = _load("v7cpbj", "step_bj_table.py"); E = _load("v7cpeng", "step_cn_engine.py")
np, pd, read, TAB = B.np, B.pd, B.read, B.TAB
ONE, FIVE, PIP, EPS = np.timedelta64(1, "m"), np.timedelta64(5, "m"), .01, 1e-9
rd = lambda f: pd.read_csv(TAB / f, comment="#", dtype=str, keep_default_na=False)


class M1:
    def __init__(self, m1):
        self.df = m1.reset_index(drop=True); self.t = self.df.t.values.astype("datetime64[ns]")

    def cut(self, start, entry):
        """start から入る分 entry まで。入る分は始値だけ(高安終を始値にする)。entry より後の行が無い事を確かめて返す。"""
        a, b = np.searchsorted(self.t, start, "left"), np.searchsorted(self.t, entry, "right")
        x = self.df.iloc[a:b].copy()
        if len(x) and x.t.values[-1].astype("datetime64[ns]") == entry:
            for s in ("Bid", "Ask"):
                for k in ("High", "Low", "Close"): x.iloc[-1, x.columns.get_loc(s + k)] = x.iloc[-1][s + "Open"]
        assert not len(x) or x.t.values.astype("datetime64[ns]").max() <= entry, "入る時刻より後の足が混じった"
        return x


def e2_variant(b, F, side, touch_start, e0_time, line, *, back=True, peak="mine", early=True, wait=30, eps=0.0, left_out=False, push_bar=False):
    """E.entry_e2 と同じ流れで、読みを1つずつ替えられる形。既定は E.entry_e2 と同じ(run で一致を確かめる)。"""
    lo, hi = (b.bl, b.bh) if side > 0 else (-b.bh, -b.bl); c = side * b.bc
    s = b.first_at(touch_start); i0 = b.first_at(e0_time); end = b.first_at(e0_time + np.timedelta64(wait, "m"))
    bottom = s; tops, lows = [], []; done = None; pair = None
    for j in range(s, min(b.n, end)):
        if lo[j] < lo[bottom] - eps:
            if j >= i0: return None, "底を割った"
            bottom = j; tops, lows, done, pair = [], [], None, None
        p = j - 2
        if p > bottom and (p - 2 >= s or left_out or peak == "table"):
            if hi[p - 1] < hi[p] and hi[p - 2] < hi[p] and hi[p + 1] <= hi[p] and hi[p + 2] <= hi[p]: tops.append(p)
            if lo[p - 1] > lo[p] and lo[p - 2] > lo[p] and lo[p + 1] >= lo[p] and lo[p + 2] >= lo[p]:
                lows.append(p)
                if peak == "table" and lo[p] > lo[bottom] + eps:
                    for h in reversed(tops):
                        if h < p and c[h + 1:p + 1].max() <= hi[h] + eps:
                            if pair is None or h >= pair[0]: pair = (h, p)
                            break
        if done is None:
            if peak == "table":
                if pair and c[j] > hi[pair[0]] + eps and (early or j >= i0): done = j
            else:
                for t in reversed(tops):
                    after = [q for q in lows if q > t and lo[q] > lo[bottom] + eps]
                    if not after or (c[t + 1:after[0] + int(push_bar)] > hi[t] + eps).any(): continue
                    if j >= after[0] + 2 and c[j] > hi[t] + eps and (early or j >= i0 - 1): done = j
                    break
        if done is not None and j + 1 >= i0:
            n = j + 1
            return (n, float(b.entry_px(side, "o")[n])) if n < b.n else (None, "足が無い")
        if back and j >= i0:
            g = int(np.searchsorted(F["end"], b.t[j] + ONE, "right")) - 1
            if F["end"][g] == b.t[j] + ONE and side * (F["c"][g] - line[g]) < -EPS: return None, "戻された"
    return None, "来ない"


# 読みの候補(私の道具と表が違う行で、どれに替えると表と一致するか)
ALT = {"押しの足自身の終値が山を越えていたら、その山は使わない": dict(push_bar=True),
       "山と押しの左側の2本に、触れた5分足より前の足も使う": dict(left_out=True),
       "山と押しの組の選び方そのもの(後の押しができるたび、新しい山の組に替える)": dict(peak="table"),
       "値段の小数の丸め(同じ値段を「越えた」「割った」と見る)": dict(eps=EPS),
       "5分足の終値が線の元の側(戻された)を見ない": dict(back=False),
       "e0 より前に越えた形を使わない": dict(early=False),
       "30分の数え方(31分)": dict(wait=31)}


def e2_part(ctx):
    m, d, T = ctx["m"], ctx["d"], ctx["T"]; out = []; tabs = {n: B.rows_of(n) for n in B.A.NAMES}
    for r in T[T["形"] == "e2"].to_dict("records"):
        name = "halfyear" if r["id"][0] == "R" else "2y_extra"; X, G, _a, _b, B3 = tabs[name]; x = next(X[X.id == r["id"]].itertuples(index=False))
        s = B.scene(d, x, G, B3[x.id]); sg = s["sg"]; e0 = s["T"]; entry = np.datetime64(r["入る時刻_utc"], "ns"); ts = d.end["M5"][s["jt"]] - FIVE
        df = m.cut(ts - np.timedelta64(60, "m"), entry); b = E.Bars(df, entry + ONE); F = E.five(b)
        line = np.array([s["fn"](int(np.searchsorted(d.end["M5"], q, "left"))) for q in F["end"]])
        args = (b, F, sg, ts, e0, line)
        mine = E.entry_e2(*args); assert mine == e2_variant(*args), (r["id"], mine, e2_variant(*args))
        def res(v):
            n, px = v
            return ("入らない:" + px) if n is None else (str(b.t[n])[:16], round(px, 3))
        want = (r["入る時刻_utc"], round(float(r["入る値段"]), 3))
        o = dict(id=r["id"], side=r["向き"], e0=str(e0)[:16], touch=str(ts)[:16], table_t=want[0], table_px=want[1], mine=res(mine), cause="")
        hole = bool((np.diff(b.t[b.first_at(ts):]) > ONE).any()) or (b.first_at(e0) < b.n and b.t[b.first_at(e0)] != e0)
        o["hole"] = hole
        if res(mine) != want:
            hits = [k for k, kw in ALT.items() if res(e2_variant(*args, **kw)) == want]
            if hits: o["cause"] = hits[0]
            else:
                acc = {}
                for k, kw in ALT.items():
                    acc.update(kw)
                    if res(e2_variant(*args, **acc)) == want: o["cause"] = "2つ以上の重なり"; break
                else: o["cause"] = "分からない"
            o["kind"] = "入らない" if mine[0] is None else ("私が早い" if str(b.t[mine[0]])[:16] < want[0] else "値段だけ")
        out.append(o)
    return pd.DataFrame(out)


def tri_part(ctx):
    m, d, T = ctx["m"], ctx["d"], ctx["T"]; bl = rd("step_bl_tri.csv.gz").set_index("id"); out = []
    for r in T[T["形"] == "c"].to_dict("records"):
        q = bl.loc[r["id"]]; tf = q.tf; entry = np.datetime64(r["入る時刻_utc"], "ns"); end = d.end[tf]
        n = int(np.searchsorted(end, entry, "right")); C = d.arr[tf][3][:n]; assert end[n - 1] <= entry      # 入る時刻までに閉じた足だけ
        idx = lambda s: int(np.searchsorted(end, np.datetime64(s, "ns"), "left"))
        lines = []
        for k in ("upper", "lower"):
            ia, ib, va, vb = idx(q[f"{k}_a_t"]), idx(q[f"{k}_b_t"]), float(q[f"{k}_a_px"]), float(q[f"{k}_b_px"])
            lines.append((ia, va, ib, (vb - va) / (ib - ia)))
        at = lambda ln, i: ln[1] + ln[3] * (i - ln[0])

        def first_out(start, over=EPS):
            for i in range(start, n):
                up, lw = at(lines[0], i), at(lines[1], i)
                if C[i] > up + over: return i, 1
                if C[i] < lw - over: return i, -1
            return None, 0

        found = idx(q["found_t"]); second = max(lines[0][2], lines[1][2]) + 1
        o = dict(id=r["id"], tf=tf, table_t=r["入る時刻_utc"], table_px=round(float(r["入る値段"]), 3))
        born = found + 1 - int(q.found_ago_bars)
        for nm, start in (("見つけた足から", found), ("2点目の後から", second), ("型が出来た足から", born), ("型が出来た足から・0.001より外", born)):
            i, side = first_out(start, .001 + EPS if "0.001" in nm else EPS)
            if i is None: o[nm] = "抜け無し"; continue
            k = int(np.searchsorted(m.t, end[i], "left")); sg = side
            px = round(float(m.df["AskOpen" if sg > 0 else "BidOpen"].iat[k]), 3) if m.t[k] <= entry else None
            same = m.t[k] <= entry and str(m.t[k])[:16] == r["入る時刻_utc"] and px == o["table_px"] and ("買い" if sg > 0 else "売り") == r["向き"]
            o[nm] = "同じ" if same else f"違う {str(m.t[k])[:16]} {px} {'買い' if sg > 0 else '売り'}"
        out.append(o)
    return pd.DataFrame(out)


def five_of(m):
    """全部の1分足(Bid)から作った5分足。使う時は「終わりが時刻以下」の足だけを切り出す。"""
    b = E.Bars(m.df, np.datetime64("2024-02-01T00:00", "ns")); return E.five(b)


def pivots(F, side, ties=False):
    """ties=False: 左は必ず高い・右は同じも可(追記7の道具と同じ)。True: 左右とも同じ値を含む(表の作りの読み)。"""
    x = F["l"] if side > 0 else -F["h"]
    left = (x[2:-2] <= x[1:-3]) & (x[2:-2] <= x[:-4]) if ties else (x[2:-2] < x[1:-3]) & (x[2:-2] < x[:-4])
    ok = left & (x[2:-2] <= x[3:-1]) & (x[2:-2] <= x[4:])
    return np.flatnonzero(ok) + 2, x


def stop_part(ctx):
    d, T, F = ctx["d"], ctx["T"], ctx["F"]; tabs = {n: B.rows_of(n) for n in B.A.NAMES}; P = {s: pivots(F, s) for s in (1, -1)}; P2 = {s: pivots(F, s, True) for s in (1, -1)}
    bl = rd("step_bl_tri.csv.gz").set_index("id"); out = []

    def newest(side, until, fn=None, P=P):
        """右2本が until までに終わっている一番新しい山谷(fn があれば線の損切り側の物だけ)。-> (番号, 損切り) か None"""
        p, x = P[side]; n = int(np.searchsorted(F["end"], until, "right")); assert n == 0 or F["end"][n - 1] <= until
        for q in p[:np.searchsorted(p, n - 2, "left")][::-1]:
            v = side * float(x[q])
            if fn is None or side * (fn(int(np.searchsorted(d.end["M5"], F["end"][q], "left"))) - v) > EPS: return int(q), round(v - side * PIP, 3)
        return None

    for r in T.to_dict("records"):
        sg = 1 if r["向き"] == "買い" else -1; entry = np.datetime64(r["入る時刻_utc"], "ns"); tab = float(r["損切り"]); px = float(r["入る値段"])
        o = dict(id=r["id"], form=r["形"], table_stop=tab)
        if r["形"] == "e2":
            name = "halfyear" if r["id"][0] == "R" else "2y_extra"; X, G, _a, _b, B3 = tabs[name]; x = next(X[X.id == r["id"]].itertuples(index=False))
            s = B.scene(d, x, G, B3[x.id]); old = newest(sg, s["T"], s["fn"]); new = newest(sg, entry, s["fn"]); lit = newest(sg, entry)
            for nm, v in (("e0まで・線の損切り側", old), ("入るまで・線の損切り側", new), ("入るまで・線を見ない", lit)):
                o[nm] = "" if v is None else v[1]
            for nm, u, fn in (("同じ値も山谷(e0まで)", s["T"], s["fn"]), ("同じ値も山谷(入るまで)", entry, s["fn"]), ("同じ値も山谷(入るまで・線を見ない)", entry, None)):
                v = newest(sg, u, fn, P2); o[nm] = "" if v is None else v[1]
        else:
            v = newest(sg, entry); o["入るまで・線を見ない"] = "" if v is None else v[1]
            q = bl.loc[r["id"]]; k = "upper" if sg > 0 else "lower"; end = d.end[q.tf]          # 抜けた線(斜め)を2点から引く
            ia, ib = (int(np.searchsorted(end, np.datetime64(q[f"{k}_{x}_t"], "ns"), "left")) for x in "ab"); va, vb = float(q[f"{k}_a_px"]), float(q[f"{k}_b_px"])
            v = newest(sg, entry, lambda j: va + (vb - va) / (ib - ia) * (int(np.searchsorted(end, d.end["M5"][j], "left")) - ia), P2); o["同じ値も山谷(入るまで)"] = "" if v is None else v[1]
        out.append(o)
    return pd.DataFrame(out)


def target_part(ctx):
    pre = rd("step_bj_pre.csv.gz").set_index("id"); e0px = pd.to_numeric(pre.e0_px, errors="coerce").to_dict(); e0t = pre.time_utc.to_dict()
    """利確: 文で作り直せる所だけ。(1) キリ番=1円ちょうどか (2) 山谷=その足の種類の左右2本以上の高値(安値)にその値段があるか (3) 入る値段と利確の間に、1時間足の越えられていない山谷(左右5本)が残っていないか。"""
    d, T = ctx["d"], ctx["T"]; bp = {}
    for tf, w in (("H1", 2), ("H4", 2), ("D", 2), ("H1w5", 5)):
        t = tf[:2] if tf.startswith("H") else tf; o_, h, l, c = d.arr[t]
        for side in (1, -1):
            x = h if side > 0 else -l
            ok = np.ones(len(x) - 2 * w, bool)
            for k in range(1, w + 1): ok &= (x[w:-w] >= x[w - k:len(x) - w - k]) & (x[w:-w] >= x[w + k:len(x) - w + k or None])
            bp[(tf, side)] = np.flatnonzero(ok) + w
    rows = []
    name = {"1時間足の小さい山谷": ("H1", "H1"), "1時間足の山谷": ("H1", "H1"), "4時間足の山谷": ("H4", "H4"), "日足の山谷": ("D", "D")}
    for r in T.to_dict("records"):
        sg = 1 if r["向き"] == "買い" else -1; tp = float(r["利確"]); px = float(r["入る値段"]); entry = np.datetime64(r["入る時刻_utc"], "ns"); src = r["t10_src"]
        o = dict(id=r["id"], form=r["形"], src=src, exists="", nearer="")
        if src == "1円のキリ番": o["exists"] = "○" if abs(tp - round(tp)) < 1e-6 else "×"
        elif src in name:
            tf = name[src][0]; n = int(np.searchsorted(d.end[tf], entry, "right"))
            hit = lambda sd: (np.abs(d.arr[tf][1 if sd > 0 else 2][bp[(tf, sd)][bp[(tf, sd)] <= n - 3]] - tp) < 6e-4).any()
            o["exists"] = "○" if hit(sg) or (src == "日足の山谷" and hit(-sg)) else "×"
        T0 = np.datetime64(e0t[r["id"]], "ns") if r["id"] in e0t else entry; assert T0 <= entry          # 表が壁を決める時刻(線は返した足)
        n = int(np.searchsorted(d.end["H1"], T0, "right")); p = bp[("H1w5", sg)]; p = p[(p <= n - 6) & (p >= n - 500)]
        h = d.arr["H1"][1 if sg > 0 else 2][p]; c = d.arr["H1"][3]
        c5 = d.arr["M5"][3]; b5 = np.searchsorted(d.end["M5"], T0, "right")   # 表と同じ: 山谷の足の後の5分足の終値が1pip以上先へ出たら越えた
        gone = lambda q, v: (sg * (c[q + 1:n] - v) > PIP - EPS).any() or (sg * (c5[np.searchsorted(d.end["M5"], d.end["H1"][q], "right"):b5] - v) >= PIP - EPS).any()
        between = [float(v) for q, v in zip(p, h) if sg * (v - px) > 5e-4 and sg * (tp - v) > 5e-4 and not gone(q, v)]
        o["nearer"] = len(between)
        q = e0px.get(r["id"]); o["nearer_ahead_of_e0"] = "" if q is None or np.isnan(q) else sum(sg * (v - q) > 5e-4 for v in between); rows.append(o)
    return pd.DataFrame(rows)


def all_part(ctx):
    m, T = ctx["m"], ctx["T"]; rows = []
    for r in T.to_dict("records"):
        sg = 1 if r["向き"] == "買い" else -1; entry = np.datetime64(r["入る時刻_utc"], "ns"); px, st, tp = (float(r[k]) for k in ("入る値段", "損切り", "利確"))
        k = int(np.searchsorted(m.t, entry, "left")); has = k < len(m.t) and m.t[k] == entry
        a = round(float(m.df.AskOpen.iat[k]), 3) if has else None; b = round(float(m.df.BidOpen.iat[k]), 3) if has else None
        rr = sg * (tp - px) / (sg * (px - st)) if sg * (px - st) > EPS else np.nan
        rows.append(dict(id=r["id"], form=r["形"], has_bar=has, price_ok=has and abs(px - (a if sg > 0 else b)) < 6e-4, other_side=has and abs(px - (b if sg > 0 else a)) < 6e-4 and abs(a - b) > 6e-4,
                         stop_side=sg * (px - st) > EPS, target_side=sg * (tp - px) > EPS, rr=round(float(rr), 2), two=bool(sg * (tp - px) >= 2 * sg * (px - st) - EPS),
                         rr_col_ok=abs(float(r["倍率"]) - rr) < .0101, stop_at_open=sg * ((b if sg > 0 else a) - st) <= EPS if has else False))
    return pd.DataFrame(rows)


def run():
    m1, _c, d = B.A.load(); m = M1(m1[m1.t < pd.Timestamp("2024-02-01")]); T = rd("step_cd_trades.csv.gz")
    ctx = dict(m=m, d=d, T=T, F=five_of(m))
    res = {}
    for nm, f in (("all", all_part), ("tri", tri_part), ("stop", stop_part), ("target", target_part), ("e2", e2_part)):
        res[nm] = f(ctx); res[nm].to_csv(TAB / f"step_cp_{nm}.csv", index=False); print("済", nm, len(res[nm]), flush=True)
    (WORK / "res.pkl").write_bytes(pickle.dumps(res))


if __name__ == "__main__":
    run()
