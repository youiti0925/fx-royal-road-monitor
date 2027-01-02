"""実験。観測専用 / READY通知不可 / 売買未使用。手順 PM と xR の別計算(別の係。MOMENTUM_EXIT_PLAN.md の文だけから書いた)。
単体で本物の値動きは読まない。本物は run_real()(門 2 つと ROYAL1_TRADES が要る)を royal_count の後から呼ぶ。

trades: id・向き(買い/売り)・入る時刻・入る値段・損切り・利確。 m1: t(足の始まり)・Bid/Ask の Open High Low Close。

文に無い所の仮の読み(「仮」):
 仮A  「同じ足で損切りか利確に当たった時」= 状態を見る足(当たった足では持っていないので状態を作らない)。次の 1 分足の始値がもう損切り・利確の外なら入れない。
      始値が内側で同じ分の後の動きで当たる行は入れる(後の動きで行を選ばない)。SAME='next' は前の読み。
 仮B  状態を見る 5 分足 = 始まりが入る時刻以上で、終わりまで持っている足。b1 の山は step_dd_motion と同じ(入る時刻を含む 5 分足から。出る側の値段)。
 仮C  b2 の終値と平均線は Bid(xC と同じ)。同じ値は「はい」にしない。23 本そろわない所は b2 無し。
 仮D  一番先の値段 = 入った 1 分足から降りる手前の 1 分足までの Bid の高値(売りは安値)。越えた最初の 5 分足だけ見る(2 倍に足りなければ終わり)。
 仮E  入り直した後は降りない(損切りか利確まで)。
 仮F  R はどの回も 1 回目の損切り幅で割る。場面の R・pips は回の和。勝ち = 場面の pips の和 > 0。
 仮G  日 = UTC の入る日。引き直しはそのマスにある日だけを引く。比べ方も 2,000 回・95%・種 20270101。
 仮H  xR の「戻った」= 入る向きの側へ出た時。2 倍に足りない後は、一度はっきり反対側へ出てから(同じ値はまだ反対側に出ていない。PREREG_ROYAL1 の xC と同じ)。
      降りている間に損切りか利確の値段に届いたら場面は終わり。
 仮I  入り直す分の始値で、出る側がもう損切り・利確の外なら入らない。
 仮J  平均の損に 0 pips の場面は入れない(0 は勝ちでも損でもない)。"""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
import numpy as np
import pandas as pd

FOLDER = Path(__file__).resolve().parents[1]
ROOT = FOLDER.parents[1]
EPS, PIP, SEED, NBOOT = 1e-9, 0.01, 20270101, 2000
_sp2 = importlib.util.spec_from_file_location("pm2_boot2", Path(__file__).resolve().parent / "step_boot2.py")
B2 = importlib.util.module_from_spec(_sp2); _sp2.loader.exec_module(B2)
_sp_bn = importlib.util.spec_from_file_location("pm2_bn", Path(__file__).resolve().parent / "step_bn_common.py"); BN = importlib.util.module_from_spec(_sp_bn); _sp_bn.loader.exec_module(BN)
SIDE = {"買い": 1, "売り": -1}
Y1 = (np.datetime64("2022-02-11"), np.datetime64("2023-02-01"))
Y2 = (np.datetime64("2023-02-01"), np.datetime64("2024-02-01"))
MIN = np.timedelta64(1, "m").astype("timedelta64[ns]")
SAME = "state"


class Data:
    def __init__(self, m1):
        self.t = m1.t.values.astype("datetime64[ns]"); self.n = len(m1)
        self.p = {k: m1[k].values.astype(float) for k in (a + b for a in ("Bid", "Ask") for b in ("Open", "High", "Low", "Close"))}
        key = self.t.astype("int64") // (300 * 10**9)
        st = np.flatnonzero(np.r_[True, key[1:] != key[:-1]]); en = np.r_[st[1:], self.n]
        self.start = (key[st] * 300 * 10**9).astype("datetime64[ns]"); self.end = self.start + 5 * MIN
        self.last1 = en - 1
        self.five = {s: (np.maximum.reduceat(self.p[s + "High"], st), np.minimum.reduceat(self.p[s + "Low"], st), self.p[s + "Close"][en - 1]) for s in ("Bid", "Ask")}
        c = self.five["Bid"][2]
        self.ma = np.full(len(c), np.nan)
        if len(c) >= 20: self.ma[19:] = np.lib.stride_tricks.sliding_window_view(c, 20).mean(axis=1)
        self.closed = int(np.searchsorted(self.end, self.t[-1] + MIN, "right"))       # 終わった 5 分足の数

    def inn(self, s): return self.p["AskOpen" if s > 0 else "BidOpen"]
    def out(self, s, k): return self.p[("Bid" if s > 0 else "Ask") + k]

    def index(self, when):
        w = np.datetime64(when, "ns"); i = int(np.searchsorted(self.t, w))
        if i >= self.n or self.t[i] != w: raise ValueError(f"入る時刻の 1 分足が無い {when}")
        return i

    def first_hit(self, s, a, stop, tp, z=None):
        """a から(z の手前まで)で初めて届く 1 分足と (値段, 理由)。同じ足は損切り。窓は損切り=始値、利確=利確の値段。"""
        z = self.n if z is None else z
        o, bad, good = self.out(s, "Open"), self.out(s, "Low" if s > 0 else "High"), self.out(s, "High" if s > 0 else "Low")
        step = 500
        while a < z:
            b = min(a + step, z)
            w = np.flatnonzero((s * (bad[a:b] - stop) <= EPS) | (s * (good[a:b] - tp) >= -EPS))
            if len(w):
                i = a + int(w[0])
                if s * (o[i] - stop) <= EPS: return i, float(o[i]), "損切り"
                if s * (bad[i] - stop) <= EPS: return i, float(stop), "損切り"
                return i, float(tp), "利確"
            a = b; step *= 4
        return None


_GATED = False          # 本物の入口(run_real())が門を通した後だけ True


def _guard(ids):
    """門を通した入口から呼ばれた時か、作り物(id が SYN で始まる)の時だけ集計できる。"""
    if _GATED: return
    bad = [str(i) for i in ids if not str(i).startswith("SYN")]
    if bad: raise SystemExit(f"数えない: 門を通っていないのに本物の id {bad[:3]}")


def _unpack(r):
    return SIDE[r["向き"]], np.datetime64(r["入る時刻"], "ns"), float(r["入る値段"]), float(r["損切り"]), float(r["利確"])


def exits_xA(trades, m1, D=None):
    _guard(trades["id"])
    D = D or Data(m1); rows = []
    for r in trades.to_dict("records"):
        s, t0, px, stop, tp = _unpack(r); h = D.first_hit(s, D.index(t0), stop, tp)
        rows.append(dict(id=r["id"], i=-1 if h is None else h[0], 出た時刻=np.datetime64("NaT") if h is None else D.t[h[0]], 出た値段=np.nan if h is None else h[1], 理由="まだ" if h is None else h[2]))
    return pd.DataFrame(rows)


def a_mask(a):
    return 0 if a < -0.5 - EPS else 1 if a < -EPS else 2 if a < 1 - EPS else 3 if a < 2 - EPS else 4


def states(trades, m1, D=None):
    _guard(trades["id"])
    D = D or Data(m1); rows = []
    for r in trades.to_dict("records"):
        s, t0, px, stop, tp = _unpack(r); risk = s * (px - stop); i0 = D.index(t0)
        h = D.first_hit(s, i0, stop, tp); H, L, _ = D.five["Bid" if s > 0 else "Ask"]
        if s < 0: H, L = -L, -H
        _, _, C = D.five["Bid"]; xc = D.five["Bid" if s > 0 else "Ask"][2]
        first = int(np.searchsorted(D.end, t0, "right")); peaks_max, since, cnt = -np.inf, 0, 0
        for j in range(first, D.closed):
            if h is not None and D.t[h[0]] < D.end[j]: break
            k = j - 2
            if k >= first and k >= 2 and H[k] > H[k - 2] and H[k] > H[k - 1] and H[k] >= H[k + 1] and H[k] >= H[k + 2]:
                if cnt:
                    if H[k] > peaks_max: since = 0
                    else: since += 1
                cnt += 1; peaks_max = max(peaks_max, H[k])
            if D.start[j] < t0: continue
            price = float(xc[j]); a = s * (price - px) / risk
            b2 = -1
            if j >= 22: b2 = int(s * (C[j] - D.ma[j]) > EPS) + int(s * (D.ma[j] - D.ma[j - 3]) > EPS)
            q = int(np.searchsorted(D.t, D.end[j]))
            rows.append((r["id"], j, D.end[j], a, a_mask(a), since, min(since, 2), b2, float(D.out(s, "Open")[q]) if q < D.n else np.nan, q if q < D.n else -1, price, s, px, stop, tp, t0))
    return pd.DataFrame(rows, columns=["id", "j", "足の終わり", "a", "a_mask", "b1_n", "b1", "b2", "次の始値", "q", "今の値段", "s", "入る値段", "損切り", "利確", "入る時刻"])


def hold_value(st, ex, same=None):
    """-> states の行ごとの持つ値打ち(入れない行は NaN)。1 場面 1 マス 1 回は fit で取る。"""
    _guard(st["id"])
    same = same or SAME
    e = ex.set_index("id").reindex(st.id)
    v = st.s.values * (e["出た値段"].values - st["次の始値"].values) / (st.s * (st["入る値段"] - st["損切り"])).values
    v = np.where(st.q.values < 0, np.nan, v)
    if same == "next": v = np.where(e.i.values == st.q.values, np.nan, v)
    o = st["次の始値"].values
    v = np.where((st.s.values * (o - st["損切り"].values) <= EPS) | (st.s.values * (o - st["利確"].values) >= -EPS), np.nan, v)      # 仮A: 降りる前に終わる
    return pd.Series(v, index=st.index)


def _year(t, y): return (t >= y[0]) & (t < y[1])


def _boot(vals, days, seed=SEED, n=NBOOT):
    """日をまとまりにした引き直し。-> 平均の分布"""
    u, inv = np.unique(days, return_inverse=True); sm = np.bincount(inv, weights=vals); ct = np.bincount(inv).astype(float)
    pick = np.random.RandomState(seed).randint(0, len(u), (n, len(u)))
    return sm[pick].sum(axis=1) / ct[pick].sum(axis=1)


def fit(st, hold, year1=Y1, exits=None, boot=True):
    """year1 = (始め, 終わりの次の日) で入った場面だけ。exits を渡すと先に利確の割合も出す。"""
    _guard(st["id"])
    X = st.assign(v=hold.values)
    X = X[_year(X["入る時刻"].values, year1)]
    why = None if exits is None else exits.set_index("id")["理由"]
    rows = []
    for name, col in (("xP1", "b1"), ("xP2", "b2")):
        Z = X[X[col] >= 0].sort_values(["id", "j"]).drop_duplicates(["id", "a_mask", col])      # そのマスに最初に入った時
        Z = Z[Z.v.notna()]
        g = {k: v for k, v in Z.groupby(["a_mask", col])}
        for a in range(5):
            for b in range(3):
                q = g.get((a, b)); n = 0 if q is None else len(q)
                row = dict(表=name, a=a, b=b, n=n, mean=np.nan, lower=np.nan, upper=np.nan, p_tp=np.nan, fair=np.nan, drop=False)
                if n:
                    row["mean"] = q.v.mean()
                    if boot or n >= 30:
                        d = _boot(q.v.values, q["入る時刻"].values.astype("datetime64[D]")); row["lower"], row["upper"] = np.percentile(d, [2.5, 97.5])
                    if why is not None: row["p_tp"] = float((why.reindex(q.id).values == "利確").mean())
                    row["fair"] = float(((q["今の値段"] - q["損切り"]) / (q["利確"] - q["損切り"])).mean())
                    row["drop"] = bool(n >= 30 and row["upper"] < -EPS)
                rows.append(row)
    return pd.DataFrame(rows)


def _leg(D, r, no, i_in, px_in, i_out, px_out, why, s, stop, tp, risk1):
    pips = np.nan if px_out is None else s * (px_out - px_in) / PIP
    return dict(id=r["id"], 回=no, 入った時刻=D.t[i_in], 入った値段=px_in, 出た時刻=np.datetime64("NaT") if i_out is None else D.t[i_out], 出た値段=np.nan if px_out is None else px_out,
                理由=why, 向き=r["向き"], 損切り=stop, 利確=tp, pips=pips, R=pips * PIP / risk1)


def apply(trades, m1, cells, reentry=None, table="xP1", D=None, st=None, after="hold"):
    """reentry: None / 'once'。after='same' は仮E の別の読み(入り直した後も同じ表で降りる)。"""
    _guard(trades["id"])
    D = D or Data(m1); st = states(trades, m1, D) if st is None else st
    c = cells[(cells["表"] == table) & cells["drop"]]; drop = set(zip(c.a, c.b)); col = "b1" if table == "xP1" else "b2"
    by = {k: v for k, v in st.groupby("id", sort=False)}; rows = []
    for r in trades.to_dict("records"):
        s, t0, px, stop, tp = _unpack(r); risk = s * (px - stop); i0 = D.index(t0)

        def run(i_in, px_in, use):
            """-> (出た足, 値段, 理由, 合図の 5 分足)"""
            h = D.first_hit(s, i_in, stop, tp)
            if use is not None:
                for a, b, q, j in zip(use.a_mask.values, use[col].values, use.q.values, use.j.values):
                    if q >= 0 and (a, b) in drop:
                        o = float(D.out(s, "Open")[q])
                        if s * (o - stop) <= EPS: return int(q), o, "損切り", None
                        if s * (o - tp) >= -EPS: return int(q), tp, "利確", None
                        return int(q), o, "降りる", int(j)
            return (None, None, "まだ", None) if h is None else (*h, None)

        i_out, out, why, j = run(i0, px, by.get(r["id"]) if drop else None)
        rows.append(_leg(D, r, 1, i0, px, i_out, out, why, s, stop, tp, risk))
        if reentry is None or why != "降りる": continue
        H, L, C = D.five["Bid"]
        ext = D.p["BidHigh"][i0:i_out].max() if s > 0 else D.p["BidLow"][i0:i_out].min()
        for g in range(j + 1, D.closed):
            n = int(np.searchsorted(D.t, D.end[g]))
            if D.first_hit(s, i_out, stop, tp, n) is not None: break
            if s * (C[g] - ext) <= EPS: continue
            if n >= D.n: break
            oo = float(D.out(s, "Open")[n])
            if s * (oo - stop) <= EPS or s * (oo - tp) >= -EPS: break                      # 仮I
            E = float(D.inn(s)[n])
            if s * (E - stop) > EPS and s * (tp - E) > EPS and s * (tp - E) >= 2 * s * (E - stop) - EPS:
                use = None
                if after == "same":
                    sub = states(pd.DataFrame([dict(r, 入る時刻=D.t[n], 入る値段=E)]), None, D); use = sub
                o2, p2, w2, _ = run(n, E, use)
                rows.append(_leg(D, r, 2, n, E, o2, p2, w2, s, stop, tp, risk))
            break
    return pd.DataFrame(rows)


def ride(trades, m1, D=None):
    """xR。xC で降り、終値が平均線の入る向きの側へ戻ったら入り直す。"""
    _guard(trades["id"])
    D = D or Data(m1); rows = []; C = D.five["Bid"][2]
    for r in trades.to_dict("records"):
        s, t0, px, stop, tp = _unpack(r); risk = s * (px - stop); i, E, no = D.index(t0), px, 1
        gap = s * (C - D.ma)
        while True:
            h = D.first_hit(s, i, stop, tp)
            first = int(np.searchsorted(D.end, D.t[i], "right")); armed = True
            if first >= 20: armed = gap[first - 1] >= -1e-6
            sig = None
            for j in range(max(first, 19), D.closed):
                q = int(np.searchsorted(D.t, D.end[j]))
                if q >= D.n or (h is not None and h[0] < q): break
                if gap[j] >= -1e-6: armed = True
                elif armed: sig = (j, q); break
            if sig is None:
                rows.append(_leg(D, r, no, i, E, *((None, None, "まだ") if h is None else h), s, stop, tp, risk)); break
            j, q = sig; o = float(D.out(s, "Open")[q]); o_px = tp if s * (o - tp) >= -EPS else o
            rows.append(_leg(D, r, no, i, E, q, o_px, "xC", s, stop, tp, risk))
            was_off, found = True, None
            for g in range(j + 1, D.closed):
                n = int(np.searchsorted(D.t, D.end[g]))
                if n >= D.n or D.first_hit(s, q, stop, tp, n) is not None: break
                if was_off and gap[g] > 1e-6:
                    oo = float(D.out(s, "Open")[n])
                    if s * (oo - stop) <= EPS or s * (oo - tp) >= -EPS: break              # 仮I
                    was_off = False
                    En = float(D.inn(s)[n])
                    if s * (En - stop) > EPS and s * (tp - En) > EPS and s * (tp - En) >= 2 * s * (En - stop) - EPS: found = (n, En); break
                elif gap[g] < -1e-6: was_off = True                                        # 仮H
            if found is None: break
            (i, E), no = found, no + 1
    return pd.DataFrame(rows)


def leave_one_month_out(trades, m1, reentry=None, table="xP1", D=None, year1=Y1, st=None, ex=None):
    _guard(trades["id"])
    D = D or Data(m1); st = states(trades, m1, D) if st is None else st; ex = exits_xA(trades, m1, D) if ex is None else ex
    t = pd.to_datetime(trades["入る時刻"]).values.astype("datetime64[ns]"); T = trades[_year(t, year1)]
    month = pd.to_datetime(T["入る時刻"]).dt.strftime("%Y-%m"); hv = hold_value(st, ex); out = []
    stm = pd.to_datetime(st["入る時刻"]).dt.strftime("%Y-%m")
    for m in sorted(month.unique()):
        cells = fit(st[stm != m], hv[stm != m], year1, boot=False)
        ids = T[month == m]
        out.append(apply(ids, m1, cells, reentry, table, D, st[st.id.isin(ids.id)]))
    return pd.concat(out, ignore_index=True)


def compare(a, b):
    """a(主)と b の回の表。同じ場面どうし。-> dict。どちらかに「まだ」がある場面は除く。"""
    _guard([*a["id"], *b["id"]])
    def scene(x):
        bad = set(x.id[x["理由"] == "まだ"])
        g = x[~x.id.isin(bad)].groupby("id").agg(R=("R", "sum"), pips=("pips", "sum"), t=("入った時刻", "min"))
        return g
    A, B = scene(a), scene(b); ids = A.index.intersection(B.index); A, B = A.loc[ids], B.loc[ids]
    d = (B.R - A.R).values
    if not len(d): return dict(n=0)
    times = pd.to_datetime(A.t).values.astype("datetime64[D]")          # 確率と幅は追記 27(日と 4 週のまとまり)
    q = B2.two(d, np.ones(len(d), bool), None, times) if len(d) >= B2.MIN_N and B2.weeks(times) >= B2.MIN_WEEKS else dict(p=None, 幅下=None, 幅上=None)
    def one(g):
        w, l = g.pips[g.pips > EPS], g.pips[g.pips < -EPS]
        return dict(pips=float(g.pips.sum()), R=float(g.R.sum()), 勝率=float(len(w) / len(g)), 損益分岐の勝率=BN.breakeven(g)["損益分岐の勝率"], 平均の勝ち=float(w.mean()) if len(w) else np.nan, 平均の損=float(l.mean()) if len(l) else np.nan)
    return dict(n=int(len(d)), R差の平均=float(d.mean()), 下=q["幅下"], 上=q["幅上"], p=q["p"], pips差=float((B.pips - A.pips).sum()), 主=one(A), 比べる形=one(B))


def run_real():
    """本物の表の入口。royal_count の後だけ。"""
    sys.path.insert(0, str(ROOT / "scripts"))
    import study_gate
    study_gate.require(FOLDER.parent / "oudo1")
    import conditions_gate
    banner = conditions_gate.require(FOLDER)
    res = FOLDER / "tables/ROYAL1_TRADES.csv.gz"
    if not res.exists(): raise SystemExit("数えない: 結果の表(ROYAL1_TRADES)が無い")
    BN.check_counted(FOLDER / "tables")
    import looked_gate
    import table_gate
    sq = importlib.util.spec_from_file_location("pm2_rc", FOLDER / "code/royal_count.py"); RC = importlib.util.module_from_spec(sq); sq.loader.exec_module(RC)
    table_gate.require(FOLDER, RC.TABLE, RC.must())
    looked_gate.require(FOLDER, list(pd.read_csv(res, dtype=str, keep_default_na=False).id))
    sp = importlib.util.spec_from_file_location("pm2_eng", FOLDER / "code/royal_engine_by_designer.py"); G = importlib.util.module_from_spec(sp); sp.loader.exec_module(G)
    m1 = G.load()[0]; m1 = m1[m1.t < "2024-02-01"].reset_index(drop=True)
    T = pd.read_csv(res, dtype=str, keep_default_na=False); T = T[T["組"] == "主"].reset_index(drop=True)
    global _GATED
    _GATED = True
    try:
        D = Data(m1); st, ex = states(T, m1, D), exits_xA(T, m1, D); hv = hold_value(st, ex); cells = fit(st, hv, Y1, ex)
        base = apply(T, m1, cells.assign(drop=False), None, "xP1", D, st)
        t = pd.to_datetime(T["入る時刻"]).values; y1, y2 = set(T.id[_year(t, Y1)]), set(T.id[_year(t, Y2)])
        forms = {"xR": ride(T, m1, D)}
        for tab in ("xP1", "xP2"):
            for re in (None, "once"):
                forms[f"{tab}_{re}"] = apply(T, m1, cells, re, tab, D, st)
                forms[f"{tab}_{re}_月抜き"] = leave_one_month_out(T, m1, re, tab, D, Y1, st, ex)
        out = {k: {("後の1年" if ids is y2 else "作った期間"): compare(base[base.id.isin(ids)], v[v.id.isin(ids)]) for ids in (y1, y2) if not (k.endswith("月抜き") and ids is y2)} for k, v in forms.items()}
        print(banner); print(cells.to_string()); print(out)
        return cells, forms, out
    finally:
        _GATED = False


# ---------------- 作り物の足と試験(本物の値動きは使わない) ----------------
def _bars(mid_o, mid_c, t, R, spread=True):
    n = len(mid_c); wick = lambda: np.abs(R.normal(0, 0.007, n))
    h = np.maximum(mid_o, mid_c) + wick(); l = np.minimum(mid_o, mid_c) - wick()
    sp = R.uniform(0.002, 0.015, n) if spread else np.full(n, 0.004)
    d = {"t": t}
    for k, v in (("Open", mid_o), ("High", h), ("Low", l), ("Close", mid_c)):
        d["Bid" + k] = np.round(v, 3); d["Ask" + k] = np.round(np.round(v, 3) + np.round(sp, 3), 3)
    return pd.DataFrame(d)


def _trade(D, i, side, risk, mult, name):
    s = SIDE[side]; px = float(D["AskOpen" if s > 0 else "BidOpen"][i])
    return dict(id=name, 向き=side, 入る時刻=D["t"][i], 入る値段=px, 損切り=round(px - s * risk, 3), 利確=round(px + s * risk * mult, 3))


def fake(seed, n_trades=500, end="2024-02-01T00:00", margin=20000):
    """2 年の連続した 1 分足(週末の穴・欠けた分・差あり)と場面。"""
    R = np.random.RandomState(seed)
    t = np.arange(np.datetime64("2022-02-11T00:00"), np.datetime64(end), np.timedelta64(1, "m"))
    hours = (t.astype("datetime64[m]").astype(np.int64) // 60 + 72) % 168          # 月曜 0 時からの時間
    keep = ~((hours >= 118) & (hours < 166)) & (R.random_sample(len(t)) > 0.02)
    t = t[keep].astype("datetime64[ns]"); n = len(t)
    c = 130 + np.cumsum(R.normal(0, 0.012, n)); o = np.r_[130, c[:-1]] + np.where(R.random_sample(n) < 0.002, R.normal(0, 0.08, n), 0)
    m1 = _bars(o, c, t, R); D = {k: m1[k].values for k in m1}
    rows = []
    for k, i in enumerate(np.sort(R.choice(n - margin, n_trades, replace=False))):
        if k % 3 == 0: i = int(np.searchsorted(t, t[i].astype("datetime64[h]")))
        side = "買い" if R.random_sample() < 0.5 else "売り"
        risk = 0.01 if k % 25 == 0 else round(float(R.uniform(0.05, 0.3)), 3)
        rows.append(_trade(D, int(i), side, risk, float(R.choice([2, 2.5, 3, 5])), f"SYN{k:04d}"))
    return m1, pd.DataFrame(rows)


def world(seed, n=300, seg=600, trap=False):
    """場面ごとに 1 日の区切り(前の 1 年)。trap=True は +1.2 まで伸びた後に損切りへ戻る道。"""
    R = np.random.RandomState(seed); ts, os_, cs, side, risk = [], [], [], [], []
    price = 130.0
    for i in range(n):
        day = np.datetime64("2022-02-11T00:00") + np.timedelta64(int(i * 354 / n), "D")
        sd = "買い" if R.random_sample() < 0.5 else "売り"; rk = round(float(R.uniform(0.08, 0.2)), 3); s = SIDE[sd]
        step = R.normal(0, 0.012, seg)
        if trap:
            up = int(R.randint(40, 80))
            step[:up] = s * 1.5 * rk / up + R.normal(0, 0.006, up)
            step[up:up + 150] = -s * 2.8 * rk / 150 + R.normal(0, 0.006, 150)
        c = price + np.cumsum(step); o = np.r_[price, c[:-1]]; price = float(c[-1])
        ts.append((day + np.arange(seg) * np.timedelta64(1, "m")).astype("datetime64[ns]")); os_.append(o); cs.append(c); side.append(sd); risk.append(rk)
    m1 = _bars(np.concatenate(os_), np.concatenate(cs), np.concatenate(ts), R); D = {k: m1[k].values for k in m1}
    return m1, pd.DataFrame([_trade(D, i * seg, side[i], risk[i], 2.0, f"SYN{i:04d}") for i in range(n)])


def _edge():
    """手で答えを出す小さい場面。同じ分の両当たり・ちょうど 1 pip・窓。"""
    t = (np.datetime64("2022-03-01T00:00") + np.arange(6) * np.timedelta64(1, "m")).astype("datetime64[ns]")
    base = dict(BidOpen=130.000, BidHigh=130.005, BidLow=129.995, BidClose=130.000, AskOpen=130.004, AskHigh=130.009, AskLow=129.999, AskClose=130.004)
    def mk(ch):
        m = pd.DataFrame([dict(base, t=x) for x in t])
        for i, d in ch.items():
            for k, v in d.items(): m.loc[i, k] = v
        return m
    buy = pd.DataFrame([dict(id="SYN_E", 向き="買い", 入る時刻=t[0], 入る値段=130.004, 損切り=129.994, 利確=130.024)])
    sell = pd.DataFrame([dict(id="SYN_E", 向き="売り", 入る時刻=t[0], 入る値段=130.000, 損切り=130.010, 利確=129.980)])
    for name, tr, ch, want in (("両当たりは損切り", buy, {2: dict(BidHigh=130.030, BidLow=129.990)}, (2, 129.994, "損切り")),
                               ("1 pip ちょうどで損切り", buy, {3: dict(BidLow=129.994)}, (3, 129.994, "損切り")),
                               ("売り 損切りは Ask の高値ちょうど", sell, {3: dict(AskHigh=130.010)}, (3, 130.010, "損切り")),
                               ("売り 利確は Ask の安値ちょうど", sell, {4: dict(AskLow=129.980)}, (4, 129.980, "利確")),
                               ("窓の損切りは始値", buy, {3: dict(BidOpen=129.900, BidLow=129.890)}, (3, 129.900, "損切り")),
                               ("窓の利確は利確の値段", buy, {3: dict(BidOpen=130.100, BidHigh=130.100)}, (3, 130.024, "利確"))):
        e = exits_xA(tr, mk(ch)).iloc[0]; got = (int(e.i), round(e["出た値段"], 3), e["理由"])
        assert got == want, (name, got, want)
    return 6


def _future(seed=5):
    """T より後の足を変えても、T までの状態と回が変わらないか。"""
    m1, T = fake(seed, 40, "2022-04-15T00:00", 5000); D = Data(m1); R = np.random.RandomState(1); st = states(T, m1, D); n = 0
    cells = pd.DataFrame([dict(表="xP1", a=a, b=b, drop=bool(a in (0, 3))) for a in range(5) for b in range(3)])
    forms = lambda m: [apply(T, m, cells, "once"), ride(T, m)]
    full = forms(m1)
    for i in R.choice(len(st), 12, replace=False):
        cut = st["足の終わり"].values[i]; m = m1.copy(); sel = m.t.values >= cut
        for k in m.columns[1:]: m.loc[sel, k] = np.round(m.loc[sel, k] + R.normal(0, 0.3, sel.sum()), 3)
        a = st[st["足の終わり"] <= cut][["id", "j", "a", "b1_n", "b2"]].reset_index(drop=True)
        z = states(T, m); b = z[z["足の終わり"] <= cut][["id", "j", "a", "b1_n", "b2"]].reset_index(drop=True)
        pd.testing.assert_frame_equal(a, b)
        for x, y in zip(full, forms(m)):
            cols = ["id", "回", "入った時刻", "入った値段"]
            pd.testing.assert_frame_equal(x[x["入った時刻"] < cut][cols].reset_index(drop=True), y[y["入った時刻"] < cut][cols].reset_index(drop=True))
            cols += ["出た時刻", "出た値段", "理由"]
            pd.testing.assert_frame_equal(x[x["出た時刻"] < cut][cols].reset_index(drop=True), y[y["出た時刻"] < cut][cols].reset_index(drop=True))
        n += 1
    return n


def _cells_of(m1, T):
    D = Data(m1); st = states(T, m1, D); ex = exits_xA(T, m1, D)
    return fit(st, hold_value(st, ex), Y1, boot=False)


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "test"
    if what == "test":
        r = pd.DataFrame({"id": ["R0001"]})
        for f in (lambda: exits_xA(r, None), lambda: states(r, None), lambda: hold_value(r, r), lambda: fit(r, r), lambda: apply(r, None, r), lambda: ride(r, None),
                  lambda: leave_one_month_out(r, None), lambda: compare(r, r)):
            try: f()
            except SystemExit as e: assert "門を通っていない" in str(e), e
            else: raise AssertionError("本物の id が通った")
        print("門なしの本物の id: 8 つとも止まった")
        print("手の場面", _edge()); print("先の足を変えた回数", _future())
        c = _cells_of(*world(1, trap=True)); d = c[c["drop"]]; print("仕掛けた足: 降りるマス", len(d)); print(d.to_string(index=False)); assert len(d)
    elif what == "walk":                       # walk 始め 終わり
        a, b = int(sys.argv[2]), int(sys.argv[3]); got = []
        if len(sys.argv) > 4: SAME = sys.argv[4]          # 仮A のもう一方の読み state(相手のファイルを開いた後に足した指定)
        for k in range(a, b):
            c = _cells_of(*world(1000 + k)); got.append((int(c[(c["表"] == "xP1")]["drop"].sum()), int(c[(c["表"] == "xP2")]["drop"].sum())))
        g = np.array(got); print("乱歩", a, b, "xP1 で見つかった", int((g[:, 0] > 0).sum()), "xP2", int((g[:, 1] > 0).sum()), "どちらか", int((g.sum(axis=1) > 0).sum()), "マス数の平均", g.mean(axis=0), flush=True)
