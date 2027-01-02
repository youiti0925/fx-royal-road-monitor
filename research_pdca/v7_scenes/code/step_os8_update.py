"""実験。観測専用 / 売買未使用。確認の紙の数を、つないだ表から取って照らす・書き替える。勝ち負けは読まない。
python3 -B code/step_os8_update.py [--write] [--dir 紙のフォルダ] [--items つないだ表]
--write が無ければ照らすだけ(違えば exit 1)。数は tables/step_ck_items3.csv.gz から取る(表をつなぎ直したら --write を流す)。"""
import csv
import hashlib
import importlib.util
import re
import sys
from pathlib import Path
import pandas as pd

H = Path(__file__).resolve().parents[1]
TAB = H / "tables"
REAL = TAB / "step_ck_items3.csv.gz"
S, P, Q = "OWNER_SHEET_v6.md", "OWNER_SHEET_v6_plain.md", "OWNER_SHEET_v6_plain_detail.md"
N = r"([\d,]+)"
REPLACED = "owner_sheet_v6_replaced.csv"


def rd(p):
    return pd.read_csv(p, comment="#", dtype=str, keep_default_na=False).drop_duplicates("id").set_index("id")


def source(items=None):
    p = Path(items) if items else REAL
    assert p.exists(), "つないだ表が無いので数を照らせない"
    return p, True


def haba(t):
    """K37 の幅を 0.5・1・2 本分にした時に、理由が 2 つ以上になる数(step_ck_stage2.axes3 と同じ計算で幅だけ替える)。t = 主の行。"""
    s = importlib.util.spec_from_file_location("os8u_st2", H / "code/step_ck_stage2.py"); C = importlib.util.module_from_spec(s); s.loader.exec_module(C)
    o = {}
    for key, k in (("haba05", .5), ("haba10", 1), ("haba20", 2)):
        n = 0
        for r in t.to_dict("records"):
            atr, dist = float(r["軸_ATRpips"]), r["軸_型_距離pips"]
            q = dict(r, 軸_ATRpips=str(atr * k))
            if dist not in ("", "対象外"): q["軸_型の近さ"] = "○" if float(dist) <= atr * k + 1e-9 else "×"
            n += C.axes3(q).count("○") >= 2
        o[key] = n
    assert o["haba10"] == (t["K30"] == "○").sum(), "幅 1 本分の数が K30 と違う"
    return o


def recount(m, t, src):
    """「別の決め方にすると」を今の表で数え直す(決めた時の数の代わり)。作り直せない K09(8番)だけは step_as_numbers のまま。"""
    o = {}
    tie = t["K01_味方の数"].astype(int) == t["K01_逆の数"].astype(int)
    assert ((t["K01_味方の数"].astype(int) > t["K01_逆の数"].astype(int)) == (t["K01"] == "○")).all(), "K01 の今の答えを作り直せない"
    o["a00"] = (tie & (t["K01"] == "×")).sum()
    # K10: 50 銭の値段も壁と見る(入る値段の先の一番近い 50 銭までが、場面の足の普段の値幅の 3 倍以内)
    k = rd(TAB / "step_dw6_k10.csv.gz").reindex(m.index)
    assert (k["K10"] == t["K10"]).all(), "K10 の表が今の答えと違う"
    E, atr = k["入る値段"].astype(float), k["K10_ATR_pips"].astype(float) / 100
    sg = (k["向き"] == "買い") * 2 - 1
    half = ((E * 2 + 1e-9) // 1 / 2 + 0.5).where(sg > 0, -((-E * 2 + 1e-9) // 1) / 2 - 0.5)
    o["a04"] = ((t["K10"] == "○") & (sg * (half - E) <= 3 * atr + 1e-9)).sum()
    # K22: 斜めの線が近い(今は 2 倍)を 1 倍・3 倍に
    g = t["K22_内訳"].str.extract(r"K22_形で足りる=(\S+) K22_距離_終値から=\S* K22_距離_入る値段から=(\S*)")
    shape, dist = g[0] == "True", pd.to_numeric(g[1], errors="coerce")
    assert ((shape | (dist <= 2)) == (t["K22"] == "○")).all(), "K22 の今の答えを作り直せない"
    o["a08s"] = (~(shape | (dist <= 1)) & (t["K22"] == "○")).sum(); o["a08w"] = ((shape | (dist <= 3)) & (t["K22"] == "×")).sum()
    x = pd.read_csv(Path(H / "draft_count/SENS_K43_v2.csv"), dtype=str).iloc[0]        # step_os8_sens.py
    assert x["表の指紋"] == hashlib.sha256(Path(src).read_bytes()).hexdigest()[:16], "K43 の数え直しが古い。step_os8_sens.py を流す"
    o["a20"] = int(x["変わる行"])
    ev = pd.read_csv(TAB / "step_bn_events.csv.gz", dtype=str, comment="#").set_index("id")
    nth = pd.to_numeric(ev.reindex(m.index[m["形"] == "e2"])["nth_same_line"]); assert nth.notna().all()
    o["nth1"] = (nth == 1).sum()
    L = (H / "draft_count/OWNER_SHEET_v6_list.md").read_text(encoding="utf-8").splitlines()
    o["list"] = sum(1 for l in L if l.startswith("   ・") or re.match(r"資\d+\. ", l))
    o.update(a00n=len(m), a04n=len(m), a20n=len(m), a08n=len(m))
    return o


# まだ調べが終わっていない数(未決)。終わったら、この 1 か所だけを直す
PENDING = {"weak": 2}      # 未決:【弱点】の「2 場面」。BI の調べが終わっていない
LEDGER = H.parents[1] / "docs/research/RESULTS_LEDGER.md"
# 結果の一覧の行から取る数: 値の名前 -> 正規表現(一覧の中でちょうど 1 か所)
RECORDS = {"seen48": r"王道・先を隠した絵 (\d+) 枚\(", "seen96": r"隠した時点までの絵 \d+ 枚=(\d+) 場面とも",
           "seen24": r"王道・似た波形の (\d+) 場面\(", "seen854": r"個分に初めて届いた (\d+) 回では"}


def records():
    """表の外の数: 前の作りの結果の表の行の数(id の列だけを読む。勝ち負けの列は読まない)と、結果の一覧の行の数。"""
    t = LEDGER.read_text(encoding="utf-8"); o = {}
    for k, pat in RECORDS.items():
        hit = re.findall(pat, t)
        assert len(hit) == 1, ("結果の一覧の行が 1 つに決まらない", k, len(hit))
        o[k] = int(hit[0])
    o["prev"] = len(pd.read_csv(TAB / "step_de_result_after.csv.gz", comment="#", dtype=str, usecols=["id"]))
    return o


def values(src):
    m = rd(TAB / "step_dw7_main.csv.gz"); m = m[m["組_合わせ"] == "主"]
    t = rd(src).reindex(m.index)
    cols = "K01 K08 K03 K05 K06 K10 K22 K23 K24 K25 K27 K30 K41 K43 K48".split()
    assert not t[cols].isna().any().any(), "つないだ表に無い行がある"
    ng = {c: t[c] == "×" for c in cols}
    line = m["形"] == "e2"
    four = ng["K08"] | ng["K03"] | ng["K05"] | ng["K06"]
    v = dict(n=len(m), left4=(~four).sum(), up=ng["K08"].sum(), news=ng["K03"].sum(), iv=ng["K05"].sum(), fall=ng["K06"].sum(),
             wall=ng["K10"].sum(), squeeze=ng["K25"].sum(), sign3=ng["K27"].sum(), reason1=ng["K30"].sum(),
             allleft=(~(four | ng["K10"] | ng["K25"] | ng["K27"] | ng["K30"])).sum(),
             k48n=(t["K48"] != "").sum(), k48=(t["K48"] == "○").sum(), line=line.sum(), four=(t["K23"] == "○").sum(),
             broke3=(t[line]["K23_内訳"].str.contains("場面の線_条件4=× ", regex=False)).sum())
    for key, col in (("k24", "K24"), ("k41", "K41"), ("ag", "逆向きの足")):
        v[key] = (t[col] != t[col + "_下限なし"]).sum()          # ひげの下限が無い時の答えは、つないだ表の比べる列
    k6 = pd.read_csv(TAB / "step_tr4_k06k01.csv.gz", dtype=str, comment="#", keep_default_na=False).set_index("id").reindex(m.index)
    up = (k6["K06_印"] == "急騰") & (t["K06"] == "○")             # 急騰の印があって、今は合格の主(すでに×の行は数えない)
    v.update(surge=up.sum(), surge_buy=(up & (m["向き"] == "買い")).sum(), surge_sell=(up & (m["向き"] == "売り")).sum())
    if str(H / "code") not in sys.path: sys.path.insert(0, str(H / "code"))
    import step_os4_sheet as O                                    # 損切り・線の何回目・決めた時の比べ(step_as_numbers)の数
    c = O.counts()
    for key in "stop again a03w a03s a03n".split():
        v[key] = int(c[key][0].replace(",", ""))
    v["only5"] = (~ng["K30"]).sum()                             # 5 つめだけを守った時に残る数
    v["left5"] = (~(four | ng["K30"])).sum()                      # 1 番の 5 つを全部守った時に残る数
    assert (t["K30"] == "○").sum() == len(m) - ng["K30"].sum(), "K30 に ○ × 以外がある"
    v["small"] = (m["利確の種類"] == "1時間足の小さい山谷").sum()    # 壁が 1 時間足の小さい山谷だけの行
    bh = rd(TAB / "step_bh2_table.csv.gz").reindex(m.index)       # K11: 日足の並びがそろわず、流れは逆なのに K08 が ○
    v["k11"] = ((~bh["k08_d_shape"].isin(["上", "下"])) & (bh["k08_d_flow"] == m["向き"].map({"買い": "下", "売り": "上"})) & (t["K08"] == "○")).sum()
    v.update(recount(m, t, src)); v.update(haba(t.loc[m.index]))
    with (H / "draft_count/owner_sheet_v6_assump.csv").open(encoding="utf-8") as f:
        v["n_ai"] = sum(a["分け"].startswith("AI") for a in csv.DictReader(f))
    k01 = t["K01"] == "○"
    v.update(tri=(~line).sum(), buy=(m["向き"] == "買い").sum(), buyok=(k01 & (m["向き"] == "買い")).sum(),
             sell=(m["向き"] == "売り").sum(), sellok=(k01 & (m["向き"] == "売り")).sum())
    v.update(records()); v.update(PENDING)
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
    (P, "2024 年 1 月の {n} か所"), (P, "{n} か所の中の"), (P, "か所の中の {k11} か所)"), (P, "{n} か所のうち"), (P, "のうち {small} か所は、1 時間足の小さい"), (P, "守ると、約 {left4} か所"), (P, "だけを守ると、{only5} か所"), (P, "5 つ全部を守ると、{left5} か所"), (P, "今の {n} か所の大部分"),
    (P, "前の作りで見つけた {prev} か所の中にも"), (P, "その {prev} か所には"), (P, "一部(絵 {seen48} 枚の回、別の {seen96} か所、似た形の {seen24} か所、比べる相手の {seen854} 回)"),
    (P, "{n} 場面のうち {weak} 場面で"), (P, "買いが {buy} のうち {buyok}、売りが {sell} のうち {sellok} です"), (P, "(線の所 {line}、三角 {tri})"),
    (P, "全部そろう所は {k48} か所(1 つも無い)"), (P, "全部そろう所は {four} か所しか無い"), (P, "幅を半分(0.5 本分)にすると {haba05} か所、今の 1 本分で {haba10} か所、倍の 2 本分で {haba20} か所"), (P, "線の所 {line} か所が {nth1} か所に減る"), (P, "私が決めた細かい数字 {n_ai} 個(一覧"),
    (Q, "(150.50円も入れる)にすると:{a04n}場面のうち{a04}場面"), (Q, "「後押しあり」にすると:{a00n}場面のうち{a00}場面"),
    (Q, "何割戻ったかで見ると:{a20n}場面のうち{a20}場面"), (Q, "半分だけ外にすると:{n}場面のうち{stop}場面"),
    (Q, "半分までに広げると{a03n}場面のうち{a03w}場面、0.15倍に狭めると{a03s}場面"), (Q, "1倍にすると{a08n}場面のうち{a08s}場面、3倍にすると{a08w}場面"),
    (Q, "横の線の{line}場面のうち{again}場面は、"), (Q, "買い{surge_buy}・売り{surge_sell}の、合わせて{surge}場面"), (Q, "数えることにすると:{n}場面のうち、そうした"),
):
    SPOTS += spots(paper, tpl)
NOT_TABLE = ("AIが12場面",)
# 先に開いた結果の数(表の外の数)も、records() と PENDING から取り直す。言葉で飛ばさない


# 稽古の表の印: (紙, 稽古の時の文, 本番の時の文, 何か所)
MARKS = [
    (S, "稽古の表の×:", "当てはまる数:", 1), (S, "稽古の表の", "", 1), (S, "稽古の表で、", "", 1),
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
        bad += [("文が数と合わない(全部賛成の場面が出た)", n, v["k48"]) for n in (S, P, Q) if re.search(r"全部が?賛成の場面は(1つも)?(無い|ありません)|か所\(1 つも無い\)", text[n])]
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
        if name == P:                                                # 短い紙は「か所」で書くので、「N か所」と 3 桁以上の数を全部見る
            for m in re.finditer(r"(?<![\d,.])\d[\d,]*", t):
                n, after = int(m[0].replace(",", "")), t[m.end():].lstrip(" ")[:2]
                if n == 1 and t[m.end():].startswith(" か所ずつ"): continue      # 「1 か所ずつ」は数ではない
                if after.startswith("円") or after.startswith("本") or re.match(r"\.\d", t[m.end():]) or n in (2022, 2024) or not (after == "か所" or n >= 100): continue
                if not any(a <= m.start() and m.end() <= b for a, b in done):
                    out.append((name, m[0], t[max(0, m.start() - 14):m.end() + 1].replace("\n", " ")))
    return out


if __name__ == "__main__":
    arg = lambda k: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else None
    folder = arg("--dir") or H / "draft_count"
    write = "--write" in sys.argv
    bad, v, real = run(folder, arg("--items"), write)
    print("本番の表" if real else "稽古の表", "から:", v)
    for b in bad: print("  ", "直した" if write else "違う", b)
    sys.exit(0 if write or not bad else 1)
