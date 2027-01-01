"""実験。観測専用 / READY通知不可 / 売買未使用。手順DN3: 型の3項目の比べる列(K34 の間の深さ、K33 に三つの山・底、K29・K30 の軸Bを作り直す)。勝ち負けは読まない。今の表は書き換えない。
深さ = 2つの山のうち低い方(底は浅い方=高い底)から、間の一番安い(高い)所まで。型の足の ATR(入る時刻の値)と pips。三つは山と山の間の2か所とも。
三つの山・底の見つけ方は step_cg_facts.triple(場面の足。K38_tri3b と同じ)。完成は step_dt_k33.judge(首を終値で ATR0.3 以上外+次の足も同じ向き)。
深さの境目 1.5 は AI の仮(step_bf の目の読み 8/10)。1.0・2.0 は比べる列。
python -B code/step_dn3_build.py build | test"""
import gzip
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
DT = _load("dn3dt", "step_dt_k33.py"); CG = _load("dn3cg", "step_cg_facts.py")
read = DT.read
OK, NG, WAIT = "○", "×", "まだ"
LIMS = (1.0, 1.5, 2.0)
rd = lambda f: pd.read_csv(TAB / f, comment="#", dtype=str, keep_default_na=False)


def gap_depth(d, tf, i, j, top):
    """型の足 i と j の山(top)か底の間の深さ。低い方の山(高い方の底)から。値段の差。"""
    _o, h, l, _c = d.arr[tf]
    if top: return float(min(h[i], h[j]) - l[i + 1:j].min())
    return float(h[i + 1:j].max() - max(l[i], l[j]))


def atr_at(d, tf, T):
    assert tf in ("M5", "M15"), tf          # 1時間足の ATR は添字がずれるので、この手順では使わない
    return float(d.X["atr"][tf][d.n_at(tf, T) - 1])


def idx(d, tf, t):
    return int(np.searchsorted(d.end[tf], np.datetime64(t, "ns"), "left"))


def double(d, T, tf, name):
    """入る時刻の二つの山・底を引き直す。-> dict か None"""
    top = name == "二つの山"; q = read.necks(d, T, tf)["tops" if top else "bottoms"]
    if not q["name"].startswith(name): return None
    a, b = idx(d, tf, q["a_t"]), idx(d, tf, q["b_t"]); A = atr_at(d, tf, T)
    depth = min(q["a_px"], q["b_px"]) - q["neck_px"] if top else q["neck_px"] - max(q["a_px"], q["b_px"])
    assert abs(depth - gap_depth(d, tf, a, b, top)) < 1e-6
    return dict(q, top=top, a=a, b=b, atr=A, depth_atr=depth / A, depth_pips=100 * depth)


def triple(d, T, tf, side):
    """side=+1 買い(三つの底) / -1 売り(三つの山)。-> 列の dict"""
    o = dict(tri_name="", tri_pts="", tri_neck="", tri_d1_atr="", tri_d2_atr="", tri_d1_pips="", tri_d2_pips="", tri_extreme="", tri_状態="三つの山・底が無い", tri_完成=NG,
             K33_tri3=NG, K33_tri3_10=NG, K33_tri3_端なし=NG)
    te = CG.triple(d, T, tf, -side)
    if not te: return o
    top = side < 0; A = atr_at(d, tf, T); a, b, e = te["pts"]
    d1, d2 = (gap_depth(d, tf, i, j, top) for i, j in ((a, b), (b, e)))
    o.update(tri_name=te["name"], tri_pts="|".join(te["pts_t"]), tri_neck=round(te["neck_px"], 3), tri_d1_atr=round(d1 / A, 2), tri_d2_atr=round(d2 / A, 2),
             tri_d1_pips=round(100 * d1, 1), tri_d2_pips=round(100 * d2, 1), tri_extreme=te["extreme"])
    if "(" in te["name"]:
        o.update(tri_状態="首を抜けた後に山(底)を超えた", tri_完成=NG); return o
    j = DT.judge(d, T, tf, dict(neck_px=te["neck_px"], b_t=te["pts_t"][2]), top, tf)
    o.update(tri_状態=j["state"], tri_完成=j["ans"])
    for col, lim, need in (("K33_tri3", 1.5, True), ("K33_tri3_10", 1.0, True), ("K33_tri3_端なし", 1.5, False)):
        deep = min(d1, d2) / A >= lim - 1e-9
        o[col] = j["ans"] if deep and (te["extreme"] == OK or not need) else NG
    return o


def both(main, tri):
    """どちらかが ○ なら ○。○ が無く、まだがあれば まだ。"""
    return OK if OK in (main, tri) else WAIT if WAIT in (main, tri) else NG


def context():
    return DT.K.context()


def build():
    d = context()
    D = rd("step_dl2_detail.csv.gz").set_index("id"); K = rd("step_dt_k33.csv.gz").set_index("id"); M = rd("step_dw5_main.csv.gz").set_index("id")
    IT = rd("step_ck_items.csv.gz").set_index("id"); CF = rd("step_cx2_trirows5.csv.gz").set_index("id")
    assert set(K.index) == set(D.index) == set(M.index) and len(D) == 2888
    group = M["組_合わせ"]
    k34_now = {i: (CF.at[i, "K34"] if M.at[i, "形"] == "c_cf" else IT.at[i, "K34"]) for i in D.index}
    r34, r33, miss, differ = [], [], [], []
    for i, r in D.iterrows():
        T = np.datetime64(r["入る時刻_utc"][:16], "ns"); side = 1 if r["向き"] == "買い" else -1; k = K.loc[i]
        if k.型 in ("二つの山", "二つの底"):
            q = double(d, T, k.型の足, k.型)
            if q is None or abs(q["neck_px"] - float(k.首)) > .0015: miss.append(i)
            else:
                o = dict(id=i, 形=M.at[i, "形"], 数える組=group[i], 型=k.型, 型の足=k.型の足, a_t=q["a_t"], b_t=q["b_t"], a_px=round(q["a_px"], 3), b_px=round(q["b_px"], 3),
                         首=round(q["neck_px"], 3), depth_atr=round(q["depth_atr"], 3), depth_pips=round(q["depth_pips"], 1), K34_main=k34_now[i])
                for lim in LIMS:
                    tag = f"{int(lim * 10)}"; deep = q["depth_atr"] >= lim - 1e-9
                    o["K34_mid" + tag] = OK if deep and k34_now[i] == OK else NG          # 今の主の ○ に深さを足す
                    o["K34_深さだけ" + tag] = OK if deep else NG                          # 高さの差0.5ATR以内(型の作り)+深さ。今の主の実体0.5は使わない
                r34.append(o)
        t = triple(d, T, r["足_場"], side)
        if (D.at[i, "K38_三つの型"] or "") != t["tri_name"]: differ.append((i, D.at[i, "K38_三つの型"], t["tri_name"]))
        main = k.K33_main
        same = ""
        if t["tri_name"] and k.型 in ("二つの山", "二つの底") and k.型の足 == r["足_場"]:
            q = read.necks(d, T, k.型の足)["tops" if k.型 == "二つの山" else "bottoms"]
            if q["name"].startswith(k.型): same = OK if {q["a_t"], q["b_t"]} <= set(t["tri_pts"].split("|")) else NG
        r33.append(dict(id=i, 形=M.at[i, "形"], 数える組=group[i], 向き=r["向き"], 入る時刻_utc=r["入る時刻_utc"], 足=r["足_場"], K33_main=main, 型_main=k.型, **t,
                        二つの型と同じ山=same, K33_all=both(main, t["K33_tri3"]), K33_all_10=both(main, t["K33_tri3_10"])))
    assert not differ, differ[:5]
    X, Y = pd.DataFrame(r34), pd.DataFrame(r33)
    save("step_dn3_k34.csv.gz", X, "K34 の間の深さ。K34_main=今のつなぎの答え。K34_midNN=今の○かつ深さ N.N ATR 以上。")
    save("step_dn3_k33.csv.gz", Y, "K33 に三つの山・底を足した比べる列。K33_main は変えない。")
    axes(d, Y, group)
    print("二つの山・底の行", len(X), "引き直せない", len(miss), miss[:5], "今の K34 が ○× なのに型が二つでない行", sum(v in (OK, NG) and i not in set(X.id) for i, v in k34_now.items()))


def save(name, X, note):
    head = f"# 実験。観測専用 / 売買未使用。手順DN3(code/step_dn3_build.py)。勝ち負けは読まない。{note}\n"
    (TAB / name).write_bytes(gzip.compress((head + X.to_csv(index=False)).encode(), mtime=0))


def axes(d, Y, group):
    """step_ea_axes の軸B(型)だけを K33_all に替える。距離の決まり(入る値段から首まで 1時間足ATR 1本以内)と軸A・Cは変えない。"""
    A = rd("step_ea_axes.csv.gz").set_index("id"); V = Y.set_index("id"); out = []
    for i, p in A.iterrows():
        v = V.loc[i]; px = float(p.入る値段); atr = float(p.atr_h1_pips)
        dist = 100 * abs(px - float(v.tri_neck)) if v.K33_tri3 == OK else None
        near = dist is not None and dist <= atr + 1e-9
        ax = OK if p.ax_pat == OK or near else NG
        n = sum((p.ax_fib == OK, ax == OK, p.ax_flip == OK))
        assert int(p.axis_n) == sum((p.ax_fib == OK, p.ax_pat == OK, p.ax_flip == OK)), i
        item = sum(x == OK for x in (p.K31, v.K33_all, p.K36))
        o = dict(id=i, 形=p.形, 数える組=group[i], K33_main_前=p.K33_main, K33_all=v.K33_all, ax_pat_前=p.ax_pat, ax_pat=ax,
                 tri_neck_dist_pips="" if dist is None else round(dist, 1), axis_n_前=p.axis_n, axis_n=str(n), K30_前=p.K30_axes, K30=OK if n >= 2 else NG,
                 K29_前=p.K29_axes, K29=OK if n == 3 else NG, item_n_前=p.item_n, item_n=str(item))
        out.append(o)
    B = pd.DataFrame(out)
    save("step_dn3_axes.csv.gz", B, "軸B を K33_all で作り直した表。_前 は step_ea_axes の値。")


def report():
    X, Y, B = rd("step_dn3_k34.csv.gz"), rd("step_dn3_k33.csv.gz"), rd("step_dn3_axes.csv.gz")
    for name, f in (("全部", lambda z: z), ("主", lambda z: z[z.数える組 == "主"])):
        x, y, b = f(X), f(Y), f(B)
        print(f"== {name} K34 二つの行 {len(x)} 今 ○{(x.K34_main == OK).sum()} ×{(x.K34_main == NG).sum()} 他{(~x.K34_main.isin([OK, NG])).sum()}")
        for t in ("10", "15", "20"):
            a, s = x["K34_mid" + t], x["K34_深さだけ" + t]
            print(f"  深さ{t}: 今の○→× {((x.K34_main == OK) & (a == NG)).sum()} / 深さだけの形: ○→× {((x.K34_main == OK) & (s == NG)).sum()} ×→○ {((x.K34_main == NG) & (s == OK)).sum()}")
        print("  K33 main", y.K33_main.value_counts().to_dict(), "tri3", y.K33_tri3.value_counts().to_dict(), "tri3_10", y.K33_tri3_10.value_counts().to_dict(), "端なし", y.K33_tri3_端なし.value_counts().to_dict())
        print("  K33 main→all", (y.K33_main + "→" + y.K33_all).value_counts().to_dict(), "同じ山 ○", int(((y.K33_tri3 == OK) & (y.二つの型と同じ山 == OK)).sum()))
        for c, p in (("ax_pat", "ax_pat_前"), ("axis_n", "axis_n_前"), ("K30", "K30_前"), ("K29", "K29_前"), ("item_n", "item_n_前")):
            print("  ", c, "変わる", int((b[c] != b[p]).sum()), b[b[c] != b[p]].apply(lambda r: f"{r[p]}→{r[c]}", axis=1).value_counts().to_dict() if (b[c] != b[p]).any() else "")
    # 違いの行を全部
    rows = []
    for _, r in X.iterrows():
        if r.K34_main != r.K34_mid15: rows.append(dict(id=r.id, 数える組=r.数える組, 列="K34→K34_mid15", 前=r.K34_main, 後=r.K34_mid15))
    for _, r in Y.iterrows():
        if r.K33_main != r.K33_all: rows.append(dict(id=r.id, 数える組=r.数える組, 列="K33_main→K33_all", 前=r.K33_main, 後=r.K33_all))
    for _, r in B.iterrows():
        for c in ("ax_pat", "axis_n", "K30", "K29"):
            if r[c] != r[c + "_前"]: rows.append(dict(id=r.id, 数える組=r.数える組, 列=c, 前=r[c + "_前"], 後=r[c]))
    C = pd.DataFrame(rows); save("step_dn3_changes.csv.gz", C, "今の主の列との違いの行を全部。")
    print("違いの行", len(C), C.列.value_counts().to_dict())
    z = B[(B.数える組 == "主") & ((B.axis_n != B.axis_n_前) | (B.K30 != B.K30_前))]
    print("主で軸が変わる行", list(z.id))
    for i in ("X5012", "X5013", "BL0341_cf", "BL0341"):
        y = Y[Y.id == i]
        if len(y): print(i, y.iloc[0][["数える組", "K33_main", "型_main", "tri_name", "tri_d1_atr", "tri_d2_atr", "tri_extreme", "tri_状態", "K33_tri3", "K33_tri3_10", "K33_all"]].to_dict())


def test():
    # 1) 手で作った 5分足 4 つ。ATR は 10pips 固定。深い: 山の高値101.006−谷の安値100.694=3.12ATR。浅い: 101.006−100.914=0.92ATR
    def hand(tops, trough):
        pts = [100.0]
        for k, t in enumerate(tops): pts += [t, trough]
        pts += [trough - .20]
        c = [100.0]
        for a, b in zip(pts, pts[1:]): c += list(np.linspace(a, b, 9)[1:])
        c = np.array(c); o = np.r_[c[0], c[:-1]]; h = np.maximum(o, c) + .001; l = np.minimum(o, c) - .001
        for k in range(len(tops)):                       # 山と谷の足は1本だけ少し出す(同じ値が2本続くと山谷が2つになる)
            h[8 + 16 * k] += .005
            l[16 + 16 * k] -= .005
        end = np.datetime64("2022-03-01T00:00", "ns") + np.arange(1, len(c) + 1) * np.timedelta64(5, "m")
        v = read.D({"M5": (o, h, l, c)}, {"M5": end}, {"M5": np.full(len(c), .10)}); v.off = {}
        return v, end[-1]
    got = {}
    for name, tops, trough in (("二つ深い", (101.0, 101.0), 100.70), ("二つ浅い", (101.0, 101.0), 100.92), ("三つ深い", (101.0, 101.0, 101.0), 100.70), ("三つ浅い", (101.0, 101.0, 101.0), 100.92)):
        d, T = hand(tops, trough)
        if name.startswith("二つ"):
            q = double(d, T, "M5", "二つの山"); got[name] = (q["name"], round(q["depth_atr"], 2), OK if q["depth_atr"] >= 1.5 else NG)
        else:
            t = triple(d, T, "M5", -1); got[name] = (t["tri_name"], t["tri_d1_atr"], t["K33_tri3"])
        print("手の足", name, got[name])
    assert [got[k][2] for k in ("二つ深い", "二つ浅い", "三つ深い", "三つ浅い")] == [OK, NG, OK, NG]
    assert got["三つ深い"][0].startswith("三つの山") and abs(got["二つ深い"][1] - 3.12) < .01 and abs(got["二つ浅い"][1] - .92) < .01
    # 2) 後の足を消した 30 行
    import hashlib
    key = lambda i: hashlib.sha256(i.encode()).hexdigest()
    X, Y = rd("step_dn3_k34.csv.gz"), rd("step_dn3_k33.csv.gz")
    pick = sorted(Y[Y.K33_tri3 == OK].id, key=key)[:10] + sorted(Y[(Y.tri_name != "") & (Y.K33_tri3 != OK)].id, key=key)[:10] + sorted(X.id, key=key)[:10]
    pick = list(dict.fromkeys(pick)); pick += [i for i in sorted(X.id, key=key) if i not in pick][:30 - len(pick)]
    assert len(pick) == 30
    m1, c = DT.K.AU.S.load(DT.K.AU.CACHE); d = read.prep(c); bad = []
    for i in pick:
        y = Y[Y.id == i].iloc[0]; T = np.datetime64(y.入る時刻_utc[:16], "ns"); TT = pd.Timestamp(T)
        d2 = read.prep(read.v5.C(m1[m1.t < TT].reset_index(drop=True), TT))
        side = 1 if y.向き == "買い" else -1
        a, b = triple(d, T, y.足, side), triple(d2, T, y.足, side)
        if a != b: bad.append((i, "三つ", a, b))
        x = X[X.id == i]
        if len(x):
            a, b = (double(z, T, x.型の足.iloc[0], x.型.iloc[0]) for z in (d, d2))
            if b is None or any(a[k] != b[k] for k in ("a_t", "b_t", "neck_px", "a_px", "b_px")) or abs(a["depth_atr"] - b["depth_atr"]) > 1e-9: bad.append((i, "二つ", a, b))
    print("後を消した行", len(pick), len(set(pick)), "違い", len(bad), bad[:3])
    assert not bad


if __name__ == "__main__":
    {"build": lambda: (build(), report()), "report": report, "test": test}[sys.argv[1]]()
