"""手順FT3:王道を 1 回数えた後に「どれが効いたと言えるか」を出す(決まりは PREREG_ROYAL1.md の追記 19・20・25)。
追記 25:傾きの確率は「週でまとめた正規」と「4 週でまとめた t(自由度 = まとまりの数 − 1)」の大きい方、幅は広い方。
週が 20 に足りないか、どちらかの年が 30 回に足りなければ出さない。数えた時の表の指紋(ROYAL1_RESULT.json)が違えば止まる。
一番目 = ○ の数の傾き、二番目 = 資料の段階ごとの ○ の数の傾き(Holm)、三番目 = 1 項目ずつ(step_ed_report.item_compare をそのまま)。必要な数も出す。
判定は主の降り方 xA の「主」の組だけ。三角だけの主は傾きを出さない。xB・xC・xD は 1 回ずつの表(tables/ROYAL1_TRADES_xB.csv.gz など)がある時だけ並べる。
使い方:python -B step_ft_judge.py --許し <言葉>(本物。ROYAL1_RESULT.json が要る)/ --試し hand|null|five(作り物だけ。先に step_ft_power.py load)"""
import argparse, hashlib, importlib.util, io, json, sys, tempfile, types
from pathlib import Path
import numpy as np, pandas as pd
from math import erfc, ceil
from scipy.stats import t as student

FOLDER = Path(__file__).resolve().parents[1]; ROOT = FOLDER.parents[1]; TAB = FOLDER / "tables"
PASSWORD = "王道を1回数えた後"
STOP4 = ("K03", "K05", "K06", "K08"); EXEMPT = ("K59",)
START, MID, END = (pd.Timestamp(x) for x in ("2022-02-11", "2023-02-01", "2024-02-01"))
YES, NOTYET, SHORT = "効いたと言える", "まだ言えない", "回数が足りず決められない"
BAD = "○ が多いほど悪い(×の方が良い)"       # 2 つの年とも悪い向き + (割り増し後)5%
Z90 = 1.6449
BLOCK0 = START - pd.Timedelta(days=START.weekday())      # 2022-02-07(月)。ここから 28 日ずつが 4 週のまとまり
BLOCK_DAYS = 28
MIN_WEEKS, MIN_YEAR = 20, 30                             # 追記 25(20 は AI の決め)
PRINTED = ("step_ck_items3.csv.gz", "ROYAL1_TRADES.csv.gz")      # royal_count が指紋を書く 2 つ


def steps():
    c = pd.read_csv(FOLDER.parent / "materials" / "CORE.csv", dtype=str, keep_default_na=False)
    return dict(zip(c.iloc[:, 0], c.iloc[:, 1]))


def report_module():
    """本物の数え(royal_count)が使うのと同じ step_ed_report。読み込むと study_gate が先に走る。"""
    sp = importlib.util.spec_from_file_location("ftj_rep", FOLDER / "code" / "step_ed_report.py"); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


def join(T, trades):
    """45 項目の表と 1 回ずつの結果。-> (主と重ねの行, 項目の列)"""
    cols = sorted(c for c in T.columns if len(c) == 3 and c[0] == "K" and c[1:].isdigit() and c not in EXEMPT)
    need = ["id", "向き", "入る時刻", "理由", "入る値段", "出た値段", "損切り", "組", "三角だけの主"]
    lack = [c for c in need if c not in trades.columns] + ([] if "数える組" in T.columns else ["数える組"])
    if lack: sys.exit(f"止まる: 列が無い {lack}")
    if T.id.duplicated().any() or trades.id.duplicated().any() or not set(trades.id) <= set(T.id): sys.exit("止まる: id が重なる、または 45 項目の表に無い回がある")
    q = trades[need].merge(T[["id", "数える組"] + cols], on="id", how="left")
    if (q["組"] != q["数える組"]).any(): sys.exit("止まる: 組が 45 項目の表と違う")
    bad = {c: sorted(set(q[c]) - {"○", "×", "まだ", "分からない", "対象外"}) for c in cols}; bad = {c: v for c, v in bad.items() if v}
    if bad: sys.exit(f"止まる: 決まりに無い答え(空も) {bad}")
    q["t_in"] = pd.to_datetime(q["入る時刻"])
    if ((q.t_in < START) | (q.t_in >= END)).any(): sys.exit("止まる: 期間の外の回がある")
    q["done"] = q["理由"] != "まだ"; sg = np.where(q["向き"] == "買い", 1, -1)
    e, s = q["入る値段"].astype(float), q["損切り"].astype(float); out = pd.to_numeric(q["出た値段"].where(q.done, None)).astype(float)
    q["pips"] = (100 * sg * (out - e)).round(4); q["R"] = q["pips"] / (100 * sg * (e - s))
    return q.sort_values(["t_in", "id"]).reset_index(drop=True), cols


def weeks(z):
    d = z.t_in.values.astype("datetime64[D]").astype(int); return np.unique((d + 3) // 7, return_inverse=True)[1]


def blocks(z):
    d = z.t_in.values.astype("datetime64[D]"); return np.unique((d - np.datetime64(BLOCK0.date())).astype(int) // BLOCK_DAYS, return_inverse=True)[1]


def beta(R, n):
    """傾きだけ(年ごとの向きを見る)。n がそろっている時は None"""
    if len(R) < 3 or np.ptp(n) == 0: return None
    x = n - n.mean(); return float(R @ x / (x @ x))


def slope(R, n, w, m):
    """平均 R を n で見る直線。w = 週、m = 4 週のまとまり。確率は 2 つの大きい方、幅(90%)は広い方。週が MIN_WEEKS に足りない時と、n がそろっている時は None"""
    b = beta(R, n)
    if b is None or len(np.unique(w)) < MIN_WEEKS or len(np.unique(m)) < 2: return None
    x = n - n.mean(); res = R - R.mean() - b * x
    def se(g): return float(np.sqrt((np.bincount(g, res * x) ** 2).sum()) / (x @ x))
    def p(s, tail): return float(tail(abs(b) / s)) if s > 1e-12 else (0.0 if abs(b) > 1e-12 else 1.0)
    sw, s4, df = se(w), se(m), len(np.unique(m)) - 1
    pw = p(sw, lambda z: erfc(z / np.sqrt(2))); p4 = p(s4, lambda z: 2 * student.sf(z, df))
    half = max(Z90 * sw, float(student.ppf(.95, df)) * s4)      # どちらも b が中心なので、広い方 = 半分の幅が大きい方
    return dict(b=b, a=float(R.mean() - b * n.mean()), se週=sw, se4週=s4, p週=pw, p4週=p4, p=max(pw, p4), lo=b - half, hi=b + half)


def holm(p):
    order = np.argsort(p, kind="stable"); out = np.empty(len(p)); run = 0.0
    for k, i in enumerate(order): run = max(run, (len(p) - k) * p[i]); out[i] = min(1.0, run)
    return out


def slope_row(z, items, name, order):
    n = (z[items] == "○").sum(axis=1).values.astype(float); R = z.R.values
    ys = [((z.t_in >= a) & (z.t_in < b)).values for a, b in ((START, MID), (MID, END))]
    got = slope(R, n, weeks(z), blocks(z)); yy = [beta(R[m], n[m]) for m in ys]
    row = dict(順番=order, 名前=name, 項目=" ".join(items), 回数=len(z), 回数2022=int(ys[0].sum()), 回数2023=int(ys[1].sum()))
    if got is None or None in yy or min(m.sum() for m in ys) < MIN_YEAR: return row | dict(判定=SHORT)
    b = got["b"]
    return row | dict(判定=None, 値=b, 幅下=got["lo"], 幅上=got["hi"], 値2022=yy[0], 値2023=yy[1], 両年同じ向き=(yy[0] > 0) == (yy[1] > 0), p=got["p"], p_週=got["p週"], p_4週=got["p4週"],
                      向き="多いほど良い" if b > 0 else "多いほど悪い")


def verdict(row, p):
    if p < .05 and row["値"] > 0 and row["値2022"] > 0 and row["値2023"] > 0: return YES
    if p < .05 and row["値"] < 0 and row["値2022"] < 0 and row["値2023"] < 0: return BAD
    return NOTYET


def needed(z, items):
    """前の年の傾きが良い向きで 5% の時だけ、直線が 0 を越える数。後の年で 1 回だけ見る。"""
    n = (z[items] == "○").sum(axis=1).values.astype(float); R = z.R.values; y1 = (z.t_in < MID).values
    row = dict(順番="必要な数", 名前="前の年で決めて後の年で見る", 判定="まだ決められない", 項目=" ".join(items))
    w = weeks(z)[y1]
    if y1.sum() < MIN_YEAR or len(np.unique(w)) < MIN_WEEKS: return row | dict(判定=SHORT, 備考=f"前の年が {int(y1.sum())} 回・{len(np.unique(w))} 週({MIN_YEAR} 回・{MIN_WEEKS} 週が要る)")
    if (~y1).sum() < MIN_YEAR: return row | dict(判定=SHORT, 備考=f"後の年が {int((~y1).sum())} 回({MIN_YEAR} 回が要る)")      # 追記 26
    got = slope(R[y1], n[y1], w, blocks(z)[y1])
    if got is None: return row | dict(備考="前の年の傾きが出ない")
    b, a, p = got["b"], got["a"], got["p"]; row |= dict(値2022=b, p=p, p_週=got["p週"], p_4週=got["p4週"])
    if not (b > 0 and p < .05): return row | dict(備考="前の年の傾きが良い向きの 5% でない")
    k = max(0, int(ceil(-a / b - 1e-9))); m = ~y1 & (n >= k)
    return row | dict(判定=f"数は {k}", 値=k, 回数2022=int((y1 & (n >= k)).sum()), 回数2023=int(m.sum()), 値2023=float(R[m].mean()) if m.any() else None,
                      備考=f"値2023 = 後の年で ○ が {k} 以上の平均R。後の年の全部は {R[~y1].mean():+.3f}" if m.any() else "後の年に ○ がその数以上の回が無い")


def item_rows(z, cols, S):
    res = S.item_compare(z, cols)["項目"]; out = []
    for c in cols:
        r = res[c]; o, x = (z[c] == "○").values, (z[c] == "×").values
        row = dict(順番="三番目", 名前=c, 項目=c, 回数=len(z), 回数まる=int(o.sum()), 回数ばつ=int(x.sum()), まる2022=r["2022年"]["ok"], まる2023=r["2023年"]["ok"],
                   ばつ2022=r["2022年"]["ng"], ばつ2023=r["2023年"]["ng"], 値=r["差(○-×)R"], 値2022=r["2022年"]["diff"], 値2023=r["2023年"]["diff"],
                   両年同じ向き=r["2年で同じ向き"], p=r["p"], 割り増しp=r["Holm"])
        row |= {k: r[k] for k in ("p_日", "p_4週") if k in r}      # 追記 25 の 2 つの確率(item_compare が出す時だけ残す)
        if o.any() and x.any():      # 幅も確率も item_compare の中で出す
            row |= dict(幅下=r["幅下"], 幅上=r["幅上"], 向き="○の方が良い" if r["差(○-×)R"] > 0 else "×の方が良い")
        row["判定"] = SHORT if not r["30回以上"] else (NOTYET if r["判断"] == "まだ分からない" else YES if r["差(○-×)R"] > 0 else BAD)
        out.append(row)
    return out


def judge(q, cols, S, mode="xA"):
    z = q[(q["組"] == "主") & q.done].reset_index(drop=True)
    count = [c for c in cols if c not in STOP4 and (z[c] == "○").any() and (z[c] == "×").any()]
    rows = []
    r = slope_row(z, count, "○の数が多い場面ほど良いか", "一番目"); r["判定"] = r["判定"] or verdict(r, r["p"]); rows.append(r)
    st = steps(); G = [slope_row(z, [c for c in count if st[c] == g], f"段階{g}", "二番目") for g in sorted({st[c] for c in count}, key=int)]
    live = [g for g in G if g["判定"] is None]
    for g, adj in zip(live, holm(np.array([g["p"] for g in live]))): g["割り増しp"] = float(adj); g["判定"] = verdict(g, adj)
    rows += G + item_rows(z, cols, S) + [needed(z, count)]
    rows.append(dict(順番="三角だけ", 名前="三角だけの主", 判定="傾きは出さない(絵だけ)", 回数=int((q["三角だけの主"] == "○").sum())))
    for r in rows:
        r["降り方"] = mode; r["まだ終わっていない回"] = int(((q["組"] == "主") & ~q.done).sum())
        if mode != "xA": r["判定"] = "並べるだけ"
    return rows


def f(v): return "なし" if v is None or (isinstance(v, float) and np.isnan(v)) else f"{v:+.3f}"


def draft(rows):
    A = [r for r in rows if r["降り方"] == "xA"]; out = ["下書き(王道 1 回目。何度も使った期間なので、勝てる証拠ではない。R = 損切り幅の何倍か)"]
    def line(r, unit):
        if "値" not in r or r["値"] is None: return f"{r['名前']}:{r['判定']}({r['回数']} 回)"
        return f"{r['名前']}:{r['判定']}。{unit} {f(r['値'])}R(90%の幅 {f(r.get('幅下'))}〜{f(r.get('幅上'))})、2022年 {f(r['値2022'])}、2023年 {f(r['値2023'])}、{r['回数']} 回"
    out.append("一番目 " + line(A[0], "○が1つ増えると"))
    out += ["二番目 " + line(r, "○が1つ増えると") for r in A if r["順番"] == "二番目"]
    T = [r for r in A if r["順番"] == "三番目"]; yes = [r for r in T if r["判定"] in (YES, BAD)]
    out.append(f"三番目 {len(T)} 項目:{YES} {sum(r['判定'] == YES for r in T)}、{BAD} {sum(r['判定'] == BAD for r in T)}、{NOTYET} {sum(r['判定'] == NOTYET for r in T)}、{SHORT} {sum(r['判定'] == SHORT for r in T)}")
    out += [f"  {r['名前']}:{r['判定']}。{r['向き']}。○−× {f(r['値'])}R(○ {r['回数まる']}・× {r['回数ばつ']})" for r in yes]
    n = [r for r in A if r["順番"] == "必要な数"][0]; used = n["項目"].split()
    out.append(f"必要な ○ の数:{n['判定']}。{n['備考']}" + (f"。後の年 {n['回数2023']} 回、平均 {f(n['値2023'])}R" if "回数2023" in n else "") + f"。数えた項目 {len(used)} 個:{' '.join(used)}")
    out.append(f"三角だけの主:{A[-1]['回数']} 回。傾きは出さず、絵だけ。")
    for m in ("xB", "xC", "xD"):
        g = [r for r in rows if r["降り方"] == m]
        out.append(f"降り方 {m}:" + (f"一番目の傾き {f(g[0].get('値'))}R(並べるだけ)" if g else "1 回ずつの結果の表が無いので出していない"))
    return "\n".join(out) + "\n"


def sha_bytes(b): return hashlib.sha256(b).hexdigest()


def fingerprints(result):
    """ROYAL1_RESULT.json の「指紋」だけを取り出す(数は読まない・出さない)。無ければ止まる。"""
    try: got = json.loads(Path(result).read_text(encoding="utf-8"))["指紋"]; return {k: str(got[k]) for k in PRINTED} | {k: str(v) for k, v in got.items()}
    except (OSError, ValueError, KeyError, TypeError, AttributeError): sys.exit(f"止まる: {Path(result).name} に指紋が無い({'、'.join(PRINTED)})")


def read_table(p, want=None):
    """指紋を確かめた、その中身をそのまま表にする(読み直さない)。"""
    b = Path(p).read_bytes()
    if want is not None and sha_bytes(b) != want: sys.exit(f"止まる: 数えた時と指紋が違う {Path(p).name}")
    return pd.read_csv(io.BytesIO(b), compression="gzip", dtype=str, keep_default_na=False, comment="#")


def main(password):
    if password != PASSWORD: sys.exit("止まる: 本物は、王道を 1 回数えた後だけ。--許し の言葉が要る")
    if not (TAB / "ROYAL1_RESULT.json").exists(): sys.exit("止まる: 王道をまだ 1 回数えていない")
    sys.path.insert(0, str(ROOT / "scripts"))
    import study_gate
    study_gate.require(FOLDER.parent / "oudo1")
    out, txt = TAB / "JUDGE_ROYAL1.csv", TAB / "JUDGE_ROYAL1.txt"
    if out.exists(): sys.exit(f"止まる: もうある {out}")
    want = fingerprints(TAB / "ROYAL1_RESULT.json")
    T = read_table(TAB / PRINTED[0], want[PRINTED[0]]); S = report_module(); rows = []
    for mode in ("xA", "xB", "xC", "xD"):
        p = TAB / ("ROYAL1_TRADES.csv.gz" if mode == "xA" else f"ROYAL1_TRADES_{mode}.csv.gz")
        if not p.exists():
            if mode == "xA" or p.name in want: sys.exit(f"止まる: 無い {p}")
            continue
        if p.name not in want: sys.exit(f"止まる: 指紋の無い表(数えた時に書いた物でない) {p.name}")
        q, cols = join(T, read_table(p, want[p.name])); rows += judge(q, cols, S, mode)
    pd.DataFrame(rows).to_csv(out, index=False, encoding="utf-8"); txt.write_text(draft(rows), encoding="utf-8"); print(draft(rows))


# ---------- 試し(作り物だけ) ----------
def fake_report():
    """royal_count_selftest_by_designer.py と同じ置き換え。作り物(id が SYN で始まる)にしか使わない。"""
    sys.path.insert(0, str(ROOT / "scripts"))
    g = types.ModuleType("study_gate"); g.require = lambda *_: None; g.SYNTHETIC_ONLY = True; sys.modules["study_gate"] = g
    return report_module()


def fake_tables(ans, t, rr, win):
    ids = [f"SYN{i:04d}" for i in range(len(t))]
    T = pd.DataFrame(ans); T["id"] = ids; T["数える組"] = "主"
    tr = pd.DataFrame(dict(id=ids, 向き="買い", 入る時刻=[str(x)[:16] for x in pd.to_datetime(t)], 理由=np.where(win, "利確", "損切り"), 入る値段="150.000",
                           出た値段=[f"{150 + (.1 * r if w else -.1):.6f}" for r, w in zip(rr, win)], 損切り="149.900", 組="主", 三角だけの主=""))
    return T, tr


def hand_rows(S, times):
    """4 項目の ○× の全部の組み合わせ(16 行)を、1 年に times 回ずつ 2 年。1 回 = 1 週。R = −1.25 + 0.5 × ○の数。"""
    one = [[(i >> k) & 1 for k in range(4)] for i in range(16)]; bits = np.array(one * (2 * times)); n = bits.sum(1); N = len(n); half = N // 2
    ans = {c: np.where(bits[:, k] == 1, "○", "×").astype(object) for k, c in enumerate(("K09", "K10", "K14", "K15"))}
    off = np.where(ans["K09"] == "×")[0]      # 16 行の組ごとに 8 個。前の年の 1 組目の 3 つと、後の年の 1 組目の 3 つを ○ でない答えにする(times 回ぶん同じ所)
    for c0 in range(times):
        idx = [off[8 * c0 + i] for i in (0, 1, 2)] + [off[8 * (times + c0) + i] for i in (0, 1, 2)]
        for i, v in zip(idx, ["まだ", "分からない", "対象外"] * 2): ans["K09"][i] = v
    ans["K01"] = np.array(["○"] * N, dtype=object)                                                          # × が無い → ○の数に入れない
    ans["K03"] = ans["K10"].copy()                                                                           # 止める条件 → 入れない
    t = [pd.Timestamp(d) + pd.Timedelta(weeks=i) for d in ("2022-03-07", "2023-03-06") for i in range(half)]
    R = -1.25 + .5 * n
    T, tr = fake_tables(ans, t, np.ones(N), np.ones(N, bool)); tr["出た値段"] = [f"{150 + .1 * r:.6f}" for r in R]
    q, cols = join(T, tr); return judge(q, cols, S)


def test_slope_hand():
    """手で出した答え。24 週(2022-02-07 の週から)に n=0 と n=1 を 1 行ずつ。R = n × (0.5 + d)、d は始めの 3 まとまり +0.2・後の 3 まとまり −0.2。
    傾き 0.5。残り = n=1 の行だけ d、x = ±0.5、x の二乗の和 12。週の和 ±0.1 が 24 個 → se = √0.24 ÷ 12。4 週の和 ±0.4 が 6 個 → se = √0.96 ÷ 12(週の 2 倍)。t の表:自由度 5 の両側 10% = 2.015048。"""
    t = [pd.Timestamp("2022-02-07") + pd.Timedelta(weeks=i, days=4) for i in range(24) for _ in range(2)]
    n = np.array([0., 1.] * 24); d = np.repeat([.2] * 3 + [-.2] * 3, 8); R = n * (.5 + d); z = pd.DataFrame(dict(t_in=t))
    g = slope(R, n, weeks(z), blocks(z)); s4 = np.sqrt(.96) / 12; sw = np.sqrt(.24) / 12
    short = slope(R[:38], n[:38], weeks(z)[:38], blocks(z)[:38]); just = slope(R[:40], n[:40], weeks(z)[:40], blocks(z)[:40])
    return [("t 自由度5 両側10% = 2.015048", abs(2 * student.sf(2.015048, 5) - .10) < 1e-6), ("t 自由度10 両側5% = 2.228139", abs(2 * student.sf(2.228139, 10) - .05) < 1e-6),
            ("t 自由度25 両側10% = 1.708141", abs(2 * student.sf(1.708141, 25) - .10) < 1e-6),
            ("4週のまとまりは 6 個(8 行ずつ)", list(np.bincount(blocks(z))) == [8] * 6), ("手の傾き 0.5", abs(g["b"] - .5) < 1e-9),
            ("手の se 週", abs(g["se週"] - sw) < 1e-9), ("手の se 4週", abs(g["se4週"] - s4) < 1e-9), ("p は大きい方(4週)", g["p"] == g["p4週"] > g["p週"]),
            ("p_4週 = t(5)", abs(g["p4週"] - 2 * student.sf(.5 / s4, 5)) < 1e-12),
            ("幅は広い方 0.5 ± 2.015048×se4", abs(g["lo"] - (.5 - 2.015048 * s4)) < 1e-6 and abs(g["hi"] - (.5 + 2.015048 * s4)) < 1e-6),
            ("19 週は出さない", short is None), ("20 週は出す", just is not None)]


def test_print_hand():
    """指紋:同じなら読める。中身が 1 字違う・指紋が無い・結果の表が無い時は止まる。"""
    def stops(job):
        try: job()
        except SystemExit as e: return str(e).startswith("止まる")
        return False
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / PRINTED[0]; r = Path(d) / "R.json"; pd.DataFrame(dict(id=["SYN0000"], K01=["×"])).to_csv(p, index=False, compression="gzip"); h = sha_bytes(p.read_bytes())
        r.write_text(json.dumps({"指紋": {k: h for k in PRINTED}}, ensure_ascii=False), encoding="utf-8")
        checks = [("指紋が同じなら読める", read_table(p, fingerprints(r)[PRINTED[0]]).K01.tolist() == ["×"])]
        pd.DataFrame(dict(id=["SYN0000"], K01=["○"])).to_csv(p, index=False, compression="gzip")
        checks.append(("書き換えた表は止まる", stops(lambda: read_table(p, h))))
        for name, body in (("指紋の欄が無いと止まる", "{}"), ("指紋が片方だけでも止まる", json.dumps({"指紋": {PRINTED[0]: h}})), ("壊れた結果は止まる", "x")):
            r.write_text(body, encoding="utf-8"); checks.append((name, stops(lambda: fingerprints(r))))
        checks.append(("結果が無いと止まる", stops(lambda: fingerprints(Path(d) / "none.json"))))
    return checks


def test_hand(S):
    """手の答え:1 年 32 回(16 行を 2 回ずつ)で 傾き 0.5、段階2 0.5、段階3 0.5、必要な数 = 2.5 を越える 3。1 年 16 回の時は全部「回数が足りず決められない」。"""
    rows = hand_rows(S, 2); one = rows[0]; g = {r["名前"]: r for r in rows if r["順番"] == "二番目"}; need = [r for r in rows if r["順番"] == "必要な数"][0]
    few = hand_rows(S, 1); few_need = [r for r in few if r["順番"] == "必要な数"][0]
    checks = [("○の数の項目", one["項目"] == "K09 K10 K14 K15"), ("傾き 0.5", abs(one["値"] - .5) < 1e-6), ("一番目の判定", one["判定"] == YES),
              ("段階2 0.5", abs(g["段階2"]["値"] - .5) < 1e-6), ("段階3 0.5", abs(g["段階3"]["値"] - .5) < 1e-6), ("段階は 2 つ", len(g) == 2),
              ("必要な数 3", need["値"] == 3), ("後の年の回数 10(○が3以上)", need["回数2023"] == 10), ("後の年の平均 0.35", abs(need["値2023"] - .35) < 1e-6),
              ("K09 の ○32・×20(まだ等12は別)", [(r["回数まる"], r["回数ばつ"]) for r in rows if r["名前"] == "K09"] == [(32, 20)]),
              ("30回に足りない", all(r["判定"] == SHORT for r in rows if r["順番"] == "三番目")),
              ("一番目は p も p_週 も p_4週 も 0(残りが無い)", max(one["p"], one["p_週"], one["p_4週"]) < 1e-12), ("幅 0.5〜0.5", abs(one["幅下"] - .5) < 1e-6 and abs(one["幅上"] - .5) < 1e-6),
              ("1年16回は一番目・二番目が決められない", all(r["判定"] == SHORT for r in few if r["順番"] in ("一番目", "二番目"))), ("1年16回は必要な数も決められない", few_need["判定"] == SHORT),
              ("下書きに数えた項目", "数えた項目 4 個:K09 K10 K14 K15" in draft(rows))]
    checks += test_slope_hand() + test_print_hand()
    for name, ok in checks: print("合" if ok else "違", name)
    print("違い", sum(not ok for _n, ok in checks))


def test_random(S, size, reps=20):
    sp = importlib.util.spec_from_file_location("ftj_ft", FOLDER / "code" / "step_ft_power.py"); F = importlib.util.module_from_spec(sp); sp.loader.exec_module(F)
    D = F.data(); u = F.latent(D, F.REPS, 1, F.SEED + 1)[:reps]; sets = F.five_sets(D, reps)
    lift = np.stack([size * D["O"][:, s].sum(1) for s in sets]); R = F.outcome(D, u, lift)
    ans = {c: np.where(D["O"][:, j], "○", np.where(D["X"][:, j], "×", "分からない")) for j, c in enumerate(D["items"]) if c not in EXEMPT}
    c1 = c2 = c3 = planted = need = words = 0
    for i in range(reps):
        T, tr = fake_tables(ans, D["t"], D["rr"], R[i] > 0); q, cols = join(T, tr); rows = judge(q, cols, S)
        c1 += rows[0]["判定"] == YES; c2 += any(r["判定"] == YES for r in rows if r["順番"] == "二番目")
        yes = [r for r in rows if r["順番"] == "三番目" and r["判定"] == YES]; c3 += bool(yes)
        planted += any(r["名前"] in {D["items"][j] for j in sets[i]} and r["向き"] == "○の方が良い" for r in yes)
        need += any(str(r["判定"]).startswith("数は") for r in rows); words += "効かない" in draft(rows)
    print(f"仕掛け {size}(5項目) {reps}回: 一番目 {c1}、二番目どれか {c2}、三番目どれか {c3}(仕掛けた項目が○の向き {planted})、必要な数を選んだ {need}、「効かない」の文 {words}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--許し", dest="p"); ap.add_argument("--試し", dest="t", choices=["hand", "null", "five"])
    a = ap.parse_args()
    if a.t == "hand": test_hand(fake_report())
    elif a.t: test_random(fake_report(), 0.0 if a.t == "null" else .3)
    else: main(a.p)
