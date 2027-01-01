"""実験。観測専用 / READY通知不可 / 売買未使用。入った後の値動きを、その時点までに閉じた足だけで1分ごとに記録する道具(手順DD)。
降りる形・決まりは作らない。時計で降りる印は作らない。勝ち負け・割合・合計は出さない。数字と定義は全部 AI の仮(下の定数と docstring)。

列(値は「入る向きが上」にそろえて読む。売りは安値・戻り高値):
 miss_since_new_high / miss_total  5分足の山(左右2本、右2本が閉じて確定)のうち、入った後のそれまでの山を越えなかった回数(越えた山で since は0に戻る)
 push_pips / prev_push_pips        確定した山の高値 − その前の山(無ければ入った足)からの一番安い値。1つ前の押し上げも
 wall_reject                       利確の線の手前で返された(M743 の直し): いま閉じた5分足(足の始まりが入った後)の先が利確から max(0.25×5分足ATR(Wilder14), 1pip) 以内、
                                   利確に触れずに閉じ、利確の側のひげ>=実体の半分(K24 の決まり)
 wall_reject_old / wall_px_old     前の決め方: 入る値段と利確の間の線(入る前に確定した1時間足の山・1円ちょうど)に1pip以内まで届き、線の手前で終わり、ひげ>=実体
 last_body_pips                    いま一番新しい閉じた5分足の実体(入る向きがプラス、逆向きがマイナス)
 in_body_pips / against_body_pips  入った後の一番新しい「入る向きの5分足」と「逆向きの5分足」の実体
 dip_px / dip_broken_now / dip_broken_ever  直近の確定した5分足の谷(押し安値)。いまの5分足の終値がそれより下 / 一度でも下
 pl_R / best_R                     1分足の終値のもうけ・損 ÷ 入る値段から損切りまでの幅 / それまでの一番伸びた所
値段は出る側(買いは Bid、売りは Ask)。並びは、損切りか利確に届く1分足の手前で終える(その足は書かない)。長くても入ってから24時間分の1分足。
python -B step_dd_motion.py run|test|pics"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]
TAB = HERE / "tables"
PICS = ROOT / "docs/research/v7_scenes/step_dd"
LO, HI = pd.Timestamp("2022-02-11"), pd.Timestamp("2024-02-01")     # これより外の行は読んだらすぐ捨てる
WING, REACH, WALL_H, MAX_ROWS, N_ROWS, SEED = 2, 0.01, 120, 1440, 20, 20270107


def load_m1():
    got = []
    for year in (2022, 2023, 2024):
        for c in pd.read_csv(ROOT / f"data/ohlc/fxcm_m1/USDJPY_m1_{year}.csv.gz", chunksize=100000):
            c["t"] = pd.to_datetime(c.pop("DateTime"), format="%m/%d/%Y %H:%M:%S.%f")
            got.append(c[(c.t >= LO) & (c.t < HI)])
    return pd.concat(got).drop_duplicates("t").sort_values("t").reset_index(drop=True)


def trades():
    T = pd.read_csv(TAB / "step_cy_trades.csv.gz", skiprows=1, usecols=["id", "向き", "入る時刻_utc", "入る値段", "損切り", "利確", "数える組"])
    return T[T["数える組"] == "主"].sample(N_ROWS, random_state=SEED).sort_values("入る時刻_utc")


def side_frame(m1, s):
    """出る側の足を、入る向きが上になるようにそろえる(売りは符号を返す)。"""
    p = "Bid" if s > 0 else "Ask"
    q = pd.DataFrame(dict(t=m1.t, o=s * m1[p + "Open"], c=s * m1[p + "Close"],
                          h=s * m1[p + ("High" if s > 0 else "Low")], l=s * m1[p + ("Low" if s > 0 else "High")]))
    return q


def bars(q, rule):
    g = q.set_index("t").resample(rule).agg({"o": "first", "h": "max", "l": "min", "c": "last"}).dropna()
    g["end"] = g.index + pd.Timedelta(rule)
    return g.reset_index(drop=True)


def is_peak(h, k):
    return k >= WING and k + WING < len(h) and h[k] > h[k - WING:k].max() and h[k] >= h[k + 1:k + 1 + WING].max()


def motion(m1, r):
    """1件の行。時刻 T の行は、T までに閉じた1分足・5分足・1時間足だけから作る。"""
    s = 1 if r["向き"] == "買い" else -1
    t0 = pd.Timestamp(r["入る時刻_utc"]); entry, stop, tp = (s * float(r[k]) for k in ("入る値段", "損切り", "利確")); risk = entry - stop
    a, b_ = m1.t.searchsorted(t0 - pd.Timedelta(days=12)), m1.t.searchsorted(t0 + pd.Timedelta(days=5))
    q = side_frame(m1.iloc[a:b_], s)
    five = bars(q, "5min"); hour = bars(q, "1h")
    H, L, O, C = (five[k].values for k in "hloc"); E5 = five.end.values
    hh = hour[hour.end <= t0].tail(WALL_H).h.values
    walls = {float(hh[k]) for k in range(len(hh)) if is_peak(hh, k)}
    walls |= {float(s * y) for y in range(int(min(s * entry, s * tp)), int(max(s * entry, s * tp)) + 2)}
    walls = sorted(w for w in walls if entry < w < tp)
    first = int(np.searchsorted(E5, np.datetime64(t0), "right"))          # 入った時刻を含む5分足
    pc = np.r_[C[:1], C[:-1]]
    A5 = pd.Series(np.maximum(H, pc) - np.minimum(L, pc)).ewm(alpha=1 / 14, adjust=False).mean().values
    done = int(np.searchsorted(E5, np.datetime64(t0), "right"))
    dip = next((float(L[k]) for k in range(done - 1 - WING, WING - 1, -1) if is_peak(-L[:done], k)), None)
    peaks, since, total, push, prev_push, best, ever, last_peak = [], 0, 0, None, None, 0.0, False, first
    inb = agb = last = None; reject, wall, broken = False, None, False; tp_reject = False; rows = []
    after = q[q.t >= t0].head(MAX_ROWS)
    for b in after.itertuples():
        if b.l <= stop or b.h >= tp: break
        T = b.t + pd.Timedelta("1min")
        while done < len(five) and E5[done] <= np.datetime64(T):           # 新しく閉じた5分足を順に読む
            j = done; done += 1
            body = C[j] - O[j]; last = body
            top = H[j] - max(O[j], C[j])
            tp_reject = bool(E5[j] - np.timedelta64(5, "m") >= np.datetime64(t0) and H[j] >= tp - max(0.25 * A5[j], REACH) - 1e-9
                             and H[j] < tp - 1e-9 and C[j] < tp and top > 1e-9 and top >= 0.5 * abs(body) - 1e-9)
            if body > 0: inb = body
            elif body < 0: agb = -body
            broken = dip is not None and C[j] < dip; ever = ever or broken
            reject, wall = False, None
            for w in walls:
                wick = H[j] - max(O[j], C[j])
                if H[j] >= w - REACH - 1e-9 and C[j] < w and wick > 0 and wick >= abs(body) - 1e-9: reject, wall = True, w; break
            k = j - WING                                                   # この足が閉じて、k の山・谷が確定する
            if k >= 0 and is_peak(-L[:j + 1], k): dip = float(L[k])
            if k >= first and is_peak(H[:j + 1], k):
                prev_push, push = push, H[k] - L[last_peak:k + 1].min()
                if peaks:
                    if H[k] > max(peaks): since = 0
                    else: since += 1; total += 1
                peaks.append(float(H[k])); last_peak = k
        pl = (b.c - entry) / risk; best = max(best, (b.h - entry) / risk)
        pip = lambda v: "" if v is None else round(100 * float(v), 1)
        px = lambda v: "" if v is None else round(s * float(v), 3)
        rows.append(dict(id=r["id"], time_utc=str(T)[:16], miss_since_new_high=since, miss_total=total, push_pips=pip(push), prev_push_pips=pip(prev_push),
                         wall_reject=int(tp_reject), wall_reject_old=int(reject), wall_px_old=px(wall), in_body_pips=pip(inb), against_body_pips=pip(agb), last_body_pips=pip(last), dip_px=px(dip),
                         dip_broken_now=int(broken), dip_broken_ever=int(ever), pl_R=round(float(pl), 3), best_R=round(float(best), 3)))
    return rows, dict(s=s, t0=t0, entry=entry, stop=stop, tp=tp, walls=walls, five=five, first=first)


def run():
    m1 = load_m1(); rows = []
    for r in trades().to_dict("records"): rows += motion(m1, r)[0]
    pd.DataFrame(rows).to_csv(TAB / "step_dd_motion_after.csv.gz", index=False, compression=dict(method="gzip", mtime=0))
    print("書いた件数", len(trades()), "→ tables/step_dd_motion_after.csv.gz(中身はここに出さない)")


def test():
    """未来の足を消しても、過去の行が変わらないか。各件で3つの時刻で切る。"""
    m1 = load_m1(); rng = np.random.RandomState(SEED); bad = checked = 0
    for r in trades().to_dict("records"):
        full = motion(m1, r)[0]
        if not full: continue
        for i in sorted(rng.choice(len(full), min(3, len(full)), replace=False)):
            T = pd.Timestamp(full[i]["time_utc"])
            cut = motion(m1[m1.t < T], r)[0]                               # T より後に始まる足は無い
            checked += 1; bad += cut != full[:i + 1]
    print(f"切った回数 {checked}、過去の行が違った回数 {bad}")
    assert checked and not bad


def pics():
    import importlib.util
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    from PIL import Image
    have = {f.name for f in font_manager.fontManager.ttflist}
    plt.rcParams["font.family"] = [f for f in ("Noto Sans CJK JP", "IPAGothic", "IPAexGothic", "WenQuanYi Zen Hei") if f in have] or ["sans-serif"]
    sp = importlib.util.spec_from_file_location("picture_gate", ROOT / "scripts/picture_gate.py"); gate = importlib.util.module_from_spec(sp); sp.loader.exec_module(gate)
    m1 = load_m1(); r = trades().to_dict("records")[0]; rows, g = motion(m1, r)
    s, five, t0 = g["s"], g["five"], g["t0"]; px, sl, tp = float(r["入る値段"]), float(r["損切り"]), float(r["利確"])
    i0 = int(np.searchsorted(five.end.values, np.datetime64(t0), "right"))
    PICS.mkdir(parents=True, exist_ok=True)
    for name, later in (("DD_01", False), ("DD_01_after", True)):
        stop_i = i0 if not later else min(len(five), int(np.searchsorted(five.end.values, np.datetime64(rows[-1]["time_utc"] if rows else t0), "right")) + 3)
        a = max(0, i0 - 60)
        fig = plt.figure(figsize=(14, 8.5), dpi=85)
        ax = fig.add_axes([.06, .34 if later else .07, .90, .55 if later else .83])
        for j in range(a, stop_i):
            o, h, l, c = (s * five[k].iat[j] for k in "ohlc"); hi, lo = max(h, l), min(h, l)
            col = "#e0524a" if c >= o else "#3b6fd1"
            ax.plot([j, j], [lo, hi], color=col, lw=.8); ax.add_patch(plt.Rectangle((j - .32, min(o, c)), .64, max(abs(c - o), .002), color=col))
        for v, label, col in ((px, gate.entry_label(s, px, sl, tp), "black"), (sl, "損切り", "#c62828"), (tp, "利確", "#2e7d32")):
            ax.axhline(v, color=col, lw=1.1, ls="--"); ax.text(a, v, f"{label} {v:.3f}", color=col, va="bottom", fontsize=10)
        for w in g["walls"]: ax.axhline(s * w, color="gray", lw=.8, ls=":")
        ax.axvline(i0 - .5, color="black", lw=.8)
        ax.set_xlim(a - 1, stop_i + (1 if later else 8))
        ticks = [int(j) for j in np.linspace(a, stop_i - 1, 7)]
        ax.set_xticks(ticks); ax.set_xticklabels([str(five.end.iat[j])[5:16] for j in ticks], fontsize=9)
        when = "入った後を足した絵" if later else "入る所まで(後は隠してある)"
        fig.text(.01, .965, f"{name} 実験・観測専用・入ってよいではない  {str(t0)[:16]}UTC {r['向き']} {r['id']}  {when}", fontsize=13)
        fig.text(.01, .93, gate.headline(s, px, sl, tp) + "  5分足(UTC・出る側の値段・閉じた足)。点線=利確の手前の線", fontsize=11)
        if later and rows:
            D = pd.DataFrame(rows); x = np.searchsorted(five.end.values, pd.to_datetime(D.time_utc).values, "left")
            bx = fig.add_axes([.06, .06, .90, .21]); xf = np.interp(pd.to_datetime(D.time_utc).values.astype("datetime64[ns]").astype("int64"), five.end.values.astype("datetime64[ns]").astype("int64"), np.arange(len(five)))
            bx.plot(xf, D.pl_R, color="black", lw=1, label="いまのもうけ・損(損切り幅=1)"); bx.plot(xf, D.best_R, color="#2e7d32", lw=1, label="一番伸びた所")
            bx.axhline(0, color="gray", lw=.6); bx.set_xlim(ax.get_xlim()); bx.set_xticks([]); bx.legend(fontsize=9, loc="upper left")
            seen = D.assign(x=x).drop_duplicates("x", keep="first")
            prev = None
            for q in seen.itertuples():
                marks = []
                if prev is not None and q.miss_total > prev.miss_total: marks.append(("届かず", "#7b2fbf"))
                if q.wall_reject_old: marks.append(("ひげ", "#d2691e"))
                if q.dip_broken_now and (prev is None or not prev.dip_broken_now): marks.append(("割れ", "#c62828"))
                for word, col in marks:
                    n = ("届かず", "ひげ", "割れ").index(word)
                    y = max(s * five.h.iat[q.x - 1], s * five.l.iat[q.x - 1])
                    ax.annotate(word, xy=(q.x - 1, y), xytext=(0, 8 + 13 * n), textcoords="offset points", ha="center", fontsize=9, color=col)
                prev = q
        path = PICS / f"{name}.png"; fig.savefig(path); plt.close(fig)
        Image.open(path).convert("RGB").quantize(128).save(path, optimize=True)
        print(name, path.stat().st_size // 1000, "KB")


if __name__ == "__main__":
    {"run": run, "test": test, "pics": pics}[sys.argv[1]]()
