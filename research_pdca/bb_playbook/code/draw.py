"""実験。観測専用 / READY通知不可 / 売買未使用。
合図 1 回 = 絵 1 枚(左:60 分足の環境、右:5 分足の平均足)。
  python -B draw.py x          出方の点検 X01-X12(出た足の 10 本後まで描く。合計は出さない)
  python -B draw.py l 開始 終了  入り口だけの絵 L…(合図の足より後は描かない)
  python -B draw.py sheets     L の 6 枚まとめ
  python -B draw.py lo M5H1|M1M15|M1M5   4 回目:4 つそろった合図の入り口だけの絵(組ごと)
  python -B draw.py table4     look_set_4.csv"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import matplotlib                                           # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt                              # noqa: E402
from PIL import Image                                        # noqa: E402
from exits import load_m1, simulate                         # noqa: E402
from signals import (PAIRS, NOTE, HERE, TABLES, REGIME_JA, JST, load, context, pd, np)   # noqa: E402

OUT = HERE.parent.parent / "docs" / "research" / "bb_playbook"
plt.rcParams["font.family"] = "IPAGothic"
PINK, BEIGE, NAVY = "#ff3d9a", "#c9a063", "#1f4fa8"
NAMES = {"T1": "戦術① レンジ・リバーサル", "T2": "戦術② トレンド・プルバック", "T3": "戦術③ 5EMA クロス"}
TRIG = {"heikin_flip": "平均足の色反転", "ema_cross": "5EMAが中心線を抜けた", "both": "色反転と5EMA(同じ足)"}
DIR_JA = {"up": "上向き", "down": "下向き", "flat": "横ばい"}


def every_nth(z, n):
    step = len(z) // n if n else 0
    return [z.iloc[step // 2 + j * step] for j in range(n)]


def earlier_ids(s3):
    """1 回目・2 回目の絵にした合図(戦術・側・時刻)。同じ選び方をもう一度たどる。"""
    used = set()
    for name, count, tacs in (("signals.csv", 2, ("T1", "T2")), ("signals_2.csv", 3, ("T1", "T2"))):
        s = pd.read_csv(TABLES / name, comment="#", parse_dates=["signal_utc"])
        for tac in tacs:
            for side in ("buy", "sell"):
                z = s[(s.tactic == tac) & (s.side == side)].sort_values("signal_utc")
                ok = z[z.all_steps == "○"]
                got = every_nth(ok, min(count, len(ok)))
                rest = z[z.all_steps != "○"]
                got += every_nth(rest, min(count - len(got), len(rest)))
                used |= {(r.tactic, r.side, r.signal_utc) for r in got}
    return used


def pick_exit(s):
    """全部の合図を時刻順に並べ、前の絵の分を除いて等間隔に 6 回ずつ。"""
    used = earlier_ids(s)
    out = []
    for tac in ("T1", "T2"):
        z = s[s.tactic == tac].sort_values(["signal_utc", "side"])
        z = z[[(r.tactic, r.side, r.signal_utc) not in used for r in z.itertuples()]]
        out += every_nth(z, 6)
    return out


def candles(ax, i, o, h, l, c, up, down):
    col = np.where(c >= o, up, down)
    ax.vlines(i, l, h, colors=col, lw=1, zorder=3)
    ax.bar(i, np.maximum(np.abs(c - o), .0015), bottom=np.minimum(o, c), width=.65, color=col, zorder=3)


def bands(ax, i, x, a, z, ema=False):
    ax.fill_between(i, x["l2"][a:z], x["u2"][a:z], color="#d6e6ff", alpha=.45, lw=0)
    ax.plot(i, x["sma"][a:z], color=PINK, lw=2.2, zorder=2)
    for n in ("u2", "l2"):
        ax.plot(i, x[n][a:z], color=NAVY, lw=1.5, zorder=2)
    for n in ("u3", "l3"):
        ax.plot(i, x[n][a:z], color=NAVY, lw=1.3, ls="--", zorder=2)
    if ema:
        ax.plot(i, x["ema"][a:z], color=BEIGE, lw=2.2, zorder=4)


def checklist(r):
    buy = r.side == "buy"
    sign2 = "-2σ" if buy else "+2σ"
    used = "" if r.tactic == "T1" else "  (戦術②では判定に使わない)"
    out = [f"P02 5分足の中心線の傾き {r.slope:+.2f}", f"P03 環境:{REGIME_JA[r.regime]}",
           "  直近21本の線の動き÷今の幅", *([used] if used else []), f"  +2σ {r.flat_u2:.2f}  中心 {r.flat_mid:.2f}  -2σ {r.flat_l2:.2f}",
           f"  3本とも0.25以下 {r.flat_ok} / 上下に往復 {r.both_sides}", f"  バンド幅 {r.band_width_pips:.1f}pips",
           f"P04 環境と手法の組 {r.P04_ok}"]
    if r.tactic == "T1":
        out += [f"P05 線が平行 {r.flat_ok}", f"P06 {sign2}到達→{'安値を割らず' if buy else '高値を超えず'} ○",
                f"P07 目標:中心 / {'+' if buy else '-'}2σ(下の P17)", "P08 急拡大で撤退 (出方は今回描かない)"]
    else:
        out += [f"P09 急{'落' if buy else '騰'}の前は{'上' if buy else '下'}向き拡散 ○", f"  合図の時の傾きが{'上' if buy else '下'}向き {r.trend_alive}(記録)",
                f"P10 {'-3σ' if buy else '+3σ'} 付近まで到達 ○", f"P11 反発→{sign2}で{'安値切り上げ' if buy else '高値切り下げ'} ○"]
    out += ["P13 引き金:" + TRIG[r.trigger],
            f"P14 60分足:{DIR_JA[r.ctx_dir]}(傾き {r.ctx_slope:+.2f}) {r.B11_ok}",
            f"  60分足の現在地 {r.ctx_pos_sigma:+.1f}σ",
            f"P15 損切り:直近{'安値の下' if buy else '高値の上'} {r.stop_pips:.1f}pips",
            *([f"  遠い(2σ幅 {r.band_width_pips / 2:.1f}pips より大きい)○"] if r.stop_far == "○" else []),
            f"P16 利確:中心 {r.center_pips:+.1f} / 2σ {r.band2_pips:+.1f}",
            f"P17 損益比2以上:中心 {r.P17_center}({r.rr_center:.2f})", f"                2σ {r.P17_2sigma}({r.rr_2sigma:.2f})",
            f"P18 ①上の足{r.step1} ②環境{r.step2}", f"      ③値幅{r.step3} ④合図{r.step4}",
            "", f"4つそろう:{r.all_steps}", f"発表±60分:{r.release_types if r.release_60m == '○' else 'なし'}",
            f"スプレッド {r.spread_pips:.1f}pips"]
    return out


REASON = {"stop": "損切り", "stop_gap": "損切り(窓・始値)", "target": "利確の線", "target_open": "利確の線(始値)",
          "target_at_entry": "入った時に線の先(始値)", "expansion": "急拡大の撤退", "before_gap": "週末・空きの前", "data_end": "データの終わり"}


def short_text(r, ex_name, ctx_name):
    """入り口の絵の字:× の項目と、主な数字だけ。"""
    bad = []
    if r.P04_ok == "×": bad.append("P04 環境と手法の組 ×")
    if r.tactic == "T1" and r.flat_ok == "×": bad.append("P05 線が平行 ×")
    if r.B11_ok == "×": bad.append(f"P14 {ctx_name}が逆向き ×")
    if r.P17_center == "×": bad.append("P17 中心線まで 2倍 ×")
    if r.P17_2sigma == "×": bad.append("P17 反対の2σまで 2倍 ×")
    steps = [n for n, v in (("①上の足", r.step1), ("②環境", r.step2), ("③値幅", r.step3), ("④合図", r.step4)) if v == "×"]
    if steps: bad.append("P18 " + " ".join(steps) + " ×")
    if r.both_sides == "×": bad.append("(記録)上下に往復 ×")
    if r.tactic == "T2" and r.trend_alive == "×": bad.append("(記録)合図の時の傾きが流れ ×")
    warn = [t for f, t in ((r.stop_far, "損切りが2σ幅より遠い"), (r.after_gap, "窓・空きの後60分以内"),
                           (r.release_60m, f"発表±60分 {r.release_types}")) if f == "○"]
    return ["× の項目", *(bad or ["なし"]), "", *(["注意", *warn, ""] if warn else []), "数字",
            f"引き金:{TRIG[r.trigger]}", f"環境:{REGIME_JA[r.regime]}", f"中心線の傾き {r.slope:+.2f}",
            f"線の動き +2σ {r.flat_u2:.2f}", f"  中心 {r.flat_mid:.2f} / -2σ {r.flat_l2:.2f}",
            f"バンド幅 {r.band_width_pips:.1f}pips", f"{ctx_name} {DIR_JA[r.ctx_dir]} {r.ctx_slope:+.2f}", f"  現在地 {r.ctx_pos_sigma:+.1f}σ",
            f"損切り {r.stop_pips:.1f}pips", f"中心線まで {r.center_pips:+.1f}({r.rr_center:.2f}倍)",
            f"2σまで {r.band2_pips:+.1f}({r.rr_2sigma:.2f}倍)", f"スプレッド {r.spread_pips:.1f}pips",
            *(["", "5 回目の記録", f"centre_against {r.centre_against}", f"width_stable {r.width_stable}({r.width_ratio:.2f}倍)",
               f"walk {r.walk}本/10本"] if hasattr(r, "width_stable") else []),
            *(["", "6 回目の記録", f"centre_range {r.centre_range:.2f}",
               f"{'③ の足' if r.tactic == 'T2' else '直近の安値/高値'}は {r.third_bars_ago} 本前",
               f"stop_vs_spread {r.stop_vs_spread:.1f}倍", f"sustained_against {r.sustained_against}"] if hasattr(r, "centre_range") else [])]


def draw(b, h, x, y, r, name, note, exits=None, compact=False, pair="M5H1"):
    ex_name, ctx_name = (f"{m}分足" for m in PAIRS[pair])
    buy = r.side == "buy"
    sg = 1 if buy else -1
    k = int(r.k)
    fig = plt.figure(figsize=(19.2, 10.8), dpi=100)
    left = fig.add_axes([.035, .065, .235, .81])
    ax = fig.add_axes([.305, .065, .49, .81])
    head = f"{name}  出方の点検(成績ではない)  ドル円" if exits else f"{name}  ドル円"
    fig.text(.01, .975, f"{head} {NAMES[r.tactic]}  {'買い' if buy else '売り'}  合図 {r.signal_jst:%Y-%m-%d %H:%M} の{ex_name}(日本時間)"
             f"  4つそろう {r.all_steps}{note}", fontsize=18, va="center")
    fig.text(.01, .942, NOTE + ("。出方の決まりが正しく動くかを見る絵。合計は出していない。" if exits else "。結果(勝ち負け)は計算していない・描いていない。"), fontsize=12, color="#8b0000", va="center")
    # 左:確定した 60 分足だけ
    j = int(h.index[h.t == r.ctx_bar_utc][0])
    a = j - 79
    i = np.arange(80)
    bands(left, i, y, a, j + 1)
    candles(left, i, *(h[n].values[a:j + 1] for n in "ohlc"), "#1a9850", "#d73027")
    left.axhline(r.close, color="black", lw=.9, ls=":")
    left.text(1, r.close, "合図の時の値段", fontsize=11, va="bottom", bbox=dict(fc="white", ec="none", pad=0, alpha=.8))
    left.set_title(f"{ctx_name}(環境)  中心線 {DIR_JA[r.ctx_dir]}\n実線=±2σ 点線=±3σ 桃=21本平均", fontsize=13)
    ticks = [0, 27, 53, 79]
    left.set_xticks(ticks, [f"{h.t.iat[a + t] + JST:%m/%d\n%H:%M}" for t in ticks], fontsize=10)
    # 右:5 分足の平均足。合図の足で終わり
    start = min(k - 99, max(int(r.dip_i) - 10 if r.dip_i >= 0 else k, k - 110))
    xi = [int(np.searchsorted(b.t.values, np.datetime64(e["exit_utc"]), side="right")) - 1 for e in exits or []]
    end = min(len(b) - 1, max(xi) + 10) if exits else k
    ek, n = k - start, end - start + 1
    i = np.arange(n)
    bands(ax, i, x, start, end + 1, ema=True)
    ax.vlines(i, b.l.values[start:end + 1], b.h.values[start:end + 1], color="#999999", lw=.7, zorder=2.5)
    ho, hc = x["ha_o"][start:end + 1], x["ha_c"][start:end + 1]
    hh = np.maximum.reduce([b.h.values[start:end + 1], ho, hc])
    hl = np.minimum.reduce([b.l.values[start:end + 1], ho, hc])
    col = np.where(hc > ho, "#2b6fe0", "#e0453a")
    ax.bar(i, np.maximum(np.abs(hc - ho), .0015), bottom=np.minimum(ho, hc), width=.65, color=col, zorder=3)
    ax.set_title(f"{ex_name}(平均足:青=上げ 赤=下げ。灰の細線=本当の高値安値)  実線=±2σ 点線=±3σ 桃=21本平均 茶=5EMA", fontsize=13)
    vals = [hl.min(), hh.max(), r.stop, r.target_2sigma, r.entry, x["l3"][start:end + 1].min(), x["u3"][start:end + 1].max(),
            *[e["exit"] for e in exits or []]]
    lo, hi = min(vals), max(vals)
    pad = (hi - lo) * .07
    ax.set_ylim(lo - pad * (3 if buy else 2), hi + pad * (2 if buy else 3))
    ax.set_xlim(-1, n + max(46, int(.45 * n)))
    ax.axvline(n - .5, color="gray", lw=1, ls=":")
    if exits:
        ax.axvline(ek + .5, color="black", lw=.8, ls=":")
    ax.text(n + .3, .995, "ここより後は描いていない", transform=ax.get_xaxis_transform(), va="top", fontsize=11, color="gray")
    ticks = list(range(n - 1, -1, -max(24, n // 8)))[::-1]
    ax.set_xticks(ticks, [f"{b.t.iat[start + t] + JST:%H:%M}" for t in ticks], fontsize=10)
    real = b.l.values if buy else b.h.values
    trig = {"heikin_flip": "色の反転(合図)", "ema_cross": "5EMAが抜けた(合図)", "both": "色反転+5EMA(合図)"}[r.trigger]
    if r.tactic == "T1":
        marks = [(int(r.touch_i), f"① {'-2σ' if buy else '+2σ'}に到達"), (int(r.low_i), f"② 直近{'安値' if buy else '高値'}"), (k, "③ " + trig)]
    else:
        marks = [(int(r.dip_i), f"① {'-3σ' if buy else '+3σ'}付近まで"), (int(r.bounce_i), "② 反発"),
                 (int(r.low_i), f"③ {'安値切り上げ' if buy else '高値切り下げ'}({'-' if buy else '+'}2σ)"), (k, "④ " + trig)]
    w0 = k - 20 - start
    ax.axvspan(w0 - .5, ek + .5, color="#ffd54a", alpha=.18, lw=0, zorder=0)
    ax.set_title(ax.get_title() + f"\n黄色=線が平らかを見る21本:線の動き÷今の幅 +2σ {r.flat_u2:.2f} / 中心 {r.flat_mid:.2f} / -2σ {r.flat_l2:.2f}", fontsize=12)
    xs = np.linspace(.14, .70, len(marks)) * (min(1, (ek + 20) / ax.get_xlim()[1] / .66) if exits else 1)
    yy = .045 if buy else .955
    for m, (bar, text) in enumerate(sorted(marks)):
        if bar < start:
            continue
        ax.annotate(text, (bar - start, real[bar]), xytext=(xs[m], yy + (0 if m % 2 == 0 else .055 * sg)), textcoords="axes fraction",
                    ha="center", va="center", fontsize=13, zorder=9, bbox=dict(fc="white", ec="black", pad=2),
                    arrowprops=dict(arrowstyle="->", color="black", lw=1))
    ax.plot(int(r.low_i) - start, r.swing, "o", ms=11, mfc="none", mec="black", mew=1.8, zorder=6)
    ax.plot(ek + 1, r.entry, "*", ms=22, color="gold", mec="black", zorder=8)
    if exits:
        labels = [(r.entry, f"★入る {r.entry:.3f}", "black", ek + 1), (r.stop, f"損切りの線 {r.stop:.3f}", "#8b0000", ek + 1)]
        ax.hlines(r.stop, ek + 1, max(xi) - start + 1, colors="#8b0000", lw=1.8, ls="--", zorder=5)
        ax.hlines(r.entry, ek + 1, max(xi) - start + 1, colors="black", lw=.8, ls=":", zorder=5)
        for e, bar, color in zip(exits, xi, ("#c2185b", "#006400")):
            ax.plot(bar - start, e["exit"], "X", ms=15 if e["variant"] == "C" else 11, color=color, mec="white", zorder=9)
            what = "中心線" if e["variant"] == "C" else f"{'+' if buy else '-'}2σ"
            labels.append((e["exit"], f"×印 {e['variant']} {what}の形\n理由:{REASON[e['reason']]}\n出た値段 {e['exit']:.3f}\n利確の線 {e['line']:.3f}\n"
                           f"{e['pips']:+.1f}pips\n(追加費用なし {e['pips_no_extra']:+.1f})", color, bar - start))
    else:
        labels = [(r.entry, f"★入る {r.entry:.3f}(次の足の始値)", "black", ek + 1),
                  (r.stop, f"損切り {r.stop:.3f}\n{r.stop_pips:.1f} pips", "#8b0000", n + 2),
                  (r.target_center, f"利確1 中心線 {r.target_center:.3f}\n{r.center_pips:+.1f} pips  損益比 {r.rr_center:.2f} {r.P17_center}", "#c2185b", n + 2),
                  (r.target_2sigma, f"利確2 {'+' if buy else '-'}2σ {r.target_2sigma:.3f}\n{r.band2_pips:+.1f} pips  損益比 {r.rr_2sigma:.2f} {r.P17_2sigma}", "#006400", n + 2)]
        for val, _, color, _ in labels[1:]:
            ax.hlines(val, n - 14, n + 2, colors=color, lw=2, ls="--", zorder=5)
    labels.sort(key=lambda t: t[0])
    y0, y1 = ax.get_ylim()
    gap = (y1 - y0) * (.135 if exits else .072)
    pos = []
    for val, *_ in labels:
        pos.append(max(val, pos[-1] + gap) if pos else val)
    shift = max(0, pos[-1] - (y1 - gap))
    pos = [p - shift for p in pos]
    tx = n + max(4, .03 * n)
    for p, (val, text, color, at) in zip(pos, labels):
        ax.annotate(text, (at, val), xytext=(tx, p), textcoords="data", fontsize=11.5, color=color, va="center",
                    arrowprops=dict(arrowstyle="-", color=color, lw=.8), bbox=dict(fc="white", ec=color, pad=2), zorder=8)
    fig.text(.805, .895, "主な所" if compact or exits else "資料の項目(○/×)", fontsize=15, va="top")
    fig.text(.805, .862, "\n".join(short_text(r, ex_name, ctx_name) if compact or exits else checklist(r)), fontsize=11.5 if hasattr(r, "centre_range") else 12.5, va="top", linespacing=1.45 if hasattr(r, "centre_range") else 1.55)
    fig.savefig(OUT / f"{name}.png")
    plt.close(fig)


def sheet(names, out):
    ims = [Image.open(OUT / f"{n}.png").convert("RGB").resize((900, 506), Image.LANCZOS) for n in names]
    im = Image.new("RGB", (1800, 30 + 506 * 3), "white")
    for i, p in enumerate(ims):
        im.paste(p, ((i % 2) * 900, 30 + (i // 2) * 506))
    fig = plt.figure(figsize=(18, .3), dpi=100)
    fig.text(.005, .5, NOTE, fontsize=13, va="center")
    fig.canvas.draw()
    im.paste(Image.frombytes("RGBA", fig.canvas.get_width_height(), bytes(fig.canvas.buffer_rgba())).convert("RGB"), (0, 0))
    plt.close(fig)
    im.save(OUT / f"{out}.png")


PREFIX = {"M5H1": "LO_", "M1M15": "LM15_", "M1M5": "LM5_"}


def look4(pair):
    """4 つそろった合図だけ。M5/H1 は全部、1 分の 2 組は N=回数÷24 で等間隔に 24 回(B38)。"""
    s = pd.read_csv(TABLES / f"signals_4_{pair}.csv", comment="#", parse_dates=["signal_utc", "signal_jst", "entry_utc", "ctx_bar_utc"])
    s["release_types"] = s.release_types.fillna("")
    ok = s[s.all_steps == "○"].sort_values(["signal_utc", "tactic", "side"]).reset_index(drop=True)
    step = 1.0
    if pair != "M5H1" and len(ok) > 24:
        step = len(ok) / 24
        ok = ok.iloc[[int(step / 2 + j * step) for j in range(24)]].reset_index(drop=True)
    ok["picture"] = [f"{PREFIX[pair]}{i + 1:03d}" for i in range(len(ok))]
    stem = "contact_" + PREFIX[pair].rstrip("_").lower()
    ok["sheet"] = [f"{stem}_{i // 6 + 1:02d}" for i in range(len(ok))]
    return ok, step


def main3(mode, lo=0, hi=0):
    """3 回目の絵(signals_3.csv)。"""
    s = pd.read_csv(TABLES / "signals_3.csv", comment="#", parse_dates=["signal_utc", "signal_jst", "entry_utc", "h1_bar_utc"])
    s["release_types"] = s.release_types.fillna("")
    s = s.rename(columns=lambda c: c.replace("h1_", "ctx_"))
    look = s.sort_values(["signal_utc", "tactic", "side"]).reset_index(drop=True)
    look["picture"] = [f"L{i + 1:03d}" for i in range(len(look))]
    if mode == "sheets":
        for j in range(0, len(look), 6):
            sheet(list(look.picture[j:j + 6]), f"contact_l_{j // 6 + 1:02d}")
        with open(TABLES / "look_set.csv", "w", encoding="utf-8") as f:
            f.write(f"# {NOTE}\n")
            look[["picture", "id", "tactic", "side", "signal_jst", "all_steps", "after_gap"]].assign(
                sheet=[f"contact_l_{i // 6 + 1:02d}" for i in range(len(look))]).to_csv(f, index=False)
        print("pictures", len(look), "sheets", (len(look) + 5) // 6)
        return
    b, h, x, y, _ = context(load())
    if mode == "l":
        for r in look.iloc[lo:hi].itertuples():
            draw(b, h, x, y, r, r.picture, "", compact=True)
            path = OUT / f"{r.picture}.png"
            Image.open(path).convert("RGB").quantize(256, dither=Image.Dither.NONE).save(path, optimize=True)
        return
    m1 = load_m1()
    m5 = dict(t=b.t.values, sma=x["sma"], u2=x["u2"], l2=x["l2"], sd=x["sd"])
    names, rows = [], []
    for n, r in enumerate(pick_exit(s), 1):
        name, k = f"X{n:02d}", int(r.k)
        assert b.t.iat[k] == r.signal_utc
        ex = [simulate(m1, m5, r.side, r.tactic, k, r.entry_utc, r.entry, r.stop, v) for v in ("C", "W")]
        draw(b, h, x, y, r, name, "", exits=ex)
        names.append(name)
        rows += [dict(picture=name, id=r.id, tactic=r.tactic, side=r.side, signal_jst=r.signal_jst, **{c: e[c] for c in ("variant", "exit_utc", "exit", "reason", "line")}) for e in ex]
        print(name, r.id, r.side, r.signal_jst, [e["reason"] for e in ex])
    with open(TABLES / "exit_check.csv", "w", encoding="utf-8") as f:
        f.write(f"# {NOTE}。出方の点検(成績ではない)。pips と合計は保存しない。\n")
        pd.DataFrame(rows).to_csv(f, index=False, float_format="%.6f")
    sheet(names[:6], "contact_x_01")
    sheet(names[6:], "contact_x_02")


def main(mode, *args):
    OUT.mkdir(parents=True, exist_ok=True)
    if mode in ("x", "l", "sheets"):
        return main3(mode, *map(int, args))
    if mode == "lo":
        pair = args[0]
        ok, step = look4(pair)
        b, h, x, y, _ = context(load(), pair)
        for r in ok.itertuples():
            assert b.t.iat[int(r.k)] == r.signal_utc
            draw(b, h, x, y, r, r.picture, "", compact=True, pair=pair)
            path = OUT / f"{r.picture}.png"
            Image.open(path).convert("RGB").quantize(256, dither=Image.Dither.NONE).save(path, optimize=True)
        for name, g in ok.groupby("sheet"):
            sheet(list(g.picture), name)
        print(pair, "pictures", len(ok), "N", round(step, 3), "sheets", ok.sheet.nunique())
        return
    if mode == "table4":
        t = pd.concat([look4(p)[0].assign(pair=p, every_nth=look4(p)[1]) for p in PAIRS])
        with open(TABLES / "look_set_4.csv", "w", encoding="utf-8") as f:
            f.write(f"# {NOTE}\n")
            t[["picture", "pair", "id", "tactic", "side", "signal_jst", "all_steps", "after_gap", "every_nth", "sheet"]].to_csv(f, index=False)
        print(len(t))
        return
    raise SystemExit("mode: x / l 開始 終了 / sheets / lo 組 / table4")


if __name__ == "__main__":
    main(*sys.argv[1:])
