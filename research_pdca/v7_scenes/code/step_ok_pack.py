"""王道を 1 回数える前の書類(study_gate.py が読む物)を作る。勝ち負けは読まない。門は変えない。
python3 -B step_ok_pack.py build OUT        下書きから PREREG・FIDELITY・ASSUMPTIONS・SOURCES・DESIGN・charts を作る
python3 -B step_ok_pack.py ok M779 OUT      所有者の返事(その番号の言葉)を読み、足りている時だけ承認と免除を書く
ok で「所有者の決め」に替えるのは、所有者に見せた紙に載っている行だけ(対応表 owner_sheet_v6_assump.csv の紙の番号)。
1 行でも載っていないか、build の後に紙か対応表が替わっていたら止まる。
OUT は調査フォルダ(research_pdca/oudo1)。ok は OUT の隣の v7_scenes に OWNER_EXEMPT・OWNER_COUNT_NO・CONDITIONS_USED も作る。
順番: build → コミット(絵・PREREG・owner_messages.txt)→ 所有者の返事を時刻つきの見出しで足す → ok → コミット → study_gate.py OUT"""
import ast
import collections
import csv
import gzip
import hashlib
import io
import re
import shutil
import sys
from pathlib import Path

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[3]
V = "research_pdca/v7_scenes"
DRAFT = REPO / V / "draft_count"
TABDIR = REPO / V / "tables"
MESSAGES = REPO / "research_pdca/materials/owner_messages.txt"
# 型の見本と、山と谷の見本(絵を描き直したら版の番号だけ替える)
SAMPLE_VER = dict(SHAPE_01="v3", SHAPE_02="v4", SWING_01="v5", SWING_02="v5")
SAMPLES = [f"docs/research/v7_scenes/step_sp/{n}_{v}.png" for n, v in SAMPLE_VER.items()]
CHARTS = [f"docs/research/v7_scenes/step_bn_owner/OWN_0{i}_v3.png" for i in range(1, 7)] + SAMPLES + ["docs/research/v7_scenes/step_la/HABA_01_v3.png"]      # K37 の幅の絵
C = f"{V}/code/"

# 項目の答えを作っている場所(AI が選んだ。点検役が 1 行ずつ開いて確かめる物)。関数名が無い物は「# Kxx」の印の行を探す
# 番号 -> 場所(root は research_pdca)。(役, "ファイル:関数" か "ファイル")。役: 決=答えを決める所・部=元になる部品・出=結果に出す所。
# 2027-01-02 に 7 人が資料の要求と 1 行ずつ照らした答えを、関数を開いて確かめて直した。どの場所にも「# Kxx」の印が要る(無ければ where_of が止まる)。
S, V = "v7_scenes/code/", "v7_reading/code/read.py"
SIMPLE = {
    "K02": "step_bn_items.py:k02_k05", "K03": "step_dw6_k03_by_designer.py:main", "K05": "step_ck_merge.py:k05_ann",
    "K10": "step_dw6_k10.py:one", "K11": "step_bh_table.py:bar_cols", "K15": "step_bf3_table.py:derive", "K18": "step_it2.py:main",
    "K20": "step_tr3_cols.py:k20_new", "K22": "step_tr_k23k22.py:k22", "K24": "step_wk2.py:one", "K33": "step_fs4.py:state3",
    "K34": "step_fs11.py", "K36": "step_gb2.py:K36All", "K37": "step_ck_stage2.py:axes3", "K38": "step_fs4.py:k38",
    "K41": "step_wk2.py:one", "K42": "step_fr5_brk.py:k42", "K45": "step_fr8.py:k45_one", "K47": "step_ck_stage2.py:k47",
    "K48": "step_ck_stage2.py:k48", "K49": "step_ck_stage2.py:k49", "K50": "step_ck_stage2.py:k50", "K53": "step_fc2.py:k53",
    "K55": "step_ei.py:repair", "K56": "step_ei.py:ratio", "K60": "royal_count.py:papers", "K61": "royal_count.py:gates",
    "K62": "royal_count.py:papers", "K64": "royal_count.py:head", "K67": "royal_count.py:before", "K68": "royal_count.py:scope",
    "K69": "royal_count.py:weak"}
# K23 は決め91(場面の線 = 入る根拠の線)の表につないだ。答えは step_sl_k23.py の write が step_tr5_k23 の式で作る。
SPOTS = {k: [("決", S + v)] for k, v in SIMPLE.items()}
SPOTS["K23"] = [("決", S + "step_sl_k23.py:write"), ("部", S + "step_tr5_k23.py:answer")]
SPOTS["K07"] = [("決", "v7_items/code/items.py:k07")]


def _at(role, spec):
    return (role, spec if spec.startswith("v") or spec.startswith("missing") else S + spec)


def _spots(key, *rows):
    SPOTS[key] = [_at(r, x) for r, x in rows]


_spots("K01", ("決", "step_tr_k06k01.py:k01_answer"), ("部", "v7_checks/code/checks.py:k01"), ("部", "step_tr_k06k01.py:run"))
_spots("K04", ("決", "step_dw6_k03_by_designer.py:main"), ("出", "royal_count.py:head"))
_spots("K06", ("決", "step_tr_k06k01.py:k06_answer"), ("部", "step_tr_k06k01.py:traded24"), ("部", "step_tr_k06k01.py:measure"), ("決", "step_tr2_k06_by_designer.py"))
_spots("K08", ("決", "step_bh_table.py:bar_cols"))
_spots("K09", ("決", "step_gb2.py:out"), ("決", "step_gb5_83.py:assemble"), ("部", "step_gb2.py:reach"))
_spots("K12", ("決", "step_bh_table.py:bar_cols"), ("出", "step_ed_report.py:add_tf"), ("出", "step_ed_report.py:one_group"))
_spots("K13", ("決", "step_ck_build.py:run_line"), ("決", "step_bx_fix.py"), ("部", "step_bi_table.py:k13"), ("部", V + ":shape_info"))
_spots("K14", ("決", "step_fr8.py:k14_one"), ("部", "step_fa2_cols.py:level"))
_spots("K16", ("決", V), ("部", V + ":pivots"))
_spots("K17", ("決", "step_bf2_table.py:derive"), ("決", "step_fa_cols.py:one"), ("部", "v7_items/code/items.py:k17"))
for _k in ("K19", "K21"):
    _spots(_k, ("決", "v6/code/v6h.py:line_of_side"), ("部", "v7_items/code/items.py:owner_lines"))
_spots("K25", ("決", "step_fs12.py:one"), ("決", "step_fs13.py:k25_now"), ("部", "step_fs11.py:conv"), ("部", "step_fs12.py:inside54"))
_spots("K26", ("決", V + ":state_of"), ("部", V))
_spots("K27", ("決", "step_fr5_brk.py:one"), ("部", "step_fr5_brk.py:k27"), ("部", "step_fo_cols.py:k27_tri"))
_spots("K28", ("決", "step_fr6_cols.py:core"), ("決", "step_fr6_cols.py:table"))
_spots("K29", ("決", "step_gb2.py:out"))
_spots("K30", ("決", "step_gb2.py:out"), ("部", "step_ck_stage2.py:axis_n"), ("出", "step_ed_report.py:one_group"))
_spots("K31", ("決", "step_gb2.py:out"), ("部", "step_gb2.py:band"), ("部", "step_gb2.py:wave_of"), ("部", V + ":wave_big"))
_spots("K32", ("決", V + ":wave_big"), ("部", "step_gb2.py:wave_of"), ("部", "step_gb2.py:band"))
_spots("K35", ("決", V + ":necks"), ("決", "step_cc_neck.py:neck_cols"))
_spots("K39", ("決", "step_fs4.py:one"), ("部", "step_fb5.py:skel"), ("部", "step_fs11.py:new_types"))
_spots("K40", ("決", "step_gb2.py:k40_eval"), ("決", "step_gb2.py:out"), ("決", "step_gb5.py:assemble"))
_spots("K43", ("決", "step_fr8_cols.py:measure"), ("出", "step_bn_common.py"), ("出", "step_ed_report.py:report"))
_spots("K44", ("決", "step_fi2_k44.py:main"), ("部", "step_be_k44.py:block"), ("部", "step_bn_items2.py:run_k44"))
_spots("K46", ("決", "missing_items/code/items.py:indicators"), ("決", "missing_items/code/items.py:market_state"))
_spots("K51", ("決", "step_ck_stage2.py:axis_n"), ("部", "step_ck_stage2.py:k49"), ("部", "step_ck_stage2.py:k47"))
_spots("K52", ("決", "step_ck_build.py:price_stage"), ("決", "step_ck_build.py:run_line"), ("部", "step_dw5b.py"), ("出", "royal_count.py:sealed"))
_spots("K54", ("決", "step_ck_build.py:price_stage"), ("部", "step_ei.py:line_stops"), ("部", "step_ba3_table.py:swing_stop"))
_spots("K57", ("決", "step_tr_k57.py:row"), ("部", "step_fr_cols.py:one"), ("部", "step_cy_build.py:nearest"), ("部", "step_tr3_cols.py:k57_new"))
_spots("K58", ("決", "step_cy_build.py:walls"), ("決", "royal_engine_by_designer.py:sim"), ("決", "step_ed_report.py:money"), ("部", "step_dw6_k10.py:old_weeks"))
_spots("K63", ("決", "royal_count.py:papers"), ("出", "royal_count.py:head"))
_spots("K65", ("決", "step_bn_common.py:breakeven"), ("出", "step_ed_report.py:basic"), ("出", "step_cost_side.py:table"), ("出", "step_go_money.py:be"))
_spots("K66", ("出", "step_ed_report.py:report"), ("出", "step_go_money.py:report"), ("部", "step_bn_common.py"), ("部", "step_ed_report.py:main_numbers"))
_spots("K70", ("出", "royal_count.py:head"), ("部", "step_cost_side.py:main"))
# 決め 92〜100(2027-01-02)の新しいプログラム。前からの場所は部品としてそのまま残し、新しく答えを決める所を足す。
# ファイルか「# Kxx」の印が無い間は place() が止まる。
def _more(key, *rows):
    have = SPOTS.get(key, [])
    SPOTS[key] = have + [x for x in (_at(r, f) for r, f in rows) if x not in have]


_more("K08", ("決", "step_gb7.py:k08_one"), ("部", "step_gb7.py:h4_held"))                     # 決め99
_more("K31", ("決", "step_gb7.py:h4_held"), ("部", "step_gb6.py:wave93"))                       # 決め93・99
_more("K36", ("決", "step_gb7.py:zones98"))                                                    # 決め98
_more("K29", ("決", "step_gb7.py:zones98"), ("部", "step_gb7.py:use"))                          # 決め92・93・98・99
_more("K30", ("決", "step_gb7.py:zones98"), ("部", "step_gb7.py:use"))
_more("K09", ("決", "step_gb6.py:far_code"), ("部", "step_gb6.py:wave93"), ("決", "step_gb7.py:pull"))      # 決め93・97〜99
_more("K40", ("決", "step_gb6.py:far_code"), ("部", "step_gb6.py:wave93"), ("決", "step_gb7.py:pull"))
_more("K23", ("部", "step_k23_gb6.py:sl"))                                                     # K36 が替わった時の作り直し
_more("K25", ("決", "step_bi25.py:fix_path"), ("部", "pivots_tie_by_designer.py:pivots"))       # 決め92・96
_more("K27", ("決", "step_bi27.py:one"), ("部", "pivots_tie_by_designer.py:pivots"))            # 決め92・94
_more("K57", ("決", "step_bi57.py:measure"), ("部", "pivots_tie_by_designer.py:pivots"))        # 決め92
_more("K39", ("決", "step_bi39.py:reorder"))                                                   # 決め100
_more("K12", ("部", "step_gb7.py:h4_held"), ("部", "step_bh2_table.py:vals"))             # 決め99 を入れた足の流れ
for _k in ("K47", "K48", "K50"):
    _more(_k, ("決", "step_ck_stage3.py:todoke"))                                              # 決め95
# 確かめ方の証拠の今の版(門は場所にプログラムしか認めないので、FIDELITY の note に書く)
_SP = " ".join(SAMPLES) + " research_pdca/v7_scenes/notes/step_sp_oldapp.md"
EVIDENCE = {"K13": _SP, "K14": "tests/test_k14_wick.py", "K38": "research_pdca/v7_scenes/notes/K38_KATA_ICHIRAN_v2.md", "K39": _SP}
_TIE = "research_pdca/v7_scenes/code/pivots_tie_by_designer.py(決め92 の共通の山谷)"
for _k in "K10 K09 K40 K36 K29 K30 K31 K23 K33 K34 K38 K39 K13 K15 K07 K08 K14".split():
    EVIDENCE[_k] = (EVIDENCE.get(_k, "") + " " + _TIE).strip()
ROLE = {"決": "決める所", "部": "元になる部品", "出": "結果に出す所"}

PAPERS = ("OWNER_SHEET_v6_plain.md", "OWNER_SHEET_v6_list.md")          # 所有者に見せる紙 2 つ
TABLES = ("owner_sheet_v6_assump.csv", "owner_sheet_v6_map.csv")          # 紙の番号との対応表
FIVE = ["item", "value", "basis", "quote", "where_used"]

# 下書きの basis「doctrine」は門に無い。文字どおり資料にある文に替えて material にする(値は変えない)
DOCTRINE = {"抜けた後の戻りの回数と深さ": "深さ ATR×0.3〜1.0、戻り回数は1〜2回が理想", "戻りの帯の割合": "50-61.8% プライムゾーン",
            "介入の帯より上の値段": "158-162帯 = 介入警戒、162超 = 介入リスク極大。"}

SOURCES = """# 読んだ資料

行の初めが「- 」の物は、読んだ記録がある物。どこまで読んだかを横に書く。

- `research_pdca/materials/CORE.csv` — 70 行全部(手順BQ・この書類を作った係)。
- `research_pdca/materials/LEDGER.md` — まとめ役が書いた台帳。CORE の一覧は追記分(12 章)まで読んで作ったと CORE.md にある。手順BQ が読んだのは初めの部分だけ。
- `research_pdca/materials/owner_messages.txt` — M001〜M161 は全部(LEDGER の追記)。M162〜M778 は全部(この書類を作った係)。
- `research_pdca/materials/owner_decisions.md` — 532 行全部(この書類を作った係)。
- `research_pdca/materials/OWNER_TRADE_RULES.md` — 全部(手順BQ・この書類を作った係)。
- `research_pdca/materials/drive/owner_10steps_テキスト.txt` — 247 行全部(LEDGER の追記)。
- `research_pdca/materials/drive/人間の王道チャート認識を高再現性で実装する設計報告.txt` — 文字にした物は全部(LEDGER の追記)。表は崩れている。PDF の紙面は開いていない。
- `research_pdca/materials/drive/masterclass_technical/READING.md` — スライド 20 枚を絵として読んだ書き写し(LESSONS 7)。
- `research_pdca/materials/drive/masterclass_roadmap/READING.md` — スライド 16 枚を絵として読んだ書き写し(LESSONS 7)。
- `docs/doctrine_v7.md` — 869 行全部(LEDGER の追記)。

## 読んでいない・分からない

次の物は、全部読んだ記録が無い。
CORE.md の全文。owner_images の 7 枚(見た記録は一部だけ)。
owner_messages_compaction_summaries.txt と owner_messages_raw_all.txt。drive の ai_fx・bb_playbook・scalp_1man・scalp_bb1m・sma_1h・smc。
docs/research/RESULTS_LEDGER.md(手順BQ は読んでいない)。
"""


def stop(*why):
    sys.exit("止まる(何も書いていない):\n  " + "\n  ".join(why))


def read_csv(path):
    text = path.read_text(encoding="utf-8-sig").splitlines(True)
    return list(csv.DictReader(x for x in text if not x.startswith("#")))


def write_csv(path, rows, cols):
    buf = io.StringIO()
    w = csv.DictWriter(buf, cols, lineterminator="\n", extrasaction="ignore")
    w.writeheader(); w.writerows(rows)
    path.write_text(buf.getvalue(), encoding="utf-8")


def core():
    return read_csv(REPO / "research_pdca/materials/CORE.csv")


def place(spec, key, shared):
    """spec="ファイル[:関数]"(research_pdca から)。印「# key」がその関数(無ければ関数の外)に無ければ止まる。
    -> "research_pdca/ファイル:関数"。同じ関数を 3 個より多い番号が使う時と関数が無い指定は、印の行の番号にする。"""
    name, _, func = spec.partition(":")
    path = REPO / "research_pdca" / name
    if not path.is_file():
        stop(f"{key}: {name} が無い")
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    nodes = [n for n in ast.walk(ast.parse(text)) if isinstance(n, (ast.FunctionDef, ast.ClassDef))]
    if func:
        hit = sorted((n for n in nodes if n.name == func), key=lambda n: n.lineno)
        if not hit:
            stop(f"{key}: {name} に関数 {func} が無い")
        inside = range(max(1, hit[0].lineno - 3), hit[0].end_lineno + 1)
    else:
        used = {i for n in nodes for i in range(n.lineno, n.end_lineno + 1)}
        inside = [i for i in range(1, len(lines) + 1) if i not in used]
    tag = [i for i in inside if re.search(rf"\b{key}\b", lines[i - 1].partition("#")[2])]
    if not tag:
        stop(f"{key}: 印と関数が合わない({spec} に「# {key}」が無い)")
    rel = f"research_pdca/{name}"
    return f"{rel}:{func}" if func and shared[spec] <= 3 else f"{rel}:{tag[0]}"


def places(key):
    """-> [(役, "research_pdca/…:関数か行")]"""
    shared = collections.Counter(x for rows in SPOTS.values() for _r, x in rows)
    return [(role, place(spec, key, shared)) for role, spec in SPOTS[key]]


def where_of(key):
    return ";".join(x for _role, x in places(key))


def roles(key):
    got = places(key)
    got_ev = f" / 証拠: {EVIDENCE[key]}" if key in EVIDENCE else ""
    return " / ".join(f"{ROLE[r]}: " + " ".join(x for q, x in got if q == r) for r in ROLE if any(q == r for q, _x in got)) + got_ev


def programs():
    """PREREG に並べるプログラム(道は repo の一番上から)。"""
    code = REPO / C
    gated = [C + p.name for p in sorted(code.glob("*.py")) if "require(" in (t := p.read_text(encoding="utf-8")) and "study_gate" in t]
    base = [C + n for n in ("royal_count.py", "royal_engine_by_designer.py", "step_ed_engine.py", "step_ed_report.py")]
    return sorted(set(gated) | set(base) | {"research_pdca/" + x.split(":")[0] for rows in SPOTS.values() for _r, x in rows})


def sha16(path):
    """.gz は中身の指紋(追記 33 の書き方と同じ)。"""
    data = path.read_bytes()
    return hashlib.sha256(gzip.decompress(data) if path.suffix == ".gz" else data).hexdigest()[:16]


def few():
    """数える表の主の行で、○ か × が 30 回に足りない項目(○× の数だけ。勝ち負けは読まない)。"""
    sys.path.insert(0, str(REPO / "scripts"))
    import conditions_gate
    with gzip.open(TABDIR / "step_ck_items3.csv.gz", "rt", encoding="utf-8") as f:
        rows = [r for r in csv.DictReader(x for x in f if not x.startswith("#")) if r["数える組"] == "主"]
    ids = conditions_gate.required_ids()
    lo = [k for k in ids if sum(r.get(k) == "○" for r in rows) < 30]
    lx = [k for k in ids if k not in lo and sum(r.get(k) == "×" for r in rows) < 30]
    return f"○ が足りない {' '.join(lo) or '無し'}、× が足りない {' '.join(lx) or '無し'}"


TABLE_NAMES = ("step_ck_items3.csv.gz", "step_dw7_main.csv.gz")


def tables_unchanged(out):
    design = (out / "DESIGN.md").read_text(encoding="utf-8")
    bad = [n for n in TABLE_NAMES if f"- {n}: {sha16(TABDIR / n)}\n" not in design]
    if bad:
        stop("build の後に数える表が替わった(または指紋が無い): " + " ".join(bad))


def build(out):
    if (out / "OWNER_APPROVAL.md").exists():
        stop("承認がもうある。PREREG や絵を作り直すと承認は無効になる。消すかどうかは人が決める")
    text = (DRAFT / "PREREG_clean.md").read_text(encoding="utf-8")
    head, mark, history = text.partition("\n## 消えた決まり")
    if re.search(r"(?m)^## ", history.partition("\n")[2]):
        stop("PREREG_clean.md の「消えた決まり」の後ろに別の章がある。切り方を直す")
    prereg = head.rstrip() + "\n\n## この決まりで使うプログラム(数える時と、数えた後)\n\n" + "".join(f"- {p}\n" for p in programs())
    prereg = prereg.replace("{{30回に足りない項目}}", few())
    if "{{" in prereg:
        stop("PREREG に埋まっていない所がある")
    (out / "charts").mkdir(parents=True, exist_ok=True)
    (out / "PREREG.md").write_text(prereg, encoding="utf-8")
    for name in CHARTS:
        shutil.copyfile(REPO / name, out / "charts" / Path(name).name)

    draft = {r["id"]: r for r in read_csv(DRAFT / "FIDELITY_v2.csv")}
    rows = []
    for r in core():
        k = r["id"]
        if r["kind"] == "show_owner":
            rows.append(dict(id=k, status="missing", where="", note="所有者の返事がまだ"))
        elif k == "K59":
            rows.append(dict(id=k, status="missing", where="", note="数えた後に書く。後でよいという所有者の言葉(番号入り)がまだ"))
        elif r["step"] == "process" or draft[k]["status"] == "implemented":
            rows.append(dict(id=k, status="implemented", where=where_of(k), note=roles(k)))
        else:
            rows.append(dict(id=k, status="missing", where="", note=f"下書きの状態: {draft[k]['status']}"))
    write_csv(out / "FIDELITY.csv", rows, ["id", "status", "where", "note"])

    A = read_csv(DRAFT / "ASSUMPTIONS_v6.csv")
    for r in A:
        if not r["where_used"].strip():
            r["where_used"] = f"PREREG.md(出どころ: {r.get('出どころ', '').strip() or '書いていない'})"
        if r["basis"] == "doctrine":
            r["basis"], r["quote"] = ("material", DOCTRINE[r["item"]]) if r["item"] in DOCTRINE else ("ai_assumption", "")
    extra = DRAFT / "assumptions_add_gate.csv"
    A += read_csv(extra) if extra.is_file() else []
    write_csv(out / "ASSUMPTIONS.csv", A, FIVE)
    (out / "SOURCES.md").write_text(SOURCES, encoding="utf-8")

    tables = TABDIR
    prints = [f"- {n}: {sha16(tables / n)}" for n in TABLE_NAMES if (tables / n).is_file()]
    (out / "DESIGN.md").write_text(
        "# この調査フォルダについて\n\n表と直しの記録は research_pdca/v7_scenes。今の作りの勝ち負けはまだ数えていない。同じ期間は前の作りの王道で何度も数えた。\n"
        "このフォルダには数える前の書類だけを置く。結果が別の所で先に作られていない事は、門(study_gate.py)では分からない。\n\n"
        "## 数える前の表の指紋(中身の sha256 の初め 16 字)\n\n" + "\n".join(prints) + "\n\n## 所有者に見せる紙と対応表の指紋(替わったら ok は止まる)\n\n"
        + "\n".join(f"- {n}: {sha16(DRAFT / n)}" for n in PAPERS + TABLES) + "\n\n" + mark.strip() + history, encoding="utf-8")
    print(f"作った: {out}(絵 {len(CHARTS)} 枚、FIDELITY {len(rows)} 行、ASSUMPTIONS {len(A)} 行、PREREG のプログラム {len(programs())} 本)")


def message(mid):
    """-> (見出しの時刻, 本文の行)"""
    stamp, lines, on = None, [], False
    for line in MESSAGES.read_text(encoding="utf-8").splitlines():
        if line.startswith("===== "):
            if on:
                break
            on = line.split("|")[0].replace("=", "").strip() == mid
            if on:
                found = re.match(r"^===== .*?\| (\d{4}-\d\d-\d\dT[\d:.]+Z) \|", line)
                stamp = found.group(1) if found else None
            continue
        if on:
            lines.append(line.strip())
    if not lines:
        stop(f"owner_messages.txt に {mid} が無い")
    if not stamp:
        stop(f"{mid} の見出しに時刻(2027-01-02T01:23:45.000Z の形)が無い。門は時刻の無い言葉を承認と読めない")
    while lines and not lines[-1]:
        lines.pop()
    return stamp, lines


def paper_unchanged(out):
    design = (out / "DESIGN.md").read_text(encoding="utf-8") if (out / "DESIGN.md").is_file() else ""
    bad = [n for n in PAPERS + TABLES if f"- {n}: {sha16(DRAFT / n)}\n" not in design]
    if bad:
        stop("build の後に紙か対応表が替わった(または指紋が無い): " + " ".join(bad),
             "所有者が見た紙と同じか確かめる。紙を直したなら、build し直して、直した紙をもう一度見せる")


def sections():
    """-> {紙の番号: その番号の節の文}。番号は紙の行の初めの「5.」「資3.」。"""
    found = {}
    for name in PAPERS:
        key = None
        for line in (DRAFT / name).read_text(encoding="utf-8").splitlines():
            head = re.match(r"^(資?\d+|小\d)\. ", line)
            if head:
                key = head.group(1); key = str(int(key[1:]) + 4) if key.startswith("小") else key      # 短い紙の 小1〜小8 = 番号 5〜12
                found[key] = ""
            elif line.startswith(("##", "【", "---")):
                key = None
            if key:
                found[key] += line + "\n"
    return found


def not_on_paper(rows):
    """AI の仮の行のうち、紙に載っていると確かめられない物 -> [理由つきの 1 行]。
    対応表に 項目と数字が同じ行がある(かっこ書きだけの違いは、数字が全部その節にある時に限る)。その紙の番号の節が紙にある。
    後から足した行(assumptions_add_gate.csv)は数字が全部、かっこ書きが違う行は違う分の数字が、その節の文にも要る。"""
    import study_gate
    bare = lambda s: re.sub(r"\([^()]*\)|。決め[^。]*", "", s).strip()
    table = read_csv(DRAFT / "owner_sheet_v6_assump.csv")
    added = {r["item"] for r in read_csv(DRAFT / "assumptions_add_gate.csv")}
    sec, bad = sections(), []
    for r in rows:
        item, value = r["item"].strip(), r["value"].strip()
        same = [x for x in table if x["項目"].strip() == item]
        hit = [x for x in same if x["数字"].strip() == value]
        near = not hit
        hit = hit or [x for x in same if bare(x["数字"]) == bare(value)]
        if not hit:
            bad.append(f"{item} | {value} | 対応表に無い"); continue
        nums = [n for x in hit for n in x["紙の番号"].split()]
        missing = [n for n in nums if n not in sec]
        if not nums or missing:
            bad.append(f"{item} | {value} | 紙の番号 {' '.join(missing) or '(空)'} の節が紙に無い"); continue
        if near or item in added:
            shown = set(study_gate._numbers("".join(sec[n] for n in nums)))
            if item not in added:                       # かっこ書き違い: 対応表の行に無い数だけを紙で確かめる
                shown |= {k for x in hit for k in study_gate._numbers(x["数字"])}
            lack = [v for k, v in study_gate._numbers(value).items() if k not in shown]
            if lack:
                bad.append(f"{item} | {value} | 紙の {' '.join(nums)} 番に無い数: {' '.join(lack)}")
    return bad


OK_WORDS = ("それでいいよ", "それでいい", "でいいよ", "でいい", "いいよ", "いい", "OK", "ok", "Ok", "これで")


def reply(mid, folder):
    stamp, lines = message(mid)
    ids = [r["id"] for r in core() if r["kind"] == "show_owner"] + ["K59"]
    has = lambda text, key: re.search(rf"(?<![A-Za-z0-9_]){key}(?![A-Za-z0-9_])", text) is not None
    text = "\n".join(lines)
    lacking = [k for k in ids if not has(text, k)] + ([] if has(text, folder) else [f"フォルダ名 {folder}"])
    if lacking:
        stop(f"{mid} に入っていない: " + " ".join(lacking))
    at = [i for i, x in enumerate(lines) if has(x, folder) or any(has(x, k) for k in ids)]
    quote = lines[at[0]:at[-1] + 1]
    rest = "\n".join(lines)
    for word in (folder, *ids, *OK_WORDS):
        rest = re.sub(rf"(?<![A-Za-z0-9_]){word}(?![A-Za-z0-9_])" if word in (folder, *ids) else word, "", rest)
    rest = re.sub(r"[\s、。,.!！・ー〜~よでは]+", "", rest)
    if rest or not any(w in text for w in OK_WORDS) or any("「" in x or "」" in x for x in quote):
        stop(f"{mid} に「いい」以外の文がある、または「いい」が無い。直しの指示かもしれないので人が読む。残った文: {rest or '(なし)'}",
             "本文: " + " / ".join(lines))
    return stamp, quote


def ok(mid, out):
    side = out.parent / "v7_scenes"
    for name in ("PREREG.md", "FIDELITY.csv", "ASSUMPTIONS.csv"):
        if not (out / name).is_file():
            stop(f"{out / name} が無い。先に build")
    stamp, quote = reply(mid, out.name)
    line = "\n".join(quote)
    sys.path.insert(0, str(REPO / "scripts"))
    import conditions_gate
    paper_unchanged(out)
    tables_unchanged(out)
    A = read_csv(out / "ASSUMPTIONS.csv")
    waiting = [r for r in A if r["basis"] in ("ai_assumption", "textbook_candidate")]
    off = not_on_paper(waiting)
    if off:
        stop(f"紙に載っていない AI の仮が {len(off)} 行(所有者が見ていないので、認めた事にしない):", *off)
    exempt = ("K59", "M703", "振り返りは数えた後でいいよ")
    count_no = ("M497", "良いよ全部出せばいいよ\nだけどさ\nそれってプログラムがまともになってからだよね")      # 条件の付いた返事なので全文
    for m, q in (exempt[1:], count_no):
        if q not in (conditions_gate.owner_message(m) or ""):
            stop(f"{m} の中に「{q}」が無い")
    used = read_csv(DRAFT / "CONDITIONS_USED_v2.csv")
    new = {side / "OWNER_EXEMPT.csv": (["id", "message", "quote"], [dict(zip(("id", "message", "quote"), exempt))]),
           side / "OWNER_COUNT_NO.csv": (["message", "quote"], [dict(zip(("message", "quote"), count_no))]),
           side / "CONDITIONS_USED.csv": (["id", "in_reading", "note", "requirement"], used)}
    there = [p.name for p in new if p.exists()]
    if there:
        stop("もうある物は上書きしない: " + " ".join(there))
    # 今の決めの文は、所有者が見た紙の「K04 …」の行そのまま
    opened = dict(re.findall(r"(?m)^(K\d\d) (.+)$", (DRAFT / PAPERS[0]).read_text(encoding="utf-8")))
    sheet = {m.group(1): i for i, x in enumerate((DRAFT / PAPERS[0]).read_text(encoding="utf-8").splitlines(), 1) if (m := re.match(r"(K\d\d) ", x))}
    flat = lambda s: s.replace("「", "『").replace("」", "』")
    show = [r["id"] for r in core() if r["kind"] == "show_owner"]
    if set(show) - set(opened):
        stop("紙に決めの文が無い: " + " ".join(sorted(set(show) - set(opened))))

    F = read_csv(out / "FIDELITY.csv")
    for r in F:
        k = r["id"]
        if k in show:
            r.update(status="implemented", where=where_of(k), note=f"「{line}」 紙の文({PAPERS[0]}:{sheet[k]}): {flat(opened[k])} / {roles(k)}")
        elif k == "K59":
            r.update(status="waived", where="", note=f"「{line}」 数えた後に書く。前の言葉 M703 『{exempt[2]}』")
    for r in waiting:
        r.update(basis="owner", quote=line)
    turned = len(waiting)
    write_csv(out / "FIDELITY.csv", F, ["id", "status", "where", "note"])
    write_csv(out / "ASSUMPTIONS.csv", A, FIVE)
    (out / "OWNER_APPROVAL.md").write_text(
        f"# 所有者の承認({mid})\n\n見せた絵:\n" + "".join(f"- charts/{Path(n).name}\n" for n in CHARTS)
        + f"\ntimestamp: {stamp}\n" + "".join(f"> {q}\n" for q in quote), encoding="utf-8")
    for path, (cols, rows) in new.items():
        write_csv(path, rows, cols)
    print(f"書いた: 承認 {mid}、FIDELITY {len(show)} 行と K59、所有者の決めに替えた数の行 {turned}、v7_scenes の 3 つ。次はコミットして study_gate.py")


def main(argv):
    if len(argv) == 2 and argv[0] == "build":
        build(inside(argv[1]))
    elif len(argv) == 3 and argv[0] == "ok":
        ok(argv[1], inside(argv[2]))
    else:
        sys.exit(__doc__)


def inside(name):
    out = Path(name).resolve()
    if not out.is_relative_to(REPO / "research_pdca"):
        stop(f"出す先はこの repo の research_pdca の中: {out}")
    return out


if __name__ == "__main__":
    main(sys.argv[1:])
