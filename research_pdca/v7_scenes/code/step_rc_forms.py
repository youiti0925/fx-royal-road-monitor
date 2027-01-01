"""手順RC(D65 の残り):値動きで降りる・入り直す形の結果を 1 回ずつ出し、主(xA)と同じ場面どうしで比べる部品。royal_count.py から呼ぶ。
単体で本物の値動きをたどる入口は無い(門は royal_count の側)。決まりは PREREG_ROYAL1.md の追記 7・15・16(イ)・17。
  forms(rows, G, B, E2, lines, trades=None) -> 1 回 1 行の表。道具 2 つで別々に計算し、1 つでも違えば止まる。trades を渡すと xA も照らす。
  make_lines(rows) -> {id: f(5分足が終わる時刻) = 線の値段}(入る前に決まった線。足の番号でなく時刻から引く)
  compare(forms, marks) -> 形ごとの、主と同じ場面の R の差
使い方(本物の結果は読まない):python -B step_rc_forms.py test / lines / sources"""
import importlib.util, sys, types
from pathlib import Path
sys.dont_write_bytecode = True
import numpy as np, pandas as pd

FOLDER = Path(__file__).resolve().parents[1]; ROOT = FOLDER.parents[1]; CODE = FOLDER / "code"; TAB = FOLDER / "tables"
SHAPES = ("xB", "xC", "xD"); REENTRY = (("無し", None), ("hold", "hold"), ("same", "same"))
FORMS = [("xA", "無し", None)] + [(m, n, r) for m in SHAPES for n, r in REENTRY]
COLS = ["id", "形", "入り直し", "何回目", "入った時刻", "入った値段", "出た時刻", "出た値段", "損切り", "利確", "理由", "もうけpips", "R"]
START, MID, END = (pd.Timestamp(x) for x in ("2022-02-11", "2023-02-01", "2024-02-01"))


def stop_if(bad, message):
    if bad: raise SystemExit("数えない: " + message)


def _load(name, f):
    sp = importlib.util.spec_from_file_location(name, CODE / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


class _At:
    """step_ed_engine の line[j](j = その道具の 5 分足の番号)を、足が終わる時刻から引く。"""
    def __init__(self, f, end): self.f, self.end = f, end
    def __getitem__(self, j): return self.f(self.end[j])


def forms(rows, G, B, E2, lines, trades=None, only=None):
    """only = たどる形(形の名前の並び。無ければ全部)。rows: id・向き・入る時刻_utc・入る値段・損切り・利確。G = royal_engine_by_designer.Engine、B = step_ed_engine.Bars、E2 = step_ed_engine。"""
    stop_if(len(G.t) != B.n or not (G.t == B.t).all(), "2 つの道具の足が違う")
    F = E2.five(B); ix = pd.Index(G.t); out, bad = [], []
    for r in rows.to_dict("records"):
        i = r["id"]; s = {"買い": 1, "売り": -1}[r["向き"]]; t = np.datetime64(r["入る時刻_utc"], "ns"); entry, st, tp = (float(r[k]) for k in ("入る値段", "損切り", "利確"))
        stop_if(t not in ix, f"{i}: 入る時刻の 1 分足が無い")
        k0 = ix.get_loc(t); stop_if(abs(float(G.side(s)[3][k0]) - entry) > 5e-4, f"{i}: 入る値段が、その時の始値と違う")
        stop_if(i not in lines, f"{i}: 線の値段が無い")
        f = lines[i]; risk = s * (entry - st); stop_if(not risk > 0, f"{i}: 損切りが反対側に無い")
        gl = lambda j, ends, f=f: np.array([f(x) for x in ends], dtype=float); el = _At(f, F["end"])
        for mode, name, re_ in (FORMS if only is None else [k for k in FORMS if k[0] in only]):
            # 1 つ目の道具(設計者)
            def leg1(k, px_in, stop, x):
                why, q, px, _j = x
                return (str(G.t[k])[:16], round(px_in, 3), "" if why == "まだ" else str(G.t[q])[:16], None if why == "まだ" else round(float(px), 3), round(float(stop), 3), "形" if why == "形" else why)
            first = G.sim(s, k0, st, tp, mode, gl); one = [leg1(k0, entry, st, first)]
            if re_ and first[0] == "形":
                q = G.reenter(s, k0, first, st, tp)
                if q is not None: one.append(leg1(q[0], q[1], q[2], G.sim(s, q[0], q[2], tp, "xA" if re_ == "hold" else mode, gl)))
            # 2 つ目の道具
            legs = E2.trade(B, F, s, mode, B.entry_index(t), entry, st, tp, line=el, reentry=re_)
            two = [(str(B.t[g["i_in"]])[:16], round(g["px_in"], 3), "" if g["why"] == E2.OPEN else str(B.t[g["i_out"]])[:16], None if g["why"] == E2.OPEN else round(float(g["px_out"]), 3),
                    round(float(g["stop"]), 3), "形" if g["why"] in SHAPES else g["why"]) for g in legs]
            if one != two: bad.append((i, mode, name, one, two)); continue
            for n, (tin, pin, tout, pout, stp, why) in enumerate(one, 1):
                pips = None if pout is None else round(100 * s * (pout - pin), 4)
                out.append(dict(zip(COLS, (i, mode, name, n, tin, pin, tout, pout, stp, tp, why, pips, None if pips is None else pips / (100 * risk)))))
    stop_if(bad, f"2 つの道具の答えが違う {len(bad)} {bad[:2]}")
    X = pd.DataFrame(out, columns=COLS)
    if trades is not None: check_xA(X, trades)
    return X


def check_xA(X, trades):
    """xA が royal_count.trades の答え(理由・出た時刻・出た値段)と同じか。"""
    a = X[X["形"] == "xA"].set_index("id"); b = trades.set_index("id")
    stop_if(set(a.index) != set(b.index), f"xA と trades の場面が違う {len(set(a.index) ^ set(b.index))}")
    bad = [i for i in a.index if a.at[i, "理由"] != b.at[i, "理由"] or a.at[i, "出た時刻"] != b.at[i, "出た時刻"]
           or (a.at[i, "理由"] != "まだ" and abs(float(a.at[i, "出た値段"]) - float(b.at[i, "出た値段"])) > 6e-4)]
    stop_if(bad, f"xA が trades と違う {len(bad)} {bad[:5]}")


def make_lines(rows):
    """step_ee_line の行(作り方は step_dz2b_cols と同じ:平らな線は値段 1 つ、斜めは 2 点と時刻)。表に無い id は同じ関数で作る。入る後の値は線の式だけ。"""
    EE = _load("rcf_ee", "step_ee_line.py"); T = pd.read_csv(EE.OUT, dtype=str, keep_default_na=False).set_index("id", drop=False)
    miss = rows[~rows.id.isin(T.index)]; extra = {}
    Z = _load("rcf_z", "step_dz_cols.py"); d = Z.D65.A.load()[2]
    if len(miss):
        c = Z.D65.Ctx(); L = types.SimpleNamespace(L={})
        for i, form in zip(miss.id, miss["形"]):
            if form == "e2":
                x, Gs, _B3 = c.S[i]
                q = next(Gs[(x.time_utc, x.side, x.rep_line_id)].sort_values(["after_touch_t", "time_utc"], kind="stable").itertuples(index=False))
                L.L[i] = (x.time_utc, x.side, q._asdict())
        for i, form, side in zip(miss.id, miss["形"], miss["向き"]): extra[i] = EE.row_of(Z, c, L, c.d, i, form, side)
    e5 = d.end["M5"]; out = {}
    for i in rows.id:
        row = T.loc[i].to_dict() if i in T.index else extra[i]
        out[i] = lambda t, row=row: EE.value(row, d, int(np.searchsorted(e5, t, "left")))
    return out


def compare(X, marks, boot=10000, seed=20270102, total=None):
    """追記 16(イ)・17:主(xA)にもその形にもある同じ場面だけ。1 場面の R = その場面の全部の回の R の和(どれかが「まだ」なら、その場面は数えない)。
    marks: id の列(「組」「数える組」があれば「主」だけ)。total = 割り増しに使う形の数(無ければ、この表にある主以外の形の数)。"""
    ids = set(marks.id)
    for c in ("組", "数える組"):
        if c in marks.columns: ids = set(marks.id[marks[c] == "主"]); break
    X = X[X.id.isin(ids)].copy(); a = X[X["形"] == "xA"]; base = a.set_index("id")
    width = (100 * (base["入った値段"].astype(float) - base["損切り"].astype(float)).abs())
    def scene(g):
        z = g.groupby("id").R.agg(lambda v: np.nan if v.isna().any() else v.sum()); return z.dropna()
    def wide(g):                                                      # 場面の 1 回目の損切り幅(pips)
        z = g.drop_duplicates("id").set_index("id"); return 100 * (z["入った値段"].astype(float) - z["損切り"].astype(float)).abs()
    main = scene(a); keys = [k for k in X[["形", "入り直し"]].drop_duplicates().itertuples(index=False, name=None) if k[0] != "xA"]
    m = total or len(keys); rows = []
    for form, name in keys:
        og = X[(X["形"] == form) & (X["入り直し"] == name)]; other = scene(og); k = main.index.intersection(other.index)
        d = other[k] - main[k]; when = pd.to_datetime(base.loc[k, "入った時刻"])
        days, code = np.unique(when.dt.strftime("%Y-%m-%d").values, return_inverse=True); D = len(days)
        row = dict(形=form, 入り直し=name, 同じ場面=len(k), 主の平均R=float(main[k].mean()) if len(k) else None, その形の平均R=float(other[k].mean()) if len(k) else None,
                   差R=float(d.mean()) if len(k) else None, 違う場面=int((d.abs() > 1e-9).sum()), 比べた形の数=m)
        ys = [((when >= p) & (when < q)).values for p, q in ((START, MID), (MID, END))]
        for lab, mask in zip(("2022", "2023"), ys): row[f"場面{lab}"] = int(mask.sum()); row[f"差{lab}"] = float(d.values[mask].mean()) if mask.any() else None
        narrow = ((width.loc[k] < 3 - 1e-9).values) | ((wide(og).loc[k] < 3 - 1e-9).values)      # 主か、その形の損切りが 3pips 未満
        row.update(損切り3pips未満の場面=int(narrow.sum()), それを除いた差R=float(d.values[~narrow].mean()) if (~narrow).any() else None,
                   それを除いた主の平均R=float(main[k].values[~narrow].mean()) if (~narrow).any() else None, それを除いたその形の平均R=float(other[k].values[~narrow].mean()) if (~narrow).any() else None, p=None, 幅下=None, 幅上=None)
        if D:
            W = np.random.RandomState(seed).multinomial(D, np.full(D, 1 / D), size=boot).astype(float)
            b = (W @ np.bincount(code, d.values, D)) / (W @ np.bincount(code, minlength=D).astype(float))
            row.update(幅下=float(np.quantile(b, .05)), 幅上=float(np.quantile(b, .95)),
                       p=min(1.0, 2 * min((int((b <= 1e-12).sum()) + 1) / (boot + 1), (int((b >= -1e-12).sum()) + 1) / (boot + 1))))
        rows.append(row)
    # Holm:比べる形の数 m で割り増す
    order = sorted((i for i in range(len(rows)) if rows[i]["p"] is not None), key=lambda i: rows[i]["p"]); run = 0.0
    for rank, i in enumerate(order): run = max(run, (m - rank) * rows[i]["p"]); rows[i]["割り増しp"] = min(1.0, run)
    for row in rows:
        enough = row["場面2022"] >= 30 and row["場面2023"] >= 30
        same = enough and row["差2022"] * row["差2023"] > 0
        row["判定"] = "回数が足りず決められない" if not enough else ("効いたと言える" if same and row.get("割り増しp", 1) < .05 else "まだ言えない")
        row["向き"] = "" if row["差R"] is None else ("主より良い" if row["差R"] > 0 else "主より悪い" if row["差R"] < 0 else "同じ")
        row["扱い"] = "次の決めた期間で確かめる候補(結果として出さない)" if row["判定"] == "効いたと言える" and row["差R"] > 0 else ""
    return pd.DataFrame(rows)


# ---------- 比べる形の値段がどこにあるか(値段の列だけ。勝ち負けは無い) ----------
def sources():
    rd = lambda n: pd.read_csv(TAB / n, dtype=str, keep_default_na=False, comment="#")
    M = rd("step_dw7_main.csv.gz"); M = M[M["組_合わせ"] == "主"]; L = M[M["形"] == "e2"].set_index("id")
    same = lambda a, b: int((abs(pd.to_numeric(a, errors="coerce") - pd.to_numeric(b, errors="coerce")) < 6e-4).sum())
    plan = {"e0": ("入る所・損切り・利確", "作り直し", "損切りが D69 の直しの前(s6)。週足の壁の直しも前"), "e1": ("入る所・損切り・利確", "作り直し", "同上"),
            "s5": ("損切り", "使える(組み直し)", "入る所と利確は dw7、損切りは step_ef_s5。2 倍の当て直しが要る"), "s6b": ("損切り", "作り直し", "D69 の直し(追記17)が s6b に入っていない"),
            "t7": ("利確", "要確認", "入る所と損切りは dw7、利確は step_ef_t7。週足の壁の直し(X0565)が入っていない"), "t9": ("利確", "要確認", "同上(step_ef_t9)"),
            "円の節目の別の数え方": ("利確", "要確認", "step_dw5_main の 利確_K23数え。週足の壁の直し(X0565)が入っていない。追記17 で場面が 104 足りないとされた表より後の版かは未確認")}
    out = []
    for form, (what, verdict, why) in plan.items():
        if form.startswith("円"): E = rd("step_dw5_main.csv.gz").set_index("id").rename(columns={"利確": "利確_主", "利確_K23数え": "利確"}); src = "step_dw5_main.csv.gz"
        else: src = f"step_ef_{form}.csv.gz"; E = rd(src).set_index("id")
        k = L.index.intersection(E.index); e, m = E.loc[k], L.loc[k]
        out.append(dict(形=form, 変える所=what, 表=src, 主の線の場面=len(L), 表にある=len(k), 主の三角=int((M["形"] == "c_cf").sum()), 三角の値段="無い",
                        入る値段が主と同じ=same(e["入る値段"], m["入る値段"]), 損切りが主と同じ=same(e["損切り"], m["損切り"]), 利確が主と同じ=same(e["利確"], m["利確"]), 判断=verdict, わけ=why))
    T = pd.DataFrame(out); T.to_csv(TAB / "step_rc_sources.csv", index=False, encoding="utf-8"); print(T.drop(columns=["わけ", "表"]).to_string(index=False))


def lines_check():
    """主 1,693 行:線の値段が、入る時刻で前からある表の値と合うか。入る時刻より後の値動きは使わない。"""
    rd = lambda n: pd.read_csv(TAB / n, dtype=str, keep_default_na=False, comment="#")
    M = rd("step_dw7_main.csv.gz"); M = M[M["組_合わせ"] == "主"]; f = make_lines(M)
    e5 = _load("rcf_z2", "step_dz_cols.py").D65.A.load()[2].end["M5"]; got = {}
    for i, t in zip(M.id, M["入る時刻_utc"]):
        n = int(np.searchsorted(e5, np.datetime64(t[:16], "ns"), "right")); got[i] = f[i](e5[n - 1])
    for name, col in (("step_ee_line.csv.gz", "入る時の値段"), ("step_d65_lines.csv.gz", "線の値段_入る時"), ("step_bs_line.csv.gz", "line_at_entry"), ("step_bj_e2.csv.gz", "e2_line_px")):
        T = rd(name).set_index("id")[col]; k = [i for i in M.id if i in T.index and T[i] != ""]; bad = [i for i in k if abs(got[i] - float(T[i])) > 6e-4]
        print(name, col, "照らした", len(k), "違う", len(bad), bad[:6])
    print("表に無く作った id", sorted(set(M.id) - set(rd("step_ee_line.csv.gz").id)))
    # xC の弱い所:入る前の 5 分足の終値が 20 本平均線とちょうど同じだと、2 つの道具の読みが分かれうる(入る前の足だけを見る)
    D = _load("rcf_eng", "royal_engine_by_designer.py"); _m, g = D.load(); c = g.BidClose.values; ma = pd.Series(c).rolling(20).mean().values; e = g.index.values.astype("datetime64[ns]")
    a = [int(np.searchsorted(e, np.datetime64(t[:16], "ns"), "right")) for t in M["入る時刻_utc"]]
    print("入る直前の足の終値が平均線とちょうど同じ", sum(abs(c[j - 1] - ma[j - 1]) < 1e-6 for j in a), "/", len(M))


# ---------- 試し:手で作った値段だけ ----------
def synth(over):
    """5 分足(o,h,l,c)を 1 分足 5 本にする。0〜39 本目は 100.00(幅 ±0.05、20 本目だけ安値 99.80 = 押し安値)、40 本目の始値で買う。差は 1 pip。"""
    bars = []
    for n in range(over["n"]):
        if n in over: o, h, l, c = over[n]
        else: c = over.get("flat", 99.97) if n >= 40 else 100.0; o = bars[-1][3] if bars else c; h, l = max(o, c) + .01, min(o, c) - .01
        if n < 40 and n not in over: h, l = 100.05, 99.95
        bars.append((o, h, l, c))
    rows, t = [], pd.Timestamp("2022-03-01 00:00")
    for o, h, l, c in bars:
        for a, b, d, e in ((o, o, o, o), (o, h, o, o), (o, o, l, o), (o, max(o, c), min(o, c), c), (c, c, c, c)):
            rows.append((t, a, b, d, e)); t += pd.Timedelta(minutes=1)
    m = pd.DataFrame(rows, columns=["t", "BidOpen", "BidHigh", "BidLow", "BidClose"])
    for k in ("Open", "High", "Low", "Close"): m["Ask" + k] = m["Bid" + k] + .01
    return m


def engines(m):
    D = _load("rcf_D", "royal_engine_by_designer.py"); E2 = _load("rcf_E2", "step_ed_engine.py")
    g = m.set_index("t").resample("5min", label="right", closed="left").agg({"BidOpen": "first", "BidHigh": "max", "BidLow": "min", "BidClose": "last"}).dropna()
    D.load = lambda: (m, g)             # 本物の足のファイルを読ませない
    return D.Engine(), E2.Bars(m), E2


def test():
    base = {"n": 60, 20: (100.0, 100.05, 99.80, 100.0), 40: (100.0, 100.05, 99.99, 100.0), 41: (100.0, 100.01, 99.90, 99.90), 42: (99.90, 99.96, 99.90, 99.95)}
    top = lambda o: (o, 100.65, o - .01, o)
    calm = dict(base, flat=99.97); calm[50] = top(99.97)
    again = dict(base, flat=99.95); again.update({45: (99.95, 100.10, 99.94, 100.10), 50: top(100.10)}); again.update({n: (100.10, 100.11, 100.08, 100.10) for n in (46, 47, 48, 49)}); again["flat"] = 100.10
    again.update({43: (99.95, 99.96, 99.92, 99.95), 44: (99.95, 99.96, 99.92, 99.95)})
    cut = dict(again); cut[47] = (100.10, 100.11, 99.85, 100.10)
    gap = dict(base, flat=99.75); gap[42] = (99.70, 99.76, 99.70, 99.75)
    yet = {"n": 60, "flat": 100.02, 20: base[20], 40: (100.0, 100.05, 99.99, 100.02)}
    same = dict(base, flat=100.0); same[41] = (100.0, 100.65, 99.90, 99.90)
    nxt = dict(base, flat=99.97); nxt[42] = (100.70, 100.71, 100.69, 100.70)
    T = lambda n, minute=0: str(pd.Timestamp("2022-03-01") + pd.Timedelta(minutes=5 * n + minute))[:16].replace(" ", "T")
    tgt50, tgt41 = [("利確", 100.60)], [("利確", 100.60)]
    x = lambda px: [("形", px)]
    # 手の答え:(形, 入り直し) -> [(理由, 出た値段)…]。買い 100.01、損切り 99.80、利確 100.60、線 99.95
    cases = [
        ("1 形で降りる", calm, dict(xA=tgt50, xB=tgt50, xC=x(99.90), xD=x(99.90)), {}),
        ("2 降りた後に入り直す", again, dict(xA=tgt50, xB=tgt50, xC=x(99.90), xD=x(99.90)), dict(xC=x(99.90) + tgt50, xD=x(99.90) + tgt50)),
        ("3 入り直した後に損切り", cut, dict(xA=tgt50, xB=tgt50, xC=x(99.90), xD=x(99.90)), dict(xC=x(99.90) + [("損切り", 99.89)], xD=x(99.90) + [("損切り", 99.89)])),
        ("4 窓で飛ぶ", gap, dict(xA=[("損切り", 99.70)], xB=[("損切り", 99.70)], xC=x(99.70), xD=x(99.70)), {}),
        ("5 まだ", yet, {m: [("まだ", None)] for m in ("xA",) + SHAPES}, {}),
        ("6 降りる合図の足で利確に届く", same, {m: tgt41 for m in ("xA",) + SHAPES}, {}),
        ("6b 合図の次の足が利確の先で始まる", nxt, dict(xA=tgt41, xB=tgt41, xC=x(100.60), xD=x(100.60)), {})]
    sys.path.insert(0, str(ROOT / "scripts"))
    fake = types.ModuleType("study_gate"); fake.require = lambda *_: None; fake.SYNTHETIC_ONLY = True; sys.modules["study_gate"] = fake      # royal_count の試験と同じ置き換え(SYN の id だけ)
    RC = _load("rcf_rc", "royal_count.py")
    rows = pd.DataFrame([dict(id="SYN1", 向き="買い", 入る時刻_utc=T(40), 入る値段="100.010", 損切り="99.800", 利確="100.600")])
    line = {"SYN1": lambda t: 99.95}; ng = 0
    for name, over, plain, re_ in cases:
        m = synth(over); G, B, E2 = engines(m); tr = RC.trades(rows, G, B, E2)
        try: X = forms(rows, G, B, E2, line, tr)
        except SystemExit as e: print("違", name, e); ng += 1; continue
        wrong = []
        for mode, rname, _r in FORMS:
            want = re_.get(mode, plain[mode]) if rname != "無し" else plain[mode]
            g = X[(X["形"] == mode) & (X["入り直し"] == rname)]; got = [(w, None if pd.isna(p) else round(float(p), 3)) for w, p in zip(g["理由"], g["出た値段"])]
            if got != want: wrong.append((mode, rname, got, want))
        ng += bool(wrong); print("違" if wrong else "合", name, wrong[:3] if wrong else "")
        if name.startswith("3"):
            g = X[(X["形"] == "xD") & (X["入り直し"] == "hold")]; ok = [round(v, 4) for v in g.R] == [round(-11 / 21, 4), round(-22 / 21, 4)] and list(g["入った値段"]) == [100.01, 100.11]
            ng += not ok; print("合" if ok else "違", "3 の入った値段と R(−11/21、−22/21)")
    # 道具の答えをずらすと止まる
    m = synth(calm); G, B, E2 = engines(m); old = G.sim; G.sim = lambda *a, **k: (lambda v: (v[0], v[1], v[2] and v[2] + .002, v[3]))(old(*a, **k))
    try: forms(rows, G, B, E2, line); print("違 道具をずらしても止まらない"); ng += 1
    except SystemExit: print("合 道具をずらすと止まる")
    # compare:40+40 場面。形 xD はいつも主より 0.5R 良い / xB は同じ / xC は 2023 年が 20 場面だけ
    F = []
    for k in range(80):
        t = (pd.Timestamp("2022-03-01 10:00") if k < 40 else pd.Timestamp("2023-03-01 10:00")) + pd.Timedelta(days=k % 40)
        for form, r, use in (("xA", -1.0 + 2 * (k % 2), True), ("xD", -.5 + 2 * (k % 2), True), ("xB", -1.0 + 2 * (k % 2), True), ("xC", 0.0, k < 60)):
            if use: F.append(dict(id=f"SYN{k}", 形=form, 入り直し="無し", R=r, 入った時刻=str(t), 入った値段=100.0, 損切り=99.9))
    C = compare(pd.DataFrame(F), pd.DataFrame(dict(id=[f"SYN{k}" for k in range(80)])), boot=2000).set_index("形")
    for label, ok in (("xD 差 +0.5・効いた", abs(C.at["xD", "差R"] - .5) < 1e-9 and C.at["xD", "判定"] == "効いたと言える" and C.at["xD", "同じ場面"] == 80),
                      ("xB 差 0・まだ", C.at["xB", "差R"] == 0 and C.at["xB", "判定"] == "まだ言えない"), ("xC 回数が足りない", C.at["xC", "判定"] == "回数が足りず決められない"),
                      ("割り増しの数 3", C.at["xD", "比べた形の数"] == 3)):
        ng += not ok; print("合" if ok else "違", "比べ", label)
    print("違い", ng)


if __name__ == "__main__":
    {"test": test, "lines": lines_check, "sources": sources}[sys.argv[1]]()
