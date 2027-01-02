"""実験。観測専用 / 売買未使用。手順IX(T・F)の確かめ。勝ち負けは読まない。
cut : 入る時刻より後に始まった 1 分足を全部消して作り直し、60 行で表と違いを数える。
hand: 番号ごとに 3 場面(直した行が有ればそこから。買いと売りの両方)、生の足(csv)と元の表を別の書き方で数え直して表と比べる(step_ix_tf の関数は使わない)。
      祝日は表 step_ix_tf_holidays(内閣府・gov.uk の写し)を読む。「分からない」の行も手で出す。
nice -n 19 python3 -B step_ix_tf_check.py cut | hand"""
import csv
import datetime as dt
import gzip
import json
import random
import statistics
import sys
from pathlib import Path
from zoneinfo import ZoneInfo
sys.dont_write_bytecode = True
import pandas as pd

CODE = Path(__file__).resolve().parent; TAB = CODE.parent / "tables"; ROOT = CODE.parents[2]
O = pd.read_csv(TAB / "step_ix_tf.csv.gz", comment="#", dtype=str, keep_default_na=False).set_index("id")
H = dt.timedelta(hours=1); M = dt.timedelta(minutes=1); DAY = dt.timedelta(days=1)
U = ZoneInfo("UTC")
LAST20 = set(next(l for l in (Path(__file__).resolve().parents[1] / "FINAL20B.md").read_text(encoding="utf-8").splitlines() if l.startswith("- 20 場面:")).split(":", 1)[1].split())
assert len(LAST20) == 20, "最後に見る 20 場面が読めない"


def cut():
    sys.path.insert(0, str(CODE)); import step_ix_tf as S
    HOL = S.holidays(); Mn, rate = S.inputs(); m = S.load_bars(); W, sur = S.news()
    rows = random.Random(20270102).sample(Mn.to_dict("records"), 60); diff = []
    for x in rows:
        T = pd.Timestamp(x["入る時刻_utc"][:16]); part = m[m.index < T]; assert part.index.max() < T
        o = S.row(x, S.Bars(part), HOL, W, sur, rate)
        new = pd.read_csv(__import__("io").StringIO(pd.DataFrame([o]).to_csv(index=False)), dtype=str, keep_default_na=False).iloc[0]
        for k in new.index.drop("id"):
            a, b = O.at[x["id"], k], new[k]
            if a != b:
                try:
                    if abs(float(a) - float(b)) < 1e-9: continue
                except ValueError: pass
                diff.append((x["id"], k, a, b))
    print("後の足を消す: 場面", len(rows), "列", len(new), "違い", len(diff)); print(diff[:10] if diff else "")
    return len(diff)


def bars():
    out = []
    for y in (2022, 2023, 2024):
        with gzip.open(ROOT / f"data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz", "rt", encoding="utf-8-sig") as f:
            r = csv.reader(f); head = next(r); ih, il, ic = (head.index(k) for k in ("BidHigh", "BidLow", "BidClose"))
            for q in r:
                s = q[0]
                if s[6:10] + s[0:2] >= "202402": break
                out.append((dt.datetime(int(s[6:10]), int(s[0:2]), int(s[3:5]), int(s[11:13]), int(s[14:16])), float(q[ih]), float(q[il]), float(q[ic])))
    out.sort(); return out


def hand():
    import bisect
    B = bars(); times = [b[0] for b in B]
    def between(a, b): return B[bisect.bisect_left(times, a):bisect.bisect_left(times, b)]
    main = {r["id"]: r for r in csv.DictReader(l for l in gzip.open(TAB / "step_dw7_main.csv.gz", "rt") if not l.startswith("#")) if r["組_合わせ"] == "主"}
    ev = list(csv.DictReader(open(ROOT / "research_pdca/funda_data/data/k02_k03_events.csv")))
    ns = list(csv.DictReader(open(ROOT / "research_pdca/news_surprise/data/events.csv")))
    ff = list(csv.DictReader(l for l in gzip.open(TAB / "step_cx2a_fomc_times.csv", "rt") if not l.startswith("#"))) if (TAB / "step_cx2a_fomc_times.csv").suffix == ".gz" else list(csv.DictReader(l for l in open(TAB / "step_cx2a_fomc_times.csv") if not l.startswith("#")))
    k47 = {r["id"]: r for r in csv.DictReader(l for l in gzip.open(TAB / "step_k47_facts.csv.gz", "rt") if not l.startswith("#"))}
    hol = list(csv.DictReader(l for l in gzip.open(TAB / "step_ix_tf_holidays.csv.gz", "rt") if not l.startswith("#")))
    uk = {e["date"] for e in hol if e["country"] == "UK"}; jp = {e["date"] for e in hol if e["country"] == "JP"}
    HA, HB = dt.datetime(2023, 6, 30, 20, 58), dt.datetime(2023, 7, 9, 21, 16)
    touch = lambda t0, t1: t0 < HB and t1 > HA + M
    # 米国の祝日(手で書き出した 2022〜2024。5 U.S.C. 6103 の決まり)
    us = set("2022-01-17 2022-02-21 2022-05-30 2022-06-20 2022-07-04 2022-09-05 2022-10-10 2022-11-11 2022-11-24 2022-12-26 2023-01-02 2023-01-16 2023-02-20 2023-05-29 2023-06-19 2023-07-04 2023-09-04 2023-10-09 2023-11-10 2023-11-23 2023-12-25 2024-01-01 2024-01-15".split())
    def z(d, hm, tz): return dt.datetime.strptime(d + " " + hm, "%Y-%m-%d %H:%M").replace(tzinfo=ZoneInfo(tz)).astimezone(U).replace(tzinfo=None)
    def to(T, tz): return T.replace(tzinfo=U).astimezone(ZoneInfo(tz)).replace(tzinfo=None)
    ann, conf, boj = [], [], []
    for e in ev:
        if e["group"] == "named_in_K02" and "2022-02-01" <= e["date_local"] <= "2024-02-01":
            ann.append((dt.datetime.strptime(e["event_utc"][:16], "%Y-%m-%d %H:%M"), e["type"]))
            if e["type"] == "BOJ": boj.append((ann[-1][0], z(e["date_local"], "12:00", "Asia/Tokyo")))
            if e["type"] == "BOJ": conf.append(z(e["date_local"], "15:30", "Asia/Tokyo"))
            if e["type"] == "ECB": conf.append(z(e["date_local"], "14:30" if e["date_local"] < "2022-07-01" else "14:45", "Europe/Berlin"))
    for e in ff: conf.append(z(e["date_local"], e["time_local"], e["tz"]))
    sur = {}
    for e in ns:
        if e["kind"] in ("ISMm", "ISMs"): ann.append((z(e["date"], e["ny_time"], "America/New_York"), e["kind"]))
        if e["series"] in ("cpi_mm", "core_mm", "cpi_yy", "nfp", "unemp", "ism_m", "ism_s"):
            d = float(e["actual"]) - float(e["forecast"]); s = 0 if abs(d) < 1e-6 else (1 if d > 0 else -1)
            k = (z(e["date"], e["ny_time"], "America/New_York"), {"jobs": "NFP"}.get(e["kind"], e["kind"]))
            sur[k] = sur.get(k, 0) + (-s if e["series"] == "unemp" else s)
    ann = sorted(set(ann))
    US = {"CPI", "PCE", "NFP", "GDP_advance", "GDP_second", "GDP_third", "ISMm", "ISMs"}

    def answer(i, col):
        x = main[i]; T = dt.datetime.strptime(x["入る時刻_utc"][:16], "%Y-%m-%dT%H:%M"); sg = 1 if x["向き"] == "買い" else -1
        J, L, N = to(T, "Asia/Tokyo"), to(T, "Europe/London"), to(T, "America/New_York"); tp, ent = float(x["利確"]), float(x["入る値段"])
        d = lambda v: v.strftime("%Y-%m-%d")
        if col == "T1": return next(n for a, b, n in ((9, 15, "東京"), (15, 21, "欧州"), (21, 24, "米国"), (0, 3, "米国"), (3, 9, "そのほか")) if a <= J.hour < b)
        if col == "T2": return "月火水木金土日"[J.weekday()]
        if col == "T3":
            days = set()
            last = (J.replace(day=28) + 4 * DAY).replace(day=1) - DAY
            for k in (5, 10, 15, 20, 25, last.day):
                m = J.replace(day=k)
                while m.weekday() > 4 or d(m) in jp: m -= DAY
                days.add(d(m))
            if d(J) not in days or not "08:00" <= J.strftime("%H:%M") < "11:00": return "対象外"
            return "○" if (x["向き"] == "買い") == (J.strftime("%H:%M") < "09:55") else "×"
        if col == "T4":
            nxt = L + DAY
            while nxt.weekday() > 4 or d(nxt) in uk: nxt += DAY
            a = nxt.month != L.month and L.weekday() < 5 and d(L) not in uk
            return str(int(a) + int("15:00" <= L.strftime("%H:%M") <= "17:00"))
        if col == "T5": return "有" if d(J) in jp or d(N) in us or d(L) in uk or J.strftime("%m-%d") >= "12-24" or J.strftime("%m-%d") <= "01-03" else "無"
        sched = dict(boj)
        starts = [sched[a] if n == "BOJ" else a for a, n in ann] + conf
        if col == "T6": return "有" if min(a for a in starts if a >= T) - T <= 6 * H else "無"
        if col == "T7":
            # その週の最後の足(金曜の引け)を生の足から探す
            k = bisect.bisect_left(times, T)
            while k + 1 < len(B) and times[k + 1] - times[k] < 24 * H: k += 1
            return round((times[k] + M - T).total_seconds() / 3600, 2)
        if col == "T8":
            tod = T - dt.datetime(T.year, T.month, T.day); v = []; day = dt.datetime(T.year, T.month, T.day)
            while len(v) < 20:
                day -= DAY
                w = between(day + tod, day + tod + 4 * H)
                if day.weekday() < 5 and len(w) >= 120: v.append((max(q[1] for q in w) - min(q[2] for q in w)) * 100); old_ = day + tod
            if touch(old_, T): return "分からない"
            return round(round(abs(tp - ent) * 100, 1) / statistics.median(v), 3)
        if col == "T9":
            def label(t):
                q = (t + 2 * H).date()
                while q.weekday() > 4: q += DAY
                return q
            today = label(T); days = {}
            for q in between(dt.datetime(2022, 1, 1), T + 3 * DAY):
                k = label(q[0])
                if k >= today: break
                a = days.get(k)
                days[k] = [q[1], q[2], q[3], q[0]] if a is None else [max(a[0], q[1]), min(a[1], q[2]), q[3], a[3]]
            atr = pc = None
            for k in sorted(days):
                hi, lo, cl, _ = days[k]; tr = hi - lo if pc is None else max(hi - lo, abs(hi - pc), abs(lo - pc)); pc = cl
                atr = tr if atr is None else atr + (tr - atr) / 14
            w = [q for q in between(T - 4 * DAY, T) if label(q[0]) == today]
            if not w: return "今日の足がまだ無い"
            k14 = sorted(days)[-14]                                   # 直し 3 の 28: 窓の始まりは 14 日目。月曜は土曜 0 時、ほかは前の日の 22:00
            s14 = dt.datetime(k14.year, k14.month, k14.day) - (2 * DAY if k14.weekday() == 0 else 2 * H)
            if touch(s14, T): return "分からない"
            return round((max(max(q[1] for q in w), tp) - min(min(q[2] for q in w), tp)) / atr, 3)
        if col == "F1":
            c = [(a, n) for a, n in ann if n in US and T - 24 * H <= a < T]
            if not c: return "対象外"
            a = max(c)[0]; s = [sur[(a, n)] for t, n in c if t == a and (a, n) in sur]
            if not s: return "分からない"
            v = sum(s); return "対象外" if v == 0 else "○" if (v > 0) == (sg > 0) else "×"
        if col in ("F2", "F4"):
            c = [a for a, n in ann if T - (24 if col == "F2" else 6) * H <= a < T]
            if not c or T < max(c) + 30 * M: return "対象外"
            a = max(c)
            if touch(a - 5 * M, a + 30 * M if col == "F2" else T): return "分からない"
            p0 = between(a - 6 * M, a)[-1][3]; w = between(a, a + 30 * M); p30 = w[-1][3]
            if round(p30 - p0, 5) == 0: return "対象外"
            up = p30 > p0
            if col == "F2": return "○" if up == (sg > 0) else "×"
            now = between(T - 6 * M, T)[-1][3]
            if (now > max(q[1] for q in w)) if up else (now < min(q[2] for q in w)): return "走ったまま"
            if (now < p0) if up else (now > p0): return "戻った"
            return "中"
        if col == "F3": return {"味方": "○", "逆": "×"}.get(k47[i]["K01_金利"], "分からない")

    rng = random.Random(7); bad = 0; n = 0
    for col in [f"T{i}" for i in range(1, 10)] + [f"F{i}" for i in range(1, 5)]:
        v = O[col]
        unk = v[(v == "分からない") | ((v == "") & (O.get(col + "_理由", v) != "今日の足がまだ無い"))] if col in ("T8", "T9", "F2", "F4", "F3", "F1") else v.iloc[0:0]
        val = v[~v.index.isin(unk.index) & (v != "")]
        ids = []

        def add(pool):
            pool = [i for i in pool if i not in ids and i not in LAST20]
            if not pool: return
            have = {main[i]["向き"] for i in ids}; other = [i for i in pool if main[i]["向き"] not in have]
            ids.append(rng.choice(other or pool))
        if col + "_前" in O.columns:                                   # 直した行から 2 つ(値の有る物)
            ch = list(O.index[(O[col] != O[col + "_前"]) & O.index.isin(val.index)]); add(ch); add(ch)
        if col in ("T8", "T9"): add(list(unk.index))                    # 穴で分からない行を 1 つ
        elif val.nunique() <= 5:                                        # 少ない方の値を先に
            for g in sorted(val.unique(), key=lambda g: (g in ("対象外", "無", "0"), g))[:3]: add(list(val[val == g].index))
        while len(ids) < 3: add(list(val.index))
        if len({main[i]["向き"] for i in ids}) < 2: add(list(val.index))
        if col == "T9":                                                # 直し 2 で直した行(全部)と、入る時刻がちょうど 22:00 の行
            if col + "_前2" in O.columns: ids += [i for i in O.index[O[col] != O[col + "_前2"]] if i not in ids and i not in LAST20]
            if col + "_前3" in O.columns: ids += [i for i in O.index[O[col] != O[col + "_前3"]] if i not in ids and i not in LAST20]
            ids += [i for i in O.index[O["入る時刻_utc"].str[11:16] == "22:00"] if i not in ids and i not in LAST20]
        for i in ids:
            a, b = answer(i, col), O.at[i, col]
            if b == "" and col == "T9" and O.at[i, "T9_理由"] == "今日の足がまだ無い": b = "今日の足がまだ無い"
            elif b == "" and col in ("T8", "T9"): b = "分からない"
            if a in ("分からない", "今日の足がまだ無い") or b in ("分からない", "今日の足がまだ無い"): same = str(a) == b
            else: same = abs(float(a) - float(b)) <= (0.04 if col == "T7" else 0.0015) if col in ("T7", "T8", "T9") else str(a) == b
            bad += not same; n += 1
            print(col, i, main[i]["向き"], O.at[i, "入る時刻_utc"][:16], "手", a, "表", b, "" if same else "違う")
    print("手の答え: 違い", bad, "/", n)
    return bad


if __name__ == "__main__":
    {"cut": cut, "hand": hand}[sys.argv[1]]()
