"""手順BM の確かめ。対応表を csv で読み直し、種で選んだ 200 行を別の道で作り直して比べる(pandas の突き合わせを使わない)。python -B step_bm_check.py"""
import csv
import gzip
import io
import random
from pathlib import Path
T = Path(__file__).resolve().parents[1] / "tables"
OK, NG, UNK = "○", "×", "分からない"
_c = {}


def load(name, p):
    f = name.replace("{p}", p)
    if f not in _c:
        raw = (gzip.open(T / f, "rt", encoding="utf-8") if f.endswith(".gz") else open(T / f, encoding="utf-8")).read()
        _c[f] = {r["id"]: r for r in csv.DictReader(io.StringIO("".join(l for l in raw.splitlines(True) if not l.startswith("#"))))}
    return _c[f]


MAP = list(csv.DictReader(open(T / "step_bm_map.csv", encoding="utf-8")))
items = load("step_bm_items.csv.gz", "")
assert len(items) == 9585
picks = random.Random(20270106).sample(sorted(items), 200)
bad = []
for i in picks:
    r = items[i]; p = r["period"]
    for m in MAP:
        k = m["item"]
        if m["file"] != "recompute":
            row = load(m["file"], p).get(i, {}); vs = [row.get(c, "") for c in m["column"].split("|")]; v = vs[0]; kind = m["convert"]
            if kind == "count2": v = OK if int(v) >= 2 else NG
            if kind == "k36": v = OK if v == "○" else "まだ" if v == "まだ" else NG
            if kind == "k13": v = UNK if any(x not in ("上げ", "下げ", "レンジ") for x in vs) else OK
            if kind == "k22": v = OK if v == "5" else NG
            if kind == "all": v = OK if all(x == OK for x in vs) else NG
            if kind == "k38": v = NG if v == "なし" else OK
            if kind == "k45": v = {"待ち": "まだ", "決まらない": UNK}.get(v, v)
            if r[k] != v: bad.append((i, k, r[k], v))
    nm = load("step_bi_table.csv.gz", p)[i]["k38_name"]; sl = load("step_bi2_table.csv.gz", p)[i]["k38_name_slope"]
    main_name = sl if sl and (nm == "なし" or "三角" in nm or "ウェッジ" in nm) else nm
    if r["K38"] != (NG if main_name == "なし" else OK): bad.append((i, "K38s", r["K38"], main_name))
    # 導いた列: K53・K52・K57 を元の表から
    a, b, t = load("step_ba_{p}.csv.gz", p)[i], load("step_ba3_{p}.csv.gz", p)[i], load("step_ba5_t10.csv.gz", p)[i]
    sg = 1 if r["side"] == "買い" else -1
    if b["s6_ok"] != "置ける": want = "置けない"
    else:
        line, s6 = float(a["line_now"]), float(b["s6_px"])
        ref = float(a["k53_right_px"]) if a["rep_type"] in ("2", "3") else line
        need = .5 * float(a["atr_m5_pips"]) / 100 - 6e-4 if a["rep_type"] == "1" else 1e-6
        want = OK if sg * (ref - s6) > need - (1e-9 if a["rep_type"] == "1" else 0) else NG
    if r["K53"] != want: bad.append((i, "K53s", r["K53"], want))
    if r["K52"] != (OK if b["s6_ok"] == "置ける" and t["t10_px"] else "置けない"): bad.append((i, "K52s", r["K52"]))
    if r["K57"] != (OK if t["t10_px"] else "置けない"): bad.append((i, "K57s", r["K57"]))
    # K48〜K50: 中の項目の答えから規則で
    eight = [(c[4:], r[c]) for c in r if c.startswith("K47_") and not c.endswith("_reason") and r[c]]
    if any(v == NG for _k, v in eight): w48 = NG
    elif any(v == UNK and r.get(f"K47_{k}_reason") != "どちらでもない" for k, v in eight): w48 = UNK
    else: w48 = OK
    if r["K48"] != w48: bad.append((i, "K48r", r["K48"], w48, len(eight)))
    ax = [c for c in ("K49_ダウ", "K49_線", "K49_平均線", "K49_オシレーター", "K49_値動き")]
    lo = sum(r[c] == OK for c in ax)
    hi = lo + sum(r[c] == UNK and r.get(c + "_reason") != "どちらでもない" for c in ax)
    if r["K49"] != (OK if lo >= 3 else NG if hi <= 2 else UNK): bad.append((i, "K49r", r["K49"], lo, hi))
    if r["K49_線"] != OK: bad.append((i, "K49線", r["K49_線"]))
    q = [r[c] for c in r if c.startswith("K50_") and c[4:5].isdigit() and c[4] != "4" and not c.endswith("_reason")]
    w50 = NG if NG in q else "まだ" if "まだ" in q else UNK if UNK in q else OK
    if r["K50"] != w50: bad.append((i, "K50r", r["K50"], w50, q))
tri = load("step_bm_items_tri.csv.gz", ""); src = load("step_bn_items2.csv.gz", "")
print("三角の表", len(tri), "違い", sum(tri[i][m["item"]] != src[i][m["item"]] for i in tri for m in MAP))
print("行", len(items), "id重複", len(items) - len(set(items)), "読み直した行", len(picks), "違い", len(bad))
print(bad[:15])
