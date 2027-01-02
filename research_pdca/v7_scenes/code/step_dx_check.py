"""実験。観測専用 / READY通知不可 / 売買未使用。手順DX の補足: BP の列(step_cx2_trirows の 数える組)を、step_cx2_trirows_out.py:79-85 と同じ組み方で作り直して1行ずつ照らし、
DX の表の「三角の組」を BP の列にする(三角の中だけで作った前の答えは 三角だけの組 に残す)。線の行の組が三角の差し替えで変わるかも数える。勝ち負けは書かない。 python -B step_dx_check.py"""
import gzip
import importlib.util
from pathlib import Path
import sys
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sp = importlib.util.spec_from_file_location("dxg", HERE / "code/step_dx_tri_group.py"); G = importlib.util.module_from_spec(sp); sp.loader.exec_module(G)
N, np, pd, rd, TAB = G.N, G.np, G.pd, G.rd, G.TAB


def main():
    cy = rd("step_cy_trades.csv.gz", skiprows=1); conf = rd("step_cx2_tri_confirmed.csv.gz").set_index("id"); ev = rd("step_bn_events.csv.gz").set_index("id")
    bl = rd("step_bl_tri.csv.gz").set_index("id"); BP = rd("step_cx2_trirows.csv.gz").set_index("id"); X = rd("step_dx_tri_group.csv.gz")
    if "三角だけの組" in X: X["三角の組"] = X.pop("三角だけの組")
    line = cy[(cy["形"] == "e2") & (cy.CY != "落ちた")]
    q = line.merge(ev[["brk_t", "line_tf", "line_key"]], left_on="id", right_index=True, how="left", validate="1:1")
    U = pd.DataFrame(dict(id=q.id, side=q["向き"], t=q["入る時刻_utc"], brk_t=q.brk_t, tf_rank=q.line_tf.map(N.TFRANK), line_key=q.line_key, e2_px=q["入る値段"], stop=q["損切り"], tp=q["利確"]))
    V = []
    for i in BP.index:
        b = i.replace("_cf", ""); c = conf.loc[b]; side = BP.at[i, "向き"]
        V.append(dict(id=i, side=side, t=BP.at[i, "入る時刻_utc"], brk_t=c["次の足_終わり"], tf_rank=N.TFRANK[bl.at[b, "tf"]],
                      line_key=ev.line_key[b] if b in ev.index and ev.side[b] == side else "TC" + b, e2_px=BP.at[i, "入る値段"], stop=BP.at[i, "損切り"], tp=BP.at[i, "利確"]))
    U = pd.concat([U, pd.DataFrame(V)], ignore_index=True).assign(e2_t="", src="行", e2_status="入る")
    m1 = N.A.load()[0]; assert str(m1.t.max()) < "2024-02-01"
    m = dict(t=m1.t.values.astype("datetime64[ns]"), bl=m1.BidLow.values.astype(float), bh=m1.BidHigh.values.astype(float), ah=m1.AskHigh.values.astype(float), al=m1.AskLow.values.astype(float))
    H = N.holding(m, U); held = dict(zip(U.id, H.held_same_side))
    again = pd.Series({i: "主" if held[i] == "×" else "重ね" for i in BP.index})
    print("BP の列を作り直して違う行", int((again != BP["数える組"]).sum()), again.value_counts().to_dict())
    now = line.id.map(lambda i: "主" if held[i] == "×" else "重ね"); old = line["数える組"]
    d = line[now.values != old.values]
    print("線の行: 今の表の組と、確かめ後の三角を入れた組の違い", len(d), pd.crosstab(old, now).to_dict("index"))
    X["三角だけの組"] = X.pop("三角の組"); X["三角の組"] = [BP.at[i, "数える組"] for i in X.id]
    diff = X[X["三角の組"] != X["三角だけの組"]]
    why = np.where((diff["三角の組"] == "重ね") & (diff["線の主と重なる"] == "はい"), "線の分を持っている", "同じ時刻・向きの代表の選び方")
    print("食い違い", len(diff), pd.Series(why).value_counts().to_dict())
    for w in ("線の分を持っている", "同じ時刻・向きの代表の選び方"): print(w, " ".join(i.replace("_cf", "") for i in diff.id[why == w]))
    z = X[X["三角の組"] == "主"]
    print("BP: 主", len(z), "重ね", len(X) - len(z), "主で線の主と重なる", int((z["線の主と重なる"] == "はい").sum()), "主で K38_main○", int((z.K38_main == "○").sum()))
    head = "# 実験。観測専用 / READY通知不可 / 売買未使用。手順DX。三角の組 = BP の列(step_cx2_trirows の数える組)。三角だけの組・代表は DX の確かめの記録。勝ち負けは書いていない。作り方 code/step_dx_tri_group.py → step_dx_check.py。\n"
    (TAB / "step_dx_tri_group.csv.gz").write_bytes(gzip.compress((head + X.to_csv(index=False)).encode(), mtime=0))


if __name__ == "__main__":
    main()
