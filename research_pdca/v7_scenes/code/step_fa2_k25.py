"""手順FA2 の K25_main(FIX_HISTORY 257: K25_fix か K25_line のどちらかが × なら ×)。三角(c_cf)は K25_new のまま。勝ち負けは読まない。
python -B step_fa2_k25.py  -> 表 step_fa2_cols に K25_main・K25_main_理由 を足して書き直し、違いを出す"""
import gzip
import importlib.util
import pickle
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"
_sp = importlib.util.spec_from_file_location("fa2_a", HERE / "code/step_fa_cols.py"); A = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(A)
pd = A.pd
ADD4 = Path("/tmp/claude-0/s/297670254253/scratchpad/add4/full/k25.pkl")       # 増えた4行の K25_fix・K25_line(step_dw6_add4 の stage k25)
NEWROWS = "R0625 R2410 R2444 X5027".split()
OK, NG, MADA = "○", "×", "まだ"


def sources():
    CX = A.rd("step_cx2b_cols.csv.gz").set_index("id").to_dict("index"); DN = A.rd("step_dn_cols.csv.gz").set_index("id").to_dict("index")
    add = pickle.loads(ADD4.read_bytes())
    for i in NEWROWS: CX[i], DN[i] = add[i]["cx"], add[i]["dn"]
    stale = [i for i, v in add.items() if i not in NEWROWS and i in DN and any(str(v["dn"][k]) != DN[i][k] for k in ("K25_line", "K25_line_state"))]
    return CX, DN, stale


def line_text(d):
    k = next((k for k in ("main", "upper") if d.get(f"K25_{k}_state") == d.get("K25_line_state")), "main")
    return f"K25_line={d['K25_line']}(足={d.get(f'K25_{k}_tf', '')}、形={d.get(f'K25_{k}_name', '')}、状態={d['K25_line_state']}、線 上{d.get(f'K25_{k}_upper', '')}・下{d.get(f'K25_{k}_lower', '')})"


def fix_text(c):
    return f"K25_fix={c.get('K25_fix', '')}(足={c.get('K25_tf', '')}、形={c.get('K25_shape', '')}、線 上{c.get('K25_upper_at_entry', '')}・下{c.get('K25_lower_at_entry', '')})"


def main():
    CX, DN, stale = sources()
    fa = A.rd("step_fa_cols.csv.gz").set_index("id")
    p = TAB / "step_fa2_cols.csv.gz"; T = A.rd(p.name)
    val, why = [], []
    for i in T.id:
        new, form = fa.at[i, "K25_new"], fa.at[i, "形"]
        c, d = CX.get(i, {}), DN.get(i, {})
        f, l = c.get("K25_fix", ""), d.get("K25_line", "")
        if form == "c_cf": v, w = new, "三角(三角の表のまま)"
        elif NG in (f, l):
            v = NG; w = " / ".join(t for t, hit in ((fix_text(c), f == NG), (line_text(d) if d else "", l == NG)) if hit)
        elif MADA in (f, new): v, w = MADA, (line_text(d) + " → 終値の抜けの時刻が無い" if d else fix_text(c))
        elif new: v, w = new, (fix_text(c) if f not in ("", "対象外") else line_text(d) if d else fix_text(c))
        else: v, w = (f if f not in ("", "対象外") else l), (line_text(d) if d else fix_text(c))        # 前の表に行が無い(増えた4行)
        val.append(v); why.append(w)
    T["K25_main"], T["K25_main_理由"] = val, why
    head = p.read_bytes(); head = gzip.decompress(head).decode().split("\n", 1)[0] + "\n"
    p.write_bytes(gzip.compress((head + T.to_csv(index=False)).encode(), mtime=0))
    diff = [(i, fa.at[i, "group"], fa.at[i, "K25_new"], v) for i, v in zip(T.id, val) if v != fa.at[i, "K25_new"]]
    bad = [i for i, v in zip(T.id, val) if fa.at[i, "形"] != "c_cf" and NG in (CX.get(i, {}).get("K25_fix"), DN.get(i, {}).get("K25_line")) and v != NG]
    nobrk = [i for i, v in zip(T.id, val) if v == OK and DN.get(i, {}).get("K25_line_state") == "同じ向きへ抜けた" and not any(DN[i].get(f"K25_{k}_brk_t") for k in ("main", "upper") if DN[i].get(f"K25_{k}_state") == "同じ向きへ抜けた")]
    print("K25_new との違い", len(diff)); [print("  ", x) for x in diff]
    print("× なのに × でない", len(bad), bad[:10]); print("K25_fix ○ で線は終値の抜けなし(○のまま)", len(nobrk), nobrk)
    print("step_dn_cols と add4 の作り直しで違う行", stale)


if __name__ == "__main__":
    main()
