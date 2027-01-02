"""実験。観測専用 / READY通知不可 / 売買未使用。手順FR3: 直した後の絵を設計役がまだ見ていない不具合の絵。勝ち負けは読まない。
答え・理由・印の時刻と値段は、答えを決めた表の列(step_fj3_pics の Book)から取る。描く時に答えを計算し直さない。
python3 -B code/step_fr3_pics.py [--cache パス] [--only D01 D31]   置き場所 docs/research/v7_scenes/step_fr/FR3_NN.png(上書きしない)
K29 K30 K47 K49 K50 はつないだ後に答えが出る。出た後に step_fj3_pics.py cell 項目:id で描く。"""
import re, sys, tempfile
from pathlib import Path
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]; ROOT = H.parents[1]
sys.path.insert(0, str(H / "code")); sys.path.insert(0, str(ROOT / "scripts"))
import picture_gate as PG
import warnings
import step_fj3_pics as F
np, pd, plt, Image, T = F.np, F.pd, F.plt, F.Image, F.T
warnings.filterwarnings("ignore", message="More than 20 figures")
OUT = ROOT / "docs/research/v7_scenes/step_fr"; LIST = T / "step_fr3_list.csv"
FEET = dict(週="W", 日="D", **{"4時間": "H4", "1時間": "H1", "15分": "M15", "5分": "M5"})
SW = re.compile(r"(週|日|4時間|1時間|15分|5分)=(\S+?)\(山([\d.]+)→([\d.]+) 谷([\d.]+)→([\d.]+)\)")


def swings(B, i):
    """K15 の理由の列にある、足ごとの 2 つの山と谷の値段。-> {足の言葉: (形, 山1, 山2, 谷1, 谷2)}"""
    return {f: (w, float(a), float(b), float(c), float(d)) for f, w, a, b, c, d in SW.findall(B.why("K15", i))}


def words(B, i):
    q = B.rec("step_dl_detail", i)
    return {f: q.get("K13_" + t, "") for f, t in FEET.items()} if q else {}


def d01(c):
    m = re.search(r"型の線 (\S{16})〜(\S{16})", c.why)
    F.k17(c)
    if not m: return
    d = c.B.d; ax = c.ax; js = [c.pos(t) for t in m.groups()]
    if min(js) < 0: return
    pr = c.h if c.sg > 0 else c.l; v = [float(pr[j]) for j in js]
    ax.plot([js[0], len(c.h) - 1], [v[0], v[0] + (v[1] - v[0]) * (len(c.h) - 1 - js[0]) / (js[1] - js[0])], color="#7c3aed", lw=1.5)
    ax.plot(js, v, "o", mfc="none", mec="#7c3aed", ms=13, mew=2)
    c.missing[:] = []; c.notes.append("紫の線 = 理由の 2 つの時刻の足の" + ("高値" if c.sg > 0 else "安値") + "を結んで右へ延ばした物(線の値段の列は無い)")


def d13(c): F.k31(c)


def d22(c):
    F.k56(c); c.fig.text(.5, .80, PG.headline(c.sg, c.E, c.st, c.tp), ha="center", fontsize=13, fontweight="bold", color="#b91c1c")


def d27(c):
    F.k27(c); q = c.B.rec("step_fo_cols", c.i)
    c.table([(w, q.get(k, "")) for w, k in (("ためる(次の次で確かめ)", "K27_step10"), ("値幅が縮んだ", "K27_値幅が縮んだ"), ("線の向こうに注文", "K27_線の向こうに注文"), ("上の足と同じ向き", "K27_上の足と同じ向き"))], y=.125, fs=11, step=.028, widths=(.24,))
    c.ax.set_position([.065, .24, .9, .46])


def d28(c):
    s = swings(c.B, c.i); w = words(c.B, c.i); q = s["1時間"]
    c.chart("H1", vals=list(q[1:]), keep=96); c.entry()
    for x, n, col, va in zip(q[1:], ("前の山", "後の山", "前の谷", "後の谷"), ("#f97316", "#b91c1c", "#0ea5e9", "#1d4ed8"), ("bottom", "top", "bottom", "top")): c.hl(x, n, col, ":", va)
    c.notes.append(f"1時間足: 山の差 {abs(q[2]-q[1])*100:.1f}pips・谷の差 {abs(q[4]-q[3])*100:.1f}pips → 形の言葉 = {w.get('1時間足', w.get('1時間',''))}(値段は K15 の理由の列)")


BROKE = r"{}=崩れた\((山|谷) ([\d.]+) を終値で(超えた|割った)。([\d\-T:]{{16}})\)"


def d37(c, foot):
    m = re.search(BROKE.format(foot), c.why) or re.search(BROKE.format(foot), c.B.why("K15", c.i))
    kind, lv, how, t = m.groups()
    c.chart(FEET[foot], times=[t], vals=[lv], keep=80); c.entry()
    c.hl(lv, f"越えられた{kind}", "#b91c1c", "-"); c.vline(t, f"終値で{how}足", "#b91c1c")
    c.notes.append(f"{foot}足の形の言葉 = {words(c.B, c.i)[foot]}({kind} {lv} を終値で{how}。値段と時刻は K15 の理由の列)")


def d31(c):
    F.k31(c); q = c.B.rec("step_fa_cols", c.i)
    a, b = float(q["K31_波の始点"]), float(q["K31_波の終点"]); lv = b + (a - b) * .786
    c.ax.axhline(lv, color="#b91c1c", lw=1.4, ls="--"); c.ax.text(0, lv, f"78.6% 戻り {lv:.3f}(始点と終点の列から引いた目安)", color="#b91c1c", fontsize=9.5, va="bottom")


def d33(c):
    w = c.why; bands = re.findall(r"(4時間足|日足)の戻りの帯\(([\d.]+)〜([\d.]+)\)", w); lines = re.findall(r"(4時間足|日足)の線\(([\d.]+)\)", w)
    c.chart("H4", vals=[float(x) for b in bands for x in b[1:]] + [float(v) for _n, v in lines], keep=120); c.entry()
    for n, lo, hi in bands: c.ax.axhspan(float(lo), float(hi), color="#a855f7", alpha=.2); c.notes.append(f"紫の帯 = {n}の戻りの帯 {lo}〜{hi}")
    for n, v in lines: c.hl(v, n + "の線", "#b45309" if n == "日足" else "#7c3aed", "-")


def d42(c): F.k24(c)


def d54(c):
    F.k25(c); q = c.B.rec("step_fa_cols", c.i); t = q.get("K25_抜けの時刻", "")
    if t: c.vline(t.split(" / ")[0][:16], "抜けた足", "#b91c1c")
    c.notes.append(f"入る向き={c.r['向き']}・線の状態={q.get('K25_state') or '-'}")


def d55(c):
    F.k06(c); q = c.B.rec("step_fa_cols", c.i)
    if q["K06_印"] == "急落" and q["K06_下げATR"] == q["K06_上げATR"]:
        c.why = c.why.replace("下げが大きいので", "下げと上げが同じ 1 本の足で、その足が陰線なので")


def d63(c):
    F.k01(c); q = c.B.rec("step_fo_cols", c.i)
    c.fig.text(.05, .22, f"味方の数 {q['K01_味方の数']} ・ 逆の数 {q['K01_逆の数']}", fontsize=16, fontweight="bold")


def d46(c):
    F.k24(c); p = c.B.rec("step_co_points", c.i)
    c.notes.append("紫の線 1 本で、抜けを決めた足と戻って返した足を見ている" + (f"(点の表の線の値段 A〜D = {p['A_line_px']}・{p['B_line_px']}・{p['C_line_px']}・{p['D_line_px']})" if p else ""))


def answer_rows(B, k, cond, n=2, used=()):
    """主の行(伏せを除く)を id の順に、条件に合う n 件。互いに 24 時間以上離す。"""
    out = []
    for i in B.ids:
        if i in used or not cond(i): continue
        t = np.datetime64(B.main.at[i, "入る時刻_utc"])
        if all(abs((t - np.datetime64(B.main.at[j, "入る時刻_utc"])) / np.timedelta64(1, "h")) >= 24 for j in out): out.append(i)
        if len(out) == n: break
    return out


def specs(B):
    """-> [(不具合, 項目, ids, 描き方, 見る所)]"""
    A, W = B.ans, B.why
    one = lambda k, c: answer_rows(B, k, c, 1)
    st = lambda i: (B.rec("step_fa_cols", i) or {}).get("K25_state", "")
    K06 = lambda i: (B.rec("step_fa_cols", i) or {}).get("K06_印", "")
    K24 = lambda i: B.rec("step_fd_cols", i) or {}
    fo = lambda i: B.rec("step_fo_cols", i) or {}
    sw = lambda i: swings(B, i)
    near = lambda i: "1時間" in sw(i) and min(abs(sw(i)["1時間"][2] - sw(i)["1時間"][1]), abs(sw(i)["1時間"][4] - sw(i)["1時間"][3])) <= .0101
    broke = lambda i, f: words(B, i).get(f) == "崩れた" and re.search(BROKE.format(f), W("K15", i))
    rows = []
    add = lambda d, k, ids, fn, see: rows.append((d, k, ids, fn, see))
    add("D01", "K17", one("K17", lambda i: A("K17", i) == "○" and "型の線" in W("K17", i) and B.main.at[i, "向き"] == "買い") + one("K17", lambda i: A("K17", i) == "○" and "型の線" in W("K17", i) and B.main.at[i, "向き"] == "売り"), d01, "紫の線が型の辺の上を通り、理由の○と合うか")
    add("D53", "K17", answer_rows(B, "K17", lambda i: A("K17", i) == "○" and "終わり側" in W("K17", i) and "型の線" in W("K17", i)), d01, "一番外が線の終わり側でも○になっているか")
    add("D13", "K31", one("K31", lambda i: A("K31", i) == "○") + one("K31", lambda i: "帯(" in W("K31", i) and B.main.at[i, "向き"] == "売り"), d13, "波の始点が、枠の中でその波の端になっているか")
    add("D31", "K31", answer_rows(B, "K31", lambda i: "失効" in W("K31", i)), d31, "赤い 78.6% の線を終値で越えた後なので×か")
    add("D09x", "", [], None, "")
    rows.pop()
    M = B.X.M; nm = [i for i in M.index if M.at[i, "組_合わせ"] == "落ちた(数えない)" and M.at[i, "形"] == "e2" and i not in B.hid and A("K56", i) == "×" and float(M.at[i, "倍率"]) > .5]
    add("D22", "K56", [nm[0], nm[len(nm) // 2]], d22, "×の絵の一番上に「見送り」と出ているか")
    add("D24", "K27", one("K27", lambda i: A("K27", i) == "○") + one("K27", lambda i: A("K27", i) == "×" and fo(i).get("K27_線の向こうに注文") == "×"), d27, "抜けの 3 つの印が 1 つずつ出て、答えと合うか")
    add("D62", "K08", one("K08", lambda i: A("K08", i) == "×" and re.search(r"週下", W("K08", i)) and B.main.at[i, "向き"] == "買い") + one("K08", lambda i: A("K08", i) == "×" and "4時間様子見" in W("K08", i) and "1時間様子見" in W("K08", i)), F.k08, "週足・1時間足の向きが出て、逆・様子見が×か")
    add("D28", "K13", answer_rows(B, "K13", near), d28, "差 1pip 以下の山か谷がある足を上・下と読んでいないか")
    a = one("K13", lambda i: broke(i, "4時間")); b = answer_rows(B, "K13", lambda i: broke(i, "1時間"), 1, used=a)
    add("D37", "K13", a, lambda c: d37(c, "4時間"), "4時間足の谷(山)を終値で越えたので「崩れた」か")
    add("D37", "K13", b, lambda c: d37(c, "1時間"), "1時間足の谷(山)を終値で越えたので「崩れた」か")
    add("D33", "K09", answer_rows(B, "K09", lambda i: A("K09", i) == "○" and "戻りの帯" in W("K09", i)), d33, "紫の帯が、今も割れていない波の戻りの所にあるか")
    add("D34", "K09", one("K09", lambda i: A("K09", i) == "○" and W("K09", i).count("の線(") >= 2 and "4時間足の線" in W("K09", i)), d33, "届いた物の名前と値段が理由から読めるか")
    add("D34", "K08", one("K08", lambda i: A("K08", i) == "×" and "下(形" in W("K08", i) and B.main.at[i, "向き"] == "買い"), F.k08, "×の時、どの足が逆かが文で読めるか")
    add("D40", "K41", one("K41", lambda i: A("K41", i) == "○" and K24(i).get("K41_name") == "上ヒゲピンバー" and K24(i).get("K41_bar_t")) + one("K41", lambda i: A("K41", i) == "○" and K24(i).get("K41_name") == "下ヒゲピンバー" and K24(i).get("K41_bar_t")), F.k41, "囲んだ足の形が、入る向きと同じ側のヒゲか")
    add("D42", "K24", one("K24", lambda i: A("K24", i) == "○" and K24(i).get("K24_break_state") == "戻って返した" and float(K24(i).get("K24_away_pips") or 0) >= 10) + one("K24", lambda i: A("K24", i) == "×" and K24(i).get("K24_break_state") == "戻って返した"), d42, "抜けた後に戻って返した時点で○×が付いているか")
    add("D46", "K24", answer_rows(B, "K24", lambda i: A("K24", i) == "○" and K24(i).get("K24_break_state") == "戻って返した" and K24(i).get("k28_dec_t") and B.rec("step_co_points", i) and B.rec("step_co_points", i)["kind"] == "水平" and float(K24(i).get("K24_away_pips") or 0) >= 8 and i > "R1000"), d46, "抜けた線と戻って返した線が同じ 1 本か")
    add("D54", "K25", one("K25", lambda i: st(i) == "逆へ抜けた" and A("K25", i) == "×" and B.main.at[i, "形"] == "e2") + one("K25", lambda i: st(i) == "同じ向きへ抜けた" and A("K25", i) == "○" and B.main.at[i, "形"] == "e2"), d54, "抜けた辺が入る向きと逆なら×、同じなら○か")
    add("D55", "K06", one("K06", lambda i: K06(i) == "急落") + one("K06", lambda i: K06(i) == "急騰" and B.main.at[i, "向き"] == "売り"), d55, "急落の印は×、急騰の売りは別扱いで○か")
    add("D63", "K01", one("K01", lambda i: B.main.at[i, "形"] == "e2" and A("K01", i) == "×" and fo(i).get("K01_逆の数") == "3") + one("K01", lambda i: B.main.at[i, "形"] == "e2" and A("K01", i) == "○" and fo(i).get("K01_逆の数") == "0"), d63, "逆が多ければ×、味方が多ければ○か")
    return rows


def save_page(cells, no):
    with tempfile.TemporaryDirectory() as td:
        ims = []
        for n, f in enumerate(cells):
            p = Path(td) / f"{n}.png"; f.savefig(p); ims.append(Image.open(p).convert("RGB")); plt.close(f)
        w, h = ims[0].size; page = Image.new("RGB", (w * 2 + 6, h * ((len(ims) + 1) // 2) + 6), "#555")
        for n, im in enumerate(ims): page.paste(im, ((w + 6) * (n % 2), (h + 6) * (n // 2)))
    path = OUT / f"FR3_{no:02d}.png"
    assert not path.exists(), path
    for colors in (96, 48, 32, 16):
        page.quantize(colors).save(path, optimize=True)
        if path.stat().st_size <= 300_000: break
    assert path.stat().st_size <= 300_000
    return path


def main():
    av = sys.argv[1:]; cache = None; only = None
    if "--cache" in av: j = av.index("--cache"); cache = av[j + 1]; del av[j:j + 2]
    if "--only" in av: j = av.index("--only"); only = set(av[j + 1:]); del av[j:]
    B = F.Book(cache)
    cells, log = [], []
    no = 10 if only else 1          # 描き直しは FR3_10 から(消した番号は使い回さない。ある番号は飛ばす)
    while (OUT / f"FR3_{no:02d}.png").exists(): no += 1
    for d, k, ids, fn, see in specs(B):
        if only and d not in only: continue
        if len(ids) < (1 if d in ("D34", "D37") else 2): print(d, k, "場面が足りない", ids)
        for i in ids:
            assert i not in B.hid, ("伏せの行", i)
            c = F.Cell(B, k, i); fn(c)
            c.why = re.sub(r"step_\w+ の列 \w+\(([^)]*)\)。前の答え=[○×]: ", r"(\1)。", c.why)   # 読む人に分からない列の名前は出さない
            c.notes.insert(0, f"【{d}】見る所: {see}")
            cells.append(c.finish()); log.append([d, k, i, see, c.ans])
    for n in range(0, len(cells), 4):
        path = save_page(cells[n:n + 4], no); no += 1
        print(path.name, path.stat().st_size // 1000, "KB", [(x[0], x[2], x[4]) for x in log[n:n + 4]])
        for x in log[n:n + 4]: x.append(path.name)
    old = pd.read_csv(LIST, dtype=str, keep_default_na=False, comment="#") if LIST.exists() else pd.DataFrame(columns=["不具合", "項目", "id", "絵", "見る所"])
    new = pd.DataFrame([dict(不具合=x[0], 項目=x[1], id=x[2], 絵=x[5], 見る所=x[3]) for x in log], columns=old.columns)
    old = old[~((old["不具合"] + old["項目"]).isin(new["不具合"] + new["項目"]))]
    later = [] if "D19" in set(old["不具合"]) else [("D19", "K29 K30"), ("D37", "K47 K49 K50"), ("D42", "K29")]
    extra = pd.DataFrame([dict(不具合=a, 項目=b, id="", 絵="", 見る所="つないだ後(答えがまだ無い)") for a, b in later], columns=old.columns)
    LIST.write_text("# 実験。観測専用。手順FR3 の絵の一覧。勝ち負けは無い。\n" + pd.concat([old, new, extra]).to_csv(index=False), encoding="utf-8")


if __name__ == "__main__":
    main()
