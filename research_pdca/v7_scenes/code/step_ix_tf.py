"""実験。観測専用 / 売買未使用。手順IX(担当 T1〜T9・F1〜F4): 主の 1,693 場面に、入る時までに分かる列を足す。勝ち負けは読まない・出さない。
nice -n 19 python3 -B step_ix_tf.py                  -> ../tables/step_ix_tf.csv.gz(直した列の前の答えは <列>_前 に残す)
python3 -B step_ix_tf.py mirror 始め 数   (値段を上下に逆にし向き・指標の強弱も逆にして作り直し、違いを数える。軸は5円の整数倍の組)
python3 -B step_ix_tf.py test            (手の答え・後の足を消す step_ix_tf_check と鏡、の全部)
穴と市場の休みは step_ix_base.py の決め(HOLES・穴にかかる)だけを使う。
祝日の元(--hol で置き場を渡す): 内閣府 syukujitsu.csv / gov.uk bank-holidays.json / 米国は 5 U.S.C. 6103(govinfo)の決まりから数える。
取った 3 つの答えは ../tables/step_ix_tf_holidays.csv.gz に残し、次からはそれを読む。"""
import gzip
import io
import json
import sys
from pathlib import Path
sys.dont_write_bytecode = True
import numpy as np
import pandas as pd

CODE = Path(__file__).resolve().parent; TAB = CODE.parent / "tables"; ROOT = CODE.parents[2]
sys.path.insert(0, str(CODE))
from step_dw6_k03_by_designer import windows                    # noqa: E402  K03 と同じ指標の一覧
import step_ix_base as IX                                        # noqa: E402  穴の決めはここだけ
OK, NG, NA, UNK = "○", "×", "対象外", "分からない"
END = pd.Timestamp("2024-02-01")
D1, MIN = pd.Timedelta("1D"), pd.Timedelta("1min")
PERIOD = dict(T8=20, T9=14)


def crosses(a, b):
    """a = 使う一番古い足の始まり、b = 使う一番新しい足の閉じた時刻。"""
    return IX.穴にかかる(a, b)


def planned(name, a):
    """T6 で使う「前もって分かる時刻」。日銀の結果だけは、その日の 12:00(日本)(直し 1 の 5)。ほかは一覧の時刻。"""
    if name != "日銀": return a
    return to_utc(f"{local(a, 'Asia/Tokyo'):%Y-%m-%d}", "12:00", "Asia/Tokyo")


# ---------------- 値段 ----------------
def load_bars():
    parts = []
    for y in (2022, 2023, 2024):
        for ch in pd.read_csv(ROOT / f"data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz", usecols=["DateTime", "BidHigh", "BidLow", "BidClose"], chunksize=20000):
            t = pd.to_datetime(ch.DateTime, format="%m/%d/%Y %H:%M:%S.%f"); keep = (t < END).values
            x = ch.loc[keep, ["BidHigh", "BidLow", "BidClose"]].copy(); x.index = t[keep].values; parts.append(x)
            if not keep.all(): break
    m = pd.concat(parts).sort_index(); m = m[~m.index.duplicated()]
    assert m.index.max() < END
    return m


class Bars:
    def __init__(self, m):
        self.t = m.index.values.astype("datetime64[ns]"); self.h, self.l, self.c = (m[k].values.astype(float) for k in ("BidHigh", "BidLow", "BidClose"))
        day = (m.index + pd.Timedelta("2h")).normalize()                     # 日足の区切り 22:00 UTC。土日の名の足(日曜の開き)は月曜へ
        wd = day.dayofweek; day = day + pd.to_timedelta(np.where(wd == 5, 2, np.where(wd == 6, 1, 0)), unit="D")
        g = pd.DataFrame(dict(d=day, h=self.h, l=self.l, c=self.c, t=self.t)).groupby("d").agg(h=("h", "max"), l=("l", "min"), c=("c", "last"), t=("t", "first"))
        pc = g.c.shift(1); tr = pd.concat([g.h - g.l, (g.h - pc).abs(), (g.l - pc).abs()], axis=1).max(axis=1)
        g["atr"] = tr.ewm(alpha=1 / 14, adjust=False).mean(); self.day = g

    def i(self, T):
        """T より前に始まった足の数。"""
        return int(np.searchsorted(self.t, np.datetime64(T, "ns"), "left"))

    def last_close(self, T, within=5):
        k = self.i(T) - 1
        if k < 0 or T - pd.Timestamp(self.t[k]) > within * MIN: return None
        return float(self.c[k])

    def span(self, a, b):
        i, j = self.i(a), self.i(b)
        return None if j <= i else (float(self.h[i:j].max()), float(self.l[i:j].min()), j - i)


def today_label(T):
    d = (T + pd.Timedelta("2h")).normalize()
    return d + D1 * (2 if d.dayofweek == 5 else 1 if d.dayofweek == 6 else 0)


# ---------------- 暦 ----------------
def us_holidays(years):
    """5 U.S.C. 6103(a) の決まり。土曜は前の金曜、日曜は次の月曜。"""
    out = {}
    def nth(y, mo, wd, n): d = pd.Timestamp(y, mo, 1); return d + D1 * ((wd - d.dayofweek) % 7 + 7 * (n - 1))
    for y in years:
        fixed = [("New Year's Day", 1, 1), ("Juneteenth", 6, 19), ("Independence Day", 7, 4), ("Veterans Day", 11, 11), ("Christmas Day", 12, 25)]
        for name, mo, dd in fixed:
            d = pd.Timestamp(y, mo, dd); d = d - D1 if d.dayofweek == 5 else d + D1 if d.dayofweek == 6 else d; out[d] = name
        last = pd.Timestamp(y, 5, 31)
        out.update({nth(y, 1, 0, 3): "Martin Luther King Jr. Day", nth(y, 2, 0, 3): "Washington's Birthday", last - D1 * last.dayofweek: "Memorial Day",
                    nth(y, 9, 0, 1): "Labor Day", nth(y, 10, 0, 2): "Columbus Day", nth(y, 11, 3, 4): "Thanksgiving Day"})
    return out


def holidays(srcdir=None):
    f = TAB / "step_ix_tf_holidays.csv.gz"
    if not f.exists():
        jp = [(pd.Timestamp(a), "JP", b) for a, b in (x.split(",") for x in (Path(srcdir) / "syukujitsu.csv").read_bytes().decode("cp932").split()[1:])]
        uk = [(pd.Timestamp(e["date"]), "UK", e["title"]) for e in json.loads((Path(srcdir) / "bank-holidays.json").read_text())["england-and-wales"]["events"]]
        us = [(d, "US", n) for d, n in us_holidays(range(2021, 2026)).items()]
        X = pd.DataFrame([r for r in jp + uk + us if 2021 <= r[0].year <= 2024], columns=["date", "country", "name"]).sort_values(["date", "country"])
        head = "# 実験。観測専用 / 売買未使用。祝日。JP=内閣府 syukujitsu.csv、UK=gov.uk bank-holidays.json(england-and-wales)、US=5 U.S.C. 6103 の決まりから数えた。作り方 code/step_ix_tf.py\n"
        f.write_bytes(gzip.compress((head + X.to_csv(index=False, date_format="%Y-%m-%d")).encode(), mtime=0))
    X = pd.read_csv(f, comment="#", parse_dates=["date"])
    return {c: dict(zip(g.date, g.name if False else g["name"])) for c, g in X.groupby("country")}


# ---------------- 指標 ----------------
def local(T, tz):
    return T.tz_localize("UTC").tz_convert(tz).tz_localize(None)


def to_utc(d, hm, tz):
    return pd.Timestamp(f"{d} {hm}").tz_localize(tz).tz_convert("UTC").tz_localize(None)


def news():
    W = windows()
    names = dict(NFP="雇用統計", CPI="米CPI", PCE="米PCE", GDP_advance="米GDP速報", GDP_second="米GDP改定", GDP_third="米GDP確報", BOJ="日銀", FOMC="FOMC", ECB="ECB", BOE="英中銀")
    W = [(k, names.get(n, n), a) for k, n, a, b in W]
    e = pd.read_csv(ROOT / "research_pdca/news_surprise/data/events.csv")
    e = e[e.series.isin(["cpi_mm", "core_mm", "cpi_yy", "nfp", "unemp", "ism_m", "ism_s"])].copy()          # FOMC は読まない(11 月の日付の間違い)
    e["s"] = np.sign((e.actual - e.forecast).round(6)) * np.where(e.series == "unemp", -1, 1)                # news_surprise/PLAN.md と同じ
    S = {}
    for (d, hm, kind), g in e.groupby(["date", "ny_time", "kind"]):
        S[(to_utc(d, hm, "America/New_York"), dict(CPI="米CPI", jobs="雇用統計", ISMm="ISM製造業PMI", ISMs="ISMサービス業PMI")[kind])] = int(np.sign(g.s.sum()))
    return W, S


US_NAMES = ("米CPI", "米PCE", "雇用統計", "米GDP速報", "米GDP改定", "米GDP確報", "ISM製造業PMI", "ISMサービス業PMI")


def newest(L, T, hours):
    x = [(a, n) for _, n, a in L if T - pd.Timedelta(hours=hours) <= a < T]
    if not x: return None, []
    a = max(v[0] for v in x); return a, sorted({n for t, n in x if t == a})


def reaction(B, rel):
    """発表前の値段 p0、30 分後 p30、30 分の高安。足が無ければ None。"""
    p0 = B.last_close(rel); p30 = B.last_close(rel + 30 * MIN); r = B.span(rel, rel + 30 * MIN)
    if p0 is None or p30 is None or r is None or r[2] < 20: return None
    return p0, p30, r[0], r[1]


# ---------------- 1 場面 ----------------
def row(x, B, HOL, W, S, rate):
    T = pd.Timestamp(x["入る時刻_utc"][:16]); sg = 1 if x["向き"] == "買い" else -1
    ent, tp = float(x["入る値段"]), float(x["利確"]); J = local(T, "Asia/Tokyo"); L = local(T, "Europe/London"); N = local(T, "America/New_York")
    o = dict(id=x["id"], 形=x["形"], 向き=x["向き"], 入る時刻_utc=x["入る時刻_utc"])
    # T1 T2
    h = J.hour
    o["T1"] = "東京" if 9 <= h < 15 else "欧州" if 15 <= h < 21 else "米国" if h >= 21 or h < 3 else "そのほか"; o["T1_日本時間"] = f"{J:%m-%d %H:%M}"
    o["T2"] = "月火水木金土日"[J.dayofweek]
    # T3
    jp = HOL["JP"]
    def gotobi(d):
        base = [pd.Timestamp(d.year, d.month, k) for k in (5, 10, 15, 20, 25)] + [pd.Timestamp(d.year, d.month, 1) + pd.offsets.MonthEnd(1)]
        for b in base:
            m = b
            while m.dayofweek >= 5 or m in jp: m -= D1          # 土日も祝日も前の平日へ(直し 1 の 5)
            if m == d: return b
        return None
    gb = gotobi(J.normalize()); hm = J.hour * 60 + J.minute
    if gb is not None and 8 * 60 <= hm < 11 * 60:
        o["T3"] = OK if (sg > 0) == (hm < 9 * 60 + 55) else NG
    else: o["T3"] = NA
    o["T3_元の日"] = "" if gb is None else f"{gb:%m-%d}"; o["T3_日本の祝日"] = "有" if J.normalize() in jp else "無"
    # T4
    uk = HOL["UK"]; ld = L.normalize(); me = ld + pd.offsets.MonthEnd(0)
    while me.dayofweek >= 5 or me in uk: me -= D1
    a = ld == me; b = abs((L - (ld + pd.Timedelta("16h"))).total_seconds()) <= 3600
    o["T4"] = int(a) + int(b); o["T4_月末の営業日"] = "有" if a else "無"; o["T4_ロンドン16時の前後60分"] = "有" if b else "無"; o["T4_ロンドン時刻"] = f"{L:%m-%d %H:%M}"
    # T5
    hit = [f"{c}:{HOL[c][d]}" for c, d in (("JP", J.normalize()), ("US", N.normalize()), ("UK", L.normalize())) if d in HOL[c]]
    if (J.month == 12 and J.day >= 24) or (J.month == 1 and J.day <= 3): hit.append("年末年始")
    o["T5"] = "有" if hit else "無"; o["T5_中身"] = " / ".join(hit)
    # T6
    W6 = [(planned(n, a_), n) for _, n, a_ in W]
    prev = [v for v in W6 if v[0] < T]; nxt = [v for v in W6 if v[0] >= T]
    p = max(prev) if prev else None; q = min(nxt) if nxt else None
    o["T6"] = UNK if q is None else "有" if q[0] - T <= pd.Timedelta("6h") else "無"
    o["T6_次の指標"] = "" if q is None else q[1]; o["T6_次まで時間"] = "" if q is None else round((q[0] - T).total_seconds() / 3600, 2)
    o["T6_前の指標"] = "" if p is None else p[1]; o["T6_前から時間"] = "" if p is None else round((T - p[0]).total_seconds() / 3600, 2)
    # T7
    fri = N.normalize() + D1 * ((4 - N.dayofweek) % 7); close = to_utc(f"{fri:%Y-%m-%d}", "17:00", "America/New_York")
    if close <= T: close += 7 * D1
    o["T7"] = round((close - T).total_seconds() / 3600, 2); o["T7_週の引け_utc"] = f"{close:%Y-%m-%dT%H:%M}"
    # T8
    tp_pips = round(100 * abs(tp - ent), 1); tod = T - T.normalize(); used = []; d = T.normalize()
    while len(used) < PERIOD["T8"]:
        d -= D1
        if d < pd.Timestamp("2022-01-03"): break
        if d.dayofweek >= 5: continue
        r = B.span(d + tod, d + tod + pd.Timedelta("4h"))
        if r is None or r[2] < 120: continue
        used.append((d, 100 * (r[0] - r[1])))
    o["T8_利確pips"] = tp_pips; o["T8_理由"] = ""
    if len(used) < PERIOD["T8"]: o["T8"] = ""; o["T8_理由"] = "前の 20 営業日が足りない"; o["T8_ふだんの幅pips"] = o["T8_穴を飛ばすと"] = o["T8_一番古い日"] = ""
    else:
        med = float(np.median([v for _, v in used])); val = round(tp_pips / med, 3)
        o["T8_ふだんの幅pips"] = round(med, 1); o["T8_一番古い日"] = f"{used[-1][0]:%Y-%m-%d}"; o["T8_穴を飛ばすと"] = val
        if crosses(used[-1][0] + tod, T): o["T8"] = ""; o["T8_理由"] = "データの穴をまたぐ(年末・年始の休みは穴ではない)"
        else: o["T8"] = val
    # T9
    day = today_label(T); g = B.day; prevd = g[g.index < day]
    start = day - pd.Timedelta("2h")
    if day.dayofweek == 0: start -= 2 * D1                      # 月曜は日曜の開きから
    r = B.span(start, T); o["T9_理由"] = ""
    atr = float(prevd.atr.iloc[-1]); o["T9_日足ATR14pips"] = round(100 * atr, 1)
    if r is None: o["T9"] = ""; o["T9_理由"] = "今日の足がまだ無い"; o["T9_今日の高値"] = o["T9_今日の安値"] = o["T9_今の幅/ATR"] = o["T9_穴を飛ばすと"] = ""
    else:
        hi, lo = r[0], r[1]; val = round((max(hi, tp) - min(lo, tp)) / atr, 3)
        o["T9_今日の高値"], o["T9_今日の安値"] = hi, lo; o["T9_今の幅/ATR"] = round((hi - lo) / atr, 3); o["T9_穴を飛ばすと"] = val
        first = prevd.index[-PERIOD["T9"]]                  # 窓の始まりは 14 日目。その日の始まりの予定の時刻で見る(直し 2 の 17・直し 3 の 28。月曜は土曜 0 時、ほかは前の日の 22:00)
        if crosses(first - (2 * D1 if first.dayofweek == 0 else pd.Timedelta("2h")), T): o["T9"] = ""; o["T9_理由"] = "データの穴をまたぐ(年末・年始の休みは穴ではない)"
        else: o["T9"] = val
    # F1
    us = [w for w in W if w[1] in US_NAMES]; a_, names = newest(us, T, 24); o["F1_指標"] = o["F1_発表_utc"] = o["F1_予想との向き"] = ""
    if a_ is None: o["F1"] = NA
    else:
        o["F1_指標"] = "・".join(names); o["F1_発表_utc"] = f"{a_:%Y-%m-%dT%H:%M}"
        v = [S[(a_, n)] for n in names if (a_, n) in S]
        if not v: o["F1"] = UNK; o["F1_予想との向き"] = "予想を集めていない"
        else:
            s = int(np.sign(sum(v))); o["F1_予想との向き"] = {1: "ドルに良い", -1: "ドルに悪い", 0: "同じ・打ち消し"}[s]
            o["F1"] = NA if s == 0 else OK if s == sg else NG
    # F2
    big = [w for w in W if w[0] in ("発表", "PMI")]; a_, names = newest(big, T, 24); o["F2_指標"] = o["F2_発表_utc"] = o["F2_30分の動きpips"] = ""
    if a_ is None: o["F2"] = NA
    else:
        o["F2_指標"] = "・".join(names); o["F2_発表_utc"] = f"{a_:%Y-%m-%dT%H:%M}"
        if T < a_ + 30 * MIN: o["F2"] = NA
        else:
            rx = reaction(B, a_)
            if rx is None or crosses(a_ - 5 * MIN, a_ + 30 * MIN): o["F2"] = UNK
            else:
                mv = round(100 * (rx[1] - rx[0]), 1); o["F2_30分の動きpips"] = mv
                o["F2"] = NA if mv == 0 else OK if np.sign(mv) == sg else NG
    # F3
    o["F3"] = {"味方": OK, "逆": NG}.get(rate.get(x["id"], ""), UNK); o["F3_K01_金利"] = rate.get(x["id"], "")
    # F4
    a_, names = newest(big, T, 6)
    for k in ("指標", "発表_utc", "発表前", "30分の高値", "30分の安値", "30分の向き", "入る前の値段"): o["F4_" + k] = ""
    if a_ is None: o["F4"] = NA
    else:
        o["F4_指標"] = "・".join(names); o["F4_発表_utc"] = f"{a_:%Y-%m-%dT%H:%M}"
        if T < a_ + 30 * MIN: o["F4"] = NA
        else:
            rx = reaction(B, a_); now = B.last_close(T)
            if rx is None or now is None or crosses(a_ - 5 * MIN, T): o["F4"] = UNK
            else:
                p0, p30, hi, lo = rx; dr = int(np.sign(round(p30 - p0, 5)))
                o["F4_発表前"], o["F4_30分の高値"], o["F4_30分の安値"], o["F4_入る前の値段"] = p0, hi, lo, now
                o["F4_30分の向き"] = {1: "上", -1: "下", 0: "動き無し"}[dr]
                o["F4"] = NA if dr == 0 else "走ったまま" if dr * (now - (hi if dr > 0 else lo)) > 1e-9 else "戻った" if dr * (now - p0) < -1e-9 else "中"
    return o


def inputs():
    M = pd.read_csv(TAB / "step_dw7_main.csv.gz", comment="#", dtype=str, keep_default_na=False)
    M = M[M["組_合わせ"] == "主"]; assert len(M) == 1693 and M["入る時刻_utc"].max() < "2024-02-01"
    K = pd.read_csv(TAB / "step_k47_facts.csv.gz", comment="#", dtype=str, keep_default_na=False)
    return M, dict(zip(K.id, K.K01_金利))


HEAD = ("# 実験。観測専用 / 売買未使用。手順IX 担当 T1〜T9・F1〜F4。場面=step_dw7_main(組_合わせ=主)の id・形・向き・入る時刻_utc・入る値段・利確。F3=step_k47_facts の K01_金利。"
        "足=data/ohlc/fxcm_m1 USDJPY 2022〜2024-01(Bid)。指標=code/step_dw6_k03_by_designer.windows()(funda_data/data/k02_k03_events.csv・step_cx2a_fomc_times・news_surprise/data/events.csv の ISM)。"
        "予想との向き=news_surprise/data/events.csv(CPI・雇用統計・ISM)。祝日=step_ix_tf_holidays。T3 の 5・10 の日と月末は祝日でも前の平日へ。T6 の日銀の結果は会合の結果の日の 12:00(日本)を予定の時刻とする(会見 15:30 は一覧のまま)。"
        "F1 の大きい米国の指標に小売は入れない。穴は step_ix_base.HOLES の 1 つだけ。<列>_前 = 直し 1 の前の答え、<列>_前2 = 直し 2 の前の答え、<列>_前3 = 直し 3 の前の答え。T9 の遡る窓の始まりは 14 日目の、始まりの予定の時刻(直し 3 の 28)。勝ち負けは無い。作り方 code/step_ix_tf.py\n")

MAIN = [f"T{i}" for i in range(1, 10)] + [f"F{i}" for i in range(1, 5)]
OUT = TAB / "step_ix_tf.csv.gz"


def with_prev(O):
    """<列>_前(直し 1 の前)・_前2(直し 2 の前)はそのまま写す。今の表と違う列は、その答えを <列>_前3 に残す(_前3 がもう有る列はそのまま写す)。"""
    if not OUT.exists(): return O
    old = pd.read_csv(OUT, comment="#", dtype=str, keep_default_na=False)
    new = pd.read_csv(io.StringIO(O.to_csv(index=False)), dtype=str, keep_default_na=False)
    assert list(old.id) == list(new.id)
    for k in MAIN:
        x, y = pd.to_numeric(old[k], errors="coerce"), pd.to_numeric(new[k], errors="coerce")
        v3 = old[k + "_前3"] if k + "_前3" in old.columns else old[k] if not ((old[k] == new[k]) | ((x - y).abs() < 1e-9)).all() else None
        if v3 is not None: O.insert(list(O.columns).index(k) + 1, k + "_前3", v3.values)
        for s in ("_前2", "_前"):
            if k + s in old.columns: O.insert(list(O.columns).index(k) + 1, k + s, old[k + s].values)
    return O


def mirror_check(Mn, rate, m, HOL, W, S, start=0, count=99):
    """値段 p -> 2A−p(高値と安値を入れ替え)、買いと売りを逆、指標の強弱(ドルに良い・悪い)も逆。K01_金利 は向きから見た味方・逆なのでそのまま。"""
    A_of = lambda x: 5 * round(float(x["入る値段"]) / 5)
    rows = Mn.to_dict("records"); groups = sorted({A_of(x) for x in rows}); full = Bars(m); Sm = {k: -v for k, v in S.items()}
    n = 0; bad = {}; t3 = 0
    for A in groups[start:start + count]:
        r = lambda v: np.round(2 * A - v, 6)
        Bm = Bars(pd.DataFrame(dict(BidHigh=r(m.BidLow.values), BidLow=r(m.BidHigh.values), BidClose=r(m.BidClose.values)), index=m.index))
        for x in (x for x in rows if A_of(x) == A):
            y = dict(x, 向き={"買い": "売り", "売り": "買い"}[x["向き"]], 入る値段=f"{2 * A - float(x['入る値段']):.6f}", 利確=f"{2 * A - float(x['利確']):.6f}")
            o, q = row(x, full, HOL, W, S, rate), row(y, Bm, HOL, W, Sm, rate); n += 1
            for k in MAIN:
                a, b = o[k], q[k]
                if k == "T3" and a in (OK, NG):          # ドル円の仲値の向きそのものの列: 逆にすると ○ と × が入れ替わるのが正しい
                    t3 += 1; a = OK if a == NG else NG
                if a != b and not (k in ("T8", "T9") and a != "" and b != "" and abs(a - b) <= .0015): bad.setdefault(k, []).append((x["id"], o[k], q[k]))
    print("鏡: 軸", groups[start:start + count], "(全部の軸", len(groups), "つ) 場面", n, "列", len(MAIN), "違い", {k: len(v) for k, v in bad.items()} or 0,
          f"(T3 は ○×{t3}行が入れ替わる事を確かめた)")
    for k, v in bad.items(): print(" ", k, v[:3])
    return sum(map(len, bad.values()))


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else "build"
    if cmd == "test":
        import step_ix_tf_check
        bad = step_ix_tf_check.hand() + step_ix_tf_check.cut()
    HOL = holidays(sys.argv[sys.argv.index("--hol") + 1] if "--hol" in sys.argv else None)
    M, rate = inputs(); bars = load_bars(); W, S = news()
    if cmd == "mirror": mirror_check(M, rate, bars, HOL, W, S, *map(int, sys.argv[2:4])); sys.exit()
    if cmd == "test":
        bad += mirror_check(M, rate, bars, HOL, W, S); print("test の違い", bad); sys.exit(1 if bad else 0)
    B = Bars(bars)
    O = with_prev(pd.DataFrame([row(x, B, HOL, W, S, rate) for x in M.to_dict("records")]))
    OUT.write_bytes(gzip.compress((HEAD + O.to_csv(index=False)).encode(), mtime=0))
    for k in MAIN:
        if k in ("T7", "T8", "T9"):
            v = pd.to_numeric(O[k], errors="coerce"); print(k, "数", v.notna().sum(), "空", v.isna().sum(), [round(float(q), 3) for q in v.quantile([0, .25, .5, .75, 1])], O.get(k + "_理由", pd.Series(dtype=str)).value_counts().to_dict())
        else: print(k, O[k].value_counts().to_dict())
