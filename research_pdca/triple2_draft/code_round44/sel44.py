"""選ぶ所(表と打ち切り試験が同じ物を使う)。"""
import sys
sys.dont_write_bytecode = True
import lib44 as M
from lib44 import np, pd
import tab41 as T


def load(cur, name, walk, folder=None):
    d = pd.read_pickle((folder or M.BASE / cur) / "out" / f"{name}_{walk}.pkl")
    if len(d):
        if cur != "USDJPY":
            d["k05"] = False                      # K05(158〜162円)はドル円の介入の水準。ほかの通貨には掛けない
        sg = np.where(d.side == "long", 1, -1)
        d["rr_w"] = (d.wave_end - d.entry) * sg / ((d.entry - d.stop) * sg)
        d["target_pips"] = np.round((d.wave_end - d.entry) * sg * 100, 1)
    return d


def version(d, hs=True, wd=False):
    """hs=True: 三尊の直し(首は2点の線。三尊の形の時は1点の線で入らない。C3 は手前の高い谷だけでは根拠にしない)。"""
    if not len(d):
        return d
    d = d.copy()
    if hs:
        d = d[~d.hs_shaped.astype(bool)]
        d["axes_all"] = d.axes_all - d.axis_b.astype(int) + d.axis_b_new.astype(int)
        d["axis_b"] = d.axis_b_new
    else:
        d = d[d.form != "HS"]
    if wd:
        d["wk"], d["dy"] = d.wk_push, d.dy_push
    return d


def select(d):
    """39回目の選び方(tab41.select の写しに三尊を足した物)+ 首の線1本につき抜け1回・戻り1回まで。"""
    if not len(d):
        return d
    out = []
    for e in ("抜け", "戻り"):
        x = d[d.etype == e]
        parts = [x[x.form == f].sort_values(["i", "side"], kind="stable").drop_duplicates(["side", "start_p", "end_i"]).drop_duplicates(["i", "side"])
                 for f in ("C3", "C2", "SH", "HS") if (x.form == f).any()]
        if not parts:
            continue
        y = pd.concat(parts)
        y = y.assign(_t=pd.to_datetime(y.time)).sort_values(["_t", "side", "form", "ladder"], kind="stable")
        last, k = {}, []
        for t, s in zip(y._t, y.side):
            ok = s not in last or t - last[s] > pd.Timedelta(hours=1)
            k.append(ok)
            if ok:
                last[s] = t
        out.append(y[k])
    if not out:
        return d.iloc[:0]
    y = pd.concat(out)
    y = y.sort_values(["_t", "side", "etype"], key=lambda c: c.map({"抜け": 0, "戻り": 1}) if c.name == "etype" else c, kind="stable")
    y = y.drop_duplicates(["_t", "side"]).sort_values("_t", kind="stable")
    neck = [(s, e, a[0], b[0] if f in ("SH", "HS") else "") for s, e, f, a, b in zip(y.side, y.etype, y.form, y.neck1, y.neck2)]
    y = y[~pd.Series(neck, index=range(len(y))).duplicated().values]
    return y.drop(columns="_t").reset_index(drop=True)


def run(d, h4="dir_h4_push", hs=True, wd=False, off=(), leg=False):
    d = version(d, hs, wd)
    if not len(d):
        return d
    return select(T.passed(d, off, h4, leg))
