"""実験。観測専用 / READY通知不可 / 売買未使用。手順FE: 利確の壁の一覧と K10 の壁の一覧のずれ(200本より昔の週足の山谷は K10 にだけある。FIX 297)。
入る時刻までに閉じた足だけ。勝ち負けは読まない・数えない。step_dw6_main は変えない。
python -B step_fe.py walls [秒] / beyond / tp [秒] (持っている・いないの当て直し)/ check [秒]"""
import importlib.util
import pickle
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
import numpy as np
import pandas as pd

CODE = Path(__file__).resolve().parent; HERE = CODE.parent; TAB = HERE / "tables"
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/fe"); EPS = 5e-4
OK, NG = "○", "×"
rd = lambda f: pd.read_csv(TAB / f, comment="#", dtype=str, keep_default_na=False)
OLDW = "200本より昔の週足の山谷"


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, CODE / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


def head(text):
    return f"# 実験。観測専用 / 売買未使用。手順FE: {text}勝ち負けは無い。作り方 code/step_fe.py。\n"


def put(X, name, text):
    (TAB / name).write_text(head(text) + X.to_csv(index=False))


def cached(name):
    p = WORK / name
    return p, pickle.loads(p.read_bytes()) if p.exists() else {}


def walls(sec):
    """行ごとの K10 の壁(step_dw6_k10 の関数をそのまま呼ぶ)。-> {id: [(値段, 名前, 日付)]}"""
    t0 = time.time(); K = _load("fek10", "step_dw6_k10.py"); CY = K._load("fecy", "step_cy_build.py"); d = CY.A.load()[2]
    M = rd("step_dw6_main.csv.gz"); p, done = cached("walls.pkl")
    for r in M.to_dict("records"):
        i = r["id"]
        if i in done: continue
        if time.time() - t0 > sec: break
        T = K.NS(r["入る時刻_utc"]); E = float(r["入る値段"]); sg = 1 if r["向き"] == "買い" else -1
        yen = float(np.floor(E + 1e-9) + 1 if sg > 0 else np.ceil(E - 1e-9) - 1)
        day = lambda tf, q: str(d.end[tf][q])[:10]
        L = [(m["px"], m["name"], day(m["tf"], m["q"])) for m in CY.ST.dw_swings(d, T)] + [(yen, "1円のキリ番", "")]
        L += [(q_, "800本より昔の日足の山谷", day("D", q)) for q_, q in K.old_walls(CY, d, T, sg, E)]
        L += [(q_, OLDW, day("W", q)) for q_, q in K.old_weeks(CY, d, T, sg, E)]
        done[i] = [(round(float(x), 3), n, dd) for x, n, dd in L if sg * (x - E) > EPS]
    p.write_bytes(pickle.dumps(done)); print("壁", len(done), "/", len(M))


def over(sg, tp, px):
    """利確が壁 px の先にある(壁の方が手前)。"""
    return sg * (tp - px) > EPS


def beyond():
    M = rd("step_dw6_main.csv.gz"); W = cached("walls.pkl")[1]; assert set(M.id) == set(W); rows = []
    for r in M.to_dict("records"):
        sg = 1 if r["向き"] == "買い" else -1; tp = float(r["利確"])
        L = sorted([w for w in W[r["id"]] if over(sg, tp, w[0])], key=lambda w: sg * w[0])
        if not L: continue
        px, name, day = L[0]
        rows.append(dict(id=r["id"], 向き=r["向き"], 入る値段=r["入る値段"], 利確=r["利確"], 利確の種類=r["利確の種類"], 壁の値段=px, 壁の名前=name, 壁の日付=day,
                         差pips=round(100 * sg * (tp - px), 1), 手前の壁の数=len(L), 手前の壁の名前ぜんぶ="・".join(sorted({w[1] for w in L})), 組=r["組_合わせ"]))
    X = pd.DataFrame(rows); put(X, "step_fe_beyond.csv", "利確が K10 の壁の一覧の先にある行(壁は一番手前)。")
    print("行", len(X), X.組.value_counts().to_dict()); print(X.groupby(["壁の名前", "組"]).size().to_dict())


def newtp(M, W):
    """昔の週足の壁を足して置き直す(今の利確より手前の時だけ変わる)。-> {id: (利確, 日付)}"""
    out = {}
    for r in M.to_dict("records"):
        sg = 1 if r["向き"] == "買い" else -1
        L = [w for w in W[r["id"]] if w[1] == OLDW and over(sg, float(r["利確"]), w[0])]
        if L: px, _n, day = min(L, key=lambda w: sg * w[0]); out[r["id"]] = (px, day)
    return out


def tp():
    V = _load("fecv", "step_cv_build.py"); EI = _load("feei", "step_ei.py")
    M = rd("step_dw6_main.csv.gz"); W = cached("walls.pkl")[1]; ch = newtp(M, W)
    m1 = V.A.load()[0]; assert str(m1.t.max()) < "2024-02-01"; m = EI.arrays(m1)
    ev = rd("step_bn_events.csv.gz").set_index("id"); conf = rd("step_cx2_tri_confirmed.csv.gz").set_index("id"); bl = rd("step_bl_tri.csv.gz").set_index("id")
    D5 = rd("step_dw5_main.csv.gz"); old3 = dict(zip(D5.id, D5.組_三角だけ))
    X = M.copy(); X["前の三角だけ"] = [old3.get(i, EI.CMP) for i in X.id]; X["ok"] = X["2倍以上"] == OK
    a, b = EI.regroup(X, m, ev, conf, bl)
    print("変える前に組を作り直して dw6 と違う: 合わせ", int((np.array(a) != X.組_合わせ.values).sum()), "三角だけ", int((np.array(b) != X.組_三角だけ.values).sum()))
    info = {}
    for n, r in enumerate(M.to_dict("records")):
        i = r["id"]
        if i not in ch: continue
        sg = 1 if r["向き"] == "買い" else -1; new, day = ch[i]
        rr, good = EI.ratio(sg, float(r["入る値段"]), float(r["損切り"]), new)[:2]
        X.loc[n, "利確"] = str(new); X.loc[n, "倍率"] = str(rr); X.loc[n, "2倍以上"] = OK if good else NG; X.loc[n, "ok"] = bool(good)
        info[i] = dict(new=new, day=day, rr=rr, good=bool(good))
    a2, b2 = EI.regroup(X, m, ev, conf, bl)
    X["a"], X["b"] = a2, b2
    rows = []
    for r, x in zip(M.to_dict("records"), X.to_dict("records")):
        i = r["id"]; c = info.get(i)
        if not c and (x["a"], x["b"]) == (r["組_合わせ"], r["組_三角だけ"]): continue
        rows.append(dict(id=i, 向き=r["向き"], 入る値段=r["入る値段"], 損切り=r["損切り"], 利確_前=r["利確"], 利確_新=c["new"] if c else r["利確"], 新しい壁の日付=c["day"] if c else "",
                         倍率_前=r["倍率"], 倍率_新=c["rr"] if c else r["倍率"], 落ちる="落ちる" if c and not c["good"] else "",
                         組_合わせ_前=r["組_合わせ"], 組_合わせ_新=x["a"], 組_三角だけ_前=r["組_三角だけ"], 組_三角だけ_新=x["b"], 訳="利確を置き直した" if c else "ほかの行が変わって持つ・持たないが変わった"))
    Y = pd.DataFrame(rows); put(Y, "step_fe_tp.csv", "昔の週足の壁を利確にも足して置き直した行と、それで組が変わる行。")
    print("利確が変わる", len(ch), "落ちる", int((Y.落ちる != "").sum()), "組が変わる", int(((Y.組_合わせ_前 != Y.組_合わせ_新) | (Y.組_三角だけ_前 != Y.組_三角だけ_新)).sum()))
    print(Y.to_string(index=False, columns=["id", "利確_前", "利確_新", "倍率_前", "倍率_新", "落ちる", "組_合わせ_前", "組_合わせ_新", "組_三角だけ_前", "組_三角だけ_新"], max_rows=30))


def walls2(d, T, sg, E):
    """確かめ用の別の書き方(足の列から直に)。日足・週足の山谷と昔の壁を作り直す。1円は先の最初の 1 つ。-> [(値段, 名前)]"""
    out = [((int(np.floor(E + 1e-9)) + 1) if sg > 0 else (int(np.ceil(E - 1e-9)) - 1), "1円のキリ番")]
    for tf, name, k, keep, oname in (("D", "日足の山谷", 5, 800, "800本より昔の日足の山谷"), ("W", "週足の山谷", 2, 200, OLDW)):
        n = int((d.end[tf] <= T).sum()); _o, h, l, c = (np.asarray(v[:n], float) for v in d.arr[tf])
        a = max(0, n - keep)
        for i in range(a + k, n - k):                                                     # 窓の中: 両側 k 本と同じか上(下)
            if h[i] >= h[i - k:i + k + 1].max(): out.append((h[i], name))
            if l[i] <= l[i - k:i + k + 1].min(): out.append((l[i], name))
        x = h if sg > 0 else l
        five = d.end["M5"]; c5 = np.asarray(d.arr["M5"][3], float)
        tail = c5[(five > d.end[tf][n - 1]) & (five <= T)]
        kk = WING[tf]
        for i in range(kk, a):                                                            # 窓より昔: 左より上、右と同じか上
            y = sg * x[i - kk:i + kk + 1]
            if i + kk >= n or not (y[kk] > y[:kk].max() and y[kk] >= y[kk + 1:].max()): continue
            if sg * (x[i] - E) <= EPS: continue
            later = np.concatenate([c[i + 1:n], tail])
            if len(later) and (sg * later).max() - sg * x[i] > TOUCH + 1e-9: continue
            if tf == "D":
                te = d.end["D"][i]; s5 = (five > te) & (five <= T); h1e = d.end["H1"]; s1 = (h1e > te) & (h1e <= five[0])
                got = np.concatenate([sg * c5[s5], sg * np.asarray(d.arr["H1"][3], float)[s1]])
                if len(got) and got.max() - sg * x[i] >= .01 - 1e-9: continue
            out.append((x[i], oname))
    return [(round(float(p), 3), n_) for p, n_ in out if sg * (p - E) > EPS]


def check(sec):
    """全行を別の書き方で数え直し、step_fe_beyond・step_fe_tp の利確と突き合わせる。"""
    global WING, TOUCH
    t0 = time.time(); CY = _load("fecy2", "step_cy_build.py"); d = CY.A.load()[2]; WING, TOUCH = CY.read.WING, CY.read.TOUCH
    M = rd("step_dw6_main.csv.gz"); p, done = cached("check.pkl")
    for r in M.to_dict("records"):
        i = r["id"]
        if i in done: continue
        if time.time() - t0 > sec: break
        done[i] = walls2(d, np.datetime64(r["入る時刻_utc"][:16], "ns"), 1 if r["向き"] == "買い" else -1, float(r["入る値段"]))
    p.write_bytes(pickle.dumps(done)); print("数え直し", len(done), "/", len(M))
    if len(done) < len(M): return
    B = rd("step_fe_beyond.csv").set_index("id"); Y = rd("step_fe_tp.csv").set_index("id"); W = cached("walls.pkl")[1]; bad = []; diffset = 0
    for r in M.to_dict("records"):
        i = r["id"]; sg = 1 if r["向き"] == "買い" else -1; tp_ = float(r["利確"])
        diffset += {(w[0], w[1]) for w in W[i]} != set(done[i])
        near = sorted((w for w in done[i] if over(sg, tp_, w[0])), key=lambda w: sg * w[0])
        if bool(near) != (i in B.index) or (near and abs(near[0][0] - float(B.at[i, "壁の値段"])) > 1e-6): bad.append((i, "beyond", near[:1]))
        old = [w[0] for w in done[i] if w[1] == OLDW and over(sg, tp_, w[0])]
        mine = min(old, key=lambda v: sg * v) if old else tp_
        got = float(Y.at[i, "利確_新"]) if i in Y.index else tp_
        if abs(mine - got) > 1e-6: bad.append((i, "tp", mine, got))
    print("全", len(M), "行: 違い", len(bad), bad[:6], " 壁の一覧そのものが違う行", int(diffset))


def cols():
    """利確が変わる行だけ、利確を読む項目を新しい利確で作り直す(式は step_dc_cols.one と picture_gate)。"""
    DC = _load("fedc", "step_dc_cols.py"); Y = rd("step_fe_tp.csv"); Y = Y[Y.訳 == "利確を置き直した"]
    old = rd("step_dw6_cols.csv.gz").set_index("id"); R = {q["id"]: q for q in DC.rows()}; d = DC.A.load()[2]; rows = []
    for r in Y.to_dict("records"):
        i = r["id"]; q = dict(R[i], tp=float(r["利確_新"]), stop=float(r["損切り"]), kind="週足の山谷"); o = DC.one(d, q); T = np.datetime64(q["T"], "ns")
        n = d.n_at("W", T); P = np.array(sorted(DC.read.pivots(d, "W")[0 if q["sg"] > 0 else 1]), int)
        P = P[(P < n - 200) & (np.abs(np.round(d.arr["W"][1 if q["sg"] > 0 else 2][P], 3) - q["tp"]) < 6e-4)]
        t = d.end["W"][P[0] + DC.read.WING["W"]]; assert t <= T
        good = r["落ちる"] == ""; yn = lambda v: OK if v else NG; was = lambda c: old.at[i, c]
        why = f"利確 {q['tp']:.3f} は週足の山谷({r['新しい壁の日付']} の週、{str(t)[:10]} に確定)。倍率 {r['倍率_新']}"
        new = [("K52", "主", was("K52"), was("K52"), "利確の壁は入る前に確定。損切りは変えていない"),
               ("K54", "主", was("K54"), was("K54"), "損切りは変えていない"),
               ("K56", "主", was("K56"), yn(good), why),
               ("K57", "主", was("K57"), OK, why + "。1時間足の小さい山谷より大きい壁"),
               ("K47_損切りの位置", "内訳", was("K47_損切りの位置"), yn(good and was("K53") == OK), "K53 と 2 倍以上"),
               ("K48", "主", "つないだ表の値", NG if not (good and was("K53") == OK) else "変わらない", "損切りの位置が × なら ×" if not good else "8 項目の入力が同じ"),
               ("利確の壁の種類", "記録", was("DC_利確の壁の種類"), "週足の山谷", ""), ("利確の壁が確定した時刻", "記録", was("DC_利確の壁が確定した時刻"), str(t)[:16], "")]
        for c in ("K23_上で引ける", "K23_止め3回以上", "K23_キリ番", "K23_抜け3回未満", "K23_何個", "止めの回数", "利確と値幅測定"):
            new.append(("利確の" + c if c.startswith("K23") or c == "止めの回数" else c, "記録", was("DC_" + c), str(o[c]), "利確の値段で数える"))
        rows += [dict(id=i, 落ちる=r["落ちる"], 項目=a, 種類=b, 前=c, 新=e, 理由=f) for a, b, c, e, f in new]
    X = pd.DataFrame(rows); put(X, "step_fe_cols.csv", "利確が変わる行だけの、利確を読む項目の新しい答え。")
    print(X[["id", "項目", "種類", "前", "新"]].to_string(index=False))


if __name__ == "__main__":
    WORK.mkdir(parents=True, exist_ok=True); mode = sys.argv[1]; sec = float(sys.argv[2]) if len(sys.argv) > 2 else 35
    dict(walls=lambda: walls(sec), beyond=beyond, tp=tp, check=lambda: check(sec), cols=cols)[mode]()
