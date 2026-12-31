"""実験。観測専用 / READY通知不可 / 売買未使用。手順T の列の絵(手順S の絵と同じ形。守った印は retest_held_t で数えた物だけ緑)。場面の記録で、入る所ではない。
python -B step_t_pics.py DIR key / draw T01 ..."""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


SP = _load("v7stepsp", HERE / "code/step_s_pics.py")
L, S, read, pd, END = SP.L, SP.S, SP.read, SP.pd, SP.END
SP.OUT = HERE.parents[1] / "docs/research/v7_scenes/step_t"
KEY = HERE / "tables/step_t_key.csv"
TC = ["retest_held_t", "t_counted", "retest_held_t05", "wick_break_pips", "wick_hold_pips", "hold_bar_range_atr", "gap_before", "gap_before_max", "k36_t6", "k36_t9", "k36_t12"]


def table():
    A = SP.table(); R = pd.read_csv(HERE / "tables/step_t_halfyear.csv.gz", comment="#", dtype=str, keep_default_na=False)
    return A.merge(R[["id"] + TC], on="id")


def make_key():
    A = table().sort_values(["time_utc", "side"]).reset_index(drop=True); day = A.time_jst.str[:10]
    old = [i for f in ("step_r_key.csv", "step_s_key.csv") for i in pd.read_csv(HERE / "tables" / f, dtype=str).id]
    used = set(day[A.id.isin(old)]); assert len(old) == 24 and A.id.isin(old).sum() == len(set(old)); picked = []; out = []

    def free(i):
        r = A.iloc[i]
        return day[i] not in used and all(not ((r.id == p.id) or ((r.p_tf, r.p_px) == (p.p_tf, p.p_px) and abs(pd.Timestamp(r.time_utc) - pd.Timestamp(p.time_utc)) < pd.Timedelta("24h"))) for p in picked)
    for word, n, mask in (("k36_t9○", 8, A.k36_t9 == "○"), ("まだ(近い)", 4, A.k36_t9 == "まだ")):
        pool = list(A.index[mask & ~day.isin(used)]); print(word, "の行数", int(mask.sum()), "別の日の行数", len(pool))
        for k in range(n):
            mid = int((k + .5) * len(pool) / n)
            hit = next((pool[j] for j in sorted(range(len(pool)), key=lambda j: (abs(j - mid), j)) if free(pool[j])), None)
            if hit is None: break
            r = A.iloc[hit]; picked.append(r)
            out.append(dict(name=f"T{len(out) + 1:02d}", group=word, id=r.id, time_utc=r.time_utc, side=r.side, p_tf=r.p_tf, p_px=r.p_px, p_side_stops=r.p_side_stops, cross_win_s=r.cross_win_s, line_dist_pips=r.line_dist_pips, **{c: r[c] for c in TC}))
    pd.DataFrame(out).to_csv(KEY, index=False); print(pd.DataFrame(out)[["name", "id", "p_tf", "p_side_stops", "t_counted", "cross_win_s", "wick_break_pips", "wick_hold_pips", "gap_before"]].to_string(index=False))


if __name__ == "__main__":
    folder, cmd = Path(sys.argv[1]), sys.argv[2]
    if cmd == "key": make_key()
    else:
        m1, c = S.load(Path("/tmp/claude-0/s/297670254253/scratchpad/stepl")); assert str(m1.t.max()) < END; d = read.prep(c)
        K = pd.read_csv(KEY, dtype=str); work = folder / "work"; work.mkdir(parents=True, exist_ok=True); SP.OUT.mkdir(parents=True, exist_ok=True); T = table(); banner = L.banner
        for name, i in zip(K["name"], K.id):
            if name not in sys.argv[3:]: continue
            r = next(T[T.id == i].itertuples())

            def with_t(lines, w, r=r, name=name):
                head = (f"{name}  手順T: k36_t6={r.k36_t6} / k36_t9={r.k36_t9} / k36_t12={r.k36_t12}    retest_held_t={r.retest_held_t}(数えた守: {r.t_counted or 'なし'} / 0.5倍の案 {r.retest_held_t05})   cross_win_s={r.cross_win_s}   side_stops={r.p_side_stops}   線まで {r.line_dist_pips}pips", SP.GRN, 16)
                more = (f"ひげ: 抜けた足 wick_break={r.wick_break_pips or '—'}pips / 守った足 wick_hold={r.wick_hold_pips or '—'}pips   守った足の高値−安値 {r.hold_bar_range_atr or '—'}×15分足ATR   gap_before={r.gap_before}(最大 {r.gap_before_max}倍)", "#6a1b9a", 15)
                legend = ("印: 止N=片側だけの止め(青○) / ×N=直前24時間のまたぎ(赤×) / 守N 緑=retest_held_t で数えた・灰色=数えなかった / 戻N=戻された(赤▼) / 黄色の地=直前24時間 / 点線の縦=抜けの足", SP.BLK, 12)
                return banner([head, more] + lines[1:-1] + [legend], w)
            L.banner = with_t
            try: SP.draw(d, r._replace(s_counted=r.t_counted), work, name)
            finally: L.banner = banner
