"""実験。観測専用 / READY通知不可 / 売買未使用。手順BG の絵6枚: 場面の時刻・発言の時刻・引用。値段は場面の時刻までの5分足だけ。
python3 -B step_bg_pics.py -> docs/research/v7_scenes/step_bg/BG_01〜06.png, tables/step_bg_key.csv"""
import importlib.util
import sys
import textwrap
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
RP = HERE.parent


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


BM = _load("bg_bm", HERE / "code/step_bd_more.py")
BT = _load("bg_tab", HERE / "code/step_bg_table.py")
AO = _load("bg_ao", HERE / "code/step_ao_pics.py")
G, S, read, np, pd, CACHE, TAB = BM.G, BM.S, BM.read, BM.np, BM.pd, BM.CACHE, BM.TAB
plt, jst, JST = AO.plt, AO.jst, AO.JST
D5 = BT.G
OUT = RP.parent / "docs/research/v7_scenes/step_bg"
H = pd.Timedelta("1h")


def pick(R, r, w):
    """種で混ぜて1枚ずつ。24時間以上離す。"""
    rng = np.random.default_rng(20270103); got = []
    new = (R.time_utc < "2022-08-31") | (R.time_utc >= "2023-03-02")
    timed = R.remarks_60m.fillna("") != ""
    ids = set(w[w.quote_ja.notna() & (w.quote_ja != "")].event_id)
    fxdays = set(r[(r.org == "MOF") & r.event_id.isin(ids) & r.event_id.str.startswith("N")].date_local)
    sets = (("K02○・近くに時刻の分かる発言", new & (R.K02_2y == "○") & timed), ("K02○・近くに発言なし", new & (R.K02_2y == "○") & ~timed),
            ("K02分からない(時刻不明の発言)", new & (R.K02_2y == "分からない") & (R.side == "買い") & R.K02_2y_why.str.contains("MOF")),
            ("K02×(大臣会見を集めていない)", new & (R.K02_2y == "×") & (R.mof_gap_k02 == 1)),
            ("K05○・為替の文あり", (R.side == "買い") & (R.K05_2y == "○") & (R.time_utc >= "2023-03-31") & (R.time_utc.str[:10].isin(fxdays))),
            ("憂慮で答えが変わる" if (R.K05_2y != R.K05_2y_yuryo).any() else "K05×(強い言葉)", (R.K05_2y != R.K05_2y_yuryo) if (R.K05_2y != R.K05_2y_yuryo).any() else (R.K05_2y == "×")))
    T = pd.to_datetime(R.time_utc)
    for lab, m in sets:
        for i in rng.permutation(np.flatnonzero(m.values)):
            if all(abs(T[i] - T[j]) >= 24 * H for _l, j in got):
                got.append((lab, int(i))); break
        else: print("該当なし", lab)
    return got


def cut_at(q):
    k = q.find("憂慮")
    a = max(0, k - 35) if k >= 0 else 0
    return ("…" if a else "") + q[a:a + 70] + ("…" if len(q) > a + 70 else "")


def main(R=None, data=None, chooser=None, start=0, keyfile="step_bg_key.csv"):
    ONLY = [a for a in sys.argv[1:] if a.startswith("BG_")]
    OUT.mkdir(parents=True, exist_ok=True)
    m1, c = S.load(CACHE); assert str(m1.t.max()) < BM.END; d = read.prep(c)
    if R is None:
        R = pd.read_csv(TAB / "step_bg_table.csv.gz", comment="#", keep_default_na=False)
        _r0, _w0, r, w, e, _iv = BT.new_data()
    else:
        r, w = data
    key = []
    for k, (lab, i) in enumerate(chooser(R) if chooser else pick(R, r, w), start):
        x = R.iloc[i]; T = pd.Timestamp(x.time_utc); name = f"BG_{k + 1:02d}"
        if ONLY and name not in ONLY: continue
        o, h, l, cl, end = G.bars(d, "M5", np.datetime64(T, "ns")); n = len(cl)
        t0 = T - 30 * H
        a = int(np.searchsorted(end, np.datetime64(t0, "ns"))); a = min(a, n - 150)
        fig = plt.figure(figsize=(16, 13)); ax = fig.add_axes([.05, .49, .92, .39])
        for j in range(a, n):
            col = "#0a8a3a" if cl[j] >= o[j] else "#c22"
            ax.vlines(j - a, l[j], h[j], color=col, lw=.6); ax.add_patch(plt.Rectangle((j - a - .35, min(o[j], cl[j])), .7, max(abs(cl[j] - o[j]), 1e-4), color=col, lw=0))
        m = n - a; ax.set_xlim(-2, m + 14)
        pos = lambda t: int(np.searchsorted(end[a:n], np.datetime64(t, "ns")))
        ax.axvline(m - 1, color="black", lw=1.6); ax.text(m - 1, ax.get_ylim()[1], " 場面の時刻", va="top", fontsize=12)
        step = max(1, m // 8); ax.set_xticks(range(0, m, step)); ax.set_xticklabels([jst(end[a + j]) for j in range(0, m, step)], fontsize=10)
        lines = []
        first = pd.Timestamp(end[a])
        q = r[r.start.notna() & (r.start >= first) & (r.start <= T)]
        for z, y in enumerate(q.itertuples()):
            ax.axvline(pos(y.start), color="#6a1b9a", lw=1.2, ls="--"); ax.text(pos(y.start), ax.get_ylim()[0], f"{y.event_id} {y.org}", rotation=90, fontsize=10, color="#6a1b9a", va="bottom")
            lines.append(f"{y.event_id} {jst(y.start)}(日本時間) {y.org} {y.speaker[:28]}「{y.title[:46]}」")
        days = {str((T + pd.Timedelta(hh, "h")).date()) for hh in (-24, 0, 9)}
        unk = r[r.start.isna() & r.date_local.isin(days)]
        for y in unk.itertuples():
            lines.append(f"{y.event_id} {y.date_local}(時刻不明) {y.org} {y.speaker[:28]}「{y.title[:46]}」")
        ids = list(q.event_id) + list(unk.event_id)
        quotes = []
        for y in w[w.event_id.isin(ids) & w.quote_ja.notna() & (w.quote_ja != "")].itertuples():
            # 時刻の分かる発言の文は終わりが場面より前の物だけ。時刻不明は「いつ知れたか分からない」と書く
            if pd.notna(y.stop) and y.stop > T: continue
            quotes.append(f"{y.event_id}{'(時刻不明)' if pd.isna(y.stop) else ''}「{cut_at(y.quote_ja)}」")
        ax.set_title(f"5分足(日本時間) 場面の時刻まで。紫の点線=時刻の分かる発言の始まり", loc="left", fontsize=12)
        fig.text(.02, .972, f"{name}  手順BG  実験・観測専用・入ってよいではない   {x.src} {x.id} {x.side}  場面 {str(T + pd.Timedelta('9h'))[:16]}(日本時間)   選んだ訳: {lab}", fontsize=12, color="#b00")
        if "K02_bg1" in R.columns:
            fig.text(.02, .950, f"K02 元={x.K02_old}→1回目={x.K02_bg1}→今={x.K02_2y}   K05 元={x.K05_old}→1回目={x.K05_bg1}→今={x.K05_2y}   憂慮の列={x.K05_2y_yuryo}", fontsize=12)
        else:
            fig.text(.02, .950, f"K02 前={x.K02_old} → 新={x.K02_2y}     K05 前={x.K05_old} → 新={x.K05_2y}     憂慮を足した別の列={x.K05_2y_yuryo}", fontsize=15)
        if "K05_announced" in R.columns:
            fig.text(.78, .950, f"K05_announced={x.K05_announced}", fontsize=15, color="#b00")
        fig.text(.02, .930, textwrap.shorten("K02の訳: " + str(x.K02_2y_why), 112), fontsize=11)
        fig.text(.02, .915, textwrap.shorten("K05の訳: " + str(x.K05_2y_why), 112), fontsize=11)
        y = .455
        if "K05_announced" in R.columns and x.announced_event:
            fig.text(.02, y, textwrap.shorten("K05_announced の理由: " + x.K05_announced_why, 120), fontsize=12, color="#b00"); y -= .026
        fig.text(.02, y, "絵の中と、この日前後の時刻不明の発言:", fontsize=13); y -= .022
        for s in (lines or ["(集めた中には無い)"])[:8]:
            fig.text(.03, y, s, fontsize=11); y -= .019
        y -= .008; fig.text(.02, y, "引用(為替の文。場面より後に終わる会見の文は出さない):", fontsize=13); y -= .022
        for s in (quotes or ["(無い)"])[:10]:
            fig.text(.03, y, s, fontsize=11); y -= .019
        if "K05_announced" in R.columns:
            fig.text(.02, .012, "大臣会見の出典: 金融庁ウェブサイト(https://www.fsa.go.jp/common/conference/minister/)を加工して作成。各会見の URL は発言の表の url の列", fontsize=10)
        p = OUT / f"{name}.png"; fig.savefig(OUT / f"{name}.png", dpi=75); plt.close(fig)
        from PIL import Image
        Image.open(p).convert("RGB").quantize(96).save(p, optimize=True)
        key.append(dict(pic=name, why=lab, id=x.id, src=x.src, time_utc=x.time_utc, side=x.side, K02=x.K02_2y, K05=x.K05_2y)); print(name, x.id, lab, p.stat().st_size, len(lines), len(quotes))
    if not ONLY:
        pd.DataFrame(key).to_csv(TAB / keyfile, index=False)


if __name__ == "__main__":
    main()
