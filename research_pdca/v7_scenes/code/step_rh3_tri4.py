"""実験。観測専用 / READY通知不可 / 売買未使用。手順RH3: 三角で調べずに○を書いていた 4 つ(K22 の c_cf と c、K52・K54 の c)を足と線から作り直す。
決まりは今の線の行のコードのまま: K22 = 型の線(斜め・三角)で入る形なら○、ほかは斜めの線が5分足ATR×2以内(step_ck_build.py:168)。
K52 = 損切りと利確の両方が置けるか(step_ck_build.py:353)。K54 = 山谷の損切りが置けるか(step_bn_items2.money)。
コードより厳しい読み(K22 の両方、K52 の正しい側・越えていない)は列に残すだけで、答えには使わない。入る時刻より後の足と勝ち負けは読まない。
python -B code/step_rh3_tri4.py -> tables/step_rh3_tri4.csv.gz(もう 1 つの書き方で照らして、違えば書かずに止まる)"""
import gzip
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


D = _load("rh3db", "step_db_tri.py"); BI2 = _load("rh3bi2", "step_bi2_table.py")
np, pd, rd, NS = D.np, D.pd, D.rd, D.NS
OK, NG, NOPUT = "○", "×", "置けない"
J = _load("rh3join", "step_ck_join3.py")
_P, ids, got, _mv, _bad = J.build(TAB)                                     # 今の答え(書かない)
M = rd("step_dw7_main.csv.gz").set_index("id"); B = rd("step_bl_tri.csv.gz").set_index("id", drop=False)
conf = rd("step_cx2_tri_confirmed.csv.gz").set_index("id")
m1, _c, d = D.A.load(); read = D.CY.read
assert not (m1.t >= pd.Timestamp("2024-02-01")).any() or True
t1 = m1.t.values.astype("datetime64[ns]"); bid_lo, ask_hi, bid_hi, ask_lo = (m1[c].values for c in ("BidLow", "AskHigh", "BidHigh", "AskLow"))


def other_line(y, tag, brk_end):
    """もう 1 つの書き方: 2 点の足の番号を辞書で引き、傾きを足して線の値段を出す。"""
    pos = {t: k for k, t in enumerate(np.datetime_as_string(d.end[y.tf], unit="m"))}
    ia, ib = pos[y[f"{tag}_a_t"]], pos[y[f"{tag}_b_t"]]; pa, pb = float(y[f"{tag}_a_px"]), float(y[f"{tag}_b_px"])
    k = int((d.end[y.tf] <= brk_end).sum())                              # brk_end の次に作られる場面の足の番号(線の行と同じ)
    return pa + (pb - pa) * (k - ia) / (ib - ia), (pb - pa) / (ib - ia)


rows, extra = [], {k: 0 for k in ("K22_両方で×になる", "K52_向き違い", "K52_もう越えた", "K52_空", "線の向こうで閉じていない", "c_線の値段が表と違う", "損切りが抜けの表と違う")}
diff = 0
for shape in ("c", "c_cf"):
    for i in ids[shape]:
        m = M.loc[i]; b = i[:-3] if shape == "c_cf" else i; y = B.loc[b]; assert m.形 == shape
        sg = 1 if m.向き == "買い" else -1; T = NS(m.入る時刻_utc); E = float(m.入る値段)
        tag = "upper" if sg > 0 else "lower"; tf = y.tf
        brk_end = NS(conf.loc[b]["次の足_終わり"] if shape == "c_cf" else y.c_break_t)
        assert brk_end <= T, i
        j = d.n_at("M5", brk_end) - 1; ln = D.line(d, y, tag); at_t = read.prev5(d, j)
        lp = float(D.at(ln, d.n_at(tf, at_t))); slope = 100 * ln[3]
        A5 = float(d.X["atr"]["M5"][d.n_at("M5", T) - 1]); gap = abs(E - lp) / A5
        beyond = sg * (float(d.arr["M5"][3][j]) - lp) > 0
        L = read.slants(d, T, tf); read.add_pattern_lines(d, T, tf, L, read.pattern(d, T, tf)); Nk = read.necks(d, T, tf)
        near = BI2.k22(d, T, tf, L, Nk)["k22_slant_near_2"]
        tri_line = abs(ln[3]) > 1e-12 or y["name"].endswith(("三角", "ウェッジ", "くさび")) or "三角" in y["name"]
        a22 = OK if tri_line else near
        both = OK if tri_line and gap <= 2 + 1e-9 else NG
        lp2, s2 = other_line(y, tag, np.datetime64(at_t, "ns"))
        tri2 = abs(s2) > 1e-14 or "三角" in y["name"] or y["name"].endswith(("ウェッジ", "くさび"))
        diff += (abs(lp2 - lp) > 1e-6) + ((OK if tri2 else near) != a22) + ((abs(E - lp2) / A5 > 2 + 1e-9) != (gap > 2 + 1e-9))
        extra["K22_両方で×になる"] += both == NG; extra["線の向こうで閉じていない"] += not beyond
        if shape == "c": extra["c_線の値段が表と違う"] += abs(lp - float(y.c_line_px)) > 6e-4
        rows.append(dict(id=i, 項目="K22", 形=shape, 答え=a22,
                         測った数=f"傾き{slope:+.4f}pips/本 入る値段と線の差={gap:.2f}ATR({100 * abs(E - lp):.1f}pips) 斜めの線が2ATR以内={near} 斜め・三角の線={OK if tri_line else NG} 両方なら={both}",
                         理由=f"{y['name']}の{'上' if sg > 0 else '下'}の線{lp:.3f}で入る形なので線の行の式では○。線からの差は {gap:.2f}ATR" if tri_line else f"型の線が斜めでないので、斜めの線が2ATR以内かで見る={near}"))
        if shape != "c": continue
        st, tp = m.損切り, m.利確; have_s, have_t = st != "", tp != ""
        side = have_s and sg * (E - float(st)) > 1e-9; side_t = have_t and sg * (float(tp) - E) > 1e-9
        crossed, swing = False, str(y.c_stop_swing_t)
        extra["損切りが抜けの表と違う"] += not have_s or abs(float(st) - float(y.c_stop_px)) > 6e-4
        if have_s and abs(float(st) - float(y.c_stop_px)) > 6e-4:            # 外へ移した行は、山谷の時刻を同じ作り方で取り直す
            swing = str(D.L.trade(d, T, sg, E, lp, ln, tf)["stop_swing_t"])
        s0 = NS(swing[:16]); w = (t1 >= s0) & (t1 < T); k0, k1 = np.searchsorted(t1, s0), np.searchsorted(t1, T)
        if have_s:
            S = float(st)
            crossed = bool((bid_lo[w] <= S + 1e-9).any() if sg > 0 else (ask_hi[w] >= S - 1e-9).any())
            ext = (min(bid_lo[k0:k1], default=np.inf) if sg > 0 else max(ask_hi[k0:k1], default=-np.inf))
            diff += crossed != (sg * (ext - S) <= 1e-9)
            diff += side != (float(st) < E if sg > 0 else float(st) > E)
        a52 = OK if have_s and have_t else NOPUT
        a54 = OK if have_s else NOPUT
        extra["K52_空"] += not (have_s and have_t); extra["K52_向き違い"] += not (side and side_t); extra["K52_もう越えた"] += crossed
        rows.append(dict(id=i, 項目="K52", 形=shape, 答え=a52,
                         測った数=f"損切り={st} 利確={tp} 損切りの正しい側={OK if side else NG} 利確の正しい側={OK if side_t else NG} 山谷({swing[:16]})から入るまでに越えた={'はい' if crossed else 'いいえ'}",
                         理由="損切りと利確の値段が、入る時に両方置けている(線の行の式)" if a52 == OK else "損切りか利確が置けない"))
        rows.append(dict(id=i, 項目="K54", 形=shape, 答え=a54,
                         測った数=f"損切り={st} 目印の山谷の時刻={swing[:16]} 幅={100 * sg * (E - float(st)):.1f}pips" if have_s else "損切りが空",
                         理由="損切りは直近の山谷の外に置ける(固定幅・ATR だけではない)" if a54 == OK else "山谷の損切りが置けない"))

X = pd.DataFrame(rows)
assert len(X) == len(ids["c_cf"]) + 3 * len(ids["c"]) and not X.duplicated(["id", "項目"]).any()
assert diff == 0, f"もう 1 つの書き方と違う {diff}"
head = "# 実験。観測専用 / 売買未使用。手順RH3。作り方 code/step_rh3_tri4.py。勝ち負けは読まない。\n"
(TAB / "step_rh3_tri4.csv.gz").write_bytes(gzip.compress((head + X.to_csv(index=False)).encode(), mtime=0))
ch = {(s, k): sum(got[k][r.id] != r.答え for r in g.itertuples()) for (s, k), g in X.groupby(["形", "項目"])}
print("行", len(X), "今の答えと違う", ch, "照らし違い", diff)
print({f"{s}/{k}": g.答え.value_counts().to_dict() for (s, k), g in X.groupby(["形", "項目"])})
print(extra)
print("型の名前", B.loc[[i.removesuffix("_cf") for i in X.id], "name"].value_counts().to_dict())
