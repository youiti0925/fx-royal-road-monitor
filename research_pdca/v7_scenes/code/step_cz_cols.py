"""実験。観測専用 / READY通知不可 / 売買未使用。手順CZ の決め(比べる列と K41 の付け直し)。勝ち負けは計算しない。行は減らさない。
K36_any1atr: 1時間足の ATR 1本以内に ○ の帯が1つでもあれば ○(主の K36 は変えない)。
K06_open24: K06 の「直近24時間」を、取引のあった1時間足24本(週末をまたぐ)にした物。式は step_ck_build の K06 と同じ(主は変えない)。
K41_side: 確認の足の名前が逆向きだけなら ×(D40 の same_side。向きの無い名前だけは前の答えのまま)。まとめ step_cm_merge が主の K41 にする。
python -B step_cz_cols.py   (場面の時刻の表 tables/step_cz_cols.csv.gz を作る。約1分)"""
import importlib.util
import re
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(n, p):
    sp = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


OK, NG = "○", "×"


def side_of(names, sg, NAME_SIDE):
    """-> 同じ向き / 逆だけ / 向きなし / 名前なし"""
    n = [x for x in re.split("[/・]", re.sub(r"\(.*?\)", "", names)) if x and x not in ("どれでもない", "名前なし")]
    if not n: return "名前なし"
    s = [NAME_SIDE.get(x, sg if x == "入る向きの片側のひげ" else 0) for x in n]
    return "同じ向き" if sg in s else "逆だけ" if -sg in s else "向きなし"


def judge(old, side):
    return NG if old == OK and side == "逆だけ" else old


def entry_names(R, reasons):
    """入る時刻の表(CK)の確認の足の名前 {id: 名前}。CK の文の「K40の足の名前=」、無ければ(K40 が×の行)入る時刻の直近の5分足を読み直す。"""
    I = _load("cz_i2", HERE.parent / "v7_items/code/items.py"); C = _load("cz_c2", HERE / "code/step_cx3_pics.py"); np = C.np
    _m1, d, _ref = C.setup(); out = {}
    for i, side, t in zip(R.id, R["向き"], R["入る時刻_utc"]):
        got = reasons.get((i, "K41"))
        if got is None: continue
        name = got[1].split("K40の足の名前=", 1)[-1].strip() if "K40の足の名前=" in got[1] else ""
        if not name: name = "/".join(I._last5(dict(d=d, sg=1 if side == "買い" else -1, tf="M5", R=dict(T=t[:16] + ":00")))["names"])
        out[i] = name
    return out


def apply_k41(R, mode, reasons):
    """まとめた表 R(id, 向き, K41)の主の K41 を付け直す。-> (新しい K41, 名前)。前の答えは呼ぶ側が K41_any に残す。"""
    I = _load("cz_i3", HERE.parent / "v7_items/code/items.py"); import pandas as pd
    rd = lambda f: pd.read_csv(HERE / "tables" / f, comment="#", dtype=str, keep_default_na=False).set_index("id").K41_name.to_dict()
    names = {**rd("step_bm2_derived.csv.gz"), **rd("step_bm3_items_tri.csv.gz")}
    if mode == "entry":
        got = entry_names(R, reasons); lack = [i for i in R.id if i not in got]; assert not lack, ("CK の K41 の文が無い行", len(lack), lack[:5])
        names = got
    new = [judge(k, side_of(names.get(i, ""), 1 if s == "買い" else -1, I.NAME_SIDE)) for i, s, k in zip(R.id, R["向き"], R.K41)]
    return new, [names.get(i, "") for i in R.id]


def main():
    import time
    t0 = time.time()
    C = _load("cz_c", HERE / "code/step_cx3_pics.py"); np, pd, MG, read = C.np, C.pd, C.MG, C.read
    AT = _load("cz_at", HERE / "code/step_at_table.py"); AU = _load("cz_au", HERE / "code/step_au_table.py")
    IN3 = _load("cz_in3", HERE / "code/step_bm3_inputs.py"); I = _load("cz_i", HERE.parent / "v7_items/code/items.py")
    m1, d, ref = C.setup(); it = ref["it"]; BR = IN3.BR
    H1, H4 = BR.bars(BR.minutes(), "H1"), BR.bars(BR.minutes(), "H4"); H4["w"] = BR.wilder(H4)
    R = MG.rd("step_cm_trades.csv.gz"); Y = MG.rd("step_cy_trades.csv.gz")
    A = pd.concat([R, Y[~Y.id.isin(R.id)]], ignore_index=True).fillna("")
    names = {**MG.rd("step_bm2_derived.csv.gz").set_index("id").K41_name.to_dict(), **MG.rd("step_bm3_items_tri.csv.gz").set_index("id").K41_name.to_dict()}
    times = {**dict(zip(it.index, it.time_utc)), **MG.rd("step_bm3_items_tri.csv.gz").set_index("id").time_utc.to_dict()}      # 三角は三角の表の場面の時刻

    def k06(T, sg, open24):
        n = BR.n_at(H1, T)
        if open24: a = n - 24
        else: a = int(np.searchsorted(H1["end"], H1["end"][n - 1] - np.timedelta64(24, "h"), "right"))
        before = H1["end"][a - 1] if open24 else H1["end"][n - 1] - np.timedelta64(24, "h")
        Aw = H4["w"][BR.n_at(H4, before) - 1]; hh, ll = H1["h"][a:n], H1["l"][a:n]
        df = np.maximum.accumulate(hh) - ll; ri = hh - np.minimum.accumulate(ll)
        fall, rise = float(df.max()), float(ri.max()); jf, jr = int(df.argmax()), int(ri.argmax())
        state = "なし" if max(fall, rise) < 3 * Aw else "急落" if fall >= rise else "急騰"
        i_f, i_r = int(hh[:jf + 1].argmax()), int(ll[:jr + 1].argmin())
        if state != "なし" and jf == i_f == i_r == jr: state = "急落" if H1["c"][a + jf] < H1["o"][a + jf] else "急騰"
        no = sg > 0 and (state == "急落" or (state == "急騰" and fall >= 3 * Aw and jf > jr))
        return NG if no else OK

    out = []
    for r in A.itertuples():
        sg = 1 if r.向き == "買い" else -1; T = np.datetime64(times[r.id], "ns")
        _new, L, _rep, _single, _n6 = AT.read_all(d, T, sg)
        now = float(d.arr["M5"][3][d.n_at("M5", T) - 1])
        near = lambda S: OK if any(AU.split(s["v6"]["ans"], s, now) == OK for s in S) else NG
        nm = names.get(r.id, "")
        out.append(dict(id=r.id, 数える組=r.数える組, 形=r.形, 向き=r.向き, 時刻=str(times[r.id]),
                        K36=r.K36, K36_any1atr=near(AT.candidates(L, now, sg)), K36_any1atr_allbands=near(L),
                        K06=r.K06, K06_clock24=k06(T, sg, False), K06_open24=k06(T, sg, True),
                        K41_any=getattr(r, "K41_any", "") or r.K41, K41_name=nm, K41_side=side_of(nm, sg, I.NAME_SIDE), K41_new=judge(getattr(r, "K41_any", "") or r.K41, side_of(nm, sg, I.NAME_SIDE))))
    X = pd.DataFrame(out)
    X.to_csv(HERE / "tables/step_cz_cols.csv.gz", index=False, compression=dict(method="gzip", mtime=0))
    main_ = X[X.数える組 == "主"]
    print("行", len(X), "主", len(main_), f"{time.time() - t0:.0f}秒")
    print("K36 主:", pd.crosstab(main_.K36, main_.K36_any1atr).to_dict(), "全部の帯:", pd.crosstab(main_.K36, main_.K36_any1atr_allbands).to_dict())
    print("K06 再現の違い", int((X.K06 != X.K06_clock24).sum()), X[X.K06 != X.K06_clock24].id.tolist()[:5])
    z = X[X.K06 != X.K06_open24]
    print("K06 open24 違う行", len(z), "主", int((z.数える組 == "主").sum()), pd.crosstab(z.K06, z.K06_open24).to_dict()); print(z[z.数える組 == "主"].head(3)[["id", "時刻", "向き", "K06", "K06_open24"]].to_string(index=False))
    c = X[X.K41_any != X.K41_new]
    print("K41 変わる行", len(c), "主", int((c.数える組 == "主").sum()), c.id.tolist()[:4], "側", X.K41_side[X.K41_any == OK].value_counts().to_dict(), "名前が無いのに○", int(((X.K41_any == OK) & (X.K41_side == "名前なし")).sum()))


if __name__ == "__main__":
    main()
