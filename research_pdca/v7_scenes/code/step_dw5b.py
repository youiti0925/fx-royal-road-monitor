"""実験。観測専用 / READY通知不可 / 売買未使用。手順DW5b: 確かめ後の三角89行の K52・K54・K57 を決め打ちの○でなく線の行と同じ式で付ける。
勝ち負けは読まない。入る時刻より後の足は使わない。 python -B code/step_dw5b.py -> tables/step_dw5b_tri.csv.gz, tables/step_dw5b_hard.csv"""
import gzip
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


C = _load("dw5bdc", "step_dc_cols.py"); D = _load("dw5bdb", "step_db_tri.py")
np, pd, rd = C.np, C.pd, C.rd
OK, NG = "○", "×"
BASE = sys.argv[1] if len(sys.argv) > 1 else "step_dw5_main.csv.gz"                # python step_dw5b.py [土台の表 出す道 比べる cols の表]
OUT = sys.argv[2] if len(sys.argv) > 2 else "step_dw5b_tri.csv.gz"; COLS = sys.argv[3] if len(sys.argv) > 3 else "step_dw5_cols.csv.gz"
assert BASE == "step_dw5_main.csv.gz" or OUT != "step_dw5b_tri.csv.gz"
M = rd(BASE).set_index("id"); T = rd("step_cx2_trirows.csv.gz"); conf = rd("step_cx2_tri_confirmed.csv.gz").set_index("id")
B = rd("step_bl_tri.csv.gz").set_index("id", drop=False)
W5 = _load("dw5bw", "step_dw5.py")
_m1, _c, d = D.A.load(); rows = []; m1t = _m1.t.values.astype("datetime64[ns]"); px = {1: _m1.BidLow.values, -1: _m1.BidHigh.values}
for x in T.to_dict("records"):
    i, b = x["id"], x["元のid"]; m = M.loc[i]; y = B.loc[b]; c_ = conf.loc[b]
    sg = 1 if m.向き == "買い" else -1; E, stop, tp = (float(m[k]) for k in ("入る値段", "損切り", "利確")); Te = D.NS(m.入る時刻_utc)
    # 損切りの山谷の時刻(step_cx2_trirows.make_y と同じ作り直し。損切りの値段が表と合うことを確かめる)
    ln = D.line(d, y, "upper" if sg > 0 else "lower"); j = d.n_at("M5", D.NS(c_["次の足_終わり"])) - 1
    lp = float(D.at(ln, d.n_at(y["tf"], D.CY.read.prev5(d, j)))); q = D.L.trade(d, Te, sg, E, lp, ln, y["tf"])
    moved = abs(float(q["stop_px"]) - stop) > 1e-6
    if moved:                                                              # D69: 目印を越えていた行は損切りを外へ移した(step_dw6_main)
        assert m["直した理由"].startswith("目印") and sg * (float(q["stop_px"]) - stop) > 0, i
    n = C.one(d, dict(id=i, form="c", sg=sg, T=m.入る時刻_utc, E=E, stop=stop, tp=tp, kind=m.利確の種類, K17=x["K17"], K17_text=x["K17_text"], tf=y["tf"],
                      swing_t=q["stop_swing_t"], line_px=lp, height=float(y["height_pips"]), pattern=y["name"]))
    risk, gain = round(100 * sg * (E - stop), 1), round(100 * sg * (tp - E), 1)
    k52 = OK if stop is not None and tp is not None else "置けない"          # step_ck_build.price_stage と同じ式
    k54 = OK if stop is not None else "置けない"                              # step_bn_items2.money と同じ式
    swing = str(q["stop_swing_t"])[:16]
    if moved:                                                              # 山谷の時刻は、目印の付いた 1 分足が閉じた時(step_dw5.dc と同じ)
        swing = W5.mark_time(m1t, px, np.datetime64(m.入る時刻_utc, "ns"), sg, stop); assert swing, i
        tp_t = n["利確の壁が確定した時刻"]
        n.update(損切りの山谷が確定した時刻=swing, K52_fix=OK if tp_t and np.datetime64(tp_t, "ns") <= np.datetime64(m.入る時刻_utc, "ns") else NG)
    rows.append(dict(id=i, 入る時刻_utc=m.入る時刻_utc, 向き=m.向き, 入る値段=E, 損切り=stop, 利確=tp, 利確の種類=m.利確の種類,
                     K52_前=x["K52"], K52=k52, K52_理由=f"損切り {stop}(損の側 {risk}pips) 利確 {tp}(得の側 {gain}pips)。線の行の主の式は両方が置けるかだけを見る",  # K52
                     K54_前=x["K54"], K54=k54, K54_理由=f"損切り {stop} は山谷({swing} の足)の外。線の行の式は山谷の損切りが置けるかで見る",
                     K57_前=x["K57"], K57=n["K57_fix"], K57_理由=f"利確 {tp} の壁は「{m.利確の種類}」。" + ("1時間足の小さい山谷だけなので×" if n["K57_fix"] == NG else "1時間足の小さい山谷より大きい壁があるので○"),
                     参考_K52_時刻=n["K52_fix"], 参考_損切りの山谷が確定した時刻=n["損切りの山谷が確定した時刻"], 参考_利確の壁が確定した時刻=n["利確の壁が確定した時刻"]))
X = pd.DataFrame(rows); assert len(X) == 89 and X.id.is_unique
(TAB / OUT).write_bytes(gzip.compress(("# 実験。観測専用。手順DW5b。確かめ後の三角の K52・K54・K57(主)。作り方 code/step_dw5b.py。勝ち負けは読まない。\n" + X.to_csv(index=False)).encode(), mtime=0))
F = "step_cx2_trirows.py"; G = "step_bn_items2.py"
H = [("K52", f"{F}:203(183 も)", "○", "決め打ち(調べずに○)", "DW5b で計算"), ("K54", f"{F}:203", "○", "決め打ち", "DW5b で計算"), ("K57", f"{F}:203", "○", "決め打ち", "DW5b で計算"),
     ("K22", f"{F}:183", "○", "166 で付けた値を ○ で上書き(三角の線で入るから)。線の行の式(step_ck_build.py:168)でも斜めの線なら○", "直していない"),
     ("K23", f"{G}:160", "対象外", "斜めの線は4条件を調べず対象外(平らな線だけ:158)。線の行は K23_entry で○×", "直していない"),
     ("K43", f"{G}:161", "対象外", "抜けで入る形なので一律に対象外。確かめ後の形でも調べ直していない。線の行は○×", "直していない"),
     ("K39", f"{G}:164", "付けられない", "線の行も同じ(所有者未決の線引き)", "直していない"), ("K59", f"{G}:163", "まだ", "線の行も同じ(数えた後に書く)", "直していない")]
if BASE == "step_dw5_main.csv.gz" and OUT == "step_dw5b_tri.csv.gz": pd.DataFrame(H, columns=["項目", "ファイル:行", "入る答え", "決め打ちの理由", "今回"]).to_csv(TAB / "step_dw5b_hard.csv", index=False)
for k in ("K52", "K54", "K57", "参考_K52_時刻"): print(k, X[k].value_counts().to_dict())
Z = rd(COLS).set_index("id"); print("K57 が DW5 の式と違う", int((X.set_index("id").K57 != Z.loc[X.id, "K57_線の行の式"]).sum()))
