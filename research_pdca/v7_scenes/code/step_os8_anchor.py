"""実験。観測専用 / 売買未使用。手順OS8 の足し: 細かい決めの一覧の数字が、プログラムと離れて古くならないための控え。
控え draft_count/owner_sheet_v6_anchor.csv は、一覧の行ごとに「どのプログラムのどの 1 行に、その数が書いてあるか」を持つ。
照らし(step_os8_check.py が毎回呼ぶ): (1) その 1 行が今もそのファイルにある (2) そのファイルが今の表の作りから読まれている
(3) 一覧の行の数字と控えの数字が同じ。数字の無い行は「数字なし」、場所を機械で拾えなかった数は「控えなし」と書いて数える。
限り: 場所は一覧を照らした係の調べた所から機械で拾った。小さい数(1・2 など)は、値が同じでも別の決めの行を指していることがある。
「控えなし」の数は、プログラムが変わっても気付けない。
python3 -B code/step_os8_anchor.py build SRC_DIR | check | demo"""
import csv, json, re, sys
from pathlib import Path

H = Path(__file__).resolve().parents[1]; R = H.parent; D = H / "draft_count"
PAPER = D / "OWNER_SHEET_v6_list.md"; OUT = D / "owner_sheet_v6_anchor.csv"
DIRS = ["v7_scenes/code", "v7_checks/code", "v7_reading/code", "v6/code", "v7_guard/code", "v7_items/code", "missing_items/code", "wave2/code", "v4/code", "zone_year2/check"]
HEAD = ["行番号", "紙の文の頭", "ファイル", "文字列", "数字", "種類"]
NUM = re.compile(r"\d{4}-\d\d-\d\d|\d+分の\d+|\d+(?:,\d{3})+|\d*\.\d+|\d+")


S_, R_, V6 = "v7_scenes/code/", "v7_reading/code/read.py", "v6/code/v6h.py"
MI_ = "missing_items/code/items.py"
# 直した行の主な数は、行を人が選んだ(行番号, 数) -> (ファイル, その行の中の文字列)。数え間違いの多い所だけ。
HAND = {
    (9, "3"): (R_, "BROKE_BACK, Z, TOUCH ="), (9, "1"): (S_ + "step_ar_table.py", "LEAVE, MOMI, WIDE, CROSS_N ="), (9, "0.3"): (R_, "STRONG, BREAK_ATR,"),
    (23, "600"): (S_ + "step_gb2.py", "look = 600"),
    (53, "75"): (V6, "conv, par = wn <= .75"), (53, "125"): (V6, "conv, par = wn <= .75"), (53, "25"): (V6, "slope = lambda s"),
    (55, "1.5"): (S_ + "step_fs11.py", 'diff, depth, inner = e["k34"]'), (55, "0.5"): (S_ + "step_fs11.py", 'diff, depth, inner = e["k34"]'),
    (153, "22"): ("v4/code/v4.py", 'pd.Timedelta("22h")'), (153, "9"): ("zone_year2/check/own.py", 'pd.Timedelta("7h")'),
    (163, "4"): (V6, "if len(L) < 4"), (163, "0.1"): (V6, "+ .001).any()"), (163, "2"): (V6, "L <= n - 3"), (163, "23"): (R_, "range(n, max(n - LINE_BACK, 60)"),
    (163, "24"): (R_, "LINE_BACK, DOUBLE_ATR ="), (163, "60"): (R_, "range(n, max(n - LINE_BACK, 60)"),
    (223, "14"): ("v7_guard/code/d05_06.py", 'return t0 - pd.Timedelta("14h")'), (223, "13"): ("v7_guard/code/d05_06.py", 'return t0 - pd.Timedelta("14h")'),
    (223, "24"): ("v7_guard/code/d05_06.py", 'H1, H24 = pd.Timedelta'),
    (217, "1000"): (S_ + "step_fr8.py", "1000"), (241, "10000"): (S_ + "step_go_money.py", "FRACTIONS, BOOT, SEED ="),
    (241, "52"): (S_ + "step_go_money.py", "(BOOT, 52)"),
}


def nums(text):
    return [x.replace(",", "") for x in NUM.findall(re.sub(r"^\s*・", "", text))]


def values(tok):
    if "分の" in tok: a, b = tok.split("分の"); return {int(b) / int(a)}
    v = float(tok); return {v}


def scaled(tok):
    """書き方が違う同じ数(pips と円、% と割合)。そのままの値で見つからない時だけ使う。"""
    return set() if "分の" in tok or "-" in tok else {float(tok) / 100}


def code_values(line):
    return {float(x) for x in re.findall(r"(?<![A-Za-z_\d])(\d*\.\d+|\d+)(?![A-Za-z_\d])", line.replace("6e-4", "0.0006").replace("1e-", "")) }


def hit(tok, line, loose):
    if re.match(r"\d{4}-", tok): return tok in line
    want = scaled(tok) if loose else values(tok)
    line = line.split("#")[0]                                   # 行の後ろの注の数は数えない
    return any(abs(a - b) < 1e-9 for a in code_values(line) for b in want)


def find_file(name):
    p = R / name
    if p.is_file(): return p
    p = H / name
    if p.is_file(): return p
    return next((R / d / Path(name).name for d in DIRS if (R / d / Path(name).name).is_file()), None)


def places(text):
    """「a/b.py:10-20,33; c.py」-> [(ファイル, [(始め, 終り)])]"""
    out = []
    for m in re.finditer(r"([\w./\-]*\w\.py)(?::([\d,\-]+))?", text):
        f = find_file(m[1].lstrip("/").split("research_pdca/")[-1])
        if not f: continue
        spans = [(int(a), int(b or a)) for a, b in re.findall(r"(\d+)(?:-(\d+))?", m[2] or "")]
        out.append((f, spans))
    return out


def used_scripts():
    sys.path.insert(0, str(H / "code"))
    import step_os8_where as W
    W.MADE_BY.setdefault("step_wd_words_v7", "step_wd_words")
    got = [W.MADE_BY.get(t, t) for t in {r["source"].split("/")[-1].split(".")[0] for r in W.read(H / "TABLE_SOURCES.csv") if r["source"]}]
    seeds = {s for s in got if (H / "code" / f"{s}.py").exists()} | {"step_ei", "royal_count", "step_bn_events", "step_go_money", "step_ft_judge", "step_pm_prob", "step_ed_engine",
            "step_ed_report", "step_ee_marks", "step_rc_forms", "step_cs_near", "step_eb2", "step_eb2_similar"}
    return set().union(*[W.parts(s) for s in seeds])


def live(f, used):
    return not f.name.startswith("step_") or f.stem in used


def build(src):
    src = Path(src); refs = {}
    for x in json.loads((src / "first_all.json").read_text(encoding="utf-8")): refs.setdefault(int(x["line"]), []).append(x.get("where", ""))
    for x in json.loads((src / "result.json").read_text(encoding="utf-8"))["real"]: refs[int(x["line"])].insert(0, x.get("evidence", ""))
    L = PAPER.read_text(encoding="utf-8").split("\n"); used = used_scripts(); rows = []
    for n in sorted(refs):
        head = re.sub(r"^\s*・", "", L[n - 1])[:24]; toks = list(dict.fromkeys(nums(L[n - 1])))
        if not toks: rows.append([n, head, "", "", "", "数字なし"]); continue
        ps = [p for t in refs[n] for p in places(t) if live(p[0], used)]
        for tok in toks:
            got = None
            h = HAND.get((n, tok))
            if h:
                f = find_file(h[0]); got = next(((f, x.strip()) for x in f.read_text(encoding="utf-8").split("\n") if h[1] in x), None)
                assert got, ("手で選んだ行が無い", n, tok, h)
            # 近い所から順: 書かれた行 → その前後 5 行 → ファイル全部(行の番号が無い時だけ)。まずそのままの値、次に 100 分の 1
            for loose in (False, True):
                if got: break
                for pad in (0, 5, None):
                    for f, spans in ps:
                        S = f.read_text(encoding="utf-8").split("\n")
                        if pad is None:
                            # 行の番号がある時にファイル全部を探すのは、紛れにくい数(20 以上か小数)だけ
                            if spans and not ("." in tok or (tok.isdigit() and int(tok) >= 20)): continue
                            idx = range(len(S))
                        else: idx = [i for a, b in spans for i in range(max(0, a - 1 - pad), min(len(S), b + pad))]
                        got = next(((f, S[i].strip()) for i in idx if S[i].strip() and not S[i].lstrip().startswith(("#", '"""', "assert", "print", "stop_if")) and hit(tok, S[i], loose)), None)
                        if got: break
                    if got: break
                if got: break
            rows.append([n, head, str(got[0].relative_to(R)), got[1], tok, "控え"] if got else [n, head, "", "", tok, "控えなし"])
    with OUT.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f); w.writerow(HEAD); w.writerows(rows)
    print(count(rows))


def count(rows):
    k = lambda s: [r for r in rows if r[5] == s]
    return (f"一覧の {len({int(r[0]) for r in rows})} 行。数の控え {len(k('控え'))} 個({len({r[0] for r in k('控え')})} 行)、"
            f"控えなし {len(k('控えなし'))} 個({len({r[0] for r in k('控えなし')})} 行)、数字なし {len(k('数字なし'))} 行")


def check(paper=None, read=None):
    """-> (違いの並び, 数えた文)。paper = 一覧の行(試しで差し替える)、read = ファイルを読む口(試しで写しに差し替える)。"""
    L = paper or PAPER.read_text(encoding="utf-8").split("\n"); read = read or (lambda p: p.read_text(encoding="utf-8"))
    with OUT.open(encoding="utf-8", newline="") as f: rows = list(csv.reader(f))[1:]
    used = used_scripts(); bad = []; by = {}
    for r in rows: by.setdefault(int(r[0]), []).append(r)
    for n, rs in by.items():
        if n > len(L) or not re.sub(r"^\s*・", "", L[n - 1]).startswith(rs[0][1]): bad.append(("控えの行が一覧と違う", n)); continue
        a, b = set(nums(L[n - 1])), {r[4] for r in rs if r[4]}
        if a != b: bad.append(("紙の数字が控えと違う", n, "紙だけ", sorted(a - b), "控えだけ", sorted(b - a)))
        for r in rs:
            if r[5] != "控え": continue
            p = R / r[2]
            if not p.is_file() or not live(p, used): bad.append(("控えのファイルが今の作りに無い", n, r[2])); continue
            if r[3] not in [x.strip() for x in read(p).split("\n")]: bad.append(("プログラムの行が変わった", n, r[2], r[3][:80], "数", r[4]))
    return bad, count(rows)


def demo():
    """(1) プログラムの写しの数を 1 つ変える (2) 紙の数を 1 つ変える。どちらも止まること。"""
    with OUT.open(encoding="utf-8", newline="") as f: rows = list(csv.reader(f))[1:]
    r = next(r for r in rows if r[2].endswith("step_bn_events.py") and r[3].startswith("BAND"))
    p = R / r[2]; copy = p.read_text(encoding="utf-8").replace(r[3], r[3].replace(".25", ".30"))
    bad, _ = check(read=lambda q: copy if q == p else q.read_text(encoding="utf-8"))
    print("プログラムの写しの .25 を .30 に:", len(bad), "件で止まる", bad[:2])
    L = PAPER.read_text(encoding="utf-8").split("\n"); n = int(r[0]); assert "30分" in L[n - 1]
    L[n - 1] = L[n - 1].replace("30分", "60分")
    bad2, _ = check(paper=L); print("紙の 30分 を 60分 に:", len(bad2), "件で止まる", bad2[:2])
    assert bad and bad2


if __name__ == "__main__":
    if sys.argv[1] == "build": build(sys.argv[2])
    elif sys.argv[1] == "demo": demo()
    else:
        bad, text = check(); print(text); print("違い", len(bad), bad[:8]); assert not bad
