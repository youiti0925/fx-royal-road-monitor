"""実験。観測専用 / READY通知不可 / 売買未使用。手順HA の見本の絵(1枚1場面。上 = 時点P1まで、下 = 時点P2まで。時点より後は描かない)。時刻は日本時間。
絵の見本は、P1・P2 の両方がある主の場面から、買い・売り × 2022・2023 を 3 つずつ乱数で選ぶ。FINAL32.md の「最後の 20」は使わない。
python3 -B step_ha_pics.py 出す先のフォルダ 番号..(1〜12) [--版=_v2] / --pick"""
import importlib.util
import io
import re
import sys
from pathlib import Path
sys.dont_write_bytecode = True
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import numpy as np
import pandas as pd
from PIL import Image

CODE = Path(__file__).resolve().parent; HERE = CODE.parent; TAB = HERE / "tables"; ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from picture_gate import entry_label, headline      # noqa: E402
sp = importlib.util.spec_from_file_location("hab", CODE / "step_ha_build.py"); H = importlib.util.module_from_spec(sp); sp.loader.exec_module(H)
font_manager.fontManager.addfont("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf")
plt.rcParams.update({"font.family": "IPAGothic", "axes.unicode_minus": False, "font.size": 10})
SEED = 311
UNK = H.UNK


def pick(X, M):
    line = next(s for s in (HERE / "FINAL32.md").read_text(encoding="utf-8").splitlines() if "最後の 20" in s and "BL0137" in s)
    ex = set(re.findall(r"\b(?:X|R|BL)\d{4}\b", line)); assert len(ex) == 20, ex
    have = X[X["時点なし"] == ""].id.value_counts(); ok = set(have[have == 2].index)
    m = M[M.id.isin(ok) & ~M.id.str.replace("_cf", "").isin(ex)]
    rs = np.random.RandomState(SEED); got = []
    for y in ("2022", "2023"):
        for s in ("買い", "売り"):
            ids = sorted(m[(m["入る時刻_utc"].str[:4] == y) & (m["向き"] == s)].id); got += list(rs.choice(ids, 3, replace=False))
    return got


def jst(m, date=False):
    s = H.STAMP(m + 540)
    return f"{s[:10]} {s[11:16]}" if date else s[11:16]


def panel(ax, x, r, v, sg, E, S, G):
    T = H.MINS(r["入る時刻_utc"]); tau = H.MINS(v["時点_utc"])
    t = x["t"]; a = int(np.searchsorted(t, T - max(30, (tau - T) // 4))); b = int(np.searchsorted(t, tau))
    assert t[b - 1] <= tau - 1
    k = ("o", "h", "l", "c") if sg > 0 else ("ao", "ah", "al", "a")
    o_, h_, l_, c_ = (x[n][a:b] for n in k); tt = t[a:b]
    col = np.where(c_ >= o_, "#d33", "#25b")
    lw = max(.7, min(5.0, 520 / max(tau - tt[0], 1)))
    ax.vlines(tt, l_, h_, color=col, lw=max(.5, lw * .3))
    ax.vlines(tt, np.minimum(o_, c_), np.maximum(np.maximum(o_, c_), np.minimum(o_, c_) + .002), color=col, lw=lw)
    xl = (tt[0] - .17 * (tau - tt[0]), tau + .02 * (tau - tt[0])); ax.set_xlim(*xl)
    lo, hi = min(l_.min(), E, S, G), max(h_.max(), E, S, G); pad = (hi - lo) * .08; ax.set_ylim(lo - pad, hi + pad)
    for px, name, cc, ls in ((E, entry_label(sg, E, S, G), "#000", "-"), (S, "損切り", "#a0a", "--"), (G, "利確", "#080", "--")):
        ax.axhline(px, color=cc, lw=1, ls=ls)
        ax.text(xl[0], px, f" {name} {px:.3f}", color=cc, va="bottom", fontsize=10, bbox=dict(fc="white", ec="none", alpha=.75, pad=.3))
    ax.axvline(T, color="#000", lw=1, ls=":"); ax.text(T, hi + pad, f" 入る {jst(T)}", va="top", fontsize=9)
    ax.axvline(tau, color="#e80", lw=2)
    ax.text(tau, lo - pad, f"{v['時点の種類']} {jst(tau)} ", ha="right", va="bottom", fontsize=11, color="#b60")
    # 端の更新
    w = x["t"][int(np.searchsorted(t, T)):b]; cl = x["c" if sg > 0 else "a"][int(np.searchsorted(t, T)):b]
    edge = sg * E; up_t = []; up_p = []
    for m, c in zip(w, cl):
        if sg * c > edge + 1e-9: edge = sg * c; up_t.append(m); up_p.append(c)
    assert len(up_t) == int(v["記録_更新の回数"]), (r["id"], len(up_t))
    ax.plot(up_t, up_p, "o", ms=5, mfc="#fd0", mec="#000", mew=.7, ls="none", label="端の更新(終値が一番先へ出た足)", zorder=5)
    marks = np.array([T] + [m + 1 for m in up_t] + [tau]); g = np.diff(marks); j = int(np.argmax(g))
    assert g[j] == int(v["一番長い足踏み分"])
    if v["A4"] != UNK:
        ax.axvspan(marks[j], marks[j + 1], color="#999", alpha=.22, lw=0, label=f"灰色 = 一番長い足踏み({int(g[j])}分)")
    ax.legend(loc="lower left", bbox_to_anchor=(0, 1.0), fontsize=9, ncol=2, frameon=False, borderaxespad=.1)
    step = next(s for s in (1, 5, 10, 15, 30, 60, 120, 240, 480, 960, 1440) if (xl[1] - xl[0]) / s <= 11)
    ticks = [m for m in range(int(tt[0]), int(tau) + 1) if (m + 540) % step == 0]
    ax.set_xticks(ticks); ax.set_xticklabels([jst(m) for m in ticks], fontsize=9); ax.tick_params(labelsize=9)
    ax.ticklabel_format(axis="y", useOffset=False)


def words(v):
    why = {p.split(":", 1)[0]: p.split(":", 1)[1] for p in v["分からない理由"].split(" / ") if p}
    names = v["A2_付いてきた組"].replace("EURJPY", "ユーロ円").replace("GBPJPY", "ポンド円").replace("AUDJPY", "豪ドル円")

    def val(c, main, sub):
        return ("分からない", why.get(c, "")) if v[c] == UNK else (main(), sub())
    a1 = {"両方": "ドルも円も味方", "ドルだけ": "ドルだけ味方(円は逆)", "円だけ": "円だけ味方(ドルは逆)", "どちらも逆": "ドルも円も逆"}
    return [
        ("A1 直前15分のドル円の動きは誰の分か",) + val("A1", lambda: a1[v["A1"]], lambda: f"ドルの分 {float(v['A1_ドルの分pips']):+.1f} / 円の分 {float(v['A1_円の分pips']):+.1f} pips(+が入る向き)"),
        ("A2 最後の更新の前後に付いてきた円の組",) + val("A2", lambda: f"3つのうち {v['A2']}つ", lambda: f"付いた組: {names}"),
        ("A4 一番長い足踏みの割合",) + val("A4", lambda: f"{float(v['A4']):.2f}", lambda: f"入ってから {v['記録_時点までの分']}分のうち {v['一番長い足踏み分']}分。0=進み続けた 1=止まっていた"),
        ("A5 まっすぐ進んだか(正味÷歩いた距離)",) + val("A5", lambda: f"{float(v['A5']):+.2f}", lambda: f"直前{v['A5_見た分の長さ']}分。+1=まっすぐ入る向き、0=行き来"),
        ("A6 進む足1本は戻す足1本の何倍か",) + val("A6", lambda: f"{float(v['A6']):.2f}倍", lambda: f"進む足 {v['A6_進む本数']}本 / 戻す足 {v['A6_戻す本数']}本"),
    ]


def draw(x, n, i, X, M, out, ver):
    r = M.loc[i]; sg = 1 if r["向き"] == "買い" else -1; E, S, G = (float(r[c]) for c in ("入る値段", "損切り", "利確"))
    fig = plt.figure(figsize=(15, 10), dpi=90)
    head = headline(sg, E, S, G)
    fig.text(.05, .968, f"HA_{n:02d}  {i}  ドル円 {r['向き']}  入る {jst(H.MINS(r['入る時刻_utc']), True)}(日本時間)  足は{'Bid(売る値段)' if sg > 0 else 'Ask(買い戻す値段)'}の1分足", fontsize=14)
    fig.text(.05, .944, head, fontsize=12, color="#c00" if head.startswith("見送り") else "#222")
    for name, bottom, title in (("P1", .545, "P1 = もうけが初めて損切り幅の半分に届いた時まで"), ("P2", .06, "P2 = 端の更新が初めて止まった時まで")):
        v = dict(X.loc[(i, name)]); v["時点の種類"] = name
        ax = fig.add_axes([.055, bottom, .585, .32]); panel(ax, x, r, v, sg, E, S, G)
        top = bottom + .358
        fig.text(.05, top + .004, title, fontsize=12)
        y = top - .012
        fig.text(.665, y, f"{name} の時の値({jst(H.MINS(v['時点_utc']))})", fontsize=13, color="#b60"); y -= .036
        for label, main, sub in words(v):
            fig.text(.665, y, label, fontsize=10); y -= .024
            fig.text(.672, y, main, fontsize=14, color="#036"); y -= .018
            fig.text(.672, y, sub, fontsize=9, color="#444"); y -= .03
    buf = io.BytesIO(); fig.savefig(buf, format="png"); plt.close(fig)
    path = Path(out) / f"HA_{n:02d}{ver}.png"; assert not path.exists(), path
    Image.open(buf).convert("RGB").quantize(colors=96, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).save(path, optimize=True)
    assert path.stat().st_size < 300_000, path.stat().st_size
    print(path.name, i, path.stat().st_size)


def main():
    X = pd.read_csv(TAB / "step_ha_after.csv.gz", dtype=str, keep_default_na=False); M = H.scenes().set_index("id", drop=False)
    ids = pick(X, M)
    if sys.argv[1] == "--pick": print(ids); return
    ver = next((a.split("=", 1)[1] for a in sys.argv[2:] if a.startswith("--版=")), "")
    X = X.set_index(["id", "時点の種類"]); x = H.load_pair("USDJPY"); Path(sys.argv[1]).mkdir(parents=True, exist_ok=True)
    for n in (int(a) for a in sys.argv[2:] if not a.startswith("--")): draw(x, n, ids[n - 1], X, M, sys.argv[1], ver)


if __name__ == "__main__":
    main()
