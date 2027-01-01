"""手順RC3: 比べる形 s6h(PREREG_ROYAL1.md の s6h の行)。入る所・利確・時刻は主のまま。
損切り = 主と同じ目印の端(主の損切りから 1pip 戻した値)の、5分足ATR(入る時刻までに閉じた最後の足)×0.5 外。0.5倍が 1pip より狭ければ 1pip。
2倍に届かない行は「2倍以上」×(消さない)。勝ち負けは読まない。
python -B step_rc3_s6h.py build | hand | pics"""
import gzip
import importlib.util
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent.parent
TAB, ROOT = HERE / "tables", HERE.parents[1]
OUT = TAB / "step_rc3_s6h.csv.gz"


def _load(n, f):
    s = importlib.util.spec_from_file_location(n, f); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


def rd(p): return pd.read_csv(p, comment="#", dtype=str, keep_default_na=False)


def atr5(d, T):
    i = d.n_at("M5", T) - 1; assert d.end["M5"][i] <= T
    return float(d.X["atr"]["M5"][i - d.off.get("M5", 0)])


def price(sg, main_stop, atr):
    base = main_stop + sg * .01
    return round(base - sg * max(.5 * atr, .01), 3)


def build():
    EI = _load("s6hei", HERE / "code/step_ei.py"); m1, c, d = EI.A.load(); assert str(m1.t.max()) < "2024-02-01"
    M = rd(TAB / "step_dw7_main.csv.gz"); M = M[M.組_合わせ == "主"]; out = []; floor = 0
    for r in M.itertuples(index=False):
        sg = 1 if r.向き == "買い" else -1; T = np.datetime64(r.入る時刻_utc, "ns"); E, s0, tp = float(r.入る値段), float(r.損切り), float(r.利確)
        a = atr5(d, T); floor += .5 * a < .01; st = price(sg, s0, a)
        assert sg * (E - st) > 0 and sg * (s0 - st) > -5e-4, r.id
        out.append(dict(id=r.id, 形="s6h", 向き=r.向き, 入る時刻_utc=r.入る時刻_utc[:16], 入る値段=E, 損切り=st, 利確=tp,
                        **{"2倍以上": "○" if EI.ratio(sg, E, st, tp)[1] else "×"}, 主と違う所="損切り" if abs(st - s0) > 5e-4 else "", 作れない理由="", s5の直し前の損切り=""))
    X = pd.DataFrame(out)
    with gzip.GzipFile(OUT, "wb", mtime=0) as f:
        f.write(("# 実験。観測専用 / 売買未使用。手順RC3: 比べる形 s6h の値段(主の行)。勝ち負けは無い。作り方 code/step_rc3_s6h.py。\n" + X.to_csv(index=False)).encode())
    m2 = np.array([EI.ratio(1 if r.向き == "買い" else -1, float(r.入る値段), float(r.損切り), float(r.利確))[1] for r in M.itertuples()])
    h2 = X["2倍以上"].values == "○"; tri = M.形.values != "e2"
    print("行", len(X), "三角", int(tri.sum()), "主の2倍○", int(m2.sum()), "s6h 2倍○", int(h2.sum()), "○→×", int((m2 & ~h2).sum()), "(三角", int((m2 & ~h2 & tri).sum()), ") ×→○", int((~m2 & h2).sum()),
          "主の列と倍の計算の違い", int((m2 != (M["2倍以上"].values == "○")).sum()), "1pipにした行", int(floor), "主と同じ値", int((X.主と違う所 == "").sum()))
    w = 100 * abs(X.損切り.values - M.損切り.astype(float).values); print("広げた幅pips 下1割/まん中/上1割", np.round(np.quantile(w, [.1, .5, .9]), 2))


def bars(m1, rule):
    return m1.set_index("t").resample(rule, label="left", closed="left").agg({"BidOpen": "first", "BidHigh": "max", "BidLow": "min", "BidClose": "last"}).dropna()


def hand():
    m1 = _load("s6hei2", HERE / "code/step_ei.py").A.load()[0]; X = rd(OUT); M = rd(TAB / "step_dw7_main.csv.gz").set_index("id"); b = bars(m1, "5min"); m = m1.set_index("t")
    tr = pd.concat([b.BidHigh - b.BidLow, (b.BidHigh - b.BidClose.shift()).abs(), (b.BidLow - b.BidClose.shift()).abs()], axis=1).max(axis=1)
    sma, wil = tr.rolling(14).mean(), tr.ewm(alpha=1 / 14, adjust=False).mean()
    rs = np.random.RandomState(20270121)
    pick = list(rs.choice(X.id[[M.形[i] == "e2" for i in X.id]], 5, replace=False)) + list(rs.choice(X.id[[M.形[i] != "e2" for i in X.id]], 1))
    for i in pick:
        r = X.set_index("id").loc[i]; sg = 1 if r.向き == "買い" else -1; T = pd.Timestamp(r.入る時刻_utc); s0 = float(M.損切り[i]); E, st, tp = float(r.入る値段), float(r.損切り), float(r.利確)
        base = s0 + sg * .01; col = "BidLow" if sg > 0 else "BidHigh"
        w = b[(b.index + pd.Timedelta("5min") <= T) & (b.index >= T - pd.Timedelta(days=4))]; hit = w.index[abs(w[col] - base) < 6e-4]
        where = f"{str(hit[-1])[5:16]} の5分足の{'安値' if sg > 0 else '高値'}" if len(hit) else "5分足に同じ値なし"
        k = w.index[-1]
        print(f"{i} {r.向き} {str(T)[:16]} 入る {E:.3f} 端 {base:.3f}({where}) ATR×0.5: 単純平均14本 {.5 * sma[k]:.4f} / Wilder {.5 * wil[k]:.4f} / 表の幅 {abs(base - st):.4f} → 損切り {st:.3f}(主 {s0:.3f}) 利確 {tp:.3f} 幅 {100 * sg * (E - st):.1f}/{100 * sg * (tp - E):.1f}pips 2倍 {r['2倍以上']}")


def pics():
    sys.path.insert(0, str(ROOT / "scripts"))
    import picture_gate
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    plt.rcParams["font.family"] = "IPAGothic"
    m1 = _load("s6hei3", HERE / "code/step_ei.py").A.load()[0]; X = rd(OUT); M = rd(TAB / "step_dw7_main.csv.gz").set_index("id"); m = m1.set_index("t")
    rs = np.random.RandomState(20270122); e2 = np.array([M.形[i] == "e2" for i in X.id]); flip = np.array([r == "×" and M["2倍以上"][i] == "○" for i, r in zip(X.id, X["2倍以上"])]); wide = abs(X.損切り.astype(float).values - M.損切り[X.id].astype(float).values) > .02
    pick = [rs.choice(X.id[flip & e2]), rs.choice(X.id[flip & e2 & wide]), rs.choice(X.id[~flip & e2 & wide]), rs.choice(X.id[~e2])]
    fig, axes = plt.subplots(2, 2, figsize=(16, 10))
    for ax, i in zip(axes.ravel(), pick):
        r = X.set_index("id").loc[i]; sg = 1 if r.向き == "買い" else -1; T = pd.Timestamp(r.入る時刻_utc); E, st, tp = float(r.入る値段), float(r.損切り), float(r.利確); s0 = float(M.損切り[i])
        b = bars(m[(m.index < T) & (m.index >= T - pd.Timedelta(days=4))].reset_index(), "5min").tail(70)
        for k, q in enumerate(b.itertuples()):
            col = "#c33" if q.BidClose >= q.BidOpen else "#36c"; ax.plot([k, k], [q.BidLow, q.BidHigh], color=col, lw=.8); ax.plot([k, k], [q.BidOpen, q.BidClose], color=col, lw=3)
        lo, hi = min(b.BidLow.min(), st, s0, tp, E), max(b.BidHigh.max(), st, s0, tp, E); pad = (hi - lo) * .08; ax.set_ylim(lo - pad, hi + pad)
        gap = (hi - lo) * .05
        labels = sorted([(E, picture_gate.entry_label(sg, E, st, tp), "black", "--"), (s0, "主の損切り", "#888888", ":"), (st, "s6hの損切り", "#e07000", "--"), (tp, "利確", "#008000", "-")], key=lambda q: q[0])
        last = -1e9
        for v, lab, col, ls in labels:
            ax.axhline(v, color=col, lw=1.3, ls=ls); y = max(v, last + gap); last = y; ax.text(len(b) + 1, y, f"{lab} {v:.3f}", color=col, fontsize=9, va="center")
        ax.set_xlim(-1, len(b) + 30); ax.set_xticks([])
        ax.set_title(f"{i} {r.向き} {str(T)[:16]}({'線' if M.形[i] == 'e2' else '三角'})\n主 幅 {100 * sg * (E - s0):.1f}/{100 * sg * (tp - E):.1f}pips 2倍{M['2倍以上'][i]} → s6h 幅 {100 * sg * (E - st):.1f}/{100 * sg * (tp - E):.1f}pips 2倍{r['2倍以上']}\ns6h: " + picture_gate.headline(sg, E, st, tp), fontsize=10)
    fig.suptitle("比べる形 s6h: 損切りを 5分足ATR×0.5 外に(5分足。入る時刻より前の足だけ。勝ち負けは描かない)", fontsize=13); fig.tight_layout()
    d = ROOT / "docs/research/v7_scenes/step_rc"; p = d / "RC3_S6H_01.png"; v = 1
    while p.exists(): v += 1; p = d / f"RC3_S6H_01_v{v}.png"
    fig.savefig(p, dpi=90); print(p, pick)


if __name__ == "__main__":
    {"build": build, "hand": hand, "pics": pics}[sys.argv[1]]()
