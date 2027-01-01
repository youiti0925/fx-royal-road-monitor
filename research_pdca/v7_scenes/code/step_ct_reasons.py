"""実験。観測専用 / READY通知不可 / 売買未使用。手順CT: まとめた表の45項目の短い理由を全部の行で作る。○×は変えない。勝ち負けは計算しない。
python -B step_ct_reasons.py -> tables/step_ct_reasons.csv.gz(id,item,answer,reason)と、確かめの数(画面と tables/step_ct_reasons_check.csv)。
絵(step_cm_scene.py)も同じ関数 sources()・reasons() を使う。BM3 の notes() を元に、足りない所だけここで書く。"""
import functools
import gzip
import importlib.util
import re
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"


def _load(name, f):
    sp = importlib.util.spec_from_file_location(name, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


P = _load("ctpics", "step_bm3_pics.py")
MG = _load("ctmg", "step_cm_merge.py")
pd, ITEMS = MG.pd, MG.ITEMS
P.table = functools.lru_cache(maxsize=None)(P.table)          # 元の表は1回だけ読む


class Full(str):
    """notes() が理由の文を途中で切る([:n])のを止める。"""
    def __getitem__(self, k):
        return self if isinstance(k, slice) and k.start is None else str.__getitem__(self, k)


@functools.lru_cache(maxsize=None)
def context():
    M = MG.rd("step_cm_trades.csv.gz").set_index("id")
    base = MG.rd(MG.pick("数える表")).set_index("id")
    cl = {f: MG.rd(MG.pick(f)).set_index("id") for f in ("CL_線", "CL_三角")}
    return M, base, cl, MG.MAT.load_tri()


def sources(i):
    """絵と理由の材料(1つの辞書)。元の表の列に、BM の直しの列と、まとめた表の答えを重ねる。"""
    M, base, CL, X = context()
    row = M.loc[i].to_dict(); tri = row["形"] == "c"
    if not tri:
        v = P.sources(i, None); v["brk_event"] = P.rows_of(i, ["step_bn_events.csv.gz"])["brk_t"]
    else:
        v = P.rows_of(i, ["step_bn_items.csv.gz", "step_bn_items2.csv.gz"]); x = X[i]
        v.update({k: str(q) for k, q in x.items() if k not in ("facts", "run1")})
        v.update(P.rows_of(i, ["step_bm2_items_tri.csv.gz", "step_bl_tri.csv.gz", "step_bm3_items_tri.csv.gz"]))
        t = P.table("step_bl_tri.csv.gz"); v.update({"tri_" + k: q for k, q in t[t.id == i].iloc[0].to_dict().items()}); v["_facts"] = x["facts"]
    cl = CL["CL_三角" if tri else "CL_線"]
    v.update({k: q for k, q in cl.loc[i].to_dict().items() if q != "" and not k.startswith("time")})
    v.update({k: q for k, q in row.items() if k.startswith("K") or k == "pattern_name"})
    e = dict(row, id=i, side=row["向き"])
    changed = {k: base.at[i, k] for k in ITEMS if base.at[i, k] != row[k]}
    return row, v, e, changed, tri


def reasons(i):
    row, v, e, changed, tri = sources(i)
    w = {k: Full(x) if k.endswith(("_why", "_text")) and isinstance(x, str) else x for k, x in v.items()}
    q = P.notes(w, tri, e)
    fix(q, row, v, e, tri)
    for k, was in changed.items(): q[k] = f"[まとめで {was}→{row[k]}] " + q.get(k, "")
    for k in ITEMS: q[k] = str(q.get(k, "")).replace("【照らし中CC】", "").replace("【照らし中BV】", "")
    return row, v, e, q


def fix(q, row, v, e, tri):
    """理由の文の足りない所(全部の行に同じ決まり)。答えは変えない。"""
