"""実験。観測専用 / READY通知不可 / 売買未使用。手順BF 4回目: K34の「間の振れ」を終値で測る列を足す。前の列は残す。行は消さない。勝ち負けは計算しない。
python -B step_bf4_table.py part DIR 置き場 始め 終わり   (K34 が ○× の行の一部)
python -B step_bf4_table.py join 置き場
python -B step_bf4_table.py cut DIR 始め 終わり           (30行のうちの一部: 時刻より後の1分足を消して作り直す)"""
import gzip
import importlib.util
import io
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
_sp = importlib.util.spec_from_file_location("v7bf3t", HERE / "code/step_bf3_table.py")
G = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(G)
F, M, S, read, np, pd, I = G.F, G.M, G.S, G.read, G.np, G.pd, G.I
NEW = ("k34_mid_close_atr", "k34_mid_bars", "K34_close05", "K34_close10")
HEAD = ("# 実験。観測専用 / READY通知不可 / 売買未使用。手順BF 4回目。左は前の列のまま、右が新しい列(止める条件ではない)。勝ち負けは計算していない。\n"
        "# 全部AIの仮: 二つの底は(間の足の終値の一番高い所)-(二つの底の足の終値の高い方)、二つの山は(二つの山の足の終値の低い方)-(間の足の終値の一番低い所)を場面の足のATRで割る。\n"
        "# k34_mid_bars は二つの足の間にある本数(両端は数えない)。K34_close05/10 は K34○ かつ 0.5/1.0 以上。間の足が無い行は数が空で ×。\n")


def prev():
    Y = pd.read_csv(HERE / "tables/step_bf3_table.csv.gz", skiprows=2, dtype=str, keep_default_na=False)
    assert len(Y) == 9585
    return Y


def measure(d, y):
    """-> dict(neck, top, ia, ib, x(首に近い方の終値), far(間の終値の一番遠い所), atr, mid(ひげの深さ), val, bars)"""
    T = np.datetime64(y["time_utc"], "ns"); tf = y["tf"]; sg = 1 if y["side"] == "買い" else -1
    neck = read.necks(d, T, tf)["bottoms" if sg > 0 else "tops"]; top = neck["name"].startswith("二つの山")
    assert neck["name"].startswith("二つの"), (y["time_utc"], neck["name"])
    ia, ib = (int(np.searchsorted(d.end[tf], np.datetime64(neck[k], "ns"), "left")) for k in ("a_t", "b_t"))
    assert ia < ib < d.n_at(tf, T)
    atr = I.scene_atr(dict(R=dict(T=str(T)[:19]), d=d, tf=tf)); C = d.arr[tf][3]; between = C[ia + 1:ib]
    near = min(C[ia], C[ib]) if top else max(C[ia], C[ib])
    far = (between.min() if top else between.max()) if len(between) else None
    val = None if far is None else float(near - far if top else far - near) / atr
    mid = float(min(neck["a_px"], neck["b_px"]) - neck["neck_px"] if top else neck["neck_px"] - max(neck["a_px"], neck["b_px"])) / atr
    return dict(neck=neck, top=top, ia=ia, ib=ib, near=float(near), far=None if far is None else float(far), atr=atr, mid=mid, val=val, bars=ib - ia - 1)


def derive(y, d):
    if y["K34"] not in ("○", "×"): return dict(k34_mid_close_atr="", k34_mid_bars="", K34_close05=y["K34"], K34_close10=y["K34"])
    w = measure(d, y)
    assert abs(w["mid"] - float(y["k34_mid_atr"])) < .011, (y.get("id"), w["mid"], y["k34_mid_atr"])
    o = dict(k34_mid_close_atr="" if w["val"] is None else f"{w['val']:.2f}", k34_mid_bars=str(w["bars"]))
    for col, lim in (("K34_close05", .5), ("K34_close10", 1.0)):
        o[col] = "○" if y["K34"] == "○" and w["val"] is not None and w["val"] >= lim else "×"
    return o


def part(folder, tmp, a, b):
    d = F.load(folder); Y = prev(); Y = Y[Y.K34.isin(["○", "×"])]; start = time.time(); rows = []
    for y in Y.iloc[a:b].to_dict("records"): rows.append(dict(id=y["id"], **derive(y, d)))
    Path(tmp).mkdir(parents=True, exist_ok=True); pd.DataFrame(rows).to_csv(Path(tmp) / f"p{a:05d}.csv", index=False)
    print("行", len(rows), "/", len(Y), f"{time.time() - start:.0f}秒")


def join(tmp):
    P = pd.concat([pd.read_csv(p, dtype=str, keep_default_na=False) for p in sorted(Path(tmp).glob("p*.csv"))]).set_index("id")
    Y = prev()[["id", "src", "time_utc", "side", "tf", "K34", "k34_mid_atr", "K34_mid10", "K34_mid15"]].copy()
    ap = Y.K34.isin(["○", "×"]); assert len(P) == ap.sum() and P.index.is_unique
    for c in NEW: Y[c] = [P.at[i, c] if a else ("" if c.startswith("k34") else k) for i, a, k in zip(Y.id, ap, Y.K34)]
    assert len(Y) == 9585
    buf = io.StringIO(); buf.write(HEAD); Y.to_csv(buf, index=False)
    with open(HERE / "tables/step_bf4_table.csv.gz", "wb") as f, gzip.GzipFile(fileobj=f, mode="wb", mtime=0) as z: z.write(buf.getvalue().encode())
    rows = []
    for col in ("K34_close05", "K34_close10"):
        for (a, b), n in Y.groupby(["K34", col]).size().items(): rows.append(dict(old="K34", new=col, before=a, after=b, rows=n))
        for (a, b), n in Y.groupby(["K34_mid10", col]).size().items(): rows.append(dict(old="K34_mid10", new=col, before=a, after=b, rows=n))
    for col in ("k34_mid_close_atr", "k34_mid_bars"):
        v = Y[Y[col] != ""][col].astype(float); rows.append(dict(new=col, after="数のある行", rows=len(v)))
        for nm, x in (("最小", v.min()), ("下から4分の1", v.quantile(.25)), ("真ん中", v.median()), ("上から4分の1", v.quantile(.75)), ("最大", v.max())):
            rows.append(dict(new=col, after=nm, rows=round(float(x), 2)))
    C = pd.DataFrame(rows).fillna(""); out = HERE / "tables/step_bf4_counts.csv"; out.write_text(HEAD); C.to_csv(out, mode="a", index=False)
    print(C.to_string(index=False))


def cut(folder, a, b):
    m1, _ = S.load(folder); T = pd.read_csv(HERE / "tables/step_bf4_table.csv.gz", skiprows=3, dtype=str, keep_default_na=False)
    V = T[T.K34.isin(["○", "×"])]; idx = [int((j + .5) * len(V) / 30) for j in range(30)]; bad = 0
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
