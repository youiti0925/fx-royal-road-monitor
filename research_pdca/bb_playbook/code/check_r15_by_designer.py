"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない。
第 15 回の絵 24 枚の結果を、作業役のコードを使わずに 1 分足から出し直す(AI 本人の点検。M615)。
先に LOOK_R15_BLIND_BY_DESIGNER.csv(入る足までの絵だけで書いた答え)が 24 行ある事を確かめてから開く。
降り方は 3 つ並べる:利確=反対側の 2σ(入る時の値で固定)/利確=真ん中の線(同)/どちらも損切りが先なら負け。最長 6 時間。費用 0.5。同じ足なら損切りが先。
30 分後の位置と、6 時間の中で一番伸びた幅も出す(勢いの有り無しを見るため)。"""
import glob, sys, pandas as pd, numpy as np
R = "/home/user/fx-royal-road-monitor/"
k = pd.read_csv(R + "research_pdca/bb_playbook/LOOK_R15_BLIND_BY_DESIGNER.csv", comment="#")
if len(k) != 24 or set(k.enter) - {"yes", "no"} or k.seen.nunique() != 24: sys.exit("先に絵 24 枚の答えを書く")
m = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[23]*.csv.gz"))]); tc = m.columns[0]
m[tc] = pd.to_datetime(m[tc], format="%m/%d/%Y %H:%M:%S.%f"); m = m.sort_values(tc).reset_index(drop=True)
T, H, L, C = m[tc].values, m.BidHigh.values, m.BidLow.values, m.BidClose.values
e = pd.read_csv(R + "research_pdca/bb_playbook/tables/r15_entries.csv", comment="#").set_index("row"); p = pd.read_csv(R + "research_pdca/bb_playbook/tables/r15_pics.csv", comment="#"); out = []
for r in p.itertuples():
    q = e.loc[r.row]; sg = 1 if q.side == "buy" else -1; i = np.searchsorted(T, np.datetime64(pd.Timestamp(q.entry_utc))); j = np.searchsorted(T, np.datetime64(pd.Timestamp(q.entry_utc) + pd.Timedelta(hours=6)))
    def run(tp):
        for x in range(i, j):
            if ((L[x] if sg == 1 else H[x]) - q.stop) * sg <= 0: return "STOP", (q.stop - q.entry) * sg * 100 - .5, x - i
            if ((H[x] if sg == 1 else L[x]) - tp) * sg >= 0: return "TARGET", (tp - q.entry) * sg * 100 - .5, x - i
        return "time", (C[j - 1] - q.entry) * sg * 100 - .5, j - i
    a, b = run(q.target), run(q.target_centre); best = ((H[i:j].max() if sg == 1 else L[i:j].min()) - q.entry) * sg * 100
    out.append(dict(pic=r.picture, tac=q.tactic, side=q.side, enter=k.set_index("picture").enter[r.picture], env=q.env_r14, four=q.four_r14, stop_p=round(q.stop_pips, 1), w2s=a[0], p2s=round(a[1], 1), m2s=a[2], wmid=b[0], pmid=round(b[1], 1), mid_p=round(q.centre_pips, 1), at30=round((C[min(i + 30, j - 1)] - q.entry) * sg * 100, 1), best6h=round(best, 1)))
d = pd.DataFrame(out); print(d.to_string(index=False)); d.to_csv(R + "research_pdca/bb_playbook/tables/r15_check_by_designer.csv", index=False)
for v, g in d.groupby("enter"): print(f"{v}: {len(g)} 枚 | 2σ まで: 勝 {(g.p2s>0).sum()} 負 {(g.p2s<=0).sum()} 計 {g.p2s.sum():+.1f} | 真ん中の線まで: 勝 {(g.pmid>0).sum()} 負 {(g.pmid<=0).sum()} 計 {g.pmid.sum():+.1f}")
