"""実験。観測専用 / READY通知不可 / 売買未使用。手順DK: 45項目ごとの「何が残っているか」の表。勝ち負けは読まない・計算しない。
python -B code/step_dk_cover.py  -> tables/step_dk_cover.csv
列の時刻と絵を見た時刻は git のコミット時刻(近似)。要求の日本語・足りない部分・残りの仕事は、コードと記録を読んで人(AI)が書いた固定の文。"""
import csv, gzip, io, re, subprocess, time
from pathlib import Path
import pandas as pd

H = Path(__file__).resolve().parents[1]; T = H / "tables"; ROOT = H.parents[1]
OK, NG = "○", "×"

def git(*a): return subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, check=True).stdout

def read(b, gz):
    return pd.read_csv(io.BytesIO(gzip.decompress(b) if gz else b), comment="#", dtype=str, keep_default_na=False)

def versions(name):
    """(時刻, 表) の一覧。最後は作業中の今のファイル。"""
    rel = str((T / name).relative_to(ROOT)); out = []
    for line in git("log", "--reverse", "--format=%H %ct", "--", rel).decode().split("\n"):
        if line:
            h, t = line.split(); out.append((int(t), read(git("show", f"{h}:{rel}"), name.endswith(".gz"))))
    cur = read((T / name).read_bytes(), name.endswith(".gz"))
    if not out or not cur.equals(out[-1][1]): out.append((int((T / name).stat().st_mtime), cur))
    return out

def last_change(chain):
    """chain = (時刻, id->値)。共通の id で値が最後に変わった版の時刻。"""
    t_last, prev = chain[0]
    for t, s in chain[1:]:
        ids = s.index.intersection(prev.index)
        if (s[ids] != prev[ids]).any(): t_last = t
        prev = s
    return t_last

def col(df, c):
    d = df[df["数える組"] == "主"] if "数える組" in df else df
    return d.drop_duplicates("id").set_index("id")[c]

# ---- 今の表の数 ----
items_path = T / "step_ck_items.csv.gz"
stamp = time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime(items_path.stat().st_mtime))
X = read(items_path.read_bytes(), True)
M = X[(X["数える組"] == "主") & (X["CY"] != "落ちた")]
assert len(M) == 1729, len(M)
ITEMS = list(pd.read_csv(T / "step_ck_kinds.csv").item); assert len(ITEMS) == 45
SRC = pd.read_csv(T / "step_ck_source.csv", dtype=str).set_index("item")

# ---- 列が最後に変わった時刻 ----
OWN = {"K02": ("step_cx2b_cols.csv.gz", "K02_fix"), "K03": ("step_cx2b_cols.csv.gz", "K03_fix"), "K25": ("step_cx2b_cols.csv.gz", "K25_fix"),
       "K23": ("step_cz_k23.csv.gz", "K23_entry"), "K24": ("step_cz_k24t.csv.gz", "K24_sign2"), "K30": ("step_dc2_cols.csv.gz", "K30_fix"),
       "K36": ("step_cx2_k36.csv.gz", "K36_kept"), "K41": ("step_cz_k41_entry.csv.gz", "K41_entry"), "K48": ("step_dc2_cols.csv.gz", "K48_fix"),
       "K57": ("step_dc_cols.csv.gz", "K57_fix")}
ck = versions("step_ck_items.csv.gz"); cy = versions("step_cy_trades.csv.gz"); cache = {}
changed = {}
for k in ITEMS:
    if k in OWN:
        f, c = OWN[k]
        if f not in cache: cache[f] = versions(f)
        changed[k] = last_change([(t, col(d, c)) for t, d in cache[f] if c in d])
    else:
        a = [(t, col(d, k)) for t, d in cy if k in d and t <= ck[0][0]]
        changed[k] = last_change(a + [(t, col(d, k)) for t, d in ck if k in d])

# 節の番号: 列が変わったコミット以後で最初に FIX_HISTORY に足された節
heads = []
for line in git("blame", "--line-porcelain", "docs/research/FIX_HISTORY.md").decode().split("\n"):
    if line.startswith("committer-time "): bt = int(line.split()[1])
    m = re.match(r"\t## (\d+)\.", line)
    if m: heads.append((int(m[1]), bt))
def section(t):
    c = [n for n, bt in heads if bt >= t]
    return str(min(c)) if c else "まだ節が無い"

# ---- 絵を見た記録 ----
def ids(s): return [f"K{int(n):02d}" for n in re.findall(r"K(\d{2})", s)]
SETS = {"CX1": "01 02 03 05 06 07 08 09 10 13 14 15 31", "CX3": "29 30 40 41 44 45 47 48 49 50 52 53 54 56 57", "CY": "56 57", "CV": "53",
        "CX2B": "28 33 34 36 38 39 42 43", "CX2A": "17 18 20 22 23 24 25 27", "CX2T": "28 33"}
SETS = {a: ["K" + x for x in b.split()] for a, b in SETS.items()}
looks = []; unattributed = 0
for f in sorted(T.glob("LOOK_STEP_*_BY_DESIGNER.csv")):
    name = f.name[len("LOOK_STEP_"):-len("_BY_DESIGNER.csv")]
    times = [int(l.split()[1]) for l in git("blame", "--line-porcelain", str(f.relative_to(ROOT))).decode().split("\n") if l.startswith("committer-time ")]
    rows = list(csv.reader(f.open(encoding="utf-8")))
    assert len(rows) == len(times), (f.name, len(rows), len(times))
    head = rows[0]
    vcol = next((i for i, h in enumerate(head) if h in ("match", "program_matches_eye", "similar_to_eye", "matches_eye", "answer_matches_eye", "variant_matches_eye", "works", "ok", "eye_match", "name_match")), None)
    ncol = next((i for i, h in enumerate(head) if h in ("note", "reason")), len(head) - 1)
    for t, r in zip(times[1:], rows[1:]):
        pic = re.sub(r"[((].*$", "", r[0]); v = r[vcol].strip() if vcol is not None and vcol < len(r) else ""
        v = v if v in ("yes", "half", "no") else "不明"
        note = r[ncol] if ncol < len(r) else ""
        base = pic.split("/")[-1]
        item_col = r[head.index("item")] if "item" in head else ""
        if name == "CX2": group = "CX2T" if "CX2_T_" in base else "CX2B" if "CX2_B_" in base else "CX2A"
        else: group = name
        only = None
        if name == "CX2":
            only = ["K36"] if base.startswith("CX2_BK") else ["K33"] if base.startswith("CX2_TK") else [] if base.startswith("CX2_TC") else ["K25"] if ("k25v" in base or "_NG_" in base) else None
        if only is not None: members = only
        elif name.startswith("BM3"): members = list(ITEMS)
        elif group in SETS: members = SETS[group]
        elif name in ("CZ", "DC") and re.search(r"K\d\d", base): members = ids(base)[:1]
        else: members = ids(item_col) or ids(note)
        if not members: unattributed += 1; continue
        named_ok, named_other = set(), set()
        for s in re.split(r"[。;;]", note):
            got = set(ids(s))
            if got: (named_ok if "合う" in s and "合わ" not in s else named_other).update(got)
        for k in set(members) & set(ITEMS):
            if len(members) == 1 or v == "yes": w = v
            elif k in named_other: w = v
            elif k in named_ok: w = "yes"
            elif re.search(r"(ほか|残り)[^。]*合う", note): w = "yes"
            else: w = "不明"
            looks.append((k, pic, t, w))
L = pd.DataFrame(looks, columns=["item", "pic", "t", "v"]).sort_values("t", kind="stable").drop_duplicates(["item", "pic"], keep="last")

# ---- 人が書く列(コードと記録を読んで)----
A, B, C_, D_, E = "絵で確かめる", "列を直す", "所有者に聞く", "数えた後に書く", "残り無し"
UNKNOWN = "分からない"
CODE = {"K01": "step_ck_build.py:135", "K02": "step_cx2b.py:120", "K03": "step_cx2b.py:120", "K05": "step_ck_merge.py:49", "K06": "step_ck_build.py:132",
        "K07": "v7_items/code/items.py:135", "K08": "step_ck_build.py:134 / step_bh_table.py:37", "K09": "step_ck_build.py:389", "K10": "step_ck_build.py:352",
        "K13": "step_ck_build.py:154 / step_bi_table.py:60", "K14": "step_ck_build.py:158 / step_bt_k14.py:16", "K15": "step_ck_build.py:140", "K17": "step_ck_build.py:139 / step_bf2_table.py:31",
        "K18": "v7_items/code/items.py:209", "K20": "step_ck_build.py:159 / step_bi3_table.py:137", "K22": "step_ck_build.py:168", "K23": "step_cz_k23.py:55",
        "K24": "step_cz_k24t.py:22(三角 step_cz_k24x.py:70)", "K25": "step_cx2b.py:92", "K27": "step_ck_build.py:382", "K28": "v7_items/code/items.py:418",
        "K29": "step_ck_build.py:313(材料 :252)", "K30": "step_dc2_cols.py:48(材料 step_ck_build.py:252)", "K31": "step_ck_build.py:205 / step_bi3_table.py:61",
        "K33": "step_ck_build.py:192(三角 step_cx2_k33tri.py:30)", "K34": "step_ck_build.py:144", "K36": "step_cx2_k36.py:96", "K38": "step_ck_build.py:197",
        "K39": "items45.py:33", "K40": "step_ck_build.py:210 / step_bs_k40.py:27", "K41": "step_cz_k41.py:21", "K42": "step_ck_build.py:161 / step_bi_table.py:195",
        "K43": "step_ck_build.py:225", "K44": "step_ck_build.py:226 / step_be_k44.py", "K45": "step_ck_build.py:162 / v7_checks/code/checks.py:223", "K47": "step_be_table.py:102",
        "K48": "step_dc2_cols.py:34", "K49": "step_be_table.py:102", "K50": "step_be_table.py:102", "K52": "step_ck_build.py:353", "K53": "step_ck_build.py:357 / step_bm_build.py:42",
        "K54": "step_bm_build.py:42", "K56": "step_ck_merge.py:90(線 step_ck_build.py:352)", "K57": "step_dc_cols.py:67", "K59": "items45.py:32"}
# item: (要求, 片方しか出ない理由, まだ作っていない部分, 残り, 直しの種類)
NOSUB = "内訳の列を足すだけ"; JUDGE = "判定の中身"
Q = {
"K01": ("金利・中銀・通貨の強さ・リスクの大きな向きを記録し環境認識に使う。未収集は書く", "", "4つの内訳の列がまとめ表に無い", B, NOSUB),
"K02": ("指標・要人の予定表が全期間を覆う。覆っていない所は印を付け、安全と数えない", "×は出ない(覆っているかの列。止めるのはK03)", "「分からない」の行が残る(予定表の穴。今回は予定表を開いていないので中身は分からない)", B, "予定表の穴"),
"K03": ("重要指標の前後60分は新しく入らない", "", "見る指標の一覧が資料の「重要指標」を全部含むかは分からない(今回確かめていない)", A, ""),
"K05": ("当局の強い言葉や158〜162円では円売り禁止。未収集は書き円の組に印", "×が少ないのはデータ(期間中の値段は158に届かない。FIX_HISTORYの記録)", "円の組の印がまとめ表に無い(D64)", B, NOSUB),
"K06": ("急落中は最初の戻りを逆張りで買わない。通常の判定は無効", "", "「急落中は通常の判定が無効」の印がまとめ表に無い(D64)。最初の戻りの数え方は資料に無い", B, NOSUB),
"K07": ("週・日・4時間・1時間の向きを上から順に全部記録", "全○は記録の項目(4足に答えがあれば○)", "足ごとの向き4列がまとめ表に無い(checkが求める列)", B, NOSUB),
"K08": ("上の足の向きに逆らって入らない", "", "週足・1時間足は判定に入れずK07に書く(M164の決まり)。×の行は残す", A, ""),
"K09": ("上の足の帯・線に届いた所でだけ下の足の型を探す(上→中→下)", "", "中の足(1時間足)の段が無い。届いた帯の名前の列がまとめ表に無い", B, JUDGE),
"K10": ("すぐ先のATR3以内に日足・週足の主要線やキリ番があれば入らない", "", "距離(ATR)と使ったATRの足の列がまとめ表に無い", B, NOSUB),
"K13": ("確定した山谷からダウで足ごとに上昇・下降・レンジに分け、山谷を描く", "全○は記録の項目(FIX_HISTORY 185・250)", "足ごとの分類の列がまとめ表に無い", B, NOSUB),
"K14": ("押し安値・戻り高値は終値の実体で割るまで継続(ひげは崩れでない)", "", "場面の足だけで判定。4時間・日の列がまとめ表に無い(D64)。ひげだけの試験(step_db_test.py)は今回走らせていない", B, NOSUB),
"K15": ("入る向きを指定の足のダウの向きにそろえる", "", "×の行は残す(M524)。checkの「食い違い0」は満たさない(止めない決まり)", A, ""),
"K17": ("斜め線は期間の端から。両端が20本以上離れ、両端を除き2回以上触れる", "線の行は×なし=決まりに合う線だけ拾う作り(FIX_HISTORY 222)。三角の全○も同じ趣旨と記録", "", A, ""),
"K18": ("同じ期間の線が複数なら一番急か一番外の線だけ残す", "", "「急」と「外」のどちらかで○(AIの読み)。落とした候補を薄く描いた絵があるかは分からない", A, ""),
"K20": ("足した条件で持ち主の決まりの線を消さない。消えた場面を一覧にする", "", "×が大半=線の作りが持ち主の決まりの線を落としている。本数の比べと一覧がまとめ表に無い", B, JUDGE),
"K22": ("斜め線・首の線も実際に引いて使い、作る線と作らない線を書く", "三角の全○は作り(三角の組なら○)", "線の種類ごとの列がまとめ表に無い(D64)", B, NOSUB),
"K23": ("水平線は4条件(上の足・3回以上・キリ番・抜け3回未満)を確かめてから採る", "", "4条件それぞれの答えがまとめ表に無い(D64)", B, NOSUB),
"K24": ("線でなく帯で待ち、帯に届いて反転の足を見てから入る", "", "三角の行のK24は作り直し中(FIX_HISTORY 251)。まだが残る", B, JUDGE),
"K25": ("収束する2本の線の内側では入らず、抜けてから向きを決める", "", "水平・首の場面が収束の内側かは調べていない(step_cx2b.py は元のK25が対象外の行を飛ばす)。抜けた向きの列が無い(D64)", B, JUDGE),
"K27": ("抜けは3つの兆し(ためる・上の足と同じ向き・先に損切りがたまる)が要る", "", "3つの答えの列がまとめ表に無い(D64)", B, NOSUB),
"K28": ("抜けは終値がATR0.3以上外+次の足も同じ向き", "線の行の全○は行を選ぶ時にこの形に限っているため(step_dc_const.csv)。×は三角だけ", "ATRは5分足(AIの仮)", A, ""),
"K29": ("トリプル根拠はフィボ50〜61.8%+下の足の反転型+役割が変わった線の3つ", "○がほぼ無いのは3つ全部要る式のため", "3つの軸の材料が主のK31・K33・K36と同じ判定でない(材料は元の関数の値。K36_keptを使わない)", B, JUDGE),
"K30": ("根拠の軸が1以下は見送り、2は小さく、3は本命。数ごとに分けて報告", "", "軸の数と3軸の答えの列がまとめ表に無い。役割の軸が主のK36と食い違う行がある。内訳の無い行は「まだ作っていない」", B, JUDGE),
"K31": ("直近の波の50〜61.8%戻りの帯に届く。フィボは正しい向きに引く", "", "4時間足の波だけ(どの波かは資料に無い)。脚と帯が絵にあるかは分からない", A, ""),
"K33": ("反転の型は首の線を終値で抜けて完成した時だけ根拠にする", "", "×・まだの行は残す", A, ""),
"K34": ("二つの山・底はATR0.5以内の同じ高さで、間にはっきりした逆の山谷", "", "間の山谷の深さは比べる列(K34_mid10/15)だけで主は見ない", A, ""),
"K36": ("一度抑えられて抜けた線が、後で反対の役割で働く(役割の転換)", "", "「同じ値段」の幅は4時間足ATR(AIの仮)。3つの時点を線に描いた絵があるかは分からない", A, ""),
"K38": ("認識する型としない型を書き、今の流れを前提に型を評価する", "", "一覧がまとめ表に無い。第2波の判定が無い。流れと合わせる式が無い(D64)", B, JUDGE),
"K39": ("波形を形として認識し、前のアプリのやり方を確かめ、絵で証明する", "全行「付けられない」(時刻ごとの答えを出す関数が無い。作り)", "前のアプリの取らなかった9個を取るかが未決(M074)。列が無い", C_, ""),
"K40": ("上の足の根拠の帯の中で下の足の反転足が出て初めて入る", "", "確認した足(時刻・種類)と帯の列がまとめ表に無い", B, NOSUB),
"K41": ("ピン・包み・はらみ・大陽線陰線・ひげの定義を書き足の名前を付ける", "", "ピンのひげの比は AI の仮(所有者未決の印を出す決まり)", A, ""),
"K42": ("確認足は抜けた向きの実体ATR1以上(2以上は強い)。逆の長ひげは不可", "", "ATR2以上の列がまとめ表に無い(D64)", B, NOSUB),
"K43": ("抜けた後に首へ戻って反発(深さATR0.3〜1.0・1〜2回)。入り方も記録", "", "入り方(breakout/retest)と戻りの深さの列がまとめ表に無い", B, NOSUB),
"K44": ("指標は補助だけ。指標を切っても入る所と向きが変わらない", "全○は指標を止めて場面を探し直した結果+作り", "入る足・損切り・利確を指標なしで走らせ直した記録は無い(step_dc_const.csv)。コード読みで足りるかは分からない", UNKNOWN, ""),
"K45": ("指標は相場の状態で読み分ける(RSIはレンジだけ、BB、MACDの3点)", "", "指標ごと・状態の列がまとめ表に無い(D64)。レンジではMACDのクロスだけでゼロ線・ヒストを使わない(AIの仮)", B, JUDGE),
"K47": ("入る前に8項目を味方・逆・分からないで全部記録する", "全○は記録の項目", "8項目の列がまとめ表に無い", B, NOSUB),
"K48": ("サインが割れていたら入らない(HOLD)", "", "「まだ作っていない」行がある(内訳の表が無い。K30 も同じ。step_dc3_cols の表はまだ無い)。×の数の列が無い", B, JUDGE),
"K49": ("5軸の数で2以下見送り・3〜4候補・5本命", "", "軸の数・候補と本命の区別の列がまとめ表に無い。線の軸が線の行で全部○(FIX_HISTORY 214)", B, JUDGE),
"K50": ("6つの確認に毎回答え、NOなら待つ(指標の問4は止めない)", "", "6問の列がまとめ表に無い。問2は線の場面が必ずあるので常に○", B, NOSUB),
"K52": ("損切りと利確を入る前に決めて記録し、後で動かさない", "全○は両方置ける行だけが表にあるため", "決めた時刻の列がまとめ表に無い(step_dc_cols にある)。動かさないかは数えるプログラムで見る", B, NOSUB),
"K53": ("損切りは根拠が崩れる所の外(入り方ごと)", "", "根拠の構造の名前の列がまとめ表に無い。78.6%の損切りの案は無い(当たる入り方があるかは分からない)", B, NOSUB),
"K54": ("損切りをATR倍・固定幅だけで決めない", "全○は損切りが常に山谷の外(作り)", "", A, ""),
"K56": ("利確は損切りの2倍以上。2未満は入らない", "全○は2倍に足りない行を「落ちた」にして主から外したため", "RR(何倍)の列がまとめ表に無い", B, NOSUB),
"K57": ("利確は型の値幅測定か一番近い逆の主要線。2倍に合わせて置かない", "", "どの構造の利確かと値幅測定の値段がまとめ表に無い(step_dc_cols にある)", B, NOSUB),
"K59": ("結果の後、勝ち負け1回ずつ振り返りの問いを埋める", "全行まだ(数えた後に書く。M703)", "振り返りの表は数えた後", D_, ""),
}
assert set(Q) == set(ITEMS) and set(CODE) == set(ITEMS)
rows = []
for k in ITEMS:
    req, one, missing, left, kind = Q[k]
    s = M[k]; c = s.value_counts()
    n_ok, n_ng, wait, na = c.get(OK, 0), c.get(NG, 0), c.get("まだ", 0) + c.get("まだ作っていない", 0), c.get("対象外", 0)
    g = L[L["item"] == k]; new = g[g.t >= changed[k]]
    src = SRC.loc[k]
    rows.append({"item": k, "要求": req, "主の列": src["主の列"], "表(線の行)": src["線の行"], "表(三角の行)": src["三角の行"], "コード": CODE[k],
        "列が最後に変わった頃の節(時刻から近似)": section(changed[k]), "列が最後に変わった時刻_UTC": time.strftime("%H:%M", time.gmtime(changed[k])),
        "絵_yes": int((new.v == "yes").sum()), "絵_half": int((new.v == "half").sum()), "絵_no": int((new.v == "no").sum()), "絵_不明": int((new.v == "不明").sum()), "絵_古い": int((g.t < changed[k]).sum()),
        "○": n_ok, "×": n_ng, "まだ": wait, "対象外": na, "その他(分からない等)": len(M) - n_ok - n_ng - wait - na,
        "片方しか出ない理由": one if min(n_ok, n_ng) == 0 or one else "", "まだ作っていない部分": missing, "残りの仕事": left, "直しの種類": kind, "表の時刻": stamp})
R = pd.DataFrame(rows)
R.to_csv(T / "step_dk_cover.csv", index=False)
cnt = R["残りの仕事"].value_counts().to_dict(); n = lambda k: cnt.get(k, 0)
lst = lambda col, v: " ".join(R[R[col] == v].item)
txt = f"""# 手順DK:45 項目の残り(実験・観測専用。勝ち負けは読んでいない・計算していない。この手順で私は絵を開いていない)
表:tables/step_dk_cover.csv(作り:code/step_dk_cover.py)。○×の数は主 1,729 行、step_ck_items.csv.gz({stamp} の版。ほかの係が作り直し中のことがある)。

## 残りの仕事ごとの項目数
- 列を直す {n(B)}(判定の中身 {(R['直しの種類'] == JUDGE).sum()}、内訳の列を足すだけ {(R['直しの種類'] == NOSUB).sum()}、予定表の穴 1)
  - 判定の中身:{lst('直しの種類', JUDGE)}
  - 内訳の列だけ:{lst('直しの種類', NOSUB)}
  - 予定表の穴:K02
- 絵で確かめる {n(A)}
- 所有者に聞く {n(C_)}:{lst('残りの仕事', C_)}(前のアプリの取らなかった物を取るか)
- 数えた後に書く {n(D_)}:{lst('残りの仕事', D_)}
- 分からない {n(UNKNOWN)}:{lst('残りの仕事', UNKNOWN)}
- 残り無し {n(E)}

## 「絵で確かめる」だけが残る項目
| 項目 | 列が変わった後の絵 yes・half・no・不明 | 古い | ○ | × |
|---|---|---|---|---|
"""
for _, r in R[R["残りの仕事"] == A].iterrows():
    txt += f"| {r['item']} | {r['絵_yes']}・{r['絵_half']}・{r['絵_no']}・{r['絵_不明']} | {r['絵_古い']} | {r['○']} | {r['×']} |\n"
txt += f"""
後の絵が 0 枚の項目は、今の列を目で確かめた記録が無い。枚数があっても「○ 3 枚・× 3 枚以上」かは、LOOK の表に絵ごとの ○× が無いので分からない。yes は「その絵の組の全項目が合う」を含むので、その項目だけを狙って見た数ではない。

## 数え方と限界
- 列が最後に変わった時刻・絵を見た時刻は git のコミット時刻(近似)。同じコミットは「後」に数えた。直した表がある項目は直した表の列、他は step_cy_trades → step_ck_items の列の値の変化で見た。節の番号も時刻からの近似。
- 絵は LOOK_STEP_*_BY_DESIGNER.csv。複数項目の組(CX1・CX2・CX3・BM3)は yes の絵を組の全項目に数え、half・no は理由の文に番号がある項目、名指しが無ければ「不明」。BM3 は 45 項目全部に数えた。同じ項目と同じ絵は新しい行だけ。どの項目か当てられない行 {unattributed}(CK のまとめの絵、項目の番号が無い古い組、DG・DE など)は入れていない。
- 「まだ作っていない部分」は CORE の check 欄と今のコード・まとめ表の列を照らした。要求を 1 文ずつ全部確かめ直してはいない(req45.csv は古い版なので、今のコードで直っていた物は落とした)。
- check 欄の「食い違いは 0」「入らないは 0」を満たしていない項目がある(例 K03・K08・K15)。○× を残して止めない決まり(M524)なので、残りに数えていない。
- K29・K30:3 つの軸の材料は元の関数の値で、主の K31・K33・K36 と同じ判定でない(step_ck_build.py:252 materials)。例:K30 の役割の軸 ○ で K36 × の行がある。わざとかは分からない。
"""
(H / "notes/step_dk.md").write_text(txt, encoding="utf-8")
print(stamp, unattributed, cnt)
print(R[R["残りの仕事"] == A][["item", "絵_yes", "絵_half", "絵_no", "絵_不明", "絵_古い"]].to_string(index=False))
print(R[R["item"].isin(["K22","K24","K25","K33","K36","K42"])][["item", "絵_yes", "絵_half", "絵_no", "絵_不明", "絵_古い"]].to_string(index=False))
