"""実験。観測専用 / READY通知不可 / 売買未使用。手順DX(2): 確かめた後に入る三角89に 主・重ね を付ける。持っている決まりは step_bn_events.holding をそのまま使う
(前の分が損切りか利確に届いた時刻だけを見る。勝ち負けは書かない・出さない)。同じ時刻・向きの代表は、2本がそろった後の触れ(±0.5ATR)の合計が多い物、同じなら id の小さい物。
`線の主と重なる` = 線の行(形 e2)の主の分を、入る時刻に同じ向きで持っているか。組は変えない。 python -B step_dx_tri_group.py"""
import gzip
import importlib.util
from pathlib import Path
import sys
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"
sp = importlib.util.spec_from_file_location("dxbn", HERE / "code/step_bn_events.py"); N = importlib.util.module_from_spec(sp); sp.loader.exec_module(N)
np, pd = N.np, N.pd


def rd(f, **k):
    return pd.read_csv(TAB / f, dtype=str, keep_default_na=False, **(k or dict(comment="#")))


def units(q):
    """holding が読む形。順は (時刻, tf_rank, brk_t, id) なので、tf_rank に触れの合計(多い順)を入れて代表が先に入るようにする。"""
    return pd.DataFrame(dict(id=q.id, side=q.side, t=q.t, e2_t="", tf_rank=q["rank"], brk_t="", line_key=q.id, src="行", e2_status="入る", e2_px=q.px, stop=q.stop, tp=q.tp)).reset_index(drop=True)


def main():
    c = rd("step_cx2_tri_confirmed.csv.gz").set_index("id"); ds = rd("step_ds_cols.csv.gz").set_index("id")
    F = ds[ds["形"] == "cf"]; assert len(F) == 89
    x = c.loc[[i.replace("_cf", "") for i in F.index]]
    q = pd.DataFrame(dict(id=list(F.index), side=list(F["向き"]), t=list(x["確かめ_入る時刻"]), px=list(x["確かめ_入る値段"]), stop=list(x["確かめ_損切り"]), tp=list(x["確かめ_利確"]),
                          n=list(F.K38_loose_up_n.astype(int) + F.K38_loose_dn_n.astype(int)), K38_main=list(F.K38_main)))
    q["rank"] = -q.n
    m1 = N.A.load()[0]; assert str(m1.t.max()) < "2024-02-01"
    m = dict(t=m1.t.values.astype("datetime64[ns]"), bl=m1.BidLow.values.astype(float), bh=m1.BidHigh.values.astype(float), ah=m1.AskHigh.values.astype(float), al=m1.AskLow.values.astype(float))
    U = units(q); H = N.holding(m, U)
    assert ((H.held_same_side == "○") | (H.opens == "○")).all()
    rep = set(q.sort_values(["rank", "id"], kind="stable").drop_duplicates(["t", "side"]).id)
    # 線の主の分
    T = rd("step_cy_trades.csv.gz", skiprows=1); L = T[(T["形"] == "e2") & (T["数える組"] == "主")]
    ends = []
    for r in L.to_dict("records"):
        t = np.datetime64(r["入る時刻_utc"][:16], "ns"); sg = 1 if r["向き"] == "買い" else -1
        ends.append((r["id"], r["向き"], t, N.exit_time(m, sg, int(np.searchsorted(m["t"], t, "left")), float(r["損切り"]), float(r["利確"]))))
    held_line = []
    for r in q.itertuples():
        t = np.datetime64(r.t, "ns")
        held_line.append("はい" if any(s == r.side and a <= t and (b is None or b > t) for _i, s, a, b in ends) else "いいえ")
    X = pd.DataFrame(dict(id=q.id, 向き=q.side, 入る時刻_utc=q.t, 触れの合計=q.n, K38_main=q.K38_main, 三角の組=np.where(H.held_same_side == "×", "主", "重ね"),
                          代表=["はい" if i in rep else "いいえ" for i in q.id], **{"重なる相手の id": H.held_from_id, "線の主と重なる": held_line}))
    # 入る時刻より後の足を消して作り直す(30 行。持っているか・線の主との重なりの両方)
    bad = 0; PX = {i: (float(a), float(b)) for i, a, b in zip(L.id, L["損切り"], L["利確"])}
    for j in np.random.RandomState(20270109).permutation(len(q))[:30]:
        t = np.datetime64(q.t[j], "ns"); ke = int(np.searchsorted(m["t"], t, "left")); m2 = {k: v[:ke] for k, v in m.items()}
        W = q[q.t <= q.t[j]].reset_index(drop=True); h = N.holding(m2, units(W)); k = list(W.id).index(q.id[j])
        hl = "はい" if any(s == q.side[j] and a <= t and (N.exit_time(m2, 1 if s == "買い" else -1, int(np.searchsorted(m2["t"], a, "left")), *PX[i]) or t + np.timedelta64(1, "m")) > t for i, s, a, _b in ends if s == q.side[j] and a <= t) else "いいえ"
        bad += h.held_same_side.iat[k] != H.held_same_side.iat[j] or h.held_from_id.iat[k] != H.held_from_id.iat[j] or hl != held_line[j]
    head = "# 実験。観測専用 / READY通知不可 / 売買未使用。手順DX。三角の確かめ89の 主・重ね(step_bn_events.holding)。勝ち負けは書いていない。作り方 code/step_dx_tri_group.py。\n"
    (TAB / "step_dx_tri_group.csv.gz").write_bytes(gzip.compress((head + X.to_csv(index=False)).encode(), mtime=0))
    main_ = X[X["三角の組"] == "主"]
    print("行", len(X), X["三角の組"].value_counts().to_dict(), "同じ時刻・向きの組", len(rep), "線の主と重なる", X["線の主と重なる"].value_counts().to_dict(), pd.crosstab(X["三角の組"], X["線の主と重なる"]).to_dict("index"))
    print("主でK38_main○", int((main_.K38_main == "○").sum()), "主で線の主と重ならないK38_main○", int(((main_.K38_main == "○") & (main_["線の主と重なる"] == "いいえ")).sum()), "代表でない主", int((main_["代表"] == "いいえ").sum()))
    print("後の足を消して作り直し 30 違う", bad)


if __name__ == "__main__":
    main()
