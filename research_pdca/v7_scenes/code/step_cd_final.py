"""実験。観測専用 / READY通知不可 / 売買未使用。手順CD: 数える時に使う表(1行=1回の入る形。主の線2,377+三角106)と点検の表を作る。勝ち負け・合計は計算しない。
元の表を読み直すだけで作り直せる。python -B step_cd_final.py -> tables/step_cd_trades.csv.gz, step_cd_check.csv, step_cd_sources.csv
三角の行の45項目は step_bm3_items_tri.csv.gz(code/step_bm3_build.py)。下の「線の行は」の元は三角には当てはまらない。"""
import gzip
import hashlib
import re
from pathlib import Path
import pandas as pd

HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"
USED = []


def read(f):
    p = TAB / f; USED.append(p)
    return pd.read_csv(p, comment="#", dtype=str, keep_default_na=False)


# ---- 45項目の主の答え(列ごとの元。対応表は tables/step_bm3_map.csv)----

ITEMS = [l for l in pd.read_csv(HERE / "items45.csv", comment="#", dtype=str).id]
COMPARE = ("K22_by K43_returned K43_bv entry_strategy_bv K53_second K28_bv K29_bm2 K36_bz K36_flip_only K56_spread K33_name_only pattern_name K38_name_prev "
           "stop_inside_recent stop_recent_ext K54_swing_px K06_text K17_text").split()               # step_bm3_items(_tri)。code/step_bm3_build.py
FLAGS = "risk rr t7_rr late stop_inside stop_in_push e2_status t10_src".split()                        # step_bp_main_flags(線だけ。code/check_step_bp_by_designer.py)
# 勢い: step_ca_entry(code/step_ca_build.py)。主の j5 は j5b_fix(FIX_HISTORY 188)。入った後の列(ext_*・xBCD・xD・exit_window・reentry)は持ってこない
CA = "j1 j2 j3 j4 j4r j5b_fix j5b_ca j5_fix j2_strict j6 ok_count brk_fix".split()
VOCAB = {"○", "×", "まだ", "対象外", "分からない", "付けられない", "数えた後"}
AFTER = re.compile(r"出た|出る時|伸び|勝|負け|損益|結果|exit|ext_|after_entry|reentry|xB|xC|xD|result|win|loss|pnl|t_new|first_cond|held_from|event_n$|_out$", re.I)
STAMP = re.compile(r"20\d\d-\d\d-\d\d[T ]\d\d:\d\d")


def build():
    P = read("step_bp_main.csv")
    R = P.rename(columns={"side": "向き", "線": "線の種類"})[["id", "形", "向き", "入る時刻_utc", "入る値段", "損切り", "利確", "倍率", "スプレッド", "線の種類"]].copy()
    ids = list(R.id)
    ev = read("step_bn_events.csv.gz").set_index("id").loc[ids]                                          # code/step_bn_events.py
    assert (ev.event_id.values == P.event_id.values).all()
    R["event_id"] = ev.event_id.values; R["held_same_side_with_tri"] = ev.held_same_side_with_tri.values
    R["数える組"] = ["主" if v == "×" else "重ね" for v in R.held_same_side_with_tri]
    line, tri = read("step_bm3_items.csv.gz").set_index("id"), read("step_bm3_items_tri.csv.gz").set_index("id")
    is_tri = P["形"].values == "c"
    assert set(P.id[~is_tri]) <= set(line.index) and set(P.id[is_tri]) <= set(tri.index)
    for c in ITEMS + COMPARE:
        assert c in line.columns and c in tri.columns, c
        R[c] = [(tri if t else line).at[i, c] for i, t in zip(ids, is_tri)]
    fl = read("step_bp_main_flags.csv").set_index("id")
    for c in FLAGS: R[c] = [fl.at[i, c] if i in fl.index else "" for i in ids]
    z = read("step_bz_k56.csv").set_index("id").loc[ids]                                                 # code/step_bz_check.py
    for c, k in (("spread_rr", "bz_倍率_スプレッド込み"), ("spread_K56", "bz_K56_スプレッド込み")): R[c] = z[k].values
    sg = R["向き"].map({"買い": 1, "売り": -1})
    R["利確_pips"] = (100 * sg * (R["利確"].astype(float) - R["入る値段"].astype(float))).round(1)
    R["利確100pips超"] = ["○" if v > 100 else "×" for v in R["利確_pips"]]
    R["足の穴_日"] = P.hole.values; R["足の穴"] = ["○" if v else "×" for v in P.hole]
    used12 = set(read("step_bj_used_for_check.csv").id)                                                  # code/step_bj_out.py
    R["確かめに使った12行"] = ["○" if i in used12 else "×" for i in ids]
    ca = read("step_ca_entry.csv.gz"); ca = ca[ca["主"] == "○"].set_index("id").loc[ids]
    for c in CA: R[c] = ca[c].values
    R["線からの離れ_pips"] = ca.line_dist_pips.values; R["線からの離れ_ATR"] = ca.line_dist_atr.values
    return R


def check(R):
    rows = []
    def add(check, column, group, value, n): rows.append(dict(check=check, column=column, group=group, value=value, rows=n))
    add("行数", "", "全部", "2483であること", len(R)); add("idの重なり", "id", "全部", "", int(R.id.duplicated().sum()))
    add("45項目の列の数", "", "", "45であること", sum(c in R.columns for c in ITEMS))
    for c in R.columns:
        e = R[c].astype(str) == ""
        if e.any():
            for g, q in (("線", R["形"] == "e2"), ("三角", R["形"] == "c")):
                if (e & q).any(): add("空の値", c, g, "全部空" if (e & q).sum() == q.sum() else "一部空", int((e & q).sum()))
    bad = {c: sorted(set(R[c]) - VOCAB) for c in ITEMS if set(R[c]) - VOCAB}
    add("決まった字でない答え", ";".join(f"{k}={v}" for k, v in bad.items()), "全部", "", int(sum((~R[c].isin(VOCAB)).sum() for c in ITEMS)))
    for c in ITEMS:
        for (form, kind), q in R.groupby(["形", "数える組"]):
            for v, n in q[c].value_counts().items(): add("答えの数", c, f"{'線' if form == 'e2' else '三角'}・{kind}", v, int(n))
    names = [c for c in R.columns if AFTER.search(c)]
    add("入った後の列(名前)", ";".join(names), "全部", "", len(names))
    t = pd.to_datetime(R["入る時刻_utc"]); late = {}
    for c in R.columns:
        if c == "入る時刻_utc": continue
        for i, v in enumerate(R[c].astype(str)):
            if any(pd.Timestamp(s) > t.iat[i] for s in STAMP.findall(v)): late[c] = late.get(c, 0) + 1
    add("入る時刻より後の日時が入った値(中身)", ";".join(f"{k}:{v}" for k, v in late.items()), "全部", "", sum(late.values()))
    return pd.DataFrame(rows)


def main():
    R = build(); assert len(R) == 2483 and R.id.is_unique
    head = "# 実験。観測専用 / READY通知不可 / 売買未使用。手順CD: 1行=1回の入る形。勝ち負けは入っていない。作り方 code/step_cd_final.py。元の表の sha256 は step_cd_sources.csv。\n"
    (TAB / "step_cd_trades.csv.gz").write_bytes(gzip.compress((head + R.to_csv(index=False)).encode(), mtime=0))
    C = check(R); C.to_csv(TAB / "step_cd_check.csv", index=False)
    S = [dict(file=p.name, sha256=hashlib.sha256(p.read_bytes()).hexdigest()) for p in USED + [HERE / "items45.csv"]]
    pd.DataFrame(S).to_csv(TAB / "step_cd_sources.csv", index=False)
    print("行", len(R), "列", len(R.columns), R["数える組"].value_counts().to_dict(), R["形"].value_counts().to_dict())
    print(C[C.check != "答えの数"].to_string(index=False))


if __name__ == "__main__":
    main()
