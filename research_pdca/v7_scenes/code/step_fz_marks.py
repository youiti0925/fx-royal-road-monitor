"""実験。観測専用。手順FZ4: 入り方の弱い所を、止めずに分けて見るための印の列(step_dw7_main の全行、id で 1 行)。勝ち負けは読まない。入った後の足は読まない(入る足は始値と時刻だけ)。
e2 の合図と山は code/step_fz_base2.py の e2(step_bj_e2.py の決まりの写し。入る時刻は土台の表と照らして合うことを確かめる)。
使い方: python -B code/step_fz_marks.py test(手で作った小さい例 3 つ) / build"""
import gzip, importlib.util, io, sys
from pathlib import Path
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, H / "code" / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


V = _load("fzm_v2", "step_fz_base2.py")
np, pd, rd, ns, iso, MIN = V.np, V.pd, V.rd, V.ns, V.iso, V.MIN
NA = "対象外"


def e2_marks(m, b, s, side):
    """-> (入る足の時刻 ns, 列の dict)"""
    sg = 1 if side == "買い" else -1; k, info = V.e2(m, b, s, side)
    if k is None:
        return None, None
    t = m["t"]; T = int(s["T"].astype("int64")); bk = info["break_k"]; sig = int(t[bk]); mount = info["mount"]      # 山は買いの向きに返した値
    waited = sig + MIN < T                                                  # 合図の足が場面の時刻より前に閉じた
    gap = int((t[k] - max(sig + MIN, T)) // MIN); late = int((t[k] - sig) // MIN)
    back = not sg * float(m["BidClose"][k - 1]) > mount + V.EPS
    diff = round(100 * (sg * float(m["AskOpen" if sg > 0 else "BidOpen"][k]) - mount), 1) + 0.0
    n = int(sum(not sg * float(m["BidClose"][j]) > mount + V.EPS for j in range(bk + 1, k)))
    word = "高値以下" if sg > 0 else "安値以上"
    return int(t[k]), dict(
        足が無くて遅れた分=gap, 理由_足欠け="次の分の足がある" if gap == 0 else f"次の分の足が無く{gap}分後の足で入る",
        合図の足から入るまでの分=late, 理由_分="場面の時刻を待った" if waited else ("合図のすぐ次の足" if gap == 0 else "足が無い分だけ遅い"),
        山の内側へ戻っている="○" if back else "×", 理由_戻り=f"直前の終値が山の{word}" if back else "直前の終値は山の外",
        入る値段と山の差pips=diff, 理由_値段差="山より先の値段で入る" if diff > 0 else ("山と同じ値段で入る" if diff == 0 else "山より手前の値段で入る"),
        戻った1分足の数=n, 理由_戻り足数="合図の後に戻った足は無い" if n == 0 else f"合図の後{n}本が山の内側で閉じた")


def tri_marks(gap):
    return dict(足が無くて遅れた分=gap, 理由_足欠け="次の分の足がある" if gap == 0 else f"次の分の足が無く{gap}分後の足で入る",
                合図の足から入るまでの分=NA, 理由_分="待つ形でない", 山の内側へ戻っている=NA, 理由_戻り="待つ形でない",
                入る値段と山の差pips=NA, 理由_値段差="待つ形でない", 戻った1分足の数=NA, 理由_戻り足数="待つ形でない")


def test():
    """手で作った買いの例。線 99.90。触れた足 00:00〜00:05。底 99.95(0 分)、山 100.10(3 分)、押し 100.00(6 分)、9 分の終値 100.12 が合図。場面の時刻は 00:15。"""
    base = ns("2023-01-02T00:00")
    def case(after, drop=()):
        bars = [(100.00, 99.95), (100.02, 99.98), (100.05, 100.00), (100.10, 100.03), (100.06, 100.02), (100.05, 100.01), (100.04, 100.00), (100.06, 100.02), (100.07, 100.03)]
        cl = [99.97, 100.00, 100.04, 100.08, 100.04, 100.03, 100.02, 100.04, 100.05]
        bars += [(100.13, 100.04)] + [(max(c, 100.09) + .01, min(c, 100.09) - .01) for c in after]; cl += [100.12] + list(after)
        bars += [(100.15, 100.11)] * 3; cl += [100.13] * 3
        t = [base + i * MIN for i in range(len(cl)) if i not in drop]; ii = [i for i in range(len(cl)) if i not in drop]
        op = [cl[i - 1] if i else 99.98 for i in ii]
        m = dict(t=np.array(t), BidHigh=np.array([bars[i][0] for i in ii]), BidLow=np.array([bars[i][1] for i in ii]), BidClose=np.array([cl[i] for i in ii]),
                 BidOpen=np.array(op), AskOpen=np.array([p + .002 for p in op]))
        e5 = np.array([base + j * 5 * MIN for j in range(1, 9)])
        b = dict(end=dict(M5=e5), arr=dict(M5=(None, None, None, np.full(8, 100.00))))
        s = dict(T=np.datetime64(base + 15 * MIN, "ns"), touch=np.datetime64(base + 5 * MIN, "ns"), a=0, line=np.full(8, 99.90))
        te, o = e2_marks(m, b, s, "買い")
        return iso(te)[11:], o["足が無くて遅れた分"], o["合図の足から入るまでの分"], o["山の内側へ戻っている"], o["入る値段と山の差pips"], o["戻った1分足の数"]
    # 10〜14 分の終値。答えは手で: 00:15 に入る。合図(9 分の足)から 6 分
    A = case([100.08, 100.07, 100.09, 100.11, 100.08]); B = case([100.08, 100.11, 100.12, 100.11, 100.12]); C = case([100.11, 100.11, 100.12, 100.11, 100.12], drop=(15,))
    want = dict(戻っている=("00:15", 0, 6, "○", -1.8, 4), 戻っていない=("00:15", 0, 6, "×", 2.2, 1), 足が無い=("00:16", 1, 7, "×", 3.2, 0))
    for (name, w), got in zip(want.items(), (A, B, C)):
        print(name, "手の答え", w, "計算", got, "合う" if got == w else "違う")
    assert (A, B, C) == tuple(want.values())


def build():
    M = rd("step_dw7_main"); C = _load("fzm_d65", "step_d65_cols.py"); c = C.Ctx(); d = c.d; S = c.S
    m1 = C.A.load()[0]; assert str(m1.t.max()) < "2024-02-01"
    m = {k: m1[k].values for k in m1.columns}; m["t"] = np.asarray(m["t"], "datetime64[ns]").astype("int64")
    b = dict(end={tf: np.asarray(d.end[tf], "datetime64[ns]").astype("int64") for tf in ("M5",)}, arr=dict(M5=d.arr["M5"])); e5 = d.end["M5"]
    conf = rd("step_cx2_tri_confirmed").set_index("id"); bl = rd("step_bl_tri").set_index("id"); rows = []; bad = []
    for r in M.to_dict("records"):
        i = r["id"]; te = ns(r["入る時刻_utc"])
        if r["形"] == "e2":
            x, G, B3 = S[i]; s0 = C.J.scene(d, x, G, B3[i]); T = np.datetime64(x.time_utc, "ns"); tc = np.datetime64(s0["r"].after_touch_t, "ns")
            a = int(np.searchsorted(e5, tc, "left")) - 60; z = min(int(np.searchsorted(e5, T, "left")) + 100, len(e5))
            s = dict(T=T, touch=tc, a=a, line=np.array([float(s0["fn"](j)) for j in range(a, z)]))
            got, o = e2_marks(m, b, s, r["向き"])
            if got != te:
                bad.append((i, r["入る時刻_utc"], "" if got is None else iso(got)))
                o = {k: "" for k in tri_marks(0)}; o.update({k: "時刻が合わず付けない" for k in o if k.startswith("理由")})
        else:
            want = ns(conf.at[i[:-3], "次の足_終わり"] if r["形"] == "c_cf" else bl.at[i, "c_break_t"])
            o = tri_marks(int((te - want) // MIN))
        rows.append(dict(id=i, 形=r["形"], **o))
    X = pd.DataFrame(rows); assert len(X) == 2892 and X.id.is_unique
    assert all(len(str(v)) <= 30 for c_ in X.columns if c_.startswith("理由") for v in X[c_])
    buf = io.BytesIO()
    with gzip.GzipFile(fileobj=buf, mode="wb", mtime=0) as g:
        g.write(("# 実験・観測専用。勝ち負けは読んでいない。手順FZ4: 入り方を分けて見る印(止める条件ではない)。山の内側=買いは山の高値(Bid)以下・売りは谷の安値以上。差pips は入る値段(買い Ask)と山の差、入る向きが+。作り方 code/step_fz_marks.py。\n" + X.to_csv(index=False)).encode())
    (H / "tables/step_fz_marks.csv.gz").write_bytes(buf.getvalue())
    e = X[(X.形 == "e2") & (X.足が無くて遅れた分 != "")].copy(); main = set(M[M["組_合わせ"].isin(["主", "重ね"])].id)
    print("全行", len(X), "e2 で時刻が合わない", len(bad), bad[:5])
    gap = X[pd.to_numeric(X.足が無くて遅れた分, errors="coerce") > 0]; print("足が無くて遅れ", len(gap), "うち主・重ね", sum(gap.id.isin(main)), gap.groupby("形").size().to_dict())
    q = e[e.山の内側へ戻っている == "○"]; print("戻り○", len(q), "主・重ね", sum(q.id.isin(main)), "それ以外", sum(~q.id.isin(main)))
    print("差がマイナスの行", int((pd.to_numeric(e.入る値段と山の差pips) < 0).sum()), "戻った足が1本以上", int((pd.to_numeric(e.戻った1分足の数) > 0).sum()))
    late = dict(zip(e.id, e.合図の足から入るまでの分.astype(int)))
    P = pd.read_csv(H / "tables/step_bp_main_flags.csv", comment="#", dtype=str, keep_default_na=False)
    j = P[P.id.isin(late) & (P.late != "")]; df = [(r.id, r.late, late[r.id]) for r in j.itertuples() if abs(float(r.late) - late[r.id]) > 1e-9]
    print("late と照らした行", len(j), "違い", len(df), df[:5], "late の表に無い e2 行", len(set(late) - set(P.id)))
    E = rd("step_ee_marks"); k = "越えた足から5分より長い"; j = E[E.id.isin(late) & E[k].isin(["○", "×"])]
    df = [(r.id, getattr(r, k), late[r.id]) for r in j.itertuples() if (getattr(r, k) == "○") != (late[r.id] > 5)]
    print("ee と照らした行", len(j), "違い", len(df), df[:5], "ee の表で答えが無い e2 行", len(set(late) - set(j.id)))


if __name__ == "__main__":
    test() if sys.argv[1] == "test" else build()
