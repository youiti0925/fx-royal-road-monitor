"""移動平均 15 への「一度目の戻り」の場面を数えて絵にする。
仕分けるのは形と距離だけ。決めた足より後の値段は使わない。
ラベル: [教材]=https://fx-works.jp/syuhou/6432/  [AIの仮定]=AI が決めた(所有者は未確認)
再実行: python3 ma_scenes.py
"""
import csv, hashlib, io, json
from pathlib import Path
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[4]
BUILD = Path(__file__).resolve().parents[1]
PAGE = ROOT / "docs/research/msa"
START, END = "2022-01-01", "2025-07-01"

P = dict(
    ma5=15,        # [教材] 5分足の 15MA(平均の種類 SMA は [AIの仮定])
    ma_hi=15,      # [AIの仮定] 1時間・4時間の平均の本数(教材に本数なし)
    atr=14,        # [AIの仮定]
    away=1.0,      # [AIの仮定] 終値が線から ATR の何倍離れたら「離れた」とするか
    wait=3,        # [AIの仮定] 触れた足の次から何本まで抜けを待つか
    long_ma=75,    # [教材] 5分の75本線(参考の数えだけ)
    min_target=15, # [教材] 利確までの幅の下限 (円x100)
    max_stop=20,   # [教材] 損切りまでの幅の上限 (円x100)
    ratio=2.0,     # [教材] 損切り:利確 = 1:2 以上
)


def load():
    frames = []
    for y in (2022, 2023, 2024, 2025):
        d = pd.read_csv(ROOT / f"data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz")
        d.index = pd.to_datetime(d.pop("DateTime"), format="%m/%d/%Y %H:%M:%S.%f")
        frames.append(pd.DataFrame({k: (d["Bid" + k] + d["Ask" + k]) / 2 for k in ("Open", "High", "Low", "Close")}))
    m = pd.concat(frames).sort_index()
    m = m[~m.index.duplicated()]
    return m[(m.index >= START) & (m.index < END)]


def shift(m):
    # [AIの仮定] 時刻は UTC。ニューヨーク 17 時を 1 日の区切りにする(measure.py と同じ)
    t = m.index.tz_localize("UTC").tz_convert("America/New_York").tz_localize(None) + pd.Timedelta(hours=7)
    return m.set_axis(t).sort_index(kind="stable")


def bars(s, rule):
    x = s.resample(rule).agg({"Open": "first", "High": "max", "Low": "min", "Close": "last"}).dropna()
    return x[x.index.dayofweek < 5]


def higher_slope(s, rule, ends5, sma_n):
    """決めた時刻までに終わった上の足だけで、平均線が上(1)か下(-1)か。"""
    h = bars(s, rule)
    ma = h.Close.rolling(sma_n).mean()
    d = np.sign(ma.diff()).fillna(0)
    done = h.index + pd.Timedelta(rule)
    i = np.searchsorted(done.values, ends5.values, side="right") - 1
    return np.where(i >= 0, d.values[np.clip(i, 0, None)], 0).astype(int)


def prepare(m, p=P):
    s = shift(m)
    x = bars(s, "5min")
    ends = x.index + pd.Timedelta("5min")
    x["ma"] = x.Close.rolling(p["ma5"]).mean()
    x["ma_long"] = x.Close.rolling(p["long_ma"]).mean()
    pc = x.Close.shift()
    tr = pd.concat([x.High - x.Low, (x.High - pc).abs(), (x.Low - pc).abs()], axis=1).max(axis=1)
    x["atr"] = tr.rolling(p["atr"]).mean()
    h1 = higher_slope(s, "1h", ends, p["ma_hi"])
    h4 = higher_slope(s, "4h", ends, p["ma_hi"])
    x["dir"] = np.where(h1 == h4, h1, 0)
    x["m15"] = higher_slope(s, "15min", ends, p["ma_hi"])
    return x


def find(x, p=P):
    """一度目の戻り(touches)と、抜けまで出た場面(scenes)。前から順に 1 本ずつ見る。"""
    o, h, l, c = (x[k].to_numpy() for k in ("Open", "High", "Low", "Close"))
    ma, atr, d, ml, m15 = (x[k].to_numpy() for k in ("ma", "atr", "dir", "ma_long", "m15"))
    t = x.index
    touches, scenes = [], []
    side, armed, ext, pend = 0, False, None, None
    prev_touch = None          # 同じ向きが続く間の、前の一度目の戻り
    n_in_run = 0
    for i in range(1, len(x)):
        if d[i] != side:
            side, armed, pend, prev_touch, n_in_run, ext = int(d[i]), False, None, None, 0, None
        if side == 0 or not np.isfinite(atr[i]) or not np.isfinite(ma[i]):
            continue
        s = side
        fav = h if s == 1 else l       # 流れの向きの端
        adv = l if s == 1 else h       # 戻りの向きの端
        if pend is not None:
            j = pend["touch_i"]
            if s * (c[i] - fav[j]) > 0 and s * (c[i] - ma[i]) > 0:
                scenes.append(make(x, pend, i, p, ml, m15))
                pend = None
            elif i - j >= p["wait"]:
                pend = None
        touched = s * (adv[i] - ma[i]) <= 0
        if armed and touched:
            n_in_run += 1
            gap = None if prev_touch is None else i - prev_touch
            pend = dict(side=s, touch_i=i, swing=ext, gap=gap, nth=n_in_run)
            touches.append(dict(t=t[i], side=s, gap=gap, nth=n_in_run))
            prev_touch, armed, ext = i, False, None
            continue
        if touched:
            ext = None              # 線まで戻ったら、高値(安値)の記録はやり直し
        else:
            ext = fav[i] if ext is None else (max(ext, fav[i]) if s == 1 else min(ext, fav[i]))
        if s * (c[i] - ma[i]) >= p["away"] * atr[i]:
            armed = True
    return touches, scenes


def make(x, pend, i, p, ml, m15):
    s, j = pend["side"], pend["touch_i"]
    c, ma = x.Close.iat[i], x.ma.iat[i]
    tlow = x.Low.iat[j] if s == 1 else x.High.iat[j]
    target = pend["swing"]
    r = dict(i=i, touch_i=j, time=x.index[i], touch_time=x.index[j], side=s, entry=c, touch_ext_level=tlow,
             ma_level=ma, stop_touch=tlow, target=target, gap=pend["gap"], nth=pend["nth"])
    r["dist100_target"] = None if target is None else s * (target - c) * 100
    r["dist100_stop_ma"] = s * (c - ma) * 100
    r["dist100_stop_touch"] = s * (c - tlow) * 100
    r["room"] = target is not None and s * (target - c) > 0
    for k in ("ma", "touch"):
        sd, td = r["dist100_stop_" + k], r["dist100_target"]
        r["page_ok_" + k] = bool(r["room"] and 0 < sd <= p["max_stop"] and td >= p["min_target"] and td >= p["ratio"] * sd)
    # 参考の条件(教材の別の文)。主の数えには使わない
    r["extra_m15"] = bool(m15[i] == s)
    r["extra_ma75"] = bool(np.isfinite(ml[i]) and i >= 1 and s * (ml[i] - ml[i - 1]) > 0)
    return r


def jst(t):
    """ずらした時計を日本時間に戻す。"""
    ny = (t - pd.Timedelta(hours=7)).tz_localize("America/New_York", ambiguous=True, nonexistent="shift_forward")
    return ny.tz_convert("Asia/Tokyo")


def draw(cut, r, before=60):
    """cut は決めた足で終わる表だけを受け取る。"""
    assert cut.index[-1] == r["time"], "picture must end at the decision bar"
    w = cut.iloc[-before:]
    n = len(w)
    o, h, l, c = (w[k].to_numpy() for k in ("Open", "High", "Low", "Close"))
    fig, ax = plt.subplots(figsize=(7, 4), dpi=110)
    for k in range(n):
        ax.plot([k, k], [l[k], h[k]], color="#999999", lw=0.8)
        lo, hi = sorted((o[k], c[k]))
        ax.bar(k, max(hi - lo, 0.001), bottom=lo, width=0.7, color="#ffffff" if c[k] >= o[k] else "#999999",
               edgecolor="#999999", lw=0.8)
    ax.plot(range(n), w.ma.to_numpy(), color="#1f4fd1", lw=2.8)
    e, up = r["entry"], r["side"] == 1
    off = max(h.max() - l.min(), 0.02) * 0.14
    ax.annotate("入る" + ("(買い)" if up else "(売り)"), xy=(n - 1, e), xytext=(n - 1, e - off if up else e + off),
                ha="center", va="top" if up else "bottom", fontsize=10,
                arrowprops=dict(arrowstyle="-|>", color="black", lw=1.6))
    for y, col, lab in ((r["ma_level"], "#d11f1f", "損切り"), (r["target"], "#158a3a", "利確")):
        ax.hlines(y, n - 14, n + 7, color=col, lw=1.8)
        ax.text(n + 7.5, y, lab, color=col, va="center", fontsize=10)
    ax.set_xlim(-1, n + 14)
    ax.set_xticks([])
    ax.spines[["top", "right"]].set_visible(False)
    ax.set_title(f"ドル円 5分足  {jst(r['time'] + pd.Timedelta('5min')):%Y-%m-%d %H:%M}(日本時間)に決定", fontsize=10)
    fig.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png", metadata={"Software": None})
    plt.close(fig)
    return buf.getvalue()


def med(v):
    v = [a for a in v if a is not None]
    return round(float(np.median(v)), 1) if v else None


def summary(rows):
    yrs = {}
    for r in rows:
        yrs.setdefault(r["time"].year, [0, 0])[0 if r["side"] == 1 else 1] += 1
    months = pd.Series([r["time"].strftime("%Y-%m") for r in rows]).value_counts()
    allm = [str(a) for a in pd.period_range(START, "2025-06", freq="M")]
    months = months.reindex(allm, fill_value=0)
    return dict(n=len(rows), buy=sum(r["side"] == 1 for r in rows), sell=sum(r["side"] == -1 for r in rows),
                years={k: dict(buy=v[0], sell=v[1]) for k, v in sorted(yrs.items())},
                month_median=float(months.median()), month_min=int(months.min()), month_max=int(months.max()),
                months={k: int(v) for k, v in months.items()},
                dist100_stop_ma=med([r["dist100_stop_ma"] for r in rows]),
                dist100_stop_touch=med([r["dist100_stop_touch"] for r in rows]),
                dist100_target=med([r["dist100_target"] for r in rows]))


def main():
    plt.rcParams["font.family"] = "WenQuanYi Zen Hei"
    m = load()
    x = prepare(m)
    touches, scenes = find(x)
    with_room = [r for r in scenes if r["room"]]
    sets = dict(form=with_room,
                page_ma=[r for r in with_room if r["page_ok_ma"]],
                page_touch=[r for r in with_room if r["page_ok_touch"]])
    main_set = sets["page_ma"]
    res = dict(params=P, bars5=len(x), first=str(x.index[0]), last=str(x.index[-1]),
               touches=len(touches), scenes_before_room=len(scenes),
               no_room=len(scenes) - len(with_room),
               sets={k: summary(v) for k, v in sets.items()})
    res["extra"] = {k: dict(m15=sum(r["extra_m15"] for r in v), ma75=sum(r["extra_ma75"] for r in v),
                            both=sum(r["extra_m15"] and r["extra_ma75"] for r in v)) for k, v in sets.items()}
    res["first_of_trend_only"] = {k: sum(r["nth"] == 1 for r in v) for k, v in sets.items()}

    # 前の戻りからの本数(同じ向きが続く間だけ)
    gaps = [a["gap"] for a in touches if a["gap"] is not None]
    edges = [0, 5, 10, 15, 20, 25, 30, 40, 50, 60, 80, 100, 10**9]
    hist = np.histogram(gaps, edges)[0]
    labels = [f"{a + 1}-{b}" for a, b in zip(edges[:-2], edges[1:-1])] + ["101-"]
    res["cycle"] = dict(n=len(gaps), median=med(gaps), q25=float(np.percentile(gaps, 25)),
                        q75=float(np.percentile(gaps, 75)), hist=dict(zip(labels, map(int, hist))))
    fig, ax = plt.subplots(figsize=(7, 3.2), dpi=110)
    ax.bar(labels, hist, color="#777777")
    ax.set_title("前の戻りから次の戻りまでの本数(5分足)", fontsize=11)
    ax.tick_params(axis="x", labelsize=8)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(PAGE / "ma_cycle.png")
    plt.close(fig)

    # 数字を変えた時の場面の数
    sens = {}
    for k, vals in (("wait", (1, 6, 12)), ("away", (0.5, 2.0)), ("ma_hi", (20, 75))):
        for v in vals:
            p = dict(P, **{k: v})
            xx = prepare(m, p) if k == "ma_hi" else x
            sc = [r for r in find(xx, p)[1] if r["room"]]
            sens[f"{k}={v}"] = dict(form=len(sc), page_ma=sum(r["page_ok_ma"] for r in sc))
    res["sensitivity"] = sens

    cols = ["time", "touch_time", "side", "entry", "ma_level", "stop_touch", "target", "dist100_stop_ma",
            "dist100_stop_touch", "dist100_target", "gap", "nth", "page_ok_ma", "page_ok_touch", "extra_m15", "extra_ma75"]
    with open(BUILD / "ma_counts.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(cols + ["decided_jst"])
        for r in with_room:
            w.writerow([round(r[k], 4) if isinstance(r[k], float) else r[k] for k in cols] + [str(jst(r["time"] + pd.Timedelta("5min")))])

    # 絵: k 番目ごとに 24 枚
    k = len(main_set) // 24
    picks = [main_set[a * k] for a in range(24)]
    junk = x.copy()
    res["pictures"] = []
    for n, r in enumerate(picks, 1):
        png = draw(x.iloc[: r["i"] + 1], r)
        # 後の足をでたらめに変えても同じ絵になること
        junk.iloc[r["i"] + 1:, :5] = 999.0
        assert draw(junk.iloc[: r["i"] + 1], r) == png
        junk.iloc[r["i"] + 1:, :5] = x.iloc[r["i"] + 1:, :5].values
        (PAGE / f"ma_{n:02d}.png").write_bytes(png)
        res["pictures"].append(dict(file=f"ma_{n:02d}.png", time=str(r["time"]), side=r["side"]))
    res["every_k"] = k

    # 切り落とし確認: 決めた時刻で元データを切り、最初から作り直して同じ場面が出ること
    s_index = shift(m.assign(pos=np.arange(len(m))).rename(columns={"pos": "Volume"}))
    trunc = []
    for r in [main_set[a * (len(main_set) // 6) + 7] for a in range(6)]:
        end = r["time"] + pd.Timedelta("5min")
        keep = s_index.Volume[s_index.index < end].to_numpy()
        cm = m.iloc[np.sort(keep)]
        cx = prepare(cm)
        sc = find(cx)[1]
        last = sc[-1]
        same = (last["time"] == r["time"] == cx.index[-1]) and all(
            last[a] == r[a] or abs(last[a] - r[a]) < 1e-9
            for a in ("side", "entry", "ma_level", "stop_touch", "target", "gap", "nth", "page_ok_ma", "page_ok_touch"))
        same = same and hashlib.sha1(draw(cx, last)).hexdigest() == hashlib.sha1(draw(x.iloc[: r["i"] + 1], r)).hexdigest()
        trunc.append(dict(time=str(r["time"]), same=bool(same), rows_cut=int(len(m) - len(cm))))
    res["truncation"] = trunc
    (BUILD / "ma_counts.json").write_text(json.dumps(res, ensure_ascii=False, indent=1))
    print(json.dumps({k: v for k, v in res.items() if k not in ("pictures",)} |
                     {"sets": {k: {a: b for a, b in v.items() if a != "months"} for k, v in res["sets"].items()}},
                     ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
