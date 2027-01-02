"""実験。観測専用 / 売買未使用。形の土台(IDEA_PLAN)。

=== 穴と市場の休み(IDEA_PLAN 直し 1 の 1。決めはここだけ。列・形・賭け方の全部がこれを読む)===
 B.HOLES  = データの穴。2023-06-30 20:58 〜 2023-07-09 21:16(UTC)の 1 つだけ。計算の窓がかかる値は「分からない」。
 B.CLOSED = 市場の休み 3 つ(2022-12-30 21:59〜2023-01-02 05:59、2023-12-25 00:40〜12-26 05:01、2023-12-29 21:58〜2024-01-02 05:01)。
            足が無いだけで「分からない」にしない。週末も同じ(どちらの一覧にも入れない)。
 組 (a, b) の a = 切れ目の前の最後の 1 分足の始まり、b = 後の最初の 1 分足の始まり。足が無いのは a+1分 から b まで。
 B.穴にかかる(t0, t1) -> True/False: 時刻の範囲 t0〜t1 が、足の無い所に少しでも入るか。t0・t1 は文字列・Timestamp・datetime64(UTC)。
   t0 = 使う一番古い足の始まり、t1 = 使う一番新しい足の閉じた時刻(入る時刻)。端が触れるだけ(t1 = a+1分、t0 = b)はかからない。
 B.休みにかかる(t0, t1): 同じ形で市場の休み(印を付けたい時だけ。値は消さない)。
 作り物の足(2001 年)は HOLES が当たらないので、足.穴 に作り物の穴(60 時間より長い切れ目)を持つ。

=== 持っている間の穴(直し 1 の 2)===
 主と同じに、次にある足で続ける。r['R']・r['pips'] は穴をまたいでも出る。印は r['穴']。
 除いた数を横に並べる時は r['R_穴抜き']・r['pips_穴抜き'](またぐ回は None)。市場の休みをまたぐ印は r['休み']。

=== 途中で動かす(直し 1 の 4)===
 損切り・利確を動かすと決めたら、次の 1 分から効く。1 分の中(触れたら・損切りに触れた時)で動かしても、その分は前の値段。
 足が閉じた時・時刻で動かした物は、次に始まる分から。

=== 鏡の試し(直し 1 の 3)===
 B.mirror(足, 場面, 軸="入る値段"|"整数", 刻み=1.0, 図を保つ=False) -> (足, 場面, A)。値段 p -> 2A−p、高値と安値・Bid と Ask・買いと売りを入れ替える。
   軸="入る値段": A = 入る値段。軸="整数": A = 入る値段に一番近い 刻み 円の整数倍(1 円・50 銭の位置を使う物はこちら。5 円刻みは 刻み=5)。
   場面.値(名前 -> 値段。線の値段など、形が外から受け取る値段はここに入れる)も一緒に逆にする。
   図を保つ: 形が見る足(c.足)は普通 Bid。False = 逆にした後の Bid(= 元の Ask)。True = 元の Bid を逆にした物(逆の世界の Ask)。
 B.鏡試し(作る, n=200) -> (違いの数, 例)。作る(足, 場面) -> 形。比べる物 = R・降りた分(足・割合・値段)・理由。
 B.鏡の列(列, n=200, 値段の鍵=(), 入れ替え=()) -> (違いの数, 例)。列(足, 場面) -> 値か dict。値段の鍵は 2A−値 に戻して比べ、入れ替え=(("高値","安値"),) は鍵を入れ替える。
 どちらも 差あり=False(既定)なら作り物の Ask を Bid と同じにする(向きの決まりだけを比べる。主の道具は売りも Bid の足で判断するので、
   売り買いの差があると、形が正しくても境の所で違いが出る)。差あり=True は差を残し、図を保つ=True で逆にする。
 値段の表(DataFrame)だけ逆にする時は B.mirror_df(df, A)。

=== 使い方(B = このファイルを import)===
 足 = B.作り物の足(種) か B.本物の足()(王道を数えた印 tables/ROYAL1_RESULT.json と ROYAL1_TRADES.csv.gz が無い間は止まる)
 場面 = B.場面(s=+1買/-1売, 入る時刻, 入る値段, 損切り, 利確, 途中入り=False)。主の 1,693 行は B.主の場面()。
 r = B.走らせる(足, 場面, 形) -> r['部分'](時刻・値段・理由・割合) r['R'](幅=1) r['pips'] r['終わった'] r['穴'] r['できない'] r['倍率']
 形 = B.形(始め=fn, 判断={1:fn,5:fn,60:fn,240:fn}, 時刻=[(T,fn)], 損切りに触れた時=fn)。全部省けば「持つ」。fn(c) を呼ぶ。
 判断は足が閉じた時。降りるは次の 1 分の始値。同じ分に損切りと利確なら損切り。窓は始値。買いは Bid、売りは Ask で出る。
 c.足(1|5|60|240) は閉じた足だけ: .t(閉じた時刻) .o .h .l .c .atr .ma20 .押し .戻り .ma(n) .rsi(n) .列(名,fn(o,h,l,c))。1 分足は .ao .ah .al .ac も。
 c.s .入る値段 .入る時刻 .今 .幅 .損切り .利確 .残り .状態(dict) .端() .逆端() .伸び() .今の値段() .差()
 c.損切りを(px, 良くなる方だけ=False) / c.利確を(px | None | [(px,割合),(px,None)]) / c.降りる(割合=None全部, 理由='形')
 c.触れたら(px, fn): 得の側で px に触れたら 1 回だけ fn。中の降りるは px で、損切りの変更は次の分から。c.幅 = x で R の 1 を変える。
 「損切りに触れた時」が False を返すと、その分は切らない。B.xA() xB() xC() xD(線) は出来合い。含み: B.含み(足,場面,r,T)。
 確かめ: python3 -B step_ix_base.py test(作り物だけ。穴・次の分から・鏡の試しも回る)。"""
import importlib.util
import sys
from pathlib import Path

sys.dont_write_bytecode = True
import numpy as np
import pandas as pd

FOLDER = Path(__file__).resolve().parents[1]
ROOT = FOLDER.parents[1]
TAB = FOLDER / "tables"
PIP, EPS = .01, 1e-6                                   # royal_engine_by_designer と同じ
HOLE = np.timedelta64(60, "h")                         # 作り物の足の穴の見分けだけに使う(本物の穴は HOLES)
HOLES = ((pd.Timestamp("2023-06-30 20:58"), pd.Timestamp("2023-07-09 21:16")),)
CLOSED = ((pd.Timestamp("2022-12-30 21:59"), pd.Timestamp("2023-01-02 05:59")),
          (pd.Timestamp("2023-12-25 00:40"), pd.Timestamp("2023-12-26 05:01")),
          (pd.Timestamp("2023-12-29 21:58"), pd.Timestamp("2024-01-02 05:01")))
END = pd.Timestamp("2024-02-01")
MARKS = (TAB / "ROYAL1_RESULT.json", TAB / "ROYAL1_TRADES.csv.gz")


def 穴にかかる(t0, t1, holes=HOLES):
    """t0〜t1(UTC)が、holes の足の無い所(a+1分〜b)に少しでも入るか。説明はファイルの先頭。"""
    t0, t1 = pd.Timestamp(t0), pd.Timestamp(t1); m = pd.Timedelta("1min")
    return any(bool(t0 < b and t1 > a + m) for a, b in holes)


def 休みにかかる(t0, t1):
    return 穴にかかる(t0, t1, CLOSED)


def 印がある():
    return all(p.exists() for p in MARKS)


def _stop_if_real(t):
    """2021 年より後の日付は本物とみなす(作り物は 2001 年の日付にする)。"""
    if len(t) and t.max() >= pd.Timestamp("2021-01-01") and not 印がある():
        raise SystemExit("止まる: 王道を数えた印(ROYAL1_RESULT.json・ROYAL1_TRADES.csv.gz)が無いので、本物の足では動かさない")


def _swing_last(x, s):
    """royal の _swing と同じ。j 本目では、右の 2 本が j より前に終わった一番新しい目印。"""
    n = len(x); ok = np.zeros(n, bool); i = np.arange(2, max(n - 2, 2))
    ok[i] = (x[i] < x[i - 1]) & (x[i] < x[i - 2]) & (x[i] <= x[i + 1]) & (x[i] <= x[i + 2])
    last = np.maximum.accumulate(np.where(ok, np.arange(n), -1)); j = np.r_[[-1] * 3, last[:-3]][:n].astype(int)
    return np.where(j >= 0, s * x[np.maximum(j, 0)], np.nan)


class _Frame:
    """1 つの足の長さの全部の列。形の側には View(閉じた所まで)しか渡さない。"""

    def __init__(self, cols):
        self.a = cols
        for v in self.a.values(): v.setflags(write=False)
        self.end = self.a["t"]

    def col(self, name):
        if name not in self.a:
            if name == "押し": v = _swing_last(self.a["l"], 1)
            elif name == "戻り": v = _swing_last(-self.a["h"], -1)
            elif name == "atr":
                h, l, c = (self.a[k] for k in "hlc"); pc = np.r_[c[0], c[:-1]]
                tr = np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc))); v = pd.Series(tr).ewm(alpha=1 / 14, adjust=False).mean().values
            elif name == "ma20": v = pd.Series(self.a["c"]).rolling(20).mean().values
            elif name.startswith("ma:"): v = pd.Series(self.a["c"]).rolling(int(name[3:])).mean().values
            elif name.startswith("rsi:"):
                n = int(name[4:]); d = pd.Series(self.a["c"]).diff()
                up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean(); dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
                v = (100 * up / (up + dn)).values
            else: raise AttributeError(name)
            v = np.array(v, dtype=float); v.setflags(write=False); self.a[name] = v
        return self.a[name]

    def custom(self, name, fn):
        key = "user:" + name
        if key not in self.a:
            o, h, l, c = (self.a[k] for k in "ohlc"); v = np.array(fn(o, h, l, c), dtype=float)
            if len(v) != len(c): raise ValueError(f"列 {name}: 長さが足の本数と違う")
            for n in sorted({max(1, len(c) * i // 7) for i in range(1, 7)}):       # 先を見ていないか(途中で切っても同じ値か)
                w = np.asarray(fn(o[:n], h[:n], l[:n], c[:n]), float)
                if not np.isclose(w[n - 1], v[n - 1], equal_nan=True): raise ValueError(f"列 {name}: 先の足を見ている")
            v.setflags(write=False); self.a[key] = v
        return self.a[key]


class View:
    """閉じた n 本だけ。"""

    def __init__(self, frame, n):
        self._f, self.n = frame, n

    def __getattr__(self, name):
        if name.startswith("_"): raise AttributeError(name)
        return self._f.col(name)[:self.n]

    def ma(self, n): return self._f.col(f"ma:{n}")[:self.n]

    def rsi(self, n=14): return self._f.col(f"rsi:{n}")[:self.n]

    def 列(self, name, fn): return self._f.custom(name, fn)[:self.n]


class 足:
    """1 分足(列 t = 足の始まり UTC、Bid/Ask の Open High Low Close)から 1 分・5 分・1 時間・4 時間足を作る。"""

    def __init__(self, df, 図="Bid"):
        """図 = 形が見る足(c.足)の値段の側。ふつう Bid。"Ask" は鏡の試し(図を保つ)だけ。"""
        self.図 = 図
        df = df.sort_values("t").drop_duplicates("t")
        _stop_if_real(df.t)
        df = df[df.t < END]
        self.df = df.reset_index(drop=True)
        self.t = self.df.t.values.astype("datetime64[ns]"); self.n = len(self.t)
        self.p = {k: self.df[k].values.astype(float).copy() for s in ("Bid", "Ask") for k in (s + "Open", s + "High", s + "Low", s + "Close")}
        if self.n and self.t[-1] >= np.datetime64("2021-01-01"):
            self.穴 = HOLES
        else:                                                          # 作り物: 長い切れ目を穴にする
            w = np.flatnonzero(np.diff(self.t) > HOLE)
            self.穴 = tuple((pd.Timestamp(self.t[i]), pd.Timestamp(self.t[i + 1])) for i in w)
        m1 = np.timedelta64(1, "m")
        self.holes = np.array([int(np.searchsorted(self.t, np.datetime64(b, "ns"))) for a, b in self.穴    # 穴の後の最初の足(データの中にある物)
                               if self.n and np.datetime64(a, "ns") >= self.t[0] - m1 and np.datetime64(b, "ns") <= self.t[-1]], dtype=int)
        self._F = {}

    def frame(self, tf):
        if tf not in self._F:
            p = self.p; g1, g2 = self.図, "Ask" if self.図 == "Bid" else "Bid"
            if tf == 1:
                c = {"t": self.t + np.timedelta64(1, "m"), "start": self.t.copy(), "o": p[g1 + "Open"].copy(), "h": p[g1 + "High"].copy(), "l": p[g1 + "Low"].copy(), "c": p[g1 + "Close"].copy(),
                     "ao": p[g2 + "Open"].copy(), "ah": p[g2 + "High"].copy(), "al": p[g2 + "Low"].copy(), "ac": p[g2 + "Close"].copy()}
            else:
                m = self.df
                if tf in (5, 60):
                    key = m.t.dt.floor(f"{tf}min"); dur = pd.Timedelta(minutes=tf)
                elif tf == 240:
                    # read.py(v6c)と同じ区切り: ニューヨーク時刻の 17・21・1・5・9・13 時(夏時間あり)。金曜 17 時より後は捨てる
                    ny = m.t.dt.tz_localize("UTC").dt.tz_convert("America/New_York").dt.tz_localize(None)
                    key = (ny + pd.Timedelta("7h")).dt.floor("4h"); dur = pd.Timedelta("4h")
                else: raise ValueError(f"足の長さは 1・5・60・240 だけ: {tf}")
                g = m.groupby(key.values, sort=True).agg(o=(g1 + "Open", "first"), h=(g1 + "High", "max"), l=(g1 + "Low", "min"), c=(g1 + "Close", "last"))
                start = pd.DatetimeIndex(g.index); end = start + dur
                if tf == 240:
                    local = start - pd.Timedelta("7h"); keep = ~np.asarray((local.dayofweek == 4) & (local.hour >= 17)); g = g[keep]

                    def utc(x):
                        return (x - pd.Timedelta("7h")).tz_localize("America/New_York", ambiguous=True, nonexistent="shift_forward").tz_convert("UTC").tz_localize(None)
                    start, end = utc(start[keep]), utc(end[keep])
                c = {"t": end.values.astype("datetime64[ns]").copy(), "start": start.values.astype("datetime64[ns]").copy()} | {k: g[k].values.astype(float).copy() for k in "ohlc"}
            self._F[tf] = _Frame(c)
        return self._F[tf]

    def view(self, tf, when):
        """when の時点で閉じている足だけ。"""
        f = self.frame(tf)
        return View(f, int(np.searchsorted(f.end, np.datetime64(when, "ns"), "right")))

    def index(self, when):
        w = np.datetime64(when, "ns"); i = int(np.searchsorted(self.t, w))
        if i >= self.n or self.t[i] != w: raise ValueError(f"入る時刻の 1 分足が無い: {when}")
        return i

    def side(self, s):
        """-> (出る側の始値, 逆に行く側, 得の側)。買いは Bid、売りは Ask。"""
        p = self.p
        return (p["BidOpen"], p["BidLow"], p["BidHigh"]) if s > 0 else (p["AskOpen"], p["AskHigh"], p["AskLow"])


def 本物の足():
    if not 印がある(): _stop_if_real(pd.Series([END]))
    L = []
    for y in (2022, 2023, 2024):                       # この 3 つだけ開く
        m = pd.read_csv(ROOT / f"data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz")
        m["t"] = pd.to_datetime(m.DateTime, format="%m/%d/%Y %H:%M:%S.%f")
        L.append(m[m.t < END].drop(columns="DateTime"))        # 2024-02-01 以後は読んだらすぐ捨てる
    return 足(pd.concat(L))


def 作り物の足(seed=0, n=60000, 穴=True):
    """2001 年の日付のでたらめな足。週末の切れ目、9 日の穴、窓(飛び)、長い足を混ぜる。値段は 0.001 刻み。"""
    R = np.random.RandomState(seed)
    t = pd.date_range("2001-01-07 22:00", periods=int(n * 1.6) + 20000, freq="1min")
    local = t + pd.Timedelta("2h"); t = t[local.dayofweek < 5]             # 週末は無し
    if 穴 and len(t) > n // 2 + 13000: t = t[:n // 2].append(t[n // 2 + 13000:])
    t = t[:n]; n = len(t)
    step = R.normal(0, .008, n); gap = np.r_[False, np.diff(t.values) > np.timedelta64(1, "m")]
    jump = (R.rand(n) < .002) | gap; opn_jump = np.where(jump, R.normal(0, .08, n), 0.)
    close = 110 + np.cumsum(step + opn_jump); o = np.r_[110, close[:-1]] + opn_jump
    wide = np.where(R.rand(n) < .004, R.uniform(.1, .5, n), 0.)
    h = np.maximum(o, close) + np.abs(R.normal(0, .005, n)) + wide; l = np.minimum(o, close) - np.abs(R.normal(0, .005, n)) - wide
    sp = np.where(R.rand(n) < .003, R.uniform(.05, .15, n), R.uniform(.003, .02, n))
    d = {"t": t}
    for k, v in (("Open", o), ("High", h), ("Low", l), ("Close", close)):
        d["Bid" + k] = np.round(v, 3); d["Ask" + k] = np.round(v + sp, 3)
    return 足(pd.DataFrame(d))


class 場面:
    def __init__(self, s, 入る時刻, 入る値段, 損切り, 利確, 途中入り=False, id="", 形="", 組="", 値=None):
        """途中入り = 予約の値段で 1 分の途中に入った(その分は損切りだけを見る。値段は損切りの値段)。"""
        self.s, self.入る時刻 = int(s), np.datetime64(入る時刻, "ns")
        self.入る値段, self.損切り, self.利確 = float(入る値段), float(損切り), (None if 利確 is None else float(利確))
        self.途中入り, self.id, self.形, self.組 = 途中入り, id, 形, 組
        self.値 = dict(値 or {})                                  # 形が外から受け取る値段(線の値段など)。鏡で一緒に逆になる


def 主の場面(組=("主",)):
    """step_dw7_main の場面(入る時刻・入る値段・損切り・利確・向きはこの表だけから)。主 = 1,693 行。結果は入っていない。"""
    x = pd.read_csv(TAB / "step_dw7_main.csv.gz", comment="#", dtype=str, keep_default_na=False)
    return [場面({"買い": 1, "売り": -1}[r["向き"]], r["入る時刻_utc"], r["入る値段"], r["損切り"], r["利確"], id=r["id"], 形=r["形"], 組=r["組_合わせ"])
            for r in x[x["組_合わせ"].isin(組)].to_dict("records")]


class 形:
    def __init__(self, 始め=None, 判断=None, 時刻=None, 損切りに触れた時=None):
        """始め(c): 入る時に 1 回(損切り・利確をすぐ変えられる)。判断 {足の長さ(分): fn}。時刻 [(T, fn)]: T 以後の最初の 1 分の始値で。"""
        self.始め, self.判断, self.時刻, self.触れた = 始め, dict(判断 or {}), list(時刻 or []), 損切りに触れた時


def _targets(x, s):
    if x is None: return []
    if isinstance(x, (int, float, np.floating, np.integer)): return [[float(x), None]]
    return sorted([[float(p), None if f is None else float(f)] for p, f in x], key=lambda v: s * v[0])


class _C:
    def __init__(self, B, sc, k0):
        self.B, self.s, self.場面, self.入る値段, self.入る時刻, self.k0 = B, sc.s, sc, sc.入る値段, sc.入る時刻, k0
        self.損切り, self._tp = sc.損切り, _targets(sc.利確, sc.s)
        self.残り, self.状態, self.部分, self.幅 = 1.0, {}, [], None
        self.今, self.k = sc.入る時刻, k0
        self._trig, self._orders, self._intrabar, self._later_stop, self._later_tp = [], [], False, None, None

    def 足(self, tf): return self.B.view(tf, self.今)

    @property
    def 利確(self):
        """一番近い利確の値段(無ければ None)。全部は .利確の一覧"""
        return self._tp[0][0] if self._tp else None

    @property
    def 利確の一覧(self): return [tuple(v) for v in self._tp]

    def 端(self):
        """入ってから今までの、閉じた 1 分足の一番得の値段(出る側)。まだ無ければ入る値段。"""
        g = self.B.side(self.s)[2][self.k0:self.k]
        return float(self.入る値段 if not len(g) else (g.max() if self.s > 0 else g.min()))

    def 逆端(self):
        b = self.B.side(self.s)[1][self.k0:self.k]
        return float(self.入る値段 if not len(b) else (b.min() if self.s > 0 else b.max()))

    def 伸び(self):
        return self.s * (self.端() - self.入る値段) / (self.幅 or abs(self.入る値段 - self.損切り))

    def 今の値段(self):
        """閉じた最後の 1 分足の、出る側の終値。"""
        i = max(self.k - 1, 0)
        return float(self.B.p["BidClose" if self.s > 0 else "AskClose"][i])

    def 差(self):
        """今の分の始値の、売りと買いの差(円)。"""
        k = min(self.k, self.B.n - 1)
        return float(self.B.p["AskOpen"][k] - self.B.p["BidOpen"][k])

    def 損切りを(self, px, 良くなる方だけ=False):
        cur = self._later_stop if self._later_stop is not None else self.損切り
        if px is None or not np.isfinite(px): return
        if 良くなる方だけ and self.s * (px - cur) <= 0: return
        if self._intrabar: self._later_stop = float(px)
        else: self.損切り = float(px)

    def 利確を(self, x):
        if self._intrabar: self._later_tp = _targets(x, self.s)     # その分は前の利確のまま
        else: self._tp = _targets(x, self.s)

    def 降りる(self, 割合=None, 理由="形"): self._orders.append((割合, 理由))

    def 触れたら(self, px, fn): self._trig.append((float(px), fn))

    def _fill(self, frac, px, why):
        frac = self.残り if frac is None else min(frac, self.残り)
        if frac <= 1e-12: return
        self.残り = 0.0 if self.残り - frac < 1e-9 else self.残り - frac
        self.部分.append(dict(足=self.k, 時刻=self.B.t[self.k], 値段=float(px), 理由=why, 割合=float(frac)))


def _minute(C, form, k, good, bad, opn, sc):
    """値段が損切りか得の側の目印に届いた 1 分。この分の中で動かした損切り・利確は、終わってから入れ替える。"""
    _one_minute(C, form, k, good, bad, opn, sc)
    if C._later_stop is not None: C.損切り, C._later_stop = C._later_stop, None
    if C._later_tp is not None: C._tp, C._later_tp = C._later_tp, None


def _one_minute(C, form, k, good, bad, opn, sc):
    s = C.s; C.k, C.今 = k, C.B.t[k]
    if s * (bad[k] - C.損切り) <= EPS:
        keep = True
        if form.触れた is not None:
            C._intrabar = True; keep = form.触れた(C) is not False; C._intrabar = False
        if keep:
            mid = sc.途中入り and k == C.k0
            C._fill(None, C.損切り if mid else (min(C.損切り, opn[k]) if s > 0 else max(C.損切り, opn[k])), "損切り"); return
    if sc.途中入り and k == C.k0: return
    while C.残り > 0:
        cand = [(s * v[0], 0, i) for i, v in enumerate(C._trig)] + [(s * v[0], 1, i) for i, v in enumerate(C._tp)]
        cand = [c for c in cand if s * good[k] - c[0] >= -EPS]
        if not cand: break
        _, kind, i = min(cand)                                   # 入る値段に近い方から。同じ値段なら合図が先
        if kind == 1:
            px, frac = C._tp.pop(i); C._fill(frac, px, "利確")
        else:
            px, fn = C._trig.pop(i); C._intrabar = True; fn(C); C._intrabar = False
            orders, C._orders = C._orders, []
            for frac, why in orders: C._fill(frac, px, why)


def 走らせる(B, sc, form=None, chunk=4000):
    form = form or 形(); s = sc.s; k0 = B.index(sc.入る時刻); opn, bad, good = B.side(s); t, n = B.t, B.n
    C = _C(B, sc, k0)
    if form.始め:
        form.始め(C); C._orders = []
    if C.幅 is None: C.幅 = abs(C.入る値段 - C.損切り)
    why = None
    if not s * (C.入る値段 - C.損切り) > EPS: why = "損切りが入る値段の反対側に無い"
    elif any(not s * (v[0] - C.入る値段) > EPS for v in C._tp): why = "利確が入る値段の反対側に無い"
    if why: return dict(id=sc.id, できない=why, R=None, R_穴抜き=None, R_穴込み=None, 部分=[], 終わった=False, 穴=False, 休み=False, pips=None, pips_穴抜き=None, 幅=C.幅, 倍率=None, 出た時刻=None, 理由=None)
    risk = abs(C.入る値段 - C.損切り); rr = s * (C._tp[-1][0] - C.入る値段) / risk if C._tp else None

    subs = []                                                    # [終わりの時刻の列, 次の番号, fn, frame]
    for tf in sorted(form.判断):
        f = B.frame(tf); subs.append([f.end, int(np.searchsorted(f.end, sc.入る時刻, "right")), form.判断[tf]])
    timed = sorted([(np.datetime64(T, "ns"), i, fn) for i, (T, fn) in enumerate(form.時刻)])
    timed = [x for x in timed if x[0] > sc.入る時刻]
    k = k0
    while C.残り > 0:
        E = None
        for e, i, _ in subs:
            if i < len(e) and (E is None or e[i] < E): E = e[i]
        if timed and (E is None or timed[0][0] < E): E = timed[0][0]
        q = n if E is None else int(np.searchsorted(t, E, "left"))
        while k < q and C.残り > 0:                               # q の前の分まで、届いた所を探す
            z = min(k + chunk, q)
            hit = s * (bad[k:z] - C.損切り) <= EPS
            lv = [s * v[0] for v in C._trig] + [s * v[0] for v in C._tp]
            if lv: hit = hit | (s * good[k:z] - min(lv) >= -EPS)
            w = np.flatnonzero(hit)
            if not len(w): k = z; continue
            m = k + int(w[0]); _minute(C, form, m, good, bad, opn, sc); k = m + 1
        if C.残り <= 0 or q >= n: break
        C.k, C.今 = q, E
        for sub in subs:
            e, i, fn = sub
            if i < len(e) and e[i] == E:
                sub[1] = i + 1; fn(C)
        while timed and timed[0][0] == E:
            timed.pop(0)[2](C)
        if C._orders:                                            # 次の 1 分の始値で
            C.k = q; o = float(opn[q])
            for v in list(C._tp):                                # 一部の利確を始値がもう越えていたら、先に利確の値段で
                if v[1] is not None and s * (o - v[0]) >= -EPS: C._tp.remove(v); C._fill(v[1], v[0], "利確")
            orders, C._orders = C._orders, []
            for frac, reason in orders:
                px = o
                if C._tp and s * (o - C._tp[0][0]) > 0: px = C._tp[0][0]      # 利確は利確の値段より良くならない
                C._fill(frac, px, reason)
        k = max(k, q)

    done = C.残り <= 0; last = C.部分[-1] if C.部分 else None
    end_k = last["足"] if done else n - 1
    a, z = t[k0], t[end_k] + np.timedelta64(1, "m")             # 持っていた間
    hole, shut = 穴にかかる(a, z, B.穴), 休みにかかる(a, z)
    gain = sum(p["割合"] * s * (p["値段"] - C.入る値段) for p in C.部分)
    R = gain / C.幅 if done else None
    pips = 100 * gain if done else None
    return dict(id=sc.id, できない=None, 部分=C.部分, 終わった=done, 穴=hole, 休み=shut, 幅=C.幅, 倍率=rr,
                R=R, R_穴込み=R, R_穴抜き=None if hole else R, pips=pips, pips_穴抜き=None if hole else pips,    # 穴をまたいでも主と同じに続ける
                出た時刻=last["時刻"] if done else None, 理由=last["理由"] if done else None)


def 含み(B, sc, r, T):
    """前の持ち(場面 sc と結果 r)の、時刻 T の始値で見た損得(R)。もう終わっていれば None。"""
    T = np.datetime64(T, "ns")
    if r["終わった"] and r["出た時刻"] < T: return None
    k = int(np.searchsorted(B.t, T, "left")); o = B.side(sc.s)[0][min(k, B.n - 1)]
    past = [p for p in r["部分"] if p["時刻"] < T]; left = 1 - sum(p["割合"] for p in past)
    return (sum(p["割合"] * sc.s * (p["値段"] - sc.入る値段) for p in past) + left * sc.s * (o - sc.入る値段)) / r["幅"]


# ---- 出来合いの降り方(royal_engine_by_designer の xA〜xD と同じ)----
def xA():
    return 形()


def xB():
    def f(c):
        v = c.足(5); p = v.押し[-1] if c.s > 0 else v.戻り[-1]
        if c.s * (v.c[-1] - p) < -EPS: c.降りる()
    return 形(判断={5: f})


def xC():
    def start(c):
        v = c.足(5); c.状態["arm"] = bool(v.n and c.s * (v.c[-1] - v.ma20[-1]) >= 0)

    def f(c):
        v = c.足(5); d = c.s * (v.c[-1] - v.ma20[-1])
        if d >= 0: c.状態["arm"] = True
        if d < -EPS and c.状態["arm"]: c.降りる()
    return 形(始め=start, 判断={5: f})


def xD(line):
    """line(時刻) = その 5 分足が閉じた時の線の値段。"""
    def f(c):
        v = c.足(5)
        if c.s * (v.c[-1] - line(v.t[-1])) < -.25 * v.atr[-1] - EPS: c.降りる()
    return 形(判断={5: f})


# ---- 鏡の試し(直し 1 の 3)----
def mirror_df(df, A):
    """値段 p -> 2A−p。高値と安値、Bid と Ask を入れ替えた 1 分足の表。"""
    d = {"t": df.t.values}
    for new, old in (("Bid", "Ask"), ("Ask", "Bid")):
        for a, b in (("Open", "Open"), ("High", "Low"), ("Low", "High"), ("Close", "Close")):
            d[new + a] = np.round(2 * A - df[old + b].values.astype(float), 6)
    return pd.DataFrame(d)


def mirror(足_, 場面_, 軸="入る値段", 刻み=1.0, 図を保つ=False):
    """-> (逆の足, 逆の場面, A)。説明はファイルの先頭。"""
    if 軸 == "入る値段": A = 場面_.入る値段
    elif 軸 == "整数": A = round(場面_.入る値段 / 刻み) * 刻み
    else: raise ValueError(f"軸は 入る値段 か 整数: {軸}")
    m = lambda p: None if p is None else round(2 * A - p, 6)
    図 = 足_.図
    if 図を保つ: 図 = "Ask" if 図 == "Bid" else "Bid"
    new = 足(mirror_df(足_.df, A), 図=図)
    x = 場面_
    sc = 場面(-x.s, x.入る時刻, m(x.入る値段), m(x.損切り), m(x.利確), 途中入り=x.途中入り, id=x.id, 形=x.形, 組=x.組, 値={k: m(v) for k, v in x.値.items()})
    return new, sc, A


def 鏡の場面(足_, n=200, seed=0, 後=6000):
    """鏡の試しに使う作り物の場面。値['線0'] = 入る時の線、値['線1'] = その 1000 分後の線。後 = 入る時から足の終わりまでの本数の下限。"""
    R = np.random.RandomState(seed + 1000); out = []
    for i in range(n):
        if i < n // 10 and len(足_.holes):                            # 穴をまたぐ回も通す
            k0 = int(足_.holes[0]) - int(R.randint(1, 200))
        else:
            k0 = int(R.randint(min(8000, 足_.n // 2), 足_.n - 後))
        s = int(R.choice([1, -1])); E = float(足_.p["AskOpen" if s > 0 else "BidOpen"][k0])
        stop = round(E - s * R.uniform(.03, .4), 3); tp = round(E + s * R.uniform(.03, .8), 3)
        a = round(E - s * R.uniform(0, .2), 3); b = round(a + R.uniform(-.02, .02), 3)
        out.append(場面(s, 足_.t[k0], E, stop, tp, id=f"M{i}", 値={"線0": a, "線1": b}))
    return out


def _mirror_base(seed, 差あり, n=20000):
    B = 作り物の足(seed, n=n)
    if 差あり: return B
    d = B.df.copy()
    for k in ("Open", "High", "Low", "Close"): d["Ask" + k] = d["Bid" + k]
    return 足(d)


def 鏡試し(作る, n=200, seed=0, 軸="入る値段", 刻み=1.0, 差あり=False, 元の足=None, 場面の列=None):
    """作る(足, 場面) -> 形。元と鏡で R・降りた分・理由を比べる。-> (違いの数, 違いの例)"""
    B = 元の足 if 元の足 is not None else _mirror_base(seed, 差あり)
    diff = []
    for sc in (場面の列 if 場面の列 is not None else 鏡の場面(B, n, seed)):
        B2, sc2, A = mirror(B, sc, 軸, 刻み, 図を保つ=差あり)
        a, b = 走らせる(B, sc, 作る(B, sc)), 走らせる(B2, sc2, 作る(B2, sc2))

        def key(r, back):                                      # 丸めで切らずに、近さで比べる(_same)
            return (bool(r["できない"]), r["終わった"], r["穴"], None if r["R"] is None else float(r["R"]),
                    [(p["足"], p["理由"], float(p["割合"]), float(2 * A - p["値段"] if back else p["値段"])) for p in r["部分"]])
        if not _same(key(a, False), key(b, True)): diff.append((sc.id, sc.s, key(a, False), key(b, True)))
    return len(diff), diff[:5]


def _same(a, b):
    if isinstance(a, dict): return isinstance(b, dict) and a.keys() == b.keys() and all(_same(a[k], b[k]) for k in a)
    if isinstance(a, (list, tuple, np.ndarray)): return len(a) == len(b) and all(_same(x, y) for x, y in zip(a, b))
    if isinstance(a, (float, np.floating)) or isinstance(b, (float, np.floating)):
        return bool(np.isclose(a, b, rtol=0, atol=1e-5, equal_nan=True))
    return bool(a == b)


def 鏡の列(列, n=200, seed=0, 値段の鍵=(), 入れ替え=(), 軸="入る値段", 刻み=1.0, 差あり=False, 元の足=None, 場面の列=None):
    """列(足, 場面) -> 値か dict。元と鏡で同じか。値段の鍵(値が値段そのものの時は (None,))は 2A−値 に戻して比べる。-> (違いの数, 例)"""
    B = 元の足 if 元の足 is not None else _mirror_base(seed, 差あり)
    diff = []
    for sc in (場面の列 if 場面の列 is not None else 鏡の場面(B, n, seed, 後=100)):
        B2, sc2, A = mirror(B, sc, 軸, 刻み, 図を保つ=差あり)
        a, b = 列(B, sc), 列(B2, sc2)
        if isinstance(b, dict):
            b = dict(b)
            for x, y in 入れ替え: b[x], b[y] = b[y], b[x]
            for k in 値段の鍵:
                if b[k] is not None: b[k] = 2 * A - b[k]
        elif None in 値段の鍵 and b is not None:
            b = 2 * A - b
        if not _same(a, b): diff.append((sc.id, sc.s, a, b))
    return len(diff), diff[:5]


def _line_maker(B, sc):
    t0 = sc.入る時刻; a, b = sc.値["線0"], sc.値["線1"]
    return xD(lambda t: a + (b - a) * ((t - t0) / np.timedelta64(1000, "m")))


def _wrong_sell(B, sc):
    """わざと売りだけ間違えた形(売りも押し安値を見る)。鏡の試しで違いが出なければ、道具が壊れている。"""
    def f(c):
        v = c.足(5)
        if c.s * (v.c[-1] - v.押し[-1]) < -EPS: c.降りる()
    return 形(判断={5: f})


def _round_maker(ok=True):
    """半分の得で、損切りを「入る値段より損の側の 50 銭の区切り」へ。ok=False は売りも切り下げ(間違い)。"""
    def make(B, sc):
        def start(c):
            f = np.floor if (c.s > 0 or not ok) else np.ceil
            px = float(f(c.入る値段 * 2 - c.s * 1e-9)) / 2
            c.触れたら(c.入る値段 + c.s * .03, lambda c: c.損切りを(px, 良くなる方だけ=True))
        return 形(始め=start)
    return make


def _test_mirror():
    bad = []

    def run(name, got, want_zero):
        print(f"  {name}: 違い {got[0]} / 200")
        if (got[0] == 0) != want_zero: bad.append((name, got))
    for 差あり in (False, True):
        tag = "差あり(図を保つ)" if 差あり else "差なし"
        for name, make in (("xA", lambda B, sc: xA()), ("xB", lambda B, sc: xB()), ("xC", lambda B, sc: xC()), ("xD", _line_maker)):
            run(f"{name} {tag}", 鏡試し(make, 差あり=差あり), True)
    run("わざと売りだけ間違えた形", 鏡試し(_wrong_sell), False)
    run("50 銭を使う形(軸=整数)", 鏡試し(_round_maker(), 軸="整数"), True)
    run("50 銭を使う形の売りを間違えた物(軸=整数)", 鏡試し(_round_maker(False), 軸="整数"), False)

    def col(B, sc):
        v = B.view(60, sc.入る時刻)
        return {"高値": float(v.h[-24:].max()), "安値": float(v.l[-24:].min()), "側": int(np.sign(round(sc.s * (v.c[-1] - v.ma20[-1]), 6))), "幅pips": round(100 * float(v.h[-24:].max() - v.l[-24:].min()), 3)}
    run("列の道具(正しい列)", 鏡の列(col, 値段の鍵=("高値", "安値"), 入れ替え=(("高値", "安値"),)), True)
    run("列の道具(向きを見ない間違った列)", 鏡の列(lambda B, sc: bool(B.view(60, sc.入る時刻).c[-1] > B.view(60, sc.入る時刻).ma20[-1])), False)
    return bad


def _test_holes():
    """穴・休みの端と、本物の時刻の一覧。"""
    cases = [(穴にかかる("2023-06-30 10:00", "2023-06-30 20:59"), False), (穴にかかる("2023-06-30 10:00", "2023-06-30 21:00"), True),
             (穴にかかる("2023-07-09 21:16", "2023-07-10 10:00"), False), (穴にかかる("2023-07-09 21:00", "2023-07-10 10:00"), True),
             (穴にかかる("2023-12-24 00:00", "2024-01-03 00:00"), False), (休みにかかる("2023-12-24 00:00", "2023-12-27 00:00"), True),
             (穴にかかる("2022-12-30 00:00", "2023-01-03 00:00"), False)]
    return [i for i, (a, b) in enumerate(cases) if a != b]


# ---- 確かめ(作り物だけ)----
def _royal(B):
    sp = importlib.util.spec_from_file_location("ix_royal", FOLDER / "code" / "royal_engine_by_designer.py"); R = importlib.util.module_from_spec(sp); sp.loader.exec_module(R)
    m = B.df
    R.load = lambda: (m, m.set_index("t").resample("5min", label="right", closed="left").agg({"BidOpen": "first", "BidHigh": "max", "BidLow": "min", "BidClose": "last"}).dropna())
    return R.Engine()


def _compare(B, G, seed, count, cover):
    rng = np.random.RandomState(seed); diff = []
    for i in range(count):
        if i < 60:                                                     # 穴と終わりの近くも通す
            base = int(B.holes[i % len(B.holes)]) if len(B.holes) and i < 40 else B.n
            k0 = int(max(500, base - rng.randint(1, 300)))
        else:
            k0 = int(rng.randint(500, B.n - 50))
        s = int(rng.choice([1, -1])); E = float(B.p["AskOpen" if s > 0 else "BidOpen"][k0])
        stop = round(E - s * rng.uniform(.03, .4), 3); tp = round(E + s * rng.uniform(.03, .8), 3)
        sc = 場面(s, B.t[k0], E, stop, tp)
        px = E - s * rng.uniform(0, .2); slope = rng.uniform(-2e-5, 2e-5); t0 = B.t[k0]

        def line(t, px=px, slope=slope, t0=t0): return px + slope * ((t - t0) / np.timedelta64(1, "m"))
        for name, fm in (("xA", xA()), ("xB", xB()), ("xC", xC()), ("xD", xD(line))):
            why, k, got, _ = G.sim(s, k0, stop, tp, name, lambda j, t, line=line: line(t))
            r = 走らせる(B, sc, fm)
            mine = ("まだ", None, None) if not r["終わった"] else (r["理由"], r["部分"][-1]["足"], round(r["部分"][-1]["値段"], 6))
            theirs = ("まだ", None, None) if why == "まだ" else (why, k, round(got, 6))
            ok = mine == theirs and len(r["部分"]) <= 1
            if not ok: diff.append((seed, i, name, mine, theirs))
            cover[name + ":" + theirs[0]] = cover.get(name + ":" + theirs[0], 0) + 1
            if why != "まだ":
                o, bad, good, _ = G.side(s)
                if why == "損切り" and abs(got - stop) > 1e-9: cover["窓で始値の損切り"] = cover.get("窓で始値の損切り", 0) + 1
                if why == "損切り" and s * (good[k] - tp) >= -EPS: cover["同じ分に両方"] = cover.get("同じ分に両方", 0) + 1
                if r["穴"]: cover["穴をまたぐ"] = cover.get("穴をまたぐ", 0) + 1
    return diff


def _hand():
    """手で答えを出した小さい例。買い、入る 100.000、損切り 99.900、利確 100.200。"""
    t = pd.date_range("2001-03-05 10:00", periods=8, freq="1min")
    rows = [(100.00, 100.05, 99.99, 100.04), (100.04, 100.11, 100.03, 100.10), (100.10, 100.12, 100.05, 100.06),
            (100.06, 100.08, 99.99, 100.01), (100.01, 100.30, 100.00, 100.25), (100.25, 100.26, 100.20, 100.22),
            (100.22, 100.23, 99.80, 99.85), (99.85, 99.90, 99.80, 99.88)]
    d = {"t": t}
    for j, k in enumerate(("Open", "High", "Low", "Close")): d["Bid" + k] = [r[j] for r in rows]; d["Ask" + k] = [r[j] + .01 for r in rows]
    B = 足(pd.DataFrame(d)); sc = 場面(1, t[0], 100.0, 99.9, 100.2); out = []

    def half(c): c.触れたら(100.10, lambda c: (c.降りる(0.5, "半分"), c.損切りを(100.0)))
    r = 走らせる(B, sc, 形(始め=half))        # 2 本目で半分 100.10(+0.5R)。損切り 100.0 は次の分から。4 本目の安値 99.99 で残り 100.0
    out.append((round(r["R"], 6), [p["足"] for p in r["部分"]], 0.5, [1, 3]))
    r = 走らせる(B, sc, 形(始め=lambda c: c.利確を([(100.10, 0.5), (100.20, None)])))     # 半分 +1R、残り +2R = 1.5
    out.append((round(r["R"], 6), [p["足"] for p in r["部分"]], 1.5, [1, 4]))
    r = 走らせる(B, sc, 形(判断={1: lambda c: c.降りる() if c.足(1).c[-1] < 100.02 else None}))    # 4 本目の終値 100.01 → 5 本目の始値 100.01
    out.append((round(r["R"], 6), [p["足"] for p in r["部分"]], 0.1, [4]))
    r = 走らせる(B, sc, 形(時刻=[(t[2], lambda c: c.降りる())]))             # 3 本目の始値 100.10
    out.append((round(r["R"], 6), [p["足"] for p in r["部分"]], 1.0, [2]))
    seen = []

    def watch(c):
        v = c.足(5); seen.append(v.n == 0 or v.t[-1] <= c.今)
        w = c.足(1); seen.append(w.t[-1] <= c.今 and len(w.c) == w.n)
    走らせる(B, sc, 形(判断={1: watch}))
    out.append((all(seen), [], True, []))
    try:
        B.frame(1).custom("ずる", lambda o, h, l, c: np.r_[c[1:], c[-1]]); out.append((False, [], True, []))
    except ValueError:
        out.append((True, [], True, []))
    # 1 分の中で利確を近くへ動かす: その分(2 本目)では約定せず、3 本目で 100.105
    r = 走らせる(B, sc, 形(始め=lambda c: c.触れたら(100.10, lambda c: c.利確を(100.105))))
    out.append((round(r["R"], 6), [p["足"] for p in r["部分"]], 1.05, [2]))
    # 1 分の中で利確を遠くへ動かす: その分は前の利確 100.2 のまま(5 本目で約定)
    r = 走らせる(B, sc, 形(始め=lambda c: c.触れたら(100.15, lambda c: c.利確を(100.5))))
    out.append((round(r["R"], 6), [p["足"] for p in r["部分"]], 2.0, [4]))
    # 損切りに触れた分で利確を動かして切らない: その分は前の利確のまま
    def save(c): c.損切りを(99.0); c.利確を(100.0 + .005); return False
    r = 走らせる(B, 場面(1, t[0], 100.0, 99.99, 100.5), 形(損切りに触れた時=save))
    out.append((round(r["R"], 6), [p["足"] for p in r["部分"]], 0.5, [1]))
    # 穴をまたぐ回は次の足で続ける(R が出て、印が付く)
    t2 = pd.DatetimeIndex(["2001-03-05 10:00", "2001-03-05 10:01", "2001-03-12 10:00", "2001-03-12 10:01"])
    d = {"t": t2}
    for j, k in enumerate(("Open", "High", "Low", "Close")): d["Bid" + k] = [(100, 100.05, 99.99, 100)[j]] * 2 + [(99.5, 99.6, 99.4, 99.5)[j]] * 2; d["Ask" + k] = [v + .01 for v in d["Bid" + k]]
    r = 走らせる(足(pd.DataFrame(d)), 場面(1, t2[0], 100.0, 99.9, 100.2), xA())
    out.append(((round(r["R"], 6), r["穴"], r["R_穴抜き"]), [p["足"] for p in r["部分"]], (-5.0, True, None), [2]))
    return [i for i, (a, b, x, y) in enumerate(out) if a != x or b != y]


def test():
    bad = _hand(); print("手の例 違い", len(bad), bad)
    h = _test_holes(); print("穴と休みの端 違い", len(h), h); bad += h
    print("鏡の試し"); bad += _test_mirror()
    cover, diff = {}, []
    for seed, count in ((1, 250), (2, 250)):
        B = 作り物の足(seed, n=60000); diff += _compare(B, _royal(B), seed, count, cover)
    print("royal の sim との比べ: 500 場面 × xA・xB・xC・xD = 2000 回。違い", len(diff))
    for d in diff[:8]: print(" ", d)
    print("作り物の中身", dict(sorted(cover.items())))
    try:
        足(pd.DataFrame({"t": pd.date_range("2023-03-01", periods=3, freq="1min")} | {s + k: [1.0] * 3 for s in ("Bid", "Ask") for k in ("Open", "High", "Low", "Close")}))
        gate = "通った" if 印がある() else "違い(印が無いのに通った)"
    except SystemExit:
        gate = "止まった"
    print("本物の日付の足(印", "あり)" if 印がある() else "なし)", gate)
    sys.exit(1 if bad or diff or "違い" in gate else 0)


if __name__ == "__main__":
    if sys.argv[1:] == ["test"]: test()
    else: print(__doc__)
