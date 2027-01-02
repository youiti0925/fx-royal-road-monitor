"""実験。観測専用 / READY通知不可 / 売買未使用。手順FN2: 数える調査フォルダの書類の下書きを表から作り直す。勝ち負けは読まない。
python -B step_fn_docs.py             つないだ表 tables/step_ck_items3.csv.gz から
python -B step_fn_docs.py <表の道>    試しの表から(書類の頭に「試し」と出る)
出す物: draft_count/ の CONDITIONS_USED_v2.csv・FIDELITY_v2.csv・ASSUMPTIONS_v2.csv・OWNER_SHEET_v2.md・COUNT_CHECK_v2.csv(数の数え直し)。前の下書きは変えない。
所有者の言葉・OK は書かない。門(scripts/)は読むだけ。"""
import csv
import gzip
import hashlib
import io
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]; TAB = HERE / "tables"; OUT = HERE / "draft_count"
sys.path.insert(0, str(ROOT / "scripts"))
import conditions_gate  # noqa: E402  (項目の一覧を読むだけ)
sys.path.insert(0, str(HERE / "code"))
import step_os8_where as W  # noqa: E402

OK, NG = "○", "×"


def read(p):
    op = gzip.open if str(p).endswith(".gz") else open
    with op(p, "rt", encoding="utf-8-sig", newline="") as h:
        return list(csv.DictReader(x for x in h if not x.startswith("#")))


def write(name, head, cols, rows):
    b = io.StringIO(); w = csv.DictWriter(b, cols, extrasaction="ignore", lineterminator="\n"); w.writeheader(); w.writerows(rows)
    (OUT / name).write_text(head + b.getvalue(), encoding="utf-8")


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def d15(new, main_ids, ids, table, trial):
    """絵の数え方は step_fx_d15.py の 1 つだけ(見た後に描き替わっていない・見た時の答え=今の答え・後で half にした物は除く)。
    -> (項目ごとの need の行, 項目ごとの合う絵の名前)。古い表で数えた物なら止まる。"""
    N = {r["項目"]: r for r in read(TAB / "step_fx_d15_need.csv")}
    assert set(ids) <= set(N), "step_fx_d15_need.csv に無い項目がある"
    old = [k for k in ids for a in (OK, NG) if int(N[k]["主の" + a]) != sum(new[i].get(k) == a for i in main_ids)]
    mark = sha(table)[:16]
    if not trial and (old or any(N[k].get("表の指紋") != mark for k in ids)):
        sys.exit("数えない: step_fx_d15 の表が今のつないだ表より古い。先に python3 -B code/step_fx_d15.py --check " + " ".join(old[:5]))
    seen = {}
    for r in read(ROOT / "docs/research/PIC_SEEN.csv"): seen.setdefault(r["picture"], set()).add(r["sha"])
    pics = {}
    for r in read(TAB / "step_fx_d15.csv"):
        if int(r["○の場面の数"]) + int(r["×の場面の数"]) == 0: continue
        p = ROOT / r["絵"]
        if not p.is_file() or sha(p)[:16] not in seen.get(r["絵"], ()): sys.exit(f"数えない: 見た後に絵が替わった {r['絵']}。step_fx_d15.py を流し直す")
        pics.setdefault(r["項目"], []).append(Path(r["絵"]).name)
    return N, pics


def zero_reason(k, a, sources):
    """どこにも 1 行も無い答えの理由。ZERO か、その項目の全部の形に one_answer_reason がある時だけ(どちらも 20 字以上)。"""
    if len(ZERO.get((k, a), "")) >= 20: return ZERO[k, a]
    mine = [r["one_answer_reason"].strip() for r in sources if r["column"] == k]
    return mine[0] if mine and all(len(x) >= 20 for x in mine) else ""


def where(plan, k, item_refs):
    """今の主の列を作る表とプログラム(TABLE_SOURCES.csv の今の出どころ)。昔の場所は、今の作りが読む部品でなければ「前の控え」。"""
    if not W.current(k): return "; ".join(f"前の控え {x}" for x in item_refs)
    ok = set().union(*[W.parts(s) for *_x, s in W.current(k)])
    part = [x for x in item_refs if re.sub(r".*/|\.py.*", "", x) in ok]
    return "; ".join([W.now_text(k)] + (["中で使う前の部品 " + part[0]] + part[1:] if part else []) + [f"前の控え {x}" for x in item_refs if x not in part])


def notes():
    """notes/ITEMS45_NOW.md から、項目ごとの節と、AI が決めた数字の表を読む。"""
    text = (HERE / "notes/ITEMS45_NOW.md").read_text(encoding="utf-8")
    sec = {m[1]: m[2] for m in re.finditer(r"^### (K\d\d)\n(.*?)(?=^### |^## |\Z)", text, re.M | re.S)}
    tail = text.split("## AI が決めた数字", 1)[1]
    rows = [[c.strip() for c in x.strip("|").split("|")] for x in tail.splitlines() if x.startswith("| K")]
    return sec, [r for r in rows if len(r) == 4]


# 比べる列がある決め(意味を確かめられない列は入れない): (名前, 表, 今の決めの列, 変えた形の列, 見る形)。同じ表の中で比べる
COMPARE = [
    ("K34 1.0倍", "step_dn3_k34", "K34_mid15", "K34_mid10", "e2"),
    ("K34 2.0倍", "step_dn3_k34", "K34_mid15", "K34_mid20", "e2"),
    ("K39 左右3本", "step_fb5_k39", "K39_左右2本_山谷", "K39_左右3本_山谷", ""),
    ("K57 抜かれた山も数える", "step_fr_cols", "K57_main", "K57_全部数える", ""),
    ("K27 山と谷の並びで見る", "step_dn5_k27b", "K27_line3", "K27_line2", "e2"),
    ("K40 前の数え方", "step_fg_k40", "K40_side", "K40_前の主", ""),
]
# 所有者に見せる文。項目 -> (決めた事, {変えた形の名前: 「〜にする」の文})。数は表から
SAY = {
    "K43": ("抜けた後の「戻り」の深さは、ふだんの値幅の0.3〜1倍なら良いとしています。",
            {"深さ÷抜けた動きの高さ(線から一番離れた所まで)が0.3〜1.0倍": "抜けた動きの高さの0.3〜1倍、にする", "深さ÷抜けた後に進んだ幅(抜けた足の終値から)が0.3〜1.0倍": "抜けた後に進んだ幅の0.3〜1倍、にする",
             "深さ÷5分足のATR が0.3〜1.0倍(場面の足のATRは今の形そのもの)": "5分足のふだんの値幅で測る形にする"}),
    "K39": ("波の山と谷は、左右2本のろうそくより高い(低い)所とします。", {"K39 左右3本": "左右3本にする"}),
    "K40": ("大きな線(4時間足や日足の山谷の値段)の前後3銭までを「線の所」とします。", {"5pips": "5銭にする"}),
    "K34": ("二つの山は、間の戻りがふだんの値幅の1.5倍以上なら「はっきりした形」とします。", {"K34 1.0倍": "1倍にする", "K34 2.0倍": "2倍にする"}),
    "K27": ("抜ける前の「力をためる」は、直前の10本の値幅がその前の10本より狭いことなどで見ます。", {"K27 山と谷の並びで見る": "山と谷の並びで見る形にする"}),
    "K57": ("利確の値段の前後3銭に、大事な値段(日足や4時間足の山谷、1円の区切り)があれば良いとします。", {"5pips": "5銭にする"}),
    "K03": ("大事な発表(米の雇用統計や日銀の会合など、日時の決まった物)の前後60分は良くないとします。", {"前後30分": "30分にする"}),
    "K06": ("急な大下げ(24時間で4時間足のふだんの値幅の3倍以上)の後は良くないとします。", {"2倍": "2倍にする", "4倍": "4倍にする"}),
    "K01": ("金利などの味方の材料と逆の材料が同じ数なら、良くないとします。", {"同じ数は○": "同じ数を良いにする"}),
    "K10": ("隠れた壁(入る先のすぐ近くにある日足や週足の山谷、きりの良い値段)は、ふだんの値幅の3倍以内を見ます。",
            {"2倍": "2倍にする", "4倍": "4倍にする", "50銭刻み": "50銭の区切りも壁にする"}),
    "K09": ("「大きな線に届いた」は、線からふだんの値幅の4分の1以内とします。", {"0.15倍": "0.15倍にする", "0.5倍": "半分にする"}),
    "K22": ("「斜めの線が近い」は、ふだんの値幅の2倍以内とします。", {"1倍": "1倍にする", "3倍": "3倍にする"}),
    "K23": ("「役割の変わった線が近い」は、ふだんの値幅の1倍より内側とします。", {"0.5倍": "半分にする", "2倍": "2倍にする"}),
    "K41": ("長いひげの足は、ひげが本体より長い物だけを合図とします。", {"反対のひげより長ければよい": "ひげが反対側のひげより長ければ合図にする"}),
    "K20": ("浅く割れただけで消した線は、入る値段のそば(ふだんの値幅の2倍以内)にあれば良くないとします。", {"1倍": "1倍にする", "3倍": "3倍にする"}),
}

# 主にその答えが 0 行で、ほかの行にも例が無い時の理由(決めの形から)
ZERO = {("K02", NG): "期間の日は全部予定表が覆っていて、時刻の分からない発言の日は「分からない」になる",
        ("K07", NG): "山と谷を記録できたかの項目で、記録できない場面は作らない(向きの良し悪しは別の項目)",
        ("K13", NG): "分類できたかだけの項目で、どの場面も分類できている",
        ("K17", NG): "型の線は触れと長さの条件を満たした物だけを場面にしている。型の無い場面は対象外",
        ("K44", NG): "指標を使わずに場面を作るので、指標で場面が消える事が無い",
        ("K47", NG): "項目の数を記録できたかの項目で、どの場面も記録できる",
        ("K48", OK): "8 つ全部が○の場面が無い(1 つでも×か分からないがある)",
        ("K52", NG): "損切りと利確を置けない場面は、数える場面にしていない",
        ("K54", NG): "損切りを置けない場面は、数える場面にしていない",
        ("K56", NG): "利確が損切りの 2 倍に足りない場面は、主に入れない"}


def checked_zero(new, main_ids, table):
    """K18 × と K28 × の 0 の理由(決めたのは設計者)。数は表と K28_CHECK_v2.csv(step_os8_k28.py)から。合わなければ理由にしない。"""
    out = {}
    o = [r for r in new.values() if r.get("K18") == OK]
    why = [r.get("K18_理由", "") for r in o]
    steep = sum("ほかの線は無い" in x or "より急な線は無い" in x or "一番急=○" in x for x in why)
    outer = sum("一番外から始まる=○" in x and "一番急=×" in x for x in why)
    before = sum(r.get("K18_前") == NG for r in read(TAB / "step_it2_cols.csv.gz"))
    # 理由の文の形: ほかに線が無い・より急な線は無い・一番急=○ は一番急。残りは「一番急=×・一番外=○」
    if o and steep + outer == len(o):
        out["K18", NG] = (f"線を引く時に、もう割れた線を外し(決め41・F730)、残りの中で一番急か一番外の線だけを選ぶので、×の線は場面にならない。○{len(o):,}行を1本ずつほかの線と比べ、"
                          f"一番急{steep:,}・一番外だけ{outer:,}。前は{before:,}行が×だったが、割れた線を相手に入れていた間違いだった")
    p = OUT / "K28_CHECK_v2.csv"
    if p.exists():
        c = read(p)[0]
        if c["表の指紋"] == sha(table)[:16] and int(c["主"]) == len(main_ids) and c["満たさない行"] == "0":
            out["K28", NG] = (f"場面は、実体の終値が線から普段の値幅の0.3本分以上外へ出て、次の足もさらに外で閉じた(資料K28)抜けからだけ作る。満たさない抜けは場面にならないので×の行は無い。"
                              f"主{int(c['主']):,}行を1分足から5分足を作り直して数え(閉じた足だけ)、満たさない行は{c['満たさない行']}。その場面の中で0.3本分外で閉じたのに次の足が続かず見送った足は{int(c['見送った足']):,}回"
                              f"(場面にならなかった抜けの数は今の表からは出ない)。確かめの足がまだ無い{c['まだ']}行は「まだ」で、主には{c['主のまだ']}行")
    return out


def main(path):
    trial = path != TAB / "step_ck_items3.csv.gz"
    assert path.exists(), f"表が無い {path}"
    new = {r["id"]: r for r in read(path)}
    M = {r["id"]: r for r in read(TAB / "step_dw7_main.csv.gz")}
    main_ids = [i for i, r in M.items() if r["組_合わせ"] == "主" and i in new]
    plan = read(TAB / "step_ck_plan3.csv"); sec, numbers = notes()
    core = {r["id"]: r for r in read(conditions_gate.CORE)}; ids = conditions_gate.required_ids()
    open_ = {}
    for d in read(ROOT / "docs/research/DEFECTS.csv"):
        if d["status"] == "open":
            for k in set(re.findall(r"K\d\d", d["what"])): open_.setdefault(k, []).append(d["id"])
    N15, pics = d15(new, main_ids, ids, path, trial); sources = read(HERE / "TABLE_SOURCES.csv")
    ZERO.update(checked_zero(new, main_ids, path))
    head = (f"# 下書き(手順FN2)。{'試しの表(つなぐ前の元の列)' if trial else 'つないだ表'} {path.name} から step_fn_docs.py が作った。"
            f"主 {len(main_ids)} 行。勝ち負けは読んでいない。所有者の OK は無い。\n")
    used, fid, lacks, examples = [], [], [], []
    for k in ids:
        answered = any(p["項目"] == k and p["種類"] in ("答え", "二段") for p in plan)
        vals = [new[i].get(k, "") for i in main_ids]; blank = vals.count("")
        lack = []
        if not answered or blank == len(vals): lack.append("主の列が無い")
        elif blank: lack.append(f"主の{blank}行が空")
        pic_lack, no_reason, why0 = [], [], []
        for a in (OK, NG):
            if not answered or blank == len(vals): break
            r = N15[k]
            if vals.count(a):
                if int(r["足りない" + a]): pic_lack.append(f"{a}の合うと確かめた絵の場面があと{r['足りない' + a]}つ")
            elif int(r["主の外の" + a]):
                if not int(r["外の見た" + a]):
                    ex = [(i, x.get("数える組", "")) for i, x in new.items() if i not in set(main_ids) and x.get(k) == a][:3]
                    examples += [dict(項目=k, 答え=a, id=i, 組=g) for i, g in ex]
                    pic_lack.append(f"{a}は主に0行。主の外の例の絵をまだ見ていない(例 {' '.join(i for i, _g in ex)})")
            elif k != "K59":
                z = zero_reason(k, a, sources)
                if not z: no_reason.append(f"{a}がどこにも0行で、理由が書けていない")
                elif (k, a) in (("K18", NG), ("K28", NG)): why0.append(f"{a}が0行の理由: {z}")
        lack += pic_lack + no_reason
        if k in open_: lack.append("直っていない不具合 " + " ".join(open_[k]))
        st = "no" if k == "K59" else "in" if not lack else "part"
        rest = ["数えた後に書く(所有者 M703)"] if k == "K59" else [x for x in lack if x not in pic_lack and not x.startswith("直っていない")]
        if lack or k == "K59": lacks.append(dict(id=k, 今足りない物="数えた後に書く" if k == "K59" else "。".join(lack), 不具合を閉じて絵がそろった後に残る物="。".join(rest)))
        note = "数えた後に書く(所有者 M703)" if k == "K59" else "。".join(lack) or f"主の列あり、○×の絵あり、直っていない不具合に名前なし"
        if why0: note += "。" + "。".join(why0)
        note += f"。主 ○{vals.count(OK)} ×{vals.count(NG)}"
        used.append(dict(id=k, in_reading=st, note=note, requirement=core[k]["requirement"]))
    state = {r["id"]: r for r in used}
    old_fid = {r["id"]: r for r in read(OUT / "FIDELITY_draft.csv")}
    for k, c in core.items():
        if k in state:
            refs = re.findall(r"[\w/]+\.py:[\d\-]+", sec.get(k, ""))
            seen = sorted(set(pics.get(k, [])))
            fid.append(dict(id=k, status="implemented" if state[k]["in_reading"] == "in" else "missing", where=where(plan, k, refs), note=state[k]["note"],
                            requirement=c["requirement"], quote=c["quote"], pictures=" ".join(seen)))
        else:
            o = old_fid.get(k, {})
            fid.append(dict(id=k, status="missing", where=o.get("where", ""), note="45項目の外。前の下書きの場所を写した(今は未確認)", requirement=c["requirement"], quote=c["quote"], pictures=""))

    # 決めた数字と、変えると主の何行が変わるか
    counts, check = {}, []
    for name, table, now, alt, form in COMPARE:
        p = TAB / f"{table}.csv.gz"
        t = {r["id"]: r for r in read(p)} if p.exists() else {}
        rows = [i for i in main_ids if i in t and now in t[i] and alt in t[i] and (not form or M[i]["形"] == form) and t[i][now] and t[i][alt]]
        if not rows: continue
        n = sum(t[i][now] != t[i][alt] for i in rows)
        counts[name] = dict(n=n, of=len(rows), up=sum(t[i][alt] == OK != t[i][now] for i in rows), down=sum(t[i][now] == OK != t[i][alt] for i in rows), src=f"{table}:{now}→{alt}")
        # 数え直し(別の書き方: 組にして集合で引く)
        a = {(i, r.get(now)) for i, r in t.items() if i in set(rows)}; b = {(i, r.get(alt)) for i, r in t.items() if i in set(rows)}
        check.append(dict(数=f"{name} 変わる行", 一回目=n, 二回目=len(a - b)))
    ass = []
    var = read(TAB / "step_fn3_variants.csv") if (TAB / "step_fn3_variants.csv").exists() else []
    done = [v for v in var if v["主の×→○"] != "" and not v.get("印", "").startswith("古い控え")]          # 控えが古い行の数は紙に出さない
    moved = lambda v: int(v["主の×→○"]) + int(v["主の○→×"]) + int(v["そのほかの変化"])
    text = lambda v: f"{v['変えた数字']}: {moved(v)}行(×→○ {v['主の×→○']}、○→× {v['主の○→×']}、比べた主 {v['比べた主']})"
    used_var = set()
    for item, value, material, _ in numbers:
        keys = [c for c in counts if c.split()[0] in item.split("・")]
        changed = " / ".join(f"{c.split(' ', 1)[1]}: {counts[c]['n']}行(○が+{counts[c]['up']} -{counts[c]['down']}、比べた主 {counts[c]['of']})" for c in keys)
        for v in done:
            if v["項目"] in item.split("・"): changed = " / ".join(x for x in (changed, text(v)) if x); used_var.add(v["項目"])
        ass.append(dict(item=item, value=value, basis="ai_assumption", quote="", where_used=where(plan, item.split("・")[0], []), 資料=material,
                        変えると変わる主の行=changed or "数えていない(表に比べる列が無い)", 比べた列=" / ".join(counts[c]["src"] for c in keys), 所有者の答え="", 出どころ="ITEMS45_NOW の今の表"))
    for k in dict.fromkeys(v["項目"] for v in done if v["項目"] not in used_var):
        vs = [v for v in done if v["項目"] == k]
        ass.append(dict(item=k, value=vs[0]["決めた数字"], basis="ai_assumption", quote="", where_used=where(plan, k, []), 資料="", 変えると変わる主の行=" / ".join(map(text, vs)),
                        比べた列="step_fn3_variants.csv", 所有者の答え="", 出どころ="手順FN3"))
    for r in read(OUT / "ASSUMPTIONS_draft.csv") + read(OUT / "assump_add_v5.csv"):      # assump_add は手順OS6(step_os4_sheet.py が書く)
        if r["basis"] != "ai_assumption" or re.search(r"主[0-9]|重ね[0-9]", r["value"]): continue
        ass.append(dict(r, 資料=r.get("note", ""), 変えると変わる主の行="数えていない", 比べた列="", 所有者の答え="", 出どころ=r.get("出どころ") or "前の下書き(今の決まりと合うか未確認)"))

    for r in ass:                                                     # 前の下書きから足した行の場所も、今の作りに直す
        ks = [k for k in W.keys(r["item"]) if W.current(k)]
        if ks and {s for k in ks for *_x, s in W.current(k)} - W.refs(r["where_used"])[1]: r["where_used"] = W.rewrite(r["where_used"], ks, W.P)

    # 所有者の 1 枚: 同じ決めは 1 つ。変わる行の多い順。K43 の深さは必ず入れる。多くて 10 個
    options = {}
    for v in done: options.setdefault(v["項目"], []).append((v["変えた形"] if "変えた形" in v else v["変えた数字"], moved(v), int(v["主の×→○"]), int(v["主の○→×"]), int(v["比べた主"])))
    for name, key in (("K34 1.0倍", "K34"), ("K34 2.0倍", "K34"), ("K39 左右3本", "K39"), ("K27 山と谷の並びで見る", "K27")):
        if name in counts: c = counts[name]; options.setdefault(key, []).append((name, c["n"], c["up"], c["down"], c["of"]))
    cand = []
    for key, (what, words) in SAY.items():
        got = [(words[n], *rest) for n, *rest in options.get(key, []) if n in words]
        if got: cand.append((max(g[1] for g in got), key, what, got))
    cand.sort(key=lambda c: -c[0])
    top = cand[:10]
    if not any(c[1] == "K43" for c in top) and any(c[1] == "K43" for c in cand): top = top[:9] + [c for c in cand if c[1] == "K43"]
    said = [(what, "".join(f"{w}と、{of}回のうち{n}回で答えが変わります(良くないから良いへ{up}、良いから良くないへ{down})。" for w, n, up, down, of in got), n0) for n0, _k, what, got in top]
    sheet = [f"# これは私(AI)が決めた数字です。よいですか(下書き{'。試しの数' if trial else ''}。まだ送っていません)", ""]
    for n, (a, b, _) in enumerate(said, 1): sheet += [f"{n}. {a}", f"   {b}", ""]
    (OUT / "OWNER_SHEET_v2.md").write_text("\n".join(sheet), encoding="utf-8")

    write("LACK_v2.csv", head, ["id", "今足りない物", "不具合を閉じて絵がそろった後に残る物"], lacks)
    write("PIC_EXAMPLES_v2.csv", head, ["項目", "答え", "id", "組"], examples)
    left = [r["id"] for r in lacks if r["不具合を閉じて絵がそろった後に残る物"]]
    print("不具合を全部閉じ、絵がそろったと仮に置いても残る項目", len(left), left, "| 主の外の例を描く場面", len(examples))
    write("CONDITIONS_USED_v2.csv", head, ["id", "in_reading", "note", "requirement"], used)
    write("FIDELITY_v2.csv", head, ["id", "status", "where", "note", "requirement", "quote", "pictures"], fid)
    write("ASSUMPTIONS_v2.csv", head, ["item", "value", "basis", "quote", "where_used", "資料", "変えると変わる主の行", "比べた列", "所有者の答え", "出どころ"], ass)
    # 書いた数を、書いたファイルから読み直して、別の数え方と照らす
    back = read(OUT / "CONDITIONS_USED_v2.csv"); tally = {s: sum(r["in_reading"] == s for r in back) for s in ("in", "part", "no")}
    for s in tally: check.append(dict(数=f"CONDITIONS {s}", 一回目=sum(r["in_reading"] == s for r in used), 二回目=tally[s]))
    check.append(dict(数="項目の合計", 一回目=sum(tally.values()), 二回目=len({r["id"] for r in core.values() if r["step"] != "process" and r["kind"] != "show_owner"})))
    check.append(dict(数="主の行", 一回目=len(main_ids), 二回目=len({i for i in new if M.get(i, {}).get("組_合わせ") == "主"})))
    for r in used:
        m = re.search(r"主 ○(\d+) ×(\d+)", r["note"]); col = [new[i].get(r["id"]) for i in set(main_ids)]
        check.append(dict(数=f"{r['id']} 主の○×", 一回目=f"{m[1]}/{m[2]}", 二回目=f"{sum(v == OK for v in col)}/{sum(v == NG for v in col)}"))
    for c in check: c["違い"] = "" if str(c["一回目"]) == str(c["二回目"]) else "違う"
    write("COUNT_CHECK_v2.csv", head, ["数", "一回目", "二回目", "違い"], check)
    print("in / part / no =", tally["in"], "/", tally["part"], "/", tally["no"], "| in:", " ".join(r["id"] for r in used if r["in_reading"] == "in"))
    print("足りない理由ごとの項目数", {w: sum(w in r["note"] for r in used) for w in ("主の列が無い", "行が空", "○の場面が", "×の場面が", "直っていない不具合")})
    print("決めた数字", len(ass), "行(比べて数えた", sum("行(" in a["変えると変わる主の行"] for a in ass), ") 所有者の紙", len(said), "個 | 数え直し", len(check), "個のうち違い", sum(bool(c["違い"]) for c in check))


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else TAB / "step_ck_items3.csv.gz")
