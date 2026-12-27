"""斜めの線の読み方、反対の内訳、重なり、残る数。自分の列(compare.py が作業フォルダに置いた物)だけを使う。使い方: python count.py 作業フォルダ studyの列"""
from mine import *
from itertools import combinations
TMP, G = sys.argv[1:3]; W = World(TMP); t = pd.read_pickle(Path(TMP) / "my_大4h.pkl"); t.columns = [c[3:] if c.startswith("my_") else c for c in t.columns]; t = t.loc[:, ~t.columns.duplicated(keep="last")]
WK, DY = 177, 873; opp = lambda d: len(d[["side", "opp"]].drop_duplicates()); say = lambda n, d: print(f"  {n}: 入り {len(d)} 機会 {opp(d)} 週 {opp(d) / WK:.2f}")
print("[0] study の表と自分の数"); rules = pd.read_csv(R.STUDY / "tables/grounds_rules.csv", encoding="utf-8-sig"); z = rules[rules.frame.str.startswith("大: 4時間")].set_index("rule")
mine = {"8項目に反対が1つでもある": t.e_disagree > 0, "8項目に反対が1つでもある(壁の ATR は日足)": t.e_D_disagree > 0, "6つの質問(1・2・3・5・6)に いいえ がある": t.six_block == 1, "5軸が2以下": t.five <= 2, "3軸が1以下": t["axes"] <= 1, "3軸が2以下(=トリプルだけ残す)": t["axes"] <= 2,
        "支える斜めの線が無い(どちらの足も)": (t.slant_htf + t.slant_ltf) == 0, "手前の壁が 日足の ATR×3 以内(線とキリ番1円)": t.wall_r1_atrD == 1, "手前の壁が 日足の ATR×3 以内(日足・週足の線だけ)": t.wall_line_atrD == 1, "2本の線が狭まる中(どちらかの足)": (t.converging_htf + t.converging_ltf) > 0,
        "軸A: 押しが大きい波の 50〜61.8% に無い": t.axis_a == 0, "軸C: 転換の線が重ならない(上の足 ATR×0.5)": t.axis_c == 0}
for k, b in mine.items(): d = t[~b]; print(f"  {k}: 自分 {len(d)}/{opp(d)} 表 {z.entries[k]}/{z.opportunities[k]}", "一致" if (len(d), opp(d)) == (z.entries[k], z.opportunities[k]) else "違う")
for n in (5, 6): say(f"賛成{n}以上", t[t.e_agree >= n])
P = pd.read_pickle(Path(G) / "ground_大4h.pkl"); E = pd.read_csv(R.STUDY / "tables/grounds_entries.csv", encoding="utf-8-sig"); print("  grounds_entries.csv の行", E.groupby("frame").size().to_dict())

print("\n[1] 4時間足の支える線: 読み方を変えた時(入りの線が引けた数・越えられた数・支える数)")
def cands(x, period=250, tol=.3):
    s = 1 if x.side == "long" else -1; n = int(np.searchsorted(W.F["H4"].end, W.F["M15"].end[int(x.i)], side="right")); return s, n, s * x.entry, W.lines(s, "H4", n, 1, period, tol) or []
def closes_through(s, n, q, start):
    b = W.V[s, "H4"]; z = np.arange(start + 1, n); return int(np.sum(b.c[z] < q["ya"] + q["g"] * (z - q["a"])))
al = lambda q: len(q["mid"]) + len(q["late"]) >= 2
mid = lambda q: len(q["mid"]) >= 2
good = lambda q: q["good"] >= 2
def read(name, ok, top=1, period=250, tol=.3, live=False):
    have = cross = 0; sup = []
    for x in t.itertuples():
        s, n, en, c = cands(x, period, tol); c = [q for q in c if ok(q) and not (live and (q["now"] > en or closes_through(s, n, q, q["a"])))]; c = sorted(c, key=lambda q: (-abs(q["g"]), q["b"]))[:top]
        have += bool(c); y = any(q["now"] <= en for q in c); cross += bool(c) and not y; sup.append(y)
    d = t[sup]; print(f"  {name}: 線がある {have} / 越えられた {cross} ({cross / max(have, 1):.0%}) / 支える {len(d)}(機会 {opp(d)} 週 {opp(d) / WK:.2f})"); return sup
s0 = read("今の作り(間の外のタッチも数える・一番急な1本)", al); assert (np.array(s0) == t.slant_htf.values).all()
read("タッチは2つの端の間だけ", mid); read("端の間だけ + 急な順に3本まで(M047)", mid, 3); read("今の作り + 急な順に2本まで(M042の4)", al, 2); read("今の作り + 急な順に3本まで(M047)", al, 3)
read("線の外へ出た谷はタッチにしない(M042の2)", good); read("外の谷は数えない + 3本まで + 幅ATR×0.6(M042・M047・M048)", good, 3, 250, .6); read("幅 ATR×0.6 だけ(M048)", al, 1, 250, .6)
for p in (60, 120, 180): read(f"期間を{p}本にする", al, 1, p)
read("期間60本 + 外の谷は数えない + 3本 + 幅0.6", good, 3, 60, .6); read("終値が一度も割っていない線の中で一番急な1本", al, live=True); read("同じ、タッチは端の間だけ", mid, live=True); read("同じ、期間60本", al, 1, 60, live=True)
k = dict(all=0, before=0, after=0, never=0, gentle=0, alive=0, twoend=0); ages = []
for x in t.itertuples():
    s, n, en, c = cands(x); c = [q for q in c if al(q)]
    if not c: continue
    q = sorted(c, key=lambda q: (-abs(q["g"]), q["b"]))[0]; k["twoend"] += len(q["mid"]) < 2
    if q["now"] <= en: continue
    k["all"] += 1; b = W.V[s, "H4"]; y = lambda i: q["ya"] + q["g"] * (i - q["a"]); bf = any(b.c[i] < y(i) for i in range(q["a"] + 1, q["b"])); k["before"] += bf; af = next((i for i in range(q["b"] + 1, n) if b.c[i] < y(i)), None); k["after"] += af is not None and not bf; k["never"] += af is None and not bf
    k["gentle"] += any(v["now"] <= en for v in c); k["alive"] += any(v["now"] <= en and not closes_through(s, n, v, v["a"]) for v in c)
    if af is not None: ages.append(n - 1 - af)
print("  越えられた線", k["all"], "| 2つ目の端より前に終値が割っていた", k["before"], "| 端の後で初めて割った", k["after"], "| 終値では割っていない(判断の足の値だけ下)", k["never"], "| 緩い線が支える", k["gentle"], "| うち終値が一度も割っていない線", k["alive"], "| 残した線で端の間のタッチが2回無い物", k["twoend"], "| 割れてからの4時間足の本数 中央", np.median(ages))
ch = same_ = still = dead = 0
for x in t.itertuples():
    s, n, en, c = cands(x); f = lambda ok: next(iter(sorted([q for q in c if ok(q)], key=lambda q: (-abs(q["g"]), q["b"]))), None); u, v = f(al), f(mid)
    if u: ch += v is None or v["b"] != u["b"]; same_ += v is not None and v["b"] == u["b"]
    if u and u["now"] <= en: still += 1; dead += closes_through(s, n, u, u["a"]) > 0
print("  端の間だけ数えると残る線が変わる(無くなるも含む)", ch, "同じ", same_, "| 今支えている線", still, "うち終値が一度は割った線", dead, "| 支える線(どちらかの足)", int(((t.slant_htf + t.slant_ltf) > 0).sum()), "うち実体を横切る", int((((t.slant_htf == 1) & (t.slant_htf_body == 1)) | ((t.slant_ltf == 1) & (t.slant_ltf_body == 1))).sum()))
print("  K20 の数: 候補", int(t.slant_htf_rule_n.sum()), "残した", int(t.slant_htf_kept_n.sum()), "| 線が消えた場面(候補>残し)", int((t.slant_htf_rule_n > t.slant_htf_kept_n).sum()), "/", len(t))

print("\n[2] 反対の内訳"); I = [c for c in t if c.startswith("item_") and not c.startswith("item_D")]; N = (t[I] == -1); D = N.sum(axis=1)
for c in I: print("  ", c[5:], "反対", int(N[c].sum()), "これだけが反対", int((N[c] & (D == 1)).sum()), "これを除いた時に反対が無くなり残る数", int((N.drop(columns=c).sum(axis=1) == 0).sum()), "| 賛成", int((t[c] == 1).sum()), "不明", int((t[c] == 0).sum()))
for n in (2, 3):
    best = max(combinations(I, n), key=lambda c: int((N.drop(columns=list(c)).sum(axis=1) == 0).sum())); print("   外すと一番多く残る", n, "項目", [b[5:] for b in best], int((N.drop(columns=list(best)).sum(axis=1) == 0).sum()))
s = np.where(t.side == "long", 1, -1); A = {k: (t[f"dir_{k}_now"] == np.where(s > 0, "下", "上")) for k in ("W", "D", "H4", "H1", "ltf")}; print("   上位足方向の反対の元", {k: int(v.sum()) for k, v in A.items()}, "1時間足だけ", int((A["H1"] & ~A["D"] & ~A["W"]).sum()), "週だけ", int((A["W"] & ~A["D"] & ~A["H1"]).sum()), "日だけ", int((A["D"] & ~A["W"] & ~A["H1"]).sum()))
print("   1時間を外すと反対", int((A["W"] | A["D"]).sum()), "| 15分足が逆", int(A["ltf"].sum()))
print("   サポレジの反対の元: 日・週の線", int((t.wall_line_atrE == 1).sum()), "1円のキリ番だけ", int(((t.wall_r1_atrE == 1) & (t.wall_line_atrE == 0)).sum()), "| 日足の ATR では 線", int((t.wall_line_atrD == 1).sum()), "キリ番だけ", int(((t.wall_r1_atrD == 1) & (t.wall_line_atrD == 0)).sum()), "| 日足 ATR×3 の中央(円)", round(3 * t.atr_d.median(), 2))
print("   インジ: MA 逆", int((t.ind_ma == -1).sum()), "MACD 逆", int((t.ind_osc == -1).sum()), "MACD 0", int((t.ind_osc == 0).sum()))
print("   いつも同じ値の列", [c for c in I + ["q1_trend", "q2_line", "q3_agree", "q5_action", "q6_stop", "five_dow", "five_line", "five_ma", "five_osc", "five_action"] if t[c].nunique() == 1])
same = lambda a, b: f"{float((a == b).mean()):.0%}"
print("   同じ物か: q2=five_line", same(t.q2_line, t.five_line), "q4=five_ma", same(t.q4_indicator, t.five_ma), "five_action=ローソク賛成", same(t.five_action, (t["item_ローソク足反応"] == 1).astype(int)), "チャートパターン=軸B", same(t["item_チャートパターン"], t.axis_b), "q5のうち転換の線だけで はい", int(((t.q5_action == 1) & (t.five_action == 0)).sum()))
L15 = np.where(t.dir_ltf_now == np.where(s > 0, "上", "下"), 1, -1); q = pd.DataFrame({c[5:]: t[c] for c in I if t[c].nunique() > 1} | dict(q3=t.q3_agree, ma=t.ind_ma, osc=t.ind_osc, h1=np.where(A["H1"], -1, 1), dayweek=np.where(A["D"] | A["W"], -1, 1))); print(q.corr().round(2).to_string())
print("   6つの質問: いいえ", {c: (int((t[c] == 0).sum()), int(((t[c] == 0) & (t[[z for z in ("q1_trend", "q2_line", "q3_agree", "q5_action", "q6_stop") if z != c]] == 1).all(axis=1)).sum())) for c in ("q2_line", "q3_agree", "q5_action")}, "(数, それだけが いいえ)", "q2だけの線の種類 転換", int(t.axis_c.sum()), "斜め", int(((t.slant_htf + t.slant_ltf) > 0).sum()), "q2とq5 の両方 はい がどちらも転換の線", int(((t.axis_c == 1) & (t.slant_htf + t.slant_ltf == 0) & (t.five_action == 0)).sum()))

print("\n[3] 3つの条件を重ねた数(記録だけ)"); end = (t.bottom_above_low == 0) & (t.axis_b == 1); line = ~((t.slant_htf_value.notna()) & (t.slant_htf == 0)); line2 = line & ~((t.slant_ltf_value.notna()) & (t.slant_ltf == 0))
dirs = {"週・日・4時間・1時間に逆が無い": ~(A["W"] | A["D"] | A["H1"]), "週・日に逆が無い": ~(A["W"] | A["D"]), "日足に逆が無い": ~A["D"], "4時間足が HH+HL": t.htf_struct_side == 1, "逆が無く、4時間足が HH+HL": ~(A["W"] | A["D"] | A["H1"]) & (t.htf_struct_side == 1)}
say("元", t); say("形がある", t[t.axis_b == 1]); say("形が押しの終わり", t[end]); say("4時間足の線が越えられていない(線なしも含む)", t[line]); say("4時間足も15分足も越えられていない", t[line2]); say("4時間足の線があって支えている", t[t.slant_htf == 1])
for n, b in dirs.items(): say(n, t[b]); say("   + 押しの終わり", t[b & end]); say("   + 押しの終わり + 4時間の線が越えられていない", t[b & end & line]); say("   + 押しの終わり + どちらの線も越えられていない", t[b & end & line2]); say("   + 押しの終わり + 4時間の線が支える", t[b & end & (t.slant_htf == 1)])

print("\n[4] フィボの波"); r = []
for x in t.itertuples():
    s = 1 if x.side == "long" else -1; H = W.V[s, "H4"]; own = int(np.sum(H.t <= W.F["M15"].t[int(x.top_i)])) - 1; lo = max(0, own - 249); w = H.l[lo:own + 1]; r.append((own - lo - int(np.argmin(w)), int(np.argmin(w)) <= 5 and lo > 0))
r = np.array(r); print("   波の長さ(4時間足) 四分位", np.percentile(r[:, 0], [25, 50, 75]), "| 始まりが250本の窓の一番端(5本以内)=本当の始まりと言えない", int(r[:, 1].sum()), "| 最後の上げで 50-61.8%", int(t.axis_a_last.sum()), "大きい波で", int(t.axis_a.sum()), "61.8%より深い", int((t.fib_big_now > .618).sum()))
print("   軸Cだけ:", int(t.axis_c.sum()), "型があり押しの終わりでない", int(((t.axis_b == 1) & (t.bottom_above_low == 1)).sum()), "| 軸が2以上で、型が押しの終わりでない", int(((t["axes"] >= 2) & (t.bottom_above_low == 1)).sum()), "/", int((t["axes"] >= 2).sum()))
print("   収束(K25): 4時間で両方の線が残る", int((t.slant_htf_kept_n == 2).sum()), "15分", int((t.slant_ltf_kept_n == 2).sum()))
near = []; 
for x in t[t.slant_htf == 1].itertuples():
    s = 1 if x.side == "long" else -1; L = W.V[s, "M15"]; near.append((L.l[int(x.low_i)] - s * x.slant_htf_value) / x.atr_htf)
near = np.array(near); print("   支える4時間の線 79件: 押しの底と線の離れ(4時間 ATR) 中央", round(float(np.median(near)), 2), "0.5以内", int((np.abs(near) <= .5).sum()), "1以内", int((np.abs(near) <= 1).sum()), "3より離れる", int((near > 3).sum()))
print("   上位足方向が賛成の73件のうち週が不明", int(((t["item_上位足方向"] == 1) & (t.dir_W_now == "不明")).sum()), "日足が不明", int(((t["item_上位足方向"] == 1) & (t.dir_D_now == "不明")).sum()), "| 日足 ATR が無い", int(t.atr_d.isna().sum()))
print("   割れ方に幅を付けて数え直す(終値が 線−幅×その時の ATR より下)")
for w in (0, .3, .5, 1.):
    r = dict(cross_before=0, cross_after=0, cross_none=0, sup_ever=0, live=0); since = []
    for x in t.itertuples():
        s, n, en, c = cands(x); c = [q for q in c if al(q)]; b = W.V[s, "H4"]
        if not c: continue
        out = lambda q: [i for i in range(q["a"] + 1, n) if b.c[i] < q["ya"] + q["g"] * (i - q["a"]) - w * b.a[i]]
        u = min(c, key=lambda q: (-abs(q["g"]), q["b"])); k = out(u); r["live"] += any(q["now"] <= en and not out(q) for q in c)
        if u["now"] <= en: r["sup_ever"] += bool(k); continue
        r["cross_before"] += bool(k) and k[0] <= u["b"]; r["cross_after"] += bool(k) and k[0] > u["b"]; r["cross_none"] += not k
        i = n - 1
        while i > u["a"] and b.c[i] < u["ya"] + u["g"] * (i - u["a"]): i -= 1
        since.append(n - 1 - i)
    print("    幅", w, "越えられた140件: 端より前に割れ", r["cross_before"], "端の後", r["cross_after"], "幅までは割れていない", r["cross_none"], "| 支える79件のうち前に割れた", r["sup_ever"], "| まだ割れていない支える線が1本でもある入り(219件中)", r["live"], "| 下に居続ける本数 中央", np.median(since))
