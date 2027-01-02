"""実験。観測専用 / 売買未使用。手順WD3: 理由の文の「無い」を、文を作った表とは別の元(予定表・足の配列)から数え直す。表は書かない。勝ち負けは読まない。
入る時刻より後の足は使わない。cwd=code で: python3 -B - < step_wd3_none_check.py [K03 K14 K41 K09 K40]"""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path.cwd().parent


def L(n, f):
    s = importlib.util.spec_from_file_location(n, HERE / "code" / f); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


FR = L("wd3_fr6", "step_fr6_cols.py")
E = FR.env(); d = E["C"]["d"]; np, pd = FR.np, FR.pd
TAB = HERE / "tables"; rd = lambda n: pd.read_csv(TAB / f"{n}.csv.gz", dtype=str, keep_default_na=False, comment="#")
W = rd("step_wd_words"); M = rd("step_dw7_main").set_index("id")
sel = lambda k, word: [r for r in W[W.項目 == k].itertuples() if word in r.理由_言葉]
T_ = lambda i: np.datetime64(M.at[i, "入る時刻_utc"][:16], "ns")
SG = lambda i: 1 if M.at[i, "向き"] == "買い" else -1
assert str(d.end["M5"][-1]) < "2024-02-02"


def show(name, rows, bad): print(name, "数え直した", len(rows), "「無い」が成り立たない", len(bad), bad[:5])


def k03():
    ROOT = HERE.parents[1]; utc = lambda day, hm, tz: pd.Timestamp(f"{day} {hm}").tz_localize(tz).tz_convert("UTC").tz_localize(None)
    ev = pd.read_csv(ROOT / "research_pdca/funda_data/data/k02_k03_events.csv", dtype=str, keep_default_na=False)
    ev = ev[(ev.date_local >= "2022-02-01") & (ev.date_local <= "2024-02-01")]
    named = [pd.Timestamp(x[:16]) for x in ev[ev.group == "named_in_K02"].event_utc]
    named += [utc(x.date_local, "15:30", "Asia/Tokyo") for x in ev[(ev.type == "BOJ") & (ev.group == "named_in_K02")].itertuples()]
    named += [utc(x.date_local, "14:30" if x.date_local < "2022-07-01" else "14:45", "Europe/Berlin") for x in ev[(ev.type == "ECB") & (ev.group == "named_in_K02")].itertuples()]
    n = pd.read_csv(ROOT / "research_pdca/news_surprise/data/events.csv", dtype=str); n = n[(n.date >= "2022-02-01") & (n.date <= "2024-02-01")]
    other = {x: utc(r.date, r.ny_time, "America/New_York") for x, r in enumerate(n.itertuples())}
    fomc = pd.read_csv(TAB / "step_cx2a_fomc_times.csv", comment="#", dtype=str)
    spans = [(utc(x.date_local, x.time_local, x.tz), utc(x.date_local, x.time_end_local, x.tz)) for x in fomc.itertuples()]
    H = pd.Timedelta("60min"); rows = sel("K03", "発表・会見は無い"); bad = []; second = []
    ev2 = np.array([t.value for t in other.values()]); kinds = list(n.kind)
    for r in rows:
        t = pd.Timestamp(M.at[r.id, "入る時刻_utc"][:16])
        if any(abs(t - x) <= H for x in named) or any(a - H <= t <= b + H for a, b in spans): bad.append(r.id)
        near = np.flatnonzero(np.abs(ev2 - t.value) <= H.value)
        if len(near): second.append((r.id, sorted({kinds[j] for j in near})))
    show("K03(名前のある発表と会見)", rows, bad)
    c = {}
    for _i, ks in second:
        for x in ks: c[x] = c.get(x, 0) + 1
    print("   別の予定表(news_surprise の全部の種類)では前後60分に発表がある行", len(second), c)


def k14():
    t = rd("step_fa2_cols").set_index("id"); rows = sel("K14", "まだ破られていない"); bad = []; one = []
    for r in rows:
        i = r.id; tf = t.at[i, "K14_足"]; px = float(t.at[i, "K14_main_値段"]); at = np.datetime64(t.at[i, "K14_main_山谷の足"][:16], "ns")
        end = d.end[tf]; a = int(np.searchsorted(end, at, "right")); b = d.n_at(tf, T_(i)); c = d.arr[tf][3][a:b]
        over = (px - c) if SG(i) > 0 else (c - px)                      # 買い=押し安値を下へ、売り=戻り高値を上へ
        if len(over) and over.max() > 1e-9: bad.append((i, tf, round(100 * float(over.max()), 1)))
        if len(over) and over.max() >= .01 - 1e-9: one.append(i)
    show("K14(場面の足の終値で)", rows, bad); print("   1pip 以上破っている行", len(one))


def k41():
    CK = L("wd3_fdc", "step_fd_check.py"); FR.load_extra(E)
    atrs = {t: E["bars"].tf(t)[1] for t in ("M5", "M15")}; x = rd("step_fr6_cols").set_index("id")
    rows = sel("K41", "名前の付く形が無い"); bad = []
    for r in rows:
        i = r.id; v = x.loc[i]; g = E["k40"].loc[i]
        got = CK.alt_k41(d, atrs, SG(i), v.入る時刻_utc, g["K40_side"], g["足の時刻"], g["足の分足"], v.K24, v.戻りの始まり)
        if got[0] == "○": bad.append((i, got[1]))
    show("K41(別の書き方の形の判定)", rows, bad)


def lines():
    """越えられていない4時間足の山谷(左右5本・600本の中)と日足の山谷(左右5本・800本の中)を、足の配列から直接。-> [(値段, +1山/-1谷)]"""
    def f(tf, T, sg):
        n = d.n_at(tf, T); _, h, l, c = (v[:n] for v in d.arr[tf]); a = max(5, n - (600 if tf == "H4" else 800)); out = []
        for j in range(a, n - 5):
            for s, x in ((1, h), (-1, l)):
                if s * x[j] >= (s * x[j - 5:j + 6]).max() and not (len(c[j + 1:]) and (s * (c[j + 1:] - x[j])).max() >= .01 - 1e-6): out.append((float(x[j]), s))
        return out
    return f


def k09():
    """片側だけの数え直し: 入る直前の5分足の高値〜安値の中に、越えられていない山谷があり、終値が支える側なら「届いていない」は誤り。"""
    f = lines(); rows = sel("K09", "届いていない"); bad = []
    for r in rows:
        i = r.id; T = T_(i); sg = SG(i); n5 = d.n_at("M5", T); _, h, l, c = (v[n5 - 1] for v in d.arr["M5"])
        hit = [(tf, round(v, 3)) for tf in ("H4", "D") for v, _s in f(tf, T, sg) if l <= v <= h and sg * (c - v) >= 0]
        if hit: bad.append((i, hit[:2]))
    show("K09(直前の5分足が線に触れる行。片側だけ)", rows, bad)


def k40():
    """片側だけ: 戻りの足(戻りの始まり〜入る時刻)に、入る向きの包み足(前の足の実体を全部包む・実体が大きい)があれば「反転の足が無い」は誤り。"""
    x = rd("step_fr6_cols").set_index("id"); rows = sel("K40", "反転の足が無い"); bad = []
    o, h, l, c = d.arr["M5"]; end = d.end["M5"]
    for r in rows:
        i = r.id; sg = SG(i); st = x.at[i, "戻りの始まり"]
        if not st: continue
        a = int(np.searchsorted(end, np.datetime64(st[:16], "ns"))); b = d.n_at("M5", T_(i))
        for j in range(a, b):
            if sg * (c[j] - o[j]) > 0 and sg * (c[j - 1] - o[j - 1]) < 0 and sg * (c[j] - o[j - 1]) > 0 and sg * (o[j] - c[j - 1]) < 0: bad.append((i, str(end[j])[:16])); break
    show("K40(戻りの足の包み足。片側だけ)", rows, bad)


for name in sys.argv[1:] or ["k03", "k14", "k41", "k09", "k40"]: globals()[name.lower()]()
