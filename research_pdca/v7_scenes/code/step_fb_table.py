"""実験。観測専用 / READY通知不可 / 売買未使用。手順FB: a・k39・k34・k38・k23 の控えから tables/step_fb_cols.csv.gz を書き、変わった行を数える。勝ち負けは読まない。"""
import gzip
import pickle
import step_fb_common as C
import step_fb_b as B
np, pd = C.np, C.pd
OK, NG, NA, WAIT, CLEAR, CAND = C.OK, C.NG, C.NA, C.WAIT, C.CLEAR, C.CAND


def got(n):
    return pickle.loads((C.WORK / f"{n}.pkl").read_bytes())


def k33(old, pat, state):
    """-> 新しい K33。old = 今の答え(無ければ "")。state = 入る向きの型の線の状態("" = 型の線が無い)"""
    if old == OK or state in CLEAR: return OK
    if state in CAND and old != "": return WAIT
    return old


def build():
    M = C.main_rows(); ix = lambda n: C.tab(n).set_index("id")
    D = ix("step_dn3_k33"); A = ix("step_dn3_axes"); E = ix("step_ea_axes"); K34 = ix("step_ck_k34"); K = ix("step_dl2d_k38"); CF = ix("step_cx2_trirows5")
    Z = pd.concat([C.tab("step_cz_k23"), C.tab("step_cz_k23_add")]).drop_duplicates("id", keep="last").set_index("id")
    a, k39, k34, k38, k23 = (got(n) for n in ("a", "k39", "k34", "k38", "k23"))
    out = []; d, _d2 = C.DN.load()
    for r in M.to_dict("records"):
        i, shape = r["id"], r["形"]; s = 1 if r["向き"] == "買い" else -1; E_ = float(r["入る値段"])
        o = dict(id=i, 形=shape, 向き=r["向き"], 入る時刻_utc=r["入る時刻_utc"], 組_合わせ=r["組_合わせ"], 組_三角だけ=r["組_三角だけ"])
        # K33・軸B
        old = D.K33_all.get(i, ""); p = a.get(i) if shape == "e2" else None; st = p["state"] if p else ""; new = k33(old, p["pat"] if p else "", st)
        kinds = []
        if i in D.index:
            if D.at[i, "K33_main"] == OK: kinds.append("首の型・三角の抜け:" + (D.at[i, "型_main"] or "三角の線"))
            if D.at[i, "K33_tri3"] == OK: kinds.append("三つの山・底:" + D.at[i, "tri_name"])
        if st in CLEAR: kinds.append("線の型:" + p["pat"])
        why = "三角の行は今の答えのまま(この手順は線の場面だけ)" if shape != "e2" else (f"{p['pat']}の入る向きの線: {st}" + (f"(抜けた足 {p['brk_t']})" if p['brk_t'] else "")) if st else "三角・ウェッジ・旗の線の型が無い" + (f"(2本の名前={p['pat']})" if p["pat"] else "")
        if p and st and st not in CLEAR + CAND: why += "。入る向きには抜けていない(反対の線の状態=" + p.get("other_state", "") + "。反対は数えない)"
        if not old: why += "。首の型の今の答えが無い(add4 の表が無い)"
        o.update(K33=old, K33_m162=new, K33_m162_型=" / ".join(kinds), K33_理由=why, K33_抜けた足=p["brk_t"] if p else "", K33_決めた足=p["dec_t"] if p else "", K33_線の今の値段="" if not st else round(float(p["line_px"]), 3))
        o["K33_線が交わった後"] = ""
        if st and p["brk_t"]:                                  # 抜けた足の所で上の線が下の線より下(三角が終わった後)。列だけ
            j = d.n_at(p["tf"], np.datetime64(p["brk_t"], "ns")); up, dn = (p["ln"], p["other_ln"]) if s > 0 else (p["other_ln"], p["ln"])
            o["K33_線が交わった後"] = OK if C.read.v6h.at(up, j) <= C.read.v6h.at(dn, j) else NG
        o.update({k: "" for k in ("ax_pat", "ax_pat_m162", "K29", "K29_m162", "K30", "K30_m162", "axis_n", "axis_n_m162", "型の線までpips", "型の線までATR")})
        if i in A.index:
            q, e = A.loc[i], E.loc[i]; atr = float(e.atr_h1_pips)
            n0 = sum(x == OK for x in (e.ax_fib, q.ax_pat, e.ax_flip)); assert str(n0) == q.axis_n, (i, n0, q.axis_n)
            near = False
            if st in CLEAR:
                dist = 100 * abs(E_ - float(p["line_px"])); near = dist <= atr + 1e-9; o.update(型の線までpips=round(dist, 1), 型の線までATR=round(dist / atr, 2))
            ax = OK if q.ax_pat == OK or near else NG; n = sum(x == OK for x in (e.ax_fib, ax, e.ax_flip))
            o.update(ax_pat=q.ax_pat, ax_pat_m162=ax, K29=q.K29, K29_m162=OK if n == 3 else NG, K30=q.K30, K30_m162=OK if n >= 2 else NG, axis_n=q.axis_n, axis_n_m162=str(n))
            o["軸B_理由"] = "型の軸は今のまま○" if q.ax_pat == OK else f"抜けた型の線まで {o['型の線までpips']}pips = 1時間足ATR の {o['型の線までATR']}倍(1倍以内で○)" if st in CLEAR else "抜けた型の線が無いので今のまま"
        else: o["軸B_理由"] = "調べられない: step_ea_axes に行が無い(add4 の表が無い)"
        # K34
        if shape == "c_cf":
            x = k34[i]; old34 = CF.K34.get(i, ""); v = x["K34_fb"]; w = x["why"]
            if v == "" and old34 == NG: v, w = NG, "前の答えが ×(高さの差)なので、深さを足しても ×。型の2点は引き直せず深さは未記録"
            o.update(K34=old34, K34_fb=v, K34_理由=w, K34_深さATR=x["depth"])
        else:
            old34 = K34.K34.get(i, ""); o.update(K34=old34, K34_fb=old34, K34_理由="線の場面・前の形の三角は今のまま" if old34 else "今の表でも空(二つの型が無く間の深さを測れていない)" if i in K34.index else "今の答えが無い(add4 の表が無い)", K34_深さATR="")
        # K39
        old39 = K.K39.get(i, ""); x = k39.get(i)
        o.update(K39=old39, K39_fb=x["K39_fb"] if x else old39, K39_理由=x["why"] if x else "今の答えのまま" if old39 else "今の答えが無い(add4 の表が無い)", K39_型の足=x["tf"] if x else "", K39_合った点=x["match"] if x else "", K39_点=x["points"] if x else "")
        # K23
        if shape == "e2":
            v = Z.K23_entry.get(i, ""); o.update(K23=v, K23_fb=v, K23_理由="線の場面は今のまま" if v else "今の答えが無い(add4 の表が無い)", K23_役割の線="", K23_役割の線の条件数="", K23_役割の線までATR="")
        else:
            old23 = CF.K23.get(i, "") if shape == "c_cf" else Z.K23_entry.get(i, ""); z = k23[i]; flat = old23 if old23 in (OK, NG) else ""; near = bool(z["near"])
            v = OK if flat == OK or (near and z["d_n"] == "4") else NG if flat or near else NA
            w = (f"平らな辺の4条件={flat}" if flat else "抜けた辺は平らでない") + "。" + (f"役割が変わった線 {z['d_px']} まで 1時間足ATR の {z['dist_atr']}倍({'1倍より近い' if near else '遠い'})、4条件のうち {z['d_n']}" if z["d_n"] else "役割が変わった線が無い")
            o.update(K23=old23, K23_fb=v, K23_理由=w, K23_役割の線=z["d_px"], K23_役割の線の条件数=z["d_n"], K23_役割の線までATR=z["dist_atr"])
        # K38 の列
        name = K.K38_name.get(i, "").split("(")[0]; dr = "買い" if name in B.UP else "売り" if name in B.DOWN else ""
        word = "型の答えが無い(add4 の表が無い)" if i not in K.index else "型が無い" if not name else "なし" if name == "対称三角" else dr if dr else f"向きを決めていない型({name})"
        o.update(K38=K.K38.get(i, ""), K38_型の名前=name, K38_型の向き=word, K38_入る向きと型の向きが同じ=(OK if dr == r["向き"] else NG) if dr else "向き無し" if name == "対称三角" else "型が無い" if not name else "", **k38[i])
        out.append(o)
    return pd.DataFrame(out).fillna("")


def main():
    X = build()
    head = "# 実験。観測専用 / 売買未使用。手順FB(資料の文と合わせる直し)。土台 step_dw6_main。元の名前の列=今の答え、_m162・_fb=新しい答え。止める条件ではない。勝ち負けは無い。作り方 code/step_fb_*.py。\n"
    (C.TAB / "step_fb_cols.csv.gz").write_bytes(gzip.compress((head + X.to_csv(index=False)).encode(), mtime=0))
    m = X[X["組_合わせ"] == "主"]
    for label, z in (("全部", X), ("主", m)):
        print("==", label, len(z))
        for old, new in (("K33", "K33_m162"), ("ax_pat", "ax_pat_m162"), ("K29", "K29_m162"), ("K30", "K30_m162"), ("axis_n", "axis_n_m162"), ("K34", "K34_fb"), ("K39", "K39_fb"), ("K23", "K23_fb")):
            c = z[z[old] != z[new]]; print(new, "変わる", len(c), (c[old].replace("", "空") + "→" + c[new]).value_counts().to_dict(), "形", c.形.value_counts().to_dict())
    c = m[(m.形 == "c_cf")]; print("主の確かめ後の三角 K34 前", c.K34.value_counts().to_dict(), "後", c.K34_fb.value_counts().to_dict(), "○→×", c.id[(c.K34 == OK) & (c.K34_fb == NG)].tolist())
    print("主 K38 入る向きと型の向き", m.K38_入る向きと型の向きが同じ.value_counts().to_dict(), "流れ4H", m.流れ_4時間足.value_counts().to_dict())
    c = m[(m.K33 != m.K33_m162)]; print("主の K33 が変わる行のうち線が交わった後に抜けた", c.groupby("K33_m162")["K33_線が交わった後"].value_counts().to_dict())
    print("空の新しい答え", {c: X.id[X[c] == ""].tolist()[:6] for c in ("K33_m162", "K29_m162", "K34_fb", "K39_fb", "K23_fb") if (X[c] == "").any()})


if __name__ == "__main__":
    main()
