"""実験・観測専用 / READY通知不可 / 売買未使用。最後に 1 回だけ見る 20 場面の絵の道具(1 場面 = 2 枚。45 項目を 8 つのチャートと字の行にまとめる)。
勝ち負けは読まない・描かない。足は入る時刻までに始まった分だけ(作りかけの足は入る分の始値まで)。印は答えを作った表(TABLE_SOURCES.csv)の値をそのまま描く(表に無い線・点は描かない)。
試し: python3 -B code/step_f20_pics.py --out フォルダ 場面 …          (20 場面は読み込みの所で落とすので指定できない)
本番: python3 -B code/step_f20_pics.py --out フォルダ --final-20     (「描いて」と言われるまで使わない)
照らし合わせは描くたびに行い、フォルダの 場面.check.json に残す。同じ名前の絵があれば止まる。"""
import inspect
import hashlib, importlib.util, json, re, sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]; TAB = HERE / "tables"
sys.path.insert(0, str(ROOT / "scripts"))
import picture_gate as PG


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


SW = _load("f20_sw", "step_ck_swap4.py")          # 今の表の名前はつなぎの道具の一覧が正
K23_TABLE = SW.K23T


DB = _load("f20_db", "step_db_tri.py"); np, pd = DB.np, DB.pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.patches import Rectangle
from PIL import Image
for _f in fm.findSystemFonts():
    if "gothic" in _f.lower() or "cjk" in _f.lower():
        fm.fontManager.addfont(_f); plt.rcParams["font.family"] = fm.FontProperties(fname=_f).get_name(); break

FINAL_LINE = next(x for x in (HERE / "FINAL20B.md").read_text(encoding="utf-8").splitlines() if x.startswith("- 20 場面:"))     # 本文は読まない(F832)
FINAL = sorted(set(re.findall(r"\b(?:R\d{4}|X\d{4}|BL\d{4})(?:_cf)?\b", FINAL_LINE)))
assert len(FINAL) == 20, ("FINAL20B.md の場面が 20 でない", len(FINAL))
SIDE = sorted({y for x in (HERE / "FINAL20B.md").read_text(encoding="utf-8").splitlines() if x.startswith("- 一緒に見る三角") for y in re.findall(r"\bBL\d{4}(?:_cf)?\b", x)})   # 一緒に見る三角(20 に数えない)
_spec = importlib.util.spec_from_file_location("f20_last20", HERE.parents[1] / "tests/test_last20.py"); _t = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(_t)
assert {x.replace("_cf", "") for x in FINAL} == _t.reserved((HERE / "FINAL20B.md").read_text(encoding="utf-8")), "FINAL が tests/test_last20.py の reserved() と違う"
ITEMS = "K01 K02 K03 K05 K06 K07 K08 K09 K10 K13 K14 K15 K17 K18 K20 K22 K23 K24 K25 K27 K28 K29 K30 K31 K33 K34 K36 K38 K39 K40 K41 K42 K43 K44 K45 K47 K48 K49 K50 K52 K53 K54 K56 K57 K59".split()
CHARTS = {1: [("a", "日足", "K07 K10 K52 K57"), ("b", "4時間足", "K08 K09 K15 K31 K36"), ("c", "1時間足", "K29 K30 K40"), ("d", "場面の足", "K14")],
          2: [("e", "場面の足: 斜めの線・水平の線と帯", "K17 K18 K20 K22 K23"), ("f", "型", "K25 K33 K34 K38 K39"), ("g", "5分足: 抜けと戻り", "K24 K27 K28 K41 K42 K43"), ("h", "5分足と1分足: 入る値段・損切り・利確", "K53 K56")]}
BOTTOM = "K01 K02 K03 K05 K06 K13 K44 K45 K47 K48 K49 K50 K54 K59".split()
TFJ = {"M1": "1分足", "M5": "5分足", "M15": "15分足", "H1": "1時間足", "H4": "4時間足", "D": "日足", "W": "週足"}
TFR = {v: k for k, v in TFJ.items()}
KEEP = None                                   # 読んでよい場面。load_all の中で必ず設定する


def check_items(items):
    got = [k for p in CHARTS.values() for _c, _n, s in p for k in s.split()] + BOTTOM
    assert sorted(got) == sorted(items) and len(got) == len(set(got)), ("45 項目がちょうど 1 回ずつ並んでいない / 無い項目がある", sorted(set(items) ^ set(got)))


def read(path, **kw):
    """表を読むのはここだけ。読んでよい場面の行だけを残す(id の列が無い表は線の一覧なのでそのまま)。"""
    if "scene_lines" in str(path): kw["usecols"] = "time_utc side line_id type tf a_t a_px b_t b_px line_px".split()          # 後の足で埋まる列(after_)は読み込まない
    t = pd.read_csv(path, dtype=str, keep_default_na=False, comment="#", **kw)
    if "id" in t.columns and KEEP is not None and not str(path).endswith("TABLE_SOURCES.csv") and "scene_lines" not in str(path):
        t = t[t["id"].isin(KEEP)]
    return t


# 戻りの帯・K41 の鎖・言葉の表は、つなぐ側(step_ck_swap4 → step_ck_gbname)と同じ版を読む。下の絵の部品は元の名前のまま呼ぶ
ALIAS = {"step_gb5_cols": SW.GB, "step_gb_k31": SW.K31D, "step_fr7_cols": SW.FR, "step_fr8_cols": SW.K43T, "step_wk2_cols": SW.WK, "step_wd_words_v9": SW.WORDS}


def table(name, alias=True):
    if alias: name = ALIAS.get(name, name)
    f = TAB / f"{name}.csv.gz"
    return read(f if f.exists() else TAB / f"{name}.csv")


class Data:
    def __init__(self, ids, final=False, override=None):
        """override = {(id, 項目): 答え} は「替わった答えで止まるか」の試しだけに使う。"""
        global KEEP
        hit = sorted(i for i in ids if i.replace("_cf", "") in {x.replace("_cf", "") for x in FINAL + SIDE})
        assert final or not hit, ("最後の 20 場面は試しでは読まない", hit)
        assert not final or sorted(ids) == sorted(FINAL + SIDE), "本番は 20 場面と一緒に見る三角ちょうど"
        KEEP = set(ids) | {i[:-3] for i in ids if i.endswith("_cf")}
        check_items(ITEMS)
        self.ids = ids; self.d = DB.A.load()[2]
        self.items = table("step_ck_items3").set_index("id"); self.main = table("step_dw7_main").set_index("id")
        w = table("step_wd_words_v9"); self.words = {(r["id"], r["項目"]): (r["答え"], r["理由_言葉"]) for r in w.to_dict("records")}
        self.src = read(HERE / "TABLE_SOURCES.csv")
        self.cache = {}; self.override = override or {}

    def source(self, path):
        name = path.split("/")[-1].replace(".csv.gz", "").replace(".csv", "")
        if name not in self.cache:
            want = set(self.src[self.src.source == path]["sha256"])
            if want: assert hashlib.sha256((ROOT / path).read_bytes()).hexdigest() in want, ("答えの元の表が TABLE_SOURCES の時から変わった", name)
            self.cache[name] = table(name, alias=False).drop_duplicates("id").set_index("id")      # 出どころの道の表そのもの
        return self.cache[name]

    def tab(self, name):
        return self.source(f"research_pdca/v7_scenes/tables/{name}.csv.gz")

    def cell(self, name, i, col):
        t = self.tab(name)
        assert col in t.columns, ("表に列が無い", name, col)
        return t.at[i, col] if i in t.index else ""

    def answers(self, i):
        """-> {項目: (答え, 理由)}。つないだ表・元の表・言葉の表の答えが 3 つそろわなければ止まる。"""
        out = {}; shape = self.items.at[i, "形"]
        for k in ITEMS:
            assert k in self.items.columns, ("つないだ表に項目が無い", k)
            a = self.override.get((i, k), self.items.at[i, k])
            rows = self.src[(self.src.column == k) & ((self.src["where"] == f"形={shape}") | (self.src["where"] == ""))]
            assert len(rows), ("TABLE_SOURCES に項目の出どころが無い", k, shape)
            r = rows.iloc[-1]; t = self.source(r.source); j = i if i in t.index else i[:-3] if i.endswith("_cf") else i
            assert j in t.index, ("元の表に場面が無い", k, i, r.source)
            got = t.at[j, r.source_column]
            if k == "K56": assert a in (got, "○" if got == "○" else "×"), ("答えが元の表と違う", i, k, a, got)
            else: assert a == got, ("答えが元の表と違う(替わった?)", i, k, a, got)
            wa, why = self.words.get((i, k), (None, None))
            assert wa == a and why, ("言葉の表の答えが違う・理由が無い", i, k, a, wa)
            out[k] = (a, why)
        return out


def jst(t, day=False):
    s = str(np.datetime64(t, "m") + np.timedelta64(9, "h"))
    return s[5:10] if day else s[5:16].replace("T", " ")


def utc(s):
    return np.datetime64(s.strip().replace(" UTC", "").replace(" ", "T")[:16], "ns")


class Scene:
    def __init__(self, D, i):
        self.D, self.d, self.i = D, D.d, i
        m = D.main.loc[i]; self.T = utc(m["入る時刻_utc"]); self.side = D.items.at[i, "形"] and None
        self.E, self.SL, self.TP = (float(m[c]) for c in ("入る値段", "損切り", "利確"))
        self.sg = 1 if self.TP > self.E else -1
        self.checks = []
        self.e1 = np.asarray(self.d.end["M1"], "datetime64[ns]")
        b = table("step_bm_items").set_index("id"); tri = table("step_db_tri_both").set_index("id")
        self.tf = b.tf.get(i) or tri.tf.get(i[:-3] if i.endswith("_cf") else i)
        assert self.tf in TFJ, ("場面の足が分からない", i, self.tf)

    # ---- 足 ----
    def bars(self, tf, first):
        """入る時刻までに始まった足。-> (番号の配列, o,h,l,c, 終わりの時刻, 作りかけがあるか)。"""
        end = np.asarray(self.d.end[tf], "datetime64[ns]"); n = self.d.n_at(tf, self.T); a0 = max(0, min(first, n - 1))
        o, h, l, c = (np.asarray(x[a0:n], float) for x in self.d.arr[tf])
        ends = end[a0:n]
        if tf == "M1": return np.arange(a0, n), o, h, l, c, ends, False
        prev = end[n - 1]; i0 = int(np.searchsorted(self.e1, prev, "right")); i1 = int(np.searchsorted(self.e1, self.T, "right"))
        mo, mh, ml, mc = self.d.arr["M1"]
        part = [(mo[k], mh[k], ml[k], mc[k]) for k in range(i0, i1)]
        if i1 < len(self.e1) and self.e1[i1] - np.timedelta64(1, "m") == self.T: part.append((mo[i1],) * 4)          # 入る分の始値だけ
        if not part: return np.arange(a0, n), o, h, l, c, ends, False
        f = (part[0][0], max(p[1] for p in part), min(p[2] for p in part), part[-1][3])
        o, h, l, c = (np.append(x, v) for x, v in zip((o, h, l, c), f))
        nxt = end[n] if n < len(end) else self.T
        return np.arange(a0, n + 1), o, h, l, c, np.append(ends, nxt), True

    def bar_index(self, tf, t):
        """時刻 t を含む足の番号(足の終わりの時刻で持つ)。入る時刻より後に始まる足は止まる。"""
        end = np.asarray(self.d.end[tf], "datetime64[ns]"); j = int(np.searchsorted(end, t, "left"))
        assert t <= self.T or j <= self.d.n_at(tf, self.T), ("入った後の足の印は描けない", self.i, tf, str(t))
        assert t <= self.T, ("入った後の時刻の印は描けない", self.i, tf, str(t))
        return j

    def m1_range(self, tf, j):
        end = np.asarray(self.d.end[tf], "datetime64[ns]"); i0 = int(np.searchsorted(self.e1, end[j - 1], "right"))
        i1 = int(np.searchsorted(self.e1, min(end[j] if j < len(end) else self.T, self.T), "right"))
        _o, h, l, _c = self.d.arr["M1"]
        return (float(l[i0:i1].min()), float(h[i0:i1].max())) if i1 > i0 else None


# ---------------- 表に値が無い線・点(表を作ったプログラムと同じ読み方を呼ぶ) ----------------
class Geo:
    """step_fy_pics の線の取り方(表と違えば止まる確かめ付き)と step_tr3_cols の K20 を読み込んで使う。読むのは KEEP の行だけ。"""

    def __init__(self, D):
        self.D = D; self.fy = _load("f20_fy", "step_fy_pics.py"); load0 = self.fy.J3.load

        def load(*a, **k):
            t = load0(*a, **k)
            return t if t is None or "id" not in t.columns else t[t["id"].isin(KEEP)]
        self.fy.J3.load = load
        old = self.fy.old_reasons(); self.fy._OLD[0] = old[old.index.isin(KEEP)]
        self.t = self.fy.Tool(False); self.tr3 = None

    def why(self, k, i):
        o = self.fy.old_reasons(); a = self.D.items.at[i, k]
        return o.at[i, f"{k}_理由"] if o.at[i, k] == a else self.D.items.at[i, f"{k}_理由"]

    def lines(self, k, sc):
        """step_fy_pics.item_lines を呼ぶ。-> (斜めの線, 平らな線, 時刻, 注)"""
        t = self.t; t.zones, t.flags, t.noline = [], set(), False
        return t.item_lines(k, sc.i, self.D.items.at[sc.i, k], self.why(k, sc.i), sc.T, sc.sg)

    def k20(self, sc):
        if self.tr3 is None:
            m = _load("f20_tr3", "step_tr3_cols.py"); env = m.k20_env(); m.F_read = _load("f20_k20rd", "step_dq2_k20.py").read; m.F6 = m.F6[m.F6.index.isin(KEEP)]
            # 表を作った関数 k20_one に、そばでない「消えた線」も返す 1 か所だけを足して使う(数え方は同じ)
            src = inspect.getsource(m.k20_one); key = "res[name] = dict("; assert src.count(key) == 1
            ns = {}; exec(src.replace(key, key + '遠=";".join(pts(q) for q in keep if q["why_tf"] and not q["near"]) or "無し", '), m.__dict__, ns)
            self.tr3 = (ns["k20_one"], env)
        fn, env = self.tr3; g = fn(env, sc.i)["新"]
        assert g["ans"] == self.D.items.at[sc.i, "K20"], ("K20: 作り直しが表と違う", sc.i, g["ans"], self.D.items.at[sc.i, "K20"])
        said = re.search(r"引ける線 (\d+) 本、消えた線 (\d+) 本のうち入る値段のそば (\d+) 本", self.D.items.at[sc.i, "K20_理由"])
        if said: assert tuple(map(int, said.groups())) == (g["n"], g["lost"], g["near"]), ("K20: 本数が表と違う", sc.i, said.groups(), g["n"], g["lost"], g["near"])
        return g


def ln_mark(M, label, tf, ln, color, dots=True):
    """足の番号の線 (ia, 値段, ib, 傾き) を 2 点の印にする。"""
    E = np.asarray(M.sc.d.end[tf], "datetime64[ns]"); ia, ib = int(ln[0]), int(ln[2])
    M.add("line", f"{label}({TFJ[tf]})", None, pts=[(E[ia], float(ln[1])), (E[ib], float(ln[1] + ln[3] * (ib - ia)))], tf=tf, color=color, dots=dots)


def na(M, item, why):
    M.sc.na.append((item, why)); M.add("note", f"{item} は取れない: {why}", None)


def swings(M, tf, items):
    """向きを決めた山 2 つ・谷 2 つ(items.py の K13 と同じ confirmed)。"""
    sc = M.sc; I = sc.geo.t.I; d = sc.d; n = d.n_at(tf, sc.T); end = np.asarray(d.end[tf], "datetime64[ns]")
    for up, nm, col, arr in ((True, "山", "#5d4037", 1), (False, "谷", "#1565c0", 2)):
        q = I.confirmed(d, tf, up, n)[-2:]
        assert len(q) == 2 or sc.D.items.at[sc.i, "K13"] != "○", ("K13: ○ なのに山谷が 2 つ無い", sc.i, tf)
        for k, j in enumerate(q, 1):
            M.add("point", f"{items} {TFJ[tf]}の{nm}{k}", None, t=end[j], v=float(d.arr[tf][arr][j]), tf=tf, color=col)


def computed(sc, c, M):
    D, i, g = sc.D, sc.i, sc.geo; ans = D.items.loc[i]
    if c == "a": swings(M, "D", "K13")
    elif c == "b":
        swings(M, "H4", "K08・K13")
        _sl, flat, _times, notes = g.lines("K08", sc)
        for px, lab, _b in flat:
            if "4時間" in lab or "日足" in lab: M.add("level", f"K08 {lab}", None, v=float(px), color="#37474f", ls="-.", far=True)
        for txt in notes: M.add("note", f"K08 {txt}", None)
        for k, col in (("K09", "#ef6c00"), ("K36", "#8d6e63")):
            have = D.cell(SW.GB, i, "K09_届いた物_種類" if k == "K09" else "K36_帯の下端")
            if have: continue
            g.t.zones = []; notes = []
            lines, tip = g.t.near(k, i, sc.T, sc.sg, g.why(k, i), notes)
            for lo, hi, lab in lines:
                if hi - lo < 5e-4: M.add("level", f"{k} {lab}", None, v=float(lo), color=col, ls=(0, (6, 3)), far=True)
                else: M.add("band", f"{k} {lab}", None, lo=float(lo), hi=float(hi), color=col, far=True)
            if tip is not None: M.add("point", f"{k} 戻りの端", None, t=np.datetime64(tip[0], "ns"), v=float(tip[1]), tf="M5", color=col)
            for txt in notes: M.add("note", f"{k} {txt}", None)
    elif c == "d":
        swings(M, sc.tf, "K13・K15")
        n = sc.d.n_at(sc.tf, sc.T); R_ = DB.CY.read; st = int(R_.view_series(sc.d, sc.tf, R_.h4_held(sc.d) if sc.tf == "H4" else R_.flow_series(sc.d, sc.tf))[0][n - 1]); word = {1: "上", -1: "下", 0: "様子見"}[st]
        said = D.cell("step_q1_flow", i, "場面の足の流れ")
        if said: assert said == word or D.cell("step_q1_flow", i, "場面の足") != TFJ[sc.tf], ("K15: 流れが表と違う", i, word, said)
        M.add("note", f"K15 {TFJ[sc.tf]}の流れ={word}(表: {said or '無し'}・並び {D.cell('step_q1_flow', i, '場面の足の形') or '無し'})", None)
    elif c == "e":
        for k, col, lab in (("K22", "#0d47a1", "K22 "), ("K18", "#00b0ff", "K18 比べた線")):
            if ans[k] == "対象外": continue
            sl, _f, _t, notes = g.lines(k, sc)
            for tf, ln, color, lw, name in sl:
                if name in ("場面の線", "抜けた線"): continue
                if k == "K22" and name != "一番近い斜めの線": continue
                bad = color == "#c4c4c4"
                ln_mark(M, "K22 一番近い斜めの線" if k == "K22" else "K18 割れた線(比べない)" if bad else "K18 比べた線(割れていない)", tf, ln, "#b0bec5" if bad else col, dots=not bad)
            if k == "K22":
                for txt in notes: M.add("note", f"K22 {txt}", None)
                q = [m for m in M.m if m["label"].startswith("K22 一番近い")]
                if q:
                    (ta, pa), (tb, pb) = q[0]["pts"]; E = np.asarray(sc.d.end[q[0]["tf"]], "datetime64[ns]"); ia, ib = np.searchsorted(E, [ta, tb])
                    now = pa + (pb - pa) / (ib - ia) * (sc.d.n_at(q[0]["tf"], sc.T) - ia); M.add("note", f"K22 一番近い線の入る時の値段 {now:.3f}(入る値段 {sc.E:.3f})", None)
        q = g.k20(sc)
        M.add("note", f"K20 引ける線 {q['n']}本・消えた線 {q['lost']}本(うち入る値段のそば {q['near']}本)。濃い青=そばで消えた線、水色=そばでない消えた線、残った線は描かない", None)
        for key, col, nm in (("消", "#0d47a1", "K20 そばで消えた線"), ("遠", "#4fc3f7", "K20 そばでない消えた線")):
            if q[key] == "無し": continue
            for one in q[key].split(";"):
                m_ = re.match(r"(\w+) ([\d\-T:]+)@([\d.]+)→([\d\-T:]+)@([\d.]+)", one)
                M.add("line", f"{nm}({TFJ[m_[1]]})", None, pts=[(utc(m_[2]), float(m_[3])), (utc(m_[4]), float(m_[5]))], tf=m_[1], color=col, dots=True)
        if D.cell(K23_TABLE, i, "場面の線_値段"):
            tf23, px23, stops = sc.p4.k23(sc)
            E = np.asarray(sc.d.end[tf23], "datetime64[ns]"); o_, h, l, c_ = sc.d.arr[tf23]
            for k, (a_, b_) in enumerate(stops, 1):
                j0, j1 = np.searchsorted(E, [a_, b_]); j1 = min(max(j1, j0), sc.d.n_at(tf23, sc.T) - 1)
                j = min(range(j0, j1 + 1), key=lambda j_: max(l[j_] - px23, px23 - h[j_], 0))
                M.add("time", f"K23 止まった所{k}", None, t=E[j], tf=tf23, color="#ad1457")
        brk = D.cell("step_fr5_brk", i, "抜けの始まり")
        if brk: M.add("time", "K23 場面の線の抜けの始まり", ("step_fr5_brk", i, "抜けの始まり"), t=utc(brk), tf="M5", color="#ad1457")
    elif c == "f":
        # K33・K38 の型の 2 本の線 = 理由の文の点(表の点)のうち、型の上と下の線
        if ans["K25"] != "対象外":
            why = g.why("K25", i); m_ = re.search(r"(M5|M15|H1)", why) or re.search(r"(5分足|15分足|1時間足)の", why)
            tf = {"5分足": "M5", "15分足": "M15", "1時間足": "H1"}.get(m_[1], m_[1]) if m_ else sc.tf
            text = D.items.at[i, "K25_理由"]; two = re.search(r"(5分足|15分足|1時間足)の2本の線(を|の)", text)
            if "収束の形なし" in text and two: broken_lines(M, {"5分足": "M5", "15分足": "M15", "1時間足": "H1"}[two[1]])
            elif "収束の形なし" in text and not re.search(r"三角の線", text): M.add("note", f"K25 {TFJ[tf]}に収束の形は無い(線は無い)", None)
            else: converge(M, "K25", tf)
        m33 = re.search(r"見る型=([^(（]+)[(（](M5|M15|H1|H4)足[)） ]", D.cell("step_fs13_cols", i, "K33_理由"))
        if m33 and re.search("三角|ウェッジ|旗|フラッグ", m33[1]): converge(M, "K33", m33[2])
        pts = sorted((m["t"], m["v"], m["tf"]) for m in M.m if m["kind"] == "point" and m["label"].startswith(("K33", "K38")))
        if ans["K39"] in ("○", "×") and len(pts) >= 2:
            pat = sc.p4.pattern(sc)[0] if sc.p4 else None
            tail = "(どの点が合ったかは 4 枚目)" if pat and pat["flags"] is not None else ""
            M.add("path", "K39 照らした型の点を順に結んだ折れ線" + tail, None, pts=[(t, v) for t, v, _tf in pts], tf=pts[0][2], color="#ef6c00")
        elif ans["K39"] in ("○", "×"): na(M, "K39 の骨組み", "型の点が表に 2 つ無い")
    elif c == "g":
        km = g.t.k43_marks(i)
        if km:
            for key, lab in (("peak", "K43 抜けた後の一番先"), ("deep", "K43 戻りの一番深い所")):
                t_, v = km[key]; M.add("point", lab, None, t=np.datetime64(t_, "ns"), v=float(v), tf="M5", color="#00838f")
        else: M.add("note", "K43 戻りがまだ無い(一番先・戻りの底は無い)", None)


def converge(M, item, tf):
    """収束の 2 本の線。step_fy_pics の K25・K33 と同じ読み方(read.pattern。三角の抜けで入る行は三角の表の 2 本。1 時間足は step_dn_cols の足)。"""
    sc = M.sc; t = sc.geo.t; i = sc.i; R = DB.CY.read; d = sc.d
    if any(m["label"].startswith(("K25 収束", "K33 収束")) and m.get("tf") == tf for m in M.m): return
    if i.endswith("_cf") and tf == sc.tf:
        y = t.table(sc.geo.fy.AUX["tri"]).set_index("id", drop=False).loc[i[:-3]]; two = [DB.line(d, y, "upper"), DB.line(d, y, "lower")]
    else:
        dd = d
        if tf == "H1":
            if not hasattr(t, "_d2"): t._d2 = _load("f20_dn", "step_dn_cols.py").load()[1]
            dd = t._d2
        q = R.pattern(dd, sc.T, tf); two = [q.get("U"), q.get("Dn")]
        if any(x is None for x in two):
            L = dict(upper=[], lower=[]) if q["name"] != "なし" else R.slants(dd, sc.T, tf); R.add_pattern_lines(dd, sc.T, tf, L, q)
            two = [L[s_][0]["ln"] if L[s_] else None for s_ in ("upper", "lower")]
        if tf == "H1" and all(x is not None for x in two):
            e2, e1 = (np.asarray(x.end["H1"], "datetime64[ns]") for x in (dd, d))
            def conv(ln):
                ja, jb = (int(np.searchsorted(e1, e2[int(ln[m_])], "left")) for m_ in (0, 2)); return (ja, ln[1], jb, ln[3] * (int(ln[2]) - int(ln[0])) / (jb - ja))
            two = [conv(x) for x in two]
    if any(x is None for x in two): return na(M, f"{item} の 2 本の線", f"{TFJ[tf]}でこの読み方では線が引けない")
    for ln, nm in zip(two, ("上", "下")): ln_mark(M, f"{item} 収束の{nm}の線", tf, ln, "#2e7d32" if item == "K25" else "#6a1b9a")


def broken_lines(M, tf):
    """K25 の理由の「2 本の線」を描く。答えを作った側(step_fs13)と同じ取り方: 三角の行は三角の表の 2 本、ほかは step_fb_common.pattern_lines(入る時刻)。"""
    sc = M.sc; i = sc.i; base = i[:-3] if i.endswith("_cf") else i
    y = sc.geo.t.table(sc.geo.fy.AUX["tri"]).set_index("id", drop=False)
    if base in y.index and y.loc[base].tf == tf: two = [DB.line(sc.d, y.loc[base], "upper"), DB.line(sc.d, y.loc[base], "lower")]
    else:
        if str(HERE / "code") not in sys.path: sys.path.append(str(HERE / "code"))
        FB = importlib.import_module("step_fb_common"); name, u, l = FB.pattern_lines(sc.d, sc.T, tf)
        if u is None or not FB.isline(name): return na(M, "K25 の 2 本の線", f"{TFJ[tf]}の線をこの読み方では引き直せない")
        two = [u["ln"], l["ln"]]
    for ln, nm in zip(two, ("上", "下")): ln_mark(M, f"K25 抜けた2本の線の{nm}", tf, ln, "#2e7d32")
    M.add("note", "K25 緑の2本=前に抜けた線。「収束の形なし」は入る時刻に読み直した形の事", None)


# ---------------- 印 ----------------
class Marks:
    """印 1 つ = 番号つき。kind: level(値段) / band(下・上) / point(時刻と値段) / time(時刻だけ) / line(2点)。src=(表, 場面, 列) は照らし合わせに使う。"""
    def __init__(self, sc):
        self.sc, self.m = sc, []

    def add(self, kind, label, src, **kw):
        self.m.append(dict(kind=kind, label=label, src=src, n=0 if kind == 'note' else 1 + sum(m['kind'] != 'note' for m in self.m), **kw))

    def level(self, table_, col, label, i=None, color="#6a1b9a", ls="-"):
        i = i or self.sc.i; v = self.sc.D.cell(table_, i, col)
        if re.fullmatch(r"\d{2,3}(\.\d+)?", v): self.add("level", label, (table_, i, col), v=float(v), color=color, ls=ls)

    def band(self, table_, lo, hi, label, color="#8d6e63"):
        a, b = (self.sc.D.cell(table_, self.sc.i, c) for c in (lo, hi))
        if a and b: self.add("band", label, (table_, self.sc.i, f"{lo},{hi}"), lo=float(a), hi=float(b), color=color)

    def when(self, table_, col, label, tf, price_col=None, color="#0d47a1", at="close"):
        v = self.sc.D.cell(table_, self.sc.i, col)
        if not re.match(r"20\d\d-", v): return
        for q, s in enumerate(re.findall(r"20\d\d-\d\d-\d\d[T ]\d\d:\d\d", v)):
            p = self.sc.D.cell(table_, self.sc.i, price_col) if price_col else ""
            lab = label + (f"({q + 1})" if len(re.findall(r"20\d\d-", v)) > 1 else "")
            self.add("point" if p else "time", lab, (table_, self.sc.i, col), t=utc(s), v=float(p) if p else None, tf=tf, color=color, price_col=price_col)


def scene_line(sc):
    """場面の線 = 入る根拠の線(決め 91。tables/step_ee_line)。-> (足, 斜めか, 点, 表, 列)。水平・首は K23 の線と同じなので None(値が同じ事は確かめる)。"""
    D, i = sc.D, sc.i
    t = table("step_ee_line").set_index("id")
    assert i in t.index, ("場面の線が step_ee_line に無い", i)
    r = t.loc[i]
    if r["種類"] == "水平":
        v = D.cell(K23_TABLE, i, "場面の線_値段")
        if D.items.at[i, "形"] == "e2": assert v and abs(float(v) - float(r["値段1"])) < 6e-4, ("K23 の線と入る根拠の線が違う", i, v, r["値段1"])
        return None
    pts = [(utc(r["時刻1"]), float(r["値段1"])), (utc(r["時刻2"]), float(r["値段2"]))]
    if r["種類"] == "斜め":
        assert D.items.at[i, "形"] == "e2", ("斜めの線なのに e2 でない", i)
        return r["tf"], True, pts, "step_ee_line"
    assert r["種類"] == "型", ("知らない線の種類", i, r["種類"])
    b = table("step_bl_tri").set_index("id"); j = i[:-3] if i.endswith("_cf") else i
    if j not in b.index:
        c = table("step_cx2_trirows5").set_index("id"); j = c.at[i, "元のid"] if i in c.index else j
    assert j in b.index, ("三角の線が無い", i)
    q = b.loc[j]
    v = {s_: [(utc(q[f"{s_}_a_t"]), float(q[f"{s_}_a_px"])), (utc(q[f"{s_}_b_t"]), float(q[f"{s_}_b_px"]))] for s_ in ("upper", "lower")}
    mine = v["upper" if sc.sg > 0 else "lower"]
    assert q.tf == r["tf"] and mine == pts, ("三角の線が入る根拠の線(step_ee_line)と違う", i, mine, pts)
    return q.tf, True, v, "step_bl_tri"


def slant_touches(sc):
    """入る根拠の斜めの線の、両端の間の触れ(線を作った部品 step_ee_line.setup の row_line をそのまま呼ぶ)。-> (線の足, [(足の終わり, 高値か安値, 線の値)])"""
    EE = _load("f20_ee", "step_ee_line.py"); Z, c, L, _main = EE.setup()
    T, sd, q = L.L[sc.i]; r = Z.SimpleNamespace(**q)
    e, _w, tf = Z.D65.A3.M.row_line(c.d, EE.NS(T), r, 1 if sd == "買い" else -1)
    a, pa, b, slope = int(e["ln"][0]), float(e["ln"][1]), int(e["ln"][2]), float(e["ln"][3]); inner = [int(j) for j in e["ln"][4] if int(j) not in (a, b)]
    x = table("step_ee_line").set_index("id").loc[sc.i]
    px = sc.d.arr[tf][1 if sc.sg > 0 else 2]; end = np.asarray(sc.d.end[tf], "datetime64[ns]")
    assert tf == x["tf"] and str(end[a])[:16] == x["時刻1"] and str(end[b])[:16] == x["時刻2"], ("呼んだ線が表と違う", sc.i)
    assert abs(px[a] - pa) < 5e-4 and abs(px[b] - float(x["値段2"])) < 5e-4, ("線の端が足の高安でない", sc.i)
    m = re.search(r"触れ(\d+)回", sc.D.items.at[sc.i, "K17_理由"]); assert m and len(inner) == int(m[1]), ("触れの数が K17 の理由と違う", sc.i, len(inner))
    assert end[inner[-1]] <= sc.T
    now = EE.value(x, sc.d, sc.d.n_at("M5", sc.T) - 1)          # 表の「入る時の値段」と同じ数え方(1 本前の5分足が閉じた時までの線の足の本数)
    assert abs(now - float(x["入る時の値段"])) < 6e-4, ("線の入る時の値段が表と違う", sc.i, now, x["入る時の値段"])
    return tf, [(end[j], float(px[j]), pa + slope * (j - a)) for j in inner], float(x["入る時の値段"])


def add_scene_line(M, touches=False):
    q = scene_line(M.sc)
    if q is None: return None
    tf, slant, v, src = q
    if src == "step_bl_tri":
        for s, nm in (("upper", "三角の上の線"), ("lower", "三角の下の線")):
            M.add("line", f"{nm}({TFJ[tf]})", (src, M.sc.i, s), pts=v[s], tf=tf, color="#6a1b9a")
        return tf
    M.add("line", f"K17 場面の斜めの線=入る根拠の線({TFJ[tf]}。2点は両端)", (src, M.sc.i, "時刻1,値段1,時刻2,値段2"), pts=v, tf=tf, color="#6a1b9a")
    if touches:
        tf_, rows, now = slant_touches(M.sc)
        for k, (t, p, on) in enumerate(rows, 1):
            M.add("point", f"K17 途中の触れ{k}", None, t=t, v=p, tf=tf_, color="#6a1b9a")
            M.add("note", f"K17 触れ{k}の所の線の値 {on:.3f}(足の{'高値' if M.sc.sg > 0 else '安値'}との差 {100 * abs(p - on):.1f}pips)", None)
        M.add("note", f"K17 この線の入る時の値 {now:.3f}(入る値段 {M.sc.E:.3f})", None)
    return tf


def common(M):
    sc = M.sc
    M.add("level", "入る値段", ("step_dw7_main", sc.i, "入る値段"), v=sc.E, color="#000000", ls="--")


def is_slant(sc):
    t = table("step_ee_line").set_index("id")
    return t.at[sc.i, "種類"] == "斜め"


def chart_marks(sc, c):
    """チャートごとの (足, 印)。"""
    D, i = sc.D, sc.i; M = Marks(sc); common(M); tf = sc.tf
    if c == "a":
        tf = "D"; M.level("step_dw6_k10", "K10_壁", "K10 手前の壁(" + D.cell("step_dw6_k10", i, "K10_壁の種類") + ")", color="#8d6e63")
        M.level(SW.K57T, "K57_近い線の値段", "K57 利確の近くの節目(" + D.cell(SW.K57T, i, "K57_近い線の種類") + ")", color="#00897b")
        M.add("level", "利確(K52 K57)", ("step_dw7_main", i, "利確"), v=sc.TP, color="#2471a3", ls="--")
    elif c == "b":
        tf = "H4"; g = SW.GB
        kinds, tfs, lo, hi = (D.cell(g, i, f"K09_届いた物_{x}").split("、") for x in ("種類", "足", "下端", "上端"))
        for q, kind in enumerate(kinds):
            if not kind: continue
            if float(hi[q]) - float(lo[q]) < 5e-4: M.add("level", f"K09 届いた物: {kind}", (g, i, "K09_届いた物_下端"), v=float(lo[q]), color="#ef6c00", ls="-")
            else: M.add("band", f"K09 届いた物: {kind}", (g, i, "K09_届いた物_下端,K09_届いた物_上端"), lo=float(lo[q]), hi=float(hi[q]), color="#ef6c00")
        M.band(g, "K36_帯の下端", "K36_帯の上端", "K36 役割が変わった帯(" + TFJ.get(D.cell(g, i, "K36_帯の足"), "") + ")")
        k = SW.K31D; M.band(k, "K31_帯下", "K31_帯上", "K31 戻りの帯(50〜61.8%)", color="#5e35b1")
        M.when(k, "K31_始点_t", "K31 大きい波の始点", "H4", price_col="K31_始点")
        M.when(k, "K31_端_t", "K31 大きい波の先", "H4", price_col="K31_端の値段")
    elif c == "c":
        tf = "H1"; g = SW.GB
        names, vals = (D.cell(g, i, x).split("、") for x in ("K29K30_根拠", "K29K30_根拠の値段"))
        for nm, v in zip(names, vals):
            if not nm: continue
            p = [float(x) for x in v.split("〜")]
            if len(p) == 1: M.add("level", f"K29・K30 の根拠: {nm}", (g, i, "K29K30_根拠の値段"), v=p[0], color="#8d6e63", ls="-")
            else: M.add("band", f"K29・K30 の根拠: {nm}", (g, i, "K29K30_根拠の値段"), lo=p[0], hi=p[1], color="#8d6e63")
        M.band(g, "K40_帯_下", "K40_帯_上", "K40 支えの帯(" + D.cell(g, i, "K40_帯の名前") + ")", color="#00897b")
        M.when(g, "K40_足の時刻", "K40 反転の足(" + D.cell(g, i, "K40_足の分足") + " " + D.cell(g, i, "K40_足の種類") + ")", "H1")
    elif c == "d":
        g = "step_fa4_k14"; tf = D.cell(g, i, "K14_足"); tf = TFR.get(tf, tf) if tf else sc.tf
        M.level(g, "K14_main_値段", "K14 押し安値・戻り高値", color="#ef6c00")
        M.when(g, "K14_main_山谷の足", "K14 その山谷の足", tf, price_col="K14_main_値段")
        M.when(g, "K14_main_割った足", "K14 終値で割った足", tf)
    elif c == "e":
        add_scene_line(M, touches=True)
        g = K23_TABLE; t = D.tab(g)
        kind = D.cell(g, i, "場面の線の種類")
        if D.cell(g, i, "場面の線_値段"):
            assert kind in ("水平", "首"), ("水平でない線に値段がある", i, kind)          # 首の線も水平(step_sl_k23)
            M.level(g, "場面の線_値段", "K23 入る根拠の線(" + ("首の線=水平" if kind == "首" else "水平") + "。4条件を数えた線)", color="#ad1457")
            bits = "".join(D.cell(g, i, f"場面の線_条件{k}") for k in (1, 2, 3, 4))
            M.add("note", f"K23 入る根拠の線の4条件 {bits} = {D.cell(g, i, '場面の線_条件数')}/4", None)
        else:
            M.add("note", f"K23 {'対象外' if D.items.at[i, 'K23'] == '対象外' else '場面の線の4条件は数えない'}(斜めの線の場面。場面の線の種類={kind})。K23={D.items.at[i, 'K23']}", None)
        if "役割の帯_下" in t.columns: M.band(g, "役割の帯_下", "役割の帯_上", "K23 役割が変わった帯", color="#ad1457")
    elif c == "f":
        f = "step_fs13_cols"; seen = set()
        for col in ("K33_理由", "K38_理由"):
            why = D.cell(f, i, col)
            m_ = re.search(r"見る型=([^(（]+)[(（](M5|M15|H1|H4)足[)）] (山|底|線の点) ((?:\d\d-\d\d \d\d:\d\d \d+\.\d+・?)+)", why)
            if not m_: continue
            tf = m_[2]
            for q, (md, hm, px) in enumerate(re.findall(r"(\d\d-\d\d) (\d\d:\d\d) (\d+\.\d+)", m_[4]), 1):
                if (md, hm, px) in seen: continue
                seen.add((md, hm, px)); y = int(str(sc.T)[:4]) - (md > str(sc.T)[5:10])
                M.add("point", f"{col[:3]} {m_[1]}の{m_[3]}{q}", (f, i, col), t=utc(f"{y}-{md} {hm}"), v=float(px), tf=tf, color="#6a1b9a", price_col=None)
            n_ = re.search(r"首 (\d+\.\d+)", why)
            if n_ and n_[1] not in seen: seen.add(n_[1]); M.add("level", f"{col[:3]} 型の首", (f, i, col), v=float(n_[1]), color="#6a1b9a", ls="-")
        M.level(f, "軸_型の値段", "型の線(抜けを見る値段)", color="#ef6c00")
    elif c == "g":
        tf = "M5"; add_scene_line(M)
        a, b, w = "step_fr7_cols", "step_fr5_brk", "step_wk2_cols"
        for table_, col, label, pc in ((b, "抜けの始まり", "K27・K42 抜けの始まり", None), (a, "抜けの始まり", "K24・K28 抜けの始まり", None), (a, "確かめた足", "K24 抜けを確かめた足", None),
                                       (a, "K28_足の時刻", "K28 読んだ足", "K28_足の値段"), (b, "K42_確認の足の時刻", "K42 確認の足", None), (a, "離れた足", "K24 線から離れた足", None),
                                       (a, "戻りの始まり", "K24 戻りの始まり", None), (a, "戻りの終わり", "K24 戻りの終わり", None), (w, "K24_時刻", "K24 返した足", None),
                                       (w, "K41_足の時刻", "K41 数えた足", None), ("step_fr8_cols", "K43_戻って触れた足", "K43 戻って触れた足", None)):
            M.when(table_, col, label, "M5", price_col=pc)
        if is_slant(sc): M.add("note", f"抜けの始まりの足の所の線の値 {float(D.cell(b, i, '始まりの足の線の値')):.3f}(線は傾いているので水平線は引かない)", None)
        else: M.level(b, "始まりの足の線の値", "抜けの始まりの足の所の線の値", color="#ef6c00")
    elif c in ("h", "h1"):
        tf = "M5" if c == "h" else "M1"
        M.add("level", "損切り(K53 K56)", ("step_dw7_main", i, "損切り"), v=sc.SL, color="#6a1b9a", ls=":")
        M.add("level", "利確(K56)", ("step_dw7_main", i, "利確"), v=sc.TP, color="#2471a3", ls="--")
        if is_slant(sc):
            add_scene_line(M)
            M.add("note", f"K53 損切りが越える線 = 上の斜めの線。入る時の値 {float(D.cell('step_fc2_cols', i, 'K53_線')):.3f}(水平線は引かない)", None)
        else: M.level("step_fc2_cols", "K53_線", "K53 損切りが越える線(" + D.cell("step_fc2_cols", i, "K53_線の種類") + "。入る時の値)", color="#ef6c00")
    computed(sc, c, M)
    return tf, M.m


def legend_line(m):
    if m["kind"] in ("note", "path"): return f"[{m['n']}] {m['label']}" if m["kind"] == "path" else f"・{m['label']}"
    if m["kind"] == "level": s = f"{m['v']:.3f}"
    elif m["kind"] == "band": s = f"{m['lo']:.3f}〜{m['hi']:.3f}"
    elif m["kind"] == "line": s = " → ".join(f"{jst(t)} {p:.3f}" for t, p in m["pts"])
    else: s = jst(m["t"]) + (f" {m['v']:.3f}" if m.get("v") is not None else "")
    return f"[{m['n']}] {m['label']}: {s}"


def draw(sc, ax, tf, marks, span, zoom=False):
    """zoom=True(抜けと戻り)は時刻の印がある所だけを大きく。線を決めた古い点までは広げない。"""
    """-> 絵の外の印の番号。足と印を描き、時刻のある印は 1 分足に照らす。"""
    n = sc.d.n_at(tf, sc.T); first = n - span
    marks = [m for m in marks if m["kind"] != "note"]
    for m in marks:
        if m["kind"] == "path": continue
        ts = [m["t"]] if "t" in m else [] if zoom else [p[0] for p in m.get("pts", [])]
        for t in ts:
            j = sc.bar_index(m["tf"] if m["tf"] == tf else tf, t)
            if n - j < 700: first = min(first, j - 3)
    idx, o, h, l, c, ends, forming = sc.bars(tf, first); a0 = int(idx[0]); N = len(idx)
    assert all(e_ <= sc.T for e_ in (ends[:-1] if forming else ends)), "入った後の足が混じった"
    for x in range(N):
        col = "#2e7d32" if c[x] >= o[x] else "#d32f2f"; alpha = .45 if forming and x == N - 1 else 1
        ax.plot([x, x], [l[x], h[x]], color=col, lw=.7, alpha=alpha, zorder=2)
        ax.add_patch(Rectangle((x - .34, min(o[x], c[x])), .68, max(abs(c[x] - o[x]), 1e-4), color=col, alpha=alpha, zorder=2))
    lo, hi = float(l.min()), float(h.max()); R = max(hi - lo, .05)
    for m in marks:                                        # 近い値段は枠に入れる
        for v in [m.get("v"), m.get("lo"), m.get("hi")]:
            if v is not None and min(l) - (.25 if m.get("far") else .5) * R < v < max(h) + (.25 if m.get("far") else .5) * R: lo, hi = min(lo, v), max(hi, v)
    pad = (hi - lo) * .06; lo, hi = lo - pad, hi + pad; ax.set_ylim(lo, hi); ax.set_xlim(-1, N + 1)
    inside = lambda v: lo <= v <= hi
    out, right, pts = [], [], []
    xi = lambda t: sc.bar_index(tf, t) - a0
    for m in marks:
        col = m.get("color", "#333333")
        if m["kind"] in ("level", "band") and m.get("far"):
            v = m.get("v", (m.get("lo", 0) + m.get("hi", 0)) / 2)
            if not inside(v):
                up = v > hi; ax.text(.01, .98 if up else .02, f"[{m['n']}] {'↑' if up else '↓'} {v:.3f}(入る値段から {100 * abs(v - sc.E):.1f}pips {'上' if up else '下'})", transform=ax.transAxes, fontsize=8, color=col, va="top" if up else "bottom", bbox=dict(fc="white", ec=col, lw=.5, pad=1))
                out.append(m["n"]); continue
        if m["kind"] == "path":
            q = [(xi(t), p) for t, p in m["pts"] if t >= ends[0]]
            if q: ax.plot(*zip(*q), color=col, lw=1, ls="--", zorder=3); right.append((min(max(q[-1][1], lo), hi), m["n"], col))
            continue
        if m["kind"] == "level":
            if not inside(m["v"]): out.append(m["n"]); continue
            ax.axhline(m["v"], color=col, ls=m.get("ls", "-"), lw=1.1, zorder=3); right.append((m["v"], m["n"], col))
        elif m["kind"] == "band":
            if m["hi"] < lo or m["lo"] > hi: out.append(m["n"]); continue
            ax.axhspan(m["lo"], m["hi"], color=col, alpha=.16, lw=0, zorder=1); right.append((min(max((m["lo"] + m["hi"]) / 2, lo), hi), m["n"], col))
        elif m["kind"] == "line":
            (ta, pa), (tb, pb) = m["pts"]; E = np.asarray(sc.d.end[m["tf"]], "datetime64[ns]")
            ia, ib = (int(np.searchsorted(E, t, "left")) for t in (ta, tb)); assert ib > ia and tb <= sc.T, ("線の 2 点がおかしい", m["label"])
            check_ends(sc, m)
            sp = (pb - pa) / (ib - ia); T_ = np.asarray(sc.d.end[tf], "datetime64[ns]")
            ys = [(x, pa + sp * (int(np.searchsorted(E, T_[x + a0 - 1], "left")) - ia)) for x in range(N) if x + a0 >= 1]          # 線の足で数えた値(答えを作った側と同じ)
            ys = [(x, y) for x, y in ys if T_[x + a0 - 1] >= ta - np.timedelta64(1, "D")]
            if ys: ax.plot(*zip(*ys), color=col, lw=.7 if not m.get("dots", True) else 1.3, ls=":" if not m.get("dots", True) else "-", zorder=3); right.append((min(max(ys[-1][1], lo), hi), m["n"], col))
            if zoom: continue
            for t, p in m["pts"]:
                x = xi(t)
                if not m.get("dots", True): continue
                if x >= 0 and inside(p): ax.plot(x, p, "o", color=col, ms=5, zorder=4); pts.append((x, p, m["n"], col))
                check_price(sc, m, m["tf"], t, p, extreme=True)
        else:
            if m["t"] < np.asarray(sc.d.end[tf], "datetime64[ns]")[a0 - 1 if a0 else 0]: out.append(m["n"]); continue
            x = xi(m["t"])
            if m.get("v") is not None: check_price(sc, m, m["tf"] if m["tf"] == tf else tf, m["t"], m["v"])
            else: assert 0 <= a0 + x <= n, ("印の足が無い", m["label"]); sc.checks.append(dict(n=m["n"], label=m["label"], t=str(m["t"]), ok=bool(sc.m1_range(tf, a0 + x))))
            if x < 0: out.append(m["n"]); continue
            y = m["v"] if m.get("v") is not None else h[min(x, N - 1)]
            if not inside(y): out.append(m["n"]); continue
            ax.plot(x, y, "D" if m.get("v") is not None else "v", mfc="none", color=col, ms=7, mew=1.2, zorder=5); pts.append((x, y, m["n"], col))
    # 番号: 点の番号は、重ならない高さまで上へ逃がして矢印でつなぐ。右端の番号は縦にずらす
    ux, uy = N / 55, (hi - lo) / 17; used = []
    for x, y, num, col in sorted(pts, key=lambda q: (q[0], q[1])):
        cand = [(dx * ux, dy * uy) for dy in (1, -1, 2, -2, 3, -3, 4, -4, 5, -5, 6, -6, 7, -7) for dx in (0, -1, 1, -2, 2)]
        for dx, dy in cand:
            X, Y = x + dx, y + dy
            if lo + uy * .4 < Y < hi - uy * .4 and 0 < X < N and all(abs(X - X2) >= ux or abs(Y - Y2) >= uy * .85 for X2, Y2 in used): break
        used.append((X, Y))
        ax.annotate(str(num), (x, y), (X, Y), fontsize=8, color=col, ha="center", va="center", zorder=7, bbox=dict(fc="white", ec=col, lw=.6, pad=1), arrowprops=dict(arrowstyle="-", color=col, lw=.6))
    ys_ = []
    for v, num, col in sorted(right):
        y = max(v, ys_[-1] + uy * .8) if ys_ else v; ys_.append(y)
    over = max(0, (ys_[-1] - (hi - uy * .3))) if ys_ else 0
    for (v, num, col), y in zip(sorted(right), ys_):
        ax.annotate(str(num), (N + .5, v), (N + 1 + ux * .8, y - over), fontsize=8, color=col, ha="left", va="center", annotation_clip=False,
                    bbox=dict(fc="white", ec=col, lw=.6, pad=1), arrowprops=dict(arrowstyle="-", color=col, lw=.5))
    ticks = [int(q) for q in np.linspace(0, N - 1 - (1 if forming else 0), 4 if tf == "M1" else 6)]
    ax.set_xticks(ticks); ax.set_xticklabels([jst(ends[q], tf == "D") for q in ticks], fontsize=7.5); ax.tick_params(axis="y", labelsize=7.5)
    ax.yaxis.set_major_formatter(matplotlib.ticker.FormatStrFormatter("%.2f"))
    return out


def check_price(sc, m, tf, t, p, extreme=False):
    """印の値段が、その時刻の足(1 分足から作り直した高安)の中にあるか。線の点は高値か安値そのもの。"""
    j = sc.bar_index(tf, t); r = sc.m1_range(tf, j); by = "1分足"
    if not r:                                           # 1 分足の記録より前: その足そのものの高安で照らす(数は別に数える)
        assert t < sc.e1[0], ("その時刻の 1 分足が無い", m["label"], str(t))
        r = (float(sc.d.arr[tf][2][j]), float(sc.d.arr[tf][1][j])); by = "その足(1分足の記録より前)"
    lo, hi = r; off = max(lo - p, p - hi, 0.0)
    if extreme: off = min(abs(p - lo), abs(p - hi))
    sc.checks.append(dict(n=m["n"], label=m["label"], t=str(t), tf=tf, price=p, by=by, m1_low=lo, m1_high=hi, diff_pips=round(100 * off, 2), ok=bool(off <= .0051)))


END_TOL = .0005 + 1e-9          # 0.05 pips


def check_ends(sc, m):
    """線の両端の点が、その時刻の線の足の高値か安値と 0.05 pips 以内で合う事。合わなければ描く前に止める。"""
    E = np.asarray(sc.d.end[m["tf"]], "datetime64[ns]"); h, l = sc.d.arr[m["tf"]][1], sc.d.arr[m["tf"]][2]
    for which, (t, p) in zip(("始点", "終点"), m["pts"]):
        j = int(np.searchsorted(E, t, "left")); assert j < len(E) and E[j] == t and t <= sc.T, ("線の端の時刻の足が無い", sc.i, m["label"], str(t))
        off = min(abs(float(h[j]) - p), abs(float(l[j]) - p)); ok = bool(off <= END_TOL)
        sc.checks.append(dict(n=m["n"], label=m["label"], line_end=which, t=str(t), tf=m["tf"], price=p, diff_pips=round(100 * off, 3), ok=ok))
        assert ok, ("線の端が足の高値か安値と合わない", sc.i, m["label"], which, str(t), p, round(100 * off, 3))


def check_table(sc, marks):
    """印の値段・時刻を表のファイルから読み直して照らす。"""
    for m in marks:
        if m["src"] is None: continue          # プログラムから取った印は、作る時に表の答えと照らしている
        name, i, col = m["src"]
        if name.startswith("scene_lines") or name == "step_bl_tri": t = table(name); row = None
        else:
            row = table(name).drop_duplicates("id").set_index("id").loc[i]
        vals = [m[x] for x in ("v", "lo", "hi") if m.get(x) is not None] + [p for _t, p in m.get("pts", [])]
        times = ([m["t"]] if "t" in m else []) + [t_ for t_, _p in m.get("pts", [])]
        if row is not None:
            cols = col.split(",") + ([m["price_col"]] if m.get("price_col") else [])
            texts = [" ".join(row[c] for c in cols)]
        else: texts = [" ".join(r) for r in t.astype(str).values.tolist()]          # 線の表は、1 行の中に全部そろうこと

        def missing(text):
            nums = [float(x) for x in re.findall(r"\d{2,3}\.\d+|\b\d{3}\b", text)]
            bad = [v for v in vals if not any(abs(v - x) < 1e-6 for x in nums)]
            for t_ in times:
                s = str(np.datetime64(t_, "m")); forms = (s, s.replace("T", " "), s[5:].replace("T", " "))
                if not any(f in text for f in forms): bad.append(s)
            return bad
        bad = min((missing(x) for x in texts), key=len)
        sc.checks.append(dict(n=m["n"], label=m["label"], source=f"{name}:{col}", table_ok=not bad, bad=[str(b) for b in bad], ok=not bad))


def wrap(s, w):
    out, line, used = [], "", 0.0
    for t in re.findall(r"\d+(?:\.\d+)?(?:本分|本|pips|回)?|[A-Za-z]+|\n|.", s):
        wd = sum(1.0 if ord(c) > 255 else .62 for c in t)
        if t == "\n" or (used + wd > w and line and t not in "。、)】→"):
            out.append(line); line, used = "", 0.0
            if t == "\n": continue
        line += t; used += wd
    return out + [line]


DPI, W, LH = 100, 16.0, .165          # 1 行の高さ(インチ。8.5pt)
SPAN = {"D": 130, "H4": 110, "H1": 140, "M15": 140, "M5": 150, "M1": 100}
ANS_COL = {"○": "#1b5e20", "×": "#b71c1c"}


def blocks(ans, keys, width):
    out = []
    for k in keys:
        a, why = ans[k]
        for q, line in enumerate(wrap(f"{k}  {a}  {why}", width)): out.append((line, ANS_COL.get(a, "#4e342e") if q == 0 else "#111111"))
    return out


PAGES = {1: CHARTS[1], 2: CHARTS[2][:2], 3: CHARTS[2][2:]}


def page(sc, ans, pno, path):
    assert not path.exists(), ("同じ名前の絵がある。上書きしない", str(path))
    rows = []
    for c, title, keys in PAGES[pno]:
        parts = [chart_marks(sc, c)]
        text = blocks(ans, keys.split(), 44)
        leg = [x for m in parts[0][1] for x in wrap(legend_line(m), 50)]
        rows.append((c, title, parts, text, leg, max(3.6, (len(text) + len(leg) + 1) * LH + .45)))
    bottom = blocks(ans, BOTTOM, 118) if pno == 1 else []
    H = sum(r[-1] for r in rows) + len(bottom) * LH + 1.0
    fig = plt.figure(figsize=(W, H), dpi=DPI)
    head = PG.headline(sc.sg, sc.E, sc.SL, sc.TP)
    fig.text(.3 / W, 1 - .22 / H, f"{sc.i}  {'買い' if sc.sg > 0 else '売り'}  入る {jst(sc.T)}(日本時間)  {head}  {pno}/5", fontsize=13)
    fig.text(.3 / W, 1 - .45 / H, "実験・観測専用(入ってよいではない)。緑=上げ・赤=下げ。時刻は日本時間(足の終わり)。右端の薄い足=作りかけ(入る分の始値まで)。足と線は売値(Bid)。[番号]は絵の印。勝ち負けは無い。", fontsize=8.5, color="#444444")
    y = H - .6
    txt = lambda x, yy, s, col="#111111", size=8.5: fig.text(x / W, yy / H, s, fontsize=size, color=col, va="top")
    for c, title, parts, text, leg, h in rows:
        ch = min(h - .55, 5.4); tf, marks = parts[0]
        if c == "a": views = [(tf, SPAN[tf], False, .75, 6.0, ""), (tf, 30, True, 7.5, 2.55, "直近30本を大きく")]
        elif c == "h": views = [("M5", SPAN["M5"], False, .75, 5.0, ""), ("M1", SPAN["M1"], True, 6.45, 3.3, "")]
        elif c == "e" and is_slant(sc) and tf != table("step_ee_line").set_index("id").at[sc.i, "tf"]:      # 線の足が違う時だけ、線の足の図を足す
            r_ = table("step_ee_line").set_index("id").loc[sc.i]
            n5 = sc.d.n_at(r_["tf"], sc.T) - int(np.searchsorted(np.asarray(sc.d.end[r_["tf"]], "datetime64[ns]"), utc(r_["時刻1"]), "left")) + 12
            views = [(tf, SPAN[tf], False, .75, 4.6, ""), (r_["tf"], n5, False, 5.95, 3.8, "線の両端と触れ")]
        else: views = [(tf, 45 if c == "g" else SPAN[tf], c == "g", .75, 9.0, "")]
        outs = []
        for q, (tf_, span, zoom, x0, w, extra) in enumerate(views):
            ax = fig.add_axes([x0 / W, (y - .25 - ch) / H, w / W, ch / H])
            got = draw(sc, ax, tf_, marks, span, zoom=zoom)
            if q == 0: outs = got
            ax.set_title(f"({c}) {title} — {TFJ[tf_]} {extra}", fontsize=9.5, loc="left")
        check_table(sc, [m for m in marks if m["kind"] != "note"])
        yy = y - .03
        for line, col in text: txt(10.45, yy, line, col); yy -= LH
        yy -= LH * .5
        nums = set(outs)
        for line in leg:
            m_ = re.match(r"\[(\d+)\]", line)
            if m_: skip = int(m_[1]) in nums
            txt(10.45, yy, line + ("(絵の外)" if m_ and skip else ""), "#37474f", 8); yy -= LH
        y -= h
        fig.add_artist(plt.Line2D([.01, .99], [(y + .06) / H] * 2, color="#bbbbbb", lw=.6, transform=fig.transFigure))
    for line, col in bottom: txt(.3, y - .05, line, col); y -= LH
    for t_ in fig.texts:                                               # 絵に出した ○× を、つないだ表の今の答えと照らす
        m_ = re.match(r"(K\d\d)  (\S+)  ", t_.get_text())
        if not m_: continue
        want = sc.D.items.at[sc.i, m_[1]]
        if m_[2] != want: plt.close(fig); raise AssertionError(("絵の答えが items3 と違う", sc.i, m_[1], m_[2], want))
        sc.drawn[m_[1]] = m_[2]
    wrong = [c_ for c_ in sc.checks if not c_["ok"]]
    if wrong: plt.close(fig); raise AssertionError(("印が表・1 分足と違う", sc.i, wrong[:4]))
    fig.canvas.draw()
    rd_ = fig.canvas.get_renderer(); WW, HH = fig.get_size_inches() * DPI
    for t in fig.texts:                                                # 切れた字が無いか
        bb = t.get_window_extent(rd_)
        assert bb.x1 <= WW + 1 and bb.y0 >= -1, ("字が紙からはみ出す", t.get_text()[:60])
    fig.savefig(path, dpi=DPI); plt.close(fig)
    im = Image.open(path).convert("RGB")
    for colors in (128, 64, 32, 16):
        im.quantize(colors).save(path, optimize=True)
        if path.stat().st_size <= 300 * 1024: break
    assert path.stat().st_size <= 300 * 1024, ("1 枚が 300KB を超える", path.name, path.stat().st_size)


def make(D, i, out, geo, suffix="", p4=None):
    shown = [k for p in CHARTS.values() for _c, _n, s in p for k in s.split()] + BOTTOM
    assert set(shown) == set(ITEMS) and len(ITEMS) == 45, "45 項目が全部は出ない"
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    ans = D.answers(i); sc = Scene(D, i); sc.geo = geo; sc.na = []; sc.p4 = p4; sc.drawn = {}
    for p in (1, 2, 3, 4, 5): assert not (out / f"{i}_{p}{suffix}.png").exists(), ("同じ名前の絵がある。上書きしない", i)
    na0 = list(sc.na)                              # 入る根拠の線が描けない場面は 1 枚も作らない
    assert any(x["kind"] in ("line", "level") and ("入る根拠の線" in x["label"] or x["label"].startswith("三角の")) for x in chart_marks(sc, "e")[1]), ("入る根拠の線が描けない", i)
    sc.na = na0
    for p in PAGES: page(sc, ans, p, out / f"{i}_{p}{suffix}.png")
    assert sorted(sc.drawn) == sorted(ITEMS), ("絵に出た項目が 45 でない", len(sc.drawn), sorted(set(ITEMS) - set(sc.drawn)))
    print(i, "絵の ○× と items3 の答え: 照らした", len(sc.drawn), "個、違い", sum(sc.drawn[k] != D.items.at[i, k] for k in ITEMS))
    P4_.figures(p4, sc, ans, out / f"{i}_4{suffix}.png"); P4_.words(p4, sc, ans, out / f"{i}_5{suffix}.png")
    if sc.na: print(i, "取れない", sc.na)
    (out / f"{i}{suffix}.check.json").write_text(json.dumps(sc.checks, ensure_ascii=False, indent=1), encoding="utf-8")
    bad = [c for c in sc.checks if not c["ok"]]
    print(i, "絵 5 枚。照らした印", len(sc.checks), "違い", len(bad), bad[:6], flush=True)
    return sc


P4_ = _load("f20_p4", "step_f20_p4.py")

if __name__ == "__main__":
    args = sys.argv[1:]; assert args and args[0] == "--out", __doc__
    out, rest = args[1], args[2:]; suffix = ""
    if rest[:1] == ["--suffix"]: suffix, rest = rest[1], rest[2:]
    final = rest == ["--final-20"]
    ids = FINAL + SIDE if final else rest
    D = Data(ids, final)
    geo = Geo(D)
    p4 = P4_.P4(sys.modules[__name__], geo)
    skipped = []
    for i in ids:                                  # 1 場面で止まったら、理由を書いてその場面だけ飛ばす。同じ名前の絵があれば描かない
        have = sorted(Path(out).glob(f"{i}_[1-5]{suffix}.png"))
        if have:
            if len(have) < 5: skipped.append((i, f"前の回の描きかけが {len(have)} 枚ある"))
            print(i, "もうある", len(have), "枚。描かない", flush=True); continue
        try: make(D, i, out, geo, suffix, p4)
        except Exception as e:
            plt.close("all"); why = f"{type(e).__name__}: {str(e)[:300]}"; skipped.append((i, why)); print("飛ばした", i, why, flush=True)
    print("描き終わり。場面", len(ids), "飛ばした", len(skipped), skipped, flush=True)
