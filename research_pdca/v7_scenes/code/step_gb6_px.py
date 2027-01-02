"""実験。観測専用 / READY通知不可 / 売買未使用。手順GB6 = 線の支える側・候補の近さを見る値段を「入る直前に閉じた 5 分足の終値」から「入る値段」に替えると、答えが何行変わるかを数える。
今の表は替えない。勝ち負けは読まない。入る時刻より後の足は使わない。
替え方: 読み込むプログラムの中の「T の直前に閉じた 5 分足の終値」を読む式だけを __PX__(d, T) に置き換える(ファイルは書き替えない)。mode=base は終値のまま(今の表と同じになる事を見る)、mode=px はその行の入る時刻の時だけ入る値段。
戻りの帯の部品(step_bd_table・step_gb_k31)と足の型の足は替えない。
使い方: row|k36|role mode 分け番号 分けの数 秒 / out mode / k23 mode 秒 / line73 mode 秒 / table"""
import builtins, gzip, importlib.machinery, importlib.util, pathlib, pickle, re, shutil, sys, time
from pathlib import Path
sys.dont_write_bytecode = True
T0 = time.time()
H = Path(__file__).resolve().parents[1]; TAB = H / "tables"
SP = Path("/tmp/claude-0/s/297670254253/scratchpad"); BASE = SP / "side6/F"; SRC = SP / "bd_gb5/v2"
import numpy as np
import pandas as pd

# ---------------- 値段の差し替え ----------------
MODE = "base"; CUR = [None, None]; HITS = [0, 0]      # 呼ばれた回数・差し替えた回数
PAT1 = re.compile(r'float\((d_?)\.arr\["M5"\]\[3\]\[\1\.n_at\("M5", (\w+)\) - 1\]\)')
PAT2 = re.compile(r'(n5 = d\.n_at\("M5", (\w+)\); (?:now|close) = )float\(d\.arr\["M5"\]\[3\]\[n5 - 1\]\)')
KEEP = ("step_bd_table.py", "step_gb_k31.py", "step_av_table.py", "step_gb6_px.py")   # 戻りの帯(もう入る値段)・利確の先の線(K57)は替えない
PATCHED = {}


def px(d, T):
    HITS[0] += 1
    if MODE == "px" and CUR[0] is not None and np.datetime64(T, "ns") == CUR[0]:
        HITS[1] += 1; return CUR[1]
    return float(d.arr["M5"][3][d.n_at("M5", T) - 1])


builtins.__PX__ = px


def patch(src, path):
    if "research_pdca" not in str(path) or Path(path).name in KEEP: return src
    src, a = PAT1.subn(r"__PX__(\1, \2)", src); src, b = PAT2.subn(r"\1__PX__(d, \2)", src)
    if a + b: PATCHED[Path(path).name] = a + b
    return src


_gc = importlib.machinery.SourceFileLoader.get_code


def get_code(self, name):
    p = self.get_filename(name)
    if "research_pdca" not in p: return _gc(self, name)
    return builtins.compile(patch(Path(p).read_text(encoding="utf-8"), p), p, "exec", dont_inherit=True)


importlib.machinery.SourceFileLoader.get_code = get_code
_rt = pathlib.Path.read_text


def read_text(self, *a, **k):
    s = _rt(self, *a, **k)
    return patch(s, self) if self.name == "step_gb2.py" else s      # step_gb4 はこのファイルの字を読んで作る


pathlib.Path.read_text = read_text


def L(n, f):
    s = importlib.util.spec_from_file_location(n, H / "code" / f); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


def setrow(r):
    CUR[0] = np.datetime64(r["入る時刻_utc"][:16], "ns"); CUR[1] = float(r["入る値段"])


class Rows:
    """回すたびに今の行の入る値段を置く。"""
    def __init__(self, rows): self.rows = rows
    def __iter__(self):
        for r in self.rows:
            setrow(r); yield r
        CUR[0] = None
    def __len__(self): return len(self.rows)


def sdir(mode, i=None):
    p = BASE / mode / ("W" if i is None else f"sh{i}"); p.mkdir(parents=True, exist_ok=True); return p


def load(mode, n, f):
    p = sdir(mode) / f
    return pickle.loads(p.read_bytes()) if p.exists() else {}


# ---------------- 行ごとの控え(値段で変わる 3 つ) ----------------
def env():
    G4 = L("gb6g4", "step_gb4.py"); return G4, G4.load_gb2(G4.ROLEF, str(BASE / "x.gz"))


def row_(mode, i, n, sec):
    _g, m = env(); m.W = sdir(mode, i); rows = m.main_rows()[int(i)::int(n)]; m.main_rows = lambda: Rows(rows); m.T0 = T0; m.row(float(sec))


def k36(mode, i, n, sec):
    _g, m = env(); m.W = sdir(mode, i); rows = m.main_rows()[int(i)::int(n)]; m.main_rows = lambda: Rows(rows); m.T0 = T0; m.k36(float(sec))


def role(mode, i, n, sec):
    R = L("gb6role", "step_gb4_roleD.py"); d = R.B.G.data(); p = sdir(mode, i) / "roled4_both.pkl"; got = pickle.loads(p.read_bytes()) if p.exists() else {}
    for r in Rows(R.B.main_rows()[int(i)::int(n)]):
        if r["id"] in got: continue
        if time.time() - T0 > float(sec): break
        got[r["id"]] = R.roles(d, R.B.TS(r), R.B.SG(r))["v16"]
        if len(got) % 50 == 0: p.write_bytes(pickle.dumps(got))
    p.write_bytes(pickle.dumps(got)); print("role", i, len(got), "差し替え", HITS)


def merge(mode):
    W = sdir(mode)
    for f in ("row.pkl", "k36_4_both.pkl", "roled4_both.pkl"):
        got = {}
        for p in (BASE / mode).glob(f"sh*/{f}"): got.update(pickle.loads(p.read_bytes()))
        assert len(got) == 2892, (mode, f, len(got)); (W / f).write_bytes(pickle.dumps(got))
    for f in ("bars.pkl", "win.pkl"): shutil.copy(SRC / "W" / f, W / f)
    shutil.copy(W / "roled4_both.pkl", W / "roled4_13_both.pkl")         # 16 本の作りは 13 を読まない(置くだけ)
    return W


def out(mode):
    """step_gb5 の本の型(no75 = 決め72 だけ)をそのまま呼ぶ。控えの置き場だけ替える。"""
    merge(mode); g = L("gb6g5", "step_gb5.py"); S = BASE / mode; g.S = S; g.W = g.S4 = sdir(mode)
    shutil.copy(SRC / "view.pkl", S / "view.pkl")
    m = g.module("no75", "16"); rows = m.main_rows(); m.main_rows = lambda: Rows(rows)
    inner = m.k40_eval; seen = {}

    def k40_eval(d, r, bars_, zones, I, kind36=True):               # 決め83(step_gb5_83.build と同じ): 一度だけ越えて戻った線も反転の足の線に数える
        T, sg = m.TS(r), m.SG(r)
        if (T, sg) not in seen:                                     # 一度だけの線は値段を読まないので、時刻と向きで控える
            seen[T, sg] = sorted({(round(v, 3), tf) for tf, ls in (("H4", m.lines4(d, T)), ("D", m.linesD(d, T))) for v, s, q in ls if m.once(d, T, sg, v, s, q, tf)})
        once = seen[T, sg]
        add = [(v - m.Z_, v + m.Z_, "4時間足の線" if tf == "H4" else "日足の山谷", v) for v, tf in once]
        return inner(d, r, bars_, zones + add, I, kind36=kind36)
    m.k40_eval = k40_eval
    m.out(); print("out", mode, "差し替え", HITS, f"{time.time() - T0:.0f}秒")


def final(mode):
    """out の表に、step_gb5.assemble(戻りが無い行の K40=まだ)と step_gb5_83.assemble(一度だけの線が届けば K09 ○)の決まりを当てる。"""
    rd = lambda p: pd.read_csv(p, comment="#", dtype=str, keep_default_na=False).set_index("id")
    X = rd(BASE / mode / "cols16_no75.csv.gz"); none = rd(TAB / "step_fr7_cols.csv.gz")["戻りの始まり"].reindex(X.index) == ""
    X.loc[none, "K40_新"] = "まだ"
    flip = ((X["K09_一度だけ越えて戻った線"] == "○") | (X["K09_一度だけ越えて戻った線_日足"] == "○")) & (X.K09_新 == "×")
    for i in X.index[flip]:
        vs = [("4時間足の線", v) for v in X.at[i, "K09_一度だけの線"].split()] + [("日足の線", v) for v in X.at[i, "K09_一度だけの線_日足"].split()]
        X.at[i, "K09_新"] = "○"; X.at[i, "K09_届いた物_新"] = "、".join(f"{k} {float(v):.3f}" for k, v in vs)
    return X


# ---------------- K23(役割の帯 = K36 が ○ の帯) ----------------
def k23(mode, sec, i="0", n="1"):
    """決め91(step_sl_k23): 場面の線 = 入る根拠になった線(斜めなら水平の場面の線は無い)、帯の幅は ZW。帯はこの mode の K36 が ○ の帯。数え方と答えは step_tr5_k23 の部品。"""
    T5 = L("gb6tr5", "step_tr5_k23.py"); SL = L("gb6sl", "step_sl_k23.py"); K36 = load(mode, None, "k36_4_both.pkl"); G = SL.entry_lines()
    p = BASE / mode / f"k23_{i}_{n}.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}
    todo = [x for x in T5.M.id[int(i)::int(n)] if x not in done]
    if todo:
        K, E = T5.four_env(); SL.set_z(); d = E.d; assert all(str(d.end[tf].max())[:16] <= "2024-02-01T00:00" for tf in d.end), "2024-02-01 00:00 UTC 以降の足がある"
        for x in todo:
            if time.time() - T0 > float(sec): break
            T, _sg, _price = T5.TS(x); sh = T5.M.at[x, "形"]
            if sh == "e2":
                g = G[x]
                E.recs = {x: dict(k23_tf="", k23_px="", k23_line_t="") if g["kind"] == "斜め" else dict(k23_tf=g["tf"] if g["tf"] in E.B5.N.read.LEVEL_LOOK else "M15", k23_px=g["px"], k23_line_t=g["lt"])}
            r = T5.four_one(E, d, x, [(t, lo, hi, str(T)) for t, lo, hi in K36[x]["ok"]])
            done[x] = T5.answer(sh, T5.flat_of(x), r["a"], r["d"])
        p.write_bytes(pickle.dumps(done))
        assert E.B5.read.Z == SL.ZW and E.B5.N.read.Z == SL.ZW and not SL.set_z(), "後から Z=.03 の部品が読み込まれた"
    got = {}
    for q in (BASE / mode).glob(f"k23_*_{n}.pkl"): got.update(pickle.loads(q.read_bytes()))
    if len(got) == len(T5.M): (BASE / mode / "k23.pkl").write_bytes(pickle.dumps(got))
    print("k23", mode, i, len(done), "/ 全部", len(got))


def line73(mode, sec):
    """参考の列: 線を終値で抜けた_新 の (b)「入る時の値段が反対側」の値段も替えた場合。"""
    g = L("gb6g5b", "step_gb5.py"); g.S = BASE / mode; g.W = sdir(mode)
    m, D5, _I, d = g.env(); _p = load(mode, None, "row.pkl"); start = m.k24_starts()[0]; p = BASE / mode / "l73.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}
    for r in Rows(m.main_rows()):
        if r["id"] in done: continue
        if time.time() - T0 > float(sec): break
        T, sg = m.TS(r), m.SG(r); ex, exT = D5.CK.base_point(d, T, sg, m.read.pull(d, T, sg))[:2]
        done[r["id"]] = "×" if ex is None else "○" if g.new73(m, d, r, ex, _p[r["id"]]["tol"], g.peak73(m, d, r, exT)) else "×"
    p.write_bytes(pickle.dumps(done)); print("line73", mode, len(done), "差し替え", HITS)


# ---------------- 2 段目(K47〜K50 など)とまとめ ----------------
ITEMS = ("K09", "K23", "K29", "K30", "K36", "K40", "K47", "K48", "K49", "K50", "K57")
OUT = TAB / "step_gb6_px.csv.gz"


def join():
    J = L("gb6join", "step_ck_join3.py"); P, ids, got, _mv, bad = J.build(J.TAB); (BASE / "join.pkl").write_bytes(pickle.dumps((P, ids, got, bad))); print("join", f"{time.time() - T0:.0f}秒")


def table():
    J = L("gb6join", "step_ck_join3.py"); P, ids, got, bad = pickle.loads((BASE / "join.pkl").read_bytes()); print("つなぎの作り直し 止まる理由", len(bad), [x[:150] for x in bad[:4]])
    it = pd.read_csv(TAB / "step_ck_items3.csv.gz", comment="#", dtype=str, keep_default_na=False).set_index("id")
    cols = [c for c in it.columns if c in got and not c.endswith(("_理由", "_内訳"))]
    assert all(k in cols for k in ITEMS)
    print("つなぎの作り直し(今の値)と items3 の違い", {c: n for c in cols if (n := sum(got[c].get(i, "") != it.at[i, c] for i in it.index))})
    res = {}
    for mode in ("base", "px"):
        X = final(mode); k23_ = pickle.loads((BASE / mode / "k23.pkl").read_bytes()); assert len(k23_) == len(X) == 2892
        sub = {k: dict(v) for k, v in got.items()}
        for c in cols: sub[c].update(it[c].to_dict())            # 出発点は今の表の答え(今のつなぎの道具の作り直しが表と違う列があるため)
        for k in ("K09", "K29", "K30", "K31", "K36", "K40", "ax_fib", "ax_flip"): sub[k].update(X[k + "_新"].to_dict())
        sub["K23"].update(k23_)
        sub["K09_main_届いた物"].update(X["K09_届いた物_新"].to_dict()); sub["軸_役割の線距離pips"].update(X["軸_役割の線距離pips_新"].to_dict())
        b2 = []
        for (k, _sh), r in J.second(J.TAB, P, ids, sub, b2).items(): sub.setdefault(k, {}).update({i: a for i, (a, _w) in r.items()})
        assert not b2, b2
        res[mode] = sub
    diff0 = {c: n for c in cols if (n := sum(res["base"][c].get(i, "") != it.at[i, c] for i in it.index))}
    print("差し替えなし(行ごとの控えから作り直し)と step_ck_items3 の違い", diff0, "/ 比べた列", len(cols), "行", len(it)); assert not diff0
    new = res["px"]; other = {c: n for c in cols if c not in ITEMS and (n := sum(new[c].get(i, "") != it.at[i, c] for i in it.index))}
    main = pd.read_csv(TAB / "step_dw7_main.csv.gz", comment="#", dtype=str, keep_default_na=False).set_index("id")
    Y = pd.DataFrame(dict(id=it.index, 形=it.形.values, 組_合わせ=main.loc[it.index, "組_合わせ"].values, 向き=it.向き.values))
    Y["入る値段"] = main.loc[it.index, "入る値段"].values
    rows_ = pickle.loads((BASE / "base/W/row.pkl").read_bytes()); Y["直前の5分足の終値"] = [f"{rows_[i]['close']:.3f}" for i in it.index]
    for k in ITEMS:
        Y[k + "_今"] = it[k].values; Y[k + "_入る値段"] = [new[k].get(i, "") for i in it.index]
    for c in other: Y[c + "_今"] = it[c].values; Y[c + "_入る値段"] = [new[c].get(i, "") for i in it.index]
    b73, p73 = (pickle.loads((BASE / m / "l73.pkl").read_bytes()) for m in ("base", "px"))
    Y["参考_73_終値(決め83なし)"] = [b73[i] for i in it.index]; Y["参考_73_入る値段(決め83なし)"] = [p73[i] for i in it.index]
    head = ("# 実験・観測専用 / 売買未使用。手順GB6(code/step_gb6_px.py)。線の支える側・役割の線の候補の近さを見る値段を、直前の5分足の終値→入る値段に替えた時の答え。_今 = step_ck_items3。"
            "今の表は替えない(主の答えは今のまま)。戻りの帯 K31 と K57 の利確の先の線はもう入る値段。参考_73 の列は答えの差し替えに入れていない。勝ち負けは読まない。")
    OUT.write_bytes(gzip.compress((head + "\n" + Y.to_csv(index=False)).encode(), mtime=0))
    print("書いた", OUT.name, len(Y), "行", len(Y.columns), "列")
    grp = lambda q: q.組_合わせ.value_counts().to_dict()
    print("組の内訳(全部)", grp(Y))
    for c in [*ITEMS, *other]:
        q = Y[Y[c + "_今"] != Y[c + "_入る値段"]]
        t = {g: q[q.組_合わせ == g].pipe(lambda z: pd.Series([f"{a}→{b}" for a, b in zip(z[c + "_今"], z[c + "_入る値段"])], dtype=str).value_counts().to_dict()) for g in sorted(set(Y.組_合わせ))}
        print(c, "変わる", len(q), grp(q), {g: v for g, v in t.items() if v}, list(q.id[q.組_合わせ == "主"])[:8])
    print("ITEMS のどれかが変わる行", int(sum(any(Y.at[j, k + "_今"] != Y.at[j, k + "_入る値段"] for k in ITEMS) for j in Y.index)))


if __name__ == "__main__":
    a = sys.argv[1:]; MODE = a[1] if len(a) > 1 else "base"
    if a[0] == "row": row_(*a[1:])
    elif a[0] == "join": join()
    elif a[0] == "table": table()
    else: {"k36": k36, "role": role, "out": out, "k23": k23, "line73": line73}[a[0]](*a[1:])
    print("置き換えた式", PATCHED)
