"""実験。観測専用 / READY通知不可 / 売買未使用。手順CZ の K24_fix。勝ち負けは計算しない。行は減らさない。前の答えは K24_old。
直し: K24 の帯 = 0.25ATR と 1pip の広い方(戻りの数え方は線±1pip なのに帯が 1pip より狭いと、戻って返した足があっても「まだ」になっていた)。
帯を使う2か所(返した足の「帯の外」と、戻り・ひげの足の「帯に届く」)の両方に当てる。時刻は入る時刻
(まとめの表の入る時刻、無ければ step_bj_e2 の e2_t、どちらも無い=入っていない行は場面の時刻)。式の本体は step_cc_k24.py(書き換えず読み込んで帯だけ差し替える)。
python -B step_cz_k24.py   -> tables/step_cz_k24.csv.gz"""
import importlib.util
import inspect
from pathlib import Path
import sys
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(n, p):
    sp = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


K = _load("czk24", HERE / "code/step_cc_k24.py"); np, pd = K.np, K.pd
NARROW = "帯が1pipより狭い"


def patched(wide_touch, wide_back):
    """step_cc_k24.one の帯を差し替えた物。+ 原因を調べるための控え(_brk・_dec・_tr)を返す。"""
    src = inspect.getsource(K.one)
    a, b, c = "0.25 * atr(end[j]) + EPS", "w = 0.25 * (atr(T) if band is None else float(B[band][\"w\"][V.n_at(B[band], T) - 1])); out", "    if back is None: return out\n"
    assert a in src and b in src and c in src
    if wide_back: src = src.replace(a, "max(0.25 * atr(end[j]), 0.01) + EPS")
    if wide_touch: src = src.replace(b, "w = max(0.25 * atr(T), 0.01); out")
    src = src.replace(c, c + "    out.update(_brk=st['brk'], _dec=st['dec'], _tr=st['touch_r'])\n")
    ns = dict(K.__dict__); exec(src, ns); return ns["one"]


def cause(B, r, o, T_s):
    """帯を広げても「まだ」の理由。"""
    if o["back_t"] == "": return "入る時刻までに返した足が無い(" + o["state"] + ")"
    y = r["ev"]; b5 = B["M5"]; sg = 1 if y["side"] == "買い" else -1; w = float(o["band_pips"]) / 100
    if y["type"] == "4": line = lambda j: float(y["line_px"])
    else:
        bb = B[y["tf"]]; flat = y["type"] in ("2", "3")
        ln = K.V.Line(bb, y["a_t"], y["line_px"] if flat else y["a_px"], y["b_t"], y["line_px"] if flat else y["b_px"])
        line = lambda j: float(ln.at(K.V.n_at(bb, b5["end"][j - 1])))
    n = K.V.n_at(b5, np.datetime64(T_s, "ns"))
    left = next((j for j in range(o["_brk"], n) if sg * (b5["c"][j] - line(j)) > w + 1e-9), None)
    if left is None: return "終値が帯の外へ一度も出ていない"
    if o["_tr"] <= max(left, o["_dec"] + 1): return "線へ戻った足が、確かめの足より前か帯の外へ出る前だけ"
    return "その他"


def main():
    rd = lambda f: pd.read_csv(HERE / "tables" / f, comment="#", dtype=str, keep_default_na=False)
    old = rd("step_cc_k24_rebuild.csv.gz").set_index("id")
    m = rd("step_cm_trades.csv.gz").set_index("id"); e = rd("step_bj_e2.csv.gz").set_index("id")
    B = K.bars(K.V.minutes()); R = K.inputs(); assert {r["id"] for r in R} == set(old.index)
    fix, touch_only, same = patched(True, True), patched(True, False), patched(False, False)
    out = []
    for r in R:
        i = r["id"]
        T_s, src = (m.at[i, "入る時刻_utc"][:16], "まとめの入る時刻") if i in m.index else (e.at[i, "e2_t"][:16], "e2の入る時刻") if i in e.index and e.at[i, "e2_t"] else (r["time"][:16], "場面の時刻(入っていない)")
        q = dict(r, time=T_s); o = fix(B, q)
        why = "" if o["K24"] != K.WAIT else cause(B, r, o, T_s)
        out.append(dict(id=i, K24_old=old.K24[i], K24=o["K24"], K24_fix=o["K24"], K24_old_band_at_entry=same(B, q)["K24"], K24_touch_band_only=touch_only(B, q)["K24"],
                        state=o["state"], band_pips=o["band_pips"], time_used=T_s, time_kind=src, scene_time=r["time"][:16],
                        old_wait_with_back=int(old.K24[i] == K.WAIT and old.back_t[i] != ""), wait_cause=why, back_t=o["back_t"], touch_t=o["touch_t"], first_t=o["first_t"], last_t=o["last_t"]))
    X = pd.DataFrame(out).drop(columns="K24")
    X.to_csv(HERE / "tables/step_cz_k24.csv.gz", index=False, compression=dict(method="gzip", mtime=0))
    main_ids = set(m.index[m["数える組"] == "主"]); tab = set(m.index)
    tr = lambda z: (z.K24_old + "→" + z.K24_fix).value_counts().to_dict()
    for nm, z in (("全部", X), ("表にある", X[X.id.isin(tab)]), ("主", X[X.id.isin(main_ids)])):
        a = z[z.old_wait_with_back == 1]; b = z[(z.old_wait_with_back == 0) & (z.K24_old != z.K24_fix)]
        print(nm, len(z), "| 143の中", len(a), a.K24_fix.value_counts().to_dict(), "| 143の外で変わる", len(b), tr(b))
        print("   時刻だけで変わる", int((z.K24_old != z.K24_old_band_at_entry).sum()), "帯で変わる(同じ時刻)", int((z.K24_old_band_at_entry != z.K24_fix).sum()), "返しの帯を変えない場合との違い", int((z.K24_touch_band_only != z.K24_fix).sum()))
        print("   まだ(返した足あり)の理由", z[(z.K24_fix == K.WAIT) & (z.back_t != "")].wait_cause.value_counts().to_dict())
    c = X[X.id.isin(main_ids) & (X.K24_old != X.K24_fix)]
    print("X3056", X.set_index("id").loc["X3056", ["K24_old", "K24_fix"]].to_dict())
    print("主の変わった例", c.groupby(c.K24_old + "→" + c.K24_fix).id.apply(lambda s: list(s[:6])).to_dict())
    w = X[X.id.isin(main_ids) & (X.K24_fix == K.WAIT) & (X.back_t != "")]; print("主でまだが残る例", w[["id", "wait_cause"]].head(5).values.tolist())


if __name__ == "__main__":
    main()
