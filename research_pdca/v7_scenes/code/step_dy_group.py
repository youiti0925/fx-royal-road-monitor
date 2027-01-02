"""実験。観測専用 / READY通知不可 / 売買未使用。手順DY: 最後の組の表。線の行(e2)と確かめ後の三角89を1つに並べて step_bn_events.holding で主・重ね(順は tf→抜けた時刻→id)。
前の形の三角(c)は「比べる」、落ちた行はそのまま。step_cy_trades・step_ck_* は書き換えない。勝ち負けは書かない。 python -B step_dy_group.py"""
import gzip
import importlib.util
from pathlib import Path
import sys
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sp = importlib.util.spec_from_file_location("dxg", HERE / "code/step_dx_tri_group.py"); G = importlib.util.module_from_spec(sp); sp.loader.exec_module(G)
N, np, pd, rd, TAB = G.N, G.np, G.pd, G.rd, G.TAB
DROP = "落ちた(数えない)"


def main():
    cy = rd("step_cy_trades.csv.gz", skiprows=1); conf = rd("step_cx2_tri_confirmed.csv.gz").set_index("id"); ev = rd("step_bn_events.csv.gz").set_index("id")
    bl = rd("step_bl_tri.csv.gz").set_index("id"); BP = rd("step_cx2_trirows.csv.gz").set_index("id")

    def pool(z):                                            # step_cy_build.py:124-126 と同じ形
        q = z.merge(ev[["brk_t", "line_tf", "line_key"]], left_on="id", right_index=True, how="left", validate="1:1")
        return pd.DataFrame(dict(id=q.id, side=q["向き"], t=q["入る時刻_utc"], brk_t=q.brk_t, tf_rank=q.line_tf.map(N.TFRANK), line_key=q.line_key, e2_px=q["入る値段"], stop=q["損切り"], tp=q["利確"]))
    V = []
    for i in BP.index:                                      # step_cx2_trirows_out.py:83-84 と同じ
        b = i.replace("_cf", ""); side = BP.at[i, "向き"]
        V.append(dict(id=i, side=side, t=BP.at[i, "入る時刻_utc"], brk_t=conf.at[b, "次の足_終わり"], tf_rank=N.TFRANK[bl.at[b, "tf"]],
                      line_key=ev.line_key[b] if b in ev.index and ev.side[b] == side else "TC" + b, e2_px=BP.at[i, "入る値段"], stop=BP.at[i, "損切り"], tp=BP.at[i, "利確"]))
    V = pd.DataFrame(V)
    m1 = N.A.load()[0]; assert str(m1.t.max()) < "2024-02-01"
    m = dict(t=m1.t.values.astype("datetime64[ns]"), bl=m1.BidLow.values.astype(float), bh=m1.BidHigh.values.astype(float), ah=m1.AskHigh.values.astype(float), al=m1.AskLow.values.astype(float))

    def run(U):
        U = U.reset_index(drop=True).assign(e2_t="", src="行", e2_status="入る"); H = N.holding(m, U)
        assert ((H.held_same_side == "○") | (H.opens == "○")).all()
        return {i: ("主" if h == "×" else "重ね", f) for i, h, f in zip(U.id, H.held_same_side, H.held_from_id)}
    live = cy[cy.CY != "落ちた"]; line = live[live["形"] == "e2"]
    old = run(pool(live)); assert all(old[i][0] == g for i, g in zip(live.id, live["数える組"])), "前の組を作り直せない"
    new = run(pd.concat([pool(line), V], ignore_index=True)); tri = run(V)
    rows = []
    for r in cy.to_dict("records") + [dict(id=i, 形="cf", 数える組="") for i in BP.index]:
        i, f, prev = r["id"], r["形"], r["数える組"]
        g = "比べる" if f == "c" else DROP if f == "e2" and r["CY"] == "落ちた" else new[i][0]
        why = partner = ""
        if f == "e2" and g != prev:
            if g == "重ね": partner = new[i][1]; why = "確かめ後の三角の分を持っている" if partner.endswith("_cf") else "線の分を持っている"
            else: partner = old[i][1]; why = "前は持っていた分が無くなった(相手は前の表の分)"
        elif f == "cf" and g == "重ね": partner = new[i][1]; why = "持っている分がある"
        rows.append(dict(id=i, 形=f, 組_合わせ=g, 組_三角だけ=tri[i][0] if f == "cf" else "", 三角だけの相手=tri[i][1] if f == "cf" else "", 前の組=prev, 理由=why, 相手の_id=partner))
    X = pd.DataFrame(rows); assert len(X) == 2888 and X.id.is_unique
    head = "# 実験。観測専用 / READY通知不可 / 売買未使用。手順DY。最後の組の表(1行=1 id)。勝ち負けは書いていない。作り方 code/step_dy_group.py。\n"
    (TAB / "step_dy_group.csv.gz").write_bytes(gzip.compress((head + X.to_csv(index=False)).encode(), mtime=0))
    print(X.groupby("形")["組_合わせ"].value_counts().to_dict())
    ch = X[(X["形"] == "e2") & (X["組_合わせ"] != X["前の組"])]
    print("線の行の変化", len(ch), ch.groupby(["前の組", "組_合わせ"]).size().to_dict()); print(ch[["id", "前の組", "組_合わせ", "相手の_id"]].to_string(index=False))
    c = X[X["形"] == "cf"].set_index("id"); print("BPと違う行", int((c["組_合わせ"] != BP.loc[c.index, "数える組"]).sum()), "三角だけ", c["組_三角だけ"].value_counts().to_dict())
    was = rd("step_dx_tri_group.csv.gz").set_index("id")["三角だけの組"]
    d = c.index[c["組_三角だけ"] != was.loc[c.index]]
    print("三角だけ: 前(触れで代表)と違う", len(d), [(i, was[i], c.at[i, "組_三角だけ"]) for i in d])


if __name__ == "__main__":
    main()
