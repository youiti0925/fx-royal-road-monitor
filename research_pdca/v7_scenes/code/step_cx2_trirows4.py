"""実験。観測専用 / READY通知不可 / 売買未使用。勝ち負けは計算しない。三角の確かめ後 89 行 -> tables/step_cx2_trirows4.csv.gz(trirows3 は書き換えない)。
K38・K39=step_ds_cols(絵を見て決めた物。FIX_HISTORY 265・267)、K33=step_dt_k33 の K33_main。K22・K25・K28 はその場で確かめた数を理由に書く。
python -B code/step_cx2_trirows4.py build / cut"""
import gzip
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


R3 = _load("tr4r3", "step_cx2_trirows3.py"); rd, np, pd, K, S, D = R3.rd, R3.np, R3.pd, R3.K, R3.S, R3.D
OK, NG, NA = R3.OK, R3.NG, "対象外"
OUTTAB = TAB / "step_cx2_trirows4.csv.gz"


def build():
    X = rd("step_cx2_trirows3.csv.gz"); C = R3.Ctx(); d, b = C.d, C.J.b5
    BI2 = _load("tr4bi2", "step_bi2_table.py"); read = D.CY.read
    ds = rd("step_ds_cols.csv.gz").set_index("id"); dt = rd("step_dt_k33.csv.gz").set_index("id")
    rows = []; st = dict(K22_式=0, K22_斜め=0, K22_near2=0, K22_線からの距離2ATR以内=0, K28_color=[], K28_further=[], tiny_only=0, tiny_other=0)
    for x in X.to_dict("records"):
        i = x["id"]; r = C.k24(x); sg, brk, n, line = r["sg"], r["brk"], r["n"], r["line"]
        T = np.datetime64(x["入る時刻_utc"][:16], "ns"); y = C.B.loc[x["元のid"]]; tf = y.tf
        a = np.r_[b["c"][0], b["c"][:-1]]; tr = np.maximum(b["h"] - b["l"], np.maximum(abs(b["h"] - a), abs(b["l"] - a)))
        atr14 = lambda k: float(tr[k - 13:k + 1].mean())                       # 5分足の普段の値幅 = 14本の平均(step_bv と同じ)
        # K28: 1分足から作った5分足で、今の抜けの足から 0.3ATR 以上外で閉じ、次の足も同じ向き
        over = lambda k: sg * (b["c"][k] - line(k))
        def k28(cont):
            return any(over(k) >= .3 * atr14(k) - 1e-9 and over(k + 1) > 0 and cont(k) > 1e-9 for k in range(brk, n - 1))
        for key, cont in (("color", lambda k: sg * (b["c"][k + 1] - b["o"][k + 1])), ("further", lambda k: sg * (b["c"][k + 1] - b["c"][k]))):
            if (OK if k28(cont) else NG) != x["K28"]: st[f"K28_{key}"].append(i)
        x["K28_m1"] = OK if k28(lambda k: sg * (b["c"][k + 1] - b["o"][k + 1])) else NG
        # K22: 線の行の式(斜めの線か三角と同じ組なら○、ほかは斜めの線が5分足ATR×2以内)
        ln = D.line(d, y, "upper" if sg > 0 else "lower"); slant = abs(ln[3]) > 1e-9
        L = read.slants(d, T, tf); read.add_pattern_lines(d, T, tf, L, read.pattern(d, T, tf)); Nk = read.necks(d, T, tf)
        near = BI2.k22(d, T, tf, L, Nk)["k22_slant_near_2"]
        A5 = float(d.X["atr"]["M5"][d.n_at("M5", T) - 1]); close = abs(float(b["c"][n - 1]) - line(n - 1)) <= 2 * A5 + 1e-9
        st["K22_式"] += 1; st["K22_斜め"] += slant; st["K22_near2"] += near == OK; st["K22_線からの距離2ATR以内"] += close
        # K24: 根拠の足(最初の反転の足)の、線の側のひげが普段の値幅の 0.1 倍未満
        if x["K24"] == OK:
            def wick(j):
                return (min(b["o"][j], b["c"][j]) - b["l"][j]) if sg > 0 else (b["h"][j] - max(b["o"][j], b["c"][j]))
            j0 = r["_signs"][0][0]; tiny = wick(j0) < .1 * atr14(j0) - 1e-9
            x["K24_tiny_wick"] = OK if tiny else NG
            if tiny:
                other = any(k in ("b", "c") or wick(j) >= .1 * atr14(j) - 1e-9 for j, k in r["_signs"])
                st["tiny_other" if other else "tiny_only"] += 1
        else:
            x["K24_tiny_wick"] = NA
        s = ds.loc[i]
        x["K38"], x["K39"] = s.K38_main, s.K39
        x["K38_why"] = f"step_ds_cols(手順DS。絵を見て決めた。FIX_HISTORY 265・267): 型の名前={s.K38_name or '無し'}、線に触れた点 上{s.K38_up_n or '-'}・下{s.K38_dn_n or '-'}"
        x["K39_why"] = f"step_ds_cols: 型の点のうち骨格にある数 {s.K39_zz_match or '-'}(K38 ○かつ4分の3以上で○)"
        t = dt.loc[i]
        x["K33_sel"], x["K33"] = x["K33"], t.K33_main
        x["K33_why"] = f"step_dt_k33 の K33_main(手順DT): 型={t.型 or '無し'}、状態={t.状態}。前の値は K33_sel"
        rows.append(x)
    n28 = len(st["K28_color"]); nf = len(st["K28_further"])
    for x in rows:
        x["K22_why"] = f"場面を選んだ条件なので全部○(89行で数え直し: 抜けた線が斜め {st['K22_斜め']}、平らな側も三角と同じ組で線の行の式は○)"
        x["K25_why"] = "場面を選んだ条件と同じ答え(step_cx2b.k25 で入る時刻に89行を計算して○89)"
        x["K28_why"] = f"場面を選んだ条件。1分足から作った5分足で数え直し: 次の足が同じ色=違う {n28} 行、次の足がさらに先で閉じる=違う {nf} 行(K28_m1 は色の方)"
    R = pd.DataFrame(rows); assert len(R) == 89
    head = ("# 実験。観測専用 / READY通知不可 / 売買未使用。三角の確かめ後 89 行(BQ はこの表を使う)。作り方 code/step_cx2_trirows4.py。勝ち負けは計算していない。"
            "K38・K39=step_ds_cols、K33=step_dt_k33。K47〜K50 と held_main は古い。調べていない列は空。\n")
    OUTTAB.write_bytes(gzip.compress((head + R.to_csv(index=False)).encode(), mtime=0))
    main = R[R.数える組 == "主"]
    for k in ("K38", "K39", "K33"):
        print(k, R[k].value_counts().to_dict(), "主", len(main), main[k].value_counts().to_dict())
    print("K33 前と違う", int((R.K33 != R.K33_sel).sum()), "K28 違い color", n28, st["K28_color"][:8], "further", nf, st["K28_further"][:8])
    print({k: v for k, v in st.items() if k.startswith("K22")}, "K25", R.K25.value_counts().to_dict())
    print("K24 ○", int((R.K24 == OK).sum()), "tiny", int((R.K24_tiny_wick == OK).sum()), "うちほかに大きい印がある", st["tiny_other"], "主で tiny", int((main.K24_tiny_wick == OK).sum()))


def cut():
    """入る時刻より後の分足を消した K24・K24_tiny_wick の確かめ 20 行。線は足の終わりの時刻だけを使うので、時刻を切った物で作る。"""
    X = rd("step_cx2_trirows4.csv.gz"); C = R3.Ctx(); bad = []; mm = K.V.minutes()

    class Dcut:
        def __init__(self, T): self.end = {k: v[v <= T] for k, v in C.d.end.items()}
        def n_at(self, tf, T): return int(np.searchsorted(self.end[tf], T, "right"))

    Y = X.iloc[np.sort(np.random.RandomState(515).choice(len(X), 20, replace=False))]
    for x in Y.to_dict("records"):
        T = np.datetime64(x["入る時刻_utc"][:16], "ns"); o = object.__new__(R3.Ctx); o.B = C.B; o.d = Dcut(T)
        J = object.__new__(S.Judge); J.B = K.bars(mm[mm.t < pd.Timestamp(T)].reset_index(drop=True)); J.R = {}
        b = J.b5 = J.B["M5"]; assert b["end"][-1] <= T
        J.df = pd.DataFrame(dict(o=b["o"], h=b["h"], l=b["l"], c=b["c"], t=b["end"])); J.atr = S.CD.atr(J.df); J.memo = {}; o.J = J
        r, full = o.k24(x), C.k24(x)
        if (r["K24_sign2"], r["sign2_t"], r["sign2_kind"], r["brk"]) != (x["K24"], full["sign2_t"], full["sign2_kind"], full["brk"]): bad.append(x["id"])
        print(x["id"], flush=True)
    print("後の足を消した", len(Y), "行で違い", len(bad), bad)


if __name__ == "__main__":
    dict(build=build, cut=cut)[sys.argv[1]]()
