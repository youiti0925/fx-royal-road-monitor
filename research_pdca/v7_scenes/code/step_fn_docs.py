"""実験。観測専用 / READY通知不可 / 売買未使用。手順FN2: 数える調査フォルダの書類の下書きを表から作り直す。勝ち負けは読まない。
python -B step_fn_docs.py             つないだ表 tables/step_ck_items3.csv.gz から
python -B step_fn_docs.py <表の道>    試しの表から(書類の頭に「試し」と出る)
出す物: draft_count/ の CONDITIONS_USED_v2.csv・FIDELITY_v2.csv・ASSUMPTIONS_v2.csv・OWNER_SHEET_v2.md・COUNT_CHECK_v2.csv(数の数え直し)。前の下書きは変えない。
所有者の言葉・OK は書かない。門(scripts/)は読むだけ。"""
import csv
import gzip
import io
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]; TAB = HERE / "tables"; OUT = HERE / "draft_count"
sys.path.insert(0, str(ROOT / "scripts"))
import conditions_gate  # noqa: E402  (項目の一覧を読むだけ)

OK, NG = "○", "×"
IDS = re.compile(r"(?<![A-Z])(?:BL\d{4}(?:_cf)?|[XR]\d{4})")
VERDICT = ("program_matches_eye", "match", "matches_eye", "ok", "answer_matches_eye")


def read(p):
    op = gzip.open if str(p).endswith(".gz") else open
    with op(p, "rt", encoding="utf-8-sig", newline="") as h:
        return list(csv.DictReader(x for x in h if not x.startswith("#")))


def write(name, head, cols, rows):
    b = io.StringIO(); w = csv.DictWriter(b, cols, extrasaction="ignore", lineterminator="\n"); w.writeheader(); w.writerows(rows)
    (OUT / name).write_text(head + b.getvalue(), encoding="utf-8")


def pictures(new):
    """LOOK の表で「合う=yes」の絵。-> {項目: {"○": [絵], "×": [絵]}}。項目は item の欄か絵の名前、場面は絵の名前と見えた事の id。今の答えで○×に分ける。"""
    got = {}
    for p in sorted(TAB.glob("LOOK_*.csv")):
        for r in read(p):
            col = next((c for c in VERDICT if c in r), None)
            if not col or (r.get(col) or "").strip() != "yes": continue
            pic = r.get("picture") or r.get("pic") or ""; name = Path(pic).name
            items = set(re.findall(r"K\d\d", (r.get("item") or "") + " " + name))
            ids = set(IDS.findall(" ".join(str(v) for k, v in r.items() if k and v)))
            for k in items:
                for i in ids:
                    for j in (i, i + "_cf"):
                        a = new.get(j, {}).get(k)
                        if a in (OK, NG): got.setdefault(k, {}).setdefault(a, []).append(name)
    return got


def where(plan, k, item_refs):
    """今の主の列を作るプログラムの ファイル:行(列の名前が最初に出る行)。"""
    out = []
    for p in plan:
        if p["項目"] != k or p["種類"] not in ("答え", "二段"): continue
        table, col = p["元の表"], p["列"]
        files = [f for f in (HERE / "code" / f"{table}.py", HERE / "code" / f"{table}_by_designer.py") if f.exists()]
        if not files: out.append(f"(表 {table}:{col}。作るプログラムの名前が表と違う=未確認)"); continue
        f = files[0]; lines = f.read_text(encoding="utf-8").splitlines()
        want = (f"def {col}(",) if p["種類"] == "二段" else (col, k)
        n = next((n for w in want for n, x in enumerate(lines, 1) if w in x), None)
        s = f"{f.relative_to(ROOT)}:{n}" if n else f"{f.relative_to(ROOT)}(行は未確認)"
        if s not in out: out.append(s)
    return "; ".join(out + [f"前の控え {x}" for x in item_refs])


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
    pics = pictures(new)
    head = (f"# 下書き(手順FN2)。{'試しの表(つなぐ前の元の列)' if trial else 'つないだ表'} {path.name} から step_fn_docs.py が作った。"
            f"主 {len(main_ids)} 行。勝ち負けは読んでいない。所有者の OK は無い。\n")
    used, fid = [], []
    for k in ids:
        answered = any(p["項目"] == k and p["種類"] in ("答え", "二段") for p in plan)
        vals = [new[i].get(k, "") for i in main_ids]; blank = vals.count("")
        have = pics.get(k, {})
        lack = []
        if not answered or blank == len(vals): lack.append("主の列が無い")
        elif blank: lack.append(f"主の{blank}行が空")
        zero = []
        for a in (OK, NG):
            if have.get(a): continue
            if answered and blank < len(vals) and not vals.count(a):
                ex = next((f"{i}({r.get('数える組', '')})" for i, r in new.items() if r.get(k) == a), "")
                why = f"例は {ex}。この例の絵はまだ見ていない" if ex else ZERO.get((k, a), "この形で起きない理由はまだ書けていない")
                zero.append(f"{a}は主に0行({why})")
                if ex: lack.append(f"{a}は主に0行で、例の絵を見ていない")
                else: lack.append(f"{a}は主に0行で、絵で確かめられない")
            else: lack.append(f"{a}の場面が合うと確かめた絵が無い")
        if k in open_: lack.append("直っていない不具合 " + " ".join(open_[k]))
        st = "no" if k == "K59" else "in" if not lack else "part"
        note = "数えた後に書く(所有者 M703)" if k == "K59" else "。".join(lack) or f"主の列あり、○×の絵あり、直っていない不具合に名前なし"
        if zero and k != "K59": note += "。" + "。".join(zero)
        note += f"。主 ○{vals.count(OK)} ×{vals.count(NG)}"
        used.append(dict(id=k, in_reading=st, note=note, requirement=core[k]["requirement"]))
    state = {r["id"]: r for r in used}
    old_fid = {r["id"]: r for r in read(OUT / "FIDELITY_draft.csv")}
    for k, c in core.items():
        if k in state:
            refs = re.findall(r"[\w/]+\.py:[\d\-]+", sec.get(k, ""))
            seen = sorted({n for v in pics.get(k, {}).values() for n in v})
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
    done = [v for v in var if v["主の×→○"] != ""]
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
    for r in read(OUT / "ASSUMPTIONS_draft.csv"):
        if r["basis"] != "ai_assumption" or re.search(r"主[0-9]|重ね[0-9]", r["value"]): continue
        ass.append(dict(r, 資料=r.get("note", ""), 変えると変わる主の行="数えていない", 比べた列="", 所有者の答え="", 出どころ="前の下書き(今の決まりと合うか未確認)"))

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
