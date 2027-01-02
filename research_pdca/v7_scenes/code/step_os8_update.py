"""実験。観測専用 / 売買未使用。確認の紙の数を、つないだ表から取って照らす・書き替える。勝ち負けは読まない。
python3 -B code/step_os8_update.py [--write] [--dir 紙のフォルダ] [--items つないだ表]
--write が無ければ照らすだけ(違えば exit 1)。本番の表 tables/step_ck_items3.csv.gz が出来たら、--write の 1 回で数と「稽古の表」の印が替わる。"""
import csv
import importlib.util
import re
import sys
from pathlib import Path
import pandas as pd

H = Path(__file__).resolve().parents[1]
TAB = H / "tables"
REAL = TAB / "step_ck_items3.csv.gz"
REHEARSAL = Path("/tmp/claude-0/s/297670254253/scratchpad/bq_full/research_pdca/v7_scenes/tables/step_ck_items3.csv.gz")
S, P, Q = "OWNER_SHEET_v6.md", "OWNER_SHEET_v6_plain.md", "OWNER_SHEET_v6_plain_detail.md"
N = r"([\d,]+)"
REPLACED = "owner_sheet_v6_replaced.csv"


def rd(p):
    return pd.read_csv(p, comment="#", dtype=str, keep_default_na=False).drop_duplicates("id").set_index("id")


def source(items=None):
    p = Path(items) if items else next((x for x in (REAL, REHEARSAL) if x.exists()), None)
    assert p and p.exists(), "つないだ表が無いので数を照らせない"
    return p, p != REHEARSAL


def values(src):
    m = rd(TAB / "step_dw7_main.csv.gz"); m = m[m["組_合わせ"] == "主"]
    t = rd(src).reindex(m.index)
    cols = "K08 K03 K05 K06 K10 K23 K25 K27 K30 K48".split()
    assert not t[cols].isna().any().any(), "つないだ表に無い行がある"
    ng = {c: t[c] == "×" for c in cols}
    line = m["形"] == "e2"
    four = ng["K08"] | ng["K03"] | ng["K05"] | ng["K06"]
    w = rd(TAB / "step_wk1_cols.csv.gz").reindex(m.index); assert not w["K24"].isna().any()
    v = dict(n=len(m), left4=(~four).sum(), up=ng["K08"].sum(), news=ng["K03"].sum(), iv=ng["K05"].sum(), fall=ng["K06"].sum(),
             wall=ng["K10"].sum(), squeeze=ng["K25"].sum(), sign3=ng["K27"].sum(), reason1=ng["K30"].sum(),
             allleft=(~(four | ng["K10"] | ng["K25"] | ng["K27"] | ng["K30"])).sum(),
             k48n=(t["K48"] != "").sum(), k48=(t["K48"] == "○").sum(), line=line.sum(), four=(t["K23"] == "○").sum(),
             broke3=(t[line]["K23_内訳"].str.contains("場面の線_条件4=× ", regex=False)).sum())
    for key, col in (("k24", "K24"), ("k41", "K41"), ("ag", "逆向きの足")):
        v[key] = (w[col] != w[col + "_下限なし"]).sum()
    k6 = pd.read_csv(TAB / "step_tr4_k06k01.csv.gz", dtype=str, comment="#", keep_default_na=False).set_index("id").reindex(m.index)
    up = (k6["K06_印"] == "急騰") & (t["K06"] == "○")             # 急騰の印があって、今は合格の主(すでに×の行は数えない)
    v.update(surge=up.sum(), surge_buy=(up & (m["向き"] == "買い")).sum(), surge_sell=(up & (m["向き"] == "売り")).sum())
    if str(H / "code") not in sys.path: sys.path.insert(0, str(H / "code"))
    import step_os4_sheet as O                                    # 損切り・線の何回目・決めた時の比べ(step_as_numbers)の数
    c = O.counts()
    for key in "stop again a04 a04n a00 a00n a20 a20n a03w a03s a03n a08s a08w a08n".split():
        v[key] = int(c[key][0].replace(",", ""))
    return {k: f"{int(x):,}" for k, x in v.items()}


# 紙の中の数: (紙, 正規表現(数の所が 1 つの組), 値の名前)。1 つの式は紙の中でちょうど 1 か所に当たる
SPOTS = [
    (S, N + r"場面のうち約[\d,]+場面が残る", "n"), (S, r"約" + N + r"場面が残る", "left4"),
    (S, r"順に" + N + r"・[\d,]+・[\d,]+・[\d,]+場面", "up"), (S, r"順に[\d,]+・" + N + r"・[\d,]+・[\d,]+場面", "news"),
    (S, r"順に[\d,]+・[\d,]+・" + N + r"・[\d,]+場面", "iv"), (S, r"順に[\d,]+・[\d,]+・[\d,]+・" + N + r"場面", "fall"),
    (S, r"近くに壁" + N, "wall"), (S, r"狭まる途中" + N, "squeeze"), (S, r"3サイン無し" + N, "sign3"), (S, r"根拠が1つ以下" + N + r"\)", "reason1"),
    (S, r"残りは" + N + r"場面", "allleft"),
    (S, N + r"場面のうち入れるのは", "k48n"), (S, r"のうち入れるのは" + N + r"場面", "k48"),
    (S, r"線の" + N + r"場面のうち[\d,]+場面だけ", "line"), (S, r"場面のうち" + N + r"場面だけ\(「抜かれた", "four"), (S, r"合わないのが" + N + r"\)", "broke3"),
    (S, r"出たかで" + N + r"場面", "k24"), (S, r"名前で" + N + r"場面", "k41"), (S, r"ひげで" + N + r"場面が「無し」", "ag"),
    (P, N + r"場面のうち約[\d,]+場面が残ります", "n"), (P, r"約" + N + r"場面が残ります", "left4"), (P, r"残りは" + N + r"場面です。\n\n2\.", "allleft"),
    (P, N + r"場面のうち残りは", "k48n"), (P, r"場面のうち残りは" + N + r"場面です", "k48"),
    (P, N + r"場面のうち[\d,]+場面しか残りません", "line"), (P, r"場面のうち" + N + r"場面しか残りません", "four"),
    (P, r"出たかは" + N + r"場面", "k24"), (P, r"名前は" + N + r"場面", "k41"), (P, r"逆向きのひげは" + N + r"場面", "ag"),
    (Q, r"守った場面だけにすると:" + N + r"場面", "n"), (Q, r"約" + N + r"場面が残ります", "left4"),
    (Q, r"上から順に" + N + r"・", "up"), (Q, r"上から順に[\d,]+・" + N, "news"), (Q, r"上から順に[\d,]+・[\d,]+・" + N, "iv"), (Q, r"上から順に[\d,]+・[\d,]+・[\d,]+・" + N, "fall"),
    (Q, r"切りのよい値段\)" + N + r"・", "wall"), (Q, r"狭まる途中" + N, "squeeze"), (Q, r"が無い" + N + r"・根拠", "sign3"), (Q, r"が1つ以下" + N + r"。", "reason1"),
    (Q, N + r"場面のうち、そろった場面は", "k48n"), (Q, r"そろった場面は" + N + r"場面", "k48"),
    (Q, r"横の線の" + N + r"場面のうち[\d,]+場面しか", "line"), (Q, r"場面のうち" + N + r"場面しか残りません", "four"), (Q, r"当てはまらない場面が" + N + r"\)", "broke3"),
    (Q, r"出たかの答えが" + N + r"場面", "k24"), (Q, r"の答えが" + N + r"場面で、不合格", "k41"), (Q, r"ひげがあったかも、" + N + r"場面", "ag"),
]
def spots(paper, tpl):
    """文の型の {名前} の所を、1 つずつ紙の中の数の場所にする。"""
    part = re.split(r"\{(\w+)\}", tpl)
    return [(paper, "".join(re.escape(x) if j % 2 == 0 else (N if j == i else r"[\d,]+") for j, x in enumerate(part)), part[i])
            for i in range(1, len(part), 2)]


for paper, tpl in (
    (S, "50 pips(0.5円)ごとにすると、{a04n}場面のうち{a04}場面"), (S, "後押しありに数えると、{a00n}場面のうち{a00}場面"),
    (S, "何割戻ったかで見ると、{a20n}場面のうち{a20}場面"), (S, "半分だけ外にすると、{n}場面のうち{stop}場面"),
    (S, "半分まで広げると{a03n}場面のうち{a03w}場面、0.15倍に狭めると{a03s}場面"), (S, "1倍にすると{a08n}場面のうち{a08s}場面、3倍にすると{a08w}場面"),
    (S, "線の{line}場面のうち{again}場面は"), (S, "買い{surge_buy}・売り{surge_sell}の{surge}場面"), (S, "{n}場面のうち、その形が出たかで"),
    (P, "50 pipsごとにすると、{a04}場面"), (P, "「後押しあり」にすると、{a00}場面"), (P, "何割かで見ると、{a20}場面"),
    (P, "半分だけ外にすると、{stop}場面"), (P, "半分まで広げると{a03w}場面、0.15倍に狭めると{a03s}場面"), (P, "1倍にすると{a08s}場面、3倍にすると{a08w}場面"),
    (P, "横の線の{line}場面のうち{again}場面は2回目"), (P, "不合格にすると、{surge}場面"),
    (Q, "(150.50円も入れる)にすると:{a04n}場面のうち{a04}場面"), (Q, "「後押しあり」にすると:{a00n}場面のうち{a00}場面"),
    (Q, "何割戻ったかで見ると:{a20n}場面のうち{a20}場面"), (Q, "半分だけ外にすると:{n}場面のうち{stop}場面"),
    (Q, "半分までに広げると{a03n}場面のうち{a03w}場面、0.15倍に狭めると{a03s}場面"), (Q, "1倍にすると{a08n}場面のうち{a08s}場面、3倍にすると{a08w}場面"),
    (Q, "横の線の{line}場面のうち{again}場面は、"), (Q, "買い{surge_buy}・売り{surge_sell}の、合わせて{surge}場面"), (Q, "数えることにすると:{n}場面のうち、そうした"),
):
    SPOTS += spots(paper, tpl)
NOT_TABLE = ("AIが12場面",)       # 表の数でない物: AI が開いた絵の場面の数


# 稽古の表の印: (紙, 稽古の時の文, 本番の時の文, 何か所)
MARKS = [
    (S, "稽古の表の×:", "当てはまる数:", 1), (S, "稽古の表の", "", 1), (S, "稽古の表で、", "", 1),
    (P, "・稽古の表=本番の前に試しに作った表\n", "", 1), (P, "稽古の表では残りは", "残りは", 1), (P, "稽古の表で、", "", 2),
    (Q, "本番の前の稽古の表で数えると、", "数えると、", 1), (Q, "稽古の表で、", "", 2),
]


def run(folder, items=None, write=False):
    """-> (違いの一覧, 値, 本番か)。write なら数と印を書き替え、対応表(owner_sheet_v6_map.csv)の文も合わせる。"""
    D = Path(folder)
    src, real = source(items)
    v = values(src)
    text = {n: (D / n).read_text(encoding="utf-8") for n in (S, P, Q)}
    before = (text[S] + (D / "OWNER_SHEET_v6_list.md").read_text(encoding="utf-8")).splitlines()
    bad, gone = [], []
    for name, pat, key in SPOTS:                                     # 数を先に(印の文を消す前の形で当てる)
        hits = list(re.finditer(pat, text[name]))
        if len(hits) != 1:
            bad.append(("場所が 1 つに決まらない", name, pat, len(hits))); continue
        a, b = hits[0].span(1)
        if text[name][a:b] != v[key]:
            bad.append(("数が違う", name, key, text[name][a:b], v[key]))
            gone.append(text[name][a:b])
            text[name] = text[name][:a] + v[key] + text[name][b:]
    for name, reh, now, n in MARKS:
        if real:
            if reh in text[name]:
                bad.append(("本番なのに稽古の印がある", name, reh)); text[name] = text[name].replace(reh, now)
        elif text[name].count(reh) < n:
            bad.append(("稽古の表の印が無い", name, reh))
    if real:
        bad += [("本番なのに「稽古」の字がある", n, "") for n in text if "稽古" in text[n]]
    if v["k48"] != "0":                                              # 「1つも無い」と書いた文は、数が 0 でなくなったら手で直す
        bad += [("文が数と合わない(全部賛成の場面が出た)", n, v["k48"]) for n in (S, P, Q) if re.search(r"全部が?賛成の場面は(1つも)?(無い|ありません)", text[n])]
    mp = list(csv.DictReader((D / "owner_sheet_v6_map.csv").open(encoding="utf-8")))
    after = (text[S] + (D / "OWNER_SHEET_v6_list.md").read_text(encoding="utf-8")).splitlines()
    assert len(after) == len(before), "行の数が変わった"
    for r in mp:
        i = int(r["紙の行"]) - 1
        if write: r["紙の文"] = after[i]
        for key, old in re.findall(r"\b(k48n|k48|four|broke3)=([\d,]+)", r["数の出どころ"]):
            if old != v[key]:
                bad.append(("対応表の数が違う", "map", key, old, v[key]))
                r["数の出どころ"] = r["数の出どころ"].replace(f"{key}={old}", f"{key}={v[key]}")
    if write:
        for n in text: (D / n).write_text(text[n], encoding="utf-8")
        if gone:                                                     # 表の数に替わった前の値(前の版との照らしで使う)
            f = D / REPLACED
            old = f.read_text(encoding="utf-8").split() if f.exists() else []
            f.write_text("\n".join(sorted(set(old) | set(gone))) + "\n", encoding="utf-8")
        with (D / "owner_sheet_v6_map.csv").open("w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(mp[0])); w.writeheader(); w.writerows(mp)
    return bad, v, real


def typed(folder):
    """紙の「N場面」のうち、上の場所に入っていない物(表から取り直せず、手で打ったまま)。"""
    out = []
    for name in (S, P, Q):
        t = (Path(folder) / name).read_text(encoding="utf-8")
        done = [m.span(1) for n, pat, _k in SPOTS if n == name for m in re.finditer(pat, t)]
        for m in re.finditer(r"(?<![\d,])([\d,]*\d)場面", t):
            if any(t[:m.end()].endswith(x) for x in NOT_TABLE): continue
            if not any(a <= m.start(1) and m.end(1) <= b for a, b in done) and m[1] not in ("0",):
                out.append((name, m[1], t[max(0, m.start() - 14):m.end()].replace("\n", " ")))
    return out


if __name__ == "__main__":
    arg = lambda k: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else None
    folder = arg("--dir") or H / "draft_count"
    write = "--write" in sys.argv
    bad, v, real = run(folder, arg("--items"), write)
    print("本番の表" if real else "稽古の表", "から:", v)
    for b in bad: print("  ", "直した" if write else "違う", b)
    sys.exit(0 if write or not bad else 1)
