"""実験。観測専用 / READY通知不可 / 売買未使用。手順Z の列の絵(手順Y の絵と同じ形。題に Y の名前 → Z の名前、下に手順Z の列)。場面の記録で、入る所ではない。
python -B step_z_pics.py DIR key / draw Z01 ..."""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


YP = _load("v7stepzyp", HERE / "code/step_y_pics.py")
ZT = _load("v7stepzzt", HERE / "code/step_z_table.py")
SP, L, S, read, pd, np, END, COL = YP.SP, YP.L, YP.S, YP.read, YP.pd, YP.np, YP.END, YP.COL
SP.OUT = HERE.parents[1] / "docs/research/v7_scenes/step_z"
KEY = HERE / "tables/step_z_key.csv"
ZC = ZT.NEW


def table(suf):
    A = YP.table(suf); R = pd.read_csv(HERE / f"tables/step_z_{suf}.csv.gz", comment="#", dtype=str, keep_default_na=False)
    return A.merge(R[["id"] + ZC], on="id")


def make_key():
    A = pd.concat([table("halfyear").assign(source="halfyear"), table("2y_extra").assign(source="2y_extra")]).sort_values(["time_utc", "side"], kind="stable").reset_index(drop=True)
    st = lambda c: A[c].str.replace(ZT.WILD, "", regex=False)

    def row(group, r):
        return dict(group=group, source=r.source, id=r.id, time_utc=r.time_utc, side=r.side, p_tf=r.p_tf, p_px=r.p_px, k36_y=r.k36_y, **{c: getattr(r, c) for c in ZC})
    Y = pd.read_csv(HERE / "tables/step_y_key.csv", dtype=str).set_index("name")
    out = [row("手順Y の " + n, next(A[A.id == Y.id[n]].itertuples())) for n in ("Y15", "Y17", "Y19", "Y24", "Y01")]
    used = {o["id"] for o in out}
    pool = A[((st("k36_z") != st("k36_y")) | (st("k36_z_counted") != st("k36_y"))) & ~A.id.isin(used)]
    n = min(19, len(pool)); print("名前が変わった行(同じ場面5枚を除く)", len(pool))
    for k in range(n): out.append(row("名前が変わった", next(pool.iloc[[int((k + .5) * len(pool) / n)]].itertuples())))
    if n < 19:
        rest = A[(st("k36_y") == "○") & (st("k36_z") == "○") & (st("k36_z_counted") == "○") & ~A.id.isin(used)]
        for k in range(19 - n): out.append(row("変わらず ○", next(rest.iloc[[int((k + .5) * len(rest) / (19 - n))]].itertuples())))
    assert len(out) == 24 and len({o["id"] for o in out}) == 24
    out = [dict(name=f"Z{i:02d}", **x) for i, x in enumerate(out, 1)]
    pd.DataFrame(out).to_csv(KEY, index=False); print(pd.DataFrame(out)[["name", "id", "k36_y", "k36_z", "k36_z_counted"]].to_string(index=False))


def draw(d, c, r, suf, work, name):
    banner = L.banner

    def with_z(lines, w):
        c2 = f"   (数えた守りだけの列 k36_z_counted={r.k36_z_counted})" if r.k36_z_counted != r.k36_z else ""
        a = (f"{name}  手順Z: {r.k36_y} → {r.k36_z}{c2}   holds_n={r.holds_n}   cross_after={r.cross_after}", SP.RED, 17)
        z = (f"Z の列: shallow_z={r.shallow_z}(ATR2倍未満)   push_z={r.push_z}(抜けた側に居た {r.beyond_run_bars or '—'}本 → 戻り {r.dip_bars or '—'}本)   またぎ {r.cross_n_z}回・深さの中央値 {r.cross_depth_med_pips}pips({r.cross_depth_med_atr}ATR)   "
             f"range24_net_ratio={r.range24_net_ratio} wild_day_z={r.wild_day_z}   big_but_held all={r.big_but_held_all}/counted={r.big_but_held_counted}", "#2e7d32", 13)
        return banner([a] + lines[1:3] + [z] + lines[3:], w)
    L.banner = with_z
    try: YP.draw(d, c, r, suf, work, name)
    finally: L.banner = banner


if __name__ == "__main__":
    folder, cmd = Path(sys.argv[1]), sys.argv[2]
    if cmd == "key": make_key()
    else:
        m1, c = S.load(ZT.CACHE); assert str(m1.t.max()) < END; d = read.prep(c)
        K = pd.read_csv(KEY, dtype=str); work = folder / "work"; work.mkdir(parents=True, exist_ok=True); SP.OUT.mkdir(parents=True, exist_ok=True); T = {}
        for name, suf, i in zip(K["name"], K.source, K.id):
            if name not in sys.argv[3:]: continue
            if suf not in T: T[suf] = table(suf)
            draw(d, c, next(T[suf][T[suf].id == i].itertuples()), suf, work, name)
