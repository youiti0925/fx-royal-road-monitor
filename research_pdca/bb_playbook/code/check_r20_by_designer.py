"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない。
第 20 回:流れに付いて行く入り(第 18 回の 2 年分、流れと同じ向き・利確 b が 2 倍以上)で、入って 20 分の時に「持つ・降りる」を決めると結果がどう変わるかを、AI 本人が 1 分足から出す(M615)。
先に LOOK_R20_BLIND_BY_DESIGNER.csv が 24 行ある事を確かめる。買いは Bid、売りは Ask。費用 0.5。最長 6 時間。同じ足なら損切りが先。
持つ=そのまま損切りか利確 b か 6 時間。降りる=20 分の足の終値で降りる。"""
import glob, sys, pandas as pd, numpy as np
R = "/home/user/fx-royal-road-monitor/"
k = pd.read_csv(R + "research_pdca/bb_playbook/LOOK_R20_BLIND_BY_DESIGNER.csv", comment="#")
if len(k) != 24 or set(k.enter) - {"yes", "no"} or k.seen.nunique() != 24: sys.exit("先に絵 24 枚の答えを書く")
m = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[234]*.csv.gz"))]); tc = m.columns[0]
m[tc] = pd.to_datetime(m[tc], format="%m/%d/%Y %H:%M:%S.%f"); m = m[m[tc] < "2024-02-01"].sort_values(tc).reset_index(drop=True)
T, BH, BL, BC, AH, AL, AC = m[tc].values, m.BidHigh.values, m.BidLow.values, m.BidClose.values, m.AskHigh.values, m.AskLow.values, m.AskClose.values
e = pd.read_csv(R + "research_pdca/bb_playbook/tables/r20_after20.csv", comment="#")
def run(q):
    sg = 1 if q.side == "buy" else -1; t0 = pd.Timestamp(q.entry_utc); i = np.searchsorted(T, np.datetime64(t0)); j = np.searchsorted(T, np.datetime64(t0 + pd.Timedelta(hours=6))); c = np.searchsorted(T, np.datetime64(t0 + pd.Timedelta(minutes=20)))
    H, L, C = (BH, BL, BC) if sg == 1 else (AH, AL, AC); full = None; at20 = None; best5 = False
    for x in range(i, j):
        if x == c and full is None:
            at20 = (C[x - 1] - q.entry) * sg * 100 - .5
            seg = C[i:c] * sg; best5 = len(seg) > 5 and seg[-5:].max() >= seg.max()   # 最後の 5 分に 20 分間で一番良い終値がある
        if ((L[x] if sg == 1 else H[x]) - q.stop) * sg <= 0: full = (q.stop - q.entry) * sg * 100 - .5; break
        if ((H[x] if sg == 1 else L[x]) - q.target_b) * sg >= 0: full = (q.target_b - q.entry) * sg * 100 - .5; break
    if full is None: full = (C[j - 1] - q.entry) * sg * 100 - .5
    return full, at20, best5
a = [run(q) for q in e.itertuples()]; e["full"] = [x[0] for x in a]; e["at20"] = [x[1] for x in a]; e["best5"] = [x[2] for x in a]; e["alive"] = e.at20.notna()
p = pd.read_csv(R + "research_pdca/bb_playbook/tables/r20_pics.csv", comment="#").merge(e, on="row"); p["hold"] = p.picture.map(k.set_index("picture").enter)
print(p[["picture", "side", "hold", "stop_pips", "pips_b", "float20_pips", "at20", "full"]].round(1).to_string(index=False))
for v, g in p.groupby("hold"): print(f"{'持つ' if v=='yes' else '降りる'}と書いた {len(g)} 枚 | そのまま持った結果 勝 {(g.full>0).sum()} 負 {(g.full<=0).sum()} {g.full.sum():+.1f} | 20 分で降りた結果 {g.at20.sum():+.1f}")
print(f"24 枚:全部持つ {p.full.sum():+.1f} | 全部 20 分で降りる {p.at20.sum():+.1f} | 書いた通り {p.full[p.hold=='yes'].sum() + p.at20[p.hold=='no'].sum():+.1f}")
t = pd.to_datetime(e.entry_utc); e["h"] = np.select([t < "2022-08-01", t < "2023-02-01", t < "2023-08-01"], ["22/2-7", "22/8-23/1", "23/2-7"], "23/8-24/1")
def rule(lab, hold):   # hold = 20 分の時に生きている回のうち、持つ回
    r = np.where(e.alive & ~hold, e.at20, e.full)
    print(f"{lab}: " + " | ".join(f"{h} {g.sum():+.0f}" for h, g in pd.Series(r).groupby(e.h.values)) + f" | 合計 {r.sum():+.0f}(持つ {int((e.alive & hold).sum())} 回・その勝率 {(e.full[e.alive & hold] > 0).mean():.0%}・1 回 {e.full[e.alive & hold].mean():+.1f})")
print(f"全部 {len(e)} 回、20 分の時に生きている {int(e.alive.sum())} 回"); F = e.at20.fillna(-99) + .5
rule("全部持つ(今まで)", e.alive); rule("全部 20 分で降りる", e.alive & False)
for x in (0, 3, 5, 8, 12): rule(f"含み +{x} pips より上なら持つ", e.alive & (F > x))
rule("含み +3 より上で、最後の 5 分に一番良い終値", e.alive & (F > 3) & e.best5); rule("含みが損切り幅の半分より上", e.alive & (F > e.stop_pips / 2)); rule("含みが損切り幅より上", e.alive & (F > e.stop_pips))
rule("含み 0 以下なら持つ(逆)", e.alive & (F <= 0))
e.to_csv(R + "research_pdca/bb_playbook/tables/r20_check_by_designer.csv", index=False)
# 後から足した(結果の絵 8 枚を見た後。H14・H15 は +7 pips まで行ってから元の損切りに掛かった):含みが損切り幅の k 倍まで行ったら、損切りを入る値(または入る値+損切り幅の半分)へ動かす。後から見た感想から作った形。
def run_be(q, k, lock):
    sg = 1 if q.side == "buy" else -1; t0 = pd.Timestamp(q.entry_utc); i = np.searchsorted(T, np.datetime64(t0)); j = np.searchsorted(T, np.datetime64(t0 + pd.Timedelta(hours=6)))
    H, L, C = (BH, BL, BC) if sg == 1 else (AH, AL, AC); st = q.stop; w = abs(q.entry - q.stop)
    for x in range(i, j):
        if ((L[x] if sg == 1 else H[x]) - st) * sg <= 0: return (st - q.entry) * sg * 100 - .5
        if ((H[x] if sg == 1 else L[x]) - q.target_b) * sg >= 0: return (q.target_b - q.entry) * sg * 100 - .5
        if ((H[x] if sg == 1 else L[x]) - q.entry) * sg >= k * w: st = max(st * sg, (q.entry + sg * lock * w) * sg) * sg   # 次の足から効く
    return (C[j - 1] - q.entry) * sg * 100 - .5
print("損切りを動かす形(全部 1,503 回):")
for k, lock in ((1, 0), (1.5, 0), (2, 0), (2, .5), (2, 1), (3, 1)):
    r = pd.Series([run_be(q, k, lock) for q in e.itertuples()])
    print(f"  含みが損切り幅の {k} 倍で、損切りを 入る値+{lock} 倍 へ: " + " | ".join(f"{h} {g.sum():+.0f}" for h, g in r.groupby(e.h.values)) + f" | 合計 {r.sum():+.0f} 勝率 {(r>0).mean():.0%}")
