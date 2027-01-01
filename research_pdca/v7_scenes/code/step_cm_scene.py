"""実験。観測専用 / READY通知不可 / 売買未使用。手順CM: まとめた表から 1 場面を 2 枚で描く。勝ち負けは出さない。
A = 週足・日足・4時間足・1時間足と線。B = 15分・5分・1分足と入る所・損切り・利確、下に45項目の○×と短い理由。
絵の中身は BM3(step_bm3_pics.py)の関数をそのまま使い、答えと値段を tables/step_cm_trades.csv.gz に差し替える。
python -B step_cm_scene.py <id> [...] [--out DIR]。最後の20(FINAL32.md)は描かない。"""
import importlib.util
import re
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sp = importlib.util.spec_from_file_location("cmpics", HERE / "code/step_bm3_pics.py"); P = importlib.util.module_from_spec(sp); sp.loader.exec_module(P)
sp = importlib.util.spec_from_file_location("cmsm", HERE / "code/step_cm_merge.py"); MG = importlib.util.module_from_spec(sp); sp.loader.exec_module(MG)
sp = importlib.util.spec_from_file_location("cmrs", HERE / "code/step_ct_reasons.py"); RS = importlib.util.module_from_spec(sp); sp.loader.exec_module(RS)
picture_gate, plt, np, pd, read = P.picture_gate, P.plt, P.np, P.pd, P.read
from PIL import Image
SCR = MG.SCR


def last20():
    text = (HERE / "FINAL32.md").read_text()
    line = next(s for s in text.splitlines() if s.startswith("- 最後の 20"))
    return set(re.findall(r"\b(?:BL\d{4}|[RX]\d{4})\b", line))


def weekly(d, T):
    """入る時刻までに閉じた日足を週にまとめる(最後の週は途中)。"""
    b = d.n_at("D", T); a = max(d.off.get("D", 0), b - 520)
    t = pd.DataFrame(dict(end=d.end["D"][a:b], o=d.arr["D"][0][a:b], h=d.arr["D"][1][a:b], l=d.arr["D"][2][a:b], c=d.arr["D"][3][a:b]))
    t["w"] = (t.end - pd.Timedelta("1D")).dt.to_period("W-SUN")
    g = t.groupby("w").agg(end=("end", "last"), o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last")).tail(90)
    return tuple(g[k].values for k in ("end", "o", "h", "l", "c"))


def charts(i, v, e, d, m1, outA, tmp):
    """BM3 の chart_picture を1回描かせ、足ごとの枠を2枚に分けて保存する。"""
    got = {}
    close, shrink = P.plt.close, P.shrink
    P.plt.close, P.shrink = (lambda fig: got.update(fig=fig)), (lambda path: None)
    try: P.chart_picture(i, v, e, d, m1, tmp)
    finally: P.plt.close, P.shrink = close, shrink
    fig = got["fig"]; ax = dict(zip(("D", "H4", "H1", "M15", "M5", "M1"), fig.axes[:6]))
    title = fig._suptitle.get_text()
    E = float(e["入る値段"])
    # A: 週・日・4時間・1時間
    w = fig.add_axes([.04, .50, .44, .40]); P.candles(w, weekly(d, np.datetime64(e["入る時刻_utc"], "ns")), "日足")
    w.set_title("週足(日本時間。最後の週は入る前に閉じた日足まで)", fontsize=12, loc="left"); P.hline(w, E, "#000000", "入る値段")
    for k, box in (("D", [.54, .50, .44, .40]), ("H4", [.04, .04, .44, .40]), ("H1", [.54, .04, .44, .40])): ax[k].set_position(box)
    for k in ("M15", "M5", "M1"): ax[k].set_visible(False)
    fig.set_size_inches(18, 11.5); fig.suptitle(title + "\nA:週足〜1時間足と線", fontsize=14)
    fig.savefig(outA, dpi=80); shrink(outA)
    # B の上半分: 15分・5分・1分
    w.set_visible(False)
    for k in ("D", "H4", "H1"): ax[k].set_visible(False)
    for n, k in enumerate(("M15", "M5", "M1")): ax[k].set_visible(True); ax[k].set_position([.035 + n * .325, .14, .29, .69])
    fig.set_size_inches(18, 6.5); fig.suptitle(title + "\nB:15分・5分・1分足と入る所・損切り・利確。下が45項目", fontsize=14)
    fig.savefig(tmp, dpi=80); close(fig)


def table(i, v, e, MAP, tri, tmp, changed):
    notes, save = P.notes, P.shrink

    def noted(v_, tri_, e_):
        q = notes(v_, tri_, e_)
        if v_.get("K38_both2") == "×":
            for k in ("K33", "K38"): q[k] = f"2本がそろった後の点 上{v_.get('both_up_n')}・下{v_.get('both_dn_n')}(各2以上で形がはっきり)。" + q.get(k, "")
        q["K57"] = q.get("K57", "") + ("(記録なし)" if q.get("K57", "").endswith("=") else "")
        for k, was in changed.items(): q[k] = f"[まとめで {was}→{v_.get(k)}] " + q.get(k, "")
        for k in q: q[k] = q[k].replace("【照らし中CC】", "").replace("【照らし中BV】", "")
        return q
    figure = P.plt.figure

    def headed(*a, **k):
        f = figure(*a, **k); text = f.text
        f.text = lambda x, y, s, **kw: text(x, y, "答えは tables/step_cm_trades の値。時刻の表示でUTCと書いた物は日本時間−9時間。[まとめで a→b] は前の表から変わった項目。" if s.startswith("答えは行の時刻") else s, **kw)
        return f
    P.notes, P.shrink, P.plt.figure = noted, (lambda path: None), headed
    try: P.table_picture(i, v, e, MAP, tri, tmp)
    finally: P.notes, P.shrink, P.plt.figure = notes, save, figure


def stack(top, bottom, out):
    a, b = Image.open(top).convert("RGB"), Image.open(bottom).convert("RGB")
    im = Image.new("RGB", (max(a.width, b.width), a.height + b.height), "white"); im.paste(a, (0, 0)); im.paste(b, (0, a.height))
    im.save(out); P.shrink(out)


def fit(path):
    while path.stat().st_size > 300_000:
        im = Image.open(path).convert("RGB"); im = im.resize((int(im.width * .9), int(im.height * .9)), Image.LANCZOS); im.save(path); P.shrink(path)


def main(ids, out):
    assert not set(ids) & last20(), "最後の20は描かない"
    t0 = time.time()
    M = pd.read_csv(HERE / "tables/step_cm_trades.csv.gz", comment="#", dtype=str, keep_default_na=False).set_index("id")
    old = pd.read_csv(HERE / "tables" / MG.pick("数える表"), comment="#", dtype=str, keep_default_na=False).set_index("id")
    CLT = {f: P.table(f).set_index("id") for f in ("step_cl_items.csv.gz", "step_cl_items_tri.csv.gz")}
    MAP = pd.read_csv(P.TAB / "step_bm3_map.csv", dtype=str, keep_default_na=False)
    (SCR / "be").mkdir(parents=True, exist_ok=True); _m1, c = P.S.load(SCR / "be"); d = read.prep(c); P.B.fast_dtw(str(SCR / "be"))
    out.mkdir(parents=True, exist_ok=True); (SCR / "be").mkdir(parents=True, exist_ok=True)
    for i in ids:
        row = M.loc[i].to_dict(); tri = row["形"] == "c"
        v = RS.sources(i)[1]                       # 材料は tables/ から(scratchpad の pickle は要らない)
        cl = CLT["step_cl_items_tri.csv.gz" if tri else "step_cl_items.csv.gz"]
        v.update({k: q for k, q in cl.loc[i].to_dict().items() if q != "" and not k.startswith("time")})       # 短い理由の材料(BM の直し)
        v.update({k: q for k, q in row.items() if k.startswith("K") or k == "pattern_name"})                  # 答えはまとめた表
        e = dict(row, side=row["向き"])
        changed = {k: old.at[i, k] for k in P.pd.read_csv(HERE / "items45.csv", comment="#", dtype=str).id if old.at[i, k] != row[k]}
        A, B, t1, t2 = out / f"{i}_A.png", out / f"{i}_B.png", out / "_tmp_chart.png", out / "_tmp_table.png"
        charts(i, v, e, d, _m1, A, t1); table(i, v, e, MAP, tri, t2, changed); stack(t1, t2, B)
        fit(A); fit(B); t1.unlink(); t2.unlink()
        print(i, A, A.stat().st_size // 1024, "KB", B, B.stat().st_size // 1024, "KB", f"{time.time() - t0:.0f}秒", flush=True)


if __name__ == "__main__":
    a = sys.argv[1:]
    out = Path(a[a.index("--out") + 1]) if "--out" in a else HERE.parents[1] / "docs/research/v7_scenes/step_cm"
    main([x for x in a if re.fullmatch(r"(BL|R|X)\d{4}", x)], out)
