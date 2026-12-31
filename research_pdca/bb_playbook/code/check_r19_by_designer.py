"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない。
第 19 回(バンドが狭まった後、抜けた向きへ押しを待って入る)の結果を、作業役のコードを使わずに 1 分足から出す(AI 本人。M615)。
先に LOOK_R19_BLIND_BY_DESIGNER.csv が 24 行ある事を確かめる。利確 a(60 分足 3σ)・b(狭まりの幅)。最長 6 時間。費用 0.5。同じ足なら損切りが先。2 年分を半年 4 つに分ける。"""
import glob, sys, pandas as pd, numpy as np
R = "/home/user/fx-royal-road-monitor/"
k = pd.read_csv(R + "research_pdca/bb_playbook/LOOK_R19_BLIND_BY_DESIGNER.csv", comment="#")
if len(k) != 24 or set(k.enter) - {"yes", "no"} or k.seen.nunique() != 24: sys.exit("先に絵 24 枚の答えを書く")
m = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[234]*.csv.gz"))]); tc = m.columns[0]
m[tc] = pd.to_datetime(m[tc], format="%m/%d/%Y %H:%M:%S.%f"); m = m[m[tc] < "2024-02-01"].sort_values(tc).reset_index(drop=True)
T, BH, BL, BC, AH, AL, AC = m[tc].values, m.BidHigh.values, m.BidLow.values, m.BidClose.values, m.AskHigh.values, m.AskLow.values, m.AskClose.values
e = pd.read_csv(R + "research_pdca/bb_playbook/tables/r19_entries.csv", comment="#")
def run(q, tp):
    sg = 1 if q.side == "buy" else -1; i = np.searchsorted(T, np.datetime64(pd.Timestamp(q.entry_utc))); j = np.searchsorted(T, np.datetime64(pd.Timestamp(q.entry_utc) + pd.Timedelta(hours=6)))
    if not (tp - q.entry) * sg > 0: return np.nan
    Hs, Ls, Cs = (BH, BL, BC) if sg == 1 else (AH, AL, AC)
    for x in range(i, j):
        if ((Ls[x] if sg == 1 else Hs[x]) - q.stop) * sg <= 0: return (q.stop - q.entry) * sg * 100 - .5
        if ((Hs[x] if sg == 1 else Ls[x]) - tp) * sg >= 0: return (tp - q.entry) * sg * 100 - .5
    return (Cs[j - 1] - q.entry) * sg * 100 - .5
e["pa"] = [run(q, q.target_a) for q in e.itertuples()]; e["pb"] = [run(q, q.target_b) for q in e.itertuples()]
p = pd.read_csv(R + "research_pdca/bb_playbook/tables/r19_pics.csv", comment="#").merge(e, on="row"); p["enter"] = p.picture.map(k.set_index("picture").enter)
print(p[["picture", "side", "enter", "stop_pips", "pips_b", "pb", "pa"]].round(1).to_string(index=False))
for v, g in p.groupby("enter"): print(f"{v}: {len(g)} 枚 | b 勝 {(g.pb>0).sum()} 負 {(g.pb<=0).sum()} {g.pb.sum():+.1f}")
t = pd.to_datetime(e.entry_utc); e["h"] = np.select([t < "2022-08-01", t < "2023-02-01", t < "2023-08-01"], ["22/2-7", "22/8-23/1", "23/2-7"], "23/8-24/1")
o = lambda c: e[c].astype(str).isin(["True", "○"]); S = o("in_squeeze"); B = o("ok2x_b"); A = o("ok2x_a")
def show(lab, z, c="pb"):
    print(lab + ": " + " | ".join(f"{h} {len(g)} 回 {(g[c]>0).mean():.0%} {g[c].sum():+.0f}" for h, g in e[z & e[c].notna()].groupby("h")) + f" | 合計 {e[z][c].sum():+.0f}")
show("狭まり・b が 2 倍以上", S & B); show("狭まり・a が 2 倍以上(利確 a)", S & A, "pa"); show("狭まりでない・b が 2 倍以上", ~S & B)
show("狭まり・b 2 倍・入る値が線の外", S & B & (e.entry_from_line_pips > 0)); show("狭まり・b 2 倍・入る値が線の内", S & B & (e.entry_from_line_pips <= 0))
show("狭まり・b 2 倍・狭まり 5 本以上", S & B & (e.squeeze_bars >= 5)); show("狭まり・b 2 倍・4 時間足と同じ向き", S & B & o("with_h4")); show("狭まり・b 2 倍・日足と同じ向き", S & B & o("with_daily"))
e.to_csv(R + "research_pdca/bb_playbook/tables/r19_check_by_designer.csv", index=False)
