"""実験。観測専用 / READY通知不可 / 売買未使用。手順FH: 数える 2,575 行(主・重ね)を id の順に 1 枚 6 場面で全部見る紙。step_dg_sheet.py を写して直した物(元は変えない)。
1 場面 = 上 1時間足 60 本・下 5分足 72 本(K14 が × の場面は下が K14 の足で、割った足まで延ばす)+右に 45 項目の ○×。**入る時刻までに閉じた足だけ**。勝ち負けは読まない。
○× は tables/step_ck_items3.csv.gz。まだ無い時は step_ck_plan3.csv の元の列を直に読む(上書きは未反映)。無い列は「未」。
python3 -B code/step_fh_sheets.py prep 分け 分けの数     線と足を控える(重いのはここだけ)
python3 -B code/step_fh_sheets.py sheet 番号 [番号 …]    番号の枚を描く(同じ名前があれば描かない)
nice python3 -B code/step_fh_sheets.py run k 4 秒        番号を 4 で割った余り k の枚を、秒の間だけ描く
python3 -B code/step_fh_sheets.py sample                  見本 2 枚(つないだ表が無くても描く)
python3 -B code/step_fh_sheets.py fill                   描いた後、見た記録の表(looked_gate の列)に絵の場所と指紋を入れる
python3 -B code/step_fh_sheets.py index                   紙の組み方(主は6つの時期から1場面ずつ→境目の主→重ね)の表 step_fh_index.csv と空の表 step_fh_look_template.csv
sheet・run は step_ck_items3 が無いと止まる。prep の控えは scratchpad(消えたら、また prep。4 つ並べて約 6 分)。"""
import pickle, re, sys, time, hashlib, importlib.util
from pathlib import Path
T0 = time.time(); sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]; TAB = HERE / "tables"


def _load(n, p):
    sp = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


picture_gate = _load("fhpg", ROOT / "scripts/picture_gate.py"); CHK = _load("fhck", HERE / "code/check_fixed_defects_by_designer.py")
sys.path.insert(0, str(HERE / "code"))
import step_fs9_read as NR
import numpy as np, pandas as pd
rd = CHK.rd
OUT = ROOT / "docs/research/v7_scenes/step_fh"; W = Path("/tmp/claude-0/s/297670254253/scratchpad/fh/v4")
JST = np.timedelta64(9, "h"); MIN = dict(M5=5, M15=15, H1=60); N = 6
DPI = 90
ITEMS = [f"K{int(k):02d}" for k in "1 2 3 5 6 7 8 9 10 13 14 15 17 18 20 22 23 24 25 27 28 29 30 31 33 34 36 38 39 40 41 42 43 44 45 47 48 49 50 52 53 54 56 57 59".split()]
assert len(ITEMS) == 45


def main_rows():
    m = rd("step_dw7_main"); return m[m["組_合わせ"].isin(["主", "重ね"]) & m["形"].isin(["e2", "c_cf"])].sort_index()


P = 6


def sha(*paths):
    return hashlib.sha256(b"".join(p.read_bytes() for p in paths)).hexdigest()[:16]


def prep_key():
    """控え(線・足)を作った元の指紋。元の表が変わると違う値になり、控えは使わせない。○×の答えは控えに入れない。"""
    M = main_rows()[["形", "向き", "入る時刻_utc"]]
    rows = hashlib.sha256(M.to_csv().encode()).hexdigest()[:8]
    return rows + sha(*[TAB / f"{n}.csv.gz" for n in ("step_cy_trades", "step_bl_tri", "step_cx2_tri_confirmed", "step_bj_pre", "step_bj_e2", "step_fs8_names", "step_fs9_scene_names")], Path(C_D65))


def answer_key():
    """紙に出る値(値段と○×)の指紋。絵の中に控え、変わった枚は描き直す(前の絵は残す)。"""
    T = TAB / "step_ck_items3.csv.gz"
    src = [T] if T.exists() else [TAB / "step_ck_plan3.csv"]
    return sha(TAB / "step_dw7_main.csv.gz", TAB / "step_fa2_cols.csv.gz", TAB / "step_fo_cols.csv.gz", TAB / "step_fw_k36why.csv.gz", *([FR5] if FR5.exists() else []), TAB / "step_fh_index.csv", *src) if (TAB / "step_fh_index.csv").exists() else "index無し"


C_D65 = str(HERE / "code/step_d65_cols.py")
FR5 = TAB / "step_fr5_brk.csv.gz"                     # BI が直している抜けの始まり。出来たらこちらから数える(列名は「抜けの始まり」の想定)


def breaks():
    """-> {id: 抜けの始まりの足の終わり}。FR5 の表があればその列、無い行は step_fo_cols の K27_抜けた足。"""
    got = rd("step_fo_cols")["K27_抜けた足"].to_dict()
    if FR5.exists():
        X = rd("step_fr5_brk")
        if "抜けの始まり" not in X.columns: sys.exit(f"step_fr5_brk に列「抜けの始まり」が無い: {list(X.columns)}")
        got.update({i: v for i, v in X["抜けの始まり"].items() if v})
    return got


def hi_bars(d):
    W.mkdir(parents=True, exist_ok=True)
    (W / "bars_hi.tmp").write_bytes(pickle.dumps({tf: (tuple(np.asarray(v) for v in d.arr[tf]), np.asarray(d.end[tf])) for tf in ("H4", "D", "W")})); (W / "bars_hi.tmp").replace(W / "bars_hi.pkl")


def periods(M, drop):
    """主を時刻の順に 6 つの時期に切る(境目の主を外した後がほぼ同じ数)。境目は、等分の所の前後 8 件の中で、時刻の間が一番空いた所。drop = 時期ごとの外す数の見込み。"""
    rows = sorted(M.index[M["組_合わせ"] == "主"], key=lambda i: (M.at[i, "入る時刻_utc"], i)); n = len(rows)
    t = np.array([M.at[i, "入る時刻_utc"] for i in rows], dtype="datetime64[m]"); cuts = [0]
    for k in range(1, P):
        c = round((n - sum(drop)) * k / P) + sum(drop[:k]); cuts.append(max(range(c - 8, c + 9), key=lambda q: (t[q] - t[q - 1], -abs(q - c))))
    cuts.append(n)
    return [rows[cuts[k]:cuts[k + 1]] for k in range(P)]


def seen_by(b, sheets):
    """-> {id: (枚, 番)}: その場面の入った後 24 時間以内の足が、前の枚か同じ枚の絵(1時間足と下の段の、描く足の範囲)に写る、最初の所。伏せの場面は描かないので数えない。"""
    day = np.timedelta64(24, "h"); ids = [i for sh in sheets for i in sh]
    T = {i: np.datetime64(b.M.at[i, "入る時刻_utc"], "ns") for i in ids}; tv = np.array([T[i] for i in ids]); when = tv.astype("int64")
    first = {}
    for no, sh in enumerate(sheets, 1):
        for slot, j in enumerate(sh, 1):
            if j in b.hidden: continue
            for tf, a_, n in b.panels(j):
                end = b.bars[tf][1][a_:n]; k = np.searchsorted(end, tv, "right")          # その場面の入る時刻より後に終わる最初の足
                ok = k < len(end); ok[ok] = end[k[ok]] - np.timedelta64(MIN[tf], "m") < tv[ok] + day
                for q in np.flatnonzero(ok):
                    i = ids[q]
                    if i != j and i not in b.hidden: first.setdefault(i, (no, slot, None))
    at = {i: (no, slot) for no, sh in enumerate(sheets, 1) for slot, i in enumerate(sh, 1)}
    return {i: (v[0], v[1]) for i, v in first.items() if v[0] <= at[i][0]}


def layout(b):
    """-> (紙の一覧, {id: 時期}, 隠し読みでない主の id)。主(各時期から 1 場面ずつ)→ 境目の主(先が写る物)→ 重ね。"""
    M = b.M; drop = [0] * P; best = None
    for _ in range(4):                                         # 外す数を見込んで切り直し、枚が一番少ない切り方を残す
        per = periods(M, drop); out = set()
        while True:
            streams = [[i for i in rows if i not in out] for rows in per]
            sheets = [[s[k] for s in streams if k < len(s)] for k in range(max(map(len, streams)))]
            seen = seen_by(b, sheets)
            if not seen: break
            out |= set(seen)
        drop = [len(out & set(rows)) for rows in per]
        if best is None or (len(sheets), len(out)) < (len(best[1]), len(best[2])): best = (per, sheets, out)
    per, sheets, out = best; period = {i: k + 1 for k, rows in enumerate(per) for i in rows}
    key = lambda i: (M.at[i, "入る時刻_utc"], i)
    for group in (sorted(out, key=key), sorted(M.index[M["組_合わせ"] == "重ね"], key=key)):
        sheets += [group[k:k + N] for k in range(0, len(group), N)]
    assert sorted(i for sh in sheets for i in sh) == sorted(M.index)
    return sheets, period, out


def write_index():
    b = Book(need_items3=False); sheets, period, out = layout(b); seen = seen_by(b, sheets)
    rows = [dict(枚=no, 番=slot, id=i, 組=b.M.at[i, "組_合わせ"], 時期=period.get(i, ""), 伏せ="○" if i in b.hidden else "",
                 隠し読み="○" if b.M.at[i, "組_合わせ"] == "主" and i not in out and i not in b.hidden else "×",
                 先に見える="○" if i in seen else "", 写る枚=seen[i][0] if i in seen else "", 写る番=seen[i][1] if i in seen else "")
            for no, sh in enumerate(sheets, 1) for slot, i in enumerate(sh, 1)]
    X = pd.DataFrame(rows); X.to_csv(TAB / "step_fh_index.csv", index=False)
    f = TAB / "step_fh_look_template.csv"
    if f.exists() and "enter" in f.open().readline() and (pd.read_csv(f, dtype=str, keep_default_na=False).enter != "").any(): sys.exit("見た記録が書いてある表があるので上書きしない")
    X[["id", "枚", "番"]].rename(columns=dict(id="name")).assign(picture="", sha256="", enter="", reason="")[["name", "picture", "sha256", "enter", "reason", "枚", "番"]].to_csv(f, index=False)
    main = X[X.組 == "主"]; blind = X[X.隠し読み == "○"]
    print("対応表", len(X), "行", X.枚.max(), "枚 | 隠し読みの主", len(blind), "行", blind.枚.min(), "〜", blind.枚.max(), "枚", "| 境目で外した主", len(out), "枚", int(main[main.id.isin(out)].枚.min()), "〜", int(main[main.id.isin(out)].枚.max()),
          "| 重ねの最初の枚", int(X[X.組 == "重ね"].枚.min()), "| 主の伏せ", int((main.伏せ == "○").sum()))
    print("隠し読みの主で先に見える", int((blind.先に見える == "○").sum()), "| 主の全部で先に見える", int((main.先に見える == "○").sum()), "| 6 未満の主の枚", int((blind.groupby("枚").size() < 6).sum()))


def hidden():
    """最後の確かめ用の場面と、隠して読んだ場面(step_dg_sheet.banned と同じ)。絵にしない。"""
    pat = r"\b(?:BL|R|X)\d{4}\b"; got = set(re.findall(pat, (HERE / "FINAL32.md").read_text()))
    for f in (HERE / "notes").glob("*.md"):
        for line in f.read_text().splitlines():
            if "最後の" in line: got |= set(re.findall(pat, line))
    got |= set(pd.read_csv(TAB / "step_dd_blind_key_after.csv", comment="#", dtype=str).id)
    got |= set(_load("fhbn", HERE / "code/step_cz_bn.py").banned())
    got = {i.replace("_cf", "") for i in got}
    return got | {i + "_cf" for i in got}                    # 三角は確かめ後(_cf)の id でも伏せる


def prep(k, n):
    C = _load("fhd65", HERE / "code/step_d65_cols.py"); c = C.Ctx(); d, NS = c.d, C.NS; W.mkdir(parents=True, exist_ok=True)
    key = prep_key()
    if k == 0:
        (W / "bars.tmp").write_bytes(pickle.dumps({tf: (tuple(np.asarray(v) for v in d.arr[tf]), np.asarray(d.end[tf])) for tf in MIN})); (W / "bars.tmp").replace(W / "bars.pkl"); hi_bars(d)
    M = main_rows(); _ = c.S
    cy = c.T.set_index("id")["線の種類"]; e5 = d.end["M5"]; out = {}
    for i, r in M.iloc[k::n].iterrows():
        T = NS(r["入る時刻_utc"]); back = None; name = ""
        if r["形"] == "c_cf":
            j = i[:-3]; fns = [c.tri_fn(j, True), c.tri_fn(j, False)]; name = f"三角の線({NR.tri(i)}・上下2本)"; q = c.bl.loc[j]
            anchors = [(q.tf, q[f"{u}_{x}_t"], float(q[f"{u}_{x}_px"])) for u in ("upper", "lower") for x in "ab"]
        else:
            x, G, B3 = c.S[i]; s = C.J.scene(d, x, G, B3[i]); fns = [s["fn"]]; back = NS(s["r"].after_touch_t); z = s["r"]
            name = cy.get(i, "") or c.pre.at[i, "line_name"]
            if name == "型の線:型なしの線": name = "線(型なし)"
            name = NR.scene(i, name)                                              # 三角・ウェッジは FS8 の新しい名前
            anchors = [(z.tf, str(t)[:16], float(v)) for t, v in ((z.a_t, z.a_px), (z.b_t, z.b_px)) if str(t) and str(v)]
        lines = {}
        for tf, nb in (("H1", 60), ("M5", 330), ("M15", 330)):
            n_ = d.n_at(tf, T); end = d.end[tf][max(0, n_ - nb):n_]
            lines[tf] = [np.array([float(fn(int(np.searchsorted(e5, t, "right")) - 1)) if t >= e5[0] else np.nan for t in end]) for fn in fns]
        n5 = d.n_at("M5", T); q0 = int(np.searchsorted(c.mt, T, "left"))          # 入る値段が付く 1 分の始値の時の 買値と売値の差
        out[i] = dict(name=name, back=back, lines=lines, anchors=anchors, atr5=float(d.X["atr"]["M5"][n5 - 1]), line_now=[float(fn(n5 - 1)) for fn in fns],
                      spread=round(float(c.sp[q0]) * 100, 1) if q0 < len(c.mt) else None)
    (W / f"scene_{k}.tmp").write_bytes(pickle.dumps(dict(key=key, n=n, scenes=out))); (W / f"scene_{k}.tmp").replace(W / f"scene_{k}.pkl")
    print("prep", k, len(out), round(time.time() - T0), "秒")


def wrap(t, width=90):
    """絵の右端から字が出ないように、全角を 2 と数えて折る(切れ目は ( か / の前)。"""
    size = lambda v: sum(1 if ord(c) < 128 else 2 for c in v)
    if size(t) <= width: return [t]
    cuts = [m.start() for m in re.finditer(r"\(元| / | 損切りは幅", t) if size(t[:m.start()]) <= width]
    k = cuts[-1] if cuts else next(n for n in range(len(t), 0, -1) if size(t[:n]) <= width)
    return [t[:k], *wrap(t[k:].lstrip(" /"), width)]


class Book:
    def __init__(self, need_items3=True):
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        from matplotlib import font_manager
        fonts = sorted((f for f in font_manager.findSystemFonts() if "ipag" in f.lower() or "NotoSansCJK" in f), key=lambda f: (not f.lower().endswith("ipagp.ttf"), f))     # いつも同じ字
        font_manager.fontManager.addfont(fonts[0]); plt.rcParams["font.family"] = font_manager.FontProperties(fname=fonts[0]).get_name()
        for k in ("text.antialiased", "lines.antialiased", "patch.antialiased"): plt.rcParams[k] = False      # 1 枚 90KB 以下にするため(字と線の縁をぼかさない)
        self.mpl, self.plt = matplotlib, plt
        self.bars = pickle.loads((W / "bars.pkl").read_bytes()); self.S = {}
        key = prep_key()
        for p in sorted(W.glob("scene_*.pkl")):
            z = pickle.loads(p.read_bytes())
            if z["key"] != key: sys.exit(f"控え {p.name} が今の表と合わない → {W} を消して prep をやり直す")
            self.S.update(z["scenes"])
        self.M = main_rows(); self.hidden = hidden(); self.fa2 = rd("step_fa2_cols"); self.brk = breaks(); self.why = rd("step_fw_k36why")
        if not (W / "bars_hi.pkl").exists(): sys.exit("bars_hi.pkl が無い → python3 -B code/step_fh_sheets.py hi")
        self.bars.update(pickle.loads((W / "bars_hi.pkl").read_bytes()))
        miss = [i for i in self.M.index if i not in self.S]
        if miss: sys.exit(f"控えが足りない {len(miss)} 場面 → prep")
        core = pd.read_csv(HERE.parent / "materials/CORE.csv", comment="#", dtype=str).set_index("id")["step"]
        self.order = sorted(ITEMS, key=lambda k: (int(core[k]) if core[k].isdigit() else 99, ITEMS.index(k))); self.step = {k: (core[k] if core[k].isdigit() else "他") for k in ITEMS}
        plan = not (TAB / "step_ck_items3.csv.gz").exists()
        if plan and need_items3: sys.exit("tables/step_ck_items3.csv.gz が無いので描かない")
        T = CHK.Table(plan); self.source = "つなぐ前の元の列" if plan else "step_ck_items3"
        self.ids = list(self.M.index); self.ox = pd.DataFrame({c: self.column(T, c) for c in ITEMS}).loc[self.ids]
        f = TAB / "step_fh_index.csv"; self.index = pd.read_csv(f, dtype=str, keep_default_na=False) if f.exists() else None

    def column(self, T, col):
        if not T.plan: return T.X[col].reindex(T.ids).fillna("") if col in T.X else pd.Series("", index=T.ids)
        out = pd.Series("", index=T.ids, dtype=object)
        for p in T.P:
            if p["項目"] != col or p["種類"] != "答え": continue
            ii = T.ids[T.B.loc[T.ids, "形"] == p["形"]]
            for name in p["元の表"].split("+"):
                try: t = T.B if name == "@土台" else T.src(name); got = ii[ii.isin(t.index)]; out[got] = t.loc[got, p["列"]]
                except (StopIteration, KeyError): pass                  # 表か列がまだ無い -> 未
        return out

    def k14(self, i):
        """K14 が × の行だけ -> dict(tf, px, pivot, brk, pips)。割った足が表に無ければ brk=None。"""
        if self.ox.at[i, "K14"] != "×" or i not in self.fa2.index: return None
        a = self.fa2.loc[i]; tf = a["K14_足"]; ns = lambda s: np.datetime64(s, "ns") if s else None
        if not a["K14_main_値段"]: return None
        o = dict(tf=tf, px=float(a["K14_main_値段"]), pivot=ns(a["K14_main_山谷の足"]), brk=ns(a["K14_main_割った足"]), pips=None)
        if o["brk"] is not None:
            (arr, end) = self.bars[tf]; q = int(np.searchsorted(end, o["brk"])); sg = 1 if self.M.at[i, "向き"] == "買い" else -1
            assert end[q] == o["brk"]; o["pips"] = round(float(sg * (o["px"] - arr[3][q]) * 100), 1); o["q"] = q
            assert o["pips"] > -.05, (i, o["pips"])
        return o

    def panels(self, i):
        """絵に描く足の範囲 -> [(足, 始め, 終わり)](上 1時間足・下)。"""
        k14 = self.k14(i); T = np.datetime64(self.M.at[i, "入る時刻_utc"], "ns"); out = []
        for tf, n_bars, k in (("H1", 60, None), (k14["tf"] if k14 else "M5", 72, k14)):
            n = int(np.searchsorted(self.bars[tf][1], T, "right"))
            if k and k["brk"] is not None: n_bars = min(max(n_bars, n - k["q"] + 6), 320)
            out.append((tf, max(0, n - n_bars), n))
        return out

    def sheets(self):
        return [g.sort_values("番", key=lambda v: v.astype(int)).id.tolist() for _, g in self.index.groupby(self.index.枚.astype(int), sort=True)]

    def wall_points(self, i):
        """利確の値段の元になった山谷 -> [(足, 足の終わりの時刻 or None)]。入る時刻までに右の 2 本が閉じた山谷で、値段が同じ一番新しい物。"""
        r = self.M.loc[i]; sg = 1 if r["向き"] == "買い" else -1; tp = float(r["利確"]); T = np.datetime64(r["入る時刻_utc"], "ns"); out = []
        for kind in r["利確の種類"].split("・"):
            tf = "H1" if "1時間足" in kind else "H4" if "4時間足" in kind else "D" if "日足" in kind else "W" if "週足" in kind else None
            if tf is None: continue
            (arr, end) = self.bars[tf]; n = int(np.searchsorted(end, T, "right")); piv = []
            k = 5 if tf == "D" else 2; sides = (1, -1) if tf in ("D", "W") else (sg,)      # 日足・週足の壁は山と谷の両方(stops.dw_swings)
            for side in sides:
                x = side * arr[1 if side > 0 else 2][:n]
                piv += [j for j in np.flatnonzero(np.abs(x - side * tp) <= .0015) if k <= j <= n - 1 - k and x[j] >= x[j - k:j + k + 1].max() - 1e-9]
            piv.sort()
            out.append((tf, end[piv[-1]] if piv else None))
        return out

    def outside(self, ax, i, tf="H1"):
        """上の段に、利確の壁の山谷(丸。絵の外なら矢印と日時)と、絵に写らない線の元の山谷(左端に矢印と日時)。"""
        r = self.M.loc[i]; s = self.S[i]; sg = 1 if r["向き"] == "買い" else -1; tp = float(r["利確"])
        arr, end = self.bars[tf]; _t, a, n = self.panels(i)[0]; end = end[a:n]; first = end[0] - np.timedelta64(MIN[tf], "m")
        tfj = dict(M5="5分", M15="15分", H1="1時間", H4="4時間", D="日", W="週")
        day = lambda t: pd.Timestamp(t + JST).strftime("%y/%m/%d" if pd.Timestamp(t).year else "%m/%d")
        gone, seen = [], []
        for wtf, t in self.wall_points(i):
            if t is None: continue
            if t > first: ax.plot([int(np.searchsorted(end, t, "left"))], [tp], "o", mfc="none", mec="#2ca02c", mew=2, ms=11, zorder=5); seen.append(f"{tfj[wtf]}足 {day(t)}")
            else: gone.append(f"{tfj[wtf]}足 {day(t)}")
        word = "山谷"
        if gone or seen: ax.text(.995, tp + sg * (ax.get_ylim()[1] - ax.get_ylim()[0]) * .045, ("◀ " if gone else "") + f"壁の{word}: " + "・".join(dict.fromkeys(gone + seen)), color="#1a6e1a", fontsize=8.5, bbox=dict(fc="white", ec="none", pad=.5), ha="right", va="bottom" if sg > 0 else "top", transform=ax.get_yaxis_transform(), zorder=6)
        lo, hi = ax.get_ylim(); used = []
        pts = list(enumerate(s["anchors"]))
        for q, (_f, t, v) in pts:
            t = np.datetime64(t, "ns")
            if any(np.datetime64(t, "ns") > self.bars[p][1][a_] - np.timedelta64(MIN[p], "m") for p, a_, _n in self.panels(i)): continue      # どちらかの段に写る
            line = s["lines"][tf][q // 2 if len(s["lines"][tf]) > 1 else 0][-len(end):]
            y = float(np.clip(line[0] if np.isfinite(line[0]) else v, lo + (hi - lo) * .04, hi - (hi - lo) * .16))
            text = f"◀ {day(t)} {pd.Timestamp(t + JST).strftime('%H:%M')} {v:.2f}"
            if text in used: continue
            while any(abs(y - u) < (hi - lo) * .07 for u in [float(z) for z in used if isinstance(z, float)]): y += (hi - lo) * .075
            used += [text, y]
            ax.text(.006, y, text, color="#000000", fontsize=8.5, bbox=dict(fc="#ffe0b2", ec="none", pad=.5), ha="left", va="bottom", transform=ax.get_yaxis_transform(), zorder=6)

    def draw(self, ax, i, tf, k14=None):
        r = self.M.loc[i]; s = self.S[i]; T = np.datetime64(r["入る時刻_utc"], "ns"); sg = 1 if r["向き"] == "買い" else -1
        arr, end_all = self.bars[tf]; _tf, a, n = self.panels(i)[0 if tf == "H1" else 1]; assert _tf == tf
        o, h, l, cl = (v[a:n] for v in arr); end = end_all[a:n]
        assert end[-1] <= T, (i, tf, "入った後の足が混じる")
        x = np.arange(len(o)); col = np.where(cl >= o, "#d62728", "#1f77b4")
        ax.vlines(x, l, h, color=col, lw=.8, zorder=2)
        body = np.minimum(o, cl); ax.vlines(x, body, body + np.maximum(np.abs(cl - o), 2e-3), color=col, lw=max(.9, .7 * 235 / (len(o) + 2)), zorder=2)
        px, stop, tp = (float(r[k]) for k in ("入る値段", "損切り", "利確"))
        vals = [h.max(), l.min(), px, stop, tp] + ([k14["px"]] if k14 else [])
        pad = (max(vals) - min(vals)) * .14; lo, hi = min(vals) - pad, max(vals) + pad
        for y in s["lines"][tf]:
            y = y[-len(o):]; assert len(y) == len(o), (i, tf, len(y), len(o))
            ax.plot(x, y, color="#ff7f0e", lw=1.6, zorder=3)
        for atf, t, v in s["anchors"]:                              # 線の元の山谷(足の中に入る時だけ印)
            t = np.datetime64(t, "ns"); k = int(np.searchsorted(end, t, "left"))
            if k < len(end) and t > end[0] - np.timedelta64(MIN[tf], "m") and lo <= v <= hi: ax.plot([k], [v], "o", mfc="none", mec="#ff7f0e", mew=1.8, ms=11, zorder=4.5)
        for v, color in ((px, "#000000"), (stop, "#e60000"), (tp, "#2ca02c")): ax.axhline(v, color=color, lw=1.2, zorder=1.5)
        off = (hi - lo) * .05
        brk = self.brk.get(i, ""); brk = np.datetime64(brk, "ns") if brk else None
        for t, shape, color in ((brk, "^" if sg > 0 else "v", "#7b2cbf"), (s["back"], "o", "#8c564b")):
            if t is None or t > T or t <= end[0] - np.timedelta64(MIN[tf], "m"): continue
            k = int(np.searchsorted(end, t, "left"))
            if k >= len(end): continue
            y = l[k] - off if sg > 0 else h[k] + off
            if color == "#8c564b": y -= sg * off
            ax.plot([k], [y], shape, color=color, ms=8, zorder=4, ls="none")
        if k14:
            j = 0 if k14["pivot"] is None else int(np.searchsorted(end, k14["pivot"], "left"))
            ax.hlines(k14["px"], j, len(o) - 1, color="#008b8b", lw=1.5, ls="--", zorder=3.5)
            if k14["brk"] is not None and k14["brk"] >= end[0]:
                k = int(np.searchsorted(end, k14["brk"])); assert end[k] == k14["brk"] <= T
                ax.plot([k], [cl[k]], "X", color="#008b8b", mec="#000000", ms=11, zorder=5, ls="none"); ax.axvline(k, color="#008b8b", lw=.8, ls=":", zorder=1)
        ax.set_ylim(lo, hi); ax.set_xlim(-1, len(o) + .5)
        ticks = [0, len(o) // 2, len(o) - 1]
        ax.set_xticks(ticks); ax.set_xticklabels([pd.Timestamp(end[k] + JST).strftime("%m/%d %H:%M") for k in ticks], fontsize=8)
        for lab, ha in zip(ax.get_xticklabels(), ("left", "center", "right")): lab.set_horizontalalignment(ha)
        ax.tick_params(axis="y", labelsize=8); ax.yaxis.set_major_formatter(self.mpl.ticker.FormatStrFormatter("%.2f"))
        ax.text(.005, .99, dict(H1="1時間足", M5="5分足", M15="15分足")[tf], transform=ax.transAxes, va="top", ha="left", fontsize=10, bbox=dict(fc="white", ec="none", alpha=.7, pad=1))

    def sheet(self, ids, path, title):
        plt = self.plt; fig = plt.figure(figsize=(22, 15.2), dpi=DPI)
        outer = fig.add_gridspec(2, 3, left=.028, right=.994, top=.855, bottom=.022, wspace=.1, hspace=.36)
        for slot, i in enumerate(ids):
            cell = outer[slot].subgridspec(1, 2, width_ratios=[3.5, 1], wspace=.02); inner = cell[0].subgridspec(2, 1, hspace=.24)
            ax = [fig.add_subplot(inner[k]) for k in (0, 1)]; side = fig.add_subplot(cell[1]); side.axis("off")
            if i in self.hidden:
                for a_ in ax: a_.axis("off")
                ax[0].text(.5, .5, f"{slot + 1}) {i}\n伏せ(最後の確かめ用・隠し読み)", ha="center", va="center", fontsize=14, transform=ax[0].transAxes); continue
            r = self.M.loc[i]; sg = 1 if r["向き"] == "買い" else -1; px, stop, tp = (float(r[k]) for k in ("入る値段", "損切り", "利確")); k14 = self.k14(i)
            self.draw(ax[0], i, "H1"); self.outside(ax[0], i)
            self.draw(ax[1], i, k14["tf"] if k14 else "M5", k14)
            try:
                ok, risk, gain, rr = picture_gate.check(sg, px, stop, tp); sizes = f"損切り {risk} pips / 利確 {gain} pips({rr:.2f}倍)"
            except ValueError:
                ok, sizes = False, "損切りが置けない"
            when = pd.Timestamp(np.datetime64(r["入る時刻_utc"], "ns") + JST).strftime("%Y/%m/%d %H:%M")
            ax[0].set_title(f"{'' if ok else '【見送り】'}{slot + 1}) {i}  {r['向き']}  日本 {when}\n{sizes}\n" + "\n".join(q for t in self.facts(i) for q in wrap(t)), fontsize=10.5, loc="left", color="black" if ok else "#c00000", linespacing=1.25)
            if k14:
                word = "押し安値" if sg > 0 else "戻り高値"
                if k14["brk"] is None: t = f"K14×: {word} {k14['px']:.3f}(点線)。割った足は表に無い"
                else:
                    out_ = "(窓の外)" if k14["brk"] < self.bars[k14["tf"]][1][max(0, int(np.searchsorted(self.bars[k14['tf']][1], np.datetime64(r['入る時刻_utc'], 'ns'), 'right')) - 320)] else ""
                    t = f"K14×: {word} {k14['px']:.3f} を {pd.Timestamp(k14['brk'] + JST).strftime('%m/%d %H:%M')} の終値で{k14['pips']}pips{'割れ' if sg > 0 else '超え'}{out_}"
                ax[1].set_title(t, fontsize=9.5, loc="left", color="#006d6d")
            mark = {"○": "○", "×": "×", "対象外": "外", "まだ": "まだ", "分からない": "?", "": "未"}
            marks = [mark.get(v, v[:2]) for v in self.ox.loc[i, self.order]]
            side.text(.02, 1.0, f"45項目(手順の順)\n○{marks.count('○')} ×{marks.count('×')} 他{45 - marks.count('○') - marks.count('×')}", fontsize=10, va="top", transform=side.transAxes)
            lab = [f"{self.step[k]:>2} {k}" for k in self.order]
            for col in (0, 1):
                part = list(zip(lab, marks))[col * 23:(col + 1) * 23]
                for color, want, weight in (("#c00000", lambda m: m == "×", "bold"), ("#000000", lambda m: m == "○", "normal"), ("#888888", lambda m: m not in "○×", "normal")):
                    side.text(-.02 + .53 * col, .93, "\n".join(f"{k} {m}" if want(m) else "" for k, m in part), fontsize=9, va="top", linespacing=1.33, transform=side.transAxes, color=color, fontweight=weight, gid="ox")
        fig.suptitle(f"実験・観測専用(入ってよいではない)  {title}   橙=線  橙の丸=線の元の山谷  黒=入る値段  赤=損切り  緑=利確  紫の三角=抜けた足  茶の丸=戻った足  日本時間・入る時刻までの足だけ\n"
                     f"○×の出どころ: {self.source}  外=対象外  ?=分からない  未=列がまだ無い", fontsize=12.5, y=.992)
        fig.canvas.draw(); hit = overlaps(self.mpl, fig)
        from PIL import Image
        img = Image.fromarray(np.asarray(fig.canvas.buffer_rgba())[..., :3].copy()); plt.close(fig)       # 描き直さない
        from PIL.PngImagePlugin import PngInfo
        meta = PngInfo(); meta.add_text("fh_key", answer_key())
        img.quantize(palette=palette(), dither=Image.Dither.NONE).save(path, optimize=True, pnginfo=meta)
        return hit

    def facts(self, i):
        """絵の上の 3 行。線の元 / 線から入る所・損切り・利確の壁 / 抜けてからの動き。入る時刻までの値だけ。"""
        r = self.M.loc[i]; s = self.S[i]; sg = 1 if r["向き"] == "買い" else -1; T = np.datetime64(r["入る時刻_utc"], "ns")
        px, stop = float(r["入る値段"]), float(r["損切り"]); a5 = s["atr5"] * 100
        ln = s["line_now"][0 if sg > 0 or len(s["line_now"]) == 1 else 1]; gap = sg * (px - ln) * 100
        jst = lambda t: pd.Timestamp(np.datetime64(t, "ns") + JST).strftime("%m/%d %H:%M")
        tfj = dict(M5="5分", M15="15分", H1="1時間", H4="4時間", D="日")
        pts = s["anchors"] if len(s["anchors"]) <= 2 else s["anchors"][:2] if sg > 0 else s["anchors"][2:]
        made = "・".join(dict.fromkeys(f"{jst(t)} {v:.2f}" for _f, t, v in pts))
        one = f"橙の線 = {s['name']}(元: {tfj.get(pts[0][0], pts[0][0]) + '足 ' if pts else ''}{made})"
        two = (f"入る所は線から抜けた側へ{gap:+.1f}pips(普段の幅の{gap / a5:+.1f}本分) 損切りは幅の{abs(px - stop) * 100 / a5:.1f}本分・線の裏{sg * (ln - stop) * 100:+.1f}pips")
        brk = self.brk.get(i, ""); tail = "抜けた足なし"
        if brk:
            arr, end = self.bars["M5"]; k = int(np.searchsorted(end, np.datetime64(brk, "ns"), "left")); n = int(np.searchsorted(end, T, "right"))
            if k < n: tail = f"抜け後{n - 1 - k}本 最大{(max(arr[1][k:n].max() * sg, arr[2][k:n].min() * sg) - ln * sg) * 100:.1f}pips先まで"
        three = f"利確の壁={r['利確の種類']} / {tail} / 買値と売値の差{s['spread']}pips"
        w = self.why.loc[i]
        return [one, two, three, f"K36 {w['K36_turn']}: {w['理由']}"]

    def number(self, no):
        """同じ値で描いた絵があれば描かない。値が変わっていたら前の絵を残して _v2…。"""
        key = answer_key(); path = OUT / f"FH_{no:04d}.png"; k = 2
        while path.exists():
            from PIL import Image
            if Image.open(path).text.get("fh_key") == key: return None
            path = OUT / f"FH_{no:04d}_v{k}.png"; k += 1
        S = self.sheets(); return self.sheet(S[no - 1], path, f"FH {no:04d} / {len(S):04d}")

    def check_blind(self):
        """描く前の確かめ: 隠し読みと書いた場面の先が、前の枚・同じ枚に写らないこと(K14 の列が替わると下の段の足の数が変わる)。"""
        bad = set(seen_by(self, self.sheets())) & set(self.index.id[self.index.隠し読み == "○"])
        if bad: sys.exit(f"先が写る隠し読みの場面がある {len(bad)}: {sorted(bad)[:5]} → index を作り直す")


def palette():
    from PIL import Image
    base = ("#000000", "#e60000", "#2ca02c", "#ff7f0e", "#d62728", "#1f77b4", "#7b2cbf", "#8c564b", "#c00000", "#008b8b")
    cols = [(g, g, g) for g in range(0, 256, 17)]
    for c in base:
        rgb = [int(c[i:i + 2], 16) for i in (1, 3, 5)]
        cols += [tuple(round(255 + (v - 255) * a) for v in rgb) for a in (1, .75, .5, .25)]
    flat = [v for c in cols for v in c]; p = Image.new("P", (1, 1)); p.putpalette(flat + flat[-3:] * (256 - len(cols)))
    return p


def overlaps(mpl, fig):
    """-> (重なった字の組, はみ出した字)"""
    rend = fig.canvas.get_renderer(); texts = [t for t in fig.findobj(mpl.text.Text) if t.get_visible() and t.get_text().strip()]
    for ax in fig.axes:
        for axis, lim in ((ax.xaxis, ax.get_xlim()), (ax.yaxis, ax.get_ylim())):
            if not ax.axison: texts = [t for t in texts if t not in [tk.label1 for tk in axis.get_major_ticks()]]
            for tk in axis.get_major_ticks():
                if not min(lim) <= tk.get_loc() <= max(lim): texts = [t for t in texts if t is not tk.label1 and t is not tk.label2]
    box = [(t.get_text(), t.get_window_extent(rend), t.get_gid()) for t in texts]
    pairs = [(a[:25], b[:25]) for n, (a, p, g) in enumerate(box) for b, q, g2 in box[n + 1:] if not (g == g2 == "ox") and min(p.x1, q.x1) - max(p.x0, q.x0) > 1 and min(p.y1, q.y1) - max(p.y0, q.y0) > 1]
    gone = [t[:25] for t, p, _g in box if p.x0 < -1 or p.y0 < -1 or p.x1 > fig.bbox.width + 1 or p.y1 > fig.bbox.height + 1]
    return pairs, gone


def sample(book):
    """見本 2 枚。場面は id の sha256 の順に前から 12(伏せた場面と FINAL32 は入れない)。答えは今ある物なので「仮」。"""
    free = sorted((i for i in book.ids if i not in book.hidden), key=lambda i: hashlib.sha256(i.encode()).hexdigest())
    for s, ids in ((3, free[:6]), (4, free[6:12])):                       # _v5 = 壁の山谷・絵の外の線の元・K36 の理由を足した版
        p = OUT / f"FH_SAMPLE_{s:02d}_v5.png"; k = 6
        while p.exists(): p = OUT / f"FH_SAMPLE_{s:02d}_v{k}.png"; k += 1
        t = time.time(); pairs, gone = book.sheet(ids, p, f"【仮】FH 見本 {s}(○×は今ある答えで仮)")
        print(p.name, p.stat().st_size, "bytes", round(time.time() - t, 1), "秒 重なり", len(pairs), pairs[:4], "はみ出し", gone[:4])
        print("  ", ids)


def fill():
    """step_fh_look_template.csv に、描いた絵の場所と指紋を入れる(looked_gate の列の名前)。入る・理由は書き換えない。"""
    X = pd.read_csv(TAB / "step_fh_look_template.csv", dtype=str, keep_default_na=False); got = {}
    for p in sorted(OUT.glob("FH_[0-9]*.png"), key=lambda q: (q.stem[:7], len(q.stem), q.stem)): got[int(p.stem[3:7])] = p
    for n, r in X.iterrows():
        p = got.get(int(r.枚))
        if p is None or r.enter: continue
        X.at[n, "picture"] = str(p.relative_to(ROOT)); X.at[n, "sha256"] = hashlib.sha256(p.read_bytes()).hexdigest()
    X.to_csv(TAB / "step_fh_look_template.csv", index=False); print("絵が入った行", int((X.picture != "").sum()), "/", len(X))


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True); cmd = sys.argv[1]
    if cmd == "prep": prep(int(sys.argv[2]), int(sys.argv[3]))
    elif cmd == "index": write_index()
    elif cmd == "hi": hi_bars(_load("fhd65", HERE / "code/step_d65_cols.py").Ctx().d)
    elif cmd == "fill": fill()
    else:
        b = Book(need_items3=cmd != "sample"); print("読み込み", round(time.time() - T0, 1), "秒")
        if cmd == "sample": sample(b)
        elif cmd == "sheet":
            b.check_blind()
            for no in map(int, sys.argv[2:]):
                t = time.time(); h = b.number(no); print(no, "もうある" if h is None else f"{time.time() - t:.1f} 秒 重なり {len(h[0])} はみ出し {len(h[1])}")
        else:
            assert cmd == "run"; b.check_blind(); total = len(b.sheets()); k, n, sec = int(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4]); done = 0; bad = []
            for no in range(1, total + 1):
                if no % n != k: continue
                if time.time() - T0 > sec: break
                h = b.number(no)
                if h is None: continue
                done += 1
                if h[0] or h[1]: bad.append(no)
            print("分け", k, "描いた", done, "字の重なりがある枚", bad[:20], "まだ無い", sum(not (OUT / f"FH_{x:04d}.png").exists() for x in range(1, total + 1) if x % n == k))
