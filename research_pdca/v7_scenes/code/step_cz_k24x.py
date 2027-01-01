"""実験。観測専用 / READY通知不可 / 売買未使用。勝ち負けは計算しない。行は減らさない。
(1) cross: step_cz_k24t の表に列 sign2_cross を足す。True = ○ の根拠がピンバー 1 種類だけで、そのどのピンバーも反対側のひげ >= 線の側のひげの半分。規則は変えない。
(2) tri: 三角の K24。抜けた線の帯に届いてから、入る時刻までに閉じた 5 分足の反転の足。判定は step_cz_k24t.one をそのまま呼ぶ(線と抜けた足だけ三角用)。
    抜けた足(主の列) = 今の形は抜けた足(c_break_t)、確かめ後の形は 0.3ATR 外で閉じた「届いた足」。別の列 K24_tri_firstclose = 見つけた後、終値が初めて線の外に出た 5 分足から。
python -B step_cz_k24x.py cross / tri"""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


T = _load("czx_t", "step_cz_k24t.py"); K, np, pd, S = T.K, T.np, T.pd, T.S
GZ = dict(method="gzip", mtime=0)
rd = lambda f: pd.read_csv(TAB / f, comment="#", dtype=str, keep_default_na=False)


def main_ids():
    m = rd("step_cm_trades.csv.gz"); return set(m.id[m.形 != "c"]), set(m.id[(m.形 != "c") & (m.数える組 == "主")]), set(m.id[(m.形 == "c") & (m.数える組 == "主")])


def cross():
    J = S.Judge(); X = rd("step_cz_k24t.csv.gz"); b = J.b5; out = []
    for r in X.itertuples():
        v = False
        if r.K24_sign2 == K.OK:
            o = T.one(J, r.id, r.time_used); assert o["K24_sign2"] == K.OK
            if {k for _j, k in o["_signs"]} == {"p"}:
                sg = 1 if J.R[r.id]["ev"]["side"] == "買い" else -1; q = []
                for j, _k in o["_signs"]:
                    lo = min(b["o"][j], b["c"][j]) - b["l"][j]; up = b["h"][j] - max(b["o"][j], b["c"][j]); w, other = (lo, up) if sg > 0 else (up, lo)
                    q.append(other >= 0.5 * w - 1e-9)
                v = all(q)
        out.append(v)
    X["sign2_cross"] = out; X.to_csv(TAB / "step_cz_k24t.csv.gz", index=False, compression=GZ)
    line, main, _ = main_ids()
    for nm, ids in (("線の行", line), ("主", main)):
        z = X[X.id.isin(ids)]; print(nm, len(z), "○", int((z.K24_sign2 == K.OK).sum()), "cross", int(z.sign2_cross.sum()))
    print("R1104", X.set_index("id").sign2_cross["R1104"], "X4767", X.set_index("id").sign2_cross["X4767"])


def tri():
    D = _load("czx_db", "step_db_tri.py"); m1, c, d = D.A.load(); assert str(m1.t.max()) < "2024-02-01"
    B = rd("step_bl_tri.csv.gz").set_index("id", drop=False); J = S.Judge(); b5 = J.b5; e5 = d.end["M5"]; C5 = d.arr["M5"][3]
    ix = lambda t: int(np.searchsorted(b5["end"], np.datetime64(t, "ns"), "left"))
    cm = rd("step_cm_trades.csv.gz"); cm = cm[cm.形 == "c"].set_index("id")
    cf = rd("step_cx2_tri_confirmed.csv.gz"); cf = cf[cf.確かめ_2倍以上 == K.OK].set_index("id")
    rows = []
    for grp, ids in (("今の形", list(cm.index)), ("確かめ後", list(cf.index))):
        for i in ids:
            y = B.loc[i]
            if grp == "今の形":
                side, Ts, bt = y.c_side, cm.at[i, "入る時刻_utc"][:16], y.c_break_t
            else:
                side, Ts, bt = cf.at[i, "確かめ_向き"], cf.at[i, "確かめ_入る時刻"][:16], cf.at[i, "届いた足_終わり"]
            sg = 1 if side == "上" else -1; ln = D.line(d, y, "upper" if sg > 0 else "lower")
            tn = lambda j, ln=ln, tf=y.tf: float(D.at(ln, d.n_at(tf, D.CY.read.prev5(d, int(np.searchsorted(e5, b5["end"][j], "left"))))))
            Tn = np.datetime64(Ts, "ns"); n = K.V.n_at(b5, Tn)
            w = max(0.25 * float(J.B[y.tf]["w"][K.V.n_at(J.B[y.tf], Tn) - 1]), 0.01)
            found = int(np.searchsorted(b5["end"], np.datetime64(y.found_t, "ns"), "right"))
            first = next((j for j in range(found, n) if sg * (b5["c"][j] - tn(j)) > 1e-9), None)
            res = {}
            for col, brk in (("K24_tri", ix(bt)), ("K24_tri_firstclose", first)):
                brk = n if brk is None else brk
                J.R[i] = dict(ev=dict(side="買い" if sg > 0 else "売り"))
                J.one = lambda _i, _T, brk=brk: dict(_brk=brk, _n=n, _w=w, _line=tn, _o=dict(K24="まだ"))
                res[col] = T.one(J, i, Ts)
            o = res["K24_tri"]; stamp = lambda j: str(b5["end"][j])[:16]
            rows.append(dict(id=i, 組=grp, tf=y.tf, 向き="買い" if sg > 0 else "売り", 入る時刻_utc=Ts, 抜けた足_終わり=stamp(ix(bt)) if ix(bt) < len(b5["end"]) else "",
                             bars_after_break=max(0, n - ix(bt) - 1), K24_tri=o["K24_sign2"], sign_t=o["sign2_t"], sign_kind=o["sign2_kind"], band_pips=round(100 * w, 2),
                             K24_tri_firstclose=res["K24_tri_firstclose"]["K24_sign2"], firstclose_t=stamp(first) if first is not None else "",
                             数える表の106="○" if i in cm.index else "×", 今の数える組=cm["数える組"].get(i, "")))
    X = pd.DataFrame(rows); X.to_csv(TAB / "step_cz_k24_tri.csv.gz", index=False, compression=GZ)
    for grp, z in X.groupby("組", sort=False):
        print(grp, len(z), z.K24_tri.value_counts().to_dict(), "| 別の抜け足", z.K24_tri_firstclose.value_counts().to_dict(), "| 抜けの後の足の本数", z.bars_after_break.value_counts().sort_index().to_dict(), "| 主", z[z.今の数える組 == "主"].K24_tri.value_counts().to_dict())


if __name__ == "__main__":
    dict(cross=cross, tri=tri)[sys.argv[1]]()
