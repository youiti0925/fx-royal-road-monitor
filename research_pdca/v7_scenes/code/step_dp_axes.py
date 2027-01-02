"""実験。観測専用 / READY通知不可 / 売買未使用。手順DP: 3つの根拠の軸(戻りの帯・型・役割の線)を、まとめの表の K31・K33・K36 の ○ と同じ物にする。
軸が ○ = その項目が ○ で、その根拠が入る値段から 1 時間足 ATR 1 本分以内(帯は中なら 0、外なら近い端まで)。K30_axes = 2個以上、K29_axes = 3個とも。
○× はまとめの表 tables/step_ck_items.csv.gz から読むだけ。ここで作るのは距離だけ。入る・入らないは変えない。勝ち負け・後の足は読まない。
帯の値段の出どころ: 戻り=step_bi2_table.k31 の C の波の 50〜61.8% / 役割の線=step_cx2_k36 の band_lo・hi /
型=K33 の文の首(成立した型) 、三角で首の型が無い行は step_bl_tri の c_line_px(抜けた足の時点の線の値段)。
python -B code/step_dp_axes.py   (まとめの表を作り直した後も同じ命令)"""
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
OK, NG = "○", "×"
AX = (("fib", "K31"), ("pat", "K33"), ("flip", "K36"))


def main():
    K = _load("dpk36", "step_cx2_k36.py"); BI2 = _load("dpbi2", "step_bi2_table.py"); BD = _load("dpbd", "step_bd_table.py")
    d = K.context(); read = BI2.read
    I = rd("step_ck_items.csv.gz"); assert I.id.is_unique
    W = rd("step_ck_reasons.csv.gz"); why33 = W[W["item"] == "K33"].set_index("id").numbers.to_dict()
    bn = rd("step_bn_items.csv.gz").set_index("id").K33_why.to_dict()
    band = rd("step_cx2_k36.csv.gz").set_index("id"); bl = rd("step_bl_tri.csv.gz").set_index("id")
    prev = rd("step_dc2_cols.csv.gz").set_index("id").K30_fix.to_dict()
    if (TAB / "step_dc3_cols.csv.gz").exists():               # dc2 に無い 55 行は dc3
        prev = {**prev, **{i: v for i, v in rd("step_dc3_cols.csv.gz").set_index("id").K30_fix.to_dict().items() if v}}
    cy = rd("step_cy_trades.csv.gz").set_index("id").K30.to_dict()
    mats = rd("step_ck_k2930_materials.csv.gz").set_index("id")

    def neck(why):
        head = why.split(" / ")[0]; m = re.match(r"^(二つの山|二つの底|三尊|逆三尊)\(成立\) 首([\d.]+)", head)
        return None if m is None else float(m[2])

    rows, unknown, mism = [], [], 0
    for r in I.to_dict("records"):
        i = r["id"]; T = np.datetime64(r["入る時刻_utc"][:16], "ns"); sg = 1 if r.get("向き", cyside[i]) == "買い" else -1; px = float(r["入る値段"])
        atr = float(BD.atr(d, "H1", T))
        o = dict(id=i, 形=r["形"], 数える組=r["数える組"], 入る時刻_utc=r["入る時刻_utc"], 入る値段=r["入る値段"], atr_h1_pips=round(atr, 1))
        n = 0
        for a, item in AX:
            o[item] = r[item]; lo = hi = None; src = ""
            if r[item] == OK:
                if a == "fib":
                    w = read.wave_big(d, "H4", T)
                    if w["dir"] != 0 and w["ok"]:
                        q = BI2.k31(d, T, sg, f"{w['depth']:.3f}")
                        if q["k31C_start_px"] != "":
                            s, e = float(q["k31C_start_px"]), float(q["k31C_end_px"]); lo, hi = sorted((e + .5 * (s - e), e + .618 * (s - e))); src = "戻りの50〜61.8%"
                            if i in mats.index and mats.at[i, "m_band_lo"] != "" and abs(float(mats.at[i, "m_band_lo"]) - lo) > .002: mism += 1
                elif a == "flip":
                    if band.at[i, "band_lo"] != "": lo, hi = float(band.at[i, "band_lo"]), float(band.at[i, "band_hi"]); src = band.at[i, "band_tf"] + "の帯"
                else:
                    v = neck(why33.get(i, "")) if r["形"] != "c" else neck(bn.get(i, ""))
                    if v is not None: lo = hi = v; src = "首"
                    elif r["形"] == "c" and i in bl.index: lo = hi = float(bl.at[i, "c_line_px"]); src = "三角の抜けた線"
            dist = None if lo is None else 100 * max(lo - px, px - hi, 0.0)
            if r[item] == OK and dist is None: unknown.append((i, item))
            near = dist is not None and dist <= atr + 1e-9
            o["ax_" + a] = OK if near else NG; n += near
            o[a + "_dist_pips"] = "" if dist is None else round(dist, 1); o[a + "_dist_atr"] = "" if dist is None else round(dist / atr, 2); o[a + "_src"] = src
        o.update(axis_n=n, K30_axes=OK if n >= 2 else NG, K29_axes=OK if n == 3 else NG,
                 前のK30_fix=prev.get(i) or cy.get(i, ""), 前のK29=r.get("K29_ck") or r["K29"])
        rows.append(o)
    X = pd.DataFrame(rows)
    head = "# 実験。観測専用 / 売買未使用。手順DP。軸=まとめの表の K31・K33・K36 の ○ で、入る値段から1時間足ATR1本以内の物。作り方 code/step_dp_axes.py。勝ち負けは計算していない。\n"
    (TAB / "step_dp_axes.csv.gz").write_bytes(gzip.compress((head + X.to_csv(index=False)).encode(), mtime=0))
    print("行", len(X), "帯の値段が出せない ○", len(unknown), unknown[:6], "戻りの帯が材料の表と違う", mism)
    for name, Z in (("主", X[X["数える組"] == "主"]), ("全部(数えない除く)", X[X["数える組"] != "落ちた(数えない)"])):
        print(name, len(Z), "axis_n", Z.axis_n.value_counts().sort_index().to_dict(), "K30_axes○", int((Z.K30_axes == OK).sum()), "K29_axes○", int((Z.K29_axes == OK).sum()))
        for new, old in (("K30_axes", "前のK30_fix"), ("K29_axes", "前のK29")):
            ch = Z[new] != Z[old]; print("  ", new, "前と違う", int(ch.sum()), (Z[old][ch] + "→" + Z[new][ch]).value_counts().to_dict())
        for a, item in AX:
            okk = Z[item] == OK; print("  ", item, "○", int(okk.sum()), "うち遠くて落ちた", int((okk & (Z["ax_" + a] == NG)).sum()))
    m = X[X["数える組"] == "主"]
    for label, q in (("K30 ×→○", (m.前のK30_fix == NG) & (m.K30_axes == OK)), ("K30 ○→×", (m.前のK30_fix == OK) & (m.K30_axes == NG))):
        for r in m[q].head(3).to_dict("records"):
            print(label, r["id"], r["入る時刻_utc"], r["入る値段"], " ".join(f"{a}={r['ax_' + a]}({r[item]},{r[a + '_dist_pips']}pips)" for a, item in AX), "atr", r["atr_h1_pips"])


cyside = rd("step_cy_trades.csv.gz").set_index("id")["向き"].to_dict()
if __name__ == "__main__":
    main()
