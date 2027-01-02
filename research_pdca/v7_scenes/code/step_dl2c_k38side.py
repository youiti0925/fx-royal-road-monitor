"""実験。観測専用 / READY通知不可 / 売買未使用。手順DL2c: 首の型の名前の向きと入る向きを並べた列(K38_side・K38_dir)と、逆の行の絵。K38_main は変えない。勝ち負けは読まない。
python -B code/step_dl2c_k38side.py  -> tables/step_dl2c_k38side.csv.gz と docs/research/v7_scenes/step_dl2/DL2C_SIDE_0n.png(上書きしない。表だけは DL2C_NOPIC=1)"""
import gzip
import hashlib
import importlib.util
import os
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import picture_gate  # noqa: E402


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


C = _load("dsc", "step_ds_cols.py"); BU = _load("bu", "step_bu_neck.py")
np, pd = C.np, C.pd
OK, NG, NA = "○", "×", "対象外"
DIR = {"二つの山": "売り", "三尊": "売り", "三つの山": "売り", "二つの底": "買い", "逆三尊": "買い", "三つの底": "買い"}
FOOT = {"M5": "5分足", "M15": "15分足", "H1": "1時間足", "H4": "4時間足"}
OUT = ROOT / "docs/research/v7_scenes/step_dl2"

DS = C.rd("step_ds_cols.csv.gz").set_index("id")
M = C.rd("step_dw5_main.csv.gz").set_index("id")                      # 今の組(主・重ね)
IT = pd.concat([C.rd(f"items45_{p}.csv.gz") for p in ("halfyear", "2y_extra")]).set_index("id")
SL = pd.concat([C.rd(f"scene_lines_{p}.csv") for p in ("halfyear", "2y_extra")])
SL = SL[SL.after_outcome == "戻って返した"].drop_duplicates(["after_back_t", "side", "line_id"]).set_index(["after_back_t", "side", "line_id"])
CKI = C.rd("step_ck_items.csv.gz").set_index("id")
R = {r["id"]: r for r in C.rows()}
assert len(DS) == 2888 == len(R)

out = []
for i, s in DS.iterrows():
    side = R[i]["向き"]
    if s.K38_kind == "首の型":
        base = s.K38_name.split("(")[0]
        k = "崩れた" if "(" in s.K38_name else "同じ" if DIR[base] == side else "逆"
    else: k = "型なし" if s.K38_kind == "型なし" else "どちらへも抜ける型"
    ok = s.K38_main == OK and k != "逆"
    out.append(dict(id=i, 数える組=M["組_合わせ"].get(i, s.数える組), 向き=side, K38_kind=s.K38_kind, K38_name=s.K38_name, K38_main=s.K38_main, K38_side=k, K38_dir=OK if ok else NG,
                    K38_dir_理由=f"型は{s.K38_name}({DIR[base]}の反転形)。入る向きは{side}なので根拠にしない(doctrine 378〜380行)" if k == "逆" else ""))
X = pd.DataFrame(out).set_index("id", drop=False)

d, _d2 = C.DN.load()


def val(tf, x, t):
    """場面の線の、時刻 t の足(最後に閉じた足)での値段。斜めの線だけ足の本数で延ばす。"""
    if x.type != "1": return float(x.line_px)
    end = d.end[tf]; k = lambda s_: int(np.searchsorted(end, np.datetime64(s_, "ns"), "left"))
    a, b = k(x.a_t), k(x.b_t)
    return float(x.a_px) + (float(x.b_px) - float(x.a_px)) / (b - a) * (d.n_at(tf, t) - 1 - a)


def detail(i):
    r = R[i]; it = IT.loc[i]; x = SL.loc[(it.time_utc, it.side, it.rep_line_id)]; T = np.datetime64(r["入る時刻_utc"][:16], "ns")
    s = BU.neck_shape(d, dict(time_utc=r["入る時刻_utc"][:16], tf=r["tf"], k38_name=X.K38_name[i]))
    pts = [s["a"], s["b"]] if s["base"].startswith("二つ") else s["pts"]
    lv = val(x.tf, x, T); atr = float(d.X["atr"]["M5"][d.n_at("M5", T) - 1]); px = float(r["入る値段"])
    _o, h, l, _c = d.arr[s["tf"]]
    beyond = px > max(h[p] for p in s["pts"]) if s["top"] and r["向き"] == "買い" else px < min(l[p] for p in s["pts"]) if not s["top"] and r["向き"] == "売り" else False
    return dict(r=r, x=x, T=T, s=s, pts=pts, lv=lv, atr=atr, px=px, gap=abs(lv - s["neck_px"]) / atr, beyond=bool(beyond))


# 斜めの線の延ばし方の確かめ: 場面の表の line_px と、その行の時刻で合うか
dev = []
for (_bt, _sd, _l), x in SL[SL.type == "1"].iloc[::25].iterrows():
    dev.append(abs(val(x.tf, x, np.datetime64(x.time_utc, "ns")) - float(x.line_px)))
print("斜めの線の延ばし方: 確かめた", len(dev), "本、場面の表との差の最大", round(max(dev), 4), "中央", round(float(np.median(dev)), 4))

D = {}
for col in ("場面の線の種類", "場面の線の足", "場面の線_値段", "型の首の線", "差_5分ATR", "同じ線", "山底を超えた"): X[col] = ""
for i in X.id[X.K38_side == "逆"]:
    o = D[i] = detail(i)
    X.loc[i, ["場面の線の種類", "場面の線の足", "場面の線_値段", "型の首の線", "差_5分ATR", "同じ線", "山底を超えた"]] = [o["x"]["name"], o["x"].tf, f"{o['lv']:.3f}", f"{o['s']['neck_px']:.3f}", f"{o['gap']:.2f}", "同じ" if o["gap"] <= .5 + 1e-9 else "別", OK if o["beyond"] else NG]
head = "# 実験。観測専用 / 売買未使用。手順DL2c。K38_main は変えていない。数える組は step_dw5_main の組_合わせ。同じ線=場面の線(入る時刻の値)と型の首の線の差が5分足ATRの0.5倍以内。勝ち負けは無い。\n"
(HERE / "tables/step_dl2c_k38side.csv.gz").write_bytes(gzip.compress((head + X.to_csv(index=False)).encode(), mtime=0))

# 数
print("K38_side", X.K38_side.value_counts().to_dict(), "K38_dir○", int((X.K38_dir == OK).sum()), "K38_main○", int((X.K38_main == OK).sum()))
count = X[[not (CKI.CY.get(i, "") == "落ちた" or CKI.数える組.get(i, "").startswith("落ちた")) for i in X.id]]
for n, z in (("数える行(首の型・落ちた除く)", count), ("主", X[X.数える組 == "主"])):
    y = z[(z.K38_main == OK) & z.K38_side.isin(["逆", "崩れた"])]
    e = y[y.K38_side == "逆"]
    print(n, "逆で○", len(e), "崩れたで○", int((y.K38_side == "崩れた").sum()), "同じ線", e.同じ線.value_counts().to_dict(), "山底を超えた", int((e.山底を超えた == OK).sum()), (e.K38_name + "に" + e.向き).value_counts().to_dict())
pt = DS.K39_pt34
new = [NG if pt[i] != NA and X.K38_dir[i] != OK else pt[i] for i in X.id]
ch = [i for i, v in zip(X.id, new) if v != DS.K39[i]]
print("K39 が変わる行", len(ch), "主", sum(X.数える組[i] == "主" for i in ch))

if os.environ.get("DL2C_NOPIC"): sys.exit()
import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402
from PIL import Image  # noqa: E402
have = {f.name for f in font_manager.fontManager.ttflist}
plt.rcParams["font.family"] = [f for f in ("Noto Sans CJK JP", "IPAGothic", "IPAexGothic", "WenQuanYi Zen Hei") if f in have] or ["sans-serif"]
pool = [i for i in D if X.数える組[i] == "主" and X.K38_main[i] == OK]
key = lambda i: hashlib.sha256(i.encode()).hexdigest()
pages = [sorted((i for i in pool if R[i]["向き"] == side), key=key)[:6] for side in ("買い", "売り")]
OUT.mkdir(parents=True, exist_ok=True)
for p, (ids, what) in enumerate(zip(pages, ("二つの山・三尊なのに買い", "二つの底・逆三尊なのに売り")), 1):
    fig, axes = plt.subplots(2, 3, figsize=(21, 12.5), dpi=75)
    for ax, i in zip(axes.flat, ids):
        o = D[i]; r, x, T, s, px = o["r"], o["x"], o["T"], o["s"], o["px"]; tf = s["tf"]; end = d.end[tf]; n = d.n_at(tf, T); assert end[n - 1] <= T
        a = max(0, s["a"] - 30); op, hi, lo, cl = (v[a:n] for v in d.arr[tf]); xe = len(op) - 1; sg = 1 if r["向き"] == "買い" else -1
        for j, (oo, h, l, c) in enumerate(zip(op, hi, lo, cl)):
            col = "#e0524a" if c >= oo else "#3b6fd1"
            ax.plot([j, j], [l, h], color=col, lw=.6); ax.add_patch(plt.Rectangle((j - .34, min(oo, c)), .68, max(abs(c - oo), .002), color=col))
        for k, q in enumerate(o["pts"], 1):
            v = d.arr[tf][1 if s["top"] else 2][q]
            ax.annotate(str(k), (q - a, v), xytext=(0, 9 if s["top"] else -9), textcoords="offset points", ha="center", va="bottom" if s["top"] else "top", fontsize=13, fontweight="bold", color="#7b2fbf")
            ax.plot([q - a], [v], marker="v" if s["top"] else "^", color="#7b2fbf", ms=6, ls="none")
        neck = s["neck_px"]; ax.plot([s["a"] - a, xe + 1], [neck] * 2, color="#b26b00", lw=1.6); ax.text(s["a"] - a, neck, f"型の首の線 {neck:.3f}", color="#b26b00", fontsize=8, va="bottom" if s["top"] else "top")
        ltf = x.tf; lend = d.end[ltf]
        t0 = np.datetime64(x.a_t, "ns"); js = [j for j in range(len(op)) if end[a + j] >= t0]
        ys_line = [val(ltf, x, end[a + j]) for j in js]
        if js:
            ax.plot(js, ys_line, color="#00897b", lw=1.4, ls="-."); ax.text(js[0], ys_line[0], f"場面の線 {o['lv']:.3f}", color="#00897b", fontsize=8, va="top" if s["top"] else "bottom")
        for at_, ap in ((x.a_t, x.a_px), (x.b_t, x.b_px)):
            t = np.datetime64(at_, "ns")
            if end[a] <= t <= T: ax.plot([int(np.searchsorted(end, t, "left")) - a], [float(ap)], marker="s", mfc="none", mec="#00897b", ms=9, ls="none")
        sl, tp = float(r["損切り"]), float(r["利確"])
        ax.plot([xe + 1], [px], marker="*", color="black", ms=12, ls="none")
        span = hi.max() - lo.min(); ys = [lo.min(), hi.max(), px, sl, o["lv"]]; y0, y1 = min(ys) - .1 * span, max(ys) + .1 * span
        if y0 - .5 * span <= tp <= y1 + .5 * span: y0, y1 = min(y0, tp - .05 * span), max(y1, tp + .05 * span)
        for v, label, col in ((px, picture_gate.entry_label(sg, px, sl, tp), "black"), (sl, "損切り", "#c62828"), (tp, "利確", "#2e7d32")):
            if y0 <= v <= y1:
                ax.axhline(v, color=col, lw=.8, ls="--"); ax.text(xe + 2, v, f"{label} {v:.3f}", color=col, va="bottom", fontsize=8)
            else:
                ax.text(xe + 2, y1 if v > y1 else y0, f"{label} {v:.3f}(枠の外)", color=col, va="top" if v > y1 else "bottom", fontsize=8)
        ax.set_ylim(y0, y1); ax.set_xlim(-1, xe * 1.3 + 4)
        ticks = sorted({int(j) for j in np.linspace(0, xe, 4)}); ax.set_xticks(ticks); ax.set_xticklabels([str(end[a + j])[5:16].replace("T", " ") for j in ticks], fontsize=8); ax.tick_params(axis="y", labelsize=8)
        same = "同じ線" if o["gap"] <= .5 + 1e-9 else "別の線"
        ax.set_title(f"{i}  {r['向き']}で入る  型: {X.K38_name[i]}({FOOT[tf]})  型の向きは逆{'  山/底を超えた後' if o['beyond'] else ''}\n場面の線(触れて戻った線): {x['name']}({FOOT[ltf]})\n場面の線と首の線は{same}(差 5分足の普段の幅の{o['gap']:.1f}本分)\n{picture_gate.headline(sg, px, sl, tp)}  {str(T)[:16].replace('T', ' ')} UTC", fontsize=10)
        print(f"DL2C_SIDE_{p:02d}", i, X.K38_name[i], r["向き"], x["name"], same, f"{o['gap']:.2f}", "超えた" if o["beyond"] else "")
    fig.suptitle(f"DL2C_SIDE_{p:02d} 実験・観測専用・入ってよいではない  {what}(主の逆の行から id の sha256 順の6場面。入る時刻より後は描かない)\n紫の番号=型の山/底、茶=型の首の線、緑の一点鎖線=場面の線(□=線を決めた点)、★=入る値段", fontsize=13)
    fig.tight_layout(rect=(0, 0, 1, .95))
    path = OUT / f"DL2C_SIDE_{p:02d}.png"; assert not path.exists(), path
    fig.savefig(path); plt.close(fig)
    Image.open(path).convert("RGB").quantize(96).save(path, optimize=True)
    print(path.name, path.stat().st_size // 1000, "KB")
