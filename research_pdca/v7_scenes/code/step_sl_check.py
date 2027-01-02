"""実験。観測専用 / 売買未使用。step_sl_k23(決め91)の別の人による作り直し。K23 の文(items_text_line / tr5 / tr6)だけから自分で書いた。
python3 -B step_sl_check.py  (2 分以内。表は書かない。結果は scratchpad/sline/ だけ)。勝ち負けは読まない。"""
import re, sys
from pathlib import Path
sys.dont_write_bytecode = True
import numpy as np, pandas as pd
H = Path(__file__).resolve().parents[1]; TAB = H / "tables"; DATA = H.parents[1] / "data/ohlc"
OUT = Path("/tmp/claude-0/s/297670254253/scratchpad/sline"); OUT.mkdir(parents=True, exist_ok=True)
END = pd.Timestamp("2024-02-01"); E = 1e-9; Z = .03
rd = lambda f: pd.read_csv(TAB / f, comment="#", dtype=str, keep_default_na=False)


def load():
    files = [DATA / f"fxcm_m1_old/USDJPY_m1_{y}.csv.gz" for y in (2019, 2020, 2021)] + [DATA / f"fxcm_m1/USDJPY_m1_{y}.csv.gz" for y in (2022, 2023, 2024)] + [DATA / "fxcm_m1_gapfill/USDJPY_2023_week27.csv.gz"]
    out = []
    for f in files:
        x = pd.read_csv(f, usecols=["DateTime", "BidOpen", "BidHigh", "BidLow", "BidClose"])
        x["t"] = pd.to_datetime(x.pop("DateTime"), format="%m/%d/%Y %H:%M:%S.%f"); out.append(x[x.t < END])
    m = pd.concat(out).drop_duplicates("t").sort_values("t")
    B = {}
    ny = m.t.dt.tz_localize("UTC").dt.tz_convert("America/New_York").dt.tz_localize(None) + pd.Timedelta(hours=7)
    for tf, w in (("M5", "5min"), ("M15", "15min"), ("H1", "1h"), ("H4", "4h"), ("D", "1D")):
        key = (ny if tf in ("H4", "D") else m.t).dt.floor(w)
        g = m.groupby(key.values, sort=True)
        b = pd.DataFrame(dict(h=g.BidHigh.max(), l=g.BidLow.min(), c=g.BidClose.last()))
        end = b.index + pd.Timedelta(w)
        if tf in ("H4", "D"):
            end = (end - pd.Timedelta(hours=7)).tz_localize("America/New_York", ambiguous=True, nonexistent="shift_forward").tz_convert("UTC").tz_localize(None)
        h, l, c = b.h.values, b.l.values, b.c.values; pc = np.r_[c[:1], c[:-1]]
        tr = np.maximum(h, pc) - np.minimum(l, pc)
        end = np.asarray(end, "datetime64[ns]")
        # 値幅(ATR)は今の作りと同じく 2022-02-11 の足から(step_cc_k24 の START)。それより前の足には ATR が無い
        k0 = 0 if tf == "D" else int(np.searchsorted(end, np.datetime64("2022-02-11T00:00", "ns"), "right"))
        a = np.r_[np.full(k0, np.nan), pd.Series(tr[k0:]).ewm(alpha=1 / 14, adjust=False).mean().values]
        if tf in ("M5", "M15"):                      # 5分・15分の足は窓より前を持たない
            h, l, c, a, end = h[k0:], l[k0:], c[k0:], a[k0:], end[k0:]
        B[tf] = dict(end=end, h=h, l=l, c=c, a=a)
    return B


B = load()
nat = lambda tf, T: int(np.searchsorted(B[tf]["end"], T, "right"))
LOOK = dict(H4=60, H1=240, M15=960); SIX = dict(H4=2, H1=6, M15=24); TWO = dict(H4=0, H1=2, M15=8)


def cond1(tf, px, T):
    up = "D" if tf == "H4" else "H4"; n = nat(up, T); m = 800 if up == "D" else 600
    h, l = B[up]["h"][max(0, n - m):n], B[up]["l"][max(0, n - m):n]
    A = B["H4"]["a"][nat("H4", T) - 1]
    mh = pd.Series(h).rolling(11, center=True).max().values; ml = pd.Series(l).rolling(11, center=True).min().values
    P = np.r_[h[h >= mh], l[l <= ml]]
    return bool((np.abs(P - px) <= .25 * A + E).any())


def four(tf, px, T, line_t, atf):
    """-> (c1,c2,c3,c4)。line_t=今の抜けの時刻(無ければ None)。atf=固まりをまとめる値幅の足。"""
    b = B[tf]; h, l, c, a = b["h"], b["l"], b["c"], b["a"]; n = nat(tf, T)
    to = n if line_t is None else min(n, nat(tf, line_t - np.timedelta64(5, "m")))
    w0 = max(0, n - LOOK[tf]); lo, hi = px - Z, px + Z
    out_of = lambda i: 1 if c[i] - px > Z else -1 if c[i] - px < -Z else 0          # 固まりの前後と抜けの回数: (終値-px) を小数のまま
    edge = lambda i: 1 if c[i] > hi else -1 if c[i] < lo else 0                      # 触れの始まり: px±3pips と比べる
    # 触れ
    touch = []; k = w0
    while k < n:
        s = edge(k - 1) if k >= 1 and not np.isnan(a[k]) else 0
        if s == 0 or not (l[k] <= hi + E and h[k] >= lo - E): k += 1; continue
        fin = None
        for j in range(k, min(n, k + 6)):
            if s * (c[j] - px) >= a[j] - E and s * (c[j] - px) > Z: touch.append(k); fin = j; break
            if -s * (c[j] - px) > Z: fin = j; break
        k = fin + 1 if fin is not None else k + 6
    touch = [t for t in touch if t < to]
    cl = []
    for t in touch:
        if not cl or t - cl[-1][0] > SIX[tf]: cl.append([t])
        else: cl[-1].append(t)
    keep = []
    for q, g in enumerate(cl):
        first, last = g[0], g[-1]
        front = range(first - 1, (cl[q - 1][-1] if q else w0 - LOOK[tf] - 1), -1)
        back = range(last + 1, cl[q + 1][0] if q + 1 < len(cl) else n)

        def side(rng):
            s0, d, opp = 0, 0.0, False
            for i in rng:
                s = out_of(i)
                if s0 == 0: s0 = s
                elif s == -s0: opp = True; break
                if s0: d = max(d, abs(c[i] - px))
            return s0, d, opp
        fs, fd, _ = side(front); bs, bd, bopp = side(back); need = .5 * a[first] - E
        if fs and bs == -fs: continue
        if not fs or fd < need: continue
        if bs == fs and bd >= need:
            # 一瞬のひげ
            if len(g) == 1:
                f = first
                reach = (lambda i: l[i] <= hi + E) if fs > 0 else (lambda i: h[i] >= lo - E)
                over = (px - l[f]) if fs > 0 else (h[f] - px)
                if out_of(f) == fs and not reach(f - 1) and not (f + 1 < n and reach(f + 1)) and over > a[f - 1] + E: continue
            keep.append((first, last))
    ab = B[atf]; groups = 0; prev = None
    for first, last in keep:
        if prev is None: groups = 1
        else:
            A = ab["a"][nat(atf, b["end"][prev[0]]) - 1]
            seg = c[prev[1] + 1:first]
            if (np.abs(seg - px) >= 2 * A - E).any(): groups += 1
        prev = (first, last)
    c3 = abs(px - round(px)) <= .20 + E
    cnt = 0; last_cnt = None; ps = 0
    for i in range(w0, to):
        s = out_of(i)
        if s == 0: continue
        if ps and s != ps:
            if last_cnt is None or i - last_cnt > TWO[tf]: cnt += 1; last_cnt = i
        ps = s
    return (cond1(tf, px, T), groups >= 3, bool(c3), cnt < 3)


mk = lambda t: "".join("○" if v else "×" for v in t)
S = rd("step_sl_k23.csv.gz").set_index("id"); O = rd("step_tr5_k23.csv.gz").set_index("id")
M = rd("step_dw7_main.csv.gz").set_index("id"); EE = rd("step_ee_line.csv.gz").set_index("id")
BS = rd("step_bs_line.csv.gz").set_index("id"); FR = rd("step_fr5_brk.csv.gz").set_index("id")
K27 = rd("step_dn5_k27b.csv.gz").set_index("id")
assert list(S.index) == list(M.index) and (M["入る時刻_utc"] < "2024-02-01").all()
PART = re.compile(r"(H1|H4) ([\d.]+)〜([\d.]+) 抜け\S+ 条件([○×]{4}) 近い=([○×])")
diff = []; cnt = dict(e2=0, line=0, band=0, brk=0, nobrk=0)


def brk_start(i, px, sg, typ, tf, T):
    """抜けの始まり(自分で): K27 の抜けた足から、帯より深く戻った最後の足の後で最初に線の外で閉じた 5分足の終わり。"""
    atf = "M5" if typ == "4" else tf; w = max(.25 * B[atf]["a"][nat(atf, T) - 1], .01)
    e, c = B["M5"]["end"], B["M5"]["c"]; j = int(np.searchsorted(e, np.datetime64(K27.at[i, "抜けた足"], "ns"))); k = j
    while k - 1 >= 0 and not sg * (c[k - 1] - px) < -w - E: k -= 1
    return e[next((q for q in range(k, j + 1) if sg * (c[q] - px) > E), j)]


for i in S.index:
    r = M.loc[i]; s = S.loc[i]
    if r["形"] != "e2":
        for col in ("K23", "K23_理由", "場面の線_値段", "場面の線_条件数", "K23_役割の帯_全部"):
            if s[col] != O.at[i, col]: diff.append((i, "c " + col, s[col], O.at[i, col]))
        continue
    cnt["e2"] += 1
    T = np.datetime64(r["入る時刻_utc"][:16], "ns"); ent = float(r["入る値段"]); sg = 1 if r["向き"] == "買い" else -1
    b = BS.loc[i]; typ = b.line_type; kind = EE.at[i, "種類"] if i in EE.index else "斜め"
    assert (typ == "1") == (kind == "斜め"), (i, typ, kind)
    tf = b.line_tf if b.line_tf in ("H4", "H1", "M15") else "M15"
    an = None
    if typ != "1":
        px = float(EE.at[i, "値段1"]); cnt["line"] += 1
        t_fr = np.datetime64(FR.at[i, "抜けの始まり"], "ns")
        t_me = brk_start(i, px, sg, typ, b.line_tf, T)
        if t_me != t_fr: diff.append((i, "抜けの始まり(表fr5と自分)", str(t_me)[:16], str(t_fr)[:16])); cnt["brk"] += 1
        if abs(px - float(FR.at[i, "始まりの足の線の値"])) > .0006: diff.append((i, "線の値 fr5とee", px, FR.at[i, "始まりの足の線の値"]))
        v = four(tf, px, T, t_fr, tf); an = sum(v)
        got = (s["場面の線_値段"], s["場面の線_足"], "".join(s[f"場面の線_条件{k}"] for k in range(1, 5)), s["場面の線_条件数"])
        if not got[0] or abs(float(got[0]) - px) > .0006 or got[1] != tf or got[2] != mk(v) or got[3] != str(an):
            diff.append((i, "場面の線", f"{px} {tf} {mk(v)} {an}", got))
    elif any(s[c] for c in ("場面の線_値段", "場面の線_足", "場面の線_条件1", "場面の線_条件数")):
        diff.append((i, "斜めに水平の線が残る", "", s["場面の線_値段"]))
    A1 = B["H1"]["a"][nat("H1", T) - 1]; near_any = False; full = False
    parts = [p for p in s["K23_役割の帯_全部"].split(" / ") if p]
    old = [PART.match(p).groups()[:3] for p in O.at[i, "K23_役割の帯_全部"].split(" / ") if p]
    if [PART.match(p).groups()[:3] for p in parts] != old: diff.append((i, "帯の一覧が前と違う", old, parts))
    for p in parts:
        btf, blo, bhi, conds, nr = PART.match(p).groups(); blo, bhi = float(blo), float(bhi)
        # 今の値段の近い・4条件
        v = four(btf, round((blo + bhi) / 2, 4), T, None, tf if typ != "1" else btf); cnt["band"] += 1
        near = max(blo - ent, ent - bhi, 0) <= A1 + E
        near_any |= near; full |= near and all(v)
        if mk(v) != conds or ("○" if near else "×") != nr: diff.append((i, "帯", f"{btf} {blo} {mk(v)} {near}", f"{conds} {nr}"))
    ans = "対象外" if an is None and not near_any else "○" if an == 4 or full else "×"
    if ans != s["K23"]: diff.append((i, "K23", ans, s["K23"]))

# 理由の文の値段との照らし
I = rd("step_ck_items3.csv.gz").set_index("id")
res = dict(首=0, 首_k24=0, 首_k43=0, 首_k24無=0, 首_k43無=0, 水平=0, 水平_k24=0, 斜め=0, 斜め_残り=0)
for i in S.index:
    if M.at[i, "形"] != "e2": continue
    typ = BS.at[i, "line_type"]; s = S.loc[i]
    if typ == "1":
        res["斜め"] += 1
        res["斜め_残り"] += bool(s["場面の線_値段"] or s["場面の線_条件数"] or "場面の線 1" in s["K23_理由"]); continue
    key = "首" if typ in "23" else "水平"; res[key] += 1
    for col, name in (("K24_理由", "k24"), ("K43_理由", "k43")):
        nums = [float(x) for x in re.findall(r"(?<![\d.])1[1-5]\d\.\d{3}", I.at[i, col])]
        if key == "首":
            if not nums: res[f"首_{name}無"] += 1
            elif abs(nums[0] - float(s["場面の線_値段"])) > .0006: diff.append((i, f"首の値段と{col}", s["場面の線_値段"], nums[0]))
            else: res[f"首_{name}"] += 1
        elif name == "k24" and nums:
            if abs(nums[0] - float(s["場面の線_値段"])) > .0006: diff.append((i, "水平の値段とK24", s["場面の線_値段"], nums[0]))
            else: res["水平_k24"] += 1

# 波及の照らし
R = rd("step_sl_ripple.csv")
def brk(T, i):
    f = lambda c: T.at[i, c]
    cols = ["場面の線_値段"] + [f"場面の線_条件{k}" for k in range(1, 5)] + ["場面の線_条件数", "役割の帯_下", "役割の帯_上", "役割の帯_条件数", "役割の帯_近い"]
    return " ".join(f"{c}={f(c)}" for c in cols)
want = {(i, "K23") for i in S.index if S.at[i, "K23"] != O.at[i, "K23"]} | {(i, "K23_内訳") for i in S.index if brk(S, i) != brk(O, i)}
have = set(zip(R.id, R["項目"]))
for x in sorted(want - have): diff.append((x[0], "波及に無い", x[1], ""))
for x in sorted(have - want): diff.append((x[0], "波及の余り", x[1], ""))
for i, item, a0, a1, why in R.itertuples(index=False):
    if item == "K23":
        if (a0, a1, why) != (O.at[i, "K23"], S.at[i, "K23"], S.at[i, "K23_理由"]): diff.append((i, "波及の行", a0 + ">" + a1, ""))
        if I.at[i, "K23"] != a0: diff.append((i, "波及の前がつないだ表と違う", I.at[i, "K23"], a0))
    elif item == "K23_内訳":
        if (a0, a1) != (brk(O, i), brk(S, i)): diff.append((i, "波及の内訳の行", a0, a1))
main = S["組_合わせ"] == "主"
print("数", cnt, res)
print("K23替わり 全部", len(want), "主", sum(main[i] for i, _ in want), pd.Series([f"{O.at[i,'K23']}>{S.at[i,'K23']}" for i, _ in want]).value_counts().to_dict(), "波及", len(R), R["項目"].unique().tolist())
print("主K23○", sum((O.K23 == "○") & main), "->", sum((S.K23 == "○") & main), "前のK23とつないだ表の差", sum(I.K23 != O.K23.reindex(I.index)))
D = pd.DataFrame(diff, columns=["id", "何", "自分", "表"]); D.to_csv(OUT / "diff.csv", index=False)
print("違い", len(D), D["何"].value_counts().to_dict())
print(D.groupby("何").head(4).to_string())
