"""実験。観測専用 / READY通知不可 / 売買未使用。手順CX3: 担当の項目(K29 K30 K40 K41 K44 K45 K47〜K50 K52〜K54 K56 K57)の○×を目で確かめる絵。
1枚=1場面。左=入る時刻までの足と根拠の印、右=項目ごとの ○×・測った数・決まり。勝ち負け・後の足は出さない。最後の20は使わない。
読む表は tables/step_cm_trades.csv.gz(中の数える表は step_cm_merge.py の SPEC で差し替わる)。
python -B step_cx3_pics.py pick            くじで場面を選ぶ -> tables/step_cx3_pick.csv, step_cx3_cover.csv
python -B step_cx3_pics.py draw [id ...]   描く(id が無ければ選んだ全部)"""
import functools
import importlib.util
import re
import sys
import textwrap
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"
OUT = HERE.parents[1] / "docs/research/v7_scenes/step_cx3"


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


RS = _load("cx3rs", HERE / "code/step_ct_reasons.py")
MI = _load("cx3mi", HERE.parent / "missing_items/code/items.py")
P, MG = RS.P, RS.MG
picture_gate, plt, np, pd, read = P.picture_gate, P.plt, P.np, P.pd, P.read
ITEMS = "K29 K30 K40 K41 K44 K45 K47 K48 K49 K50 K52 K53 K54 K56 K57".split()
SEED, MAXN, NEED = 20270117, 10, 3
OK, NG = "○", "×"
RULE = dict(
    K29="A=戻りの帯(50〜61.8%)が1時間足ATR1本以内、B=はっきりした首か型の線の抜け、C=役割が変わった帯が近い。3つとも○で○",
    K30="根拠の軸(型・役割の帯)と「戻り50%に届いた」の数が2個以上で○",
    K40="上の足の帯(4時間の戻りの帯・4時間の線・日足の山谷)に重なる、入る向きの反転の足があれば○",
    K41="確認の足に名前(ピン・包み・大陽線など)が付けば○",
    K44="指標の関数を止めて探し直しても、同じ線・同じ足で出れば○(指標だけで入っていない)",
    K45="相場の状態で読み方を変える。トレンド=平均線(順張り)とMACD3点中2点以上が味方で○。レンジはRSI・バンド。スクイーズは「まだ」",
    K47="8項目を全部埋めて記録すれば○(合否ではない)",
    K48="8項目に×が1つも無く、まだ見られない項目も無ければ○",
    K49="ダウ・線・平均線・オシレーター・値動きの5軸で○が3つ以上なら○",
    K50="問1・2・3・5・6 が全部○なら○(問4は記録だけ)",
    K52="入る前に損切りと利確の値段が両方決まっていれば○",
    K53="損切りが根拠の崩れる所(使った山谷の外)にあれば○",
    K54="固定の幅でなく、山谷の外に置いていれば○",
    K56="利確の幅が損切りの幅の2倍以上で○",
    K57="利確が目に見える目標(山谷・キリ番・上の足の線)なら○")


def table():
    return MG.rd("step_cm_trades.csv.gz")


def pick():
    M = table(); ban = last20()
    C = M[(M["数える組"] == "主") & ~M.id.isin(ban)]
    C = C.iloc[np.random.RandomState(SEED).permutation(len(C))].reset_index(drop=True)
    need = {(k, a): min(NEED, int((C[k] == a).sum())) for k in ITEMS for a in (OK, NG)}
    have = {key: 0 for key in need}; got = []; n = {(k, a): int((C[k] == a).sum()) for k in ITEMS for a in (OK, NG)}
    A = [{(k, r[k]) for k in ITEMS if r[k] in (OK, NG)} for r in C[ITEMS].to_dict("records")]
    while len(got) < MAXN:
        gain = [0 if j in got else sum((1 + 20 / n[x]) for x in s if need[x] > have[x]) for j, s in enumerate(A)]      # 少ない答えを先に取る
        j = int(np.argmax(gain))
        if not gain[j]: break
        got.append(j)
        for x in A[j]: have[x] += 1
    pd.DataFrame(dict(no=range(1, len(got) + 1), id=C.id.values[got], 形=C["形"].values[got])).to_csv(TAB / "step_cx3_pick.csv", index=False)
    S = [dict(item=k, main_ok=int((M[M.数える組 == "主"][k] == OK).sum()), main_ng=int((M[M.数える組 == "主"][k] == NG).sum()), pic_ok=have[(k, OK)], pic_ng=have[(k, NG)],
              note="片方の答えしか無い" if not (need[(k, OK)] and need[(k, NG)]) else "3つに足りない" if have[(k, OK)] < NEED or have[(k, NG)] < NEED else "") for k in ITEMS]
    pd.DataFrame(S).to_csv(TAB / "step_cx3_cover.csv", index=False)
    print(pd.DataFrame(S).to_string(index=False)); print("場面", len(got), list(C.id.values[got]))


def last20():
    line = next(s for s in (HERE / "FINAL32.md").read_text(encoding="utf-8").splitlines() if s.startswith("- 最後の 20"))
    out = set(re.findall(r"\b(?:BL\d{4}|[RX]\d{4})\b", line)); assert len(out) == 20
    return out


@functools.lru_cache(maxsize=None)
def setup():
    (MG.SCR / "be").mkdir(parents=True, exist_ok=True)
    m1, c = P.S.load(MG.SCR / "be"); d = read.prep(c); P.B.fast_dtw(str(MG.SCR / "be"))
    bz = MG.rd("step_bz_check.csv.gz").set_index("id")
    return m1, d, bz


def texts(i, row, v, e, q, bz):
    """項目 -> 測った数(元の表の値)。"""
    g = lambda k, d="-": v.get(k) or d
    t = {}
    if i in bz.index:
        z = bz.loc[i]; t["K29"] = f"A(帯)={z.K29_A} 帯{z.K29_A_lo or '無し'}〜{z.K29_A_hi} 近い={z.K29_A_near or '-'} / B(型)={z.K29_B} / C(役割)={z.K29_C} 帯{g('C_lo', '無し')}〜{g('C_hi', '')}"
    else: t["K29"] = g("K29_why", "三角の行: 元の表に内訳の文が無い")
    t["K30"] = f"型と役割の軸={g('k30_BC', '記録なし')} 戻り50%到達={g('k31C_reach50_fix', '記録なし')}(戻り{g('k31C_depth_fix')}) → {g('k30C_n')}個"
    t["K40"] = re.sub(r"^.*?を見た(K24の線の帯とは別)。", "", q["K40"])
    t["K41"] = g("K41_why", q["K41"])
    t["K44"] = g("K44_why", q["K44"])
    t["K45"] = g("K45_why", q["K45"]) + f" / MACD3点 ゼロの側{g('k45_macd_zero')} 交差{g('k45_macd_cross')} 棒{g('k45_macd_hist')}"
    C = MG.TB.C
    t["K47"] = q["K47"]
    t["K48"] = q["K48"]
    t["K49"] = " ".join(f"{k}{g('K49_' + k)}({g('K49_' + k + '_why', '')[:34]})" for k in C.AXES)
    t["K50"] = " ".join(f"問{k[0]}{g('K50_' + k)}({g('K50_' + k + '_why', '')[:30]})" for k in C.QS)
    for k in ("K52", "K53", "K54", "K56", "K57"): t[k] = q[k]
    return t


def draw(i):
    m1, d, bz = setup()
    row, v, e, q = RS.reasons(i)
    got = {}; close, shrink = plt.close, P.shrink
    plt.close, P.shrink = (lambda fig: got.update(fig=fig)), (lambda path: None)
    tmp = MG.SCR / "cm" / "cx3_tmp.png"; tmp.parent.mkdir(parents=True, exist_ok=True)
    try: P.chart_picture(i, v, e, d, m1, tmp)
    finally: plt.close, P.shrink = close, shrink
    fig = got["fig"]; ax = dict(zip(("D", "H4", "H1", "M15", "M5", "M1"), fig.axes[:6]))
    T = np.datetime64(e["入る時刻_utc"], "ns"); Tr = np.datetime64(v["time_utc"], "ns"); sg = 1 if e["side"] == "買い" else -1
    num = lambda k: float(v[k]) if v.get(k) not in (None, "", "-") else None
    for k in ("D", "M1"): ax[k].set_visible(False)
    for k, box in (("H4", [.028, .690, .275, .245]), ("H1", [.333, .690, .275, .245]), ("M15", [.028, .385, .275, .245]), ("M5", [.333, .385, .275, .245])):
        ax[k].set_position(box)
    # 根拠の印を足す
    lo, hi = num("C_lo"), num("C_hi")
    if lo is not None and hi is not None:
        for k in ("H4", "H1", "M15"):
            y0, y1 = ax[k].get_ylim()
            if lo < y1 and hi > y0:
                ax[k].axhspan(lo, max(hi, lo + (y1 - y0) * .004), color="#ab47bc", alpha=.13); ax[k].set_ylim(y0, y1)
                P.label(ax[k], 1, max(lo, y0), f"桃色=役割が変わった帯 {lo:.2f}〜{hi:.2f}(K29のC)", "#6a1b9a", 8.5)
    for px, color, name in ((num("B_lo"), "#ef6c00", "型の首(K29のB)"), (num("K54_swing_px") or num("s6_swing_px"), "#795548", "使った山谷(K53・K54)"), (num("stop_recent_ext"), "#9e9e9e", "直近の端(K53の印)")):
        if px is not None:
            for k in ("M15", "M5"): P.hline(ax[k], px, color, name, ":", 1.4, 0)
    # 指標の段(K45)。場面の足
    tf = v.get("tf") if v.get("tf") in ("M5", "M15", "H1") else "M15"
    bars = P.B.C.bars(d, tf, T); I = MI.indicators(bars); n = 110
    c, mac, sig, his, s20, s75 = (np.asarray(x, float)[-n:] for x in (bars.c, I["mac"], I["sig"], I["his"], I["s20"], I["s75"]))
    x = np.arange(len(c))
    a = fig.add_axes([.028, .215, .58, .125]); a.plot(x, c, color="#000", lw=1, label="終値"); a.plot(x, s20, color="#e65100", lw=1, label="SMA20"); a.plot(x, s75, color="#1565c0", lw=1, label="SMA75")
    a.plot(x, np.asarray(I["up"], float)[-n:], color="#999", lw=.6); a.plot(x, np.asarray(I["dn"], float)[-n:], color="#999", lw=.6, label="BB±2σ")
    a.set_title(f"指標の段(K45・K49・K50の問4): {P.TFN[tf]}。右端=入る前に閉じた足。RSI={float(I['rsi'].iloc[-1]):.1f}", fontsize=12, loc="left"); a.legend(fontsize=9, loc="upper left", ncol=4)
    b = fig.add_axes([.028, .055, .58, .125]); b.bar(x, his, color=np.where(his >= 0, "#c0392b", "#1a5fb4"), width=.7); b.plot(x, mac, color="#000", lw=1, label="MACD"); b.plot(x, sig, color="#e65100", lw=1, label="シグナル")
    b.axhline(0, color="#777", lw=.8); b.legend(fontsize=9, loc="upper left", ncol=2)
    for z in (a, b): z.tick_params(labelsize=9); z.set_xlim(-1, len(x) + 3)
    # 右の文
    t = texts(i, row, v, e, q, bz); y = .945
    for k in ITEMS:
        ans = row[k]; color = {OK: "#006400", NG: "#b00000"}.get(ans, "#444")
        fig.text(.628, y, f"{k} {ans}", fontsize=13, va="top", color=color, fontweight="bold")
        body = textwrap.wrap("数: " + str(t[k]), 55)
        if len(body) > 4: body = body[:4]; body[-1] = body[-1][:-1] + "…"
        rule = textwrap.wrap("決まり: " + RULE[k], 55)
        fig.text(.682, y, "\n".join(body), fontsize=10.5, va="top", linespacing=1.15)
        y -= .0134 * len(body)
        fig.text(.682, y, "\n".join(rule), fontsize=9.5, va="top", color="#555", linespacing=1.15)
        y -= .0125 * len(rule) + .0045
    head = picture_gate.headline(sg, *(float(e[k]) for k in ("入る値段", "損切り", "利確")))
    base = MG.pick("数える表")
    fig.set_size_inches(23, 15)
    fig.suptitle(f"CX3 {i} {str(np.datetime64(T, 'm') + P.JST).replace('T', ' ')}(日本時間)に {e['side']}で入る形  {head}\n実験・観測専用・入ってよいではない。入る前に閉じた足だけ。数える表={base}。測った数は場面の時刻の表の値。", fontsize=14)
    OUT.mkdir(parents=True, exist_ok=True); path = OUT / f"CX3_{i}.png"
    fig.savefig(path, dpi=75); close(fig); P.shrink(path)
    while path.stat().st_size > 300_000:
        from PIL import Image
        im = Image.open(path).convert("RGB"); im.resize((int(im.width * .92), int(im.height * .92)), Image.LANCZOS).save(path); P.shrink(path)
    print(i, path, path.stat().st_size // 1024, "KB", flush=True)
    return y


if __name__ == "__main__":
    if sys.argv[1] == "pick": pick()
    else:
        ids = sys.argv[2:] or list(pd.read_csv(TAB / "step_cx3_pick.csv").id)
        assert not set(ids) & last20()
        for i in ids:
            y = draw(i)
            if y < 0: print("右の文が下にはみ出した", i, y)
