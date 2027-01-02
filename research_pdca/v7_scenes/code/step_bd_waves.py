"""実験。観測専用 / READY通知不可 / 売買未使用。手順BD: A(k31_h)が○の波を1つずつ、B・Cがどこにあったかを表にする(step_bd_table を読むだけ)。勝ち負けは数えない。
python -B step_bd_waves.py  -> step_bd_waves.csv(波ごと)・step_bd_wave_rows.csv(A○の行ごと)"""
from pathlib import Path
import pandas as pd
TAB = Path(__file__).resolve().parents[1] / "tables"
X = pd.read_csv(TAB / "step_bd_table.csv.gz", comment="#", dtype=str, keep_default_na=False)
HEAD = "# 実験。観測専用 / READY通知不可 / 売買未使用。手順BD: K31(k31_h)が○の行を波ごとにまとめた記録。数字と決め方は AI の仮。勝ち負けは計算していない。\n"
A = X[X.K31 == "○"].copy(); A["wave"] = A.A_from_t + " " + A.A_from_px + " → " + A.A_to_t + " " + A.A_to_px
rows = []
for k, g in A.groupby("wave", sort=True):
    b = g.B == "○"; c = g.K36.str.startswith("○"); p = (g.past_m5_near == "○") | (g.past_m15_near == "○")
    at = lambda m, n: " ; ".join(f"{r.time_utc} {getattr(r, n + '_lo')}" + ("" if n == "B" else "〜" + getattr(r, n + "_hi")) + f"({getattr(r, n + '_pips')}pips)" for r in g[m].drop_duplicates([n + "_lo", n + "_hi"]).itertuples())
    rows.append(dict(wave=k, side=g.side.iloc[0], src=g.src.iloc[0], band=f"{g.A_lo.iloc[0]}〜{g.A_hi.iloc[0]}", rows=len(g), first=g.time_utc.min(), last=g.time_utc.max(),
                     B_maru=int(b.sum()), C_maru=int(c.sum()), B_and_C=int((b & c).sum()), past_neck_near=int(p.sum()), past_or_B_and_C=int(((p | b) & c).sum()),
                     K36_answers=str(g.K36.value_counts().to_dict()), K33_answers=str(g.K33.value_counts().to_dict()),
                     B_where=at(b, "B"), C_where=at(c, "C"), h1_h_maru=int((g.h1_h == "○").sum())))
(TAB / "step_bd_waves.csv").write_text(HEAD + pd.DataFrame(rows).to_csv(index=False))
cols = "wave src id time_utc side now atr1h_pips A_pips B B_lo B_pips K33 K33_why K36 C_tf C_lo C_hi C_pips C_brk_t past_m5_px past_m15_px h1_h K30_h4_h1 who_h4_h1".split()
(TAB / "step_bd_wave_rows.csv").write_text(HEAD + A.sort_values(["wave", "time_utc"])[cols].to_csv(index=False))
print(pd.DataFrame(rows)[["wave", "rows", "B_maru", "C_maru", "B_and_C", "past_neck_near", "past_or_B_and_C", "h1_h_maru"]].to_string(index=False))

# 2回目: AI(設計)の17枚の答えと、型の高さ・横ばいの列を並べる(境目は決めない)
if (TAB / "step_bd_table2.csv.gz").exists():
    M = pd.read_csv(TAB / "step_bd_table2.csv.gz", comment="#", dtype=str, keep_default_na=False)
    look = pd.read_csv(TAB / "LOOK_STEP_BD_BY_DESIGNER.csv", comment="#", dtype=str)
    key = pd.read_csv(TAB / "step_bd_key.csv", dtype=str)
    ids = {r.pic: (r.src, r.id) for r in key.itertuples()}
    ids.update({f"BDK{k + 1}": (r.src, r.id) for k, r in enumerate(M[M.K29_h4_h1 == "○"].itertuples())})
    names = "who_h4_h1 B pat_by pat_height_pips pat_height_atr15 pat_height_atr1h line_brk_out_pips line_out_max_pips pat_state now_beyond_pips".split() + \
        [f"{b}_{f}" for b in ("A", "A1", "C", "C1") for f in ("in24", "in72", "bars_since", "hours_since")]
    out = []
    for r in look.itertuples():
        pic = Path(r.picture).stem; src, i = ids[pic]
        q = M[(M.src == src) & (M.id == i)].iloc[0]
        out.append(dict(pic=pic, who="設計", eye=r.program_matches_eye, **{n: q[n] for n in names}))
    mine = dict(zip([f"BDH{k:02d}" for k in range(1, 12)], "half half yes half half yes half half half half half".split()))   # BD の作業役の答え(設計はまだ見ていない)
    for k, i in enumerate("R0224 R0251 R2506 X0023 X2532 X2902 X3413 X3989 X4018 X4150 X6765".split()):
        q = M[(M.id == i) & (M.src == ("半年分" if i[0] == "R" else "追加2年分"))].iloc[0]
        out.append(dict(pic=f"BDH{k + 1:02d}", who="BD", eye=mine[f"BDH{k + 1:02d}"], **{n: q[n] for n in names}))
    V = pd.DataFrame(out)
    (TAB / "step_bd_eye_vs_cols.csv").write_text(HEAD + "# eye=who の人の答え(設計=AIの設計役の17枚、BD=BDの作業役のBDH11枚。yes=合う・half=半分)。境目は決めていない。\n" + V.to_csv(index=False))
    print(V.to_string(index=False))
