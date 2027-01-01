"""実験。観測専用 / READY通知不可 / 売買未使用。手順DT: K28(首も、実体の終値で ATR×0.3 以上抜け・次の足が同じ向き)を K33 の首に当てた列。勝ち負けは読まない。
K33_k28: 型の足(首が出ている 5分/15分/1時間足)の終値と ATR で、read.state_of(K28 の関数)をそのまま使う。山(底)を作った足そのものから読む。
  ○=抜けて確かめた / まだ=型はあるが(0.3に届かない・次の足が戻った・次の足がまだ・抜けていない) / ×=型が無い・逆の型・首を抜けた後に山(底)を超えて型が消えた
  三角: 首の型が上で○、または三角の線の抜け(step_bn の K28 の文)が○なら○、それ以外は まだ。確かめ後の三角(c_cf)は線の抜けを数で確かめて○。
K33_main(主の列)= 線の行は今の決まり「首がはっきり=×は×」と K28 の両方、三角は K33_k28。
K33_k28_首がはっきり は、今の決まり「首がはっきり=×は×」を残した版(比べる列)。K33_k28_m5 は同じ首を 5分足と 5分ATR で読んだ版(比べる列)。
python -B code/step_dt_k33.py build / cut 始め 終わり(30行のうち) """
import gzip
import importlib.util
import re
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
rd = lambda f: pd.read_csv(TAB / f, comment="#", dtype=str, keep_default_na=False)
OK, NG, WAIT = "○", "×", "まだ"
CLEAR = ("はっきり抜けた", "抜けた後に線へ戻った", "戻って返した")          # v7_items/code/items.py:25 と同じ
OWN = re.compile(r"^(二つの山|二つの底|三尊|逆三尊)\((?:成立|候補)\) 首([\d.]+) 山谷([\d.]+)\(([\dT:-]+)\)・([\d.]+)\(([\dT:-]+)\)")
K = _load("dtk36", "step_cx2_k36.py")
read = K.read


class Shim:
    """state_of は "M5" の足と ATR で読むので、"M5" を型の足に差し替えて同じ関数を使う。"""
    def __init__(self, d, tf):
        off = d.off.get(tf, 0); n = len(d.end[tf]); a = np.full(n, np.nan); x = d.X["atr"][tf]; a[off:off + len(x)] = x[:n - off]
        self.d, self.tf = d, tf
        self.arr = {"M5": d.arr[tf]}; self.end = {"M5": d.end[tf]}; self.X = {"atr": {"M5": a}}

    def n_at(self, _tf, T):
        return self.d.n_at(self.tf, T)


def find_neck(d, T, m):
    name, neck, av, at, bv, bt = m[1], float(m[2]), float(m[3]), m[4], float(m[5]), m[6]
    top = name in ("二つの山", "三尊")
    for tf in ("M5", "M15", "H1"):
        q = read.necks(d, T, tf)["tops" if top else "bottoms"]
        if q["name"].startswith(name) and q["a_t"] == at and q["b_t"] == bt and abs(q["neck_px"] - neck) < .0015:
            return tf, q, top
    return None


def judge(d, T, tf, q, top, ptf):
    """首 q(型の足 tf)を、ptf の足と ATR で読む。-> 列。b = 2つ目の山(底)を作った足(型の足)。"""
    sg = -1 if top else 1; neck = q["neck_px"]
    b = int(np.searchsorted(d.end[tf], np.datetime64(q["b_t"], "ns")))
    born = b if ptf == tf else d.n_at(ptf, d.end[tf][b]) - 1       # 5分足の版は、その型の足の終わりの5分足から
    s = Shim(d, ptf); ln = (born, neck, born, 0.0, [])
    st = read.state_of(s, T, "M5", ln, sg, born)
    n = d.n_at(ptf, T); c = d.arr[ptf][3]
    o = dict(state=st["state"], ans=OK if st["state"] in CLEAR else WAIT, brk_t=st["brk_t"], dec_t=st["dec_t"], pips="", atr="", nxt="",
             peak_bar_broke=OK if sg * (float(d.arr[tf][3][b]) - neck) > 0 else NG)
    if st["dec_t"]:
        i = int(np.searchsorted(d.end[ptf], np.datetime64(st["dec_t"], "ns"))); w = sg * (float(c[i]) - neck)
        o.update(pips=round(100 * w, 1), atr=round(w / float(s.X["atr"]["M5"][i]), 2), nxt="まだ" if i + 1 >= n else "同じ向き" if sg * (c[i + 1] - c[i]) > read.EPS else "戻った")
    return o


def one(d, i, form, T, why, miss):
    """線の行と三角の首の型。-> (列, 型の首の値段 or None)"""
    o = dict(型="", 型の足="", 首="", 抜けた足_外へ出た="", 抜けた足_決めた="", 抜け幅_pips="", 抜け幅_ATR="", 次の足="", 状態="", 山谷の足が首を抜けた="", K33_k28=NG, K33_k28_m5=NG)
    m = OWN.match(why)
    if not m:
        o["状態"] = "首を抜けた後に型が消えた" if re.match(r"^(二つの山|二つの底|三尊|逆三尊)\((山を超えた|底を割った)\)", why) else "入る向きの型が無い"
        return o
    got = find_neck(d, T, m)
    if got is None:
        miss.append(i); o.update(状態="首が引き直せない", K33_k28=WAIT, K33_k28_m5=WAIT); return o
    tf, q, top = got
    a = judge(d, T, tf, q, top, tf); f = judge(d, T, tf, q, top, "M5")
    o.update(型=m[1], 型の足=tf, 首=round(q["neck_px"], 3), 抜けた足_外へ出た=a["brk_t"], 抜けた足_決めた=a["dec_t"], 抜け幅_pips=a["pips"], 抜け幅_ATR=a["atr"], 次の足=a["nxt"], 状態=a["state"],
             山谷の足が首を抜けた=a["peak_bar_broke"], K33_k28=a["ans"], K33_k28_m5=f["ans"])
    return o


def inputs():
    I = rd("step_ck_items.csv.gz"); W = rd("step_ck_reasons.csv.gz")
    why = W[W["item"] == "K33"].set_index("id").numbers.to_dict(); k28 = W[W["item"] == "K28"].set_index("id").numbers.to_dict()
    bn = rd("step_bn_items.csv.gz").set_index("id")
    return I, why, k28, bn


def row(d, r, why, bn, miss):
    i = r["id"]; T = np.datetime64(r["入る時刻_utc"][:16], "ns")
    if r["形"] != "c": return one(d, i, r["形"], T, why.get(i, ""), miss)
    o = one(d, i, "c", T, bn.at[i, "K33_why"], miss)          # 三角: 首の型
    line = _k28_step(bn.at[i, "K28_why"])[0]
    if o["K33_k28"] != OK and line == OK: o["状態"] = "三角の線の抜けが○"
    ans = OK if OK in (o["K33_k28"], line) else WAIT
    o.update(K33_k28=ans, K33_k28_m5=OK if OK in (o["K33_k28_m5"], line) else WAIT)
    return o


_k28_step = _load("dtk33t", "step_cx2_k33tri.py").k28_step


def cf_check(d):
    """確かめ後の三角 89 行: 届いた足が線を 0.3×5分ATR 以上抜け、次の足が同じ向きか。線は step_db_tri.line。"""
    D = _load("dtdb", "step_db_tri.py"); B = rd("step_bl_tri.csv.gz").set_index("id", drop=False); R = rd("step_cx2_tri_confirmed.csv.gz").set_index("id")
    T = rd("step_cx2_trirows.csv.gz"); out = []
    for cid in T.id:
        i0 = cid[:-3]; r = R.loc[i0]; y = B.loc[i0]; sg = 1 if r["確かめ_向き"] == "上" else -1
        ln = D.line(d, y, "upper" if sg > 0 else "lower")
        i, j = (int(np.searchsorted(d.end["M5"], np.datetime64(r[k], "ns"))) for k in ("届いた足_終わり", "次の足_終わり"))
        c = d.arr["M5"][3]; w = sg * (float(c[i]) - float(read.v6h.at(ln, d.n_at(y["tf"], read.prev5(d, i)))))
        atr = float(d.X["atr"]["M5"][i]); ok = w >= read.BREAK_ATR * atr - 1e-9 and sg * (c[j] - c[i]) > 1e-9
        out.append(dict(id=cid, 形="c_cf", 状態="三角の線の抜け(確かめ後)", 抜けた足_決めた=r["届いた足_終わり"], 抜け幅_pips=round(100 * w, 1), 抜け幅_ATR=round(w / atr, 2),
                        次の足="同じ向き" if sg * (c[j] - c[i]) > 1e-9 else "戻った", K33_k28=OK if ok else WAIT))
    return out


def build():
    d = K.context(); I, why, k28, bn = inputs(); miss = []; rows = []
    old = I.set_index("id").K33.to_dict(); nk = {i: re.search(r"首がはっきり=(×)", w) is not None for i, w in why.items()}
    for r in I.to_dict("records"):
        o = dict(id=r["id"], 形=r["形"], 数える組=r["数える組"], 入る時刻_utc=r["入る時刻_utc"], K33_old=r["K33"], **row(d, r, why, bn, miss))
        o["K33_k28_首がはっきり"] = NG if r["形"] != "c" and o["K33_k28"] == OK and nk.get(r["id"]) else o["K33_k28"]
        rows.append(o)
    cf = cf_check(d)
    main_cf = rd("step_cx2_trirows.csv.gz").set_index("id")["数える組"].to_dict()
    for o in cf: o.update(数える組=main_cf[o["id"]], K33_old=OK)
    X = pd.DataFrame(rows + cf).fillna("")
    X["K33_main"] = [NG if f == "e2" and nk.get(i) else v for i, f, v in zip(X.id, X.形, X.K33_k28)]
    head = "# 実験。観測専用 / 売買未使用。手順DT。K28 を K33 の首に当てた列。作り方 code/step_dt_k33.py。勝ち負けは計算していない。\n"
    (TAB / "step_dt_k33.csv.gz").write_bytes(gzip.compress((head + X.to_csv(index=False)).encode(), mtime=0))
    axes(X, d)
    m = X[(X["数える組"] == "主") & (X.形 != "c_cf")]
    mm = X["数える組"] == "主"
    print("K33_main 主", X[mm].groupby("形").K33_main.value_counts().to_dict(), "空欄", int((X.K33_main == "").sum()))
    print("行", len(X), "首が引き直せない", len(miss), miss[:5])
    for name, z in (("主", m), ("全部", X[(X["数える組"] != "落ちた(数えない)") & (X.形 != "c_cf")])):
        print(name, len(z), "今", z.K33_old.value_counts().to_dict(), "→k28", z.K33_k28.value_counts().to_dict(), "首がはっきりを残す版○", int((z["K33_k28_首がはっきり"] == OK).sum()), "5分足版○", int((z.K33_k28_m5 == OK).sum()))
        print("   前→後", (z.K33_old + "→" + z.K33_k28).value_counts().to_dict())
    z = X[X.型 != ""]; print("型がある行", len(z), "山谷を作った足が首を抜けた", int((z.山谷の足が首を抜けた == OK).sum()), "(主", int(((z.数える組 == "主") & (z.山谷の足が首を抜けた == OK)).sum()), ") 状態", z.状態.value_counts().to_dict())
    c = X[X.形 == "c_cf"]; print("確かめ後の三角", len(c), "0.3と次の足を満たす", int((c.K33_k28 == OK).sum()), "抜け幅ATRの最小", c.抜け幅_ATR.astype(float).min())
    same_line(d, X, I, k28)


def cf_axes(d):
    """確かめ後の三角の行を、step_dp_axes と同じ測り方で(戻りの帯・役割の帯の距離)。"""
    BI2 = _load("dtbi2", "step_bi2_table.py"); BD = _load("dtbd", "step_bd_table.py"); R = rd("step_cx2_trirows.csv.gz"); rows = {}
    for r in R.to_dict("records"):
        T = np.datetime64(r["入る時刻_utc"][:16], "ns"); sg = 1 if r["向き"] == "買い" else -1; px = float(r["入る値段"]); atr = float(BD.atr(d, "H1", T))
        o = dict(形="c_cf", 数える組=r["数える組"], 入る時刻_utc=r["入る時刻_utc"], 入る値段=r["入る値段"], atr_h1_pips=str(round(atr, 1)), K31=r["K31"], K33=r["K33"], K36=r["K36"])
        for a, item in (("fib", "K31"), ("flip", "K36")):
            lo = hi = None; src = ""
            if r[item] == OK:
                if a == "fib":
                    w = read.wave_big(d, "H4", T)
                    if w["dir"] != 0 and w["ok"]:
                        q = BI2.k31(d, T, sg, f"{w['depth']:.3f}")
                        if q["k31C_start_px"] != "":
                            s, e = float(q["k31C_start_px"]), float(q["k31C_end_px"]); lo, hi = sorted((e + .5 * (s - e), e + .618 * (s - e))); src = "戻りの50〜61.8%"
                else:
                    k = K.kept(d, T, sg)["rp"]; lo, hi, src = float(k["lo"]), float(k["hi"]), k["tf"] + "の帯"
            dist = None if lo is None else 100 * max(lo - px, px - hi, 0.0); near = dist is not None and dist <= atr + 1e-9
            o.update({"ax_" + a: OK if near else NG, a + "_dist_pips": "" if dist is None else str(round(dist, 1)), a + "_dist_atr": "" if dist is None else str(round(dist / atr, 2)), a + "_src": src})
        o.update(DPのaxis_n="", DPのK30_axes="", DPのK29_axes="")
        rows[r["id"]] = o
    P = pd.DataFrame.from_dict(rows, orient="index"); P.index.name = "id"
    return P.drop(columns=["DPのaxis_n", "DPのK30_axes", "DPのK29_axes"])


def axes(X, d):
    P = rd("step_dp_axes.csv.gz").set_index("id"); P = pd.concat([P, cf_axes(d)]); bl = rd("step_bl_tri.csv.gz").set_index("id"); cy = rd("step_cy_trades.csv.gz").set_index("id")
    V = X.set_index("id"); rows = []
    for i, p in P.iterrows():
        v = V.loc[i]; px = float(p.入る値段); atr = float(p.atr_h1_pips); ans = v.K33_main; lv = None; src = ""
        if ans == OK:
            if v.首 != "" and v.状態 != "三角の線の抜けが○": lv, src = float(v.首), "首"
            elif p.形 in ("c", "c_cf"): lv, src = float(bl.at[i[:-3] if p.形 == "c_cf" else i, "c_line_px"]), "三角の抜けた線"
        dist = None if lv is None else 100 * abs(px - lv); near = dist is not None and dist <= atr + 1e-9
        o = p.to_dict(); o.update(id=i, K33=ans, ax_pat=OK if near else NG, pat_dist_pips="" if dist is None else round(dist, 1), pat_dist_atr="" if dist is None else round(dist / atr, 2), pat_src=src)
        n = sum(o["ax_" + a] == OK for a in ("fib", "pat", "flip"))
        o.update(axis_n=n, K30_axes=OK if n >= 2 else NG, K29_axes=OK if n == 3 else NG, item_n=sum(o[k] == OK for k in ("K31", "K33", "K36")),
                 DPのaxis_n=p.axis_n, DPのK30_axes=p.K30_axes, DPのK29_axes=p.K29_axes)
        rows.append(o)
    A = pd.DataFrame(rows); A = A[["id"] + [c for c in A.columns if c != "id"]].rename(columns={"K33": "K33_main"})
    head = "# 実験。観測専用 / 売買未使用。手順DT。step_dp_axes の型の軸だけを K33_main(首がはっきりと K28 の両方)に替え、確かめ後の三角 89 行(c_cf)を足した表。前の版は step_dt_axes_v1。item_n は距離を見ない ○ の数。勝ち負けは計算していない。\n"
    (TAB / "step_dt_axes.csv.gz").write_bytes(gzip.compress((head + A.to_csv(index=False)).encode(), mtime=0))
    mm = A["数える組"] == "主"
    for name, z in (("主(線+確かめ後の三角)", A[mm & (A.形 != "c")]), ("主(線+前の形の三角)", A[mm & (A.形 != "c_cf")])):
        print("軸", name, len(z), "axis_n", z.axis_n.value_counts().sort_index().to_dict(), "K30○", int((z.K30_axes == OK).sum()), f"(DP {int((z['DPのK30_axes'] == OK).sum())})", "K29○", int((z.K29_axes == OK).sum()), f"(DP {int((z['DPのK29_axes'] == OK).sum())})",
              "item_n", z.item_n.value_counts().sort_index().to_dict())


def same_line(d, X, I, k28):
    """K28 の主の答えの線(文の「状態を決めた足」の終値-抜け幅)が K33 の首と同じ値段(1pip以内)の行。"""
    V = X.set_index("id"); got = []
    for r in I.to_dict("records"):
        i = r["id"]; v = V.loc[i]; w = k28.get(i, ""); m = re.search(r"足\)?\)?([\d]{4}-\d\d-\d\dT\d\d:\d\d)の抜け幅(-?[\d.]+)pips", w)
        if v.首 == "" or not m or r["形"] == "c": continue
        sg = 1 if v.型 in ("二つの底", "逆三尊") else -1
        j = int(np.searchsorted(d.end["M5"], np.datetime64(m[1], "ns"))); line = float(d.arr["M5"][3][j]) - sg * float(m[2]) / 100
        if abs(line - float(v.首)) <= .01 + 1e-9: got.append(dict(kind=w.split(":")[0], K28=r["K28"], k28=v.K33_k28, m5=v.K33_k28_m5, main=r["数える組"] == "主"))
    G = pd.DataFrame(got)
    if not len(G): print("K28 の線と首が同じ行 0"); return
    print("K28 の線と首が同じ行", len(G), "主", int(G.main.sum()), G.kind.value_counts().to_dict())
    print("  K28→K33_k28", (G.K28 + "→" + G.k28).value_counts().to_dict()); print("  K28→5分足版", (G.K28 + "→" + G.m5).value_counts().to_dict())


def cut(a, b):
    m1, _c = K.AU.S.load(K.AU.CACHE); full = rd("step_dt_k33.csv.gz").set_index("id"); I, why, _k, bn = inputs()
    J = I[I.id.isin(full[full.型 != ""].index)].reset_index(drop=True); idx = [int((k + .4) * len(J) / 30) for k in range(30)]; bad = 0
    for k, j in enumerate(idx[a:b], a + 1):
        r = J.iloc[j].to_dict(); t = pd.Timestamp(r["入る時刻_utc"][:16])
        d2 = read.prep(read.v5.C(m1[m1.t < t].reset_index(drop=True), t)); o = row(d2, r, why, bn, [])
        diff = [(c, full.at[r["id"], c], str(v)) for c, v in o.items() if str(v) != full.at[r["id"], c]]
        bad += bool(diff); print("cut", k, r["id"], "違い" if diff else "同じ", diff[:4], flush=True)
    print(f"違う行 {bad} / {len(idx[a:b])}")


if __name__ == "__main__":
    if sys.argv[1] == "build": build()
    else: cut(int(sys.argv[2]), int(sys.argv[3]))
