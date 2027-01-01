"""実験。観測専用 / READY通知不可 / 売買未使用。手順BM の絵6枚: 直し A で答えが変わった行だけ。時刻 T より後は描かない。入った後の線(止める線・目標の線)は描かない。
python -B step_bm_pics.py DIR"""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sp = importlib.util.spec_from_file_location("step_be_pics_bm", HERE / "code/step_be_pics.py"); P = importlib.util.module_from_spec(sp); sp.loader.exec_module(P)
B, TB, S, M, I, read, np, pd = P.B, P.TB, P.S, P.M, P.I, P.read, P.np, P.pd
MARK, ZONES = I.k40_mark, I._zones
NOW = {}


def picks():
    t = P.rows_all()
    d = pd.concat([TB.read_table(HERE / "tables/step_bm_derived.csv.gz")]).set_index("id")
    o = TB.read_table(HERE / "tables/step_bm_items.csv.gz").set_index("id")
    j = t.set_index("id").join(d[["K40_h5", "K40_h6", "K40_h56", "K40_h5_why", "K40_h6_why", "line_tf", "atr_line_pips", "atr_scene_pips", "k31_void"]])
    j["K49_new"] = o.K49; j["K40_main"] = o.K40; j["K49_old_line"] = o.K49_line_old; j = j.reset_index()
    rng = np.random.default_rng(20270107); got, times = [], []
    for mask, n in ((j.K49_new != j.K49_old_line, 2), ((j.K40_h5 != j.K40) & (j.K40_h5 == "○"), 1), ((j.K40_h5 != j.K40) & (j.K40_h5 == "×"), 1),
                    ((j.K40_h6 != j.K40) & (j.K40_h6 == "×"), 2)):
        pool = j[mask]; c = 0
        print("変わった行", int(mask.sum()))
        for i in rng.permutation(len(pool)):
            r = pool.iloc[int(i)]; q = np.datetime64(r.time_utc, "m")
            if any(abs((q - x) / np.timedelta64(1, "h")) < 24 for x in times): continue
            got.append(r); times.append(q); c += 1
            if c == n: break
    return got


def text(fig, row):
    line = "\n".join([
        f"K49 5軸: 前={row.K49_old_line} → 後(m3: 場面の線も線の軸に数える)={row.K49_new}",
        f"  前の軸: ダウ{row['K49_ダウ']} 線{row['K49_線']} 平均線{row['K49_平均線']} オシレーター{row['K49_オシレーター']} 値動き{row['K49_値動き']}",
        "",
        f"K40 帯の中の反転の足(表の主の答えは上の足だけの帯 k40_up_b={row.K40_main}。下は場面の線の帯の版): 前={row.K40}  h5={row.K40_h5}  h6={row.K40_h6}  h5とh6の両方={row.K40_h56}",
        f"  線の足={row.line_tf}(ATR {row.atr_line_pips}pips→帯±{.25 * float(row.atr_line_pips):.1f}) / 場面の足={row.tf}(ATR {row.atr_scene_pips}pips→帯±{.25 * float(row.atr_scene_pips):.1f})",
        f"  K31 の戻りの帯: {'失効(h6 は使わない)' if int(row.k31_void) else '失効していない'}",
        "", "  前の理由: " + row.K40_why, "", "  h5 の理由: " + row.K40_h5_why, "", "  h6 の理由: " + row.K40_h6_why,
        "", "5分足の帯: 灰の点線=前の帯(線の足の ATR×0.25) / 紫の塗り=h5(場面の足の ATR×0.25)"])
    y = .95
    for part in line.split("\n"):
        for w in (P.textwrap.wrap(part, 64) or [""]):
            fig.text(.635, y, w, fontsize=10, va="top"); y -= .017
    ax = fig.axes[2]; px = NOW["line"]; lim = ax.get_ylim()
    for half in (.0025 * float(row.atr_line_pips),):
        for v in (px - half, px + half): ax.axhline(v, color="#616161", lw=.9, ls=":")
    half = .0025 * float(row.atr_scene_pips); ax.axhspan(px - half, px + half, color="#8e24aa", alpha=.12); ax.set_ylim(lim)


def main(folder):
    B.fast_dtw(folder); _, c = S.load(folder); d = read.prep(c); daily = M.data()["daily"]
    P.OUT = HERE.parents[1] / "docs/research/v7_scenes/step_bm"; P.draw_text = text
    for k, row in enumerate(picks(), 1):
        Tb, groups = B.table(row.period); r = next(Tb[Tb.id == row.id].itertuples(index=False)); rep = B.rep_line(groups, r)
        T = np.datetime64(row.time_utc, "ns"); sg = 1 if row.side == "買い" else -1
        e, _w, line_tf = M.row_line(d, T, rep, sg)
        xl = dict(R=read.read_data(d, T), d=d, tf=line_tf, sg=sg, given=(e, _w), flat=None if rep.type == "1" else M.CLS[rep.type])
        _i, _n, fn = I._after_break(xl, e); NOW["line"] = float(fn(d.n_at("M5", T) - 1))
        P.draw(d, daily, f"BM_{k:02d}", row)


if __name__ == "__main__":
    main(sys.argv[1])
