"""実験。観測専用 / READY通知不可 / 売買未使用。手順BS(1): e2 の入る値段と、入る時刻まで延ばした線。線は (a_t,a_px)-(b_t,b_px) を線の足の本数で延ばす(時間の空きは数えない)。
python -B step_bs_line.py   勝ち負けは計算しない。"""
import gzip
import importlib.util
from pathlib import Path
import sys
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"
_sp = importlib.util.spec_from_file_location("v7br", HERE / "code/step_br_check.py")
R = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(R)
np, pd, read_csv = R.np, R.pd, R.read_csv

m = R.minutes(); B = {tf: R.bars(m, tf) for tf in ("M5", "M15", "H1", "H4", "D")}
bar_i = lambda tf, t: int(np.searchsorted(B[tf]["end"], np.datetime64(t, "ns"), "left"))
G = {}
for p in ("halfyear", "2y_extra"):
    L = read_csv(TAB / f"scene_lines_{p}.csv")
    for r in L[L.after_back_t != ""].sort_values(["after_touch_t", "time_utc"], kind="stable").itertuples(index=False):
        G.setdefault((r.after_back_t, r.side, r.line_id), r)          # 作り手と同じ: 返した時刻が行の時刻の場面の先頭
ids = read_csv(TAB / "step_bm_items.csv.gz")[["id", "period", "time_utc", "side"]]
rep = pd.concat([read_csv(TAB / f"items45_{p}.csv.gz")[["id", "rep_line_id"]] for p in ("halfyear", "2y_extra")])
E = read_csv(TAB / "step_bj_e2.csv.gz")[["id", "e2_status", "e2_t", "e2_px", "e2_spread_pips", "e2_line_px", "e2_line_pips"]]
P = read_csv(TAB / "step_bp_main.csv"); main = set(P[P["形"] == "e2"].id)
X = ids.merge(rep, on="id").merge(E, on="id", how="left").fillna("")
assert len(X) == 9585


def value(r, idx):
    if r.type != "1": return float(r.line_px)
    a, b = bar_i(r.tf, r.a_t), bar_i(r.tf, r.b_t)
    return float(r.a_px) + (float(r.b_px) - float(r.a_px)) / (b - a) * (idx - a)


rows = []
for x in X.itertuples(index=False):
    o = dict(id=x.id, period=x.period, time_utc=x.time_utc, side=x.side, e2_status=x.e2_status, in_main_e2="○" if x.id in main else "")
    r = G.get((x.time_utc, x.side, x.rep_line_id)); sg = 1 if x.side == "買い" else -1
    if r is None: o["cause"] = "線の場面が見つからない"; rows.append(o); continue
    o.update(line_id=r.line_id, line_type=r.type, line_name=r.name, line_tf=r.tf, break_t=r.time_utc, line_px_break=float(r.line_px))
    # 抜けの時刻で式が場面の表の line_px と合うか(線の足の位置 = 抜けた5分足の1本前が閉じた時までの本数)
    i5 = bar_i("M5", r.time_utc); prev_end = B["M5"]["end"][i5 - 1]
    o["formula_gap_at_break_pips"] = round(100 * (value(r, R.n_at(B[r.tf], prev_end)) - float(r.line_px)), 2)
    if x.e2_t:
        Te = np.datetime64(x.e2_t, "ns"); n5 = R.n_at(B["M5"], Te); idx = R.n_at(B[r.tf], B["M5"]["end"][n5 - 2])
        lv = value(r, idx); px = float(x.e2_px); spread = float(x.e2_spread_pips) / 100
        d_new = round(100 * sg * (px - lv), 1); d_old = round(100 * sg * (px - float(r.line_px)), 1)
        o.update(e2_t=x.e2_t, e2_px=px, line_at_entry=round(lv, 3), entry_from_line_pips=d_new, wrong_side="○" if d_new < 0 else "×",
                 entry_from_line_px_break_pips=d_old, wrong_side_line_px_break="○" if d_old < 0 else "×", e2_line_px_old_column=x.e2_line_px,
                 gap_to_old_column_pips=round(100 * (lv - float(x.e2_line_px)), 2), bid_side_pips=round(100 * sg * (px - (spread if sg > 0 else 0) - lv), 1))
        if d_new < 0: cause = "抜けた後に線の反対側へ戻っていた"
        elif d_old < 0: cause = "line_px が抜けの時刻の値(入る時刻の線では正しい側)"
        else: cause = ""
        o["cause"] = cause
    rows.append(o)
Y = pd.DataFrame(rows).fillna("")
(TAB / "step_bs_line.csv.gz").write_bytes(gzip.compress(("# 実験。観測専用 / READY通知不可 / 売買未使用。手順BS(1)。line_at_entry=線を入る時刻まで線の足の本数で延ばした値段。entry_from_line_pips は入る向きに正。止める条件ではない。\n" + Y.to_csv(index=False)).encode(), mtime=0))
g = pd.to_numeric(Y.formula_gap_at_break_pips, errors="coerce")
print("行", len(Y), "e2で入る", int((Y.get("e2_t", "") != "").sum()), "線なし", int((Y.cause == "線の場面が見つからない").sum()), "抜けの時刻の式のずれ>0.05pips", int((g.abs() > .05).sum()), Y[g.abs() > .05].line_type.value_counts().to_dict(), "最大", g.abs().max())
for label, q in (("全部のe2", Y[Y.wrong_side != ""]), ("主の形e2", Y[(Y.in_main_e2 == "○") & (Y.wrong_side != "")])):
    d = pd.to_numeric(q.entry_from_line_pips); o = pd.to_numeric(q.entry_from_line_px_break_pips); bd = pd.to_numeric(q.bid_side_pips); gp = pd.to_numeric(q.gap_to_old_column_pips)
    print(f"{label}: {len(q)}行 | 延ばした線で反対側 {int((d<0).sum())}(0.5超 {int((d<-.5).sum())}) | 抜けの時刻の line_px で反対側 {int((o<0).sum())}(0.5超 {int((o<-.5).sum())}) | そのうち延ばすと正しい側 {int(((o<-.5)&(d>=0)).sum())} 延ばしても反対側 {int(((o<-.5)&(d<0)).sum())} | Bidで見て反対側 {int((bd<0).sum())} | 前の列 e2_line_px との差>0.05pips {int((gp.abs()>.05).sum())}(最大 {gp.abs().max():.2f})")
    print("   44行相当の線の型", q[o < -.5].line_type.value_counts().to_dict(), "反対側の行", q[d < 0].id.tolist()[:10])
