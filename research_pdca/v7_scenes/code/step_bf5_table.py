"""実験。観測専用 / READY通知不可 / 売買未使用。手順BF 5回目: K34の間の振れを実体の端から測る列と、ひげだけの底(山)の列を足す。前の列と行は残す。勝ち負けは計算しない。
python -B step_bf5_table.py part DIR 置き場 始め 終わり
python -B step_bf5_table.py join 置き場
python -B step_bf5_table.py cut DIR 始め 終わり     (30行のうちの一部: 時刻より後の1分足を消して作り直す)"""
import gzip
import importlib.util
import io
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
_sp = importlib.util.spec_from_file_location("v7bf4t", HERE / "code/step_bf4_table.py")
H = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(H)
F, S, read, np, pd = H.F, H.S, H.read, H.np, H.pd
NEW = ("k34_mid_body_atr", "K34_body05", "K34_body10", "k34_wick_atr", "k34_wick_only")
HEAD = ("# 実験。観測専用 / READY通知不可 / 売買未使用。手順BF 5回目。左は前の列のまま、右が新しい列(どれも止める条件ではない)。勝ち負けは計算していない。\n"
        "# 全部AIの仮: 二つの底は(間の足の終値の一番高い所)-(二つの底の足の実体の下端の高い方)、二つの山は(二つの山の足の実体の上端の低い方)-(間の足の終値の一番低い所)を場面の足のATRで割る。K34_body05/10 は K34○ かつ 0.5/1.0 以上。\n"
        "# k34_wick_atr は二つの底(山)の足の、足の端から実体の端までの長い方÷ATR。k34_wick_only は 1.0 以上で ○。\n")


def prev():
    Y = pd.read_csv(HERE / "tables/step_bf4_table.csv.gz", skiprows=3, dtype=str, keep_default_na=False)
    assert len(Y) == 9585
    return Y


def measure(d, y):
    w = H.measure(d, y); tf = y["tf"]; O, Hi, L, C = (d.arr[tf][k] for k in range(4)); ia, ib, top = w["ia"], w["ib"], w["top"]
    ends = [Hi[i] if top else L[i] for i in (ia, ib)]
    assert all(abs(e - w["neck"][k]) < 1e-9 for e, k in zip(ends, ("a_px", "b_px")))   # 列の並びが O,H,L,C である確かめ
    body = [max(O[i], C[i]) if top else min(O[i], C[i]) for i in (ia, ib)]
    near = float(min(body) if top else max(body))
    val = None if w["far"] is None else float(near - w["far"] if top else w["far"] - near) / w["atr"]
    wick = float(max(abs(e - b) for e, b in zip(ends, body))) / w["atr"]
    return dict(w, near=near, val=val, wick=wick)


# K34 の主の列(K34_body05)
def derive(y, d):
    if y["K34"] not in ("○", "×"): return dict(k34_mid_body_atr="", K34_body05=y["K34"], K34_body10=y["K34"], k34_wick_atr="", k34_wick_only=y["K34"])
    w = measure(d, y)
    o = dict(k34_mid_body_atr="" if w["val"] is None else f"{w['val']:.2f}", k34_wick_atr=f"{w['wick']:.2f}", k34_wick_only="○" if w["wick"] >= 1.0 else "×")
    for col, lim in (("K34_body05", .5), ("K34_body10", 1.0)):
        o[col] = "○" if y["K34"] == "○" and w["val"] is not None and w["val"] >= lim else "×"
    return o


def part(folder, tmp, a, b):
    d = F.load(folder); Y = prev(); Y = Y[Y.K34.isin(["○", "×"])]; start = time.time()
    rows = [dict(id=y["id"], **derive(y, d)) for y in Y.iloc[a:b].to_dict("records")]
    Path(tmp).mkdir(parents=True, exist_ok=True); pd.DataFrame(rows).to_csv(Path(tmp) / f"p{a:05d}.csv", index=False)
    print("行", len(rows), "/", len(Y), f"{time.time() - start:.0f}秒")


def join(tmp):
    P = pd.concat([pd.read_csv(p, dtype=str, keep_default_na=False) for p in sorted(Path(tmp).glob("p*.csv"))]).set_index("id")
    Y = prev(); ap = Y.K34.isin(["○", "×"]); assert len(P) == ap.sum() and P.index.is_unique
    for c in NEW: Y[c] = [P.at[i, c] if a else ("" if c.endswith("_atr") else k) for i, a, k in zip(Y.id, ap, Y.K34)]
    assert len(Y) == 9585 and Y.iloc[:, :len(prev().columns)].equals(prev())
    buf = io.StringIO(); buf.write(HEAD); Y.to_csv(buf, index=False)
    with open(HERE / "tables/step_bf5_table.csv.gz", "wb") as f, gzip.GzipFile(fileobj=f, mode="wb", mtime=0) as z: z.write(buf.getvalue().encode())
    rows = []
    for old, col in (("K34", "K34_body05"), ("K34", "K34_body10"), ("K34_close05", "K34_body05"), ("K34_close10", "K34_body10"), ("K34", "k34_wick_only"), ("K34_body05", "k34_wick_only")):
        for (a, b), n in Y.groupby([old, col]).size().items(): rows.append(dict(old=old, new=col, before=a, after=b, rows=n))
    for col in ("k34_mid_close_atr", "k34_mid_body_atr", "k34_wick_atr"):
        v = Y[Y[col] != ""][col].astype(float); ok = Y[(Y[col] != "") & (Y.K34 == "○")][col].astype(float)
        rows.append(dict(new=col, after="マイナスの行(数のある行)", rows=int((v < 0).sum()), before=len(v)))
        rows.append(dict(new=col, after="マイナスの行(K34○)", rows=int((ok < 0).sum()), before=len(ok)))
        for nm, x in (("最小", v.min()), ("下から4分の1", v.quantile(.25)), ("真ん中", v.median()), ("上から4分の1", v.quantile(.75)), ("最大", v.max())):
            rows.append(dict(new=col, after=nm, rows=round(float(x), 2)))
    C = pd.DataFrame(rows).fillna(""); out = HERE / "tables/step_bf5_counts.csv"; out.write_text(HEAD); C.to_csv(out, mode="a", index=False)
    print(C.to_string(index=False))
    K = pd.read_csv(HERE / "tables/step_bf4_key.csv", comment="#")[["pic", "id"]].merge(Y[["id", "K34_close05", "k34_mid_body_atr", "K34_body05", "K34_body10", "k34_wick_atr", "k34_wick_only"]], on="id", how="left")
    K.to_csv(HERE / "tables/step_bf5_bf4rows.csv", index=False); print(K.to_string(index=False))


def cut(folder, a, b):
    m1, _ = S.load(folder); T = pd.read_csv(HERE / "tables/step_bf5_table.csv.gz", skiprows=3, dtype=str, keep_default_na=False)
    V = T[T.K34.isin(["○", "×"])]; idx = [int((j + .3) * len(V) / 30) for j in range(30)]; bad = 0
    for n, i in enumerate(idx[a:b], a + 1):
        y = V.iloc[i].to_dict(); t = pd.Timestamp(y["time_utc"])
        d2 = read.prep(read.v5.C(m1[m1.t < t].reset_index(drop=True), t)); new = derive(y, d2)
        diff = [(x, y[x], new[x]) for x in NEW if new[x] != y[x]]
        bad += bool(diff); print("cut", n, y["id"], "違い" if diff else "同じ", diff, flush=True)
    print(f"違う行 {bad} / {len(idx[a:b])}")


if __name__ == "__main__":
    m = sys.argv[1]
    if m == "part": part(sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5]))
    elif m == "join": join(sys.argv[2])
    else: cut(sys.argv[2], int(sys.argv[3]), int(sys.argv[4]))
