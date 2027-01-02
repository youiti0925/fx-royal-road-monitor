"""手順FA2 の K14_抜けた幅pips と K14_割った足。答えを決める足と同じ足(K14_足)の終値で、値段の足の後に一番大きく割った(越えた)幅。
+ は割った pips、0 以下は残り。5分足で測った前の値は _5分 の列に残す。○× は変えない。python -B step_fa2_k14w.py"""
import gzip
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"
_sp = importlib.util.spec_from_file_location("fa2_a", HERE / "code/step_fa_cols.py"); A = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(A)
S, read, np, pd = A.S, A.read, A.np, A.pd


def width(d, tf, v, t_swing, now, sg):
    """tf の足で、値段の足(終わり t_swing)より後の終値。後の足が無ければ直前の足の終値(残り)。-> (幅pips, 足の終わり)"""
    e = d.end[tf]; a = int(np.searchsorted(e, np.datetime64(t_swing, "ns"), "right")); z = d.n_at(tf, now); a = min(a, z - 1)
    over = sg * (v - d.arr[tf][3][a:z]) * 100; k = int(np.argmax(over))
    return round(float(over[k]), 1) + 0.0, str(e[a + k])[:16]


if __name__ == "__main__":
    p = TAB / "step_fa2_cols.csv.gz"; T = A.rd(p.name); M = A.rd("step_dw6_main.csv.gz").set_index("id")
    if "K14_抜けた幅pips_5分" not in T: T = T.rename(columns={"K14_抜けた幅pips": "K14_抜けた幅pips_5分", "K14_割った足": "K14_割った足_5分"})
    m1, c = S.load(A.CACHE); assert str(m1.t.max()) < "2024-02-01"; d = read.prep(c)
    wid, bar = [], []
    for r in T.itertuples():
        if r.K14_main_値段 == "": wid.append(""); bar.append(""); continue
        q = M.loc[r.id]; now = np.datetime64(q["入る時刻_utc"], "ns"); sg = 1 if q["向き"] == "買い" else -1
        v, t = width(d, r.K14_足, float(r.K14_main_値段), r.K14_main_山谷の足, now, sg)
        wid.append(v); bar.append(t if v > 0 else "")
    T["K14_抜けた幅pips"], T["K14_割った足"] = wid, bar
    head = gzip.decompress(p.read_bytes()).decode().split("\n", 1)[0] + "\n"
    p.write_bytes(gzip.compress((head + T.to_csv(index=False)).encode(), mtime=0))
    w = pd.to_numeric(T["K14_抜けた幅pips"], errors="coerce"); ng, ok = T.K14_main == "×", T.K14_main == "○"
    print("数字なし", int(w.isna().sum()), "× の行", int(ng.sum()), "× で幅<=0", T.id[ng & ~(w > 0)].tolist()[:20])
    print("○ の行", int(ok.sum()), "○ で幅>0", T.id[ok & (w > 0)].tolist()[:20], int((ok & (w > 0)).sum()))
    print("× 1pips未満", int((ng & (w < 1)).sum()), "× の割った足が K14_main_割った足より前", int((ng & (T["K14_割った足"] < T["K14_main_割った足"])).sum()))
