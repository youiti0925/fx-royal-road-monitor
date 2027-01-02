"""実験。観測専用 / READY通知不可 / 売買未使用。手順GB3 = 手順GB2 に 決め51(日足の役割の帯を K36 と同じ順・同じ決まり。code/step_gb3_roleD.py)・決め52(反転の足の体とひげを 0.0001 円の整数で比べる)・
K36 の代表の段の直し(抜け直しが不合格なら元の抜けで段と帯を決める)を入れた表 tables/step_gb3_cols.csv.gz を作る。step_gb2.py と gb2 の表は変えない。勝ち負けは読まない。
python -B code/step_gb3.py k36 秒 | out 13 | out 16"""
import sys, shutil, types
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
W2 = Path("/tmp/claude-0/s/297670254253/scratchpad/gb2"); W3 = W2.parent / "gb3"; W3.mkdir(exist_ok=True)


def exact_bar(k, d, tf):
    """反転の足の型を 0.0001 円の整数で作り直す(式は missing_items/code/items.py candle と同じ)。k は items.candle の出力。"""
    import numpy as np
    n = "M5" if tf == "5分足" else "M15"; j = int(np.searchsorted(d.end[n], np.datetime64(k["time"], "ns"), "left")); assert str(d.end[n][j])[:16] == str(np.datetime64(k["time"], "m")), (tf, k["time"])
    o, h, l, c = (int(round(float(d.arr[n][q][j]) * 10000)) for q in range(4)); po, pc = (int(round(float(d.arr[n][q][j - 1]) * 10000)) for q in (0, 3)); A = k["atr_pips"] * 100          # 値幅(0.0001 円)
    body, uw, lw, rng = abs(c - o), h - max(o, c), min(o, c) - l, h - l; col = (c > o) - (c < o)
    big = rng >= .5 * A - 1e-6; pin = 1 if big and lw >= .5 * A - 1e-6 and lw >= 2 * body and lw >= 2 * uw else -1 if big and uw >= .5 * A - 1e-6 and uw >= 2 * body and uw >= 2 * lw else 0
    eng = col if col and (pc - po) * col < 0 and max(o, c) >= max(po, pc) and min(o, c) <= min(po, pc) and body > abs(pc - po) and body >= .5 * A - 1e-6 else 0
    names = [x for x in k["names"] if not x.endswith(("ピンバー", "包み足", "ヒゲ"))]
    names = (["下ヒゲピンバー" if pin > 0 else "上ヒゲピンバー"] if pin else []) + (["陽の包み足" if eng > 0 else "陰の包み足"] if eng else []) + names
    names += ["長い上ヒゲ"] if not pin and uw > body and uw >= .5 * A else []
    names += ["長い下ヒゲ"] if not pin and lw > body and lw >= .5 * A else []
    return dict(k, pin=pin, engulf=eng, names=names, body=body / A, uw=uw / A, lw=lw / A)


def load_gb2(role, outname):
    """step_gb2.py の中身を、替える所だけ置き換えて読み込む。"""
    src = (HERE / "step_gb2.py").read_text(encoding="utf-8")
    def rep(a, b, n=1):
        nonlocal src; assert src.count(a) == n, (a, src.count(a)); src = src.replace(a, b)
    rep('scratchpad/gb2', 'scratchpad/gb3')
    # (a) 抜け直しが不合格の時は、段と帯を元の抜けの値で決める(turned() が出入りを抜け直しの範囲で数えるので、元の範囲で数え直す)
    rep('g = o["again"]; v = rp["v6"]; word = self.K.table_word(o["kept"]); ', 'g = o["again"]; v = rp["v6"]; word = self.K.table_word(o["kept"])\n            if g and o["reason"] != "抜け返された後、もう一度そろった":\n                g = None; V = self.N.N.visits(d, T, sg, rp["lo"], rp["hi"], max(1, int(np.searchsorted(d.end["H1"], d.end[rp["tf"]][rp["a"]], "left"))), v["bi"])\n            ')
    rep('"k36b.pkl"', '"k36_3.pkl"', src.count('"k36b.pkl"'))
    rep('_load("gb2rd", "step_gb2_roleD.py"); _p, ROLE = load_pkl("roled.pkl")', f'_load("gb3rd", "step_gb3_roleD.py"); _p, ROLE = load_pkl("{role}")')
    rep('(TAB / "step_gb2_cols.csv.gz").write_bytes', f'(Path("{outname}")).write_bytes')
    rep('手順GB2。', '手順GB3(gb2 に 決め51=日足の役割の帯を K36 と同じ順・同じ決まり・決め52=反転の足は 0.0001 円の整数で比べる・K36 の代表の段の直し。K09_日足帯123・K40_日足帯123 は決め51の(1)〜(3)だけの答え)。')
    rep('code/step_gb2.py\\n" + Y.to_csv', 'code/step_gb3.py\\n" + EXTRA(Y).to_csv')
    rep('USED = ', 'USED = ', src.count('USED = '))
    m = types.ModuleType("gb3base"); m.__file__ = str(HERE / "step_gb2.py"); m.EXTRA = lambda Y: Y
    exec(compile(src, str(HERE / "step_gb2.py"), "exec"), m.__dict__)
    # 決め52: 反転の足の型を整数で作り直して使う
    ev = m.k40_eval
    cache = {}
    def k40_eval(d, r, bars_, zones, I, kind36=True):
        fixed = []
        for e, tf, k in bars_:
            key = (tf, str(k["time"]))
            if key not in cache: cache[key] = exact_bar(k, d, tf)
            fixed.append((e, tf, cache[key]))
        return ev(d, r, fixed, zones, I, kind36=kind36)
    m.k40_eval = k40_eval
    return m


def cut(n0, n1):
    """入る時刻より後の分足を全部消して、日足の役割の帯・波の帯・線・K36・届き方の範囲・反転の足が同じか。40 行(帯がある行 20・ほか 20)。"""
    m = load_gb2("roled3.pkl", str(W3 / "x.gz")); np, pd, read = m.np, m.pd, m.read
    m1, c = m.G.S.load(m.G.FA.CACHE); assert str(m1.t.max()) < "2024-02-01"; d = read.prep(c)
    RD = m._load("gb3cutrd", "step_gb3_roleD.py"); _p, ROLE = m.load_pkl("roled3.pkl"); _p, R = m.load_pkl("row.pkl"); _p, BR = m.load_pkl("bars.pkl"); start, _s = m.k24_starts()
    rows = m.main_rows(); rs = np.random.RandomState(20270153); has = [j for j, r in enumerate(rows) if ROLE[r["id"]]]
    sel = [has[k] for k in rs.permutation(len(has))[:20]]; sel += [j for j in rs.permutation(len(rows)) if j not in sel][:20]
    N = m._load("gb3cutea", "step_ea_k36.py"); m.k36_wrap(N); KA = m.K36All(N); bad = []
    I = m._load("gb3cutit", "../../v7_items/code/items.py")
    def parts(d_, r):
        T, sg, px = m.TS(r), m.SG(r), float(r["入る値段"]); i = r["id"]
        b = [(x["ans"], x["use"], None if x["lo"] is None else round(x["lo"], 3)) for x in (m.band(d_, "H4", T, sg, px), m.band(d_, "D", T, sg, px))]
        role = {v: [(round(x["lo"], 5), round(x["hi"], 5), x["stops"], x["brk"], x["ret"]) for x in xs] for v, xs in RD.roles(d_, T, sg).items()}
        lines = (sorted(round(v, 3) for v, s, q in m.lines4(d_, T) if not m.broken(d_, T, "H4", v, s, q)), sorted(round(v, 3) for v, s, q in m.linesD(d_, T) if not m.broken(d_, T, "D", v, s, q)))
        pb = m.pull_bars(d_, r, start.get(i), I); pb = [(str(e), tf, (y := exact_bar(k, d_, tf))["pin"], y["engulf"], tuple(y["names"])) for e, tf, k in (pb or [])]
        return dict(band=b, role=role, lines=lines, win=m.win_maker(d_)(r), k36=KA.one(d_, r["入る時刻_utc"][:16], r["向き"], px), bars=pb)
    for j in sel[n0:n1]:
        r = rows[j]; Ts = pd.Timestamp(r["入る時刻_utc"][:16]); d2 = read.prep(read.v5.C(m1[m1.t < Ts].reset_index(drop=True), Ts))
        a, b = parts(d, r), parts(d2, r)
        if a != b: bad.append((r["id"], [k for k in a if a[k] != b[k]]))
    print("後の足を消す試し", n0, "〜", n0 + len(sel[n0:n1]), "行 違い", len(bad), bad[:6], f"{__import__('time').time() - m.T0:.0f}秒")


if __name__ == "__main__":
    a = sys.argv[1:]
    for f in ("row.pkl", "bars.pkl", "win.pkl"): shutil.copy(W2 / f, W3 / f)
    for f in ("roled3.pkl", "roled3_13.pkl"): shutil.copy(W2 / f, W3 / f)
    if a[0] == "cut":
        cut(int(a[1]), int(a[2]))
    elif a[0] == "k36":
        m = load_gb2("roled3.pkl", str(W3 / "x.gz")); m.k36(float(a[1]))
    elif a == ["out", "13"]:
        m = load_gb2("roled3_13.pkl", str(W3 / "cols13.csv.gz")); m.out()
    elif a == ["out", "16"]:
        m = load_gb2("roled3.pkl", str(HERE.parent / "tables/step_gb3_cols.csv.gz"))
        x = m.pd.read_csv(W3 / "cols13.csv.gz", comment="#", dtype=str, keep_default_na=False, compression="gzip").set_index("id")
        m.EXTRA = lambda Y: Y.assign(K09_日足帯123=x.loc[Y.id, "K09_新"].values, K40_日足帯123=x.loc[Y.id, "K40_新"].values)
        m.out()
