"""実験。観測専用。新しい表の理由から文を作る型(step_wd_words.py が読み込む)。
答えも理由も下の表の列だけから作る(前の文で埋めない)。型に合わない理由は「作れない」と書き、項目ごとに数える。勝ち負けは読まない。"""
import re
import pandas as pd

OK, NG = "○", "×"
TABLES = dict(it2=("step_it3_cols", {"K18": "K18_新", "K44": "K44_前", "K45": "K45_新"}),
              gb2=("step_gb2_cols", {"K09": "K09_新", "K29": "K29_新", "K30": "K30_新", "K31": "K31_新", "K36": "K36_新", "K40": "K40_新"}),
              fr6=("step_fr6_cols", {k: k for k in ("K20", "K24", "K28", "K41", "K43")}),
              fs11=("step_fs11_cols", {k: k + "_main" for k in ("K25", "K33", "K34", "K38", "K39")}),
              fr5=("step_fr5_brk", {"K27": "K27_main", "K42": "K42_main"}),
              k23=("step_tr_k23k22", {"K22": "K22_新", "K23": "K23_新"}),
              k06=("step_tr2_k06k01", {k: k + "_新" for k in ("K01", "K06", "K47", "K48")}),
              k57=("step_tr_k57", {"K57": "K57"}))
CANT = "作れない(理由の書き方が型に無い)"
TFJ = {"M5": "5分足", "M15": "15分足", "H1": "1時間足", "H4": "4時間足", "D": "日足", "D1": "日足", "W": "週足"}


def load(tab):
    T = {}
    for key, (name, cols) in TABLES.items():
        d = pd.read_csv(tab / f"{name}.csv.gz", comment="#", dtype=str, keep_default_na=False)
        assert d.id.is_unique, name
        T[key] = {r["id"]: r for r in d.to_dict("records")}
    d = pd.read_csv(tab / "step_k47_facts.csv.gz", comment="#", dtype=str, keep_default_na=False)
    T["facts"] = {r["id"]: r for r in d.to_dict("records")}                    # K01 の 4 材料の向き(通貨の強さは k06 の表の新しい値)
    return T


def apply(got, T):
    """新しい表の答え・理由をつなぎの上に置く(新しい表に無い行は作れないになる)"""
    for key, (_n, cols) in TABLES.items():
        for k, col in cols.items():
            got[k] = {i: r[col] for i, r in T[key].items()}
    for k in ("K47", "K48"):
        got[k + "_理由"] = {i: r[k + "_理由"] for i, r in T["k06"].items()}


def md(s, utc=True):
    """'09-01 23:25' や '2022-09-01T23:25' を日本時間の 9/2 08:25 に"""
    t = pd.Timestamp(s if len(s) > 11 else "2022-" + s) + pd.Timedelta(hours=9 if utc else 0)
    return f"{t.month}/{t.day} {t:%H:%M}"


def honbun(s):
    return re.sub(r"(-?[\d.]+|—)ATR", lambda m: f"普段の値幅{m[1]}本分", s)


def register(F, W):
    def item(k):
        def deco(f):
            def g(c):
                r = c.X["new"][KEY[k]].get(c.i)
                out = f(c, r) if r else None
                if out is None:
                    W.MISS[(k, "作れない")].add(c.i); return CANT, None
                return out
            F[k] = g; return f
        return deco
    KEY = {k: key for key, (_n, cols) in TABLES.items() for k in cols}
    mark = W.mark

    @item("K01")
    def k01(c, r):
        a = r["K01_新"]; good, bad = int(r["K01_味方の数"]), int(r["K01_逆の数"]); f = c.X["new"]["facts"].get(c.i)
        if not f: return None
        v = [("金利", f["K01_金利"]), ("中銀", f["K01_中銀"]), ("通貨の強さ", r["K01_通貨の強さ"]), ("リスク", f["K01_リスク"])]
        w = {"味方": "味方", "逆": "逆", "どちらでもない": "中立", "集めていない": "資料なし", "分からない": "不明"}
        if any(x not in w for _, x in v) or [x for _, x in v].count("味方") != good or [x for _, x in v].count("逆") != bad: return None
        body = "・".join(n + w[x] for n, x in v)
        return f"大きな材料は味方が逆より多いと○。{c.side}に{body}。味方{good}・逆{bad}{mark(a)}", W.yn(good > bad)

    @item("K06")
    def k06(c, r):
        a = r["K06_新"]; t = r["K06_理由"]
        m = re.match(r"取引のある24本の窓の中に、足のデータが無い長い穴がある\(窓の始まりから入る時刻まで ([\d.]+) 日\)。24 時間の動きを測れない。", t)
        if m: return f"急な動き中は逆らわない決まり。24時間の動きを測る足の中に、データの無い約{float(m[1]):.0f}日がある。測れない{mark(a)}", "分からない"
        tail = t.split("。", 1)[1] if "。" in t else ""
        head = "急な動き中は逆らわない決まり。"; nums = f"下げ{r['K06_下げATR']}本分・上げ{r['K06_上げATR']}本分"
        if a == OK and r["K06_印"] == "急騰": return f"{head}{nums}。急騰の印あり。資料に決めが無いので止めない{mark(a)}", None
        short = {"急な動きの印は立っていない": "急な動きの印なし", "急落の印が立つ間(買いも売りも ×)": "急落中",
                 "上げの後の急落(買いは ×)": "上げた後の急落"}.get(tail)
        if short is None: return None
        return f"{head}24本の1時間足で{nums}。{short}{mark(a)}", None

    @item("K09")
    def k09(c, r):
        a = r["K09_新"]; t = r["K09_理由"]; head = "上の足の線か戻りの帯に届いた所で探す決まり。"
        if t == "4時間足・日足の線にも帯にも届いていない" or t == "4時間足・日足の線にも戻りの帯にも届いていない":
            return f"{head}4時間足・日足の線にも帯にも届いていない{mark(a)}", NG
        if not t.startswith("届いた物: "): return None
        v = t[6:].split("。")[0].split("、")
        return f"{head}{v[0]}" + (f"ほか{len(v) - 1}つ" if len(v) > 1 else "") + f"に届いた{mark(a)}", OK

    def axes(c, r):
        fs = c.X["new"]["fs11"].get(c.i, {})
        return r["ax_fib_新"] == OK, fs.get("K33_main") == OK and fs.get("軸_型の近さ") == OK, r["ax_flip_新"] == OK

    def axis(c, r, k, need, head):
        a = r[k + "_新"]; m = re.fullmatch(r"根拠の軸 (\d) 個\((.+)で○\)", r[k + "_理由"])
        if not m: return None
        n = int(m[1]); v = axes(c, r)
        if sum(v) != n:
            W.MISS[(k, "軸の内訳と数が合わない(文は数だけ)")].add(c.i)
            return f"{head}根拠は3つのうち{n}つ{mark(a)}", W.yn(n >= need)
        body = "・".join(f"{x}{W.yn(y)}" for x, y in zip(("戻りの帯", "型", "役割の線"), v))
        return f"{head}{body}で{n}/3{mark(a)}", W.yn(n >= need)

    item("K29")(lambda c, r: axis(c, r, "K29", 3, "帯・型・役割の線の3つがそろう決まり。"))
    item("K30")(lambda c, r: axis(c, r, "K30", 2, "3つの根拠が2つ以上で候補の決まり。"))

    @item("K31")
    def k31(c, r):
        a = r["K31_新"]; t = r["K31_理由"]; head = "直近の波の50〜61.8%戻りで入る決まり。"
        if t.startswith("戻りを測る4時間足の波が入る向きに無い"): return f"{head}4時間足の波が{c.side}の向きに無い{mark(a)}", "対象外"
        if t == "今の値段が帯の中か、帯に触れて返した": return f"{head}値段が帯の中か、帯に触れて返した{mark(a)}", OK
        if not t.startswith("波はあるが帯に居ない: "): return None
        v = t.split(": ", 1)[1].split(" / ")
        short = {"帯(50%)に届いていない": "帯の50%にまだ届いていない", "失効(終値で78.6%より深く戻した)": "終値で78.6%より深く戻して失効",
                 "帯の向こう側に抜けたまま": "帯の向こう側に抜けたまま", "波が4時間足1本より短い": "波が4時間足1本より短い",
                 "帯まで4時間足ATRの半分より遠い": "帯まで4時間足の普段の値幅の半分より遠い", "帯に触れたのが15分足24本より前": "帯に触れたのが15分足24本より前"}
        if any(x not in short for x in v): return None
        return f"{head}{short[v[0]]}" + (f"ほか{len(v) - 1}つ" if len(v) > 1 else "") + mark(a), NG

    @item("K36")
    def k36(c, r):
        a = r["K36_新"]; t = r["K36_理由"]; head = "抜けた帯が逆の役で働く決まり。"
        fixed = {"役割が変わった帯の順(2回止まる→抜ける→反対から支える)がそろわない": "2回止まる→抜ける→反対から支える、の順がそろう帯が無い",
                 "抜けたが、反対側から支えた足がまだ無い": "帯は抜けたが、反対から支えた足がまだ無い", "抜け返された": "帯を抜けたが抜け返された"}
        if t in fixed: return f"{head}{fixed[t]}{mark(a)}", None
        m = re.match(r"(H1|H4|D)の帯 ([\d.]+〜[\d.]+)\(.*?\): .*?に (\d+) 回止まり、(\d{4}-\d\d-\d\d \d\d:\d\d) に抜け、(\d{4}-\d\d-\d\d \d\d:\d\d) の(1時間足|4時間足|日足)で反対側から支えた", t)
        if not m: return None
        return f"{head}{TFJ[m[1]]}の帯{m[2]}は{m[3]}回止め{md(m[4])}抜け{md(m[5])}支え{mark(a)}", W.yn(int(m[3]) >= 2)

    @item("K40")
    def k40(c, r):
        a = r["K40_新"]; t = r["K40_理由"]; head = "帯の中で反転の足が出てから入る決まり。"
        fixed = {"反転の足はあるが根拠の帯・線に触れない": "反転の足はあるが帯や線に触れていない", "反転の足が無い": "反転の足が無い",
                 "触れたが終値が反対側": "帯に触れたが終値が反対側"}
        if t.startswith("入る時刻までに戻りが無い"): return f"{head}入る時刻までに線へまだ戻っていない{mark(a)}", None
        if t in fixed: return f"{head}{fixed[t]}{mark(a)}", NG
        m = re.match(r"(\d{4}-\d\d-\d\dT\d\d:\d\d)\(UTC\)の(\d+)分足の(.+?)が(.+?\)|.+?)に触れた", t)
        if not m: return None
        return f"{head}{md(m[1])}の{m[3].split('・')[0]}が{m[4]}に触れた{mark(a)}", OK

    def gone(r):
        """消えた線の欄を「aとbを結ぶ線」に。欄が無ければ空"""
        v = re.findall(r"@([\d.]+)→[^@;]+@([\d.]+)", r.get("K20_消えた線", ""))
        if not v: return ""
        return f"。消えた線は{v[0][0]}と{v[0][1]}を結ぶ線" + (f"ほか{len(v) - 1}本" if len(v) > 1 else "")

    @item("K20")
    def k20(c, r):
        a = r["K20"]; t = r["K20_理由"]; head = "足した条件で要る線を消さない決まり。"
        if t == "抜けの始まりに替えても線の足の本数が同じ(前の答えのまま)":
            if a == NG: return f"足した条件で要る線を消さない決まり。本数は前の数えのまま{gone(r)}{mark(a)}", None
            return f"{head}抜けの足を替えても線の足の本数が同じで、前の数えのまま{mark(a)}", None
        m = re.fullmatch(r"抜けの始まりで数え直し: 消えた線 (\d+) 本のうち入る値段のそば (\d+) 本", t)
        if m: return f"{head}消えた線{m[1]}本のうち入る値段のそばは{m[2]}本" + (gone(r) if a == NG else "") + mark(a), W.yn(m[2] == "0") if a in (OK, NG) else None
        m = re.fullmatch(r"今の表に無い行なので数えた: 消えた線 (\d+) 本のうち入る値段のそば (\d+) 本", t)
        if m: return f"{head}消えた線{m[1]}本のうち入る値段のそばは{m[2]}本" + (gone(r) if a == NG else "") + mark(a), W.yn(m[2] == "0") if a in (OK, NG) else None
        m = re.fullmatch(r"数えた結果: 引ける線 (\d+) 本、消えた線 (\d+) 本のうち入る値段のそば (\d+) 本\(抜けの始まりに替えても線の足の本数は同じ\)", t)
        if m:
            if a == "対象外": return f"{head}引ける線{m[1]}本、消えた線{m[2]}本。当てる所が無い{mark(a)}", None
            return f"{head}消えた線{m[2]}本のうち入る値段のそばは{m[3]}本" + (gone(r) if a == NG else "") + mark(a), W.yn(m[3] == "0") if a in (OK, NG) else None
        if t == "主でも K23 数えでも落ちた行。答えは要らない": return f"{head}どちらの数え方でも落ちた行で答えは要らない{mark(a)}", None
        if t.startswith("数えられない:"): return f"{head}この行は数え直しの計算が止まり、数えられていない{mark(a)}", None
        return None

    @item("K24")
    def k24(c, r):
        a = r["K24"]; t = r["K24_理由"]; head = "帯へ戻るのを待つ決まり。"
        m = re.match(r"線 ([\d.]+) を (\d\d-\d\d \d\d:\d\d) に抜け始め、", t)
        if not m: return None
        s = f"{head}{m[1]}を{md(m[2], False)}抜け、"
        x = re.search(r"帯\(±[\d.]+ pips\)へ戻り、(\d\d-\d\d \d\d:\d\d) の(.+?)で返した", t)
        if x: return f"{s}{md(x[1], False)}に{x[2].split('・')[0]}で返した{mark(a)}", OK
        if "入る時刻まで反転の足が無い" in t: return f"{s}帯へ戻ったが反転の足が無い{mark(a)}", NG
        if "まだ確かめの足" in t: return f"{s}抜けを確かめる足がまだ無い{mark(a)}", "まだ"
        if "帯の外(入る側)で終値が一度も付いていない" in t: return f"{s}まだ帯から離れていない{mark(a)}", "まだ"
        if re.search(r"戻った足が無い", t): return f"{s}帯へまだ戻っていない{mark(a)}", "まだ"
        return None

    @item("K28")
    def k28(c, r):
        a = r["K28"]; head = "線は実体が普段の値幅0.3本以上外で閉じ次の足も同じ向きで抜け。"
        m = re.search(r"外へ出た足 (\S+?)、決めた足 (まだ無い|[\dT:-]+)", r["K28_理由"])
        if not m: return None
        if m[2] == "まだ無い": return f"{head}{md(m[1])}に出たが確かめの足がまだ無い{mark(a)}", None
        return f"{head}{md(m[1])}に出て{md(m[2])}で決まった{mark(a)}", OK

    @item("K41")
    def k41(c, r):
        a = r["K41"]; head = "確かめの足は名前と形が決まった物を使う決まり。"
        m = re.fullmatch(r"見た足: (.+?)\((\d+) 本\)。(?:(\S+) の (.+?)|数える形の足が無い) → (○|×)", r["K41_理由"])
        if not m: return None
        src = {"K24の戻りの足": "戻りの足", "K40の足": "帯に触れた足", "今の足": "今の足"}.get(m[1])
        if src is None: return None
        if m[3]: return f"{head}{src}は{md(m[3])}の{m[4]}{mark(a)}", OK
        return f"{head}{src}{m[2]}本に名前の付く形が無い{mark(a)}", NG

    @item("K43")
    def k43(c, r):
        a = r["K43"]; t = r["K43_理由"]; head = "戻り1〜2回・深さ0.3〜1.0本分で返す決まり。"
        m = re.match(r"線の帯へ戻った回数 (\d+) 回\(1〜2 回\)・深さ ([\d.]+) 本分", t)
        if m:
            note = "(丸める前は範囲の外)" if a == NG and 1 <= int(m[1]) <= 2 and 0.3 <= float(m[2]) <= 1.0 else ""
            return f"{head}戻り{m[1]}回・深さ{m[2]}本分{note}{mark(a)}", a if note else W.yn(1 <= int(m[1]) <= 2 and 0.3 <= float(m[2]) <= 1.0)
        if t.startswith("確かめの足(0.3 本分外"): return f"{head}抜けを確かめる足がまだ無い{mark(a)}", "まだ"
        if t.startswith("確かめの足の後、線の帯へ戻った足がまだ無い"): return f"{head}確かめた後、線の帯へまだ戻っていない{mark(a)}", "まだ"
        return None

    k49_0, k50_0 = F["K49"], F["K50"]

    def k49(c):
        s0, again = k49_0(c); r = c.X["new"]["it2"].get(c.i)
        m = re.search(r"平均線(○|×|分からない)", c.why("K49"))
        if not r or not m or m[1] != r["平均線_新"]:
            W.MISS[("K49", "平均線の値が新しい表と違う")].add(c.i); return s0, again
        if r["平均線_新"] != NG: return s0, again
        why = "並びが逆" if "はその逆" in r["平均線_理由"] else "終値か傾きが逆向き"
        head, ans = s0.rsplit("→", 1)
        return f"{head}。平均線は{why}で×→{ans}", again

    def k50(c):
        s0, again = k50_0(c); r = c.X["new"]["it2"].get(c.i)
        if not r: return s0, again
        return s0.replace("(指標の問は記録だけ)", f"(指標の問4は{r['問4_新']}で記録だけ)"), again
    F["K49"], F["K50"] = k49, k50

    NONE = "見る型が無い(三角・ウェッジ・旗の線も、首の型も、三つの山・底も無い)"

    def shape(t):
        """見る型=二つの山(M15足) 山 …。 -> ('15分足の二つの山', 残り)"""
        m = re.match(r"見る型=(.+?)\((M5|M15|H1|H4)足\) [^。]*。(.*)", t)
        return (f"{TFJ[m[2]]}の{m[1]}", m[3]) if m else None

    def weak(x):
        v = re.split(r"・(?=頭|型|崩|一番)", x)
        return honbun(v[0].strip().replace("(2以上)", "").replace("(両方 2 以上が要る)", "(両方2以上要る)")) + (f"ほか{len(v) - 1}つ" if len(v) > 1 else "")

    def tail_common(c, s):
        if s == "入る向きと逆の型": return f"は入る向き({c.side})と逆"
        if s.startswith("形がはっきりしない: ") or s.startswith("形の決まり: "): return "は形が弱い:" + weak(s.split(": ", 1)[1])
        if s.startswith("崩れた型"): return "は首を抜けた後に山(底)を超えて崩れた"
        return None

    @item("K33")
    def k33(c, r):
        a = r["K33_main"]; t = r["K33_理由"]; head = "下位足の反転の型を確かめる決まり。"
        if t == NONE: return f"{head}三角・旗・首の型・三山がどれも無い{mark(a)}", NG
        p = shape(t)
        if not p: return None
        n, s = p
        x = tail_common(c, s)
        if x: return f"{head}{n}{x}{mark(a)}", NG
        m = re.match(r"(首|入る向きの線)(?: ([\d.]+)|\(今の値段 ([\d.]+)\)): (.*)", s)
        if not m: return None
        line = ("首" if m[1] == "首" else "線") + (m[2] or m[3]); u = m[4]
        d = re.match(r"(\d\d-\d\d \d\d:\d\d) に抜けて確かめ済み", u)
        if d: return f"{head}{n}、{line}を{md(d[1])}抜け確かめ済み{mark(a)}", OK
        if u.startswith("まだ抜けていない"): return f"{head}{n}、{line}はまだ抜けていない{mark(a)}", "まだ"
        d = re.match(r"(\d\d-\d\d \d\d:\d\d) に抜けたが確かめ前", u)
        if d: return f"{head}{n}、{line}を{md(d[1])}抜けたが確かめ前{mark(a)}", "まだ"
        d = re.match(r"抜け失敗\((\d\d-\d\d \d\d:\d\d) に抜けた後", u)
        if d: return f"{head}{n}、{line}を{md(d[1])}抜けたが中へ戻った{mark(a)}", NG
        return None

    @item("K34")
    def k34(c, r):
        a = r["K34_main"]; t = r["K34_理由"]; head = "二つの山・底の決まり。"
        if t == NONE: return f"{head}型が無いので当てない{mark(a)}", "対象外"
        p = shape(t)
        if not p: return None
        n, s = p
        if s.startswith("首が2点の型ではない"): return f"{head}{n}は首が2点の型でないので当てない{mark(a)}", "対象外"
        if s.startswith("入る向きと逆の型"): return f"{head}{n}は入る向きと逆なので当てない{mark(a)}", "対象外"
        m = re.fullmatch(r"高さの差 ([\d.]+)ATR\(0.5以内=(○|×)\)・間の深さ ([\d.]+)ATR\(1.5以上=(○|×)\)・間の足の実体が首の内側へ (-?[\d.]+)ATR\(0.5以上=(○|×)\)", s)
        if not m: return None
        return (f"{head}{n}:高さ差{m[1]}(0.5以内{m[2]})・深さ{m[3]}(1.5以上{m[4]})・実体{m[5]}(0.5以上{m[6]}){mark(a)}",
                W.yn(m[2] == m[4] == m[6] == OK))

    @item("K38")
    def k38(c, r):
        a = r["K38_main"]; t = r["K38_理由"]; head = "見分ける型かを見る決まり。"
        if t == NONE: return f"{head}どの型も無い{mark(a)}", NG
        p = shape(t)
        if not p: return None
        n, s = p
        x = tail_common(c, s)
        if x: return f"{head}{n}{x}{mark(a)}", NG
        m = re.match(r"2 本がそろった後に上 (\d+) 点・下 (\d+) 点", s)
        if m: return f"{head}{n}、線がそろった後の点が上{m[1]}・下{m[2]}{mark(a)}", OK
        if s.startswith("左20本でも一番外") and s.endswith("崩れていない"): return f"{head}{n}は左20本でも一番外で崩れていない{mark(a)}", OK
        m = re.match(r"一番外で、間の振れが (\d+) か所とも ([\d.]+)ATR 以上", s)
        if m: return f"{head}{n}は一番外で、間の振れ{m[1]}か所とも普段の値幅{m[2]}本分以上{mark(a)}", OK
        return None

    @item("K39")
    def k39(c, r):
        """型が無い→対象外。型はあるが形の決まりに合わない→×。型が合い、点が骨組みに合う割合(表の決まり:4分の3以上)→○"""
        a = r["K39_main"]; t = r["K39_理由"]; head = "型を骨組みの形でも照らす決まり。"
        if t == NONE: return f"{head}見る型が無い{mark(a)}", "対象外"
        p = shape(t)
        if not p: return None
        n, s = p
        if s.startswith("K38=× なので"): return f"{head}{n}は形の決まりに合わない{mark(a)}", NG
        m = re.match(r"K38=○。型の点を左右2本の骨組みで照らした (\d+)/(\d+)\(4分の3以上で○\)", s)
        if m: return f"{head}{n}の点{m[2]}個中{m[1]}個が合う(4分の3以上で○){mark(a)}", W.yn(4 * int(m[1]) >= 3 * int(m[2]))
        return None

    @item("K25")
    def k25(c, r):
        a = r["K25_main"]; out, res = [], []
        for p in r["K25_理由"].split(" / "):
            m = re.fullmatch(r"抜け\(2本の線 (M5|M15|H1)足\)=(○|×|まだ): (.+)", p) or re.fullmatch(r"抜け\(2 ?本の線 (M5|M15|H1)足\)=(○|×|まだ): (.+)", p)
            if m:
                tf, v, why = TFJ[m[1]], m[2], m[3]
                d = re.search(r"\((\d\d-\d\d \d\d:\d\d)\)$", why)
                if why.startswith("入る向きの線を確かめ済みで抜けた") and d: s = f"{tf}の2本の線を入る向きへ{md(d[1])}抜けた"
                elif why.startswith("逆の線を確かめ済みで抜けた") and d: s = f"{tf}の逆の線を{md(d[1])}抜けた"
                elif why.startswith("2 本の線の間にいる"): s = f"{tf}の2本の線の間にいる"
                elif why.startswith("抜けの確かめ前"): s = f"{tf}の2本の線は抜けの確かめ前"
                elif why.startswith("値段が線の外にあるだけ"): s = f"{tf}は線の外にいるだけで確かめた抜けが無い"
                else: return None
                out.append(s); res.append(v); continue
            if p == "三角の抜け=○(前のまま)": out.append("三角の線の抜けは確かめ済み"); res.append(OK); continue
            m = re.fullmatch(r"(収束の線|上の足の収束)=(○|×|まだ)\(足=(M5|M15|H1)、形=(.+?)、状態=(.+?)\)", p)
            if not m: return None
            where, v, tf, sh, st = m[1], m[2], TFJ[m[3]], m[4], m[5]
            if sh == "なし": s = f"{tf}に収束の形なし"
            elif sh.startswith("線の抜けだけ"): s = f"{tf}は型の無い線の抜けだけ"
            else:
                w = {"間": "まだ線の間", "同じ向きへ抜けた": "入る向きへ抜けた", "逆へ抜けた": "逆へ抜けた", "確かめ前": "抜けの確かめ前", "収束なし": "すぼまっていない"}.get(st)
                if w is None: return None
                s = f"{tf}の{sh}は{w}"
            out.append(("上の足の" if where == "上の足の収束" and sh != "なし" else "") + s); res.append(v)
        again = NG if NG in res else "まだ" if "まだ" in res else OK
        return f"収束の中は入らず抜けた方へ入る決まり。{'。'.join(out)}{mark(a)}", again

    @item("K22")
    def k22(c, r):
        a = r["K22_新"]; t = r["K22_理由"]; head = "斜めの線を使う決まり。"
        m = re.match(r"一番近い斜めの線まで、入る値段から 5分足ATR の ([\d.]+) 倍", t)
        if m: return f"{head}一番近い斜めの線は普段の値幅{m[1]}本分先(2本以内で○)" + ("(丸める前は2より遠い)" if a == NG and float(m[1]) == 2 else "") + mark(a), a if a == NG and float(m[1]) == 2 else W.yn(float(m[1]) <= 2)
        if t.startswith("場面の線が斜めか三角の組なので○"): return f"{head}場面の線が斜めか三角の線{mark(a)}", OK
        if t.startswith("引ける斜めの線が無いので×"): return f"{head}斜めの線が1本も引けない{mark(a)}", NG
        m = re.match(r"三角の入る形なので○\(距離を見ないので変わらない\)。(.+?の[上下]の線[\d.]+)で入る形", t)
        if m: return f"{head}{m[1]}で入る形なので距離は見ない{mark(a)}", OK
        return None

    @item("K23")
    def k23(c, r):
        a = r["K23_新"]; head = "水平線の4条件の決まり。"; out = []
        for p in [x for x in re.sub(r"\(役割の線の距離は使っていない。.*?変わらない\)", "", r["K23_理由"]).split("。") if x]:
            m = re.fullmatch(r"場面の線 ([\d.]+)\((?:M5|M15|H1|H4|D)\) 4条件中(\d)(?:\(左右2本では\d\))?", p)
            if m: out.append(f"場面の線{m[1]}は4条件中{m[2]}"); continue
            m = re.fullmatch(r"役割が変わった帯 ([\d.]+〜[\d.]+)\((?:H1|H4|D)\)の端まで 1時間足ATR の ([\d.]+) 倍\((?:1本以内|(遠いので数えない))\)、4条件中(\d)(?:\(左右2本では\d\))?", p)
            if m: out.append(f"役割の帯{m[1]}は遠いので数えない" if m[3] else f"役割の帯{m[1]}は4条件中{m[4]}"); continue
            if p == "役割が変わった線は無い": out.append("役割が変わった線は無い"); continue
            if p == "場面の水平の線は無い": out.append("場面の水平の線は無い"); continue
            if p.startswith("三角の平らな辺の数えのまま"): out.append("三角の平らな辺の数えのまま"); continue
            if p == "抜けた辺は平らでない": out.append("抜けた辺は平らでない"); continue
            m = re.fullmatch(r"平らな辺の(\d)条件=×", p)
            if m: out.append(f"平らな辺が{m[1]}条件を満たさない"); continue
            return None
        return f"{head}{'、'.join(out)}{mark(a)}", None

    @item("K47")
    def k47(c, r):
        m = W.marks8(r["K47_理由"]); a = r["K47_新"]
        if not m: return None
        return f"入る前に8項目を味方・逆・不明で記録する決まり。8つとも記録(味方{m[1]}・逆{m[2]}・不明{m[3]}){mark(a)}", W.yn(sum(map(int, m.groups())) == 8)

    @item("K48")
    def k48(c, r):
        a = r["K48_新"]; first = r["K48_理由"].split("。型の抜け")[0]; head = "迷ったら入らない決まり。"
        if first.startswith("割れている:"):
            v = first.split(":")[1].strip().split("、")
            return f"{head}8項目で逆がある({'・'.join(v[:3])}" + (f"ほか{len(v) - 3}" if len(v) > 3 else "") + f"){mark(a)}", NG
        if "分からない項目がある" in first:
            v = re.findall(r"(上の足の向き|ダウの形|支え・抵抗|型|ローソク足|指標|ファンダ|損切りの位置)\(", first + "(")
            if not v: return None
            return f"{head}逆は無いが分からない: {'・'.join(dict.fromkeys(v))}{mark(a)}", "分からない"
        if "8項目とも○" in first: return f"{head}8項目すべて味方{mark(a)}", OK
        return None

    @item("K45")
    def k45(c, r):
        a = r["K45_新"]; head = "指標は状態で読む。"
        m = re.fullmatch(r"(5|15)分足。(.+?) → (○|×|まだ|分からない)", r["K45_理由"])
        if not m or m[3] != a: return None
        tf, t = m[1] + "分足", m[2]
        if t.startswith("ボリンジャーの幅が直近120本の中で狭い"): return f"{head}{tf}は帯の幅が直近120本の下から2割以内なので待つ{mark(a)}", "まだ"
        x = re.fullmatch(r"レンジ。RSI は中間なので MACD の線の上下で読む。(買い|売り)の側に(ある|ない)", t)
        if x and x[1] == c.side: return f"{head}{tf}はレンジ。RSIは中間でMACDの線は{c.side}の側に{x[2]}{mark(a)}", OK if x[2] == "ある" else NG
        x = re.fullmatch(r"レンジ。RSI は中間なので MACD がシグナルの(買い|売り)の側にあるかで読むと(ある|ない)", t)
        if x and x[1] == c.side: return f"{head}{tf}はレンジ。RSIは中間でMACDがシグナルの{c.side}側に{x[2]}{mark(a)}", OK if x[2] == "ある" else NG
        x = re.fullmatch(r"レンジ。RSI ([\d.]+) を逆張りで読むと(買い|売り)に(味方|逆)", t)
        if x and x[2] == c.side: return f"{head}{tf}はレンジ。RSI{x[1]}を逆張りで読むと{c.side}に{x[3]}{mark(a)}", OK if x[3] == "味方" else NG
        x = re.fullmatch(r"(上|下)向きのトレンドに(買い|売り)。終値と20本平均の傾きは(味方|味方でない)、MACD は3点のうち(\d)点が味方", t)
        if x and x[2] == c.side:
            ma, n = x[3] == "味方", int(x[4]) >= 2
            again = OK if ma and n else NG if not ma and not n else "分からない"
            if a == "分からない" and ma and n: again = None               # 逆の帯を歩く時(理由の文に無い)
            return f"{head}{tf}は{x[1]}トレンドに{c.side}。終値と平均の傾きは{x[3]}、MACD味方{x[4]}/3{mark(a)}", again
        x = re.fullmatch(r"平均線は(上|下)向きのトレンドで、(買い|売り)はその逆。平均線は味方に数えない。MACD は3点のうち(\d)点が味方", t)
        if x and x[2] == c.side:
            return f"{head}{tf}は{x[1]}トレンドで{c.side}は逆なので平均線は数えず、MACD味方{x[3]}/3{mark(a)}", "分からない" if int(x[3]) >= 2 else NG
        if t == "平均線はそろわず、レンジとも言えない(相場の状態が決まらない)": return f"{head}{tf}はトレンドともレンジとも言えない{mark(a)}", "分からない"
        if t == "足が140本に足りない": return f"{head}{tf}の足が140本に足りない{mark(a)}", "分からない"
        return None

    @item("K18")
    def k18(c, r):
        a = r["K18_新"]; t = re.sub(r"\(線を引く時に.*?選んでいる\)", "", r["K18_理由"]); head = "複数引ける時は一番急な線を残す決まり。"
        m = re.match(r"場面の線が(水平の線|首の線)。", t)
        if m: return f"{head}場面の線は{m[1]}なので当てない{mark(a)}", "対象外"
        if t.startswith("抜けた辺が平ら"): return f"{head}抜けた辺が水平なので当てない{mark(a)}", "対象外"
        m = re.fullmatch(r"同じ(\d+)本で、まだ割れていないほかの線は無い → ○(?:。割れた(\d+)本は線にしないので比べない)?", t)
        if m: return f"{head}同じ{m[1]}本で割れていないほかの線は無い" + (f"(割れた{m[2]}本は比べない)" if m[2] else "") + mark(a), OK
        m = re.fullmatch(r"同じ(\d+)本で引けて割れていないほかの線は(\d+)本。場面の線\(([\d.]+)pips/本\)より急な線は無い → ○(?:。割れた(\d+)本は線にしないので比べない)?", t)
        if m: return f"{head}割れていないほかの線{m[2]}本に、場面の線(傾き{m[3]})より急な線は無い{mark(a)}", OK
        return None

    @item("K44")
    def k44(c, r):
        a = r["K44_前"]
        m = re.search(r"指標で入っていない → ○", r["K44_理由"]) and re.search(r"同じ時刻・同じ値段で(買い|売り)", r["K44_理由"])
        if not m or m[1] != c.side: return None
        return f"指標だけで入らない決まり。指標を止めて作り直しても同じ時刻・値段で{c.side}{mark(a)}", OK

    @item("K42")
    def k42(c, r):
        a = r["K42_main"]; head = "抜けた向きの実体が普段の値幅1本分以上の足で確かめる。"
        t = r["K42_確認の足の時刻"]
        if t: return f"{head}{md(t)}の足が確認の足{mark(a)}", OK            # 足の実体の本数は表に無いので書かない
        return f"{head}{md(r['抜けの始まり'])}の抜けから入るまでに無い{mark(a)}", NG

    @item("K57")
    def k57(c, r):
        a = r["K57"]; head = "利確は実際の節目に置く決まり。"; tp = f"{c.tp:.3f}"; line = r["K57_近い線の値段"]
        kind = c.X["m"][c.i]["利確の種類"]; cut = "抜かれていて数えない線" in r["K57_理由"]
        if line:
            d = abs(c.tp - float(line)) * 100; name = r["K57_近い線の種類"]; side = r["K57_線の側"]
            if abs(d - float(r["K57_差pips"])) > .06: return None
            if d < .05: return f"{head}利確{tp}は{name}{line}に置いてある{mark(a)}", OK
            where = {"利確が線の手前": "手前", "利確が線を越えた先": "先", "同じ": "所"}.get(side)
            if where is None: return None
            return f"{head}利確{tp}は{name}{line}の{d:.1f}pips{where}{mark(a)}", OK
        if a == OK: return f"{head}利確{tp}は{kind}に置いた{mark(a)}", OK
        if a == NG and kind == "1時間足の小さい山谷":
            return (("" if cut else head) + f"利確{tp}の3pips以内に1時間足の大きい山谷(左右5本)・4時間足・日足・週足・1円のどれも無い"
                    + ("(抜けた分は除く)" if cut else "") + mark(a)), NG
        return None
