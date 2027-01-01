"""手順BM2 の確かめ: 対応表から csv で読み直して全行を比べる。導いた列は元の表から別の書き方で作り直す。python -B step_bm2_check.py"""
import csv
import gzip
import io
from pathlib import Path
T = Path(__file__).resolve().parents[1] / "tables"
OK, NG, UNK = "○", "×", "分からない"
_c = {}


def load(name, p=""):
    f = name.replace("{p}", p)
    if f not in _c:
        raw = (gzip.open(T / f, "rt", encoding="utf-8") if f.endswith(".gz") else open(T / f, encoding="utf-8")).read()
        _c[f] = {r["id"]: r for r in csv.DictReader(io.StringIO("".join(l for l in raw.splitlines(True) if not l.startswith("#"))))}
    return _c[f]


MAP = list(csv.DictReader(open(T / "step_bm2_map.csv", encoding="utf-8")))
items = load("step_bm2_items.csv.gz"); ev = load("step_bn_events.csv.gz"); own = load("step_bn3_own.csv.gz")
bad = {}; n = 0


def ng(k, i, *a):
    bad.setdefault(k, []).append((i,) + a)


tris = {}
for i, e in ev.items():
    if e["src"] == "三角": tris.setdefault((e["event_id"], e["side"]), []).append((e["brk_t"], i))
for i, r in items.items():
    p = r["period"]; n += 1
    for m in MAP:
        k = m["item"]
        if m["file"] == "recompute" or m["file"] == "step_bm2_derived.csv.gz": continue
        v = load(m["file"], p).get(i, {}).get(m["column"], ""); kind = m["convert"]
        if kind == "count2": v = OK if int(v) >= 2 else NG
        if kind == "k36": v = OK if v == "○" else "まだ" if v == "まだ" else NG
        if kind == "k13": v = UNK if any(load(m["file"], p)[i][c] not in ("上げ", "下げ", "レンジ") for c in m["column"].split("|")) else OK
        if kind == "k45": v = {"待ち": "まだ", "決まらない": UNK}.get(v, v)
        if r[k] != v: ng(k, i, r[k], v)
    e = ev[i]; hit = [x for t, x in tris.get((e["event_id"], e["side"]), []) if t <= e["t"]]
    bi = load("step_bi_table.csv.gz")[i]; b2 = load("step_bi2_table.csv.gz")[i]; b3 = load("step_bi3_table.csv.gz")[i]
    if r["K25"] != (own[hit[0]]["K25_own"] if hit else bi["k25a_dir"]): ng("K25", i, r["K25"])
    if r["K33"] != (own[hit[0]]["K33_own"] if hit else load("step_bd3_table.csv.gz")[i]["k33_now"]): ng("K33", i, r["K33"])
    cnt = int(bi["k30B_n"]) - (bi["k31B_reach50"] == OK) + (b3["k31C_reach50_fix"] == OK)
    if r["K30"] != (OK if cnt >= 2 else NG): ng("K30", i, r["K30"], cnt)
    nm = bi["k38_name"]; sl = b2["k38_name_slope"]
    nm = sl if sl and (nm == "なし" or "三角" in nm or "ウェッジ" in nm) else nm
    if nm.split("(")[0] in ("二つの山", "二つの底", "三尊", "逆三尊"):
        q = load("step_bu_neck.csv.gz")[i]; want = OK if q["neck_is_extreme"] == OK and q["neck_head_out"] != NG else NG
    else: want = NG if nm == "なし" else OK
    if r["K38"] != want: ng("K38", i, r["K38"], want)
    q = load("step_bs_k40.csv.gz")[i]
    if q["K40_harami"] == OK: w41 = OK if q["K40_harami_candle_name"] else NG
    else: w41 = load("items45_{p}.csv.gz", p)[i]["K41"] if load("items45_{p}.csv.gz", p)[i]["K40"] != OK else None
    if w41 is not None and r["K41"] != w41: ng("K41", i, r["K41"], w41)
    if r["K47_ファンダ"] != load("step_bh_table.csv.gz")[i]["K01_agree"]: ng("K47ファンダ", i)
    v = bi["k45_state_verdict"]
    if r["K47_指標"] != (v if v in (OK, NG) else UNK): ng("K47指標", i, r["K47_指標"], v)
    q = load("step_bp_main.csv").get(i); k53 = r["K53"]; k56 = r["K56"]
    two = float(q["倍率"]) >= 2 if q and q["倍率"] else (k56 == OK if k56 in (OK, NG) else None)
    wr = UNK if two is None or k53 not in (OK, NG) else OK if k53 == OK and two else NG
    if r["K47_損切りの位置"] != wr: ng("K47リスク", i, r["K47_損切りの位置"], wr)
    if r["K13"] != load("step_bx_fix.csv.gz")[i]["K13_fix"] or r["K49_line2"] != load("step_bx_fix.csv.gz")[i]["K49_line2"]: ng("bx", i)
    eight = [(c[4:], r[c]) for c in r if c.startswith("K47_") and c != "K47_raw" and not c.startswith("K47_リスク") and not c.endswith("_reason") and r[c]]
    w48 = NG if any(x == NG for _k, x in eight) else UNK if any(x == UNK and r.get(f"K47_{c}_reason") != "どちらでもない" for c, x in eight) else OK
    if r["K48"] != w48 or len(eight) != 8: ng("K48", i, r["K48"], w48)
    ax = ["K49_ダウ", "K49_線", "K49_平均線", "K49_オシレーター", "K49_値動き"]
    lo = sum(r[c] == OK for c in ax); hi = lo + sum(r[c] == UNK and r.get(c + "_reason") != "どちらでもない" for c in ax)
    if r["K49"] != (OK if lo >= 3 else NG if hi <= 2 else UNK): ng("K49", i, r["K49"], lo, hi)
    q = [r[c] for c in r if c.startswith("K50_") and c[4:5].isdigit() and c[4] != "4" and not c.endswith("_reason")]
    w50 = NG if NG in q else "まだ" if "まだ" in q else UNK if UNK in q else OK
    if r["K50"] != w50 or len(q) != 5: ng("K50", i, r["K50"], w50)
assert n == 9585
by = load("step_by_k09.csv.gz")
for i, r in load("step_bm2_items.csv.gz").items():
    if r["K09"] != by[i]["K09_fix_wide"]: ng("K09", i)
    if "線" in r["K09_name"] and r["K47_支え・抵抗"] != OK: ng("K09支え", i, r["K09_name"], r["K47_支え・抵抗"])
tri = load("step_bm2_items_tri.csv.gz"); prev = load("step_bn_items2.csv.gz")
for i, r in tri.items():
    if r["K25"] != own[i]["K25_own"] or r["K33"] != own[i]["K33_own"]: ng("tri_K25K33", i)
    for m in MAP:
        k = m["item"]
        if k not in "K06 K09 K13 K14 K20 K22 K25 K30 K31 K33 K40 K41 K47 K48 K49 K50".split() and r[k] != prev[i][k]: ng("tri_" + k, i, r[k], prev[i][k])
print("行", n, "id重複", n - len(set(items)), "三角", len(tri), "違いのある項目", {k: len(v) for k, v in bad.items()})
for k, v in bad.items(): print(k, v[:3])
