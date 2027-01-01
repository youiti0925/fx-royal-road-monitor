"""実験。観測専用 / 売買未使用。手順K48S: K48(迷うなら入らない)の中の 8 項目を、主の行(伏せた場面を除く)で数える。勝ち負けは読まない。
python -B step_k48_audit.py --cache 答えの控え [--draft 置き場]   (--draft があれば ×が0〜1個の4場面の絵 K48_01.png を置き場に描く。docs へは手で新しい名前で置く)"""
import argparse
import collections
import hashlib
import importlib.util
import re
import sys
from pathlib import Path
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(H / "code")); sys.path.insert(0, str(H.parents[1] / "scripts"))
import picture_gate as gate
import pandas as pd


def load(n, p):
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


def plain(k, i, r, v, got):
    why = lambda n: str(got.get(n + "_理由", {}).get(i, ""))
    if k == "上の足の向き":
        t = why("K08").split(" / 入る")[0].split(" → ")[0].replace("流れ", "").replace("・崩れ", "")
        return t.replace(" / ", "、")
    if k == "ダウの形": return "入る足の山2つ・谷2つが " + {"○": "入る向き", "×": "逆向き"}.get(v[k]["a"], "そろわない")
    if k == "支え・抵抗":
        m = re.search(r"band_tf=(\S+) band_lo=([\d.]+) band_hi=([\d.]+).*?回_数えた=(\d+)", why("K36"))
        return v[k]["why"].split("か役割")[0] + ("" if v[k]["a"] != "○" else "か役割の線") + (f"(帯 {float(m[2]):.3f}〜{float(m[3]):.3f}、役割の交代 {m[4]}回)" if m else "")
    if k == "型": return v[k]["why"].replace("首の型(K33)", "反転の形").replace("型の抜け(M162)", "三角の抜け")
    if k == "ローソク足": return v[k]["why"].replace("K40(帯の中の反転の足)", "帯の反発の足").replace("K42(確認足)", "大きい足")
    if k == "指標":
        t = why("K45"); return t.split(" 読み方")[0] + "、" + " ".join(re.findall(r"RSI[\d.]+|MACD[+-][\d.]+|シグナル[+-][\d.]+|BB=\S+?(?=\(|$| )", t))
    if k == "ファンダ":
        part = []
        for seg in re.split(r" / (?=中銀の姿勢|通貨の強さ|リスクの向き)", why("K01")):
            n_ = re.search(r"(金利|中銀の姿勢|通貨の強さ|リスクの向き): ", seg); d_ = re.search(r"→ 入る向きに(逆|味方|どちらでもない)", seg)
            if n_ and d_: part.append(f"{n_[1]}={d_[1]}")
        assert part, ("ファンダの中身が読めない", i)
        return "、".join(part)
    m = re.search(r"K53_線=([\d.]+) K53_外へpips=([\d.]+) K53_要るpips=([\d.]+)", why("K53"))
    return f"線 {float(m[1]):.3f} の外へ {m[2]} pips(要る {m[3]})、2倍以上"


def draw(low, rows, names, M, got, F3, out):
    import io
    import numpy as np
    import step_fj_pics as P
    import step_fb_common as C
    O = load("k48_os", H / "code/step_os_sheet.py"); plt = O.plt; plt.rcParams["font.family"] = ["IPAGothic"]
    X = P.Env()
    class B: pass
    B.d, B._sl = X.d, None; B.rec = lambda n, i: C.tab(n).set_index("id").loc[i].to_dict()
    W, ONE = 1600, 1000; HH = 130 + ONE * len(low)
    fig = plt.figure(figsize=(W / 100, HH / 100), dpi=100)
    T = lambda x, y, t, size, **kw: fig.text(x / W, 1 - y / HH, t, fontsize=size, va="top", **kw)
    T(W / 2, 14, "実験・観測専用・入ってよいではない", 28, ha="center", color="#c81e1e")
    T(30, 70, "8項目で × が 0〜1 個の場面(選び方: id の sha256 の小さい順に4つ)。入った後は描いていない", 22)
    for n, i in enumerate(low):
        S = O.Scene(X, B, F3, i); r, v = rows[i]; y = 130 + ONE * n
        gate.check(S.sg, S.E, S.st, S.tp)
        T(30, y, f"場面{n + 1} {i} {'買い' if S.sg > 0 else '売り'} {O.jst(S.Te, True)}  {gate.headline(S.sg, S.E, S.st, S.tp)}", 22, color="#0b3a75")
        m = re.search(r"band_lo=([\d.]+) band_hi=([\d.]+)", str(got["K36_理由"].get(i, "")))
        for c, (tf, nb, title) in enumerate((("H4", 60, "4時間足(上の足)"), ("M5", 70, "5分足(入る所)"))):
            T(30 + 790 * c, y + 40, title + "  紫=見ている線 灰=役割を見た帯", 18)
            ax = fig.add_axes([(80 + 790 * c) / W, 1 - (y + 500) / HH, 690 / W, 420 / HH])
            S.chart(ax, tf, F3, nb, tf == "M5")
            for t in ax.texts:
                if t.get_fontsize() >= 20 and t.get_text() not in "①②③": t.set_fontsize(15)
            ax.tick_params(labelsize=13)
            if m: ax.axhspan(float(m[1]), float(m[2]), color="#777777", alpha=.25, zorder=1)
        yy = y + 545
        for k in names:
            a = v[k]["a"] if v[k]["a"] in ("○", "×") else v[k]["reason"]
            col = {"○": "#11803c", "×": "#c81e1e"}.get(a, "#777777")
            T(40, yy, f"{k}", 19); T(260, yy, a, 19, color=col); line = plain(k, i, r, v, got)
            parts = O.wrap(line, W - 500, 19)
            for t in parts: T(470, yy, t, 19); yy += 34
            yy += 12
        assert yy < y + ONE, ("はみ出る", i, yy - y)
    fig.canvas.draw(); ren = fig.canvas.get_renderer()
    for t in fig.texts: assert t.get_window_extent(ren).x1 <= W, t.get_text()
    b = io.BytesIO(); fig.savefig(b, format="png", dpi=100); plt.close(fig); b.seek(0)
    from PIL import Image
    im = Image.open(b).convert("RGB")
    rgb = [tuple(int(c[k:k + 2], 16) for k in (1, 3, 5)) for c in O.BASE]
    pal = [255, 255, 255] + [int(round(x * f + 255 * (1 - f))) for c in rgb for f in (1, .75, .5, .25) for x in c]
    q = Image.new("P", (1, 1)); q.putpalette(pal + [255] * (768 - len(pal)))
    o = io.BytesIO(); im.quantize(palette=q, dither=Image.Dither.NONE).save(o, "PNG", optimize=True)
    assert o.tell() <= 300_000, o.tell()
    out.mkdir(parents=True, exist_ok=True); (out / "K48_01.png").write_bytes(o.getvalue()); print("絵", o.tell(), im.size)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--cache"); ap.add_argument("--draft"); A = ap.parse_args()
    F3 = load("k48_fj3", H / "code/step_fj3_pics.py"); S2 = load("k48_s2", H / "code/step_ck_stage2.py")
    got, src = F3.answers(A.cache); M, hid = F3.hidden()
    ids = [i for i in M.index if M.at[i, "組_合わせ"] == "主" and i not in hid]
    names = list(S2.K47_COLS); rows = {}
    for i in ids:
        r = {k: str(v.get(i, "")) for k, v in got.items()}; v = S2.eight(r)
        for k in names: assert (v[k]["a"] if v[k]["a"] in ("○", "×") else "分からない") == r["K47_" + k], ("表の列と合わない", i, k)
        rows[i] = (r, v)
    CATS = ("○", "×", "どちらでもない", "まだ決まらない", "材料が無い")
    cat = lambda x: x["a"] if x["a"] in ("○", "×") else x["reason"]
    assert all(cat(v[k]) in CATS for _, v in rows.values() for k in names)
    nx = {i: sum(v[k]["a"] == "×" for k in names) for i, (_, v) in rows.items()}
    head = f"# 実験。観測専用 / 売買未使用。手順K48S。主の行(伏せた場面を除く){len(ids)} 行。答えの出所: {src}。勝ち負けは無い。\n"
    au = []
    for k in names:
        c = collections.Counter(cat(v[k]) for _, v in rows.values())
        au.append(dict(項目=k, **{x: c[x] for x in CATS}, **{"×が1つだけの行でこの項目が×": sum(nx[i] == 1 and v[k]["a"] == "×" for i, (_, v) in rows.items()),
                                                          "×が0個の行でこの項目が分からない": sum(nx[i] == 0 and v[k]["a"] not in ("○", "×") for i, (_, v) in rows.items())}))
    (H / "tables/step_k48_audit.csv").write_text(head + pd.DataFrame(au).to_csv(index=False))
    k48 = lambda i: rows[i][0]["K48"]
    hist = []
    for n in range(9):
        h = {"×の個数": n, "行": sum(nx[i] == n for i in ids)}
        h.update({f"K48={a}": sum(nx[i] == n and k48(i) == a for i in ids) for a in ("○", "×", "分からない")}); hist.append(h)
    (H / "tables/step_k48_hist.csv").write_text(head + pd.DataFrame(hist).to_csv(index=False))
    print(pd.DataFrame(au).to_string(index=False)); print(pd.DataFrame(hist).to_string(index=False))
    low = sorted((i for i in ids if nx[i] <= 1), key=lambda i: hashlib.sha256(i.encode()).hexdigest())
    print("×0〜1 の行", len(low), "最初の4", low[:4])
    for i in low[:4]:
        r, v = rows[i]
        print("==", i, M.at[i, "形"], r.get("K48"), "×", nx[i])
        for k in names: print("  ", k, cat(v[k]), v[k]["why"][:90], "|", str(got.get({"上の足の向き": "K08_理由", "ダウの形": "K14_理由", "支え・抵抗": "K36_理由", "型": "K33_理由", "ローソク足": "K40_理由", "指標": "K45_理由", "ファンダ": "K01_理由", "損切りの位置": "K53_理由"}[k], {}).get(i, ""))[:200])
    if A.draft: draw(low[:4], rows, names, M, got, F3, Path(A.draft))


if __name__ == "__main__":
    main()
