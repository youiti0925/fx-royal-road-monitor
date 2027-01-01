"""実験。観測専用 / READY通知不可 / 売買未使用。手順BM3: K29 を step_bz_check の K29_fix と同じ決まりにし、B の首は「はっきりした形」だけにする。
python -B step_bm3_k29.py DIR2 DIR3。A=今の主の K31○で帯が今の値段から1時間足ATR1つ以内、B=首(はっきりした形)か型の線が外側で1ATR以内、C=役割の帯が近い。勝ち負けは計算しない。"""
import importlib.util
import pickle
import re
import sys
from pathlib import Path
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]
sp = importlib.util.spec_from_file_location("bd3k", H / "code/step_bd3_table.py"); B3 = importlib.util.module_from_spec(sp); sp.loader.exec_module(B3)
BM, BD, np, read = B3.BM, B3.BD, B3.np, B3.read
pd = __import__("pandas")
OK, NG = "○", "×"


def rd(f):
    return pd.read_csv(H / "tables" / f, comment="#", dtype=str, keep_default_na=False).set_index("id")


def main(DIR2, DIR3):
    IN, X = {}, {}
    for f in Path(DIR3).glob("in_*of4.pkl"): IN.update(pickle.loads(f.read_bytes()))
    for f in Path(DIR2).glob("tri_*of2.pkl"): X.update(pickle.loads(f.read_bytes()))
    m1, c = B3.S.load(B3.CACHE); d = read.prep(c)
    z = rd("step_bz_check.csv.gz"); old = rd("step_bm2_items.csv.gz"); rows = []
    for i, r in z.iterrows():
        v = r.K29_fix; why = "step_bz の K29_fix" if v == OK else ""
        nk = IN[i].get("neck")
        if v == OK and nk and not (nk["extreme"] == OK and nk["head"] != NG):      # 首がはっきりしない -> 型の線だけが B になれる
            T = np.datetime64(old.at[i, "time_utc"], "ns"); sg = 1 if old.at[i, "side"] == "買い" else -1
            e, _ = BM.pattern_line(d, T, sg, old.at[i, "tf"]); now = BD.now_px(d, T)
            if e is None or sg * (now - e["now_px"]) < 0 or 100 * abs(now - e["now_px"]) > BD.atr(d, "H1", T): v, why = NG, "首がはっきりしない形で、型の線も無い"
        rows.append(dict(id=i, K29=v, K29_bm2=old.at[i, "K29"], K29_bz_fix=r.K29_fix, why=why))
    bl = rd("step_bl_tri.csv.gz"); tri = rd("step_bm2_items_tri.csv.gz"); i2 = rd("step_bn_items2.csv.gz")
    for i, r in tri.iterrows():
        v, why = NG, ""
        if r.K31 == OK and r.K36 == OK:
            x = X[i]; T = np.datetime64(bl.at[i, "c_break_t"], "ns"); now = BD.now_px(d, T); a1 = BD.atr(d, "H1", T)
            s, e = float(x["k31C_start_px"]), float(x["k31C_end_px"]); lo, hi = sorted((e + .5 * (s - e), e + .618 * (s - e)))
            clo, chi = map(float, re.search(r"帯 \S+ ([\d.]+)〜([\d.]+)", i2.at[i, "K36_why"]).groups())
            near = lambda a, b: 100 * max(a - now, now - b, 0) <= a1 + 1e-9
            t = i2.at[i, "K29_why"]; n = int(re.search(r"根拠 (\d) 個", t)[1])
            bnear = n - ("K31=○" in t) - 1 >= 1                                     # 前の数から A と C を引いた残りが B
            v = OK if near(lo, hi) and near(clo, chi) and bnear else NG
            why = f"帯 {lo:.3f}〜{hi:.3f} 今 {now:.3f} A近い={near(lo, hi)} B近い={bnear} C近い={near(clo, chi)}"
            print(i, v, why)
        rows.append(dict(id=i, K29=v, K29_bm2=r.K29, K29_bz_fix="", why=why))
    out = pd.DataFrame(rows); assert len(out) == 9585 + 397
    import gzip
    (H / "tables/step_bm3_k29.csv.gz").write_bytes(gzip.compress(("# 実験。観測専用。手順BM3 の K29。止める条件ではない。\n" + out.to_csv(index=False)).encode(), mtime=0))
    print("○ 線", int((out.K29[:9585] == OK).sum()), list(out.id[:9585][out.K29[:9585] == OK]), "三角", int((out.K29[9585:] == OK).sum()), list(out.id[9585:][out.K29[9585:] == OK]))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
