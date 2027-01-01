"""実験。観測専用 / READY通知不可 / 売買未使用。手順CX3: 平均線(SMA20)の強さを記録の列で残す。決まりは変えない。勝ち負けは計算しない。
python -B step_cx3_ma.py -> tables/step_cx3_ma.csv.gz(step_cv の全行)。場面の時刻と入る時刻の両方。足は場面の足、符号は入る向きが+。"""
import gzip
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"
sp = importlib.util.spec_from_file_location("cx3p", HERE / "code/step_cx3_pics.py"); C = importlib.util.module_from_spec(sp); sp.loader.exec_module(C)
pd, np, MG, P, MI = C.pd, C.np, C.MG, C.P, C.MI


def main():
    sp_ = importlib.util.spec_from_file_location("cx3bd", HERE / "code/step_bd_table.py"); BD = importlib.util.module_from_spec(sp_); sp_.loader.exec_module(BD)
    R = MG.rd(MG.pick("数える表"))
    it = pd.concat([MG.rd(f"items45_{p}.csv.gz") for p in ("halfyear", "2y_extra")]).set_index("id")
    tri = MG.rd("step_bn_items2.csv.gz").set_index("id")
    d = C.setup()[1]; rows = []; cache = {}

    def one(tf, T, sg):
        if (tf, T) not in cache:
            t = np.datetime64(T, "ns"); a = MI.indicators(P.B.C.bars(d, tf, t))["s20"]
            cache[tf, T] = (float(a.iat[-1] - a.iat[-4]), float(a.iat[-1] - a.iat[-11]), float(BD.atr(d, "M15", t)))
        d3, d10, atr = cache[tf, T]; p3, p10 = 100 * sg * d3, 100 * sg * d10
        return dict(d3_pips=round(p3, 2), d10_pips=round(p10, 2), d3_atr15=round(p3 / atr, 3), d10_atr15=round(p10 / atr, 3),
                    d3_d10_opposite=1 if p3 * p10 < 0 else 0, atr15_pips=round(atr, 2))

    for n, r in enumerate(R.to_dict("records")):
        i = r["id"]; src = tri if r["形"] == "c" else it; sg = 1 if r["向き"] == "買い" else -1
        tf, Ts, Te = src.at[i, "tf"], src.at[i, "time_utc"][:16], r["入る時刻_utc"][:16]
        o = dict(id=i, tf=tf, time_scene=Ts, time_entry=Te)
        for head, T in (("scene", Ts), ("entry", Te)): o.update({f"{head}_{k}": v for k, v in one(tf, T, sg).items()})
        rows.append(o)
        if n % 500 == 499: print(n + 1, flush=True)
    X = pd.DataFrame(rows); assert len(X) == len(R) and X.id.is_unique
    head = ("# 実験。観測専用 / 売買未使用。手順CX3。SMA20(場面の足 tf)の3本差・10本差。入る向きが+。pips と 15分足ATR比。d3_d10_opposite=3本と10本が逆向き。"
            "scene=場面の時刻、entry=入る時刻(その時刻までに閉じた足)。決まりは変えていない。勝ち負けは計算していない。\n")
    (TAB / "step_cx3_ma.csv.gz").write_bytes(gzip.compress((head + X.to_csv(index=False)).encode(), mtime=0))
    print("行", len(X), {h: dict(逆向き=int(X[f"{h}_d3_d10_opposite"].sum()), 三本が逆=int((X[f"{h}_d3_pips"] <= 0).sum())) for h in ("scene", "entry")})
    print(X[["scene_atr15_pips", "entry_atr15_pips", "entry_d3_pips", "entry_d10_pips"]].describe().round(2).to_string())


if __name__ == "__main__":
    main()
