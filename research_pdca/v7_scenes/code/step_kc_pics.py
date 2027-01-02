"""実験。観測専用 / READY通知不可 / 売買未使用。手順KC:C2 の「入る前」の絵(前の年 2022-02-11〜2023-01-31 だけ)。
選ぶ:step_kc_oof の max(p,1−p) が C2 の境目以上の時刻を、step_kc_wave.c2_trades と同じ「持っている間は入らない」で 1 回ずつにし、
時期 4 つから 6 回ずつ乱数(種 20270141)で選ぶ(6 に足りない時期は全部を取り、残りはほかの時期から)。勝ち負け・出た時刻・R・先に上は、選ぶ計算の中だけで使い、絵・表・印刷に出さない。
絵:足の描き方は step_bp_cards.panel(step_rv の絵と同じ)。入る時刻より前に始まった 1 分足だけ。後の年の足は読まない。
損切り・利確の幅は、15 分足 ATR20 を 0.001 円に丸めた 1 つ分・2 つ分。python3 -B step_kc_pics.py(同じ名前では描き直さない)"""
import importlib.util
import json
import sys
from pathlib import Path
from types import SimpleNamespace
sys.dont_write_bytecode = True
CODE = Path(__file__).resolve().parent; sys.path.insert(0, str(CODE))
import step_kc_wave as K  # noqa: E402
ROOT = K.ROOT; sys.path.insert(0, str(ROOT / "scripts"))
import picture_gate  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

sp = importlib.util.spec_from_file_location("kc_bp", CODE / "step_bp_cards.py"); P = importlib.util.module_from_spec(sp); sp.loader.exec_module(P)
P.IF_WORDS = True
OUT = ROOT / "docs/research/v7_scenes/step_kc"; TABLE = K.TAB / "step_kc_pics.csv"
CW, CH, HEAD = 1000, 716, 70
ns = lambda m: np.asarray(m, "int64").astype("datetime64[m]").astype("datetime64[ns]")


def choose(book):
    info = json.loads(K.OUT["fixed"].read_text(encoding="utf-8"))
    K.stop_if(K.sha(K.OUT["oof"]) != info["指紋"]["step_kc_oof.csv.gz"], "分けた試しの表が固定した時と違う")
    o = pd.read_csv(K.OUT["oof"], usecols=["t_分", "p_上"]); T, p = o["t_分"].to_numpy(), o["p_上"].to_numpy()
    K.stop_if(T.max() >= K.SPLIT or T.min() < K.START, "前の年でない時刻がある")
    width = book.waves(T)[3]
    tr, _ = K.c2_trades(book, T, p, width, info["C2の境目"])
    tr = tr[["t_分", "向き", "入る値段", "幅"]].copy()                      # 勝ち負けの列はここで捨てる
    rng = np.random.default_rng(K.SEED); edges = np.linspace(K.START, K.SPLIT, 5); picks = []
    for a, b in zip(edges[:-1], edges[1:]):
        ix = np.flatnonzero((tr["t_分"] >= a) & (tr["t_分"] < b))
        picks += list(rng.choice(ix, min(6, len(ix)), replace=False))       # 6 に足りない時期は全部
    rest = np.setdiff1d(np.arange(len(tr)), picks)
    picks += list(rng.choice(rest, 24 - len(picks), replace=False))         # 足りない分はほかの時期の残りから
    x = tr.iloc[sorted(picks)].reset_index(drop=True)
    x["見込み"] = [max(v, 1 - v) for v in pd.Series(p, index=T).loc[x["t_分"]]]
    return x


def data(book):
    """step_bp_cards.panel が使う形。1 分足は前の年まで。"""
    m1 = book.m1; t = ns(m1["t"])
    end, arr = {}, {}
    for name, m in (("H1", 60), ("M15", 15), ("M5", 5)):
        g = m1["t"] // m; first = np.flatnonzero(np.r_[True, g[1:] != g[:-1]]); last = np.r_[first[1:] - 1, len(g) - 1]
        end[name] = ns((g[first] + 1) * m)
        arr[name] = (m1["BidOpen"][first], np.maximum.reduceat(m1["BidHigh"], first), np.minimum.reduceat(m1["BidLow"], first), m1["BidClose"][last])
    return SimpleNamespace(m=dict(t=t, bo=m1["BidOpen"], bh=m1["BidHigh"], bl=m1["BidLow"], bc=m1["BidClose"]), d=SimpleNamespace(end=end, arr=arr))


def card(D, no, r):
    sg = int(r["向き"]); Te = ns(int(r["t_分"])); E = round(float(r["入る値段"]), 3); A = round(float(r["幅"]), 3)
    stop, tp = round(E - sg * A, 3), round(E + sg * 2 * A, 3)
    # 絵に使う 1 分足を、入る時刻より前で切ってから描く
    k = int(np.searchsorted(D.m["t"], Te, "left"))
    cut = SimpleNamespace(m={n: v[:k] for n, v in D.m.items()}, d=D.d)
    sc = dict(sg=sg, Te=Te, E=E, stop=stop, tp=tp, t7=None, stop2=None, lines=[], marks=[], other_entry=None)
    im = Image.new("RGB", (CW, CH), (255, 255, 255)); g = ImageDraw.Draw(im); F = P.F
    for tf, ja, n, box in P.PANELS:
        o, h, l, c, st, en = P.bars(cut, tf, n, Te, False)
        assert len(c) == n and en.max() <= Te, (no, tf, "後の足が混じる・足が足りない")
        P.panel(g, cut, sc, tf, ja, n, box, False)
    side, col = ("▲買い", P.BLUE) if sg > 0 else ("▼売り", P.SELL)
    g.text((6, 3), str(no), font=F[26], fill=P.BLACK); g.text((50, 3), side, font=F[26], fill=col)
    g.text((160, 8), f"{P.jst(Te, '%Y-%m-%d %H:%M')}(日本時間)に入る形", font=F[18], fill=P.BLACK)
    head = picture_gate.headline(sg, E, stop, tp)
    g.text((6, 33), head, font=F[18], fill=P.RED if head.startswith("見送り") else P.GREEN)
    g.text((CW - 6, 33), f"この向きへ先に着く見込み {100 * r['見込み']:.1f}%", font=F[18], fill=P.BLACK, anchor="ra")
    g.text((6, 57), f"入る値段 {E:.3f}   損切り {stop:.3f}({100 * A:.1f}pips)   利確 {tp:.3f}({200 * A:.1f}pips)", font=F[14], fill=P.BLACK)
    g.text((6, 690), "入る時刻より後の足は描いていない。線は機械が全部の時刻に同じ決まりで引いた物。実験・観測専用・入ってよいではない", font=F[14], fill=P.GREY)
    g.rectangle([0, 0, CW - 1, CH - 1], outline=P.BLACK, width=2)
    return im, dict(時刻_utc=str(Te)[:16], 向き="買い" if sg > 0 else "売り", 入る値段=f"{E:.3f}", 損切り=f"{stop:.3f}", 利確=f"{tp:.3f}")


def pages(T):
    """後の場面の絵(1 時間足 60 本 ≒ 5 日以内)には、前の場面の入った後が写る。前の場面が必ず前の枚に来るように、6 枚に割る。"""
    n = len(T); near = [[j for j in range(i) if T[i] - T[j] <= 5 * K.DAY] for i in range(n)]      # T は時刻順
    after = [0] * n                                                         # この後に続く鎖の長さ
    for i in range(n - 1, -1, -1):
        for j in near[i]: after[j] = max(after[j], after[i] + 1)
    page = [0] * n; left = [4] * 6; steps = [0]
    def put(i):
        if i == n: return True
        steps[0] += 1; K.stop_if(steps[0] > 200000, "写り込みを避けて 6 枚に割れない")
        low = max([page[j] + 1 for j in near[i]], default=0)
        for q in sorted(range(low, 6 - after[i]), key=lambda q: (-left[q], q)):
            if not left[q]: continue
            page[i] = q; left[q] -= 1
            if put(i + 1): return True
            left[q] += 1
        return False
    K.stop_if(not put(0), "写り込みを避けて 6 枚に割れない")
    return page


def main():
    K.stop_if(TABLE.exists() or any(OUT.glob("KC_*.png")), "もう描いてある(同じ名前で描き直さない)")
    book = K.Book(K.read_m1(K.SPLIT)); x = choose(book); D = data(book); x = x.iloc[np.argsort(pages(x["t_分"].tolist()), kind="stable")]; OUT.mkdir(parents=True, exist_ok=True); rows = []
    for pg in range(6):
        im = Image.new("RGB", (2 * CW, HEAD + 2 * CH), (255, 255, 255)); g = ImageDraw.Draw(im); name = f"KC_{pg + 1:03d}.png"
        g.text((CW, 24), f"波形をそのまま読む C2:入る前の絵 {pg + 1}/6(前の年だけ)  {picture_gate.NOTICE}", font=P.F[26], fill=P.BLACK, anchor="mm")
        g.text((CW, 52), "実験・観測専用・入ってよいではない。損切り = ふだんの幅(15分足の値幅の平均)1つ分、利確 = 2つ分", font=P.F[16], fill=P.BLACK, anchor="mm")
        for j in range(4):
            no = 4 * pg + j + 1; c, row = card(D, no, x.iloc[no - 1])
            im.paste(c, (j % 2 * CW, HEAD + j // 2 * CH)); rows.append(dict(絵=name, 番=no) | row)
        P.save_png(im, OUT / name, f"kc{pg + 1}")
        print(name, (OUT / name).stat().st_size)
    pd.DataFrame(rows).to_csv(TABLE, index=False)


if __name__ == "__main__":
    main()
