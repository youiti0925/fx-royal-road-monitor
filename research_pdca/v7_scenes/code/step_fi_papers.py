"""実験。観測専用 / READY通知不可 / 売買未使用。手順FI: K02・K20・K22・K44・K49・K50 の紙(資料の「確かめ方」が求める一覧・区分)。
勝ち負けは読まない。数える行 = step_dw7_main の主・重ね。列は step_ck_plan3.csv の「元の表・列」と同じ物。
python -B code/step_fi_papers.py  (つないだ後も同じ命令。step_ck_items3 があれば K49・K50 を読む)"""
import csv, re
from pathlib import Path
import numpy as np
import pandas as pd
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"; P = HERE.parent; OK, NG = "○", "×"
rd = lambda f, base=TAB: pd.read_csv(base / f, comment="#", dtype=str, keep_default_na=False)
def byid(f): return rd(f).set_index("id")
def out(name, X): (TAB / name).write_text("# 実験。観測専用。手順FI。作り方 code/step_fi_papers.py。勝ち負けは読まない。\n" + X.to_csv(index=False))
def cnt(s): return "・".join(f"{k or '空'} {v:,}" for k, v in pd.Series(list(s)).value_counts().items()) or "無し"


PLAN = rd("step_ck_plan3.csv"); BASE = PLAN[PLAN.項目 == "土台"].元の表.iat[0]
M = byid(f"{BASE}.csv.gz"); M = M[M.組_合わせ.isin(["主", "重ね"])]
IDS = list(M.index); TRI = M.形 != "e2"
CACHE = {}


def table(name):
    name = BASE if name == "@土台" else name
    if name not in CACHE:
        f = TAB / f"{name}.csv.gz"; f = f if f.exists() else TAB / f"{name}.csv"
        CACHE[name] = byid(f.name) if f.exists() else None
    return CACHE[name]


def column(item):
    """step_ck_plan3 の「答え」の元の表・列を形ごとに読む。無い行は「未」。"""
    v = pd.Series("未", index=IDS)
    for r in PLAN[(PLAN.項目 == item) & (PLAN.種類 == "答え")].itertuples():
        ids = M.index[M.形 == r.形]
        for name in r.元の表.split("+"):
            X = table(name)
            if X is None or r.列 not in X: continue
            got = ids.intersection(X.index); got = got[X.loc[got, r.列] != ""]
            v.loc[got] = X.loc[got, r.列]
    return v


J = table("step_ck_items3")
text = []; say = text.append

# ---------------- 1. 資料の文 ----------------
NEED = dict(K02="予定表のファイル名・出どころ・最初と最後の日・覆っていない期間と、そこに入る場面の数。覆っていない場面を ○ に数えていないか",
            K20="場面ごとの、所有者の決まりだけで引ける線の本数と最後の決まりの本数。線が減った場面の一覧と理由の区分",
            K22="引いている線の種類と引いていない種類の一覧、種類ごとの行の数、斜めの線が見える見本の絵",
            K44="指標を全部切った時に、入る足・値段・損切り・利確・向き・主/重ねが変わった行の数(0 が満たす)",
            K49="1 行ごとの 5 軸の数の列。2 以下・3-4・5 を分けて数える。3 つの根拠の数と横に並べ、混ぜない",
            K50="1 行ごとの 6 つの問の ○× の列。問 1・2・3・5・6 に × がある行の数。問 4 は列だけで止めない")
core = {r["id"]: r for r in csv.DictReader(open(P / "materials/CORE.csv"))}
audit = rd("clause_audit_by_designer.csv")
out("step_fi_core.csv", pd.DataFrame([dict(項目=k, 資料の文=core[k]["requirement"], 確かめ方=core[k]["check"], 何を出せば満たすか=NEED[k],
                                           設計の決め=" / ".join(audit[audit.項目.str.contains(k)].決め)) for k in NEED]))
say("# 手順FI: 6 項目の紙(実験。観測専用。勝ち負けは読んでいない)")
say(f"数える行 = {BASE} の主・重ね {len(M):,} 行(線の場面 {int((~TRI).sum()):,}・三角 {int(TRI.sum()):,})。作り直し: `python -B code/step_fi_papers.py`。資料の文と右の 1 行は `tables/step_fi_core.csv`。")

# ---------------- K02 ----------------
A, B = pd.Timestamp("2022-02-11"), pd.Timestamp("2024-01-31"); days = pd.date_range(A, B)
def cut(x, col): return x[x[col].str[:10] <= "2024-01-31"]
files = [("指標の予定", "funda_data/data/k02_k03_events.csv"), ("発言の記録(前の回。FED・BOJ・MOF)", "official_remarks/data/remarks.csv"),
         ("発言の記録(追加1)", "v7_scenes/tables/step_bg_remarks.csv"), ("発言の記録(追加2)", "v7_scenes/tables/step_bg2_remarks.csv")]
k02 = []
for what, f in files:
    x = cut(rd(f, P), "date_local"); src = cnt(x.source) if "source" in x else cnt(x.org)
    k02.append(dict(何=what, ファイル=f"research_pdca/{f}", 最初の日=x.date_local.min(), 最後の日=x.date_local.max(), 件数=len(x), 出どころか組織=src))
ev = cut(rd("funda_data/data/k02_k03_events.csv", P), "date_local")
for t, g in ev.groupby("type"):
    k02.append(dict(何=f"予定の種類 {t}", ファイル="", 最初の日=g.date_local.min(), 最後の日=g.date_local.max(), 件数=len(g), 出どころか組織=cnt(g.source)[:200]))
cov = rd("step_bg2_coverage.csv"); ans = column("K02"); date = M.入る時刻_utc.str[:10]
for org in ("FED", "BOJ", "MOF"):
    have = pd.Series(False, index=days)
    if org != "MOF": have["2022-09-01":"2023-02-28"] = True                    # 前の回の記録の期間(v7_guard/code/d05_06.py の FIRST・LAST)
    for r in cov[(cov.org == org) & (cov.state == "集めた")].itertuples(): have[r[2]:r.to] = True
    gap = set(have.index[~have].strftime("%Y-%m-%d")); hit = date.isin(gap)
    k02.append(dict(何=f"{org} の発言で覆っていない日", ファイル="research_pdca/v7_scenes/tables/step_bg2_coverage.csv", 最初の日=min(gap, default=""), 最後の日=max(gap, default=""),
                    件数=len(gap), 出どころか組織=f"その日に入る数える行 {int(hit.sum())}、うち K02=○ {int((ans[hit] == OK).sum())}"))
out("step_fi_k02.csv", pd.DataFrame(k02))
say("\n## K02 予定表")
for r in k02[:4]: say(f"- {r['何']}: {r['ファイル']}、{r['最初の日']}〜{r['最後の日']}、{r['件数']:,} 件。")
for r in k02[-3:]: say(f"- {r['何']}: {r['件数']} 日。{r['出どころか組織']}。")
say(f"- 集めていない物: ECB・BOE の要人発言、地区連銀総裁、FOMC 議事要旨、日銀の理事の講演、国会答弁ほか(d05_06.py の NOT_COVERED)。K02 の答え: {cnt(ans)}。予定の種類ごとの日付は `tables/step_fi_k02.csv`。")

# ---------------- K20 ----------------
fc = byid("step_fc_cols.csv.gz"); two = byid("step_fi2_k20.csv.gz"); k20 = column("K20")
NUM = ["そばでない線も含む全部", "所有者の決まりだけの本数", "消えた_ア", "消えた_イ", "消えた_両方", "消えた_端の後", "消えた本数", "最後の本数"]
K = pd.DataFrame([dict(id=i, 形=M.at[i, "形"], K20=k20[i], **{c: two.at[i, c] for c in NUM}, 本数から作り直したK20_need=two.at[i, "本数から作り直したK20_need"],
                       K20_k28=fc.at[i, "K20_k28"] if i in fc.index else "未") for i in IDS])
out("step_fi_k20.csv", K); n = K[NUM].astype(int); diff = (K.K20 != "未") & (K.K20 != K.本数から作り直したK20_need)
say("\n## K20 消えた線")
say(f"- K20 の答え: {cnt(k20)}。本数から作り直すと {cnt(K.本数から作り直したK20_need)}。答えのある行で違い {int(diff.sum())}。")
say(f"- 所有者の決まりだけで引ける線(そば = 5分足ATR×2、まだ抜けていない): {int(n.所有者の決まりだけの本数.sum()):,} 本({int((n.所有者の決まりだけの本数 > 0).sum()):,} 行)。追加の決まりで消えた {int(n.消えた本数.sum()):,} 本({int((n.消えた本数 > 0).sum()):,} 行)。最後の本数 {int(n.最後の本数.sum()):,} 本({int((n.最後の本数 > 0).sum()):,} 行)。")
say(f"- 消えた理由(本数): ア=終値の割れ {int(n.消えた_ア.sum())}・イ=触れの間隔 {int(n.消えた_イ.sum())}・両方 {int(n.消えた_両方.sum())}・端の後だけ浅い割れ {int(n.消えた_端の後.sum())}。")
say("- 1 場面ずつの本数と消えた理由は `tables/step_fi_k20.csv`。消えた線の見本の絵: `docs/research/v7_scenes/step_dq/DQ2_K20_BL0017.png`・`BL0309`・`X0977`・`X3982`。")

# ---------------- K22 ----------------
det = byid("step_dl2_detail.csv.gz"); cy = byid("step_cy_trades.csv.gz"); k22 = column("K22")
why = rd("step_ck_reasons.csv.gz"); why = why[why["item"] == "K22"].set_index("id").numbers
kind_name = {"1": "斜めの線", "2": "首の線(二つの山・底)", "3": "首の線(三尊)", "4": "水平の線"}
rows = []
for i in IDS:
    m = re.search(r"場面の線の種類=(\d)", why.get(i, "")); n = re.search(r"2以内=(○|×)", why.get(i, ""))
    kind = "三角の線" if TRI[i] else kind_name.get(m[1], "未") if m else "未"
    d = det.loc[i] if i in det.index else None
    g = lambda c: "未" if d is None or d.get(c, "") == "" else d[c]
    how = "×(斜めの線なし)" if k22[i] == NG else "未" if k22[i] != OK else "線の時(場面の線が斜め)" if kind in ("斜めの線", "三角の線") else "帯の時(場面の線は水平か首で、斜めが2ATR以内)"
    rows.append(dict(id=i, 形=M.at[i, "形"], K22=k22[i], 場面の線の種類=kind, 斜めの使われ方=how, 斜め_近い=g("K22_斜めの線_近い"), 水平_近い=g("K22_水平の線_近い"), 首_近い=g("K22_首の線_近い")))
T = pd.DataFrame(rows); out("step_fi_k22.csv", T)
say("\n## K22 線の種類")
say("- 引く: 水平の線、斜めの線(5分〜4時間)、首の線、型の 2 本の線、役割が変わった線と帯、4時間足・日足の水平の線。引かない: 日足の斜め線、平行線(チャネル)(`notes/K22_SEN_ICHIRAN.md`)。")
say(f"- 場面の線の種類: {cnt(T.場面の線の種類)}。")
say(f"- 斜めの線の使われ方: {cnt(T.斜めの使われ方)}。")
say(f"- 近くにある行(5分足ATR×2。内訳の表 DL2): 斜め {int((T.斜め_近い == OK).sum()):,}・水平 {int((T.水平_近い == OK).sum()):,}・首 {int((T.首_近い == OK).sum()):,}。内訳が無い行 {int((T.斜め_近い == '未').sum())}。見本の絵はこの紙では作っていない。")
# 4 行の食い違い
main = [i for i in IDS if M.at[i, "組_合わせ"] == "主" and not i.endswith("_cf") and i in cy.index]
old = byid("step_dw5_main.csv.gz"); main5 = [i for i in old.index if old.at[i, "組_合わせ"] == "主" and not i.endswith("_cf") and i in cy.index]
ck = byid("step_ck_items.csv.gz")
diff = []; nb = lambda ids: sum(cy.at[i, "K22_by"] != "" for i in ids); no = lambda ids: sum(ck.at[i, "K22"] == OK for i in ids)
for i in main5:
    by, a = cy.at[i, "K22_by"], ck.at[i, "K22"]
    if (by != "") == (a == OK): continue
    own = re.search(r"2以内=(○|×)、場面の線の種類=(\d)、三角と同じ組=(\w+)", why.get(i, ""))
    formula = OK if own and (own[2] == "1" or own[3] == "True" or own[1] == OK) else NG
    diff.append(dict(id=i, 古い列K22_by=by, 主の答えK22=a, 入る時刻の斜め2ATR以内=own[1] if own else "", 場面の線の種類=own[2] if own else "", 主の式で作り直し=formula,
                     原因="古い列は○の印があるが、入る時刻では斜めが2ATRより遠い" if by else "古い列は印が無いが、入る時刻では斜めが2ATR以内"))
D = pd.DataFrame(diff); out("step_fi_k22_diff.csv", D)
a_, b_ = int((D.古い列K22_by != "").sum()), int((D.古い列K22_by == "").sum())
say(f"- 「4 行合わない」の原因: 印(step_cy_trades の K22_by)は前の時刻で付けた古い列、○ は入る時刻の式(step_ck_build.py 168)。主の線で食い違いは 4 行ではなく {len(D)} 行(印あり×が {a_}、印なし○が {b_})。差し引き {nb(main5)}−{no(main5)}={nb(main5) - no(main5)}。主の式で作り直すと主の答えと違う行 {int((D.主の式で作り直し != D.主の答えK22).sum())}。直すのは私の数え方(K22_by を使わない)。1 行ずつは `tables/step_fi_k22_diff.csv`。")

# ---------------- K44 ----------------
x = pd.concat([rd("step_do_k44.csv.gz"), rd("step_do_k44b.csv.gz")]); F2 = byid("step_fi2_k44.csv.gz")
Z = F2.reindex(IDS).fillna("未").reset_index(); out("step_fi_k44.csv", Z[["id", "形", "作り方", "今の表と違う列"]])
say("\n## K44 指標を切る")
say(f"- 指標(平均線・RSI・MACD・ボリンジャー)を呼んだら止まる形で作った入る足・入る値段・損切り・利確・向きを、今の表({BASE})と比べた行 {int((Z.今の表と違う列 != '未').sum()):,}/{len(Z):,}、違う行 {int((~Z.今の表と違う列.isin(['未', '無し'])).sum())}。指標の呼び出し 0。")
say(f"- 作り方の内訳: {cnt(Z.作り方)}。主/重ね の付け直し(前の土台の表)は {int((x.kind == '主/重ね').sum()):,} 行で違う列がある行 {int(((x.kind == '主/重ね') & (x.違う列 != '')).sum())}。今の表の 2,892 行も指標を止めて当て直し、主/重ね が違う行 0(`python -B code/step_fi2_k44.py group`)。K44 の答え: {cnt(column('K44'))}。")

# ---------------- K49・K50 ----------------
rows = []; say("\n## K49 5 軸・K50 6 つの問")
for item in ("K49", "K50"):
    for g, ids in (("線の場面", M.index[~TRI]), ("三角", M.index[TRI])):
        if J is None or item not in J: rows.append(dict(項目=item, 組=g, 何="答え", 数="つないだ後")); continue
        have = ids.intersection(J.index); rows.append(dict(項目=item, 組=g, 何="答え", 数=cnt(J.loc[have, item]) + (f"・未 {len(ids) - len(have)}" if len(ids) > len(have) else "")))
        col = next((c for c in (f"{item}_why", f"{item}_理由") if c in J), None)
        t = J.loc[have, col] if col else pd.Series(dtype=str)
        if not col: rows.append(dict(項目=item, 組=g, 何="内訳", 数="理由の列が無い(未)")); continue
        if item == "K49": rows.append(dict(項目=item, 組=g, 何="○の軸の数", 数=cnt(t.str.extract(r"○の軸 (\d)/5")[0].fillna("未"))))
        else:
            for n in range(1, 7): rows.append(dict(項目=item, 組=g, 何=f"問{n}", 数=cnt(t.str.extract(rf"問{n}=([○×]|分からない|まだ)")[0].fillna("未"))))
            rows.append(dict(項目=item, 組=g, 何="問1・2・3・5・6 に×がある行", 数=str(int(t.str.contains(r"問[12356]=×").sum()))))
for g, ids in (("線の場面", M.index[~TRI]), ("三角", M.index[TRI])):
    rows.append(dict(項目="K50", 組=g, 何="問4(計算した列 step_fc_cols)", 数=cnt(fc.reindex(ids).問4.fillna("未"))))
Q = pd.DataFrame(rows); out("step_fi_k49k50.csv", Q)
for r in Q.itertuples(): say(f"- {r.項目} {r.組} {r.何}: {r.数}")

say("\n## 資料の文と今の決めの違い(報告)")
say("- K50 の確かめ方は「問 1・2・3・5・6 に × がある行は 0」。今は止めずに数を出す(M524)。K49 の「2 以下は 0 か別に報告」は、別に数える形。")
(HERE / "notes/step_fi_papers.md").write_text("\n".join(text) + "\n")
print("\n".join(text))
