"""python -B tally.py CHUNKS : 入りの一覧・残り方・回数。結果(勝ち負け)は数えない。
python -B tally.py docs : tables/rules_45.csv, CONDITIONS_USED.csv, assumptions.csv だけを書き直す。"""
import sys, csv
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE / "code")); sys.path.insert(0, str(ROOT / "scripts"))
import pandas as pd                                        # noqa: E402

T = HERE / "tables"
HEAD = "# 実験。観測専用 / READY通知不可 / 売買未使用。勝ち負け・出方は計算していない(入りの本数と判定だけ)。\n"
YEARS = {"2022(2/11〜)": ("2022-02-11", "2023-01-01"), "2023": ("2023-01-01", "2024-01-01"), "2024(1月)": ("2024-01-01", "2024-02-01"),
         "全体": ("2022-02-11", "2024-02-01")}


def save(name, D):
    with open(T / name, "w", encoding="utf-8") as f:
        f.write(HEAD); pd.DataFrame(D).to_csv(f, index=False)


def span(X, col, y):
    a, z = YEARS[y]
    return X[(X[col] >= a) & (X[col] < z)]


def tables(folder):
    import v5
    A = v5.read_moments(folder); L = v5.read_lines(folder)
    L = L[L.brk_utc < "2024-02-01"]
    E = v5.entries_of(A).copy()
    E["name"] = ""
    for size, p in (("BIG", "B"), ("SMALL", "S")):
        idx = E[E["size"] == size].sort_values("time_utc").index
        E.loc[idx, "name"] = [f"{p}{i:03d}" for i in range(1, len(idx) + 1)]
    E = E.sort_values(["time_utc", "size"])

    def out_cols(X):
        ans = [c for c in X.columns if c.startswith("ans_")]
        O = X[["name", "size", "time_utc", "time_jst"]].copy()
        O["side"] = ["買い" if s > 0 else "売り" for s in X.sg]
        O["entry_strategy"] = X.strategy
        for c_ in ["line", "line_tf", "type", "kind", "entry", "stop", "stop_pips", "target", "tname", "rr", "line_pips"]: O[c_] = X[c_]
        O["triple_count"] = X.naxes; O["triple_rank"] = X.naxes.map({2: "候補", 3: "本命"}).fillna("見送り")
        O["five_count"] = X.n5; O["five_rank"] = X.n5.map({3: "候補", 4: "候補", 5: "本命"}).fillna("見送り")
        O["k23_grade"] = X.grade; O["k23_touches"] = X.touches; O["cross_24h"] = X.cross; O["k10_atr_tf"] = X.atr10_tf; O["k10_atr_pips"] = X.atr10_pips
        O["k43_depth_atr"] = X.k43_depth; O["k43_returns"] = X.k43_returns; O["signs_against"] = X.against
        for c_ in ans: O[c_[4:]] = X[c_]
        for c_ in ["PQA", "PQB", "PQC", "PQD"]: O[c_] = X[c_]
        for c_ in ["sg", "cid", "brk", "k", "visit"]: O[c_] = X[c_]
        return O
    later = []
    for _, q in E.iterrows():
        S = A[(A["size"] == q["size"]) & (A.cid == q.cid) & (A.brk == q.brk) & (A.k > q.k) & (A.strategy == "retest")]
        later.append(int(S[v5.FLAGS].all(axis=1).sum()))
    O = out_cols(E); O["later_passing_touches"] = later
    save("entries.csv", O)

    # 惜しい見送り(入りが少ない時に絵で確かめるため)。戻りの入りで、外した門が少ない順。大小を半分ずつ。
    want = max(0, 24 - len(E))
    B = A[(A.strategy == "retest") & (A.A_time == 1) & (A.A_geo == 1) & (A.A_far == 1)].copy()
    B["nfail"] = len(v5.FLAGS) - B[v5.FLAGS].sum(axis=1)
    B = B[B.nfail > 0].sort_values(["nfail", "time_utc", "size", "cid", "k"]).drop_duplicates(["sg", "time_utc"]).drop_duplicates(["cid", "brk"])
    near = []
    for size, n in (("BIG", want // 2), ("SMALL", want - want // 2)):
        near.append(B[B["size"] == size].head(n))
    N = pd.concat(near).sort_values("time_utc") if want else B.head(0)
    N = N.copy(); N["name"] = [f"M{i:03d}" for i in range(1, len(N) + 1)]
    ON = out_cols(N); ON["failed"] = [";".join(g for g in v5.FLAGS if not q[g]) for _, q in N.iterrows()]
    save("near.csv", ON)

    fun, only, freq, var, split = [], [], [], [], []
    for size in ("BIG", "SMALL"):
        for y in YEARS:
            S = span(A[A["size"] == size], "time_utc", y)
            Ls = span(L[L["size"] == size], "brk_utc", y)
            final = span(E[E["size"] == size], "time_utc", y)
            key = ["cid", "brk"]
            count = lambda X: len(X.drop_duplicates(key))
            fun.append(dict(size=size, year=y, order=0, gate="線・型", name="抜けた線と首を抜けた型(抜けた日で年分け)", remain=count(Ls), removed=0))
            prev = count(S)
            fun.append(dict(size=size, year=y, order=1, gate="入る瞬間", name="抜けの次の足、または timing v2 の合図がある(合図の日で年分け)", remain=prev, removed=count(Ls) - prev))
            ok = pd.Series(True, index=S.index)
            for n, g in enumerate(v5.FLAGS, 2):
                ok &= S[g] == 1; now = count(S[ok])
                fun.append(dict(size=size, year=y, order=n, gate=g, name=v5.NAME[g], remain=now, removed=prev - now)); prev = now
            fun.append(dict(size=size, year=y, order=len(v5.FLAGS) + 2, gate="同じ分は1回", name="同じ向き同じ分の重なりを除く(AI)", remain=len(final), removed=prev - len(final)))
            a, z = map(pd.Timestamp, YEARS[y])
            weeks, days = (z - a).days / 7, len(pd.bdate_range(a, z - pd.Timedelta("1D")))
            freq.append(dict(size=size, year=y, entries=len(final), breakout=int((final.strategy == "breakout").sum()), retest=int((final.strategy == "retest").sum()),
                             per_week=round(len(final) / weeks, 3), per_day=round(len(final) / days, 3), target="週1回ほど" if size == "BIG" else "1日数回"))
            base = S[(S.A_time == 1) & (S.A_geo == 1) & (S.A_far == 1)]
            for g in v5.FLAGS:
                Bg = S if g.startswith("A_") else base
                if g == "K27": Bg = Bg[Bg.strategy == "breakout"]
                if g in ("K43", "K24"): Bg = Bg[Bg.strategy == "retest"]
                pct = round(100 * float((Bg[g] == 0).mean()), 1) if len(Bg) else None
                without = span(v5.entries_of(A[A["size"] == size], drop=g), "time_utc", y)
                only.append(dict(size=size, year=y, gate=g, name=v5.NAME[g], moments_checked=len(Bg), stops_alone_pct=pct, entries_now=len(final),
                                 entries_without_this_gate=len(without), more=len(without) - len(final)))
            for flag, text in v5.ALT.items():
                g = dict(K10_yen="K10", K10_h1="K10", K23_keep2="K23", K50_q2_line="K50")[flag]
                alt = span(v5.entries_of(A[A["size"] == size], subst={g: flag}), "time_utc", y)
                var.append(dict(size=size, year=y, change=flag, what=text, entries_now=len(final), entries_with_change=len(alt)))
            for t in (2, 3):
                for n5 in (3, 4, 5):
                    split.append(dict(size=size, year=y, triple=t, five=n5, entries=int(((final.naxes == t) & (final.n5 == n5)).sum())))
    mins = []
    for size in ("BIG", "SMALL"):
        X = A[(A["size"] == size) & (A.A_time == 1) & (A.A_geo == 1) & (A.A_far == 1)]
        nf = len(v5.FLAGS) - X[v5.FLAGS].sum(axis=1)
        for k_, n_ in X.assign(nf=nf).groupby(["cid", "brk"]).nf.min().value_counts().sort_index().items():
            mins.append(dict(size=size, gates_failed_at_best_moment=int(k_), lines=int(n_)))
    save("min_fail.csv", mins)
    save("funnel.csv", fun); save("only_removed.csv", only); save("frequency.csv", freq); save("variants.csv", var); save("axes.csv", split)
    F = pd.DataFrame(fun)
    print(F[F.year == "全体"].pivot(index=["order", "gate"], columns="size", values="remain").to_string())
    print(pd.DataFrame(freq).to_string(index=False))
    Od = pd.DataFrame(only); print(Od[Od.year == "全体"][["size", "gate", "stops_alone_pct", "more"]].to_string(index=False))
    Vd = pd.DataFrame(var); print(Vd[Vd.year == "全体"][["size", "change", "entries_with_change"]].to_string(index=False))
    print("entries", len(E), "near", len(N), "moments", len(A), "lines", len(L))
    print(O[["name", "time_jst", "side", "entry_strategy", "type", "stop_pips", "rr", "triple_count", "five_count", "k23_grade"]].to_string(index=False))


# ---------------- 45 項目の書類 ----------------
# (id, how_used, definition, AI assumption yes/no, status, note(理由・確かめ方), picture)
V4 = "../v4/"
ITEMS = [
 ("K01", "record", "金利差(米10年−日10年)と20日変化、FRB・日銀の直近の決定(funda_data)、通貨の強さ(前日まで)、S&P500の20日変化を入りごとに記録。関門にしない", "yes", "part", "記録して絵に出すだけで、入る・見送るに使っていない(資料は『環境として使う』)。リスクの気分は株だけ。中銀の区分はAIの読み", "gate_K03.png"),
 ("K02","record","k02_k03_events.csv(米・日・欧・英の発表、時刻あり)+v4 の表(ISM など)","yes","part","要人発言は時刻が無く前後60分で止められない(本数を数えるだけ)。欧・英の要人発言、ISMの公式日程、BLSの確かめ直しが無い","gate_K03.png"),
 ("K03","hard gate","表の発表が前後60分にあれば見送り。どれを高インパクトにするかは全部(小売・日本の指標も)","yes","in","絵で確かめた。日銀の時刻は会合終了時刻","gate_K03.png"),
 ("K05","hard gate","158円以上の買いは見送り","yes","part","強い言い回し(口先介入)は集まっていない。介入の金額は後から公表されるので判定に使わない。開発期間に158円以上が無く、止めた例を確かめられない",""),
 ("K06","hard gate","24時間の最大の下げが4時間足ATR×3以上なら全部見送り","yes","in","v4 の絵を開いて確かめた。月曜の朝は金曜の急落を見落とす",V4+"gate_K06.png"),
 ("K07","record","週足・日足・4時間足・1時間足の形と波の向きを残す","yes","in","v4 の絵を開いて確かめた",V4+"gate_K07.png"),
 ("K08","hard gate","日足と4時間足の波の向き・形のどちらも逆でないこと","yes","in","v4 の絵を開いて確かめた",V4+"gate_K08.png"),
 ("K09","hard gate","戻りの先が4時間/日足の帯・4時間波の50〜61.8%・4時間/日足の斜め線に届く(余白=4時間足ATR×0.25)","yes","in","斜め線の変更後の絵で確かめた","gate_K09.png"),
 ("K10", "hard gate", "進む先の日足/週足の山谷・直近5日の高安・キリ番(1円と50銭)がATR×3以内なら見送り。ATR: 大=1時間足、小=15分足", "yes", "in", "絵で確かめた。大きい波はほぼ全部止まる(READMEの所有者への質問)。週足・日足の山谷はAIの作り方", "gate_K10.png"),
 ("K13","definition","確定した山と谷で上昇/下降/レンジ/崩れた","yes","in","v4 の絵と gate_RANGE で確かめた","gate_RANGE.png"),
 ("K14","hard gate","大=4時間足、小=1時間足で、入る側が終値で割れていれば見送り","yes","in","v4 の絵を開いて確かめた",V4+"gate_K14.png"),
 ("K15","hard gate","段の足の波の向きが同じ+形が逆でない+形がレンジでない。さらに線は直近24時間の5分足終値が±3pipsの帯を3回以上行き来していたら使わない","yes","in","絵で確かめた(gate_RANGE, gate_RLINE)","gate_RANGE.png;gate_RLINE.png"),
 ("K17","definition","持ち主の決まりの斜め線(期間の最安値/最高値から・両端20本以上・両端除き2回タッチ)。AIの追加条件(実体が割らない)は外した","yes","in","絵で確かめた","gate_K09.png"),
 ("K18","definition","右端の後も割れていない線のうち一番急な1本","yes","in","絵で確かめた(薄い線=使わない候補)","gate_K18.png"),
 ("K20","definition","追加条件を外した。引けた本数と、両端の間を実体が割る本数を残す","no","in","絵で確かめた(割る線も消えていない)","gate_K09.png"),
 ("K22","definition","斜め線は帯(K09)・進路の邪魔(K47)・5軸のライン(K49)に使う。首の線は型の線","yes","in","絵で確かめた","gate_K09.png"),
 ("K23", "grade + hard gate", "4条件を0〜4点で記録。抜け3回以上、または止まった回数2回未満なら捨てる。止まった=帯の外から帯に触れ、6本以内に同じ側へ足のATR×1以上離れて終値。反対側へ出たら通り抜け", "yes", "part", "通り抜けは数えなくなった。ただし、もみ合いの中の小さな止まりを何回も数える所が目と合わない(M007は25回、M012は17回)", "gate_K23.png"),
 ("K24","hard gate","戻りの入りは、帯に来てから合図の足(戻りの高値を実体で超える)。抜けの入りは対象外","yes","in","絵(gate_K43, 見本)で確かめた","gate_K43.png"),
 ("K25","hard gate","直近2山・2谷の線が狭まり、その中にいれば見送り","yes","in","v4 の絵を開いて確かめた",V4+"gate_K25.png"),
 ("K27","hard gate(ブレイクの入りだけ)","ためこみ(抜ける前の12本)・上の足が同じ向き・線の近くに山谷(先の損切りの推定)","yes","part","3つ目は山谷からの推定。注文の置き場所のデータは無い","gate_K27.png"),
 ("K28","hard gate","5分足の終値が線の先0.3ATR以上+次の足の終値が先","no","in","v4 の絵を開いて確かめた",V4+"gate_K28.png"),
 ("K29", "count", "A フィボ50〜61.8・B 下の足の反転型・C レジサポ転換を別々に○×", "yes", "part", "軸Cが線の止まった回数(K23)に頼る", "gate_K36.png"),
 ("K30", "hard gate", "3つの根拠が1つ以下は見送り、2は候補、3は本命", "no", "part", "数え方(1つ以下は見送り)は絵で確かめたが、中身の軸Cが線の数え方(K23)に頼る", "M001.png"),
 ("K31","definition","段の足の波の安値→高値(下降は高値→安値)に引く。50〜61.8に戻り、線が帯から1時間足ATR×0.5以内ならA","yes","in","v4 の絵を開いて確かめた",V4+"gate_K31.png"),
 ("K33","hard gate(型)","首を実体で抜けた型だけ","no","in","v4 の絵を開いて確かめた",V4+"gate_K33.png"),
 ("K34","hard gate(二つ底/天井)","2点の差が5分足ATR×0.5以内","yes","in","v4 の絵を開いて確かめた",V4+"gate_K34.png"),
 ("K36", "definition", "抜ける前の役割で2回以上止まる(K23 の新しい数え方)・実体ATR×1の抜け・戻り", "yes", "part", "絵は合うが、2回以上の判定が線の数え方(K23)に頼る", "gate_K36.png"),
 ("K38","record + hard gate","認識: 二つ/三つ天井・底、三尊/逆三尊、レジサポ転換の戻り。型らしさ(a)高さ≧1時間足ATR (b)頭は両肩より高さの0.25以上先/2端の差は0.25以内 (c)首の線のまたぎ2回まで (d)高さ2倍以上の逆の動きの終わり","yes","part","旗・三角・ウェッジ・第2波の形は認識できない","gate_PQA.png;gate_PQB.png;gate_PQC.png;gate_PQD.png"),
 ("K39","record","型の点を絵に描く。型らしさ4条件","yes","part","前のアプリの方法は未確認。所有者の確認なし。型らしさを通っても線がもみ合いの中の型が残る","gate_PQB.png"),
 ("K40","hard gate","戻りの先の足の1本前〜合図の足の5分/15分の反転の足が、上の足の帯・フィボ帯・斜め線に重なる","yes","in","絵で確かめた","gate_K40.png"),
 ("K41","definition","ピンバー・包み足・はらみ足・大陽線/陰線・確認サイズ・長いヒゲ","yes","in","v4 の絵を開いて確かめた",V4+"gate_K41.png"),
 ("K42","hard gate","抜けから判断までに向きの実体ATR×1以上(逆の長いヒゲは不可)","yes","in","v4 の絵を開いて確かめた",V4+"gate_K42.png"),
 ("K43","hard gate(戻りの入りだけ)","線の帯まで戻って反発(合図の足)。深さATR・戻り回数は記録(資料の「理想」)","yes","in","絵で確かめた。深さ0.3〜1.0を門にしないのは設計者の読み","gate_K43.png"),
 ("K44","definition","指標は向きを決めない。見送り(K45・K48)と5軸の数だけ","yes","part","指標だけが決め手の入りが無いことを示す列が無い(入り0件)",""),
 ("K45","hard gate","指標の足(大=1時間、小=15分)がスクイーズなら見送り。RSI・MACD・ボリンジャーは状態別に読む","yes","in","絵(平均線・ボリンジャー・MACD・RSI)で確かめた","gate_K45.png"),
 ("K47","record","8項目を○×？で記録","yes","part","8項目を1つずつは絵で確かめていない。指標・金利の決め方は材料不足","gate_K48.png"),
 ("K48","hard gate","向きの5サイン(4時間足の形・1時間足の形・平均線・オシレーター・値動き)のうち、はっきり逆が2つ以上なら見送り。？は数えない","yes","in","絵で確かめた","gate_K48.png"),
 ("K49","hard gate","5軸の○が2以下は見送り、3〜4候補、5本命。3根拠の数とは別に残す","yes","in","絵で確かめた","gate_K49.png"),
 ("K50", "hard gate", "①ダウ ②線の点数2以上(支える線) ③上下一致 ⑤値動き ⑥損切り点 が全部○。④は記録", "yes", "part", "②は点数2以上に直した(いつも○ではなくなった)。点数の『3回以上』が線の数え方(K23)に頼る", "gate_K50.png"),
 ("K52","exit rule","損切り・利確は入る前に決めて表に残し動かさない。降り方: D1=入って5分足6本の間に終値が損切り幅の半分も先へ出なければ次の始値で出る / D2=一度+1Rの後、終値が直前3本の安値(高値)を割れば出る / 利確以外で出たら帯に新しく触れてから入り直し(1線3回まで)(M468)","yes","part","降り方と入り直しはこの回では動かしていない(出方は計算しない)","M001.png"),
 ("K53","exit rule","戻りの入り: 5分足の戻りの先と線の帯の外(+差+1pip)(M431)。三尊は右肩の外も。抜けの入り: 抜けた後の戻りの先・帯の端・型の端の外","yes","part","斜め線・フィボだけの入り方が無い。水平線の「実体で抜けた」は値段の逆指値にした","M001.png"),
 ("K54","definition","損切りは値段の形から置く。ATR倍や固定幅にしない","no","in","見本の絵で確かめた","M001.png"),
 ("K56","hard gate","利確÷損切りが2.0以上","no","in","見本の絵で確かめた","M001.png"),
 ("K57","exit rule","戻りの入り=抜けてから合図の足までの一番先の値。型=型の高さと直近1時間足の山谷の近い方","yes","in","見本の絵で確かめた","M001.png"),
 ("K59","record","結果の後の振り返り","no","part","結果を見ていないので未記入",""),
]
AI_EXTRA = [
 ("A_time","週明け/週末・時間の穴・差(スプレッド)3pips超は見送り(AIの関門)"),
 ("A_geo","線・型が今の波の戻りの中にある(v3の形。AIの関門)"),
 ("A_far","入る値段が線から1時間足ATR×1.0より先は入らない(AIの関門)"),
]


def core():
    with open(ROOT / "research_pdca/materials/CORE.csv", encoding="utf-8") as f:
        return {r["id"]: r for r in csv.DictReader(f)}


def docs():
    import conditions_gate
    C_ = core()
    assert [i[0] for i in ITEMS] == conditions_gate.required_ids()
    save("rules_45.csv", [dict(id=i, how_used=h, definition=d, core_requirement=C_[i]["requirement"], core_quote=C_[i]["quote"], ai_assumption=a,
                               status=st, note=n, picture=p) for i, h, d, a, st, n, p in ITEMS])
    with open(HERE / "CONDITIONS_USED.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f); w.writerow(["id", "in_reading", "note", "requirement"])
        for i, h, d, a, st, n, p in ITEMS:
            w.writerow([i, st, n, C_[i]["requirement"]])
    A = [("D01","3つの根拠は0〜3で数え、1以下は見送り。フィボは3つのうちの1つで、単独の関門にしない","K29"),
         ("D02","5軸は2以下見送り・3〜4候補・5本命。3根拠の数と混ぜない","K49"),
         ("D03","横線は点数。抜け3回以上か止まった回数2回未満だけ捨てる","K23"),
         ("D04","止まった=帯の外から触れて6本以内に同じ側へ足ATR×1以上離れる(抜け前10日。大は1時間足240本、型と15分足の線は960本)","K23"),
         ("D05","抜けの3印は抜けの入りだけ。3つ目は線の近く(ATR×0.5)の山谷からの推定","K27"),
         ("D06","戻りの深さと回数は記録だけ。関門は「帯まで戻って反発」","K43"),
         ("D07","抜けの入りには K24(帯で待つ)を当てない","K24"),
         ("D08","サインが割れた=向きの5サインのうち2つ以上がはっきり逆","K48"),
         ("D09","平均線の「はっきり逆」=逆向きに終値がSMA20の側かつSMA20の傾きも逆","K48"),
         ("D10","6問の②の支える線=入る線の点数が2以上","K50"),
         ("D11","壁のATR: 大=1時間足、小=15分足。キリ番=1円と50銭。壁=日足/週足の山谷と直近5日の高安","K10"),
         ("D12","利確(戻りの入り)=抜けてから合図の足までの一番先の値","K57"),
         ("D13","上の足がレンジ=山と谷の向きがそろわない(大=4時間足、小=1時間足)","K15"),
         ("D14","レンジの線=直近24時間の5分足終値が±3pipsの帯を3回以上行き来","K15"),
         ("D15","timing v2: 線から1時間足ATR×1.0離れた後の戻りだけ / 帯±3pips / 戻りの先の後2本以上 / 終値が戻りの高値を超え実体0.5ATR以上で足の上半分 / 抜けから3営業日 / 線が終わる=1時間足の終値が10pips逆、戻るのは1回まで / 入り直しは帯から一度出てからの新しい接触","K24"),
         ("D16","遠い=入る値段が線から1時間足ATR×1.0より先","K24"),
         ("D17","損切り=戻りの先と帯の端の外+差+1pip。三尊は右肩の外も","K53"),
         ("D18","型は値幅をもう取ったら(線から型の高さぶん進んだら)終わり","K57"),
         ("D19","型らしさ(a)高さ(首〜底/頭)≧1時間足ATR(14)×1.0","K38"),
         ("D20","型らしさ(b)三尊は頭が両肩より高さ×0.25以上先。二つ/三つ底・天井は端の差が高さ×0.25以内","K34"),
         ("D21","型らしさ(c)型の中で抜けの前に5分足終値が首の線をまたぐのは2回まで","K33"),
         ("D22","型らしさ(d)型の始まりの前(最大2日、型の端より安い足が出るまで)に高さ×2以上の逆の動き","K38"),
         ("D23","型らしさに落ちた型は、軸Bと「逆の型」にも数えない","K29"),
         ("D24","戻りの入りの反転の足(K40・値動き)=戻りの先の足の1本前から合図の足まで","K40"),
         ("D25","発表は集めた表の全部の行を高インパクトとする(小売・日本のCPI/GDP/短観も)","K03"),
         ("D26","通貨の強さは usable_from(翌日)から使う。介入の金額は判定に使わない","K05"),
         ("D27","同じ大きさ・向き・分の入りは1回。線ごとに最初の1回だけ表に出す(入り直しは出方が要るので数えない)","K52")]
    save("../assumptions.csv", [dict(id=i, what=w, kind="AI の仮定/読み(所有者の答え待ち)", core_id=k, core_quote=C_[k]["quote"]) for i, w, k in A] +
         [dict(id=i, what=w, kind="AI の仮定(資料にない関門)", core_id="", core_quote="") for i, w in AI_EXTRA] +
         [dict(id="", what="その他の数字は tables/rules_45.csv の ai_assumption=yes の行と v4 の rules_45.csv の通り", kind="", core_id="", core_quote="")])
    from collections import Counter
    n = Counter(i[4] for i in ITEMS)
    print(dict(n))


if __name__ == "__main__":
    if sys.argv[1] == "docs": docs()
    else: tables(sys.argv[1])
