"""実験。観測専用 / READY通知不可 / 売買未使用。手順EE2: step_ee_marks と同じ列・同じ決まりの印の表を、今の主の表 step_dw7_main から全行作り直す。勝ち負けは読まない(足は入る足の始値と、その前の足だけ)。
入る値段・時刻・損切り・利確・組は step_dw7_main。根拠の数(=axis_n)・K38_name・K38_dir・K48_all8(=K48)は 45 項目の表 step_ck_items3。
線の材料は step_bj_e2・step_bj_pre・step_bj3_e2_size、三角は step_ca_entry・step_cx2_trirows(入る時刻と値段が dw7 と同じかを行ごとに確かめる)。「利確が窓で飛んだ」は結果なので空。
python3 -B step_ee2_marks.py           作る
python3 -B step_ee2_marks.py test 開始  入る足の始値より後の足を消した 30 行の確かめ
python3 -B step_ee2_marks.py diff      前の表 step_ee_marks との違い(列ごと・主/重ね・理由の種類)"""
import importlib.util
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parents[1]; CODE = HERE / "code"; TAB = HERE / "tables"
OUT = TAB / "step_ee_marks2.csv.gz"
_sp = importlib.util.spec_from_file_location("ee2_old", CODE / "step_ee_marks.py"); EE = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(EE)
rd, yn, DIR, MARKS = EE.rd, EE.yn, EE.DIR, EE.MARKS
HEAD = "# 実験。観測専用 / 売買未使用。手順EE2: 今の主の表 step_dw7_main で作り直した印の表(列は step_ee_marks と同じ)。勝ち負けは無い。利確が窓で飛んだ は空。作り方 code/step_ee2_marks.py。\n"


def main():
    P, m1, d = EE.world(); D = EE.view(P, m1, d)
    M = rd("step_dw7_main.csv.gz")
    ix = lambda f: rd(f).set_index("id")
    ck, e2, pre, size, ca, tri = (ix(f) for f in ("step_ck_items3.csv.gz", "step_bj_e2.csv.gz", "step_bj_pre.csv.gz", "step_bj3_e2_size.csv", "step_ca_entry.csv.gz", "step_cx2_trirows.csv.gz"))
    used = set(rd("step_bj_used_for_check.csv").id); cf = rd("step_cf_order.csv"); leak = set(cf[cf.leak == "○"].id); assert len(leak) == 164
    rows = []; chk = dict(足の穴が45項目の表と違う=0, 差が45項目の表と違う=0, 差がe2の表と違う=0, 入る値段が始値と違う=0)
    for r in M.to_dict("records"):
        i, f = r["id"], r["形"]; line = f == "e2"; s = {"買い": 1, "売り": -1}[r["向き"]]; base = i.replace("_cf", ""); q = ck.loc[i]
        E, stop, tp = float(r["入る値段"]), float(r["損切り"]), float(r["利確"]); risk = s * (E - stop) * 100; gain = s * (tp - E) * 100
        assert risk > 0 and gain > 0, i
        # 材料の表の入る時刻・値段が、今の主の表と同じ行だけ使う
        if line: t_, p_ = e2.at[i, "e2_t"], e2.at[i, "e2_px"]
        else: src = tri if f == "c_cf" else ca; t_, p_ = src.at[i, "入る時刻_utc"], src.at[i, "入る値段"]
        assert t_[:16] == r["入る時刻_utc"][:16] and abs(float(p_) - E) < 5e-4, ("材料の表が古い", i)
        out, sp, hole = EE.at_entry(P, D, r)
        k = int(np.searchsorted(D.m["t"], np.datetime64(r["入る時刻_utc"][:16], "ns"), "left"))
        chk["入る値段が始値と違う"] += abs((D.ao[k] if s > 0 else D.bo[k]) - E) > 5e-4
        o = dict(id=i, 形=f, 向き=r["向き"], 組_合わせ=r["組_合わせ"], 組_三角だけ=r["組_三角だけ"], 根拠の数=q["axis_n"])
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
        nm = q["K38_name"]; o["K38_name"] = nm; o["K38_dir"] = q["K38_dir"]
        assert q["K38_dir"] == (yn(DIR[nm] == r["向き"]) if nm in DIR else "対象外"), ("K38_dir と名前・向きが合わない", i)
        o["K48_all8"] = q["K48"]
        rows.append(o)
        chk["足の穴が45項目の表と違う"] += (q["足の穴"] == "○") != bool(hole)
        chk["差が45項目の表と違う"] += q["差_pips"] != "" and abs(float(q["差_pips"]) - sp) > 0.051
        if line: chk["差がe2の表と違う"] += abs(float(e2.at[i, "e2_spread_pips"]) - sp) > 0.051
    X = pd.DataFrame(rows); assert len(X) == len(M) and not X.isna().any().any() and (X.根拠の数 != "").all() and (X.K48_all8 != "").all()
    OUT.write_bytes(__import__("gzip").compress((HEAD + X.to_csv(index=False)).encode(), mtime=0))
    print(len(X), {k: int(v) for k, v in chk.items()})


def test(start):
    """後の足を消して 30 行: 入る足の始値より後を消して、足の入れ物も作り直す(step_ee_marks.test と同じ)。"""
    P, m1, d = EE.world(); M = rd("step_dw7_main.csv.gz"); X = rd(OUT.name).set_index("id")
    pick = np.random.RandomState(20270151).choice(M.index.values, 30, replace=False); bad = []; n = 0; t0 = time.time()
    for j in pick[start:]:
        if time.time() - t0 > 35: break
        r = M.loc[j].to_dict(); i = r["id"]; T = pd.Timestamp(r["入る時刻_utc"])
        mc = m1[m1.t <= T].copy(); last = mc.index[-1]
        for s in ("Bid", "Ask"):
            for c in ("High", "Low", "Close"): mc.loc[last, s + c] = mc.at[last, s + "Open"]
        d2 = P.A.read.prep(P.A.read.v5.C(m1[m1.t < T].reset_index(drop=True), T))
        out, sp, hole = EE.at_entry(P, EE.view(P, mc.reset_index(drop=True), d2), r)
        got = ("○" if out else "", "○" if sp >= 3 - 1e-9 else "", "○" if hole else "")
        if got != tuple(X.loc[i, ["入った瞬間に損切りの外", "差が3pips以上", "足の穴"]]) or abs(float(X.at[i, "差_pips"]) - sp) > 1e-9: bad.append(i)
        n += 1
    print("後の足を消す試験", n, "行(", start, "から)違う", bad)


def diff():
    A = rd("step_ee_marks.csv.gz").set_index("id"); X = rd(OUT.name).set_index("id")
    M5 = rd("step_dw5_main.csv.gz").set_index("id"); M7 = rd("step_dw7_main.csv.gz").set_index("id")
    new = [i for i in X.index if i not in A.index]; both = [i for i in X.index if i in A.index]
    print("前の表", len(A), "新しい表", len(X), "増えた行", len(new), new, "消えた行", len(set(A.index) - set(X.index)))
    moved = {k: set(i for i in both if M5.at[i, k] != M7.at[i, k]) for k in ("損切り", "利確", "組_合わせ")}
    print("dw5→dw7 で変わった行", {k: len(v) for k, v in moved.items()})
    grp = lambda i: X.at[i, "組_合わせ"] if X.at[i, "組_合わせ"] in ("主", "重ね") else "他"
    of = dict(根拠の数="根拠の表が古い(ea_axes→45項目の表 axis_n)", K38_name="型の表が古い(ds→45項目の表)", K38_dir="型の表が古い(ds→45項目の表)", K48_all8="8項目の表が古い(dw5_cols→45項目の表 K48)")
    for c in X.columns:
        ch = [i for i in both if A.at[i, c] != X.at[i, c]]
        if c in ("差_pips", "線からの離れ_ATR"): ch = [i for i in ch if not (A.at[i, c] and X.at[i, c] and abs(float(A.at[i, c]) - float(X.at[i, c])) < 1e-9)]
        if not ch: continue
        why = {}
        for i in ch:
            w = of.get(c) or ("組の直し(dw7)" if c.startswith("組") and i in moved["組_合わせ"] else "損切りの直し(dw7)" if i in moved["損切り"] else "利確の直し(dw7)" if i in moved["利確"] else "理由なし(要確認)")
            why[w] = why.get(w, 0) + 1
        g = pd.Series([grp(i) for i in ch]).value_counts().to_dict()
        print(c, "違う", len(ch), g, why, "例", pd.Series([f"{A.at[i, c] or '空'}→{X.at[i, c] or '空'}" for i in ch]).value_counts().head(6).to_dict())
    for c in MARKS[1:] + ["損切りが直前の底の内側"]:
        print("○の数", c, {g: int(((X.組_合わせ == g) & (X[c] == "○")).sum()) for g in ("主", "重ね")})
    for c in ("根拠の数", "K48_all8"):
        print(c, X[X.組_合わせ == "主"][c].value_counts().to_dict())
    add = rd("step_dw6_add4.csv"); add = add[(add["元の表の名前"] == "step_ee_marks") & (add["列"] != "id")]
    bad = [(r.id, r.列, r.値, X.at[r.id, r.列]) for r in add.rename(columns={"id": "id"}).itertuples() if r.列 in X.columns and r.値 != X.at[r.id, r.列]]
    print("step_dw6_add4 の印の値と違う", len(bad), bad[:12])


if __name__ == "__main__":
    a = sys.argv[1:]
    test(int(a[1])) if a[:1] == ["test"] else diff() if a[:1] == ["diff"] else main()
