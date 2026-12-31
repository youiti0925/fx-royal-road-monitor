"""別ルートの実験。王道の検証ではない。門は通っていない。
入り方 3(所有者の決まり 18「割れた線は流れが変わる証明。少し戻って触れてすぐ下がるなら、下へ行く根拠」、29「切り替わった事を確かめてから入る」):
線(touch.csv の線)を 1 分足の終値で抜けた後、値段が線まで戻って触れ、抜けた向きへ切り返した所で、抜けた向きに入る。
抜け=触れた足から 60 分以内に、終値が線の向こう側。戻り=抜けの後 60 分以内に、高値(下抜けの時)が線に届く。
切り返し=戻りの後 30 分以内に、終値が線の抜けた側にあり、かつ前の足の安値(上抜けは高値)を終値で越えた最初の足。値=その終値。
損切り=抜けてから入るまでの戻りの端の 1 pip 外。利確は 2 列:tp1=抜けてから戻るまでに付けた端、tp2=触れる前 240 分の端(入る値より先にある時だけ)。
pips の数字は置いていない(60 分・30 分・240 分・1 pip だけ。AI の仮の決め方)。同じ線の同じ抜けは 1 回。
1 回目の絵 24 回(2 倍以上から等間隔)を AI 本人が見たら、線の上下を行き来しているだけの所で「抜けた・戻った」になっている回がほとんどだった(数えていない)。
列 real と held を足した(止める条件ではなく列。表には全部残す)。held=線が抜ける前 120 分壁だった(60 回しか無く、絵を選ぶのには使わない)。real=抜けた後 1 分足の平均の幅の 3 倍以上進んだ・戻るまで 5 分以上。
絵:real で、tp1 か tp2 が 2 倍以上の回を時刻順に等間隔で 24 回。入る足までしか描かない。青線=線、灰色×=抜けた足、橙○=線に戻った足、青▲▼=入り。
出力: tables/break_entries.csv、tables/break_list.csv、docs/research/v8_timing116/break_1〜4.png。数えない。"""
import sys, glob, numpy as np, pandas as pd, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
R = "/home/user/fx-royal-road-monitor/"; sys.path.insert(0, R + "scripts"); import picture_gate
m = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[23]*.csv.gz"))]); tc = m.columns[0]
m[tc] = pd.to_datetime(m[tc], format="%m/%d/%Y %H:%M:%S.%f"); m = m.sort_values(tc); m = m[(m[tc] >= "2022-08-20") & (m[tc] < "2023-03-10")].reset_index(drop=True)
T, O, H, L, C = m[tc].values, m.BidOpen.values, m.BidHigh.values, m.BidLow.values, m.BidClose.values; N = len(C)
t = pd.read_csv(R + "research_pdca/v8_timing116/tables/touch.csv", dtype={"id": str}); out = []; seen = set()
for q in t.itertuples():
    i, line = int(q.i), q.line; d = -int(q.sg)   # d = 抜ける向き(跳ね返りを待つ向きの反対)
    if i + 160 >= N or i < 240: continue
    b = next((x for x in range(i, i + 61) if (C[x] - line) * d > 0), None)
    if b is None or (round(line, 3), d, b) in seen: continue
    held = not ((C[b - 120:b] - line) * d > 0).any()   # 抜ける前 120 分、終値が 1 回も線の向こうに無い(線が壁だった)
    seen.add((round(line, 3), d, b))
    r = next((x for x in range(b + 1, b + 61) if ((H[x] if d == -1 else L[x]) - line) * d <= 0), None)
    if r is None: continue
    x = next((x for x in range(r + 1, r + 31) if (C[x] - line) * d > 0 and (C[x] - (L[x - 1] if d == -1 else H[x - 1])) * d > 0), None)
    if x is None: continue
    ext = H[b:x + 1].max() if d == -1 else L[b:x + 1].min(); sl = ext - d * .01
    tp1 = L[b:r + 1].min() if d == -1 else H[b:r + 1].max(); tp2 = L[i - 240:i].min() if d == -1 else H[i - 240:i].max()
    push = (tp1 - line) * d * 100; bar = (H[b - 60:b] - L[b - 60:b]).mean() * 100
    sp = (C[x] - sl) * d * 100; p1 = (tp1 - C[x]) * d * 100; p2 = (tp2 - C[x]) * d * 100
    out.append(dict(id=q.id, t=str(T[x])[:16], i=i, b=b, r=r, x=x, d=d, line=line, e=C[x], sl=round(sl, 3), tp1=tp1, tp2=tp2, stop_p=round(sp, 1), p1=round(p1, 1), p2=round(p2, 1),
                    ok1=bool(p1 > 0 and picture_gate.check(d, C[x], sl, tp1)[0]), ok2=bool(p2 > 0 and picture_gate.check(d, C[x], sl, tp2)[0]), held=held, push_p=round(push, 1), push_bars=round(push / bar, 1), real=bool(push >= 3 * bar and r - b >= 5), wait_break=b - i, wait_back=r - b, wait_turn=x - r))
e = pd.DataFrame(out).drop_duplicates(["x", "d"]).reset_index(drop=True); e["tp"] = np.where(e.ok2, e.tp2, e.tp1); e["ok2x"] = e.ok1 | e.ok2
e.to_csv(R + "research_pdca/v8_timing116/tables/break_entries.csv", index=False)
print(f"線に触れた {len(t)} 回のうち、抜けて・戻って・切り返した: {len(e)} 回。損切り幅の真ん中 {e.stop_p.median()}、tp1 まで {e.p1.median()}、tp2 まで {e.p2.median()}。2 倍以上:tp1 {e.ok1.sum()}、tp2 {e.ok2.sum()}、どちらか {e.ok2x.sum()}")
print(f"目で見て抜けと言える形(real=抜けた後 1 分足の幅の 3 倍以上進んだ・戻るまで 5 分以上): {e.real.sum()} 回、うち 2 倍以上 {(e.real & e.ok2x).sum()}")
g = e[e.ok2x & e.real].reset_index(drop=True); bb = g.iloc[np.linspace(0, len(g) - 1, 24).round().astype(int)].reset_index(drop=True); bb.insert(0, "no", [f"K{i+1}" for i in range(24)]); bb["picture"] = [f"docs/research/v8_timing116/break_{i//6+1}.png" for i in range(24)]; bb.to_csv(R + "research_pdca/v8_timing116/tables/break_list.csv", index=False)
for z in range(4):
    fig, ax = plt.subplots(2, 3, figsize=(27, 15))
    for a, r in zip(ax.ravel(), bb.iloc[z * 6:z * 6 + 6].itertuples()):
        x, d = int(r.x), int(r.d); s0 = x - 300; xs = np.arange(s0, x + 1) - x; up = C[s0:x + 1] >= O[s0:x + 1]
        a.vlines(xs, L[s0:x + 1], H[s0:x + 1], color="k", lw=0.6)
        a.bar(xs[up], (C[s0:x + 1] - O[s0:x + 1])[up], bottom=O[s0:x + 1][up], width=0.7, color="white", edgecolor="k", lw=0.5); a.bar(xs[~up], (O[s0:x + 1] - C[s0:x + 1])[~up], bottom=C[s0:x + 1][~up], width=0.7, color="k", edgecolor="k", lw=0.5)
        a.axhline(r.line, color="blue", lw=2, alpha=.5); a.axhline(r.sl, color="red", ls="--", lw=1.5); a.axhline(r.tp, color="green", ls="--", lw=1.5)
        a.plot(r.b - x, C[int(r.b)], marker="x", color="gray", ms=12, mew=3); a.plot(r.r - x, r.line, marker="o", mfc="none", color="darkorange", ms=14, mew=2); a.plot(2, r.e, marker="^" if d == 1 else "v", color="blue", ms=14); a.set_xlim(-302, 40)
        tg = (r.tp - r.e) * d * 100; skip = "" if picture_gate.check(d, r.e, r.sl, r.tp)[0] else "SKIP(<2x) "
        a.set_title(f"{skip}{r.no} {'BUY' if d == 1 else 'SELL'} after break+retest | stop {r.stop_p}p, target {tg:.1f}p ({tg/r.stop_p:.2f}x) | future hidden", fontsize=13)
    fig.suptitle("break and retest: blue = line, gray x = 1-min close through the line, orange o = came back to the line, blue triangle = entry (turned away again)"); fig.tight_layout(); fig.savefig(R + f"docs/research/v8_timing116/break_{z+1}.png", dpi=55); plt.close(fig)
