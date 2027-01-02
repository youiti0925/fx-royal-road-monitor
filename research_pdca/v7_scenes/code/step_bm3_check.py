"""手順BM3 の確かめ: 対応表から csv で読み直して全行を比べる。導いた列は元の表から別の書き方で作り直す。python -B step_bm3_check.py DIR3"""
import csv
import pickle
import sys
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


MAP = list(csv.DictReader(open(T / "step_bm3_map.csv", encoding="utf-8")))
items = load("step_bm3_items.csv.gz"); ev = load("step_bn_events.csv.gz"); own = load("step_bn3_own.csv.gz")
bad = {}; n = 0


def ng(k, i, *a):
    bad.setdefault(k, []).append((i,) + a)


IN = {}
for f in Path(sys.argv[1]).glob("in_*of4.pkl"): IN.update(pickle.loads(f.read_bytes()))
import importlib.util
sys.dont_write_bytecode = True
sp = importlib.util.spec_from_file_location("br3", T.parent / "code/step_br_check.py"); BR = importlib.util.module_from_spec(sp); sp.loader.exec_module(BR)
np = BR.np
B = BR.bars(BR.minutes(), "M5")
tris = {}
for i, e in ev.items():
    if e["src"] == "三角": tris.setdefault((e["event_id"], e["side"]), []).append((e["brk_t"], i))
old = load("step_bm2_items.csv.gz"); oldt = load("step_bm2_items_tri.csv.gz")
CH = "K22 K25 K29 K30 K33 K38 K43 K53 K47 K48 K49 K50".split()
NECKS = ("二つの山", "二つの底", "三尊", "逆三尊")
bp = load("step_bp_main.csv"); recent = 0


def inside(sg, brk, entry, stop):
    i = int(np.searchsorted(B["end"], np.datetime64(brk, "ns"), "right")) - 1; n = int(np.searchsorted(B["end"], np.datetime64(entry, "ns"), "right"))
    ext = B["h"][max(i - 12, 0):n].max() if sg < 0 else B["l"][max(i - 12, 0):n].min()
    return OK if sg * (float(stop) - ext) > 1e-9 else NG


for i, r in items.items():
    p = r["period"]; n += 1; o = old[i]
    for m in MAP:
        k = m["item"]
        if k not in CH and r[k] != o[k]: ng("不変" + k, i, r[k], o[k])
    e = ev[i]; hit = [x for t, x in tris.get((e["event_id"], e["side"]), []) if t <= e["t"]]
    bi = load("step_bi_table.csv.gz")[i]; b2 = load("step_bi2_table.csv.gz")[i]; bu = load("step_bu_neck.csv.gz")[i]; x = IN[i]
    sg = 1 if r["side"] == "買い" else -1
    if r["K22"] != (OK if hit or bi["rep_type"] == "1" else b2["k22_slant_near_2"]): ng("K22", i)
    name = bu["k38_name_flat_height"]
    if r["pattern_name"] != name: ng("name", i)
    if not hit and (r["K25"] == "対象外") != (not name): ng("K25対象外", i, r["K25"], name)
    if hit and r["K25"] != own[hit[0]]["K25_own"]: ng("K25own", i)
    if not hit and r["K25"] != x["k25"]: ng("K25", i)
    nk = x.get("neck"); want33 = NG if not hit and o["K33"] == OK and not (nk["extreme"] == OK and nk["head"] != NG) else o["K33"]
    z = load("step_bz_check.csv.gz")[i]
    if r["K36_bz"] != z["K36_bz"] or r["K36_flip_only"] != z["K36_flip_only"]: ng("K36比べ", i)
    if r["K29"] == OK and z["K29_fix"] != OK: ng("K29", i)
    if z["K29_fix"] == OK and r["K29"] != OK and not (nk and (nk["extreme"] != OK or nk["head"] == NG)): ng("K29落とし過ぎ", i)
    kk = load("step_bz_k56.csv").get(i)
    if r["K56_spread"] != (kk["bz_K56_スプレッド込み"] if kk else ""): ng("K56spread", i)
    if r["K29_bm2"] != o["K29"]: ng("K29_bm2", i)
    b6 = load("step_bb6_rows.csv.gz")[i]; pair = (b6["k43_returns_ok"], b6["k43_depth_ok_movepre_scene"])
    if r["K43"] != (NG if NG in pair else OK if pair == (OK, OK) else UNK) or r["K43_returned"] != o["K43"]: ng("K43", i)
    s6 = load("step_ba3_{p}.csv.gz", p)[i]; want53 = o["K53"]
    if bi["rep_type"] == "2" and s6["s6_ok"] == "置ける": want53 = OK if sg * (float(s6["s6_swing_px"]) - float(s6["s6_px"])) > 1e-9 else NG
    if r["K53"] != want53 or r["K53_second"] != o["K53"]: ng("K53", i, r["K53"], want53)
    v = load("step_bv_rows.csv.gz")[i]
    if (r["K43_bv"], r["entry_strategy_bv"], r["K28_bv"]) != (v["K43_bv"], v["entry_strategy_bv"], v["K28_bv"]): ng("bv列", i)
    if r["K33"] != want33 or r["K33_name_only"] != o["K33"]: ng("K33", i, r["K33"], want33)
    if nk and nk["neck_name"] == bi["k38_name"] and nk["extreme"] != bu["neck_is_extreme"]: ng("neck_vs_bu", i)
    nm = bi["k38_name"]
    if nm.split("(")[0] in NECKS: want38 = OK if bu["neck_is_extreme"] == OK and bu["neck_head_out"] != NG else NG
    else: want38 = OK if name in ("上昇ウェッジ", "下降ウェッジ", "対称三角", "上昇三角", "下降三角") or "フラッグ" in name else NG
    if r["K38"] != want38: ng("K38", i, r["K38"], want38)
    why = load("items45_{p}.csv.gz", p)[i]["K33_why"]; nok = "首を終値で抜けた" in why.split(" / 型の抜け")[0]
    c = int(bi["k30B_n"]) - (bi["k31B_reach50"] == OK) - (nok or "型の抜け(M162)=○" in why)
    cnt = c + ((nok and nk["extreme"] == OK and nk["head"] != NG) or x["pb"] == OK) + (load("step_bi3_table.csv.gz")[i]["k31C_reach50_fix"] == OK)
    if r["K30"] != (OK if cnt >= 2 else NG): ng("K30", i, r["K30"], cnt)
    q = bp.get(i); s6 = load("step_ba3_{p}.csv.gz", p)[i]
    stop = q["損切り"] if q else s6["s6_px"] if s6["s6_ok"] == "置ける" else ""
    want = inside(sg, e["brk_t"], q["入る時刻_utc"] if q else r["time_utc"], stop) if stop else UNK
    if r["stop_inside_recent"] != want: ng("recent", i, r["stop_inside_recent"], want)
    if "線" in r["K09_name"] and r["K47_支え・抵抗"] != OK: ng("K09支え", i)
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
tri = load("step_bm3_items_tri.csv.gz"); bl = load("step_bl_tri.csv.gz")
for i, r in tri.items():
    o = oldt[i]; y = bl[i]; sg = 1 if y["c_side"] == "上" else -1
    for m in MAP:
        k = m["item"]
        if k not in "K22 K25 K29 K30 K38 K45 K47 K48 K49 K50 K52".split() and r[k] != o[k]: ng("tri不変" + k, i, r[k], o[k])
    v = load("step_bn_items.csv.gz")[i]["k45_state_verdict"]
    if r["K45"] != {"待ち": "まだ", "決まらない": UNK}.get(v, v): ng("tri_K45", i)
    if r["K22"] != OK or r["K52"] != (OK if y["c_stop_ok"] == "置ける" and y["c_t10_px"] else "置けない"): ng("tri_K22K52", i)
    if r.get("K47_支え・抵抗") != OK: ng("tri支え", i, r.get("K47_支え・抵抗"))
    if y["c_stop_ok"] == "置ける":
        if r["stop_inside_recent"] != inside(sg, y["c_break_t"], y["c_entry_t"], y["c_stop_px"]): ng("tri_recent", i)
        if abs(abs(float(y["c_stop_px"]) - float(r["K54_swing_px"])) - .01) > .0015: ng("tri_swing", i, y["c_stop_px"], r["K54_swing_px"])
print("行", n, "id重複", n - len(set(items)), "三角", len(tri), "違いのある項目", {k: len(v) for k, v in bad.items()})
for k, v in bad.items(): print(k, v[:3])
