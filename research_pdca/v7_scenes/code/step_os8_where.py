"""実験。観測専用 / 売買未使用。手順OS8 の足し: 書類が「作り」として指す表・プログラムが、今の出どころ(TABLE_SOURCES.csv)と合うか。勝ち負けは読まない。
決まり: 項目の行は、今の出どころの表を作るプログラムを必ず指す。それ以外に指すプログラムは、そこから読まれる前の部品だけ。表の名前は今の出どころだけ。「前の控え」は昔の記録なので見ない。"""
import csv
import re
from functools import lru_cache
from pathlib import Path

H = Path(__file__).resolve().parents[1]; CODE = H / "code"; P = "research_pdca/v7_scenes/code/"
# 表の名前と違うプログラムが作る表
MADE_BY = {"step_ck_made": "step_ck_join3", "step_ck_items": "step_ck_merge", "step_cx2b_cols": "step_cx2b", "step_dw6b_tri": "step_dw5b", "step_dw7_main": "step_ei",
           "step_fa4_k14": "step_fa2_cols", "step_fc2_cols": "step_fc2", "step_fs13_cols": "step_fs13", "step_gb5_cols": "step_gb5", "step_it4_k45": "step_fr8",
           "step_tr4_k06k01": "step_tr4_reason", "step_wk2_cols": "step_wk2", "step_dw6_k03": "step_dw6_k03_by_designer",
           # 決め 92〜100 の表(新しい名前)
           "step_gb6_cols": "step_gb6", "step_gb7_cols": "step_gb7", "step_gb7_k31d": "step_gb7", "step_bi25_cols": "step_bi25", "step_bi27_cols": "step_bi27", "step_bi39_cols": "step_bi39",
           "step_bi57_cols": "step_bi57", "step_fr7g7_cols": "step_k40chain_g7", "step_fr8g7_cols": "step_k40chain_g7", "step_wk2g7_cols": "step_k40chain_g7", "step_sl_k23b": "step_k23_gb6"}
# 項目の番号が名前に無い行が、どの項目の作りか
ROW_K = {"引ける線の条件(幅の中の山谷)": ["K20"], "抜けた後の戻りの回数と深さ": ["K43"], "戻りの帯の割合": ["K31"], "壁までの距離がちょうど3倍の時": ["K10"], "急な下げと上げが同じ大きさの時": ["K06"]}


def read(p):
    with open(p, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(x for x in f if not x.startswith("#")))


def current(k):
    """-> [(表, 列, プログラム)]"""
    out = []
    for r in read(H / "TABLE_SOURCES.csv"):
        if r["column"] != k or not r["source"]: continue
        t = r["source"].split("/")[-1].split(".")[0]; s = MADE_BY.get(t, t)
        assert (CODE / f"{s}.py").exists(), ("表を作るプログラムが分からない", k, t)
        if (t, r["source_column"], s) not in out: out.append((t, r["source_column"], s))
    return out


def line(script, words):
    L = (CODE / f"{script}.py").read_text(encoding="utf-8").splitlines()
    return next((n for w in words for n, x in enumerate(L, 1) if w in x), None)


def now_text(k):
    out = []
    for t, col, s in current(k):
        n = line(s, (col, k))
        out.append(f"(表 {t}:{col}) {P}{s}.py" + (f":{n}" if n else "(行は未確認)"))
    return "; ".join(out)


@lru_cache(maxsize=None)
def parts(script):
    """そのプログラムが読むプログラム(表の読みも含む)を全部たどる。"""
    seen, todo = set(), [script]
    while todo:
        s = todo.pop()
        if s in seen or not (CODE / f"{s}.py").exists(): continue
        seen.add(s); t = (CODE / f"{s}.py").read_text(encoding="utf-8")
        todo += re.findall(r"(step_\w+?)(?=\.py|\.csv)", t) + re.findall(r"(?m)^\s*import (step_\w+)", t)
        todo += [MADE_BY[x] for x in re.findall(r"step_\w+", t) if x in MADE_BY]
    return frozenset(seen)


def refs(text):
    text = re.sub(r"前の控え [^;]*", "", text)
    tables = {x for y in re.findall(r"表 (step_[\w+]+):", text) for x in y.split("+")}
    return tables, set(re.findall(r"code/(step_\w+)\.py", text))


def keys(name):
    return ROW_K.get(name) or [f"K{x}" for x in re.findall(r"K(\d\d)", name)]


def rewrite(text, ks, prefix):
    """場所の欄を、今の表とプログラム(先)+中で使う前の部品+前の控え に並べ直す。"""
    hist = re.findall(r"前の控え [^;]*", text)
    body = re.sub(r"前の控え [^;]*", "", text)
    toks = [t.strip() for t in body.split(";") if t.strip()]
    now = [c for k in ks for c in current(k)]
    need = {s for *_x, s in now}; ok = set().union(*[parts(s) for s in need])
    head = "; ".join(dict.fromkeys(now_text(k) for k in ks)).replace(P, prefix)
    keep, old = [], []
    for t in toks:
        m = re.search(r"([\w./]*code/(step_\w+)\.py(?::[\d\-]+)?)", t)
        if not m or m[2] in need: continue
        (keep if m[2] in ok else old).append(m[1])
    out = [head] + (["中で使う前の部品 " + keep[0]] + keep[1:] if keep else []) + hist + ["前の控え " + x for x in old]
    return "; ".join(dict.fromkeys(out))

# (ファイル, 項目の名前の列, 場所の列)
DOCS = [("draft_count/FIDELITY_v2.csv", "id", ("where",)), ("draft_count/ASSUMPTIONS_v2.csv", "item", ("where_used",)),
        ("draft_count/ASSUMPTIONS_v6.csv", "item", ("where_used", "出どころ", "比べた列")), ("draft_count/owner_sheet_v6_assump.csv", "項目", ("根拠の場所",)),
        ("draft_count/owner_sheet_v6_map.csv", "紙の文", ("元の文書の行", "プログラム", "数の出どころ")), ("draft_count/owner_sheet_v6_numbers.csv", "元の文", ("出所の行", "根拠の場所")),
        ("draft_count/owner_sheet_v6_links.csv", "番号", ("プログラム",))]


def stale(d=H):
    every = set().union(*[parts(s) for r in read(H / "TABLE_SOURCES.csv") if r["source"] for s in [MADE_BY.get(r["source"].split("/")[-1].split(".")[0], r["source"].split("/")[-1].split(".")[0])] if (CODE / f"{s}.py").exists()])
    every |= parts("step_ei") | parts("royal_count") | parts("step_bn_events") | parts("step_go_money") | parts("step_ft_judge")
    bad, n = [], 0
    for f, key, cols in DOCS:
        p = d / Path(f).name if d != H else H / f
        for i, r in enumerate(read(p), 1):
            text = "; ".join(r.get(c, "") or "" for c in cols); tables, code = refs(text)
            code |= {x for x in re.findall(r"v7_scenes/code/(step_\w+)\.py", text)}
            if not tables and not code: continue
            n += 1
            name = r.get(key, ""); ks = keys(name) if key in ("id", "item", "項目", "番号") else []
            ks = [k for k in ks if current(k)]
            if ks:
                now = [c for k in ks for c in current(k)]
                need = {s for _t, _c, s in now}; ok = set().union(*[parts(s) for s in need])
                if f.endswith("links.csv"): need = set()      # 数 1 つの行を指す照らしなので、部品の中の行でよい
                got = [("今のプログラムを指していない", sorted(need - code))] if need - code else []
                if tables - {t for t, _c, _s in now}: got.append(("古い表の名前", sorted(tables - {t for t, _c, _s in now})))
                if code - ok: got.append(("今の作りが読まないプログラム", sorted(code - ok)))
            else:
                got = [("今の作りが読まないプログラム", sorted(code - every))] if code - every else []
            bad += [("指す先が古い", Path(f).name, name[:24], i, *g) for g in got]
    return bad, n
