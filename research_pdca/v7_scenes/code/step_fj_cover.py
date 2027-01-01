"""実験。観測専用 / READY通知不可 / 売買未使用。手順FJ: 項目ごとに、設計者が絵で見て合った ○ の場面と × の場面の数を、今の答えで数え直す。勝ち負けは読まない。
python -B code/step_fj_cover.py -> tables/step_fj_cover.csv・step_fj_need.csv(絵はまだ描かない)
今の答え: step_ck_items3 があればそれ。無ければ step_ck_join3.build()(足りない行は空にして続ける。無い表・列の項目は「今の答えが無い」)。
絵を見た時の答え: 絵の一覧の表にその項目の列があればそれ。無ければ、その項目の元の列の、見た時刻より前で一番新しいコミットの値。
数える条件: 見た記録が yes で、見た時の答え = 今の答え。半分・合わない・不明は数えない。何度も見た場面は一番新しい記録。
場面の id が取れる所: 絵の名前 → 絵の一覧の表(picture/pic/name/sheet/no と id の列) → 見た記録の文。文だけから取った絵は、その絵の場面の一部かもしれない。
分からない事: 1 枚に場面が複数ある絵の yes は、中の全部の場面に付けている。項目が記録に無い絵は数えない。"""
import csv, gzip, importlib.util, io, re, subprocess, sys
from pathlib import Path
import pandas as pd
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]; T = H / "tables"; ROOT = H.parents[1]
ID = re.compile(r"(?<![A-Za-z])((?:BL|R|X)\d{4}(?:_cf)?)(?![0-9])")
ITEMS = list(pd.read_csv(T / "step_ck_kinds.csv").item); assert len(ITEMS) == 45
rd = lambda p, **k: pd.read_csv(p, comment="#", dtype=str, keep_default_na=False, **k)
path = lambda n: next((q for q in (T / f"{n}.csv.gz", T / f"{n}.csv") if q.exists()), None)

# ---- 今の答え ----
src = (H / "code/step_ck_join3.py").read_text(encoding="utf-8")
old = 'if miss: bad.append(f"{tag}: 行が足りない {name} {len(miss)}行 {miss[:3]}"); return None'
assert old in src
sp = importlib.util.spec_from_file_location("j3", H / "code/step_ck_join3.py"); J = importlib.util.module_from_spec(sp)
src = src.replace(old, 'if miss: t = t.reindex(list(t.index) + miss).fillna("")')
part = 'if ans.startswith("部分"):'; assert src.count(part) == 1          # 内訳(部分)は答えに要らないので作らない
src = src.replace(part, 'if ans.startswith("部分"): continue\n                if False:')
exec(compile(src, str(H / "code/step_ck_join3.py"), "exec"), J.__dict__)
P = J.plan(T)
M = rd(path("step_dw7_main")).set_index("id", drop=False)
count_ids = sorted(M.index[(M["組_合わせ"] == "主") & M["形"].isin(["e2", "c_cf"])])
if path("step_ck_items3") is not None:
    X = rd(path("step_ck_items3")).set_index("id"); NOW = {k: X[k].to_dict() for k in ITEMS if k in X}; now_src = "step_ck_items3"
else:
    got = J.build(T)[2]; NOW = {k: got.get(k, {}) for k in ITEMS}; now_src = "step_ck_plan3 の元の列(メモリの上でつないだ)"
cur = lambda k, i: NOW.get(k, {}).get(i, "")

# ---- 絵の一覧の表: 絵の名前 -> 場面 ----
stem = lambda s: re.sub(r"\.png$", "", s.strip().split("/")[-1])
bare = lambda s: re.sub(r"(_v\d+)+$", "", s)
KEY = {}
for f in sorted(T.glob("*")):
    if not re.search(r"(_look|_key|_map|_sample\d?|_pick|_used_for_\w+|_eye)\.csv$", f.name) or f.name.startswith("LOOK"): continue
    t = rd(f)
    if "id" not in t: continue
    col = next((c for c in ("picture", "pic", "sheet", "name", "no") if c in t), None)
    sym = re.sub(r"^step_|_(look|key|map|sample\d?|pick|used_for_\w+|eye)\.csv$", "", f.name)
    sym = re.sub(r"_royal$", "", sym).upper()
    if col is None: continue
    for r in t.to_dict("records"):
        v = r[col]
        if not ID.fullmatch(r["id"]): continue
        names = [bare(stem(v)).upper()] if col != "no" and not v.isdigit() else [f"{sym}_{int(v):02d}", f"{sym}{int(v):02d}"] if v.isdigit() else []
        for n in names: KEY.setdefault(n, {}).setdefault(r["id"], {}).update({k: r[k] for k in ITEMS if r.get(k) in ("○", "×", "まだ", "分からない", "対象外")})

# ---- 絵を見た記録 ----
def git(*a): return subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, check=True).stdout
kids = lambda s: [f"K{int(n):02d}" for n in re.findall(r"K(\d{2})", s)]
SETS = {"CX1": "01 02 03 05 06 07 08 09 10 13 14 15 31", "CX3": "29 30 40 41 44 45 47 48 49 50 52 53 54 56 57", "CY": "56 57", "CV": "53",
        "CX2B": "28 33 34 36 38 39 42 43", "CX2A": "17 18 20 22 23 24 25 27", "CX2T": "28 33", "CX2TF": "28 42", "EA": "29 30 36"}
SETS = {a: ["K" + x for x in b.split()] for a, b in SETS.items()}
V = ("match", "program_matches_eye", "similar_to_eye", "matches_eye", "answer_matches_eye", "variant_matches_eye", "works", "ok", "eye_match", "name_match", "eye")
looks, pics = [], {}
for f in sorted(T.glob("LOOK_*BY_DESIGNER*.csv")):
    name = re.sub(r"^LOOK_(STEP_)?|_BY_DESIGNER.*$", "", f.name)
    lines = f.read_text(encoding="utf-8").split("\n")
    blame = git("blame", "--line-porcelain", str(f.relative_to(ROOT))).decode() if git("ls-files", str(f.relative_to(ROOT))) else ""
    times = [int(x.split()[1]) for x in blame.split("\n") if x.startswith("committer-time ")] or [int(f.stat().st_mtime)] * len(lines)
    rows = list(csv.reader(io.StringIO("\n".join(lines)))); times = times[:len(lines)]
    n = 0; head = None; lineno = 0
    rdr = csv.reader(io.StringIO("\n".join(lines)))
    for r in rdr:
        t = times[min(lineno, len(times) - 1)]; lineno = rdr.line_num
        if not r or r[0].startswith("#"): continue
        if head is None: head = r; continue
        d = dict(zip(head, r + [""] * len(head)))
        pic = d.get("picture") or d.get("pic") or d.get("blind_name") or d.get("id") or r[0]; base = stem(pic)
        vcol = next((h for h in head if h in V), None); v = d.get(vcol, "").strip() if vcol else ""
        note = next((d[h] for h in ("note", "reason", "見えた事", "what_i_saw", "seen") if h in d), r[-1])
        item_col = d.get("item", "")
        ids = ID.findall(base); how = "名前"
        if not ids and ID.fullmatch(d.get("id", "")): ids = [d["id"]]; how = "記録の列"
        if not ids: ids = list(KEY.get(bare(base).upper(), {})); how = "一覧の表"
        if not ids: ids = list(dict.fromkeys(ID.findall(note))); how = "文"
        if not ids: how = "取れない"
        if name == "DL2":
            v = ("yes" if d.get("目で見て三つの山・底か", "").endswith("はい") else "不明"); members = ["K38"] if "DL2C" in base else []
        elif name == "DG": members = []
        elif name == "CX2":
            members = [] if base.startswith("CX2_TC") else (["K36"] if base.startswith("CX2_BK") else ["K33"] if base.startswith("CX2_TK") else ["K25"] if ("k25v" in base or "_NG_" in base)
                       else ["K24"] if "_K24_" in base else SETS["CX2TF"] if "_TF_" in base else SETS["CX2T"] if "CX2_T_" in base
                       else SETS["CX2B"] if "CX2_B_" in base else SETS["CX2A"])
        elif name.startswith("BM3"): members = list(ITEMS)
        elif name == "HN": members = []
        elif kids(base): members = kids(base)[:1]
        elif name in SETS: members = SETS[name]
        else: members = kids(item_col) or kids(note)
        members = [k for k in dict.fromkeys(members) if k in ITEMS]
        pics[name, base] = (how, bool(members))
        v = v if v in ("yes", "half", "no") else "不明"
        ok_, other = set(), set()
        for s in re.split(r"[。;;]", note):
            g = set(kids(s))
            if g: (ok_ if "合う" in s and "合わ" not in s else other).update(g)
        for k in members:
            if len(members) == 1 or v == "yes": w = v
            elif k in other: w = v
            elif k in ok_ or re.search(r"(ほか|残り)[^。]*合う", note): w = "yes"
            else: w = "不明"
            for i in ids: looks.append((k, i, w, t, name, base, KEY.get(bare(base).upper(), {}).get(i, {}).get(k, "")))
L = pd.DataFrame(looks, columns=["item", "id", "v", "t", "set", "base", "listed"]).sort_values("t", kind="stable").drop_duplicates(["item", "id"], keep="last")

# ---- 見た時の答え(git の昔の表)----
VC = {}
def versions(name, col):
    if (name, col) not in VC:
        p = path(name); out = []
        if p is not None:
            rel = str(p.relative_to(ROOT))
            def read(b):
                x = rd(io.BytesIO(gzip.decompress(b) if p.suffix == ".gz" else b), usecols=lambda c: c in ("id", col))
                return x.drop_duplicates("id").set_index("id")[col].to_dict() if {"id", col} <= set(x.columns) else {}
            for line in git("log", "--reverse", "--format=%H %ct", "--", rel).decode().split():
                pass
            for line in git("log", "--reverse", "--format=%H %ct", "--", rel).decode().strip().split("\n"):
                if line:
                    h, t = line.split(); out.append((int(t), read(git("show", f"{h}:{rel}"))))
            now = read(p.read_bytes())
            if not out or now != out[-1][1]: out.append((int(p.stat().st_mtime), now))
        VC[name, col] = [x for x in out if x[1]]
    return VC[name, col]

def chain(k, shape):
    c = []
    for r in (r for r in P if r["項目"] == k and r["種類"] == "答え" and r["形"] == shape and "?" not in r["列"]):
        for s in r["元の表"].split("+"): c += versions(s, r["列"])
    if k in ("K29", "K30"): c += versions("step_dp_axes", k)
    for prev in ("step_ck_items", "step_cy_trades"):
        first = min((t for t, _ in c), default=10 ** 10); c = [x for x in versions(prev, k) if x[0] < first] + c
    return sorted(c, key=lambda x: x[0])

CH = {}
def then(k, i, t):
    shape = M.at[i, "形"] if i in M.index else "e2"
    if (k, shape) not in CH: CH[k, shape] = chain(k, shape)
    return next((d[i] for tt, d in reversed(CH[k, shape]) if tt <= t and d.get(i)), "")

L["then"] = [r.listed or then(r.item, r.id, r.t) for r in L.itertuples()]
L["now"] = [cur(r.item, r.id) for r in L.itertuples()]

# ---- 今の決まり(前の版 step_dk3_cover の文と違う物だけ。根拠は FIX_HISTORY・設定の「決まり」・コード)----
dk = rd(T / "step_dk3_cover.csv").set_index("項目")
NEW = {
 "K03": "名前のある発表・PMI・会見の前後60分(FOMC の会見は終わりの60分後まで)に入る時刻があれば×。場面を見つけた時刻でなく入る時刻(FIX 298)",
 "K06": "急落の印が立つ間は、戻りの買いも売りも×(FIX 300)",
 "K10": "入る値段の先3ATR以内に日足・週足の主要線かキリ番があれば×。800本より昔の日足・200本より昔の週足の、越えられていない山谷も壁(FIX 220・297)",
 "K22": "場面の線が斜め、または同じ時刻の三角がある、または斜めの線が今の値段から5分足の普段の幅2本以内なら○(step_ck_build.py:166-168)。首の線は○×に使っていない",
 "K23": "水平線の4条件。三角の行も調べた答え(step_fb_cols.K23_fb)",
 "K24": "入る直前の戻りに4種類の反転の足があるか。戻りは抜けを確かめた足より後で、帯の外(入る側)で終値が付いた後に届いた物だけ(FIX 303 D21・D45)",
 "K25": "狭まる形の中・逆へ抜けた後は×。2つの見方のどちらかが×なら×(FIX 257・305)",
 "K27": "抜ける前10本の安値がその前10本より高い(売りは高値が低い)、かつ値幅の比<1、かつ上の足と同じ向き・線の向こうに注文(K27_line3。FIX 299・305)",
 "K31": "今の値段が直近の波の50〜61.8%戻りの帯の中か、触れて返した時だけ○。4時間足の波が入る向きに無い行は対象外(FIX 300・303)",
 "K33": "首の型の完成(三つの山・底を含む)か、三角・ウェッジ・旗の抜けで○。2本の線が交わった後の抜けは数えない(FIX 298・303)",
 "K34": "二つの山・底は高さの差0.5ATR以内、かつ間の深さが1.5ATR以上(FIX 298。K34_mid15)",
 "K39": "山谷を左右2本で決めた骨組みで、型の点の4分の3以上が合えば○。三角の行も照らす(FIX 304・305)",
 "K40": "上の足の支える側の線(前後3pips)か戻りの帯の中に反転の足があれば○(FIX 304。K40_side)",
 "K41": "K40が○ならその足、ほかでK24が○ならその反転の足、どちらも無ければ今の5分足の名前を見て、入る向きと同じ向きの名前があれば○(逆向きだけは×。step_fd_cols)",
 "K49": "5つの軸の数で3以上○。ダウの軸は上の足の向きも要る(FIX 300)",
 "K50": "6つの確認にNOが無ければ○。問4も計算する(前は全部○。FIX 300)",
 "K53": "損切りは直近の5分足の山谷の外(入る前に越えていたら越えた先の端の外)。値段は丸めず、線ちょうどは×(FIX 299・303)",
}
ONE = rd(T / "step_ck_onesided.csv")
final = set(ID.findall(next((x for x in (H / "FINAL32.md").read_text(encoding="utf-8").split("\n") if "最後の 20(" in x), ""))) if (H / "FINAL32.md").exists() else set()
assert len(final) >= 20, len(final)

rows, need = [], {}
for k in ITEMS:
    g = L[L["item"] == k]
    good = g[(g.v == "yes") & (g.then == g.now) & g.now.isin(["○", "×"])]
    redo = g[(g.then != "") & (g.now != "") & (g.then != g.now)]
    have = {a: sorted(good[good.now == a].id) for a in ("○", "×")}
    total = {a: sum(cur(k, i) == a for i in count_ids) for a in ("○", "×")}
    n_ans = sum(bool(cur(k, i)) for i in count_ids); none = n_ans < 0.9 * len(count_ids)          # 線の行の答えが無い項目は数えない
    short = {a: max(0, min(3, total[a] + len(have[a])) - len(have[a])) for a in ("○", "×")}
    for a in ("○", "×"):
        if short[a] and not none: need[k, a] = short[a]
    why = " / ".join(ONE[ONE["項目"] == k].apply(lambda r: f"{r['印']}:{r['理由の種類']}", axis=1))
    rows.append({"項目": k, "今の答え": f"無い・一部だけ({n_ans}行)" if none else "ある", "主の○": total["○"], "主の×": total["×"],
        "○で見た数": len(have["○"]), "×で見た数": len(have["×"]), "足りない○": "" if none else short["○"], "足りない×": "" if none else short["×"],
        "元から出ない": " ".join(a for a in ("○", "×") if not none and total[a] == 0), "元から出ない理由(step_ck_onesided)": why,
        "見直しの数": len(redo), "見直し(id:見た時→今)": " ".join(f"{r.id}:{r.then}→{r.now}" for r in redo.sort_values("id").itertuples()),
        "見たが当時か今の答えが取れない": int(((g.then == "") | (g.now == "")).sum()), "○で見た場面": " ".join(have["○"]), "×で見た場面": " ".join(have["×"]),
        "決まり(今)": NEW.get(k, dk.at[k, "決まり"]), "前の版(dk3)の文と違う": "違う" if k in NEW else "", "前の版の文": dk.at[k, "決まり"] if k in NEW else ""})

def spaced(x, n=40):
    return x if len(x) <= n else [x[round(j * (len(x) - 1) / (n - 1))] for j in range(n)]
seen = {k: set(L[(L["item"] == k)].id) for k in ITEMS}
cand = {}
for (k, a), n in need.items():
    c = [i for i in count_ids if cur(k, i) == a and i not in final and i not in seen[k]]
    cand[k, a] = spaced(c or [i for i in count_ids if cur(k, i) == a and i not in final])
pool = sorted(set().union(*cand.values())) if cand else []
left = dict(need); used = []; chosen = []
while left and pool:
    cover = lambda i: [(k, a) for (k, a) in left if cur(k, i) == a and i not in seen[k]]
    best = max(pool, key=lambda i: (len(cover(i)), -pool.index(i)))
    got_ = cover(best)
    if not got_: got_ = [(k, a) for (k, a) in left if cur(k, best) == a]
    if not got_: break
    pool.remove(best); used.append(best)
    for k, a in got_:
        chosen.append(dict(項目=k, 答え=a, id=best, 形=M.at[best, "形"])); left[k, a] -= 1
        if not left[k, a]: del left[k, a]

R = pd.DataFrame(rows)
note = f"# 実験。観測専用。手順FJ(code/step_fj_cover.py)。勝ち負けは読んでいない。今の答え: {now_src}。数える場面は dw7 の主 {len(count_ids)}。\n"
(T / "step_fj_cover.csv").write_text(note + R.to_csv(index=False), encoding="utf-8")
(T / "step_fj_need.csv").write_text(note + "# 絵はまだ描かない。最後の20の場面は入れていない。\n" + pd.DataFrame(chosen, columns=["項目", "答え", "id", "形"]).to_csv(index=False), encoding="utf-8")
h = pd.Series([v[0] for v in pics.values()]).value_counts().to_dict()
print("今の答え:", now_src)
print("絵(記録の行を絵ごと)", len(pics), "場面の取り方", h, "項目が無い", sum(not v[1] for v in pics.values()))
print(R[["項目", "今の答え", "主の○", "主の×", "○で見た数", "×で見た数", "足りない○", "足りない×", "見直しの数", "見たが当時か今の答えが取れない"]].to_string(index=False))
ok = R[(R["今の答え"] == "ある") & (R["足りない○"] == 0) & (R["足りない×"] == 0) & (R["元から出ない"] == "")]
print("○3×3そろう", len(ok), " ".join(ok.項目)); print("今の答え無し", " ".join(R[R.今の答え != "ある"].項目))
print("元から片方", [(r.項目, r.元から出ない) for r in R.itertuples() if r.元から出ない])
print("3つそろう:全部3以上", int(((R["○で見た数"] >= 3) & (R["×で見た数"] >= 3)).sum()), "見直しのある項目", int((R.見直しの数 > 0).sum()), "延べ", int(R.見直しの数.sum()))
print("need 場面", len(used), "行", len(chosen), "埋まらない", left)
