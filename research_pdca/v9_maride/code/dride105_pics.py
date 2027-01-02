"""別ルートの実験。観測専用 / READY通知不可 / 売買未使用。決まりは research_pdca/v9_maride/PREREG_dride105.md(直しを含む。AI の仮の決め方)。
dride105 の表(形 A・B・C、near_used)と、J001〜 の入る所までの絵(作業用の場所だけ)。勝ち負け・pips は計算しない。
  python -B research_pdca/v9_maride/code/dride105_pics.py work    (残りが 0 になるまで繰り返す)
  python -B research_pdca/v9_maride/code/dride105_pics.py table
  python -B research_pdca/v9_maride/code/dride105_pics.py 1 6     (J001〜J006 の絵)"""
import contextlib
import io
import pickle
import sys
import time
from multiprocessing import Pool
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import dride104_pics as p104  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
from PIL import Image  # noqa: E402

s104, p, sc, p93, p98, picture_gate = p104.s104, p104.p, p104.sc, p104.p93, p104.p98, p104.picture_gate
RED, LOOSE, BLUE, DOT, GREEN, H, M = p104.RED, p104.LOOSE, p104.BLUE, p104.DOT, "#107a30", s104.H, sc.M
SCRATCH = p104.SCRATCH
PARTS = SCRATCH / "dride105_parts"
OUT = SCRATCH / "dride105"
NAME = "dride105_entries.csv"
N = 100


def draw(q, r, a, b_, c, one):
    """dride104_pics.draw に形 C(緑)を足した、入る所までの絵。one は入る(決まる)時刻より前で切れたもの。"""
    T, lo, hi, H, M = q.touch_utc, float(q.band_lo), float(q.band_hi), sc.H, sc.M
    sg = 1 if q.side == "買い" else -1
    E = a["entry_utc"] if a else c["entry_utc"] if c else r["end_utc"]
    assert one.index.max() < E
    h1 = one[(one.index >= E - 40 * 24 * H) & (one.index < E)].resample("60min").agg(sc.AGG).dropna()
    h1 = h1[h1.index + H <= E].iloc[-96:]
    f5 = one[(one.index >= T - 4 * H) & (one.index < T + 4 * H)].resample("5min").agg(sc.AGG).dropna()
    f1 = one[(one.index >= T - 60 * M) & (one.index < T + 240 * M)]
    fig, axes = plt.subplots(3, 1, figsize=(15, 15), dpi=90)
    fig.subplots_adjust(left=.03, right=.80, top=.845, bottom=.035, hspace=.2)
    p93.candles(axes[0], h1, None, lo, hi, 12, "%m/%d %H:%M")
    p93.candles(axes[1], f5, T.floor("5min"), lo, hi, 12, "%H:%M")
    p93.candles(axes[2], f1, T, lo, hi, 30, "%H:%M")
    lines, peak_line = [], []
    if c:
        lines = [(c["entry"], "black", "-", 1.1, f"C 入る値段 {c['entry']:.3f}"), (c["stop"], GREEN, "-", 1.3, f"C 損切り {c['stop']:.3f}"), (c["two_r"], GREEN, LOOSE, 1.3, f"C 2倍 {c['two_r']:.3f}")]
        if not pd.isna(c["peak"]):
            peak_line = [(c["peak"], "#6a3fb5", "--", 1.3, f"1時間足の{'山' if sg > 0 else '谷'} {c['peak']:.3f}")]
    if a:
        lines = [(a["entry"], "black", "-", 1.1, f"入る値段 {a['entry']:.3f}"),
                 (a["stop"], RED, "-", 1.3, f"A 損切り {a['stop']:.3f}"), (a["two_r"], RED, LOOSE, 1.3, f"A 2倍 {a['two_r']:.3f}")]
        same = "(Aと同じ)" if b_["stop"] == a["stop"] else ""
        lines += [(b_["stop"], BLUE, DOT, 2.2, f"B 損切り {b_['stop']:.3f}{same}"), (b_["two_r"], BLUE, (0, (9, 5)), 1.6, f"B 2倍 {b_['two_r']:.3f}{same}")]
        if not pd.isna(a["peak"]):
            peak_line = [(a["peak"], "#6a3fb5", "--", 1.3, f"1時間足の{'山' if sg > 0 else '谷'} {a['peak']:.3f}")]
    for i, (ax, f, step) in enumerate(zip(axes, (h1, f5, f1), (None, "5min", "1min"))):
        show = (lines + peak_line) if i else peak_line
        if not show:
            continue
        y0, y1 = ax.get_ylim()
        y0, y1 = min([y0] + [v[0] for v in show]), max([y1] + [v[0] for v in show])
        y0, y1 = y0 - (y1 - y0) * .04, y1 + (y1 - y0) * .04
        ax.set_ylim(y0, y1)
        show = sorted(show, key=lambda v: v[0])
        pos = []
        for v in show:
            pos.append(max((v[0] - y0) / (y1 - y0), (pos[-1] if pos else -1) + .068))
        top = .98
        for k in range(len(pos) - 1, -1, -1):
            pos[k] = min(pos[k], top)
            top = pos[k] - .068
        for (val, color, ls, lw, text), y in zip(show, pos):
            ax.axhline(val, color=color, ls=ls, lw=lw, zorder=2)
            ax.text(1.058, y, text, color=color, fontsize=10, va="center", transform=ax.transAxes)
        if i and (a or c):
            unit = 5 * M if i == 1 else M
            for p, color in [(a, "black") if a else (c, GREEN)]:
                k = f.index.searchsorted((p["entry_utc"] - unit).floor(step))
                ax.plot(k, p["entry"], "^" if sg > 0 else "v", color=color, ms=11, zorder=6)
    for ax, title in zip(axes, (f"1時間足 {len(h1)}本({'形A が入る' if a else '形C が入る' if c else '入らないと決まった'}時刻より前に閉じた足まで)", "5分足 (点線 = 触れた足の手前)", "1分足 触れる60分前から(点線 = 触れた分の手前)")):
        ax.set_title(title + "  日本時間・Bid", fontsize=11, loc="left")
    fig.text(.03, .978, f"{q['name']}  {q.side}   触れた時刻 {T + 9 * H:%Y-%m-%d %H:%M}(日本時間)   帯 {lo:.3f} 〜 {hi:.3f}(黄色)   帯の幅 {q.width_pips} pips   触れた深さ {r['depth_pips']} pips", fontsize=13)
    fig.text(.03, .958, "入る所まで(結果は見えない)  帯は 15分足   赤の線 = 形A、青の線 = 形B(損切りは帯の外まで)、緑の線 = 形C(抜けた後の入り直し)", fontsize=13, color="#a00000")

    def row(label, p):
        if pd.isna(p["peak"]):
            return f"{label}:{p['entry_utc'] + 9 * H:%H:%M} に入る  損切り幅 {p['R_pips']} pips  山谷まで:目標なし"
        return f"{label}:{p['entry_utc'] + 9 * H:%H:%M} に入る  損切り幅 {p['R_pips']} pips  {picture_gate.headline(sg, p['entry'], p['stop'], p['peak'])}"

    if a:
        for label, pl, y, color in (("形A(赤の線)", a, .928, "black"), ("形B(青の線)", b_, .901, BLUE)):
            bad = not pd.isna(pl["peak"]) and not picture_gate.check(sg, pl["entry"], pl["stop"], pl["peak"])[0]
            fig.text(.03, y, row(label, pl), fontsize=13 if bad else 12, color="#d00000" if bad else color, bbox=dict(facecolor="#ffe3e3", edgecolor="#d00000") if bad else None)
    elif c:
        fig.text(.03, .928, "形A・形B:抜けた・入らない", fontsize=13, color=RED)
        bad = not pd.isna(c["peak"]) and not picture_gate.check(sg, c["entry"], c["stop"], c["peak"])[0]
        fig.text(.03, .901, row("形C(緑の線)", c), fontsize=13 if bad else 12, color="#d00000" if bad else GREEN, bbox=dict(facecolor="#ffe3e3", edgecolor="#d00000") if bad else None)
    else:
        word = "抜けた・入らない" if r["result"] == "抜けた" else "合図なし・入らない(触れてから120分)"
        fig.text(.03, .925, word, fontsize=18, color=RED)
    buf = io.BytesIO()
    fig.canvas.draw()
    rend = fig.canvas.get_renderer()
    texts = list(fig.texts) + [t for ax in axes for t in ax.texts]
    over = [t.get_text() for t in texts if t.get_window_extent(rend).x1 > fig.bbox.x1 - 2]
    assert not over, f"字が右にはみ出る: {q['name']} {over}"
    fig.savefig(buf)
    plt.close(fig)
    for n in (256, 128, 64, 32):
        buf.seek(0)
        small = io.BytesIO()
        Image.open(buf).convert("RGB").quantize(n).save(small, format="PNG", optimize=True)
        if len(small.getvalue()) <= 300_000:
            break
    assert len(small.getvalue()) <= 300_000
    return small.getvalue()


def used():
    """F・G・H の場面(番号・時刻・向き・帯だけ読む)。"""
    out = []
    for f in ("dride103b_entries.csv", "dride104_entries.csv", "dride104_build_entries.csv"):
        out.append(pd.read_csv(sc.TAB / f, comment="#", usecols=["name", "wave", "side", "touch_utc", "band_lo"], parse_dates=["touch_utc"]))
    u = pd.concat(out, ignore_index=True)
    assert len(u) == 48 + 48 + 6
    return u


def scenes():
    b, u = s104.b.scenes(), used()  # 触れ・空きの直後でない・時刻順
    drop = np.zeros(len(b), bool)
    for x in u.itertuples():
        m = (b.touch_utc == x.touch_utc) & (b.wave == x.wave) & (b.side == x.side) & ((b.band_lo - x.band_lo).abs() < 1e-9)
        assert m.sum() == 1, x.name
        drop |= m.to_numpy()
    q = b[~drop].reset_index(drop=True)
    q["name"] = [f"J{i + 1:03d}" for i in range(len(q))]
    t = np.sort(u.touch_utc.to_numpy())
    q_near = ["○" if (np.abs(t - v) <= np.timedelta64(8, "h")).any() else "×" for v in q.touch_utc.to_numpy()]
    return q, q_near, len(b), int(drop.sum())


def form_c(q, r, m1, one):
    """形 A が「抜けた」と決まった後 60 分の中で、入る向きの色の 5分足が帯の近い端の外で閉じたら、その足の終わりで入る。"""
    if r["result"] != "抜けた":
        return None
    T, lo, hi, d = q.touch_utc, float(q.band_lo), float(q.band_hi), r["end_utc"]
    sg = 1 if q.side == "買い" else -1
    f = one[(one.index >= d) & (one.index < d + 60 * M)].resample("5min").agg(sc.AGG).dropna()
    for b in f.itertuples():
        E = b.Index + 5 * M
        if E <= d + 60 * M and sg * (b.Close - b.Open) > 0 and ((b.Close > hi + sc.EPS) if sg > 0 else (b.Close < lo - sc.EPS)):
            span = m1[(m1.index >= T.floor("5min")) & (m1.index < E)]
            entry = float(span.AskClose.iat[-1]) if sg > 0 else float(b.Close)
            stop = float(span.BidLow.min()) - .01 if sg > 0 else float(span.AskHigh.max()) + .01
            return p98.plan(q, one[one.index < E], E, round(entry, 3), round(stop, 3), sg)
    return None


def one_scene(x, m1, one):
    r, a, _E = s104.work(x, m1, one)
    return r, a, p104.form_b(x, one, a), form_c(x, r, m1, one)


def chunk(q, m1, one, folder):
    """q の場面の行(dride104 の表と同じ列 + 形 C)。表を作る所は dride103_pics.table を使う。"""
    start = min((q.touch_utc - 45 * 24 * H).min(), (q.gone_utc - 5 * 24 * H).min())
    i, j = m1.index.searchsorted([start, q.touch_utc.max() + 8 * H])
    m1, one = m1.iloc[i:j], one.iloc[i:j]
    got = [one_scene(x, m1, one) for _, x in q.iterrows()]
    folder.mkdir(parents=True, exist_ok=True)
    real, sc.TAB = sc.TAB, folder
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            p.table(q, [(r, a, None, None) for r, a, _b, _c in got], one, m1)
        t = pd.read_csv(folder / "dride103_entries.csv", comment="#")
    finally:
        sc.TAB = real
    entry = t.A_result == "入る"
    d = np.where(t.side == "買い", t.A_entry - t.band_hi, t.band_lo - t.A_entry) * 100
    t["entry_from_edge_pips"] = pd.Series(d).round(1).where(entry)
    t["band_crossed_4d"] = (t.crossed_4d + t.crossed_against_4d).where(entry).astype("Int64")
    for k, letter, keys in ((2, "B", ("stop", "R_pips", "two_r", "ratio", "judge")), (3, "C", ("entry_utc", "entry", "stop", "R_pips", "two_r", "ratio", "judge"))):
        for f in keys:
            t[f"{letter}_{f}"] = ["" if g[k] is None else g[k][f] for g in got]
    return t, got


DATA = {}


def job(n):
    q, m1, one = DATA["q"], DATA["m1"], DATA["one"]
    t, got = chunk(q.iloc[n * N:(n + 1) * N], m1, one, PARTS / f"tmp{n:03d}")
    (PARTS / f"{n:03d}.pkl").write_bytes(pickle.dumps((t, got)))
    return n


def load():
    m1, one, hours = s104.b.data()
    DATA.update(m1=m1, one=one)
    DATA["q"], DATA["near"], DATA["all"], DATA["used"] = scenes()
    return hours


def work():
    t0 = time.time()
    load()
    PARTS.mkdir(parents=True, exist_ok=True)
    todo = [n for n in range((len(DATA["q"]) + N - 1) // N) if not (PARTS / f"{n:03d}.pkl").exists()]
    done = 0
    with Pool(4) as pool:
        while todo and time.time() - t0 < 60:
            done += len(pool.map(job, todo[:4]))
            todo = todo[4:]
    print("done now", done, "left", len(todo), "scenes", len(DATA["q"]), "seconds", int(time.time() - t0))


def make_table():
    hours = load()
    q = DATA["q"]
    parts = [pickle.loads((PARTS / f"{n:03d}.pkl").read_bytes()) for n in range((len(q) + N - 1) // N)]
    t = pd.concat([v[0] for v in parts], ignore_index=True)
    got = [g for v in parts for g in v[1]]
    assert list(t["name"]) == list(q["name"]) and len(got) == len(q)
    E = [g[1]["entry_utc"] if g[1] else g[3]["entry_utc"] if g[3] else g[0]["end_utc"] for g in got]
    before = np.sort(np.array(E, dtype="datetime64[ns]"))
    prev = []
    for e in E:
        k = before.searchsorted(np.datetime64(e, "ns"))
        prev.append("○" if k and s104.leaks(e, pd.Timestamp(before[k - 1]), hours) else "×")
    t["sees_prev"] = prev
    t["near_used"] = DATA["near"]
    with open(sc.TAB / NAME, "w", encoding="utf-8") as fh:
        fh.write("# experiment only / not traded / AI-assumed. PREREG_dride105 (amended). All first touches not used in F, G, H. Price moves were seen in earlier pictures. No win/loss or pips columns.\n")
        t.to_csv(fh, index=False)
    c = t[t.C_judge.fillna("") != ""]
    print("all", DATA["all"], "used", DATA["used"], "J", len(t), "| A", t.A_result.value_counts().to_dict(), "| C", len(c), "| near_used ○", DATA["near"].count("○"), "| sees_prev ○", prev.count("○"))
    e = t[t.A_result == "入る"]
    for letter, v in (("A", e), ("B", e), ("C", c)):
        x = v[f"{letter}_R_pips"].astype(float)
        print(letter, "n", len(v), "judge", v[f"{letter}_judge"].value_counts().to_dict(), "stop median", x.median(), ">15", int((x > 15).sum()), "<3", int((x < 3).sum()), "max", x.max())
    print("entry edge>20", int((e.entry_from_edge_pips > 20).sum()), "| same entry time+side", int(e.duplicated(["A_entry_utc", "side"]).sum()), "| days", pd.to_datetime(t.touch_utc).dt.date.nunique())
    f = t.iloc[:48]
    print("J001-J048", f.touch_utc.iat[0], "to", f.touch_utc.iat[-1], "A", f.A_result.value_counts().to_dict(), "C", int((f.C_judge.fillna("") != "").sum()), "near", int((f.near_used == "○").sum()),
          "| days", pd.to_datetime(f.touch_utc).dt.date.nunique(), "| same entry", int(f[f.A_result == "入る"].duplicated(["A_entry_utc", "side"]).sum()), "| C names", list(f[f.C_judge.fillna("") != ""]["name"]))
    # 切り分けて作っても同じ値になるか: G の 48 場面を同じ作りで出して、前の表と比べる
    old = pd.read_csv(sc.TAB / "dride104_entries.csv", comment="#")
    b = s104.b.scenes()
    g = pd.concat([b[(b.touch_utc == pd.Timestamp(x.touch_utc)) & (b.wave == x.wave) & (b.side == x.side) & ((b.band_lo - x.band_lo).abs() < 1e-9)] for x in old.itertuples()]).reset_index(drop=True)
    g["name"] = old["name"]
    new, _ = chunk(g, DATA["m1"], DATA["one"], PARTS / "tmpG")
    cols = [k for k in old.columns if k != "sees_prev"]
    new = pd.read_csv(io.StringIO(new.to_csv(index=False)))
    bad = [k for k in cols if not old[k].astype(str).equals(new[k].astype(str))]
    print("G recheck: columns that differ", bad, "of", len(cols))


def pictures(first, last):
    load()
    q, m1, one = DATA["q"], DATA["m1"], DATA["one"]
    OUT.mkdir(parents=True, exist_ok=True)
    t = pd.read_csv(sc.TAB / NAME, comment="#")
    same = 0
    for i in range(first - 1, last):
        x = q.iloc[i]
        r, a, b, c = one_scene(x, m1, one)
        row = t.iloc[i]
        assert row["name"] == x["name"] and row.A_result == r["result"] and (a is None or (a["entry"], a["stop"]) == (row.A_entry, row.A_stop))
        assert c is None or (c["entry"], c["stop"]) == (float(row.C_entry), float(row.C_stop))
        E = a["entry_utc"] if a else c["entry_utc"] if c else r["end_utc"]
        cut_m1, cut_one = m1[m1.index < E], one[one.index < E]
        r2, a2, b2, c2 = one_scene(x, cut_m1, cut_one)  # 後の足を消して作り直す
        png = draw(x, r, a, b, c, cut_one)
        same += png == draw(x, r2, a2, b2, c2, cut_one) and all(p.norm(u) == p.norm(v) for u, v in ((a, a2), (b, b2), (c, c2)))
        (OUT / f"{x['name']}.png").write_bytes(png)
    files = list(OUT.glob("J*.png"))
    print("cut test same", same, "/", last - first + 1, "| pictures", len(files), "max KB", max(f.stat().st_size for f in files) // 1000)


if __name__ == "__main__":
    if sys.argv[1] == "work":
        work()
    elif sys.argv[1] == "table":
        make_table()
    else:
        pictures(int(sys.argv[1]), int(sys.argv[2]))
