"""実験。観測専用 / READY通知不可 / 売買未使用。手順EE(1)(2): 数える側に渡す印と区切りの列。入る時までに分かる物だけ。勝ち負けは読まない。
印: ○=付いた / 空=付いていない。「利確が窓で飛んだ」は結果なので空(設計者が入れる)。区切りの列の「対象外」=三角には無い物。
利確を読む列(キリ番・100pips超・差で2倍割れ)は step_dw5_main の今の利確で計算し直す。
python -B step_ee_marks.py [test 開始]"""
import importlib.util
import sys
import time
from pathlib import Path
from types import SimpleNamespace
sys.dont_write_bytecode = True
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parents[1]
CODE = HERE / "code"; TAB = HERE / "tables"
OUT = TAB / "step_ee_marks.csv.gz"
MARKS = ["利確が窓で飛んだ", "入った瞬間に損切りの外", "確かめに使った12行", "先に結果の時期が写った", "差が3pips以上", "足の穴"]
DIR = {**{n: "買い" for n in "二つの底 逆三尊 三つの底 下降ウェッジ 上昇三角 上昇フラッグ".split()},
       **{n: "売り" for n in "二つの山 三尊 三つの山 上昇ウェッジ 下降三角 下降フラッグ".split()}}       # step_cg_build と同じ
EIGHT_NOTE = "参考_K48(step_dw5_cols)"
rd = lambda f: pd.read_csv(TAB / f, comment="#", dtype=str, keep_default_na=False)
yn = lambda v: "○" if v else "×"


def _load(name, f):
    sp = importlib.util.spec_from_file_location(name, CODE / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


def world():
    P = _load("eeb", "step_bp_cards.py"); m1, _c, d = P.A.load(); assert str(m1.t.max()) < "2024-02-01"
    return P, m1, d


def view(P, m1, d):
    """1分足と足の入れ物から、入る足の始値と足の穴を読む物。作り方は step_bp_cards.Data と同じ。"""
    m = P.B.arrays(m1); t = m["t"]; holes = []
    for k in np.flatnonzero(np.diff(t) >= np.timedelta64(24, "h")):
        h = P.open_hours(t[k], t[k + 1])
        if h >= 24: holes.append((t[k], t[k + 1], h / 24))
    return SimpleNamespace(m=m, d=d, holes=holes, bo=m1.BidOpen.values.astype(float), ao=m1.AskOpen.values.astype(float))


def at_entry(P, D, r):
    """入る足の始値だけで決まる物と、足の穴。-> (損切りの外, 差pips, 足の穴の日数)"""
    T = np.datetime64(r["入る時刻_utc"][:16], "ns"); k = int(np.searchsorted(D.m["t"], T, "left")); assert D.m["t"][k] == T, r["id"]
    buy = r["向き"] == "買い"; stop = float(r["損切り"])
    out = D.bo[k] <= stop + 1e-9 if buy else D.ao[k] >= stop - 1e-9
    return bool(out), round(float(D.ao[k] - D.bo[k]) * 100, 1), float(P.hole_days(D, T))


def main():
    P, m1, d = world(); D = view(P, m1, d)
    M = rd("step_dw5_main.csv.gz")
    ax = rd("step_ea_axes.csv.gz").set_index("id"); ds = rd("step_ds_cols.csv.gz").set_index("id"); dw = rd("step_dw5_cols.csv.gz").set_index("id")
    e2 = rd("step_bj_e2.csv.gz").set_index("id"); pre = rd("step_bj_pre.csv.gz").set_index("id"); size = rd("step_bj3_e2_size.csv").set_index("id")
    ca = rd("step_ca_entry.csv.gz").set_index("id"); tri = rd("step_cx2_trirows.csv.gz").set_index("id"); cy = rd("step_cy_trades.csv.gz").set_index("id")
    used = set(rd("step_bj_used_for_check.csv").id); cf_order = rd("step_cf_order.csv"); leak = set(cf_order[cf_order.leak == "○"].id); assert len(leak) == 164
    rows = []; chk = dict(足の穴が前の表と違う=0, 差がe2の表と違う=0, 差で2倍割れが前の式の列と違う_利確が同じ三角=0, 入る値段が始値と違う=0)
    for r in M.to_dict("records"):
        i, f = r["id"], r["形"]; line = f == "e2"; s = 1 if r["向き"] == "買い" else -1; base = i.replace("_cf", "")
        out, sp, hole = at_entry(P, D, r)
        E, stop, tp = float(r["入る値段"]), float(r["損切り"]), float(r["利確"]); risk = s * (E - stop) * 100; gain = s * (tp - E) * 100
        k = int(np.searchsorted(D.m["t"], np.datetime64(r["入る時刻_utc"][:16], "ns"), "left"))
        chk["入る値段が始値と違う"] += abs((D.ao[k] if s > 0 else D.bo[k]) - E) > 5e-4
        o = dict(id=i, 形=f, 向き=r["向き"], 組_合わせ=r["組_合わせ"], 組_三角だけ=r["組_三角だけ"], 根拠の数=ax.at[i, "axis_n"])
        o.update({"利確が窓で飛んだ": "", "入った瞬間に損切りの外": "○" if out else "", "確かめに使った12行": "○" if base in used else "",
                  "先に結果の時期が写った": "○" if base in leak else "", "差が3pips以上": "○" if sp >= 3 - 1e-9 else "", "足の穴": "○" if hole else ""})
        a = float((e2.at[i, "e2_line_atr"] if line else tri.at[i, "線からの離れ_ATR"] if f == "c_cf" else ca.at[i, "line_dist_atr"]) or "nan")
        o["差_pips"] = sp; o["線からの離れ_ATR"] = "" if np.isnan(a) else a
        o["線からの離れ区分"] = "分からない" if np.isnan(a) else "1本まで" if a <= 1 else "1〜2本" if a <= 2 else "2本より上"
        o["損切りが手数料の3倍に足りない"] = yn(risk < 3 * sp - 1e-9)
        o["損切りが直前の底の内側"] = yn(s * (stop - float(e2.at[i, "e2_bottom_px"])) > 1e-9) if line else "対象外"
        o["越えた足から5分より長い"] = yn((pd.Timestamp(e2.at[i, "e2_t"]) - pd.Timestamp(e2.at[i, "e2_break_t"])).total_seconds() > 300) if line else "対象外"
        t7 = pre.at[i, "target_t7"] if line else ""
        o["キリ番なら2倍に足りない"] = yn(s * (float(t7) - E) * 100 < 2 * risk - 1e-9) if t7 != "" else "対象外"
        o["利確100pips超"] = yn(round(gain, 1) > 100)
        o["スプレッドで2倍を割る"] = yn(gain - sp < 2 * (risk + sp) - 1e-9)
        v = size.at[i, "e2_dip_per_m1range"] if line else ""
        o["押しの大きさ"] = ("2本未満" if float(v) < 2 else "2本以上") if v != "" else "対象外"
        nm = ds.at[i, "K38_name"]; o["K38_name"] = nm; o["K38_dir"] = yn(DIR[nm] == r["向き"]) if nm in DIR else "対象外"
        o["K48_all8"] = dw.at[i, "参考_K48"]
        rows.append(o)
        old = tri if i in tri.index else cy
        if i in old.index:
            chk["足の穴が前の表と違う"] += (old.at[i, "足の穴"] == "○") != bool(hole)
        if line: chk["差がe2の表と違う"] += abs(float(e2.at[i, "e2_spread_pips"]) - sp) > 0.051
        if i in tri.index and tri.at[i, "spread_rr"] and abs(float(tri.at[i, "利確"]) - tp) < 5e-4:
            chk["差で2倍割れが前の式の列と違う_利確が同じ三角"] += (float(tri.at[i, "spread_rr"]) < 2 - 1e-9) != (o["スプレッドで2倍を割る"] == "○")
    X = pd.DataFrame(rows); assert len(X) == len(M) and not X.isna().any().any() and (X.根拠の数 != "").all()
    X.to_csv(OUT, index=False, compression="gzip")
    print(len(X), {k: int(v) for k, v in chk.items()})
    g = X.組_合わせ
    order = [v for v in g.value_counts().index]
    print("組", g.value_counts().to_dict())
    for c in MARKS[1:]:
        print(c, X[X[c] == "○"].組_合わせ.value_counts().reindex(order, fill_value=0).to_dict())
    for c in "線からの離れ区分 損切りが手数料の3倍に足りない 損切りが直前の底の内側 越えた足から5分より長い キリ番なら2倍に足りない 利確100pips超 スプレッドで2倍を割る 押しの大きさ K38_dir K48_all8".split():
        print(c, X[g.str.startswith("主")][c].value_counts().to_dict())


def test(start):
    """後の足を消して 30 行: 入る足の始値より後を消して、足の入れ物も作り直す。"""
    P, m1, d = world(); M = rd("step_dw5_main.csv.gz"); X = rd(OUT.name).set_index("id")
    rs = np.random.RandomState(20270151); pick = rs.choice(M.index.values, 30, replace=False); bad = []; n = 0; t0 = time.time()
    for j in pick[start:]:
        if time.time() - t0 > 40: break
        r = M.loc[j].to_dict(); i = r["id"]; T = pd.Timestamp(r["入る時刻_utc"])
        mc = m1[m1.t <= T].copy(); last = mc.index[-1]          # 入る足は始値だけ残す
        for s in ("Bid", "Ask"):
            for c in ("High", "Low", "Close"): mc.loc[last, s + c] = mc.at[last, s + "Open"]
        d2 = P.A.read.prep(P.A.read.v5.C(m1[m1.t < T].reset_index(drop=True), T))
        out, sp, hole = at_entry(P, view(P, mc.reset_index(drop=True), d2), r)
        got = ("○" if out else "", "○" if sp >= 3 - 1e-9 else "", "○" if hole else "")
        if got != tuple(X.loc[i, ["入った瞬間に損切りの外", "差が3pips以上", "足の穴"]]) or abs(float(X.at[i, "差_pips"]) - sp) > 1e-9: bad.append(i)
        n += 1
    print("後の足を消す試験", n, "行(", start, "から)違う", bad)


if __name__ == "__main__":
    test(int(sys.argv[2])) if len(sys.argv) > 1 else main()
