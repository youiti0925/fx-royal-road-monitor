"""実験。観測専用 / READY通知不可 / 売買未使用。手順DK3: 45項目ごとに「今の答えの出どころ・数・絵で見た記録・足りない物」を並べる。勝ち負けは読まない。
python -B code/step_dk3_cover.py -> tables/step_dk3_cover.csv
数は code/step_ck_join3.py の build() をメモリの上で呼んで作る(何も書かない)。主 = step_dw5_main の 組_合わせ=主(線 e2 と三角 c_cf)。
列の決まりの文・足りない事・手順は、記録とコードを読んで AI が書いた固定の文。判定の上げ下げはしていない。"""
import csv, gzip, importlib.util, io, re, subprocess, sys
from pathlib import Path
import pandas as pd
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]; T = H / "tables"; ROOT = H.parents[1]
sp = importlib.util.spec_from_file_location("j3", H / "code/step_ck_join3.py"); J = importlib.util.module_from_spec(sp); sp.loader.exec_module(J)
P, ids, got, moved, bad = J.build(T)
M = pd.read_csv(T / "step_dw5_main.csv.gz", comment="#", dtype=str, keep_default_na=False)
main = {f: list(M[(M["組_合わせ"] == "主") & (M["形"] == f)].id) for f in ("e2", "c_cf")}
assert (len(main["e2"]), len(main["c_cf"])) == (1661, 35), {k: len(v) for k, v in main.items()}
ITEMS = list(pd.read_csv(T / "step_ck_kinds.csv").item); assert len(ITEMS) == 45
CORE = {r["id"]: r["requirement"] for r in csv.DictReader((ROOT / "research_pdca/materials/CORE.csv").open(encoding="utf-8"))}
PL = {(r["項目"], r["形"]): r for r in P if r["種類"] in ("答え", "二段")}

def count(k, f):
    v = pd.Series([got.get(k, {}).get(i, "待ち") for i in main[f]]); c = v.value_counts().to_dict()
    o = {a: c.pop(a, 0) for a in ("○", "×", "まだ", "分からない", "対象外")}
    o.update(c); return o

def show(o): return " ".join(f"{a}{n}" for a, n in o.items() if n)

# ---- 列の値が最後に変わった時刻(git のコミット時刻。線の主の行で見る)----
def git(*a): return subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, check=True).stdout
NOW = 10 ** 10; VC = {}
def versions(name):
    if name not in VC:
        p = next((q for q in (T / f"{name}.csv.gz", T / f"{name}.csv") if q.exists()), None)
        rel = str(p.relative_to(ROOT)); out = []
        rd = lambda b: pd.read_csv(io.BytesIO(gzip.decompress(b) if p.suffix == ".gz" else b), comment="#", dtype=str, keep_default_na=False)
        for line in git("log", "--reverse", "--format=%H %ct", "--", rel).decode().split("\n"):
            if line:
                h, t = line.split(); out.append((int(t), rd(git("show", f"{h}:{rel}"))))
        cur = rd(p.read_bytes())
        if not out or not cur.equals(out[-1][1]): out.append((int(p.stat().st_mtime), cur))
        VC[name] = out
    return VC[name]

def series(df, c): return df.drop_duplicates("id").set_index("id")[c]

def changed(k):
    r = PL[k, "e2"]
    if r["種類"] == "二段": return NOW
    src = r["元の表"].split("+")[0]; col = r["列"]
    if not any((T / f"{src}{x}").exists() for x in (".csv", ".csv.gz")): src = src.replace("dw6", "dw5")
    own = [(t, series(d, col)) for t, d in versions(src) if col in d]
    chain = own
    if src != "step_ck_items":
        prev = [(t, series(d, k)) for t, d in versions("step_ck_items") if k in d and t < own[0][0]]
        chain = prev + own
    if src != "step_cy_trades":
        chain = [(t, series(d, k)) for t, d in versions("step_cy_trades") if k in d and t < chain[0][0]] + chain
    ids_ = pd.Index(main["e2"]); last, before = chain[0][0], chain[0][1]
    for t, s in chain[1:]:
        x = ids_.intersection(s.index).intersection(before.index)
        if len(x) and (s[x] != before[x]).any(): last = t
        before = s
    if r["上書きの表"]: last = max(last, versions(r["上書きの表"])[0][0])
    return last

# ---- 絵を見た記録 ----
def kids(s): return [f"K{int(n):02d}" for n in re.findall(r"K(\d{2})", s)]
SETS = {"CX1": "01 02 03 05 06 07 08 09 10 13 14 15 31", "CX3": "29 30 40 41 44 45 47 48 49 50 52 53 54 56 57", "CY": "56 57", "CV": "53",
        "CX2B": "28 33 34 36 38 39 42 43", "CX2A": "17 18 20 22 23 24 25 27", "CX2T": "28 33", "CX2TF": "28 42", "EA": "29 30 36"}
SETS = {a: ["K" + x for x in b.split()] for a, b in SETS.items()}
V = ("match", "program_matches_eye", "similar_to_eye", "matches_eye", "answer_matches_eye", "variant_matches_eye", "works", "ok", "eye_match", "name_match")
looks = []
for f in sorted(T.glob("LOOK_STEP_*_BY_DESIGNER.csv")):
    name = f.name[len("LOOK_STEP_"):-len("_BY_DESIGNER.csv")]
    rows = list(csv.reader(f.open(encoding="utf-8"))); head = rows[0]
    blame = git("blame", "--line-porcelain", str(f.relative_to(ROOT))).decode() if git("ls-files", str(f.relative_to(ROOT))) else ""
    times = [int(l.split()[1]) for l in blame.split("\n") if l.startswith("committer-time ")] or [int(f.stat().st_mtime)] * len(rows)
    vcol = next((i for i, h in enumerate(head) if h in V), None)
    ncol = next((i for i, h in enumerate(head) if h in ("note", "reason", "見えた事")), len(head) - 1)
    for t, r in zip(times[1:], rows[1:]):
        pic = r[0]; base = pic.split("/")[-1]; v = r[vcol].strip() if vcol is not None and vcol < len(r) else ""
        note = r[ncol] if ncol < len(r) else ""
        if name == "DL2":                      # 三つの山・底の行は比べる列の話なので数えない。型の向きの12場面だけ K38
            if "DL2C" not in base: continue
            v = "yes" if r[2].endswith("はい") else "不明"; members = ["K38"]
        else:
            v = v if v in ("yes", "half", "no") else "不明"
            item_col = r[head.index("item")] if "item" in head else ""
            if name == "DG": continue
            if name == "CX2":
                if base.startswith("CX2_TC"): continue
                members = (["K36"] if base.startswith("CX2_BK") else ["K33"] if base.startswith("CX2_TK") else ["K25"] if ("k25v" in base or "_NG_" in base)
                           else ["K24"] if "_K24_" in base else SETS["CX2TF"] if "_TF_" in base else SETS["CX2T"] if "CX2_T_" in base
                           else SETS["CX2B"] if "CX2_B_" in base else SETS["CX2A"])
            elif name.startswith("BM3"): members = list(ITEMS)
            elif kids(base): members = kids(base)[:1]
            elif name in SETS: members = SETS[name]
            else: members = kids(item_col) or kids(note)
        ok_, other = set(), set()
        for s in re.split(r"[。;;]", note):
            g = set(kids(s))
            if g: (ok_ if "合う" in s and "合わ" not in s else other).update(g)
        for k in set(members) & set(ITEMS):
            if len(members) == 1 or v == "yes": w = v
            elif k in other: w = v
            elif k in ok_ or re.search(r"(ほか|残り)[^。]*合う", note): w = "yes"
            else: w = "不明"
            looks.append((k, pic, base, name, t, w))
L = pd.DataFrame(looks, columns=["item", "pic", "base", "set", "t", "v"]).sort_values("t", kind="stable").drop_duplicates(["item", "pic"], keep="last")

# ---- 人が書く文 ----
# item: (求めの1行, 決まり, (ア)の注(空=足の値から出している), まだ足りない事, 閉じる一番短い手順, どの列にも無い部分があるか)
NUM = "今の列の○と×の絵を3枚ずつ開いて記録する"
def q(req, rule, fixed, miss, step, nocol=False): return (req, rule, fixed, miss, step, nocol)
DL = "step_dl2_detail"
Q = {
"K01": q("金利・中銀・通貨の強さ・リスクの向きを記録して環境に使う。未収集は書く", "4つの向きのうち、入る向きの味方・逆を見る", "", "4つの内訳は step_dl_detail にあるが、つなぎ設定の内訳に無い", "内訳を設定につなぎ、" + NUM),
"K02": q("指標・要人の予定表が全期間を覆う。覆わない所は印", "予定表でその日を覆っていれば○、時刻が分からない日は分からない", "×は出ない(覆っているかの記録。止めるのはK03)", "ECB・BOEの要人発言と地区連銀総裁は集めていない(257。報告に書く)", "予定表の確かめの数(出どころ・最初と最後の日・覆わない数)を1枚にして開く"),
"K03": q("重要指標の前後60分は新しく入らない", "入る時刻が重要指標の前後60分なら×", "", "指標の一覧が資料の「重要指標」を全部含むかは分からない", "指標の種類の一覧を資料と1行ずつ照らし、" + NUM),
"K05": q("当局の強い言葉・158〜162円では円売り禁止。未収集は書き円の組に印", "介入帯か強い言葉の発表があれば円売りを×", "主の×はほぼ出ない(期間の値段が158に届かない記録)", "円の組の印は step_dl_detail にあり設定の内訳に無い。発言の文は集めていない", "内訳をつなぎ、×の行を全部開く"),
"K06": q("急落中の最初の戻りは逆張りで買わない。通常の判定は無効", "急に下げた後の最初の戻りの買いを×(上げた後に落ちた11行だけ直した列)", "", "「通常の判定が無効」の印は内訳の表にだけある。急騰の後は資料に無い", NUM),
"K07": q("週・日・4時間・1時間の向きを上から順に全部記録", "4つの足の向きが全部書けていれば○", "記録の項目なので○だけ", "足ごとの4列は step_dl_detail にあり設定の内訳に無い", "内訳をつなぎ、4足の向きを描いた絵を開く"),
"K08": q("上の足の向きに逆らって入らない", "日足・4時間足の向きと逆なら×", "", "週足・1時間足は判定に入れずK07に書く決め", NUM),
"K09": q("上の足の帯か線に届いた所でだけ下の足の型を探す", "上の足の線か戻りの帯に届いていれば○", "", "内訳は " + DL + " につないである。1時間足の段は比べる列(257)で主に入っていない。線が多く見分ける力が弱いと絵で見た", "設定の内訳に " + DL + " を書き、届いた物の名前を描いた絵を開く"),
"K10": q("すぐ先のATR3本以内に日足・週足の主要線かキリ番があれば入らない", "入る値段の先3ATR以内に壁があれば×", "", "距離とATRの足は step_dl_detail にあり設定の内訳に無い", "壁と距離を描いた○×の絵を開く"),
"K13": q("確定した山谷からダウで足ごとに上昇・下降・レンジに分け、山谷を描く", "足ごとの分類が出ていれば○", "記録の項目なので○だけ", "足ごとの分類は step_dl_detail にあり設定の内訳に無い", "内訳をつなぎ、山谷を描いた絵を開く"),
"K14": q("押し安値・戻り高値は終値の実体で割るまで継続。ひげは崩れでない", "場面の足の押し安値を終値で割っていれば×", "", "主は場面の足だけ。4時間・日は " + DL + " の比べる列(内訳につないである)", "割れた足を描いた○×の絵を開く"),
"K15": q("入る向きを指定の足のダウの向きにそろえる", "指定の足のダウと入る向きが同じなら○", "", "×の行は残す決め", NUM),
"K17": q("斜め線は期間の端から。両端20本以上、両端を除き2回以上触れる", "線がこの決まりを満たせば○", "線の場面は○だけ(決まりに合う線だけ拾う作り)", "×が出る所が無い(決まりに合わない候補を並べた記録は無い)", "落とした候補線を描いた絵を数枚開く"),
"K18": q("同じ期間の線が複数なら一番急か一番外だけ残す", "使った線が一番急か一番外なら○", "", "落とした候補を薄く描いた絵があるかは分からない。D40(急さ×でも○)の閉じた記録は見つけていない", "候補線を並べた絵を開く"),
"K20": q("足した条件で持ち主の決まりの線を消さない。消えた場面を一覧にする", "この場面で要る線が足した条件で消えていなければ○(step_dq2_k20)", "", "消えた場面の一覧が報告の形になっていない。浅い割れで捨てた線の場面(DU)は別の組", "×の行の絵を開き、一覧を1枚にする"),
"K22": q("斜め線・首の線も実際に引いて使う。作る線と作らない線を書く", "場面の線の種類が斜めか首の線が近くにあれば○", "三角の主35行は一律○(斜めの線で入るから。step_dw5b_hard)", "種類ごとの列は内訳につないである。作らない線の一覧の列は無い", NUM, True),
"K23": q("水平線は4条件(上の足・3回以上・キリ番・抜け3回未満)を確かめて採る", "場面の水平の線か近い役割の帯が4条件を満たせば○", "三角の主35行は一律対象外(平らな線だけを調べた)", "4条件の列は内訳につないである", "○×の絵を開く。三角の平らな辺を4条件で調べるかを決める"),
"K24": q("線でなく帯で待ち、帯に届いて反転の足を見てから入る", "帯に届いた後、入る直前の戻りで反転の足があれば○", "", "「まだ」が残る。K40と反転の足の決め方が違う(291)。ひげ1pip未満の印(K24_tiny_wick)は数える時に分ける", "今の列の線と三角の○×の絵を開く"),
"K25": q("収束する2本の線の内側では入らない。抜けてから向きを決める", "狭まる形の中か、逆へ抜けた後なら×(名前のある組は今の列、対象外の行はDNの答え)", "", "力の違う○が混ざるので内訳の列が要る(291)が、設定の内訳は無い。X5335(上の線に触れた時刻)・R0370(触れの数え方)は絵で半分のまま、閉じた記録が無い", "K25_line_state を内訳につなぎ、収束なしの○と×の絵を開く"),
"K27": q("抜けは3つの兆し(ためる・上の足と同じ向き・先に損切り)が要る", "3つがそろえば○", "", "3つの列は内訳につないである。176で「2つ持つ」と書いた足の幅の比の列は見つけていない", "足の幅の比の列を足して絵を開く"),
"K28": q("抜けは終値がATR0.3本分以上外+次の足も同じ向き", "5分足で外へ0.3本分+次の足も同じ向きなら○", "線の場面は全部○(行を選ぶ時にこの形に限っている)。三角は抜けで選ぶので○", "見分ける力は無い。線の足で見た答え(K28_bv)は比べる列", "報告に「選ぶ条件なので必ず○」と書く。" + NUM),
"K29": q("トリプル根拠はフィボ50〜61.8%・下の足の反転型・役割が変わった線の3つ", "3つの軸が全部○で同じ所なら○", "", "「同じ所」の幅はAIの仮(K37は所有者待ち)", "3つ○の行と2つの行の絵を開く"),
"K30": q("根拠の軸が1以下は見送り、2は小さく、3は本命。数ごとに報告", "軸2つ以上で○(軸の数は axis_n)", "", "軸の数ごとに分けた報告は数える時。2=小ロットの量は資料に無い", "axis_n 0〜3 の絵を1枚ずつ開く"),
"K31": q("直近の波の50〜61.8%戻りの帯に届く。フィボは正しい向き", "4時間足の直近の波の50〜61.8%に届けば○", "", "どの波・どの足かはK32(所有者)待ち。4時間足だけはAIの仮。D39(波の始点が範囲で切れる)の閉じた記録は見つけていない", "脚と帯を描いた絵を開く"),
"K33": q("反転型は首の線を終値で抜けて完成した時だけ根拠", "首を終値0.3本分以上で抜け次の足も続けば○、足が足りなければまだ", "", "資料は三つの山・底も挙げるが、主の型は二つの山・底と三尊・逆三尊だけ(三つは K38_tri3・K39 の比べる列)。「まだ」が残る", "三つの山・底を K33 に入れるか決めて列にし、" + NUM, True),
"K34": q("二つの山・底はATR0.5本以内の同じ高さで、間にはっきりした逆の山谷", "2つの高さの差が0.5ATR以内なら○", "", "間の山谷の深さは比べる列(K34_mid10/15)だけで主は見ない", "間の山谷の深さを主に入れるかを決め、絵を開く", True),
"K36": q("抑えられて抜けた線が、後で反対の役割で働く", "帯で2度以上「出入り」で抑えられ、抜けた後に反対から支えれば○", "", "帯の幅(4時間足ATR)はAIの仮。目で ○・機械×の行(X4212)が1つ(289)", "今の列(K36_turn)の○×の絵を開く"),
"K38": q("認識する型としない型を書き、今の流れを前提に型を評価する", "型がはっきりしていれば○。型の向きが入る向きと逆・崩れた行は×(step_dl2d_k38)", "", "認識しない型の一覧の列は無い。第2波はK43。流れと合わせる式は比べる列(K38_trend)だけ。「どちらへも抜ける型」の扱いは横の列", "型の一覧(する/しない)を1枚にし、今の列の○×の絵を開く", True),
"K39": q("波形を形として認識し、前のアプリの方法を確かめ、絵で証明する", "型の点の4分の3以上が骨格にもあれば○", "", "取り込んだ別の見方(骨格・大きい足の型・RSI・MACD・三つの山底)は比べる列。M109「確実に認識できる方法」はまだ(180)", "今の列の○×の絵を開く(K38を替えた後の行を含む)"),
"K40": q("上の足の根拠の帯の中で下の足の反転足が出て初めて入る", "帯の中に反転足があれば○(v5の反転足・はらみ)", "", "作った係の照らしだけで設計者は別に確かめていない(180)。三角は分からないが出るがつなぎ設定の許す言葉に無い(join3の点検で出る)。K24の決め方のK40_s2は比べる列", "許す言葉に「分からない」を足し、確認した足と帯を描いた絵を開く"),
"K41": q("ピン・包み・はらみ・大陽線陰線・ひげの定義を書き足の名前を付ける", "定義のどれかの足が出れば○", "", "ピンのひげの比はAIの仮。D40(逆向きの足でも○)の閉じた記録は見つけていない", NUM),
"K42": q("確認足は抜けた向きの実体ATR1以上(2以上は強い)。逆の長ひげは不可", "抜けた足の実体がATR1以上で逆の長いひげが無ければ○", "", "ATR2以上の列は内訳につないである。線の場面の13行はAIが1行ずつ見ていない(291)", "13行と三角の○×の絵を開く"),
"K43": q("抜けた後に首へ戻って反発(深さATR0.3〜1.0・1〜2回)。入り方も記録", "戻り1〜2回かつ深さ0.3〜1.0ATRなら○", "三角の主35行は一律対象外(抜けで入る形。戻りを調べていない)", "入り方(breakout/retest)は内訳につないである", "○×の絵を開く。三角の戻りを調べるかを決める"),
"K44": q("指標は補助だけ。切っても入る所と向きが変わらない", "指標を止めて場面を探し直して同じなら○", "全部○(一度の試しの結果を固定で持つ)", "損切り・利確まで指標なしで走らせた記録は263の内容まで", "試しの結果の表を設定の理由につなぎ、絵は要らないかを決める"),
"K45": q("指標は相場の状態で読み分ける(RSIはレンジだけ・BB・MACD3点)", "場面の状態に合う指標の読みが入る向きなら○", "", "指標ごと・状態の列は step_dl_detail にあり設定の内訳に無い。スクイーズ中は待つの扱いはまだ/分からない。レンジのMACDはAIの仮", "内訳をつなぎ、状態ごとの○×の絵を開く"),
"K47": q("入る前に8項目を味方・逆・分からないで全部記録", "8項目の材料がそろい記録できれば○", "記録の項目なので○だけ", "8項目の列は " + DL + " にあり、つないだ後の表はまだ無い", "つないだ表を作り、8項目を描いた絵を開く"),
"K48": q("サインが割れたら入らない", "8項目に×があれば×、分からないがあればまだ/分からない", "", "今の組(dw5・dt・ea・dl2d)で作り直した答えの絵が無い", "つないだ表を作り、○×分からないの絵を開く"),
"K49": q("5軸の数で2以下見送り・3〜4候補・5本命", "3軸以上○", "", "候補と本命の区別の列が無い(内訳は step_dl_detail の K49_区分だけ)", "区分を理由につなぎ、軸の数ごとの絵を開く"),
"K50": q("6つの確認に毎回答え、NOなら待つ", "6問にNOが無ければ○", "問2は線の場面が必ずあるので常に○", "6問の列は step_dl_detail にあり設定に無い", "内訳をつなぎ、絵を開く"),
"K52": q("損切りと利確を入る前に決めて記録し、後で動かさない", "入る前に決まった値段が両方あれば○", "全部○(両方置ける行しか表に無い)", "後で動かさないは数えるプログラムで見る。決めた時刻の列は理由に無い", "決めた時刻を理由につなぎ、損切り・利確の絵を開く"),
"K53": q("損切りは根拠が崩れる所の外(入り方ごと)", "直近の押し安値・戻り高値や線の外にあれば○", "", "D69(越えた山谷の外に置いた52行)の直し中で主の表(dw6)がまだ無い。内訳は " + DL + " につないである", "dw6 を作り、変わった行の絵7枚を開く"),
"K54": q("損切りをATR倍・固定幅だけで決めない", "損切りが山谷の外にあれば○", "全部○(損切りが常に山谷の外の作り)", "見分ける力は無い。D69の直し後に確かめ直す", "dw6 の後に絵を開く"),
"K56": q("利確は損切りの2倍以上。2未満は入らない", "倍率が2以上なら○", "主は全部○(2倍未満は「落ちた」にして主から外す)", "dw6で2倍に届かなくなる行が出る見込み(主の52のうち6)", "dw6 の後に入る値段・損切り・利確を描いた絵を開く"),
"K57": q("利確は型の値幅測定か一番近い逆の主要線。2倍に合わせて置かない", "利確が主要線か値幅測定の壁なら○", "", "「どちらを採るか」はK58(所有者)。値幅測定の値段と壁の種類は理由にある。D68は閉じた", "○×の絵を開く(dw6の後)"),
"K59": q("結果の後、勝ち負け1回ずつ振り返りの問いを埋める", "数える前は全部まだ", "決まった答え「まだ」(数えた後に書く)", "振り返りは数えた後", "数えた後に書く"),
}
assert set(Q) == set(ITEMS)
load5 = pd.read_csv(T / "step_dw5_cols.csv.gz", comment="#", dtype=str, keep_default_na=False)
def sset(ts): return " ".join(sorted(set(ts)))
rows = []
for k in ITEMS:
    req, rule, fixed, miss, step, nocol = Q[k]
    r, c = PL[k, "e2"], PL[k, "c_cf"]
    src = lambda p: f"{p['元の表']}.{p['列']}" + (f"(上書き {p['上書きの表']}.{p['上書きの列']})" if p["上書きの表"] else "")
    bd = []
    for p in (r, c):
        if p["内訳の表"]: bd.append("設定は未定(表は step_dl2_detail)" if "?" in p["内訳の表"] else p["内訳の表"])
    cnt = {f: count(k, f) for f in ("e2", "c_cf")}
    g = L[L["item"] == k]; t0 = changed(k); after, before = g[g.t >= t0], g[g.t < t0]
    n = lambda d: f"合う{(d.v == 'yes').sum()} 半分{(d.v == 'half').sum()} 合わない{(d.v == 'no').sum()} 不明{(d.v == '不明').sum()}"
    use = after if len(after) else before.tail(12)
    folders = sorted({str(Path(p).parent) if "/" in p else f"(LOOK_STEP_{s})" for p, s in zip(use.pic, use["set"])})[:4]
    one = [f for f in ("e2", "c_cf") if sum(1 for a in ("○", "×") if cnt[f][a]) < 2]
    a = "一部か全部が決まった答え・片方だけ: " + fixed if fixed else "出している"
    u = "無い" if not len(after) else ("今の列の後の絵はあるが、合うが1枚も無い" if not (after.v == "yes").any() else f"ある({len(after)}枚。線の主の列が変わった後)")
    gaps = bool(fixed) + (not len(after)) + nocol + ("未定" in " ".join(bd)) + ("無い" in miss or "まだ" in miss)
    line = show(cnt["e2"])
    if cnt["e2"].get("待ち") and "dw6" in r["元の表"]:
        old = load5.set_index("id")[r["列"]].reindex(main["e2"])
        line += " (まだ出ていない。前のdw5では " + show({x: int((old == x).sum()) for x in ("○", "×", "まだ", "分からない", "対象外")}) + ")"
    rows.append({"項目": k, "資料の求め(CORE)": CORE[k], "求め1行": req,
        "出どころ 線(e2)": src(r), "出どころ 三角(c_cf)": src(c), "決まり": rule,
        "主の線1661": line, "主の三角35": show(cnt["c_cf"]),
        "内訳の列の場所": " / ".join(dict.fromkeys(bd)) or "設定に無し(理由の列: " + (r["理由の表"] + "." + r["理由の列"] if r["理由の表"] else "無し") + ")",
        "ア_足から出している": a, "イ_絵": "描いてある" if len(g) else "分からない",
        "ウ_今の決めの後に見た記録": u, "後の絵": n(after), "前の絵": n(before),
        "絵の場所": " ".join(folders), "まだ足りない事": miss, "閉じる一番短い手順": step,
        "資料の一部がどの列にも無い": "ある" if nocol else "", "足りない点の数": int(gaps)})
R = pd.DataFrame(rows)
R.to_csv(T / "step_dk3_cover.csv", index=False)
print(R[["項目", "主の線1661", "主の三角35", "後の絵", "前の絵", "足りない点の数"]].to_string(index=False))
print("後の絵0:", sset(R[R["後の絵"] == "合う0 半分0 合わない0 不明0"]["項目"]))
print("後の絵に合うが無い:", sset(R[R["ウ_今の決めの後に見た記録"].str.contains("1枚も無い")]["項目"]))
print("決まった答え:", sset(R[R["ア_足から出している"] != "出している"]["項目"]))
print("列に無い:", sset(R[R["資料の一部がどの列にも無い"] == "ある"]["項目"]))
print("3つそろう(機械の目安):", sset(R[(R["ア_足から出している"] == "出している") & R["ウ_今の決めの後に見た記録"].str.startswith("ある")]["項目"]))
for k in ITEMS:
    print(k, sorted(set(L[(L["item"] == k)].tail(3)["set"])), changed(k) if changed(k) != NOW else "2段")
