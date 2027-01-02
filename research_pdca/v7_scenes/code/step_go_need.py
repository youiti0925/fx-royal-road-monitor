"""実験。観測専用 / READY通知不可 / 売買未使用。手順 GO(1): 「1 年で元手 2 倍」に要る 1 回の平均と勝率。勝ち負けは読まない(主の場面の時刻・入る値段・損切り・利確だけ)。
決め:1 回に、その時の元手の f を賭ける(負け = −f、勝ち = +f × m。m = その場面の利確幅 ÷ 損切り幅)。複利。同時に持つ分の重なりは入れない。
  主の置き方:どの場面も「1 回の平均が同じ μ(損切り幅の何倍)」= 勝つ割合は場面ごとに (1+μ) ÷ (1+m)。遠い利確ほど勝ちにくい。
    (1 年の回数) × 平均[p·ln(1+f·m) + (1−p)·ln(1−f)] = ln 2 を解いて、必要な μ と、必要な勝率 = p の平均。
  別の置き方(参考):どの場面も同じ勝率。遠い利確の場面がただで得になるので、必要な勝率は低めに出る。
  値段がでたらめな時 = 平均[(損切り幅 − 買値と売値の差) ÷ (損切り幅 + 利確幅)]。差は入る値段に入っている。
python3 -B step_go_need.py [--絵]"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
import numpy as np
import pandas as pd

FOLDER = Path(__file__).resolve().parents[1]
ROOT = FOLDER.parents[1]
TAB = FOLDER / "tables"
PIC = ROOT / "docs/research/v7_scenes/step_go"
sys.path.insert(0, str(ROOT / "scripts"))
import picture_gate  # noqa: E402,F401  (絵は線を描かない数の図。利確が損切りの 2 倍に届く場面だけの表を使う)
START, END = pd.Timestamp("2022-02-11"), pd.Timestamp("2024-02-01")
YEARS = (END - START).days / 365.25
FRACTIONS = (0.005, 0.01, 0.02, 0.03)


def need_p(m, n_year, f):
    """-> 必要な勝率(1 を超える時は nan = 全部勝っても届かない)"""
    up = np.log1p(f * m).mean(); down = np.log1p(-f)
    p = (np.log(2) / n_year - down) / (up - down)
    return float(p) if p <= 1 else float("nan")


def need_mu(m, n_year, f):
    """-> (必要な 1 回の平均 μ, 必要な勝率)。勝つ割合が 1 を超える場面が出るなら nan。"""
    up, down = np.log1p(f * m), np.log1p(-f); q = 1 / (1 + m)
    k = (np.log(2) / n_year - down) / float((q * (up - down)).mean())      # k = 1 + μ
    return (float(k - 1), float(k * q.mean())) if k * q.max() <= 1 else (float("nan"), float("nan"))


def scenes():
    x = pd.read_csv(TAB / "step_dw7_main.csv.gz", comment="#", dtype=str); x = x[x["組_合わせ"] == "主"]
    spread = pd.read_csv(TAB / "step_ee_marks2.csv.gz", comment="#", dtype=str, usecols=["id", "差_pips"])
    x = x.merge(spread, on="id", how="left", validate="1:1")
    E, st, tp = (x[c].astype(float).to_numpy() for c in ("入る値段", "損切り", "利確"))
    w = 100 * np.abs(E - st); g = 100 * np.abs(tp - E); s = pd.to_numeric(x["差_pips"], errors="coerce").to_numpy(float)
    return pd.to_datetime(x["入る時刻_utc"]), w, g, np.where(np.isnan(s), np.nanmedian(s), s)


def table():
    t, w, g, s = scenes(); assert t.min() >= START and t.max() < END
    m = g / w; n = len(m); per_year = n / YEARS
    weekdays = len(pd.bdate_range(START, END - pd.Timedelta(days=1))); per_day = n / weekdays; per_week = n / ((END - START).days / 7)
    p0 = float(np.clip((w - s) / (w + g), 0, 1).mean())
    base = {"主の回数(全期間)": n, "1年の回数": round(per_year, 1), "1週の回数": round(per_week, 1), "1日の回数(平日)": round(per_day, 2),
            "所有者の回数:大きい波": "週1回でもよい(M202)/週3回(M200)", "所有者の回数:小さい波": "1日数回(M200)",
            "損切り幅_まん中pips": round(float(np.median(w)), 1), "利確幅_まん中pips": round(float(np.median(g)), 1),
            "利確÷損切り_まん中": round(float(np.median(m)), 2), "利確÷損切り_平均": round(float(m.mean()), 2),
            "でたらめな時の勝率": round(p0, 4), "でたらめな時の1回の平均": round(float(np.mean(np.clip((w - s) / (w + g), 0, 1) * (m + 1) - 1)), 4)}
    rows = []
    for f in FRACTIONS:
        mu, wr = need_mu(m, per_year, f); p = need_p(m, per_year, f)
        rows.append({"1回に賭ける割合": f, "必要な1回の平均_損切り幅の倍": round(mu, 4), "必要な勝率": round(wr, 4),
                     "別の置き方_同じ勝率の時の必要な勝率": round(p, 4), "別の置き方_その時の1回の平均": round(float((p * (m + 1) - 1).mean()), 4)} | base)
    return pd.DataFrame(rows), m, per_year


def picture(m, per_year, RANDOM):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams["font.family"] = "WenQuanYi Zen Hei"; plt.rcParams["axes.unicode_minus"] = False
    fs = np.linspace(0.0025, 0.03, 200); R = [need_mu(m, per_year, f)[0] for f in fs]
    ink, soft, grid, blue = "#0b0b0b", "#52514e", "#e4e3df", "#2a78d6"
    fig, ax = plt.subplots(figsize=(11, 7), dpi=100); fig.patch.set_facecolor("#fcfcfb"); ax.set_facecolor("#fcfcfb")
    ax.plot(100 * fs, R, color=blue, lw=2)
    for f in FRACTIONS:
        v, p = need_mu(m, per_year, f)
        ax.plot(100 * f, v, "o", ms=9, color=blue, mec="#fcfcfb", mew=2)
        ax.annotate(f"1 回 {100 * f:g}% 賭ける\n平均 {v:+.3f} 倍\n(勝率 {100 * p:.1f}%)", (100 * f, v), xytext=(8, 14), textcoords="offset points", fontsize=12, color=ink)
    ax.axhline(0, color=soft, lw=1); ax.text(3.12, 0.002, "ここ(0)より下は、お金が減る", ha="right", va="bottom", fontsize=11, color=soft)
    rand = float(np.mean(RANDOM)); ax.axhline(rand, color=soft, lw=1, ls="--"); ax.text(3.12, rand - 0.003, f"値段がでたらめに動く時の平均 {rand:+.3f}", ha="right", va="top", fontsize=11, color=soft)
    ax.set_xlim(0, 3.15); ax.set_ylim(min(-0.08, min(R) - 0.02), max(R) * 1.25)
    ax.set_xlabel("1 回に賭ける割合(その時の元手の何%)", fontsize=13, color=ink); ax.set_ylabel("必要な 1 回の平均(損切りまでの幅の何倍もうけるか)", fontsize=13, color=ink)
    ax.grid(color=grid, lw=0.8); ax.set_axisbelow(True); ax.tick_params(colors=soft, labelsize=11)
    for s in ("top", "right"): ax.spines[s].set_visible(False)
    ax.set_title(f"1 年で元手を 2 倍にするのに必要な成績(1 年に {per_year:.0f} 回入る場合)\n勝ち負けの結果は使っていない。回数と値段の幅だけで計算。", fontsize=15, color=ink, loc="left")
    fig.tight_layout(); PIC.mkdir(parents=True, exist_ok=True)
    out = PIC / "GO_NEED_01.png"; k = 2
    while out.exists(): out = PIC / f"GO_NEED_01_v{k}.png"; k += 1
    fig.savefig(out); print(out)


def main():
    o, m, per_year = table()
    if "--絵" in sys.argv: return picture(m, per_year, o["でたらめな時の1回の平均"].iat[0])
    o.insert(0, "組", "主(1,693)")
    o.to_csv(TAB / "step_go_need.csv", index=False, encoding="utf-8"); print(o.T.to_string())


if __name__ == "__main__":
    main()
