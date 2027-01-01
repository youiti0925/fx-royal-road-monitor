"""手順FT3:王道を 1 回数えた後に「どれが効いたと言えるか」を出す(決まりは PREREG_ROYAL1.md の追記 19・20)。
一番目 = ○ の数の傾き、二番目 = 資料の段階ごとの ○ の数の傾き(Holm)、三番目 = 1 項目ずつ(step_ed_report.item_compare をそのまま)。必要な数も出す。
判定は主の降り方 xA の「主」の組だけ。三角だけの主は傾きを出さない。xB・xC・xD は 1 回ずつの表(tables/ROYAL1_TRADES_xB.csv.gz など)がある時だけ並べる。
使い方:python -B step_ft_judge.py --許し <言葉>(本物。ROYAL1_RESULT.json が要る)/ --試し hand|null|five(作り物だけ。先に step_ft_power.py load)"""
import argparse, importlib.util, pickle, sys, types
from pathlib import Path
import numpy as np, pandas as pd
from math import erfc, ceil

FOLDER = Path(__file__).resolve().parents[1]; ROOT = FOLDER.parents[1]; TAB = FOLDER / "tables"
PASSWORD = "王道を1回数えた後"
STOP4 = ("K03", "K05", "K06", "K08"); EXEMPT = ("K59",)
START, MID, END = (pd.Timestamp(x) for x in ("2022-02-11", "2023-02-01", "2024-02-01"))
YES, NOTYET, SHORT = "効いたと言える", "まだ言えない", "回数が足りず決められない"
Z90, BOOT_W, SEED_W = 1.6449, 2000, 20270103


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


def slope(R, n, w):
    """平均 R を n で見る直線。週でまとめた標準誤差。-> (傾き, 切片, se, 両側p)。n がそろっている時は None"""
    if len(R) < 3 or np.ptp(n) == 0: return None
    x = n - n.mean(); b = float(R @ x / (x @ x)); res = R - R.mean() - b * x
    se = float(np.sqrt((np.bincount(w, res * x) ** 2).sum()) / (x @ x))
    p = erfc(abs(b) / se / np.sqrt(2)) if se > 1e-12 else (0.0 if abs(b) > 1e-12 else 1.0)
    return b, float(R.mean() - b * n.mean()), se, p


def holm(p):
    order = np.argsort(p, kind="stable"); out = np.empty(len(p)); run = 0.0
    for k, i in enumerate(order): run = max(run, (len(p) - k) * p[i]); out[i] = min(1.0, run)
    return out


def slope_row(z, items, name, order):
    n = (z[items] == "○").sum(axis=1).values.astype(float); R = z.R.values; w = weeks(z)
    ys = [((z.t_in >= a) & (z.t_in < b)).values for a, b in ((START, MID), (MID, END))]
    got = slope(R, n, w); yy = [slope(R[m], n[m], w[m]) for m in ys]
    row = dict(順番=order, 名前=name, 項目=" ".join(items), 回数=len(z), 回数2022=int(ys[0].sum()), 回数2023=int(ys[1].sum()))
    if got is None or None in yy: return row | dict(判定=SHORT)
    b, _a, se, p = got
    return row | dict(判定=None, 値=b, 幅下=b - Z90 * se, 幅上=b + Z90 * se, 値2022=yy[0][0], 値2023=yy[1][0], 両年同じ向き=(yy[0][0] > 0) == (yy[1][0] > 0), p=p,
                      向き="多いほど良い" if b > 0 else "多いほど悪い")


def verdict(row, p):
    return YES if p < .05 and row["値"] > 0 and row["値2022"] > 0 and row["値2023"] > 0 else NOTYET


def needed(z, items):
    """前の年の傾きが良い向きで 5% の時だけ、直線が 0 を越える数。後の年で 1 回だけ見る。"""
    n = (z[items] == "○").sum(axis=1).values.astype(float); R = z.R.values; y1 = (z.t_in < MID).values
    got = slope(R[y1], n[y1], weeks(z)[y1]); row = dict(順番="必要な数", 名前="前の年で決めて後の年で見る", 判定="まだ決められない")
    if got is None: return row | dict(備考="前の年の傾きが出ない")
    b, a, _se, p = got; row |= dict(値2022=b, p=p)
    if not (b > 0 and p < .05): return row | dict(備考="前の年の傾きが良い向きの 5% でない")
    k = max(0, int(ceil(-a / b - 1e-9))); m = ~y1 & (n >= k)
    return row | dict(判定=f"数は {k}", 値=k, 回数2022=int((y1 & (n >= k)).sum()), 回数2023=int(m.sum()), 値2023=float(R[m].mean()) if m.any() else None,
                      備考=f"値2023 = 後の年で ○ が {k} 以上の平均R。後の年の全部は {R[~y1].mean():+.3f}" if m.any() else "後の年に ○ がその数以上の回が無い")


def item_rows(z, cols, S):
    res = S.item_compare(z, cols)["項目"]; w = weeks(z); nw = w.max() + 1
    W = np.random.RandomState(SEED_W).multinomial(nw, np.full(nw, 1 / nw), size=BOOT_W).astype(float); out = []
    for c in cols:
        r = res[c]; o, x = (z[c] == "○").values, (z[c] == "×").values
        row = dict(順番="三番目", 名前=c, 項目=c, 回数=len(z), 回数まる=int(o.sum()), 回数ばつ=int(x.sum()), まる2022=r["2022年"]["ok"], まる2023=r["2023年"]["ok"],
                   ばつ2022=r["2022年"]["ng"], ばつ2023=r["2023年"]["ng"], 値=r["差(○-×)R"], 値2022=r["2022年"]["diff"], 値2023=r["2023年"]["diff"],
                   両年同じ向き=r["2年で同じ向き"], p=r["p"], 割り増しp=r["Holm"])
        if o.any() and x.any():
            so, sx = (np.bincount(w, np.where(m, z.R.values, 0), nw) for m in (o, x)); co, cx = (np.bincount(w, m.astype(float), nw) for m in (o, x))
            NO, NX = W @ co, W @ cx; ok = (NO > 0) & (NX > 0); d = (W[ok] @ so) / NO[ok] - (W[ok] @ sx) / NX[ok]
            row |= dict(幅下=float(np.quantile(d, .05)), 幅上=float(np.quantile(d, .95)), 向き="○の方が良い" if r["差(○-×)R"] > 0 else "×の方が良い")
        row["判定"] = SHORT if not r["30回以上"] else (NOTYET if r["判断"] == "まだ分からない" else YES)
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
    T = [r for r in A if r["順番"] == "三番目"]; yes = [r for r in T if r["判定"] == YES]
    out.append(f"三番目 {len(T)} 項目:{YES} {len(yes)}、{NOTYET} {sum(r['判定'] == NOTYET for r in T)}、{SHORT} {sum(r['判定'] == SHORT for r in T)}")
    out += [f"  {r['名前']}:{r['向き']}。○−× {f(r['値'])}R(○ {r['回数まる']}・× {r['回数ばつ']})" for r in yes]
    n = [r for r in A if r["順番"] == "必要な数"][0]; out.append(f"必要な ○ の数:{n['判定']}。{n['備考']}" + (f"。後の年 {n['回数2023']} 回、平均 {f(n['値2023'])}R" if "回数2023" in n else ""))
    out.append(f"三角だけの主:{A[-1]['回数']} 回。傾きは出さず、絵だけ。")
    for m in ("xB", "xC", "xD"):
        g = [r for r in rows if r["降り方"] == m]
        out.append(f"降り方 {m}:" + (f"一番目の傾き {f(g[0].get('値'))}R(並べるだけ)" if g else "1 回ずつの結果の表が無いので出していない"))
    return "\n".join(out) + "\n"


def main(password):
    if password != PASSWORD: sys.exit("止まる: 本物は、王道を 1 回数えた後だけ。--許し の言葉が要る")
    if not (TAB / "ROYAL1_RESULT.json").exists(): sys.exit("止まる: 王道をまだ 1 回数えていない")
    sys.path.insert(0, str(ROOT / "scripts"))
    import study_gate
    study_gate.require(FOLDER)
    out, txt = TAB / "JUDGE_ROYAL1.csv", TAB / "JUDGE_ROYAL1.txt"
    if out.exists(): sys.exit(f"止まる: もうある {out}")
    read = lambda p: pd.read_csv(p, dtype=str, keep_default_na=False, comment="#")
    T = read(TAB / "step_ck_items3.csv.gz"); S = report_module(); rows = []
    for mode in ("xA", "xB", "xC", "xD"):
        p = TAB / ("ROYAL1_TRADES.csv.gz" if mode == "xA" else f"ROYAL1_TRADES_{mode}.csv.gz")
        if not p.exists():
            if mode == "xA": sys.exit(f"止まる: 無い {p}")
            continue
        q, cols = join(T, read(p)); rows += judge(q, cols, S, mode)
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


def test_hand(S):
    """4 項目の ○× の全部の組み合わせ(16 行)を 2 年。R = −1.25 + 0.5 × ○の数。手の答え:傾き 0.5、段階2 0.5、段階3 0.5、必要な数 = 2.5 を越える 3。"""
    bits = np.array([[(i >> k) & 1 for k in range(4)] for i in range(16)] * 2); n = bits.sum(1)
    ans = {c: np.where(bits[:, k] == 1, "○", "×").astype(object) for k, c in enumerate(("K09", "K10", "K14", "K15"))}
    off = np.where(ans["K09"] == "×")[0]
    for i, v in zip(off[[0, 1, 2, 8, 9, 10]], ["まだ", "分からない", "対象外"] * 2): ans["K09"][i] = v      # ○でない答えは数えない
    ans["K01"] = np.array(["○"] * 32, dtype=object)                                                          # × が無い → ○の数に入れない
    ans["K03"] = ans["K10"].copy()                                                                           # 止める条件 → 入れない
    t = [pd.Timestamp("2022-03-07") + pd.Timedelta(weeks=i) for i in range(16)] + [pd.Timestamp("2023-03-06") + pd.Timedelta(weeks=i) for i in range(16)]
    R = -1.25 + .5 * n
    T, tr = fake_tables(ans, t, np.ones(32), np.ones(32, bool)); tr["出た値段"] = [f"{150 + .1 * r:.6f}" for r in R]
    q, cols = join(T, tr); rows = judge(q, cols, S); one = rows[0]; g = {r["名前"]: r for r in rows if r["順番"] == "二番目"}; need = [r for r in rows if r["順番"] == "必要な数"][0]
    checks = [("○の数の項目", one["項目"] == "K09 K10 K14 K15"), ("傾き 0.5", abs(one["値"] - .5) < 1e-6), ("一番目の判定", one["判定"] == YES),
              ("段階2 0.5", abs(g["段階2"]["値"] - .5) < 1e-6), ("段階3 0.5", abs(g["段階3"]["値"] - .5) < 1e-6), ("段階は 2 つ", len(g) == 2),
              ("必要な数 3", need["値"] == 3), ("後の年の回数 5(○が3以上)", need["回数2023"] == 5), ("後の年の平均 0.35", abs(need["値2023"] - .35) < 1e-6),
              ("K09 の ○16・×10(まだ等6は別)", [(r["回数まる"], r["回数ばつ"]) for r in rows if r["名前"] == "K09"] == [(16, 10)]),
              ("30回に足りない", all(r["判定"] == SHORT for r in rows if r["順番"] == "三番目"))]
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
