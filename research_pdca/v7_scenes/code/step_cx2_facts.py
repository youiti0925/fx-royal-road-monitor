"""実験。観測専用 / READY通知不可 / 売買未使用。手順CX-2: 16 項目の○×の元になった数と点を取り出す。
式は写さない。step_ck_build.run_line(元の関数をそのまま呼ぶ)を 1 行ずつ流し、中で呼ばれる関数の戻り値を横で控える。勝ち負けは読まない。
python3 -B step_cx2_facts.py id.. -> scratchpad/cx2/facts_<時刻の版>.pkl に足す"""
import importlib.util
import os
import pickle
import re
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
OUTDIR = Path(os.environ.get("CX2_DIR", "/tmp/claude-0/s/297670254253/scratchpad/cx2"))   # 同時に使う時は CX2_DIR を分ける
# ---- 読む表はここだけ(BQ・BM の表が出たら差し替える) ----
TRADES = os.environ.get("CX2_TRADES", "step_cm_trades.csv.gz")   # 値段・時刻・○× を読む表。数える表は CX2_TRADES=step_cy_trades.csv.gz
TIME = os.environ.get("CX2_TIME", "scene")                       # "scene" = 場面の時刻 / "entry" = TRADES の入る時刻
ITEMS = os.environ.get("CX2_ITEMS", "")                          # CK の表(入る時刻の○×)が出たら CX2_ITEMS=step_ck_items.csv.gz。K の列を id で上書きする


def table():
    """TRADES に ITEMS の K 列を id で重ねた表(index=id)。"""
    import pandas as pd
    rd = lambda f: pd.read_csv(HERE / "tables" / f, comment="#", dtype=str, keep_default_na=False).set_index("id")
    X = rd(TRADES)
    if ITEMS:
        I = rd(ITEMS); assert set(X.index) <= set(I.index), f"{ITEMS} に無い行がある"
        for c in I.columns:
            if re.fullmatch(r"K\d\d", c): X[c] = I[c].reindex(X.index)
    return X


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


def cache():
    return OUTDIR / f"facts_{TIME}.pkl"


def main(ids):
    T0 = time.time(); CK = _load("cx2ck", "step_ck_build.py"); pd, np = CK.pd, CK.np
    C = CK.context(); CK.prepare(C) if "r23" not in C else None
    bp = {r["id"]: r for r in CK.rd("step_bp_main.csv").to_dict("records")}
    got = {}; X_in = table() if TIME == "entry" else None

    def spy(mod, name, tag, keep_args=False):
        f = getattr(mod, name)
        def g(*a, **k):
            r = f(*a, **k); got.setdefault(tag, []).append((a[1:], r) if keep_args else r); return r
        setattr(mod, name, g)

    spy(CK.M, "one", "one"); spy(CK.BI3, "k20", "k20"); spy(CK.BI2, "k22", "k22"); spy(CK.BI, "k25_all", "k25"); spy(CK.BI, "k27_cols", "k27")
    spy(CK.BI, "k42_since", "k42"); spy(CK.BI, "setup", "setup"); spy(CK.BF2, "derive", "bf2"); spy(CK.BB6, "columns", "bb6", True)
    spy(CK.BB3.N, "columns", "bb3n"); spy(CK.BB3, "columns", "bb3"); spy(CK.BD, "row", "bd"); spy(CK.BC5, "one", "k23"); spy(CK.BF5, "derive", "bf5")
    store = pickle.loads(cache().read_bytes()) if cache().exists() else {}
    d = C["d"]; BE = _load("cx2be", "step_be_rows.py")
    for i in ids:
        got.clear(); q = C["rows"].loc[i] if i in C["rows"].index else None; q = bp[i] if q is None else q; it = C["it"].loc[i]
        if TIME == "entry":                                   # step_ck_build.one_row(入る時刻)と同じ渡し方
            q = X_in.loc[i]; T_s = q["入る時刻_utc"][:16]; bp_row = q.to_dict() if q.get("倍率") else None
        else: T_s, bp_row = it.time_utc, bp[i]
        A, errs = CK.run_line(C, i, T_s, float(q["入る値段"]), float(q["損切り"]), float(q["利確"]), bp_row)
        src = C["src"][i]; g = CK.F.context.targets[src][(it.time_utc, it.side)]
        T = np.datetime64(T_s, "ns"); sg = 1 if it.side == "買い" else -1
        rep = CK.M.ranked(d, T, g, sg, CK.M.RANK)[0]; e, word, ltf = CK.M.row_line(d, T, rep, sg)
        stf = got["setup"][0]["tf"]
        pat = CK.read.pattern(d, T, stf); necks = CK.read.necks(d, T, stf)
        F = {k: v[0] for k, v in got.items() if k not in ("setup", "bb6")}
        if "bb6" in got: F["bb6"] = got["bb6"][0][1][1]
        # K34 の二つの山(底)の点
        w5 = None
        if A.get("K34") in ("○", "×") and "one" in got:
            o = CK.M.flat([got["one"][0]]).iloc[0].to_dict(); y = {**{k: str(v) for k, v in o.items()}, "id": i, "time_utc": T_s, "side": it.side, "tf": o["tf"]}
            try:
                w = CK.BF5.measure(d, y); w5 = dict(tf=y["tf"], ia=int(w["ia"]), ib=int(w["ib"]), top=bool(w["top"]), atr=float(w["atr"]), a_px=float(w["neck"]["a_px"]), b_px=float(w["neck"]["b_px"]),
                                                    neck_px=float(w["neck"]["neck_px"]), far=None if w["far"] is None else float(w["far"]))
            except Exception as ex: w5 = dict(err=str(ex)[:100])
        one = CK.M.flat([got["one"][0]]).iloc[0].to_dict()
        F["one"] = one
        # K20: 消えた線(所有者の引き方の一覧にあって、足した条件で落ちた線)
        lost = []
        ref = d.n_at(stf, np.datetime64(rep.time_utc, "ns") - np.timedelta64(5, "m"))
        have = {}
        for Nw in CK.I.v6h.WINDOWS:
            for k, v in CK.BI3.owner(d, stf, sg > 0, ref, Nw).items(): have.setdefault(k, v)
        for k, v in have.items():
            why = CK.BI3.why_lost(v)
            if why: lost.append(dict(key=(int(k[0]), int(k[1])), why=str(why), v={a: b for a, b in v.items() if isinstance(b, (int, float, str, bool, tuple, list))}))
        # K33・K38: 首がはっきりしているか(元の neck_cols)
        neck = {}
        for key in ("bottoms" if sg > 0 else "tops",):
            nm = necks[key]["name"]
            if nm.split("(")[0] in CK.BU.NECK:
                try: neck = dict(name=nm, **CK.BU.neck_cols(d, dict(id=i, time_utc=T_s, side=it.side, tf=stf, k38_name=nm)))
                except Exception as ex: neck = dict(name=nm, err=str(ex)[:100])
        # K39: 前のアプリの波の点と、今の読みの山谷(step_be_rows.old_new と同じ作り)
        n_ = d.n_at(stf, T); a_ = max(0, n_ - 1000); o_, h_, l_, c_ = (x[a_:n_].copy() for x in d.arr[stf])
        Hs, Ls = CK.read.pivots(d, stf); w_ = CK.read.WING[stf]
        piv = sorted([(q_ - a_, "H") for q_ in Hs if a_ <= q_ and q_ + w_ <= n_ - 1] + [(q_ - a_, "L") for q_ in Ls if a_ <= q_ and q_ + w_ <= n_ - 1])
        Q = BE.OLD.compare(dict(o=o_, h=h_, l=l_, c=c_, end=d.end[stf][a_:n_].copy(), new=piv, wing=w_, off=a_))
        k39 = dict(off=a_, new=[(a_ + int(q_), s_) for q_, s_ in piv], old=[(a_ + int(t[0]), t[1]) for t in Q["piv"]], same=len(Q["same"]), old_only=len(Q["old_only"]), new_only=len(Q["new_only"]),
                   scale=str(Q.get("scale", "")), best={k: str(v)[:60] for k, v in (Q.get("best") or {}).items() if k in ("kind", "status", "shape_score")})
        store[i] = dict(wy=dict(C.get("last", (None, {}))[1]), neckc=neck, k39=k39, T=T_s, side=it.side, A={k: str(v) for k, v in A.items()}, errs=errs, F=F, rep=rep._asdict(), ln=e["ln"] if "ln" in e else None,
                        ev={k: e[k] for k in e if k != "ln"}, ltf=ltf, stf=stf, pattern=pat, necks=necks, k34=w5, lost=lost, owner_n=len(have))
        print(i, T_s, "errs", errs, f"{time.time() - T0:.0f}秒", flush=True)
        OUTDIR.mkdir(parents=True, exist_ok=True); cache().write_bytes(pickle.dumps(store))


if __name__ == "__main__":
    main(sys.argv[1:])
