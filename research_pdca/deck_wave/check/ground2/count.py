"""表の数と、受け取った作りの読み方の違い。使い方: python count.py studyの列(ground2) 作業フォルダ"""
from own import *
G, TMP = sys.argv[1:3]; W = M.World(TMP); t = pd.read_pickle(Path(TMP) / "own_大4h.pkl"); m1 = pd.read_pickle(Path(TMP) / "own_15m1m.pkl"); opp = lambda d: len(d[["side", "opp"]].drop_duplicates())
print("[1] 4時間足の線の表(自分の数)"); L = pd.read_csv(R.STUDY / "tables/grounds_lines.csv", encoding="utf-8-sig"); L = L[L.frame.str.startswith("大: 4時間") & (L.version != "前の作り(1本)")]
for tag, tn in (("htf", "上の足"), ("ltf", "入る足")):
    for p in PER:
        k = f"ln{p}_{tag}_"; v = [int((t[k + "n"] > 0).sum())] + [int(t[k + c].sum()) for c in ("n", "beyond", "broken", "before2", "sup_keep", "sup_drop", "not_edge")]; z = L[(L.tf == tn) & (L.period == p)].iloc[0]; w = [int(z[c]) for c in ("with_line", "lines", "lines_beyond_now", "lines_broken", "lines_broken_before_2nd", "support_keep", "support_drop", "lines_anchor_not_lowest")]
        print("  ", tn, p, v, "表と一致" if v == w else ("違う", w))
for p in PER: print("   どちらかの足", p, int(((t[f"ln{p}_htf_sup_keep"] + t[f"ln{p}_ltf_sup_keep"]) > 0).sum()), int(((t[f"ln{p}_htf_sup_drop"] + t[f"ln{p}_ltf_sup_drop"]) > 0).sum()))
print("   60本で減った場面 重み", int((t.ln60_htf_lost_filter > 0).sum()), "3本", int((t.ln60_htf_lost_top3 > 0).sum()), "どちらか", int(((t.ln60_htf_lost_filter + t.ln60_htf_lost_top3) > 0).sum()), "| 線の数 M039だけ", int(t.ln60_htf_alone.sum()), "残した", int(t.ln60_htf_final.sum()), "重みで減った", int(t.ln60_htf_lost_filter.sum()), "3本で減った", int(t.ln60_htf_lost_top3.sum()))

print("[2] 読み方を変えた時(4時間足・60本、支える側)")
def go(name, **kw):
    r = dict(w=0, n=0, beyond=0, before2=0, keep=0, drop=0, down=0, last=0, onlydown=0, thr=0); every = []
    for x in t.itertuples():
        s = 1 if x.side == "long" else -1; n = int(np.searchsorted(W.F["H4"].end, W.F["M15"].end[int(x.i)], side="right")); q, z = line_info(W.F["H4"], n, 60, s, x.entry, **kw); every.append([(a[2], a[3]) for a in z]); up = [a for a in q if not a["beyond"]]
        r["w"] += bool(q); r["n"] += len(q); r["beyond"] += sum(a["beyond"] for a in q); r["thr"] += sum(a["through"] for a in q); r["before2"] += sum(a["before2"] for a in q); r["keep"] += bool(up); r["drop"] += any(not a["through"] for a in up); r["down"] += sum(a["g"] < 0 for a in q); r["last"] += sum(a["extreme_last"] for a in q); r["onlydown"] += bool(up) and all(a["g"] < 0 for a in up)
    print("  ", name, dict(線がある=r["w"], 本数=r["n"], 今越え=r["beyond"], 終値だけで割れ=r["thr"], 端より前=r["before2"], 残す=r["keep"], 外す=r["drop"], 入る向きと逆の傾き=r["down"], 一番端が2つ目=r["last"], 支えが逆の傾きだけ=r["onlydown"])); return every
a = go("受け取った作り(micro 0.7)"); b = go("micro 0.5"); c = go("抜けた山谷を少しでも数えない(M042の説明文)", strict=True); go("幅 ATR×0.4(7ac46e7 の時)", mult=.4); go("M042 の時(重み2・micro0.5・ATR×0.4)", need=2., micro=.5, mult=.4)
print("   micro 0.7 と 0.5 で線が全部同じか", a == b, "| 線を少しも抜けさせないと変わる場面", sum(x != y for x, y in zip(a, c)))
from itertools import product
print("   重みの組で 1.5 以上かが 0.7 と 0.5 で違う組", [(s, k) for s, k in product(range(6), range(12)) if (s + .7 * k >= 1.5) != (s + .5 * k >= 1.5)])

print("[3] 8項目の表"); E8 = pd.read_csv(R.STUDY / "tables/grounds_eight5.csv", encoding="utf-8-sig"); hn = dict(hi_up_entry="入る足の1つ上だけ", hi_up_pair="組の上の足の1つ上だけ", hi_D="日足だけ", hi_WD="週足と日足"); wn = {"wall_r1_atrE": "入る足の ATR(線+1円)", "wall_line_atrD": "日足の ATR(線だけ)"}; kn = dict(keep="割れた線を残す", drop="割れた線を外す")
def table_check(d, frame, tag):
    z = E8[E8.frame == frame].set_index(["higher", "wall", "line_period", "broken_line", "indicator", "n"]).sort_index(); n = bad = 0
    for h, w, p, k in product(hn, wn, PER, kn):
        v = items5(d, h, w, f"line_{p}_{k}")
        for nm, q in (("入れる(5項目)", v), ("入れない(4項目)", v.iloc[:, :4])):
            A, X = (q == 1).sum(axis=1), (q == -1).sum(axis=1)
            for i in range(q.shape[1] + 1): r = z.loc[(hn[h], wn[w], p, kn[k], nm, i)]; n += 1; bad += [int((A == i).sum()), int((X == i).sum()), opp(d[A >= i]), opp(d[X <= i])] != [int(r.agree_entries), int(r.disagree_entries), int(r.agree_at_least_opportunities), int(r.disagree_at_most_opportunities)]
    print("  ", tag, "表の行", n, "違う", bad)
table_check(t, "大: 4時間足→15分足", "大4h(自分の列)"); g = pd.concat([pd.read_pickle(p) for p in sorted(Path(G).glob("ground_15m1m*.pkl"))], ignore_index=True); table_check(g, "小: 15分足→1分足(旗・三角も)", "15分→1分(study の列 6420行。300行は自分の列と一致)")
for nm, d in (("大4h", t), ("15分→1分 300", m1)):
    w = d.dir_W_now == "不明"; v = items5(d, "hi_D", "wall_r1_atrE", "line_60_keep"); print("  ", nm, "週が不明", int(w.sum()), "その時 週足と日足が賛成", int((w & (d.hi_WD == 1)).sum()), "上位足方向が賛成", int((w & (d["item_上位足方向"] == 1)).sum()), "反対", int((w & (d.hi_WD == -1)).sum()), "| 5項目の相関の最大", v.corr().where(~np.eye(5, dtype=bool)).abs().max().round(2).to_dict()); print("     日足の向きと1つ上(4時間なら1時間)の相関", round(float(d.hi_D.corr(d.hi_up_entry)), 2), "| 上の足の1つ上=日足か", bool((d.hi_up_pair == d.hi_D).all()))
print("   入る条件に足の形が入っている物: 方法・入り方ごとのローソク足反応(賛成/不明/反対)"); print(pd.crosstab([t.method, t.etype], t["item_ローソク足反応"]).to_string())
print("   15分→1分(全部)"); print(pd.crosstab([g.method, g.etype], g["item_ローソク足反応"]).to_string())
v = items5(t, "hi_D", "wall_r1_atrE", "line_60_keep"); print("   サポレジ賛成のうち 転換の線だけ", int(((v.サポレジ == 1) & (t.ln60_htf_sup_keep + t.ln60_ltf_sup_keep == 0)).sum()), "斜めだけ", int(((v.サポレジ == 1) & (t.axis_c == 0)).sum()), "/", int((v.サポレジ == 1).sum()))
