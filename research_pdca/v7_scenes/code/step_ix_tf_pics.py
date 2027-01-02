"""実験。観測専用 / 売買未使用。手順IX(T・F)の絵。主から種 20270102 で 8 場面、1 枚 4 場面。入る前に閉じた 15 分足だけ。後の値動き・結果は描かない。
nice -n 19 python3 -B step_ix_tf_pics.py [名前の後ろ(例 _v2)]      (種の 8 場面)
nice -n 19 python3 -B step_ix_tf_pics.py fix 名前                 (直した列の例 4 場面: T3 の祝日・T6 の日銀・年末の休みの T8 と T9。IX_tf_名前.png)"""
import io
import random
import sys
from pathlib import Path
sys.dont_write_bytecode = True
CODE = Path(__file__).resolve().parent; sys.path.insert(0, str(CODE))
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.patches import Rectangle
from PIL import Image
import step_ix_tf as S

plt.rcParams["font.family"] = "IPAGothic"; plt.rcParams["axes.unicode_minus"] = False
OUT = S.ROOT / "docs/research/v7_scenes/step_ix"; NINE = pd.Timedelta("9h"); Q = pd.Timedelta("15min")
ZONE = (("東京", 9, 15, "#fff2b3"), ("欧州", 15, 21, "#d6e6ff"), ("米国", 21, 27, "#ffd9d9"))


def panel(ax, tx, x, o, m, W):
    T = pd.Timestamp(x["入る時刻_utc"][:16]); day = S.today_label(T); start = day - pd.Timedelta("2h") - (pd.Timedelta("2D") if day.dayofweek == 0 else pd.Timedelta(0))
    part = m[(m.index >= T - pd.Timedelta("4D")) & (m.index < T)]
    k = part.resample("15min").agg({"BidOpen": "first", "BidHigh": "max", "BidLow": "min", "BidClose": "last"}).dropna()
    k = k[k.index + Q <= T].tail(110)            # 足の無い時間は詰める
    pos = lambda t: float(k.index.searchsorted(t, "right") - 1) + min(max((t - k.index[max(k.index.searchsorted(t, "right") - 1, 0)]) / Q, 0), 1) - .5
    for i, (t, r) in enumerate(k.iterrows()):
        col = "#118833" if r.BidClose >= r.BidOpen else "#cc2222"
        ax.vlines(i, r.BidLow, r.BidHigh, color=col, lw=.8)
        ax.add_patch(Rectangle((i - .35, min(r.BidOpen, r.BidClose)), .7, max(abs(r.BidClose - r.BidOpen), .002), color=col))
        h = (t + NINE).hour
        for name, a, b, c in ZONE:
            if a <= h < b or a <= h + 24 < b: ax.axvspan(i - .5, i + .5, color=c, lw=0, zorder=0)
    ent, tp = float(x["入る値段"]), float(x["利確"]); n = len(k)
    ax.axhline(tp, color="#7a00cc", lw=1.4); ax.text(0, tp, f"利確 {tp}", color="#7a00cc", fontsize=9, va="bottom")
    ax.plot(n, ent, "*", ms=13, color="black"); ax.text(n + 1, ent, f"入る\n{ent}", fontsize=9, va="center")
    td = m[(m.index >= start) & (m.index < T)]
    if len(td):
        a = max(pos(start), -.5)
        for v, name in ((td.BidHigh.max(), "今日の高値"), (td.BidLow.min(), "今日の安値")):
            ax.hlines(v, a, n, color="#555555", ls="--", lw=1); ax.text(n + 1, v, name, fontsize=8, va="center", color="#555555")
    if start > k.index[0]: ax.axvline(pos(start), color="#555555", lw=1); ax.text(pos(start), .02, "今日の始まり(朝7時)", transform=ax.get_xaxis_transform(), fontsize=8, rotation=90, va="bottom")
    seen = {}
    for kind, name, a, *_ in W:
        if k.index[0] < a <= T: seen.setdefault(a, []).append(name)
    for a, names in seen.items():
        ax.axvline(pos(a), color="#e67300", lw=1.5); ax.text(pos(a), .98, "・".join(names), transform=ax.get_xaxis_transform(), fontsize=8, rotation=90, va="top", color="#a64d00")
    if o["F4_発表前"] != "":
        a = pd.Timestamp(o["F4_発表_utc"])
        ax.hlines(float(o["F4_発表前"]), pos(a), n, color="#e67300", lw=1, ls=":"); ax.text(n + 1, float(o["F4_発表前"]), "発表前", fontsize=8, color="#a64d00", va="center")
        ax.add_patch(Rectangle((pos(a), float(o["F4_30分の安値"])), pos(a + 2 * Q) - pos(a), float(o["F4_30分の高値"]) - float(o["F4_30分の安値"]), fill=False, ec="#e67300", lw=1.5))
    step = max(n // 8, 1); ax.set_xticks(range(0, n, step)); ax.set_xticklabels([f"{k.index[i] + NINE:%m/%d %H:%M}" for i in range(0, n, step)], fontsize=8)
    ax.set_xlim(-1, n + 10); ax.tick_params(axis="y", labelsize=8)
    ax.set_title(f"{x['id']}  {x['向き']}  入る時刻 {T + NINE:%Y-%m-%d %H:%M}(日本時間)  15分足(入る前だけ。背景 黄=東京 青=欧州 赤=米国)", fontsize=10, loc="left")
    f = lambda v, u="": "空" if v == "" else f"{v}{u}"
    lines = [f"T1 入った時間帯: {o['T1']}", f"T2 曜日: {o['T2']}",
             f"T3 ゴトー日の朝: {o['T3']}" + (f"(元の日 {o['T3_元の日']})" if o["T3_元の日"] else "(ゴトー日でない)"),
             f"T4 月末とロンドン値決め: {o['T4']}(月末 {o['T4_月末の営業日']}・16時±60分 {o['T4_ロンドン16時の前後60分']}、ロンドン {o['T4_ロンドン時刻']})",
             f"T5 祝日・年末年始: {o['T5']} {o['T5_中身']}",
             f"T6 次の指標が6時間以内: {o['T6']}(次 {o['T6_次の指標']} まで {o['T6_次まで時間']}h)", f"     前 {o['T6_前の指標']} から {o['T6_前から時間']}h",
             f"T7 週末まで: {o['T7']} 時間", f"T8 利確までの道 ÷ ふだん4時間の幅: {f(o['T8'])} {o['T8_理由']}", f"     利確 {o['T8_利確pips']}p / ふだん {o['T8_ふだんの幅pips']}p",
             f"T9 利確に着いた時の今日の幅 ÷ 日足ATR14: {f(o['T9'])} {o['T9_理由']}", f"     今の幅/ATR {o['T9_今の幅/ATR']}  日足ATR14 {o['T9_日足ATR14pips']}p",
             f"F1 予想より強い・弱いの向き: {o['F1']}", f"     {o['F1_指標']} {o['F1_予想との向き']}",
             f"F2 指標の後30分の向き: {o['F2']}", f"     {o['F2_指標']} {f(o['F2_30分の動きpips'], 'p')}",
             f"F3 米10年金利の向き(K01の金利): {o['F3']}({o['F3_K01_金利']})", f"F4 指標の後の動きの型: {o['F4']} {o['F4_指標']}"]
    tx.axis("off"); tx.text(0, 1, "\n".join(lines), va="top", fontsize=10.5, linespacing=1.35)


def main():
    suffix = sys.argv[1] if len(sys.argv) > 1 else ""
    HOL = S.holidays(); Mn, rate = S.inputs(); W, sur = S.news()
    parts = []
    for y in (2022, 2023, 2024):
        for ch in pd.read_csv(S.ROOT / f"data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz", usecols=["DateTime", "BidOpen", "BidHigh", "BidLow", "BidClose"], chunksize=20000):
            t = pd.to_datetime(ch.DateTime, format="%m/%d/%Y %H:%M:%S.%f"); keep = (t < S.END).values
            z = ch.loc[keep].drop(columns="DateTime"); z.index = t[keep].values; parts.append(z)
            if not keep.all(): break
    m = pd.concat(parts).sort_index(); m = m[~m.index.duplicated()]; B = S.Bars(m)
    rows = random.Random(20270102).sample(Mn.to_dict("records"), 8); OUT.mkdir(parents=True, exist_ok=True)
    names = [f"IX_tf_{page + 1:02d}{suffix}" for page in range(2)]
    if suffix == "fix":
        by = {x["id"]: x for x in Mn.to_dict("records")}
        rows = [by[i] for i in ("X0878", "X1527", "R1867", "R2309")]; names = [f"IX_tf_{sys.argv[2]}"]
    for page, nm in enumerate(names):
        f = OUT / f"{nm}.png"; assert not f.exists(), f
        fig, ax = plt.subplots(4, 2, figsize=(15, 17), dpi=90, gridspec_kw=dict(width_ratios=[1.75, 1]))
        for j, x in enumerate(rows[4 * page:4 * page + 4]):
            o = S.row(x, S.Bars(m[(m.index < pd.Timestamp(x["入る時刻_utc"][:16]))]), HOL, W, sur, rate)   # 値は入る前の足だけから
            panel(ax[j, 0], ax[j, 1], x, o, m, W)
        fig.suptitle(f"手順IX 担当 T・F の列の絵 {page + 1}/{len(names)}(実験。{'直した列の例' if suffix == 'fix' else '主から種 20270102 で選んだ 8 場面'}。結果は描いていない)", fontsize=12)
        fig.tight_layout(rect=(0, 0, 1, .98)); b = io.BytesIO(); fig.savefig(b, format="png"); plt.close(fig)
        Image.open(b).convert("RGB").quantize(128).save(f, optimize=True); print(f, f.stat().st_size)


main()
