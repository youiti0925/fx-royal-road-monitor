"""実験。観測専用 / READY通知不可 / 売買未使用。手順BE: ほかの係の表(BA の損切り K53、BD の K31・K36)を recompute に差し込んで K47〜K50 を付け直す。
python -B step_be_k53.py  -> tables/step_be_k53_{halfyear,2y_extra}.csv.gz と step_be_k53_counts.csv。勝ち負けは数えない。どの案も選ばない。"""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sp = importlib.util.spec_from_file_location("step_be_table_k53", HERE / "code/step_be_table.py"); TB = importlib.util.module_from_spec(sp); sp.loader.exec_module(TB)
pd, T_ = TB.pd, HERE / "tables"
HEAD = "# 実験・観測専用 / READY通知不可 / 売買未使用。K53 は手順BA(s1〜s5)、K31・K36 は手順BD の表を差し込んだ案。どれも選んでいない。\n"


def main():
    counts = []
    for p in TB.PERIODS:
        base = TB.base_table(p); facts = TB.load_facts(p)
        ba = TB.read_table(T_ / f"step_ba_{p}.csv.gz").set_index("id").reindex(base.id)
        ba2 = TB.read_table(T_ / f"step_ba2_{p}.csv.gz").set_index("id").reindex(base.id)
        bd = TB.read_table(T_ / "step_bd_table.csv.gz").set_index("id").reindex(base.id)
        stops = {f"s{n}": ba[f"K53_s{n}"] for n in (1, 2, 3, 4)}; stops["s5"] = ba2["K53_s5"]
        keep = pd.DataFrame({"id": base.id})
        for kname in ("今", "bd"):
            for sname, col in stops.items():
                t = base.copy(); t["K53"] = col.values; t["K53_why"] = f"手順BA の損切り案 {sname}"
                if kname == "bd":
                    for k in ("K31", "K36"): t[k] = bd[k].values
                    t["K31_why"] = bd["K31_why"].values if "K31_why" in bd else t["K31_why"]
                R = TB.recompute(t, facts)
                for k in ("K48", "K49", "K50"):
                    keep[f"{k}_{sname}_{kname}"] = R[k].values
                    v = R[k].value_counts()
                    counts.append(dict(period=p, K31_K36=kname, stop=sname, item=k, maru=int(v.get("○", 0)), batsu=int(v.get("×", 0)),
                                       mada=int(v.get("まだ", 0)), wakaranai=int(v.get("分からない", 0))))
        out = T_ / f"step_be_k53_{p}.csv.gz"
        out.unlink(missing_ok=True); keep.to_csv(out, index=False, compression="gzip")
    pd.DataFrame(counts).to_csv(T_ / "step_be_k53_counts.csv", index=False)
    print(pd.DataFrame(counts).to_string(index=False))


if __name__ == "__main__":
    main()
