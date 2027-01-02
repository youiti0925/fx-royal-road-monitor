"""実験。観測専用 / READY通知不可 / 売買未使用。手順FH3: 主より前に入る案の比べ(追記 28・33)に足した場面のうち、AI がまだ絵を見ていない場面の紙。1 枚 6 場面。
形は FH2(step_fh2_sheets.py)と同じ(左=場面の線の足、右=1 時間足。橙の線と元の山谷・抜けた足・戻りの帯・利確の壁)。
違う所: 足は 場面の時刻_e0 までに閉じた足だけ。入る値段・損切り・利確は「場面の時刻で入るなら」の E6 の値。場面の組や、主に入っていない訳は描かない(F815 F821)。勝ち負けは読まない。
並びは sha256(番号) の順。同じ名前の絵は上書きしない。表 tables/step_fh3_list.csv は後ろに足すだけ。
python3 -B code/step_fh3_sheets.py 始めの枚 終わりの枚 [秒]      控え: scratchpad/fh3/(帯と足。消えたら作り直す)"""
import hashlib
import os
import pickle
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
T0 = time.time()
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]; TAB = HERE / "tables"
sys.path.insert(0, str(HERE / "code")); sys.path.insert(0, str(ROOT / "scripts"))
import picture_gate
import numpy as np
import pandas as pd
import step_fh2_sheets as F2

FH = F2.FH; JST, N = F2.JST, 6
W = Path("/tmp/claude-0/s/297670254253/scratchpad/fh3")
QPKL = Path("/tmp/claude-0/s/297670254253/scratchpad/ix3/bsbe_e0/Q.pkl")
OUT = ROOT / "docs/research/v7_scenes/step_fh3"
LIST = TAB / "step_fh3_list.csv"
COLS = ["id", "向き", "場面の時刻_e0", "抜けの始まり", "線に触れた足", "E6_値段", "E6_損切り", "E6_利確"]      # 表から読むのはこの列だけ


def read(n, **k):
    return pd.read_csv(TAB / n, comment="#", dtype=str, keep_default_na=False, **k)


def scenes():
    """-> 見ていない場面の表(sha256 の順)。"""
    x = read("step_ix_bsbe_all.csv.gz", usecols=COLS)
    seen = set(pd.read_csv(HERE / "LOOKED.csv", usecols=["name"], dtype=str).name)
    x = x[~x.id.isin(seen)]
    line = next(v for v in (HERE / "FINAL20B.md").read_text(encoding="utf-8").split("\n") if v.startswith("- 20 場面:"))
    last = {v.replace("_cf", "") for v in FH.re.findall(r"(?:BL|R|X)\d{4}(?:_cf)?", line)}
    assert len(last) == 20
    hit = sorted(set(x.id.str.replace("_cf", "")) & last)
    if hit: sys.exit(f"止まる: 最後に見る 20 場面が入っている {hit}")
    assert len(x) == 659 and x.id.is_unique, len(x)
    return x.set_index("id", drop=False).loc[sorted(x.id, key=lambda i: hashlib.sha256(i.encode()).hexdigest())]


def bars():
    """-> (絵の足 {足: ((o,h,l,c), 終わり)}, 線を出す足 P.B)。どちらも 2024-02-01 より前だけ。"""
    p = W / "bars.pkl"
    if p.exists(): return pickle.loads(p.read_bytes())
    import step_db_tri as DB3
    m1, _c, d = DB3.A.load(); assert str(m1.t.max()) < "2024-02-01"
    draw = {tf: (tuple(np.asarray(v) for v in d.arr[tf]), np.asarray(d.end[tf])) for tf in ("M5", "M15", "H1", "H4", "D", "W")}
    L = FH._load("fh3ixl", HERE / "code/step_ix_l.py"); parts = []
    for y in (2022, 2023, 2024):
        z = pd.read_csv(ROOT / f"data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz", usecols=["DateTime", "BidOpen", "BidHigh", "BidLow", "BidClose"], encoding="utf-8-sig")
        z["t"] = pd.to_datetime(z.pop("DateTime"), format="%m/%d/%Y %H:%M:%S.%f"); parts.append(z[z.t < "2024-02-01"])
    z = pd.concat(parts).sort_values("t").drop_duplicates("t").reset_index(drop=True)
    B = L.build_bars(pd.DataFrame(dict(t=z.t.values.astype("datetime64[ns]"), o=z.BidOpen, h=z.BidHigh, l=z.BidLow, c=z.BidClose)))
    W.mkdir(parents=True, exist_ok=True); p.write_bytes(pickle.dumps((draw, B)))
    return draw, B


def bands(x, ids, sec):
    """戻りの帯(K36 の代表。step_gb4 の部品)を 場面の時刻・E6 の値段で出して控える。"""
    p = W / "bands.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}
    need = [i for i in ids if i not in done]
    if need:
        T5 = FH._load("fh3tr5", HERE / "code/step_tr5_k23.py"); _m, Nn, KA = T5.k36_env(); d = Nn.M.A3.A.load()[2]
        for i in need:
            if time.time() - T0 > sec: break
            r = x.loc[i]; k = KA.one(d, r["場面の時刻_e0"][:16], r["向き"], float(r["E6_値段"]))
            done[i] = None if k["band_lo"] == "" else (float(k["band_lo"]), float(k["band_hi"]), k["band_tf"])
            W.mkdir(parents=True, exist_ok=True); p.write_bytes(pickle.dumps(done))
    return done


class P_:
    def __init__(self, B): self.B = B


class Book(F2.Book):
    def __init__(self, x, ids, band):
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        from matplotlib import font_manager
        fonts = sorted((f for f in font_manager.findSystemFonts() if "ipag" in f.lower() or "NotoSansCJK" in f), key=lambda f: (not f.lower().endswith("ipagp.ttf"), f))
        font_manager.fontManager.addfont(fonts[0]); plt.rcParams["font.family"] = font_manager.FontProperties(fname=fonts[0]).get_name()
        for k in ("text.antialiased", "lines.antialiased", "patch.antialiased"): plt.rcParams[k] = False
        self.mpl, self.plt = matplotlib, plt
        self.bars, B = bars(); P = P_(B)
        Q = pickle.loads(QPKL.read_bytes())
        L = FH._load("fh3ixl2", HERE / "code/step_ix_l.py")
        kinds = read("step_ef2_e0.csv.gz", usecols=["id", "入る値段", "損切り", "利確", "利確の種類"]).set_index("id")
        e5 = self.bars["M5"][1]; S, M = {}, []
        for i in ids:
            r = x.loc[i]; q = Q[i]; e0 = np.datetime64(r["場面の時刻_e0"], "ns"); tf = q["ltf"]
            assert q["e0"][:16] == r["場面の時刻_e0"][:16] and ("買い" if q["s"] > 0 else "売り") == r["向き"], i
            assert (q["brk"] or "")[:16] == r["抜けの始まり"][:16] and (q["触"] or "")[:16] == r["線に触れた足"][:16], i
            for t in (q["a_t"], q["b_t"], q["brk"], q["触"]):
                assert not t or np.datetime64(t[:16], "ns") <= e0, (i, "場面の時刻より後", t)
            k = kinds.loc[i]
            for a in ("入る値段", "損切り", "利確"): assert abs(float(k[a]) - float(r["E6_" + a.replace("入る値段", "値段")])) < 1e-6, (i, a)
            fn = L.line_fns(B, dict(q, b_px=q["b_px_線"]))[1]
            lines = {}
            for t_ in dict.fromkeys((tf, "H1")):
                end = self.bars[t_][1]; n = int(np.searchsorted(end, e0, "right")); end = end[max(0, n - 140):n]
                y = []
                for t in end:
                    j = int(np.searchsorted(B["M5"]["end"], t, "right")) - 1
                    y.append(float(fn(j)) if j >= 0 and t >= B["M5"]["end"][0] else np.nan)
                lines[t_] = [np.array(y)]
            name = q["name"]
            if name == "型の線:型なしの線": name = "線(型なし)"
            anchors = [(tf, str(t)[:16], float(v)) for t, v in ((q["a_t"], q["a_px"]), (q["b_t"], q["b_px_線"]))]
            S[i] = dict(tf=tf, name=F2.NR.scene(i, name), kind=q["kind"], back=np.datetime64(q["触"][:16], "ns") if q["触"] else None,
                        brk=q["brk"][:16] if q["brk"] else "", lines=lines, anchors=anchors, band=band[i], in_band=True)
            M.append(dict(id=i, 向き=r["向き"], 入る時刻_utc=r["場面の時刻_e0"], 入る値段=r["E6_値段"], 損切り=r["E6_損切り"], 利確=r["E6_利確"], 利確の種類=k["利確の種類"]))
        self.S, self.M, self.hidden = S, pd.DataFrame(M).set_index("id", drop=False), set()

    def sheet(self, ids, path, title):
        plt = self.plt; fig = plt.figure(figsize=(22, 14), dpi=90)
        outer = fig.add_gridspec(3, 2, left=.027, right=.993, top=.905, bottom=.025, wspace=.085, hspace=.34)
        for slot, i in enumerate(ids):
            inner = outer[slot].subgridspec(1, 2, width_ratios=[1.15, 1], wspace=.29)
            ax = [fig.add_subplot(inner[k]) for k in (0, 1)]
            r = self.M.loc[i]; s = self.S[i]; sg = 1 if r["向き"] == "買い" else -1; px, stop, tp = (float(r[k]) for k in ("入る値段", "損切り", "利確"))
            self.draw2(ax[0], i, 0); self.draw2(ax[1], i, 1); self.outside2(ax[1], i)
            ok, risk, gain, rr = picture_gate.check(sg, px, stop, tp)
            for t in ax[0].texts:      # 値段の名前は picture_gate の言い方にそろえる(M767)
                head = t.get_text().split("\n")[0]
                word = picture_gate.IF_WORDS["入る" if head == "入る" else head] if head in picture_gate.IF_WORDS else None
                if word: t.set_text(word + "\n" + t.get_text().split("\n")[1])
            when = pd.Timestamp(np.datetime64(r["入る時刻_utc"], "ns") + JST).strftime("%Y/%m/%d %H:%M")
            anchors = "・".join(dict.fromkeys(f"{pd.Timestamp(np.datetime64(t, 'ns') + JST).strftime('%m/%d %H:%M')} {v:.2f}" for _f, t, v in s["anchors"]))
            mark = "" if ok else f"{picture_gate.SKIP} "
            ax[0].set_title(f"{slot + 1}) {i}  {r['向き']}  場面の時刻 日本 {when}  {mark}場面の時刻で入るなら: 損切り {risk} pips / 利確 {gain} pips({rr:.2f}倍)\n"
                            f"{s['kind']}: {s['name']}\n{'橙の丸(型の山谷)' if s['kind'] == '首' else '橙の線の元'}: {anchors}", fontsize=10, loc="left", linespacing=1.2, color="black" if ok else "#c00000")
        fig.suptitle(f"実験・観測専用。{picture_gate.NOTICE}  {title}\n橙=線と元の山谷  黒=入るならここ  赤=損切りならここ  緑=利確ならここ  紫の三角=抜けた足  茶の丸=線に触れた足  薄橙の帯=戻りの帯(右)  日本時間・場面の時刻までに閉じた足だけ", fontsize=12, y=.994)
        fig.canvas.draw(); hit = FH.overlaps(self.mpl, fig)
        from PIL import Image
        img = Image.fromarray(np.asarray(fig.canvas.buffer_rgba())[..., :3].copy()); plt.close(fig)
        tmp = path.parent / f".tmp_{os.getpid()}.png"
        try:
            img.quantize(palette=F2.palette(), dither=Image.Dither.NONE).save(tmp, optimize=True)
            os.link(tmp, path)                          # 同じ名前が先にあれば FileExistsError(上書きしない)
        finally:
            tmp.unlink(missing_ok=True)
        return hit


def main():
    a, z = int(sys.argv[1]), int(sys.argv[2]); sec = float(sys.argv[3]) if len(sys.argv) > 3 else 50
    x = scenes(); ids = list(x.index); total = -(-len(ids) // N)
    want = [no for no in range(a, min(z, total) + 1) if not (OUT / f"FH3_{no:04d}.png").exists()]
    sheets = {no: ids[(no - 1) * N:no * N] for no in want}
    flat = [i for s in sheets.values() for i in s]
    band = bands(x, flat, sec * .7)
    ready = {no: s for no, s in sheets.items() if all(i in band for i in s)}
    if ready:
        b = Book(x, [i for s in ready.values() for i in s], band); OUT.mkdir(parents=True, exist_ok=True)
        for no, s in ready.items():
            if time.time() - T0 > sec: break
            p = OUT / f"FH3_{no:04d}.png"; pairs, gone = b.sheet(s, p, f"FH3 {no:04d} / {total:04d}")
            rows = pd.DataFrame([dict(name=i, picture=str(p.relative_to(ROOT)), sha256=hashlib.sha256(p.read_bytes()).hexdigest(), 枚=no, 場所=k) for k, i in enumerate(s, 1)])
            rows.to_csv(LIST, mode="a", header=not LIST.exists(), index=False)
            print(p.name, p.stat().st_size, "重なり", len(pairs), pairs[:4], "はみ出し", gone[:4], [(i, b.S[i]["kind"], b.S[i]["tf"]) for i in s])
    print("全部", total, "枚 /", len(ids), "場面。まだ無い", [no for no in range(a, min(z, total) + 1) if not (OUT / f"FH3_{no:04d}.png").exists()], f"{time.time() - T0:.0f}秒")


if __name__ == "__main__":
    main()
