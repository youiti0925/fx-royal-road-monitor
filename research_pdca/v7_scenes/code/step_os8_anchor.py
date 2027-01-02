"""実験。観測専用 / 売買未使用。手順OS8 の足し: 細かい決めの一覧が、プログラムと離れて古くならないための控え。
控え draft_count/owner_sheet_v6_anchor.csv は 2 種類の行を持つ。
 「ファイル」= 一覧のその行を決めているプログラム(人か係が読んだ場所)と、そのファイルの指紋(sha256 の先 16 字)と、誰が・いつ・何を見たか。
 「文字列」= 人が場所を確かめた数や決まりだけ。そのファイルに、その 1 行が今もあるか。
照らし(step_os8_check.py が毎回呼ぶ): ファイルが 1 つでも替わったら「この紙の何行目を読み直す」と出して止まる。紙の行が替わっても止まる。
限り: ファイルの指紋は、関係ない所の直しでも止まる。読んだ場所の外(そのファイルが読む別のファイル)の直しは、その別のファイルを控えていなければ気付けない。
指紋を書き直すのは restamp だけ。替わった行と ファイル の組ごとに、記録(日付入り、行ごとに別の文)が要る。
python3 -B code/step_os8_anchor.py build SRC_DIR | check | restamp NOTES.csv(行番号,ファイル,記録) | demo"""
import csv, hashlib, json, re, sys
from pathlib import Path

H = Path(__file__).resolve().parents[1]; R = H.parent; D = H / "draft_count"
PAPER = D / "OWNER_SHEET_v6_list.md"; OUT = D / "owner_sheet_v6_anchor.csv"
DIRS = ["v7_scenes/code", "v7_checks/code", "v7_reading/code", "v6/code", "v7_guard/code", "v7_items/code", "missing_items/code", "wave2/code", "v4/code", "zone_year2/check", "v7_stops/code"]
HEAD = ["行番号", "紙の文の頭", "紙の行の指紋", "種類", "ファイル", "指紋", "文字列", "記録"]
S, CHK, RD, V6 = "v7_scenes/code/", "v7_checks/code/checks.py", "v7_reading/code/read.py", "v6/code/v6h.py"
# 人が開いて場所を確かめた物だけ: (一覧の行, ファイル, その中の 1 行の一部)
HAND = [
    (9, RD, "BROKE_BACK, Z, TOUCH ="), (9, S + "step_ar_table.py", "LEAVE, MOMI, WIDE, CROSS_N ="), (9, S + "step_ap_table.py", "w = .5 * float"), (9, S + "step_as_table.py", '"1時間足4本"'),
    (13, S + "step_gb2.py", 'zr = Zs[-1] + [(x["lo"], x["hi"], "日足の役割が変わった帯"'),
    (22, S + "step_gb2.py", 'key = lambda r: (-r["rank"]'),
    (23, S + "step_gb2.py", "look = 600"),
    (37, "v7_stops/code/stops.py", '("D", "日足の山谷", 5, 800), ("W", "週足の山谷", 2, 200)'), (37, S + "step_cy_build.py", '(tf == "D" and old_d)'), (201, "v7_stops/code/stops.py", '("D", "日足の山谷", 5, 800), ("W", "週足の山谷", 2, 200)'),
    (39, S + "step_dn5_k27b.py", 'gap = 100 * sg * (float(px[i1]) - float(px[i0]))'), (39, S + "step_fr5_brk.py", "wid = lambda a, b:"),
    (53, V6, "conv, par = wn <= .75"), (53, V6, "slope = lambda s"),
    (55, S + "step_wk2.py", 'if w >= half and w >= 2 * b and w >= 2 * other: return "pin"'), (55, S + "step_wk2.py", "0.5 * float(A) * 10000"), (55, S + "step_fs11.py", 'diff, depth, inner = e["k34"]'),
    (97, S + "step_dn_cols.py", 'CONV = ("上昇三角"'), (97, S + "step_fs12.py", "if passes(d, r, x)"), (97, S + "step_gb5.py", "どの形でも まだ"),
    (110, S + "step_tr_k06k01.py", 'state = "なし" if max(fall, rise) < 3 * A'), (110, S + "step_tr_k06k01.py", "a = n - (24 - forming)"),
    (116, S + "step_bh_table.py", "for days, bars in ((3, 72), (5, 120)):"), (116, S + "step_bh_table.py", "for x in (2, 3):"),
    (126, "v7_scenes/code/items45.py", "S.TF_ATR_FLAT"), (126, "v7_scenes/code/items45.py", 'tf = base_row.tf if base_row.tf in ("M15", "M5") else "M15"'), (126, S + "step_bn_events.py", "BAND = .25"), (126, S + "step_bn_events.py", "WINDOWS = (15, 30, 60)"),
    (153, "v4/code/v4.py", 'pd.Timedelta("22h")'), (153, "zone_year2/check/own.py", 'pd.Timedelta("7h")'),
    (163, V6, "if len(L) < 4"), (163, V6, "+ .001).any()"), (163, V6, "L <= n - 3"), (163, RD, "range(n, max(n - LINE_BACK, 60)"), (163, RD, "LINE_BACK, DOUBLE_ATR ="),
    (192, S + "step_ba3_table.py", ">= PIP - EPS"), (192, S + "step_av_table.py", "> read.TOUCH + EPS"),
    (194, S + "step_tr5_k23.py", 'np.datetime64(rec["k23_line_t"]'),
    (223, "v7_guard/code/d05_06.py", 'return t0 - pd.Timedelta("14h")'),
    (232, S + "step_ck_stage2.py", 'if r["届いた線"] == OK or r["K36"] == OK:'), (232, S + "step_gb5.py", "b_ = sg * (now - v) < -EPS"),
    (241, S + "step_go_money.py", "FRACTIONS, BOOT, SEED ="), (241, S + "step_go_money.py", "(BOOT, 52)"),
]


def sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def body(line):
    return re.sub(r"^\s*・", "", line)


def read_file(p):
    return p.read_text(encoding="utf-8")


def find_file(name):
    for p in (R / name, H / name):
        if p.is_file(): return p
    return next((R / d / Path(name).name for d in DIRS if (R / d / Path(name).name).is_file()), None)


def files_in(text):
    got = [find_file(m.lstrip("/").split("research_pdca/")[-1]) for m in re.findall(r"[\w./\-]*\w\.py", text)]
    return [str(f.relative_to(R)) for f in got if f]


def load_rows():
    with OUT.open(encoding="utf-8", newline="") as f: return list(csv.DictReader(f))


def save(rows):
    with OUT.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, HEAD); w.writeheader(); w.writerows(rows)


def count(rows):
    k = lambda s: [r for r in rows if r["種類"] == s]; lines = {r["行番号"] for r in rows}
    return (f"一覧の {len(lines)} 行。ファイルの控え {len(k('ファイル'))} 組({len({r['行番号'] for r in k('ファイル')})} 行・{len({r['ファイル'] for r in k('ファイル')})} ファイル)、"
            f"人が確かめた文字列の控え {len(k('文字列'))} 個({len({r['行番号'] for r in k('文字列')})} 行)、プログラムの場所が無い {len(k('場所なし'))} 行")


def build(src):
    src = Path(src); seen = {}
    for x in json.loads(read_file(src / "first_all.json")): seen.setdefault(int(x["line"]), []).append(("1 回目の照合の係", x.get("where", "")))
    for x in json.loads(read_file(src / "result.json"))["real"]: seen.setdefault(int(x["line"]), []).append(("2 回目の判定の係", x.get("evidence", "")))
    for n, f, _s in HAND: seen.setdefault(n, []).append(("直した係(3 回目の指摘の後に開いた)", f))
    L = read_file(PAPER).split("\n"); rows = []
    for n in sorted(seen):
        base = {"行番号": n, "紙の文の頭": body(L[n - 1])[:24], "紙の行の指紋": sha(L[n - 1])}
        got = {}
        for who, t in seen[n]:
            for f in files_in(t): got.setdefault(f, f"2027-01-02 {who}が読んだ: {t[:120]}")
        if not got: rows.append({**base, "種類": "場所なし", "ファイル": "", "指紋": "", "文字列": "", "記録": ""})
        for f, note in got.items(): rows.append({**base, "種類": "ファイル", "ファイル": f, "指紋": sha(read_file(R / f)), "文字列": "", "記録": note})
    for n, f, part in HAND:
        hit = next((x.strip() for x in read_file(R / f).split("\n") if part in x), None)
        assert hit, ("手で選んだ行が無い", n, f, part)
        rows.append({"行番号": n, "紙の文の頭": body(L[n - 1])[:24], "紙の行の指紋": sha(L[n - 1]), "種類": "文字列", "ファイル": f, "指紋": "", "文字列": hit, "記録": "2027-01-02 直した係が開いて確かめた"})
    rows.sort(key=lambda r: (r["行番号"], r["種類"], r["ファイル"])); save(rows); print(count(rows))


def check(paper=None, read=read_file):
    """-> (違いの並び, 数えた文)。paper = 一覧の行(試しで差し替える)、read = ファイルを読む口(試しで写しに差し替える)。"""
    L = paper or read_file(PAPER).split("\n"); rows = load_rows(); bad = []; changed = {}; paper_bad = set(); cache = {}
    def text(f):
        if f not in cache: cache[f] = read(R / f) if (R / f).is_file() else None
        return cache[f]
    for r in rows:
        n = int(r["行番号"])
        if n > len(L) or sha(L[n - 1]) != r["紙の行の指紋"]: paper_bad.add(n)
        if r["種類"] == "ファイル":
            t = text(r["ファイル"])
            if t is None or sha(t) != r["指紋"]: changed.setdefault(r["ファイル"], []).append(n)
            if not re.search(r"\d{4}-\d\d-\d\d", r["記録"]): bad.append(("読んだ記録が無い", n, r["ファイル"]))
        elif r["種類"] == "文字列":
            if r["文字列"] not in [x.strip() for x in (text(r["ファイル"]) or "").split("\n")]: bad.append(("確かめた 1 行がプログラムから消えた。紙の行を読み直す", n, r["ファイル"], r["文字列"][:70]))
    bad += [("プログラムが替わった。紙のこの行を読み直す", f, sorted(ns)) for f, ns in sorted(changed.items())]
    if paper_bad: bad.append(("紙の行が替わった。プログラムと読み直す", sorted(paper_bad)))
    return bad, count(rows)


def restamp(notes):
    with open(notes, encoding="utf-8-sig", newline="") as f: N = {(int(x["行番号"]), x["ファイル"]): x["記録"].strip() for x in csv.DictReader(f)}
    L = read_file(PAPER).split("\n"); rows = load_rows(); need = []
    for r in rows:
        n = int(r["行番号"])
        stale = sha(L[n - 1]) != r["紙の行の指紋"] or (r["種類"] == "ファイル" and sha(read_file(R / r["ファイル"])) != r["指紋"])
        if stale: need.append(r)
    used = {}
    for r in need:
        key = (int(r["行番号"]), r["ファイル"]); note = N.get(key, "")
        assert len(note) >= 20 and re.search(r"\d{4}-\d\d-\d\d", note), ("この行の記録(誰が・日付・何を見た)が無い", key)
        assert used.setdefault(note, key[0]) == key[0], ("別の行と同じ記録は使えない", key)
    for r in need:
        n = int(r["行番号"]); r["記録"] = N[(n, r["ファイル"])]; r["紙の行の指紋"] = sha(L[n - 1]); r["紙の文の頭"] = body(L[n - 1])[:24]
        if r["種類"] == "ファイル": r["指紋"] = sha(read_file(R / r["ファイル"]))
    save(rows); print("書き直した", len(need), "組")


def demo():
    """ファイルを 1 つ(写し)替える / 紙の行を 1 つ替える。どちらも止まり、読み直す行の番号が出ること。"""
    f = S + "step_bn_events.py"; p = R / f
    bad, _ = check(read=lambda q: read_file(q).replace("BAND = .25", "BAND = .30") if q == p else read_file(q))
    got = [b for b in bad if b[0].startswith("プログラムが替わった")]
    print("step_bn_events.py の写しの .25 を .30 に:", "止まる。読み直す行", got[0][2] if got else None)
    L = read_file(PAPER).split("\n"); L[125] = L[125].replace("30分", "60分")
    bad2, _ = check(paper=L); print("紙の 126 行の 30分 を 60分 に:", "止まる", bad2[-1] if bad2 else None)
    assert got and 126 in got[0][2] and bad2


if __name__ == "__main__":
    if sys.argv[1] == "build": build(sys.argv[2])
    elif sys.argv[1] == "restamp": restamp(sys.argv[2])
    elif sys.argv[1] == "demo": demo()
    else:
        bad, text = check(); print(text); print("違い", len(bad), bad[:8]); assert not bad
