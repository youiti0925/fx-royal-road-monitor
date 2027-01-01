"""実験。観測専用 / READY通知不可 / 売買未使用。勝ち負けは計算しない。三角の確かめ後 89 行の最後の 1 枚 -> tables/step_cx2_trirows3.csv.gz。
trirows2 を元に K24=今の抜けの始まり(K28 の外へ出た足)から・K36=K36_turn・利確/倍率/組=step_dw5_main。前の値は K24_brk・K36_kept。
python -B code/step_cx2_trirows3.py build / cut / pics"""
import gzip
import importlib.util
import io
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"; ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import picture_gate as PG


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


K24 = _load("tr3k", "step_cz_k24t.py"); S, K, np, pd = K24.S, K24.K, K24.np, K24.pd
D = _load("tr3db", "step_db_tri.py")
OK, NG, UNK = "○", "×", "まだ"
OUTTAB = TAB / "step_cx2_trirows3.csv.gz"


def rd(f):
    return pd.read_csv(TAB / f, comment="#", dtype=str, keep_default_na=False)


class Ctx:
    def __init__(self):
        self.J = S.Judge(); self.m1, self.c, self.d = D.A.load(); assert str(self.m1.t.max()) < "2024-02-01"
        self.B = rd("step_bl_tri.csv.gz").set_index("id", drop=False)

    def cut(self, T):
        """T より後の分足を消して、判定と線を作り直した物。"""
        o = object.__new__(Ctx); o.B = self.B
        o.m1 = self.m1[self.m1.t < pd.Timestamp(T)].reset_index(drop=True); o.d = D.CY.read.prep(D.CY.read.v5.C(o.m1, pd.Timestamp(T)))
        mm = K.V.minutes(); J = object.__new__(S.Judge); J.B = K.bars(mm[mm.t < pd.Timestamp(T)].reset_index(drop=True)); J.fix = self.J.fix; J.R = {}
        b = J.b5 = J.B["M5"]; assert b["end"][-1] <= np.datetime64(T, "ns")
        J.df = pd.DataFrame(dict(o=b["o"], h=b["h"], l=b["l"], c=b["c"], t=b["end"])); J.atr = S.CD.atr(J.df); J.memo = {}; o.J = J
        return o

    def lines(self, x, tag):
        y = self.B.loc[x["元のid"]]; ln = D.line(self.d, y, tag); b5 = self.J.b5; e5 = self.d.end["M5"]
        return lambda j: float(D.at(ln, self.d.n_at(y.tf, D.CY.read.prev5(self.d, int(np.searchsorted(e5, b5["end"][j], "left"))))))

    def k24(self, x, start=None):
        """x = trirows の 1 行。start = 今の抜けが始まった足の終わり。-> step_cz_k24t.one の答え + 描く材料。"""
        J = self.J; b = J.b5; y = self.B.loc[x["元のid"]]; sg = 1 if x["向き"] == "買い" else -1; T = np.datetime64(x["入る時刻_utc"][:16], "ns")
        tn = self.lines(x, "upper" if sg > 0 else "lower"); n = K.V.n_at(b, T)
        w = max(0.25 * float(J.B[y.tf]["w"][K.V.n_at(J.B[y.tf], T) - 1]), 0.01)
        brk = int(np.searchsorted(b["end"], np.datetime64((start or x["今の抜けの始まり"])[:16], "ns"), "left"))
        assert sg * (b["c"][brk] - tn(brk)) > 0 and sg * (b["c"][brk - 1] - tn(brk - 1)) <= 1e-9, x["id"]
        J.R[x["id"]] = dict(ev=dict(side=x["向き"]))
        J.one = lambda _i, _T: dict(_brk=brk, _n=n, _w=w, _line=tn, _o=dict(K24=UNK))
        return dict(K24.one(J, x["id"], x["入る時刻_utc"][:16]), brk=brk, n=n, w=w, line=tn, sg=sg)


def jst(t):
    return str(np.datetime64(t, "m") + np.timedelta64(9, "h")).replace("T", " ")[5:]


def why(r):
    s = f"今の抜けが始まった足(外へ出た足)より後の 5 分足で、線の帯(±{100 * r['w']:.1f}pips)を見る。"
    if r["_start"] is None:
        return s + "入るまでに帯へ戻った足が無い → まだ"
    t = f"帯に届いた最後の区切り {r['sign2_cluster_start']}〜{r['sign2_cluster_end']}(UTC)。"
    return s + t + (f"反転の足 {r['sign2_t']}({r['sign2_kind']}) → ○" if r["K24_sign2"] == OK else "届いてから入るまで反転の足が無い → ×")


def build():
    X = rd("step_cx2_trirows2.csv.gz"); C = Ctx()
    out = rd("step_cz_k24_tri_out.csv").set_index("id").K24_out; M = rd("step_dw5_main.csv.gz").set_index("id")
    rows = []; changed = []
    for x in X.to_dict("records"):
        i = x["id"]; r = C.k24(x); assert r["K24_sign2"] == out[i], (i, r["K24_sign2"], out[i])
        x["K24_brk"], x["K24"], x["K24_why"] = x["K24"], out[i], why(r)
        x["K36_kept"], x["K36"] = x["K36"], x.pop("K36_turn")
        m = M.loc[i]; assert m["損切り"] == x["損切り"] or abs(float(m["損切り"]) - float(x["損切り"])) < 1e-6
        if abs(float(m["利確"]) - float(x["利確"])) > 1e-6:
            before = dict(x); sg = 1 if x["向き"] == "買い" else -1; E, st, G = float(x["入る値段"]), float(x["損切り"]), float(m["利確"])
            ok, risk, gain, rr = PG.check(sg, E, st, G); sp = float(x["スプレッド"]); net = OK if gain - sp >= 2 * (risk + sp) - 1e-9 else NG
            W = _load("tr3cy", "step_cy_build.py")
            x.update(利確=m["利確"], 倍率=m["倍率"], rr=str(round(rr, 2)), 利確の種類=m["利確の種類"], 利確_pips=str(gain), 利確100pips超=OK if gain > 100 else NG,
                     利確_またぎ回数24h=str(W.A.crossings(C.d, np.datetime64(x["入る時刻_utc"], "ns"), G)), spread_rr=str(round((gain - sp) / (risk + sp), 3)),
                     spread_K56=net, K56_spread=net, K56=OK if ok else NG)
            changed.append((i, {k: (before[k], x[k]) for k in x if before.get(k) != x[k]}))
        x["数える組"] = m["組_合わせ"]; x["held_main"] = "古い"
        for k in ("組_dw5", "利確_dw5", "倍率_dw5"): x.pop(k)
        x["K47_K50_印"] = "古い(BQ が作り直す)"
        for k in ("K22", "K25", "K28", "K33", "K38"):
            assert x[k] == OK, (i, k); x[f"{k}_why"] = "場面を選んだ時の条件なので全部 ○"
        rows.append(x)
    R = pd.DataFrame(rows); assert len(R) == 89
    ee = rd("step_ee_marks.csv.gz").set_index("id").reindex(R.id); assert ee["足の穴"].notna().all()
    for k in ("足の穴", "差が3pips以上", "入った瞬間に損切りの外", "確かめに使った12行"):          # BD の計算。空(付いていない)は ×
        R[k] = [OK if v == OK else NG for v in ee[k]]; assert set(ee[k]) <= {OK, ""}, (k, set(ee[k]))
        print(k, R[k].value_counts().to_dict(), list(R.id[R[k] == OK]))
    for k in ("K39", "K59", "K43_returned"): R[k] = ""                       # 調べていない(型の線引き未決 / 数えた後に書く / 戻りを見ていない)
    head = ("# 実験。観測専用 / READY通知不可 / 売買未使用。三角の確かめ後 89 行(最後の 1 枚)。作り方 code/step_cx2_trirows3.py。勝ち負けは計算していない。"
            "K22・K25・K28・K33・K38 は場面を選んだ時の条件なので全部 ○。K47〜K50 は古い。held_main は古い。調べていない列(K39・K59・K43_returned と線の行だけの列)は空。利確・倍率・数える組は step_dw5_main。\n")
    OUTTAB.write_bytes(gzip.compress((head + R.to_csv(index=False)).encode(), mtime=0))
    for k in ("K24", "K36", "K56", "数える組"):
        print(k, R[k].value_counts().to_dict())
    print("利確が変わった行", changed)


def cut():
    X = rd("step_cx2_trirows3.csv.gz"); C = Ctx(); bad = []
    Y = X.iloc[np.sort(np.random.RandomState(515).choice(len(X), 20, replace=False))]
    for x in Y.to_dict("records"):
        r = C.cut(x["入る時刻_utc"][:16]).k24(x); full = C.k24(x)
        if (r["K24_sign2"], r["sign2_t"], r["sign2_kind"], why(r)) != (x["K24"], full["sign2_t"], full["sign2_kind"], x["K24_why"]): bad.append(x["id"])
        print(x["id"], flush=True)
    print("後の足を消した", len(Y), "行で違い", len(bad), bad)


def pics():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager as fm
    from PIL import Image
    for f in fm.findSystemFonts():
        if "gothic" in f.lower() or "cjk" in f.lower():
            fm.fontManager.addfont(f); plt.rcParams["font.family"] = fm.FontProperties(fname=f).get_name(); break
    X = rd("step_cx2_trirows3.csv.gz"); C = Ctx(); rs = np.random.RandomState(515); pick = []
    for a, b, k in ((UNK, OK, 2), (UNK, NG, 1), (OK, NG, 1)):
        z = X[(X.K24_brk == a) & (X.K24 == b) & (X.印_最後の20 == NG)]
        z = z[~z.入る時刻_utc.isin([p["入る時刻_utc"] for p, _ in pick])].drop_duplicates(["入る時刻_utc", "向き"])
        pick += [(z.iloc[j].to_dict(), f"{a} → {b}") for j in np.sort(rs.choice(len(z), k, replace=False))]
    out = ROOT / "docs/research/v7_scenes/step_cx2"
    for no, (x, change) in enumerate(pick, 1):
        p = out / f"CX2_K24_{no:02d}.png"; v = 1
        while p.exists(): v += 1; p = out / f"CX2_K24_{no:02d}_v{v}.png"
        r = C.k24(x); b = C.J.b5; sg = r["sg"]; n, brk, w, line = r["n"], r["brk"], r["w"], r["line"]
        E, st, G = float(x["入る値段"]), float(x["損切り"]), float(x["利確"])
        bn = int(np.searchsorted(b["end"], np.datetime64(x["brk_t"][:16], "ns"), "left"))
        a = max(min(brk - 45, bn - 10, n - 70), 0); J = range(a, n); xs = np.arange(len(J))        # 反転の足が読める幅まで寄せる
        fig, ax = plt.subplots(figsize=(15, 8.2), dpi=100)
        for i, j in enumerate(J):
            up = b["c"][j] >= b["o"][j]; col = "#e0524a" if up else "#3b6fd1"
            ax.vlines(i, b["l"][j], b["h"][j], color=col, lw=.8); ax.add_patch(plt.Rectangle((i - .35, min(b["o"][j], b["c"][j])), .7, max(abs(b["c"][j] - b["o"][j]), .001), color=col))
        ends = {}
        for tag, word in (("upper", "三角の上の線"), ("lower", "三角の下の線")):
            f = C.lines(x, tag); v_ = [f(j) for j in J]; ax.plot(xs, v_, color="#b7861b", lw=1.6); ends[word] = v_
        band = np.array([line(j) for j in J]); ax.fill_between(xs, band - w, band + w, color="#b7861b", alpha=.15, lw=0)
        lo, hi = min(b["l"][a:n].min(), st, E, *map(min, ends.values())), max(b["h"][a:n].max(), st, E, *map(max, ends.values())); pad = .2 * (hi - lo); lo, hi = lo - pad, hi + pad
        for word, v_ in ends.items(): ax.text(0, v_[0], word, fontsize=10, color="#8a6510", va="bottom")
        if lo < G < hi: ax.axhline(G, color="#2471a3", ls="--", lw=1); ax.text(len(J) + 1, G, f"利確 {G:.3f}", fontsize=10, color="#2471a3", va="center")
        else: ax.text(len(J) + 1, hi if G > hi else lo, f"利確 {G:.3f}\n(絵の外{'↑' if G > hi else '↓'})", fontsize=10, color="#2471a3", va="top" if G > hi else "bottom")
        ax.axhline(E, color="black", lw=.9); ax.text(len(J) + 1, E, f"入る {E:.3f}", fontsize=10, va="center")
        ax.axhline(st, color="#c0392b", ls="--", lw=1); ax.text(len(J) + 1, st, f"損切り {st:.3f}", fontsize=10, color="#c0392b", va="center")

        def mark(j, text, col, dy, below):
            price = b["l"][j] if below else b["h"][j]
            ax.annotate(text, (j - a, price), (max(j - a - int(.3 * len(J)), 2), float(np.clip(price + (-dy if below else dy) * (hi - lo), lo + .04 * (hi - lo), hi - .09 * (hi - lo)))), fontsize=10, color=col, arrowprops=dict(arrowstyle="->", color=col))

        below = sg > 0
        mark(brk, f"外へ出た足 {jst(b['end'][brk])}", "black", .16, not below)
        if r["_signs"]:
            j0 = r["_signs"][0][0]; kinds = {}
            for j, k in r["_signs"]: kinds.setdefault(j, []).append(K24.KIND[k])
            mark(j0, f"反転の印の足 {jst(b['end'][j0])}\n{'・'.join(kinds[j0])}", "#1e8449", .15, below)
            for j in kinds: ax.plot(j - a, b["l"][j] - .02 * (hi - lo) if below else b["h"][j] + .02 * (hi - lo), "^" if below else "v", color="#1e8449", ms=6)
        elif r["_start"] is not None:
            mark(r["_start"], "線の帯に戻った(反転の印の足は無い)", "#7d3c98", .15, below)
        if x["K24_brk"] != x["K24"] and bn < n and bn != brk: mark(bn, f"前の数え始め {jst(b['end'][bn])}", "#888888", .27, not below)
        ax.set_xlim(-2, len(J) + 22); ax.set_ylim(lo, hi)
        tk = xs[::max(len(J) // 8, 1)]; ax.set_xticks(tk); ax.set_xticklabels([jst(b["end"][a + i]) for i in tk], fontsize=9)
        word = {OK: "帯に戻って反転の足がある", NG: "帯に戻ったが反転の足が無い", UNK: "まだ帯に戻っていない"}[x["K24"]]
        ax.set_title(f"実験・観測専用  三角 {x['id']}  {x['向き']}  5分足  入る {jst(x['入る時刻_utc'])}(日本時間)  {PG.headline(sg, E, st, G)}\n"
                     f"K24(抜けた後の戻りと反転) {change}: {word}。金色の帯 = {'上' if sg > 0 else '下'}の線 ±{100 * w:.1f}pips。足は入る時刻までに閉じた物だけ", fontsize=12)
        fig.tight_layout(); buf = io.BytesIO(); fig.savefig(buf, format="png"); plt.close(fig)
        data = buf.getvalue(); q = 256
        while len(data) > 300000:
            o = io.BytesIO(); Image.open(io.BytesIO(buf.getvalue())).convert("RGB").quantize(q).save(o, "PNG", optimize=True); data = o.getvalue(); q //= 2
        p.write_bytes(data); print(p.name, x["id"], change, len(data), why(r))


if __name__ == "__main__":
    dict(build=build, cut=cut, pics=pics)[sys.argv[1]]()
