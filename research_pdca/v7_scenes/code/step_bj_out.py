"""実験。観測専用 / READY通知不可 / 売買未使用。手順BJ の 3・4・6(降り方・入り直し・負けの分けの材料)。
**入った後の動きを読むので、step_bj_used_for_check.csv の 12 行以外は計算しない**(AI が OK と書くまで)。合計・勝率は出さない。
python -B step_bj_out.py pick / run"""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
_sp = importlib.util.spec_from_file_location("v7bjpre", HERE / "code/step_bj_table.py")
B = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(B)
A, A3, read, np, pd, TAB, gate, MIN, PIP, EPS = B.A, B.A3, B.read, B.np, B.pd, B.TAB, B.gate, B.MIN, B.PIP, B.EPS
SEED, ROWS = 20270110, 12
USED = TAB / "step_bj_used_for_check.csv"
HEAD = "# 実験。観測専用 / READY通知不可 / 売買未使用。手順BJ。プログラムの確かめ用の 12 行だけ(入った後の値動きを見た行)。数える時に別に書く。合計・勝率は出さない。\n"


def pre():
    P = pd.read_csv(TAB / "step_bj_pre.csv.gz", comment="#", dtype=str, keep_default_na=False)
    q = TAB / "step_bj_e2.csv.gz"                          # e2 の列(step_bj_e2.py)を id で横に足す
    return P if not q.exists() else P.merge(pd.read_csv(q, comment="#", dtype=str, keep_default_na=False), on="id", how="left", validate="1:1")


def pick():
    R = pre(); T = R.time_utc.values.astype("datetime64[ns]"); got = []
    for i in np.random.RandomState(SEED).permutation(len(R)):
        if R.e0_judge.iat[i] in ("倍率合格", "見送り") and all(abs(T[i] - T[j]) > np.timedelta64(24, "h") for j in got): got.append(i)
        if len(got) == ROWS: break
    q = R.iloc[got][["id", "time_utc", "side", "tf", "line_name", "e0_judge", "e1_status"]].copy(); q.insert(0, "no", [f"BJ_{k:02d}" for k in range(1, ROWS + 1)])
    USED.write_text(HEAD + f"# 乱数の種 {SEED}。e0 で損切りと利確が置ける行から、24時間以上離して。\n"); q.to_csv(USED, mode="a", index=False); print(q.to_string(index=False))


class Ctx:
    def __init__(self, d, m, s):
        self.d, self.m, self.s = d, m, s; sg = s["sg"]
        self.end = d.end["M5"]; self.O, self.H, self.L, self.C = d.arr["M5"]
        self.sma = pd.Series(self.C).rolling(20).mean().values
        self.atr = np.asarray(d.X["atr"]["M5"], float); assert len(self.atr) == len(self.C)
        self.lo = self.L if sg > 0 else -self.H          # 売りは上下を返す
        self.hi = self.H if sg > 0 else -self.L
        self.out_o = m["bo" if sg > 0 else "ao"]; self.worst = m["bl" if sg > 0 else "ah"]; self.best = m["bh" if sg > 0 else "al"]
        self.in_o = m["ao" if sg > 0 else "bo"]

    def swing(self, j):
        """5分足 j が終わった時の直近の押し安値(戻り高値)。右の2本が j の前に終わっている物。-> 値段"""
        x = self.lo
        for p in range(j - 3, max(j - 3000, 1), -1):
            if x[p] < x[p - 1] and x[p] < x[p - 2] and x[p] <= x[p + 1] and x[p] <= x[p + 2]: return self.s["sg"] * float(x[p])
        return None

    def hit(self, k, stop, tp):
        """1分足 k が損切りか利確に届いたか。同じ足なら損切り。-> (理由, 値段) か None"""
        sg = self.s["sg"]
        if sg * (self.worst[k] - stop) <= EPS: return "損切り", float(min(stop, self.out_o[k]) if sg > 0 else max(stop, self.out_o[k]))
        if sg * (self.best[k] - tp) >= -EPS: return "利確", float(tp)
        return None

    def cond(self, style, j, state):
        sg = self.s["sg"]; c = self.C[j]
        if style == "xB":
            v = self.swing(j); return v is not None and sg * (c - v) < -EPS
        if style == "xC":
            side = sg * (c - self.sma[j])
            if not state["armed"]:
                if side >= 0: state["armed"] = True
                return False
            return side < -EPS
        if style == "xD":
            return sg * (c - self.s["fn"](j)) < -.25 * self.atr[j] - EPS
        return False

    def first_bar(self, ke):
        return int(np.searchsorted(self.end, self.m["t"][ke], "right"))

    def state(self, ke):
        i = self.first_bar(ke) - 1
        return dict(armed=bool(self.s["sg"] * (self.C[i] - self.sma[i]) >= 0))

    def sim(self, ke, stop, tp, style):
        """入る足 ke から。-> dict(reason, k, px, j(形で降りた時の5分足))"""
        j = self.first_bar(ke); st = self.state(ke); n = len(self.m["t"])
        for k in range(ke, n):
            h = self.hit(k, stop, tp)
            if h: return dict(reason=h[0], k=k, px=h[1], j=None)
            if style == "xA" or k + 1 >= n: continue
            while j < len(self.end) and self.end[j] <= self.m["t"][k + 1]:
                if self.cond(style, j, st): return dict(reason="形", k=k + 1, px=float(self.out_o[k + 1]), j=j)
                j += 1
        return dict(reason="まだ", k=n - 1, px=None, j=None)

    def reenter(self, ke, x, stop, tp):
        """形で降りた後の入り直し(1回)。-> dict(status, k, px, stop)"""
        sg = self.s["sg"]; j0 = self.first_bar(ke); best = max(sg * self.C[j0:x["j"] + 1]); j = x["j"] + 1; n = len(self.m["t"])
        for k in range(x["k"], n - 1):
            if self.hit(k, stop, tp): return dict(status="無し(先に元の利確か損切りに届いた)", best=sg * best)
            while j < len(self.end) and self.end[j] <= self.m["t"][k + 1]:
                if sg * self.C[j] > best + EPS:
                    E = float(self.in_o[k + 1]); v = self.swing(j); o = dict(k=k + 1, px=E, best=sg * best, j=j)
                    if v is None or sg * (E - (v - sg * PIP)) <= EPS: return dict(o, status="無し(損切りが置けない)")
                    s2 = round(v - sg * PIP, 3); o["stop"] = s2
                    if sg * (tp - E) <= EPS: return dict(o, status="無し(利確が無い)")
                    ok, _r, _g, rr = gate.check(sg, round(E, 3), s2, tp); o["rr"] = round(rr, 2)
                    return dict(o, status="入り直す" if ok else "無し(2倍に足りない)")
                j += 1
        return dict(status="まだ", best=sg * best)


def one_entry(c, ke):
    s = c.s; sg, stop, tp = s["sg"], s["stop"], s["tp"]; m = c.m
    ts = lambda k: str(m["t"][k])[:16]
    E = round(float(c.in_o[ke]), 3); o = dict(entry_t=ts(ke), entry_px=E, stop=stop, target=tp)
    if sg * (E - stop) <= EPS or sg * (tp - E) <= EPS:
        o["status"] = "入れない(損切りか利確が置けない)"; return o
    o["status"] = "確かめた"; o["judge"] = "倍率合格" if gate.check(sg, E, stop, tp)[0] else "見送り"
    a = c.sim(ke, stop, tp, "xA"); end = a["k"]
    # ---- 6: 持っていた間(入る足〜xA で降りた足)の材料 ----
    up = sg * (c.best[ke:end + 1] - E); dn = sg * (E - c.worst[ke:end + 1]); i, j_ = int(np.argmax(up)), int(np.argmax(dn))
    o.update(mfe_pips=round(100 * float(up[i]), 1), mfe_t=ts(ke + i), mae_pips=round(100 * float(dn[j_]), 1), mae_t=ts(ke + j_))
    if a["reason"] == "損切り":
        z = int(np.searchsorted(m["t"], m["t"][end] + np.timedelta64(120, "m"), "right")); best = c.best[end + 1:z]
        if len(best):
            far = float(max(sg * best))
            o.update(after_stop120_from_stop_pips=round(100 * (far - sg * stop), 1), after_stop120_from_entry_pips=round(100 * (far - sg * E), 1))
    # ---- 分かれ道: 新しい高値(安値)と、xB・xC・xD の条件が最初に成り立った時刻(持っていた間の5分足) ----
    j0 = c.first_bar(ke); last = int(np.searchsorted(c.end, m["t"][end], "right"))      # 降りた1分より前に終わった足まで
    prior = max(c.hi[min(s["jt"], j0 - 1):j0])
    o["t_new_ext"] = next((str(c.end[j])[:16] for j in range(j0, last) if c.hi[j] > prior + EPS), "")
    first = {}
    for style in ("xB", "xC", "xD"):
        st = c.state(ke); j = next((j for j in range(j0, last) if c.cond(style, j, st)), None)
        o[f"t_{style}_cond"] = "" if j is None else str(c.end[j])[:16]
        if j is not None: first[style] = j
    o["first_cond"] = "どれも無し" if not first else "+".join(k for k, v in first.items() if v == min(first.values()))
    o["xC_armed_at_entry"] = "○" if c.state(ke)["armed"] else "×"
    j = next((j for j in range(j0, last) if sg * (c.C[j] - s["fn"](j)) < -EPS), None); o["t_back_over_line"] = "" if j is None else str(c.end[j])[:16]
    # ---- 3・4: 降り方と入り直し ----
    for style in ("xA", "xB", "xC", "xD"):
        x = a if style == "xA" else c.sim(ke, stop, tp, style)
        o.update({f"{style}_reason": x["reason"], f"{style}_t": ts(x["k"]), f"{style}_px": "" if x["px"] is None else round(x["px"], 3)})
        if style == "xA": continue
        if style == "xB": o["xB_new_ext_before"] = "○" if o["t_new_ext"] and np.datetime64(o["t_new_ext"]) <= m["t"][x["k"]] else "×"
        if x["reason"] != "形": o[f"{style}_re"] = "対象外"; continue
        r = c.reenter(ke, x, stop, tp); o.update({f"{style}_re": r["status"], f"{style}_re_ref_close": round(float(r["best"]), 3)})
        if "k" in r: o.update({f"{style}_re_t": ts(r["k"]), f"{style}_re_px": round(r["px"], 3), f"{style}_re_stop": r.get("stop", ""), f"{style}_re_rr": r.get("rr", "")})
        if r["status"] == "入り直す":
            for tag, sty in (("hold", "xA"), ("same", style)):      # 入り直した後: 持つ / 同じ降り方。さらに入り直しはしない
                y = c.sim(r["k"], r["stop"], tp, sty)
                o.update({f"{style}_re_{tag}_reason": y["reason"], f"{style}_re_{tag}_t": ts(y["k"]), f"{style}_re_{tag}_px": "" if y["px"] is None else round(y["px"], 3)})
    return o


def context(ids):
    m1, _c, d = A.load(); m = B.arrays(m1); tab = {n: B.rows_of(n) for n in A.NAMES}; P = pre().set_index("id", drop=False)
    for i in ids:
        X, G, _b, B2, B3 = tab["halfyear" if i[0] == "R" else "2y_extra"]; x = next(X[X.id == i].itertuples(index=False))
        s = B.scene(d, x, G, B3[i]); yield i, Ctx(d, m, s), P.loc[i].to_dict()


def entries(c, y):
    m = c.m
    for e in ("e0", "e1", "e2"):
        if y.get(f"{e}_status") in ("入る", "e0 の前にそろっていた"): yield e, int(np.searchsorted(m["t"], np.datetime64(y[f"{e}_t"], "ns"), "left"))


def triangle_after(c, y):
    """5(三角の行だけ・12行の中だけ): w1 で抜けの瞬間に入った後、w1 の損切りに先に届いたか、反対側の線を終値で抜けたか。"""
    s = c.s; r = s["r"]; tf = r.tf; d = c.d; sg = 1 if y["w_first"] == "上" else -1
    q = read.pattern(d, np.datetime64(r.time_utc, "ns"), tf); other = q["Dn"] if sg > 0 else q["U"]
    i0 = int(np.searchsorted(d.end[tf], np.datetime64(y["w_t"], "ns"), "left")); C = d.arr[tf][3]; m = c.m
    k0 = int(np.searchsorted(m["t"], np.datetime64(y["w_t"], "ns"), "left")); stop = float(y["w1_stop_px"]) if y["w1_stop_px"] else None
    hit = None
    if stop is not None:
        k = np.flatnonzero(sg * ((m["bl"] if sg > 0 else m["ah"])[k0:] - stop) <= EPS); hit = None if not len(k) else m["t"][k0 + int(k[0])]
    o = dict(w1_stop_hit_t="" if hit is None else str(hit)[:16], w_reverse_t="", w_reverse_px="", w_reverse_before_row_T="", w_reverse_after_apex="")
    for i in range(i0 + 1, len(C)):
        lv = float(read.v6h.at(other, i))
        if sg * (C[i] - lv) < -EPS:
            t = d.end[tf][i]; o.update(w_reverse_t=str(t)[:16], w_reverse_px=round(lv, 3), w_reverse_before_row_T="○" if t <= s["T"] else "×",
                     w_reverse_after_apex="○" if float(read.v6h.at(q["U"], i)) <= float(read.v6h.at(q["Dn"], i)) else "×"); break
    return o


def run():
    U = pd.read_csv(USED, comment="#", dtype=str); assert len(U) == ROWS
    rows = []
    for (i, c, y), no in zip(context(list(U.id)), U.no):
        o = dict(no=no, id=i, side=y["side"], line=y["line_name"], e1_status=y["e1_status"], e2_status=y["e2_status"], w_tri=y["w_tri"])
        if y["w_tri"] == "○": o.update(triangle_after(c, y))
        for e, ke in entries(c, y): o.update({f"{e}_{k}": v for k, v in one_entry(c, ke).items()})
        rows.append(o)
    R = pd.DataFrame(rows); p = TAB / "step_bj_check12.csv"; p.write_text(HEAD); R.to_csv(p, mode="a", index=False)
    print(R.set_index("no").T.fillna("").to_string())


if __name__ == "__main__":
    pick() if sys.argv[1] == "pick" else run()
