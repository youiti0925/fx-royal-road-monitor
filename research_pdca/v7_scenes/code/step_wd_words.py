"""実験。観測専用 / READY通知不可 / 売買未使用。手順WD: 45項目の理由を、人が読める言葉(80字まで)にする。勝ち負けは読まない。

python -B step_wd_words.py [つないだ表.csv.gz]
  -> tables/step_wd_words_v6.csv.gz(id・項目・答え・理由_言葉)、違いと値が無い物の一覧を画面に出す。
答えは変えない。表を渡すと、答え・理由・内訳はその表の列(K??, K??_理由, K??_内訳)を使う。
"""
import collections
import importlib.util
import re
import sys
import tempfile
import types
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
TAB = HERE / "tables"
sys.path.insert(0, str(HERE / "code"))
sp = importlib.util.spec_from_file_location("wd_join", HERE / "code/step_ck_join3.py")
J = importlib.util.module_from_spec(sp); sp.loader.exec_module(J)
pd = J.pd

OK, NG, UNK, NA, WAIT = "○", "×", "分からない", "対象外", "まだ"
LIMIT = 80
MISS = collections.defaultdict(set)      # (項目, 無い値) -> id
K25_ODD = set()


def rd(name):
    p = TAB / f"{name}.csv.gz"
    if not p.exists(): return {}
    t = pd.read_csv(p, comment="#", dtype=str, keep_default_na=False)
    return {r["id"]: r for r in t.to_dict("records")}


def jst(s, year=None):
    """'2022-09-01T07:10' / '09-01 07:10'(UTC) -> '9/1 16:10'(日本時間)"""
    s = s.strip().replace("T", " ")
    if re.match(r"\d\d-\d\d ", s): s = f"{year or 2022}-{s}"
    t = pd.Timestamp(s[:16]) + pd.Timedelta("9h")
    return f"{t.month}/{t.day} {t:%H:%M}"


def kv(text):
    return dict(re.findall(r"([^\s=]+)=([^\s]*)", text or ""))


def yn(b):
    return OK if b else NG


def mark(a):
    return f"→{a}"


class C:
    """1行分の材料"""
    def __init__(s, i, got, X):
        s.i, s.got, s.X = i, got, X
        s.cf = i.endswith("_cf"); s.base = i[:-3] if s.cf else i; s.tri = i.startswith("BL")
        s.side = got["向き"][i]; s.sg = 1 if s.side == "買い" else -1
        s.px = float(got["入る値段"][i])
        s.sl = float(got["損切り"][i]); s.tp = float(got["利確"][i])

    def a(s, k): return s.got[k][s.i]
    def why(s, k): return s.got.get(k + "_理由", {}).get(s.i, "")
    def det(s, k): return s.got.get(k + "_内訳", {}).get(s.i, "")
    def bn(s, k): return s.X["bn"].get(s.i, {}).get(k + "_why", "")
    def text(s, k):
        """理由の文。三角の行の置き文字は、元の三角の表の文に替える"""
        t = s.why(k)
        if "前の表(step_bn_items2)の理由のまま" in t or not t: t = s.bn(k) or t
        return t
    def miss(s, k, what): MISS[(k, what)].add(s.i)
    def vals(s, k): return s.X["v"].get((s.i, k), {})


F = {}


def item(k):
    def deco(f):
        F[k] = f; return f
    return deco


# 各関数は (文, 作り直した答え or None) を返す

@item("K01")
def k01(c):
    v = c.vals("K01")
    names = (("金利", "金利"), ("中銀の姿勢", "中銀"), ("通貨の強さ", "通貨の強さ"), ("リスクの向き", "リスク"))
    if not v:
        c.miss("K01", "4材料の向き")
        return f"大きな材料4つは味方が逆より多いと○の決まり。この行は材料の向きが無い{mark(c.a('K01'))}", None
    w = {"どちらでもない": "中立", UNK: "不明"}
    body = "・".join(f"{n}{w.get(v.get(k, UNK), v.get(k, UNK))}" for k, n in names)
    good, bad = list(v.values()).count("味方"), list(v.values()).count("逆")
    again = UNK if good + bad == 0 else yn(good > bad)
    return f"材料は味方が逆より多いと○。{c.side}に{body}(味方{good}・逆{bad}){mark(c.a('K01'))}", again


K23_FROM_TABLE = []
K02H = "その日の危ない予定の記録がそろっているかを見る決まり。"


@item("K02")
def k02(c):
    a = c.a("K02"); t = c.text("K02")
    if a == UNK:
        m = re.search(r"(BOJ|FRB|MOF|ECB|BOE|FED) ([^「(]+)", t); w = re.search(r"(\d{4}-\d\d-\d\d)\(時刻不明\)", t)
        if m and w:
            d = pd.Timestamp(w[1]); org = {"BOJ": "日銀", "FED": "米連銀", "FRB": "米連銀", "MOF": "財務省"}.get(m[1], m[1])
            who = re.sub(r",.*", "", m[2]).strip()
            us = "(米国の日付)" if org == "米連銀" else ""
            name = who.split("兼")[0][-10:] if org == "財務省" else org
            return f"{K02H}時刻の分からない{name}の発言が{d.month}/{d.day}{us}にある。入る前か後か言えない{mark(a)}", a
        c.miss("K02", "時刻不明の発言の中身")
        return f"{K02H}時刻の分からない発言がある{mark(a)}", a
    if a == OK:
        return f"{K02H}{jst_of_entry(c)}は指標と発言の記録がこの日を覆う{mark(a)}", a
    return f"{K02H}この日は記録が覆っていない{mark(a)}", a


def jst_of_entry(c):
    return "入る時刻" + jst(c.got["入る時刻_utc"][c.i])


@item("K03")
def k03(c):
    a = c.a("K03"); t = c.why("K03")
    head = "重要発表の前後60分は入らない決まり。"
    m = re.search(r"(\S+) (\d{4}-\d\d-\d\d \d\d:\d\d) UTC\((.+?)\)", t)
    if m: return f"{head}{m[1].replace('GDP_third', 'GDP確報').replace('_', ' ')}が{jst(m[2])}({m[3]}){mark(a)}", NG
    if "無い" in t: return f"{head}{jst_of_entry(c)}の前後60分に発表・会見は無い{mark(a)}", OK
    c.miss("K03", "発表の名前と時刻")
    return f"{head}{jst_of_entry(c)}の近くの発表を参照{mark(a)}", None


@item("K05")
def k05(c):
    a = c.a("K05"); t = c.why("K05")
    head = "158円以上か当局の強い言葉が出たら円売りを止める決まり。"
    if "列" in t or "K05_announced" in t:
        t = c.X["bg"].get(c.i, {}).get("K05_announced_why", "") or c.bn("K05")
    if c.side == "売り": return f"{head}これは売り{c.px:.3f}で円売りではない{mark(a)}", OK
    if "介入を実施" in t: return f"{head}直近24時間に大臣が介入実施を公表、買い{c.px:.3f}{mark(a)}", NG
    if a == UNK:
        m = re.search(r"\((\d{4})-(\d\d)-(\d\d)\)\s*(\S+)", t)
        if m: return f"{head}{int(m[2])}/{int(m[3])}の強い言葉「{m[4][:8]}」の時刻が不明{mark(a)}", UNK
        c.miss("K05", "強い言葉の日")
        return f"{head}強い言葉の有無か時刻が確かめられない{mark(a)}", a
    if c.px >= 158: return f"{head}買い{c.px:.3f}は158円以上{mark(a)}", NG
    if a == OK: return f"{head}買い{c.px:.3f}は158円より下で強い言葉も無い{mark(a)}", OK
    m = re.search(r"(断固|スタンバイ|最後の警告|退避勧告|憂慮)", t)
    if m: return f"{head}買い{c.px:.3f}、直近24時間に「{m[1]}」{mark(a)}", NG
    c.miss("K05", "×の訳の言葉")
    return f"{head}買い{c.px:.3f}は円売りの止め時{mark(a)}", None


@item("K06")
def k06(c):
    a = c.a("K06"); v = c.vals("K06"); head = "急落中は逆らわない決まり。"
    if not v: c.miss("K06", "下げ幅"); return f"{head}{mark(a)}", None
    n = lambda k: f"{float(v[k]):.1f}"; pp = lambda k: f"{float(v[k]):.0f}"
    body = f"24時間で下げ{pp('下げpips')}pips({n('下げ本数')}本分)・上げ{pp('上げpips')}pips({n('上げ本数')}本分)"
    if v["印"] == "急落": return f"{head}{body}で急落中{mark(a)}", NG
    if a == NG:
        if v["印"] == "急騰" and c.sg > 0: return f"急騰の後の大きい下げで買わない決まり。{body}{mark(a)}", NG
        return f"{head}{body}{mark(a)}", None
    return f"{head}{body}で急落でない{mark(a)}", OK


def flows(t):
    return re.findall(r"(週|日|4時間|1時間|15分|5分)=(上|下|レンジ|崩れた|様子見|決まらない)", t)


@item("K07")
def k07(c):
    a = c.a("K07"); t = c.text("K07")
    v = re.findall(r"(週|日|4時間|1時間)(上|下|様子見)", t.split("/ 入る")[0])
    if len(v) < 4:
        d = kv(c.det("K07")); v = [(n, d.get("K07_" + n, "")) for n in ("週", "日", "4時間", "1時間") if d.get("K07_" + n)]
    if len(v) < 4: c.miss("K07", "4つの足の向き")
    body = "・".join(f"{n}{x}" for n, x in v)
    return f"入る前に大きい足から向きを見る決まり。流れは{body}{mark(a)}", yn(len(v) == 4)


@item("K08")
def k08(c):
    a = c.a("K08"); t = c.text("K08").split("前の答え")[-1]
    v = {}
    for n, fl, sh in re.findall(r"(週|日足|日|4時間足|4時間|1時間)\s*(?:流れ)?(上|下|様子見)[(・]?形([^ /)]*)", t):
        v.setdefault(n.replace("足", ""), (fl, sh))
    head = "上の足に逆らわない決まり。"
    if "日" not in v or "4時間" not in v:
        c.miss("K08", "日足・4時間足の向き")
        return f"{head}入る向き{c.side}{mark(a)}", None
    d, h = v["日"], v["4時間"]
    want = "上" if c.sg > 0 else "下"; opp = "下" if c.sg > 0 else "上"
    def against(x): return x[0] == opp or x[1].split("・")[0] == opp
    wait = d[0] not in ("上", "下") or d[1].split("・")[0] not in ("上", "下")
    again = h[0] == want and not against(h) if wait else not against(d) and not against(h) and want in (d[0], h[0])

    p = shapes13(c)                                    # 並びの言葉は K13 と同じ物(レンジと崩れたを分ける)
    def s(n, x): return f"流れ{x[0]}・並び{p.get(n) if p.get(n) and (x[1].split('・')[0] not in ('上', '下')) else x[1].split('・')[0]}"
    if wait: return f"{head}{c.side}。日足は{s('日', d)}でそろわないので4時間足だけで決める。{s('4時間', h)}{mark(a)}", yn(again)
    return f"{head}{c.side}。日足は{s('日', d)}、4時間足は{s('4時間', h)}{mark(a)}", yn(again)


@item("K09")
def k09(c):
    a = c.a("K09"); t = c.why("K09"); head = "上の足の線か戻りの帯に届いた所で探す決まり。"
    if "届いた物:" in t:
        body = t.split("届いた物:")[1].strip().replace("(", " ").replace(")", "")
        v = re.split(r"[、,] ?", body)
        if len(v) > 1: body = v[0] + f"ほか{len(v) - 1}つ"
        return f"{head}{body}に届いた{mark(a)}", OK
    if "届いていない" in t: return f"{head}4時間足・日足の線にも帯にも届いていない{mark(a)}", NG
    c.miss("K09", "届いた物"); return f"{head}{t[:30]}{mark(a)}", None


@item("K10")
def k10(c):
    a = c.a("K10"); t = c.why("K10")
    m = re.search(r"壁は (.+?) ([\d.]+)(?:\([^)]*\))?。([\d.]+)pips = (\w+) の ATR の ([\d.]+) 倍", t)
    if not m: c.miss("K10", "先の壁と距離"); return f"先の大きい壁がATR3倍以内なら入らない決まり{mark(a)}", None
    tf = {"M5": "5分足", "M15": "15分足", "H1": "1時間足", "H4": "4時間足"}.get(m[4], m[4])
    edge = float(m[5]) == 3
    return f"先の壁がATR3本以内なら×。{m[1]}{m[2]}まで{m[3]}pips={tf}ATR{m[5]}本分{'(丸める前は3超)' if edge and a == OK else ''}{mark(a)}", None if edge else yn(float(m[5]) > 3)


def shapes13(c):
    """6 つの足の山と谷の並び(K13 の理由から)。K08・K13・K15 で同じ言葉を使う"""
    t = c.text("K13"); v = flows(t)
    if len(v) < 6:
        d = kv(c.det("K13"))
        v = [(n, d.get("K13_" + k, "")) for n, k in (("週", "W"), ("日", "D"), ("4時間", "H4"), ("1時間", "H1"), ("15分", "M15"), ("5分", "M5")) if d.get("K13_" + k)]
    if len(v) < 6:
        m = re.search(r"6つの足の並び: (\S+)", t)
        if m: v = list(zip(("週", "日", "4時間", "1時間", "15分", "5分"), m[1].split("・")))
    return {n: x.replace('を下へ抜けた', '下抜け').replace('を上へ抜けた', '上抜け').replace('上げ', '上').replace('下げ', '下') for n, x in v}


@item("K13")
def k13(c):
    a = c.a("K13"); v = list(shapes13(c).items())
    if len(v) < 6: c.miss("K13", "6つの足の形")
    body = "・".join(f"{n.replace('時間', 'h').replace('分', 'm')}{x}" for n, x in v)
    return f"日・4h・1h・15mに山谷が2つずつあれば○。山と谷の並びは{body}{mark(a)}", yn(len(v) == 6) if v else None


@item("K14")
def k14(c):
    a = c.a("K14"); t = c.why("K14")
    m = re.search(r"(押し安値|戻り高値) ([\d.]+)\((.+?) UTC の足\)を、(\S+?足)の終値で(.*)", t)
    if not m: c.miss("K14", "押し安値・戻り高値"); return f"直近の押し安値・戻り高値を終値で破るまで流れは続く{mark(a)}", None
    name, px, when, tf, rest = m.groups()
    r2 = re.search(r"(\d+)月(\d+)日(\d+)時(\d+)分\(UTC\)に", rest)
    if r2:
        when2 = jst(f"{when[:4]}-{int(r2[1]):02d}-{int(r2[2]):02d} {int(r2[3]):02d}:{int(r2[4]):02d}")
        return f"{name}{px}を{tf}の終値で破れば流れ終わり。{when2}に破った{mark(a)}", NG
    return f"{name}{px}を{tf}の終値で破れば流れ終わり。{jst(when)}の値はまだ破られていない{mark(a)}", OK


@item("K15")
def k15(c):
    a = c.a("K15"); v = c.vals("K15")
    head = "場面の足の流れと並びが入る向きと同じ決まり。"
    if not v: c.miss("K15", "場面の足の流れと形"); return f"{head}{mark(a)}", None
    name = {"M5": "5分", "M15": "15分", "H1": "1時間", "H4": "4時間", "D": "日"}[v["足"]]
    want = "上" if c.sg > 0 else "下"
    p = shapes13(c).get(name, "")
    shp = p if v["形"] not in ("上", "下") and p else v["形"]
    return f"{head}{c.side}で{name}足は流れ{v['流れ']}・並び{shp}{mark(a)}", yn(v["流れ"] == want and v["形"] == want)


@item("K17")
def k17(c):
    a = c.a("K17"); t = c.text("K17")
    head = "斜めの線は①期間の一番外から②両端20本以上③間も触れる決まり。"
    if a == NA: return "斜めの線の引き方の決まり。場面の線が水平の線なので当てない→対象外", NA
    m = re.search(r"\(1\).*?が(\d+)本の一番外=([○×])(.*?)\(2\)両端(\d+)本=([○×]) \(3\)間の触れ(\d+)回=([○×])", t)
    if not m: c.miss("K17", "線の3つの確かめ"); return f"{head}{mark(a)}", None
    n, o1, note, span, o2, touch, o3 = m.groups()
    o1t = "終わり側が一番外" if "終わり" in note else ("始まりが一番外" if o1 == OK else "始まりは一番外でない")
    again = yn(o2 == OK and o3 == OK and (o1 == OK or "終わり" in note))
    return f"斜めの線は端が一番外・両端20本以上・間も触れる決まり。{o1t}・両端{span}本・触れ{touch}回{mark(a)}", again


@item("K18")
def k18(c):
    a = c.a("K18"); t = c.text("K18")
    if a == NA:
        return "複数引ける時は一番急な線を残す決まり。場面の線が水平なので当てない→対象外", NA
    m = re.search(r"同じ(\d+)本の窓で引ける線は(\d+)本.*?一番急=([○×])\(場面 ([\d.]+)pips/本、一番急な候補 ([\d.]+)\) 一番外から始まる=([○×])", t)
    if not m: c.miss("K18", "引ける線の傾き"); return f"複数引ける時は一番急な線を残す決まり{mark(a)}", None
    n, num, o1, k1, k2, o2 = m.groups()
    return (f"一番急か一番外の線を残す決まり。{num}本中、傾き{k1}(最急{k2}pips/本)、一番外から{o2}{mark(a)}",
            yn(o1 == OK or o2 == OK))


@item("K20")
def k20(c):
    a = c.a("K20"); t = c.why("K20")
    if "前のまま" in t: t = c.X["dq"].get(c.i, {}).get("理由", "") or t              # 数え直していない行は元の数えの文
    q = c.X["dq"].get(c.i) or c.X["dqt"].get(c.i) or {}
    if "前のまま" in t and a == OK and q.get("本数") == "0": return f"足した条件で要る線を消さない決まり。入る値段のそばで消えた線は0本{mark(a)}", OK
    n = re.search(r"消えた線 (\d+) 本のうち入る値段のそば (\d+) 本", t)
    if n and a in (OK, NG):
        return f"足した条件で要る線を消さない決まり。消えた線{n[1]}本のうち入る値段のそばは{n[2]}本{mark(a)}", yn(n[2] == "0")
    if a == NA: return "足した条件で要る線を消さない決まり。この行は線を引き直さないので当てない→対象外", NA
    if a == "数えない": return "主の数え方でも予備の数え方でも落ちた行。答えは要らない→数えない", a
    m = re.search(r"(\d+分足|\d+時間足)の線 (\d{4}-\d\d-\d\d \d\d:\d\d)\(UTC\) ([\d.]+) → .*?今の線の値段 ([\d.]+).*?そういう線は(\d+)本", t)
    if a == NG and m:
        gap = abs(float(m[4]) - c.px) * 100
        return f"足した条件で要る線を消さない決まり。{m[1]}の線{m[4]}(入る値段の{gap:.1f}pips)が{m[5]}本消えた{mark(a)}", NG
    if a == OK:
        n = re.search(r" 本数=(\d+)", " " + t)
        if n: return f"足した条件で要る線を消さない決まり。入る値段のそばで消えた線は{n[1]}本{mark(a)}", yn(n[1] == "0")
    c.miss("K20", "消えた線の値段")
    return f"足した条件で要る線を消さない決まり。消えた線がある{mark(a)}", None


@item("K22")
def k22(c):
    a = c.a("K22"); t = c.why("K22"); d = kv(c.det("K22"))
    dist = d.get("K22_斜めの線_距離_5分ATR", "")
    if "三角の下の線" in t or "の線" in t and "線の行の式では" in t:
        m = re.search(r"^(\S+?)の([上下])の線([\d.]+)で入る形.*?線からの差は ([\d.]+)ATR", t)
        if m: return f"斜めの線を実際に使う決まり。{m[1]}の{m[2]}の線{float(m[3]):.3f}で入る(差{m[4]}ATR){mark(a)}", OK
    m = re.search(r"2以内=([○×])、場面の線の種類=(\d)", t)
    if m:
        slant = m[2] == "1"
        if m[1] == OK:
            if not dist: c.miss("K22", "斜めの線までの距離")
            return f"斜めの線を使う決まり。ATR2本以内に斜めの線{f'(距離{dist}本分)' if dist else 'がある'}{mark(a)}", OK
        if slant: return f"斜めの線を使う決まり。場面の線そのものが斜めの線{mark(a)}", OK
        if "K22_斜めの線_距離_5分ATR" not in d:
            c.miss("K22", "斜めの線までの距離"); return f"斜めの線を使う決まり。ATR2本以内に斜めの線が届かない{mark(a)}", NG
        if not dist: return f"斜めの線を使う決まり。斜めの線が1本も無い{mark(a)}", NG      # 空=線が0本(step_bi2_table.k22)
        return f"斜めの線を使う決まり。一番近い斜めの線は{dist}本分でATR2本より遠い{mark(a)}", NG
    c.miss("K22", "斜めの線までの距離"); return f"斜めの線を実際に使う決まり{mark(a)}", None


@item("K23")
def k23(c):
    a = c.a("K23"); head = "水平の線は4条件(上の足・止め3回・キリ番・抜け3回未満)がそろう物。"
    v = c.vals("K23")
    if v: return f"水平線は4条件がそろう決まり。三角の平らな辺{v['線の値段']}は{v['条件の数']}/4{mark(a)}", yn(v["条件の数"] == "4")
    head = "水平線は4条件(上の足・止め3回・キリ番・抜け少)。"
    d = kv(c.det("K23")); dl = c.X["dl"].get(c.i, {}); t = c.why("K23")
    if d:
        main, role, near = d.get("K23_場面の線_数", ""), d.get("K23_役割の帯_数", ""), d.get("K23_役割の帯が近い", "") == "True"
        names = ("上の足", "止め3回", "キリ番", "抜け少")
        keys = ("上の足で引ける", "止め3回以上", "キリ番", "抜け3回未満")
        if main:
            px = dl.get("K23_場面の線_値段", "")
            lack = "・".join(n for n, k in zip(names, keys) if d.get("K23_場面の線_" + k) == NG)
            body = f"場面の線{px or ''}は{main}/4" + (f"(欠け:{lack})" if lack else "")
            if near and role: body += f"、近い役割の線{role}/4"
            if not px: c.miss("K23", "線の値段")
            return f"{head}{body}{mark(a)}", yn(main == "4" or near and role == "4")
        if near and role:
            px = dl.get("K23_役割の帯_値段", "")
            if not px: c.miss("K23", "役割の線の値段")
            return f"{head}役割の変わった線{px}は{role}/4{mark(a)}", yn(role == "4")
        if a == NA: return "水平線の4条件の決まり。場面の線も近い役割の線も水平でないので当てない→対象外", NA
        c.miss("K23", "条件の数"); return f"{head}当てはまる線が無い{mark(a)}", a
    if "平らな辺の4条件=×" in t: return f"{head}平らな辺は4条件がそろわず、役割の変わった線も無い{mark(a)}", NG
    if "役割が変わった線が無い" in t: return "水平線の4条件。抜けた辺は平らでなく、役割の変わった線も無い→" + a, NA
    m = re.search(r"役割が変わった線 ([\d.]+) まで 1時間足ATR の ([\d.]+)倍\(遠い\)", t)
    if m: return f"水平線の4条件。役割の線{float(m[1]):.3f}はATR{float(m[2]):.2f}本先で遠く当てない{mark(a)}", NA
    m = re.search(r"役割が変わった線 ([\d.]+) まで 1時間足ATR の ([\d.]+)倍.*?4条件のうち (\d)", t)
    if m: return f"{head}役割の線{m[1]}(ATR{float(m[2]):.2f}本先)は{m[3]}/4{mark(a)}", yn(m[3] == "4")
    if a == NA: return "水平線の4条件の決まり。場面の線が水平でないので当てない→対象外", NA
    c.miss("K23", "4条件の中身(三角の行)"); return f"{head}抜けた辺の線が条件を満たさない{mark(a)}", None


@item("K24")
def k24(c):
    a = c.a("K24"); t = c.why("K24")
    m = re.search(r"線 ([\d.]+) を (\d\d)-(\d\d) (\d\d:\d\d) に抜け始め", t)      # step_fr6_cols の形。時刻は日本時間のまま
    if m:
        head = f"帯へ戻るのを待つ決まり。{m[1]}を{int(m[2])}/{int(m[3])} {m[4]}抜け始め、"
        r2 = re.search(r"(\d\d)-(\d\d) (\d\d:\d\d) の(?:帯の外で閉じた)?([^で]+?)で返した", t)
        if r2: return f"{head}{int(r2[1])}/{int(r2[2])} {r2[3]}に{r2[4].split('・')[0]}で返した{mark(a)}", OK
        if "反転の足が無い" in t: return f"{head}帯へ戻ったが反転の足が無い{mark(a)}", NG
        if "まだ確かめの足" in t: return f"{head}抜けを確かめる足がまだ無い{mark(a)}", WAIT
        if "戻った足が無い" in t: return f"{head}帯へはまだ戻っていない{mark(a)}", WAIT
        if "一度も付いていない" in t: return f"{head}帯の外で終値がまだ付いていない{mark(a)}", WAIT
    m = re.search(r"線 ([\d.]+) を (\d\d)-(\d\d) (\d\d:\d\d) に抜けて .*?。([\d.]+) pips 離れ(.*) → ", t)
    if m:
        px, mo, dy, hm, far, rest = m.groups(); when = f"{int(mo)}/{int(dy)} {hm}"
        head = f"帯へ戻るのを待つ決まり。{px}を{when}抜け{far}pips離れ、"
        r2 = re.search(r"(\d\d)-(\d\d) (\d\d:\d\d) の(?:帯の外で閉じた)?(.+?)で返した", rest)
        r3 = re.search(r"(\d\d)-(\d\d) (\d\d:\d\d) から戻り", rest)
        if r2: return f"{head}{r2[3]}に{r2[4].split('・')[0]}で返した{mark(a)}", OK
        if "反転の足" in rest: return f"{head}戻ったが反転の足が無い{mark(a)}", NG
        if "戻った足が無い" in rest or "帯に戻った" in rest or "帯へ戻った足が無い" in rest: return f"{head}まだ戻っていない{mark(a)}", WAIT
        if r3: return f"{head}{r3[3]}から戻り中{mark(a)}", a
    if "戻りがまだ無い" in t: return "帯へ戻るのを待つ決まり。抜けた足で入る形で、戻りはまだ無い→" + a, WAIT
    if "確かめた足" in t: return "帯へ戻るのを待つ決まり。入る時刻までに抜けを確かめた足が無い→" + a, WAIT
    if "離れていない" in t: return "帯へ戻るのを待つ決まり。帯の外で終値が付いていない→" + a, WAIT
    c.miss("K24", "戻りの中身"); return f"帯へ戻るのを待つ決まり{mark(a)}", None


def k25_no(c, a):
    x = c.X["cx"].get(c.i, {}); head = "収束の中は入らない決まり。"
    if not x or not x.get("K25_upper_at_entry"): c.miss("K25", "2本の線の今の値段"); return f"{head}{mark(a)}", None
    u, l = float(x["K25_upper_at_entry"]), float(x["K25_lower_at_entry"]); lo, hi = min(u, l), max(u, l)
    inside = lo <= c.px <= hi; other = "下" if c.sg > 0 else "上"
    t = x["K25_brk_t"]; brk = x["K25_brk_line"]; line = f"上{u:.3f}・下{l:.3f}"
    if t and brk == other:
        when = jst(t)
        if inside or (u < l and not (c.px < lo or c.px > hi)):
            return f"{head}{when}に逆の側へ抜けた後、入る値段{c.px:.3f}は{line}の間に戻った{mark(a)}", NG
        return f"{head}{when}に逆の{brk}の線へ抜けた。線は{line}、入る値段{c.px:.3f}{mark(a)}", NG
    if not t and inside: return f"{head}{line}、入る値段{c.px:.3f}はまだ2本の間{mark(a)}", NG
    K25_ODD.add(c.i)
    return f"{head}{line}、入る値段{c.px:.3f}は線の外だが終値の抜けがまだ無い{mark(a)}", None


@item("K25")
def k25(c):
    a = c.a("K25"); t = c.why("K25"); head = "収束の中は入らず、抜けた方へ入る決まり。"
    if "三角の表のまま" in t: return f"{head}三角の線を抜けた所で入る{mark(a)}", OK
    seg = t.split(" | ")[0].split(" / ")[-1]
    m = re.search(r"線 上([\d.]*)・下([\d.]*)", seg)
    st = (c.det("K25") or "").strip()
    px = f"線は上{m[1]}・下{m[2]}、" if m and m[1] else ""
    if seg.startswith("K25_fix"):
        if a == NG: return k25_no(c, a)
        st = st if st in ("収束なし", "") else "同じ向きへ抜けた"
        x = c.X["cx"].get(c.i, {}); mine = "上" if c.sg > 0 else "下"
        if a == OK and x.get("K25_brk_t"):
            back = "(値段はその後2本の間)" if x.get("K25_upper_at_entry") and min(float(x["K25_upper_at_entry"]), float(x["K25_lower_at_entry"])) <= c.px <= max(float(x["K25_upper_at_entry"]), float(x["K25_lower_at_entry"])) else ""
            return f"{head}{jst(x['K25_brk_t'])}に入る向きの{x['K25_brk_line']}の線を抜けた{back}。{px.rstrip('、')}{mark(a)}", yn(x["K25_brk_line"] == mine)
    if "終値の抜けの時刻が無い" in t: return f"{head}{px}抜けの終値がまだ無い{mark(a)}", WAIT
    word = {"収束なし": "2本はすぼまっていない", "同じ向きへ抜けた": "入る向きへ抜けた", "逆へ抜けた": "逆の向きへ抜けた", "間": "まだ2本の間にいる"}
    if st in ("間", "逆へ抜けた") and m and m[1]:
        u, d = sorted((float(m[1]), float(m[2])), reverse=True); inside = d <= c.px <= u
        if st == "間" and not inside: return f"{head}{px}入る値段{c.px:.3f}は線の外だが抜けの決まりを満たさない{mark(a)}", NG
        if st == "逆へ抜けた" and inside: return f"{head}{px}逆へ抜けた後、入る値段{c.px:.3f}は間に戻った{mark(a)}", NG
    if st in word:
        if a == NG and st in ("収束なし", "同じ向きへ抜けた"):
            c.miss("K25", "×と内訳が合わない訳")
        return f"{head}{px}{'' if st == '収束なし' else f'入る値段{c.px:.3f}は'}{word[st]}{mark(a)}", NG if st in ("逆へ抜けた", "間") else OK if a == OK else None
    if m and m[1]:
        u, d = float(m[1]), float(m[2])
        out = c.px > u if c.sg > 0 else c.px < d
        return f"{head}{px}入る値段{c.px:.3f}は{'線の外' if out else '抜けていない'}{mark(a)}", None
    c.miss("K25", "2本の線の値段"); return f"{head}{mark(a)}", None


@item("K27")
def k27(c):
    a = c.a("K27"); r = c.X["fo"].get(c.i, {})
    head = "抜けだけで入らない。"
    if not r: c.miss("K27", "ため・注文・上の足の値"); return f"{head}{mark(a)}", None
    v = [r["K27_step10"], r["K27_値幅が縮んだ"], r["K27_線の向こうに注文"], r["K27_上の足と同じ向き"]]
    rise = "安値切上げ" if c.sg > 0 else "高値切下げ"
    body = f"{rise}{v[0]}・値幅比{r['K27_値幅の比']}{v[1]}・向こうの注文{v[2]}・上の足{v[3]}"
    return f"{head}{body}{mark(a)}", yn(all(x == OK for x in v))


@item("K28")
def k28(c):
    a = c.a("K28"); t = c.text("K28"); head = "線は実体がATR0.3本以上外で閉じ次の足も同じ向きで抜け。"
    new = c.why("K28") or c.X["fr6"].get(c.i, {}).get("K28_文", "")                    # 抜けの始まりから作り直した文(時刻は UTC)
    m = re.search(r"外へ出た足 (\S+?)、決めた足 (まだ無い|[\dT:-]+)", new)
    if m:
        if m[2] == "まだ無い": return f"{head}{jst(m[1])}に外へ出たが、確かめの足がまだ無い{mark(a)}", None
        return f"{head}{jst(m[1])}に外へ出て{jst(m[2])}の足で決まった{mark(a)}", OK if a == OK else None
    m = re.search(r"抜け幅(-?[\d.]+)pips=5分ATRの(-?[\d.]+)倍", t)
    if m and "届いた足は無い" in t:
        return f"0.3ATR以上外で閉じて抜け。線の外の足は{m[1]}pips={m[2]}本分で届かない{mark(a)}", NG
    if m:
        n = re.search(r"次の足は(同じ向き|逆向き|まだ)", t)
        when = re.search(r"足(\d{4}-\d\d-\d\dT\d\d:\d\d)の抜け幅", t)
        w = jst(when[1]) + "に" if when else ""
        nx = f"、次は{n[1]}" if n else ("、次の足はまだ" if "まだ" in t else "")
        again = None
        if n: again = yn(float(m[2]) >= .3 and n[1] == "同じ向き") if n[1] != "まだ" else WAIT
        elif "次の足はまだ" in t: again = WAIT
        return f"0.3ATR以上外で閉じ次も同じ向きで抜け。{w}{m[1]}pips={m[2]}本分{nx}{mark(a)}", again
    if "場面を選んだ条件" in t: return f"{head}これは三角の抜けを選んだ時の条件{mark(a)}", OK
    c.miss("K28", "抜け幅"); return f"{head}{mark(a)}", None


def axes(c):
    """3つの軸の ○×(戻りの帯・型・役割の線)。表に 3 つそろっていなければ空。"""
    v = [c.got.get(k, {}).get(c.i, "") for k in ("ax_fib", "ax_pat_m162", "ax_flip")]
    return f"戻りの帯{v[0]}・型{v[1]}・役割の線{v[2]}で、" if all(x in (OK, NG) for x in v) else ""


@item("K29")
def k29(c):
    a = c.a("K29"); t = c.why("K29")
    n = re.search(r"根拠の軸 (\d) 個", t)
    if n: return f"帯・型・役割の線の3つがそろう決まり。{axes(c)}そろったのは{n[1]}/3{mark(a)}", yn(n[1] == "3")
    m = re.search(r"軸(\d)/3\(戻りの帯([○×])・型([○×])・役割の線([○×])", t)
    if not m: c.miss("K29", "3つの軸"); return f"戻りの帯・型・役割の線の3つがそろう決まり{mark(a)}", None
    return f"帯・型・役割の線の3つがそろう決まり。帯{m[2]}型{m[3]}線{m[4]}で{m[1]}/3{mark(a)}", yn(m[1] == "3")


@item("K30")
def k30(c):
    a = c.a("K30"); t = c.why("K30")
    n = re.search(r"根拠の軸 (\d) 個", t)
    if n: return f"3軸が2つ以上で候補の決まり。{axes(c)}そろったのは{n[1]}/3{mark(a)}", yn(int(n[1]) >= 2)
    m = re.search(r"軸(\d)/3\(戻りの帯([○×])・型([○×])・役割の線([○×])", t)
    if not m: c.miss("K30", "3つの軸"); return f"軸が2つ以上で候補の決まり{mark(a)}", None
    return f"3軸が2つ以上で候補。戻りの帯{m[2]}・型{m[3]}・役割の線{m[4]}で{m[1]}/3{mark(a)}", yn(int(m[1]) >= 2)


@item("K31")
def k31(c):
    a = c.a("K31"); t = c.why("K31"); head = "直近の波の50〜61.8%戻りで入る決まり。"
    if "波の向きが逆" in t: return f"{head}4時間足の波が{c.side}の向きに無い{mark(a)}", NA
    d = c.got.get("K31_深さ_入る時刻", {}).get(c.i, "")
    dt = f"(戻り{float(d) * (1 if float(d) > 2 else 100):.0f}%)" if re.fullmatch(r"-?[\d.]+", d or "") else ""
    for key, word in (("届いていない", "帯の50%にまだ届いていない"), ("78.6%", "終値で78.6%より深く戻して失効"), ("半分より遠い", "帯まで4時間足ATRの半分より遠い"),
                      ("24本より前", "帯に触れたのが15分足24本より前"), ("今の値段が帯の中", f"入る値段{c.px:.3f}は帯の中か帯に触れて返した"),
                      ("向こう側に抜けた", "帯の向こう側に抜けたまま"), ("1本より短い", "波が4時間足1本より短く測れない")):
        if key in t:
            if not dt: c.miss("K31", "帯の値段・戻りの深さ")
            return f"{head}{word}{dt}{mark(a)}", OK if key == "今の値段が帯の中" else NG
    c.miss("K31", "帯の中身"); return f"{head}{mark(a)}", None


# ---- 型(K33・K34・K38・K39)----

def shape_of(t):
    m = re.search(r"(?:見る型|型)=([^(]+)\((\w+)足\)", t)
    if not m: return "", "", ""
    name, tf = m[1], {"M5": "5分足", "M15": "15分足", "H1": "1時間足", "H4": "4時間足"}.get(m[2], m[2] + "足")
    p = re.search(r"\) (底|天井|山) ((?:\d\d-\d\d \d\d:\d\d [\d.]+・?)+)", t)
    pts = ""
    if p:
        v = re.findall(r"[\d.]{6,}", p[2])
        v = [x for x in v if x.count(".") == 1]
        pts = p[1] + "・".join(v[:3])
    else:
        v = re.findall(r"\d\d:\d\d ([\d.]+)", t.split("。")[0])
        if v: pts = f"線の点{len(v)}個{v[0]}〜{v[-1]}"
    return name, tf, pts


@item("K33")
def k33(c):
    a = c.a("K33"); t = c.why("K33"); head = "下位足の反転の型を確かめる決まり。"
    if "見る型が無い" in t: return f"{head}三角・旗・首の型・三山がどれも無い{mark(a)}", NG
    name, tf, pts = shape_of(t)
    if not name: c.miss("K33", "型の名前と点"); return f"{head}{mark(a)}", None
    if "逆の型" in t: return f"{head}{tf}の{name}({pts})は{c.side}と逆{mark(a)}", NG
    if "崩れた型" in t: return f"{head}{tf}の{name}は首を抜けた後に山(底)を超え崩れた{mark(a)}", NG
    if "交わった" in t: return f"{head}{tf}の{name}は2本の線が交わって終わった{mark(a)}", NG
    if "形がはっきりしない" in t:
        r = t.split("形がはっきりしない: ")[1]
        r = re.sub(r"\(.*?\)", "", r).strip("。")[:18]
        return f"{head}{tf}の{name}は形が弱い: {r}{mark(a)}", NG
    m = re.search(r"首 ([\d.]+): (.*?)(?:\(|$)", t)
    if m:
        d = re.search(r"(\d\d)-(\d\d) (\d\d:\d\d) に抜けて", m[2])
        if "まだ抜けていない" in m[2]: return f"{head}{tf}の{name}、首{m[1]}はまだ抜けていない{mark(a)}", WAIT
        if d: return f"{head}{tf}の{name}、首{m[1]}を{jst(f'{d[1]}-{d[2]} {d[3]}', year_of(c))}に抜けた{mark(a)}", OK
        return f"{head}{tf}の{name}、首{m[1]}は{m[2][:10]}{mark(a)}", None
    if "抜け失敗" in t:
        m = re.search(r"(?:首|今の値段) ([\d.]+)\)?: 抜け失敗", t)
        return f"{head}{tf}の{name}は抜けた後に中へ戻って閉じた(抜け失敗){mark(a)}", NG
    if "確かめ前" in t:
        m = re.search(r"(\d\d)-(\d\d) (\d\d:\d\d) に抜けた", t)
        w = jst(f"{m[1]}-{m[2]} {m[3]}", year_of(c)) + "に" if m else ""
        return f"{head}{tf}の{name}は{w}抜けたが、抜けの確かめがまだ{mark(a)}", WAIT
    m = re.search(r"入る向きの線\(今の値段 ([\d.]+)\): (.*)", t)
    if m:
        d = re.search(r"(\d\d)-(\d\d) (\d\d:\d\d) に抜けて", m[2])
        conf = "確かめ済み" in m[2]
        if d:
            w = jst(f"{d[1]}-{d[2]} {d[3]}", year_of(c))
            return f"{head}{tf}の{name}の線{float(m[1]):.3f}を{w}に抜け{'確かめ済み' if conf else '確かめ前'}{mark(a)}", OK if conf else WAIT
        if "抜けていない" in m[2]: return f"{head}{tf}の{name}の線{float(m[1]):.3f}はまだ抜けていない{mark(a)}", WAIT
        return f"{head}{tf}の{name}の線{float(m[1]):.3f}: {m[2][:14]}{mark(a)}", None
    c.miss("K33", "抜けの状態"); return f"{head}{tf}の{name}({pts}){mark(a)}", None


def year_of(c):
    return int(c.got["入る時刻_utc"][c.i][:4])


@item("K34")
def k34(c):
    a = c.a("K34"); t = c.why("K34")
    head = "二つの山・底は高さ差0.5ATR内・深さ1.5・実体0.5以上。"
    if a == NA:
        why = "型が無いので" if "見る型が無い" in t else "型の向きが逆なので" if "逆の型" in t else "首が2点の型でないので"
        return f"二つの山・底の決まり。{why}当てない→対象外", NA
    m = re.search(r"高さの差 (-?[\d.]+)ATR.*?間の深さ (-?[\d.]+)ATR.*?内側へ (-?[\d.]+)ATR", t)
    if not m: c.miss("K34", "高さ・深さ・実体"); return f"{head}{mark(a)}", None
    x, y, z = map(float, m.groups())
    edge = x == .5 or y == 1.5 or z == .5
    return f"{head}差{m[1]}・深さ{m[2]}・実体{m[3]}{'(丸める前は少し外)' if edge and a == NG else ''}{mark(a)}", None if edge else yn(x <= .5 and y >= 1.5 and z >= .5)


@item("K36")
def k36(c):
    a = c.a("K36"); t = c.why("K36"); head = "抜けた支え抵抗が逆の役で働く決まり。"
    old = c.X["fw"].get(c.i, {})
    if not t and old.get("K36_turn") == a: t = old.get("理由", "")              # 答えが変わっていない行は元の理由の文
    if t == "抜け返された": return f"抜けた帯が逆の役で働く決まり。抜けた後、反対へ抜け返された{mark(a)}", NG
    if not t or ("帯が無い" in t and a != NG):
        c.miss("K36", "答えを替えた行の理由の文"); return f"{head}答えを作り直した行で、理由の文がまだ無い{mark(a)}", None
    m = re.search(r"帯([\d.]+)〜([\d.]+)\((\w+?足)\)", t)
    if "帯が無い" in t:
        n = re.search(r"入る時刻の5分足の終値\)([\d.]+)", t)
        px = n[1] if n else f"{c.px:.3f}"
        return f"{head}{px}の近くに使える帯が無い{mark(a)}", NG
    if not m: c.miss("K36", "帯の値段"); return f"{head}{mark(a)}", None
    band = f"{m[1]}〜{m[2]}"; tfn = m[3]
    w = [f"{int(x[0])}/{int(x[1])} {x[2]}" for x in re.findall(r"(\d\d)-(\d\d) (\d\d:\d\d)", t)]      # step_fw_k36why の文の時刻は日本時間のまま
    n = re.search(r"(?:止めは?|返した回が|帯で)(\d+)回", t)
    head = "抜けた帯が逆の役で働く決まり。"
    if "まだ無い" in t and "はっきり抜けた足" in t: return f"{head}{band}はまだはっきり抜けていない{mark(a)}", NG
    if "2回に足りない" in t:
        when = "抜け返された後の" if "抜け返された後の帯の止め" in t else "抜ける前の"
        if not n: c.miss("K36", "止めの回数"); return f"{head}{band}は{when}止めが2回に足りない{mark(a)}", NG
        return f"{head}{band}は{when}止めが{n[1]}回で2回未満{mark(a)}", NG
    if "抜け返された" in t: return f"{head}{band}を抜けた後、反対へ抜け返された{mark(a)}", NG
    k = re.search(r"周りを(\d+)回行き来", t)
    if k: return f"{head}{band}は終値が{k[1]}回行き来するもみ合い(4回以上){mark(a)}", NG
    if "普段の幅より遠い" in t: return f"{head}{band}に戻ったが今の値段{c.px:.3f}は帯から遠い{mark(a)}", NG
    if "戻って止まった足はまだ無い" in t: return f"{head}{band}を抜けて離れたが、戻って止まる足がまだ{mark(a)}", WAIT
    if "戻された" in t: return f"{head}{band}を抜けたが{tfn}の終値で戻された{mark(a)}", NG
    if "広すぎる" in t:
        k = re.search(r"普段の幅の([\d.]+)倍", t)
        return f"{head}帯{band}の幅が4時間足ATRの{k[1] if k else ''}本分で広すぎる{mark(a)}", NG
    if "離れた足がまだ無い" in t: return f"{head}{band}を抜けたが帯から離れた足がまだ無い{mark(a)}", WAIT
    if "戻って止まった" in t and len(w) >= 2:
        return f"{head}{band}を{w[0]}に抜け{w[-1]}に戻って止まった{mark(a)}", OK
    c.miss("K36", "帯の使われ方")
    return f"{head}帯{band}({tfn}){mark(a)}", None


@item("K38")
def k38(c):
    a = c.a("K38"); t = c.why("K38"); head = "見分ける型(双・三山・三角・旗)かを見る決まり。"
    if "見る型が無い" in t: return f"{head}どの型も無い{mark(a)}", NG
    name, tf, pts = shape_of(t)
    if not name: c.miss("K38", "型の名前"); return f"{head}{mark(a)}", None
    base = f"{head}{tf}の{name}"
    if "逆の型" in t: return f"{base}は{c.side}と逆{mark(a)}", NG
    if "崩れた型" in t: return f"{base}は首を抜けた後に崩れた{mark(a)}", NG
    if "形の決まり:" in t:
        r = re.sub(r"\(.*?\)", "", t.split("形の決まり: ")[1]).strip("。")[:16]
        return f"{base}は形が弱い: {r}{mark(a)}", NG
    m = re.search(r"上 (\d+) 点・下 (\d+) 点(.*)", t)
    if m:
        ok = int(m[1]) >= 2 and int(m[2]) >= 2 and "要る" not in m[3]
        return f"{base}、そろった後の点が上{m[1]}・下{m[2]}{mark(a)}", yn(ok)
    if "一番外" in t: return f"{base}({pts})は左20本でも一番外{mark(a)}", OK
    return f"{base}({pts}){mark(a)}", None


@item("K39")
def k39(c):
    a = c.a("K39"); t = c.why("K39"); head = "型を骨組みの形でも照らす決まり。"
    if "見る型が無い" in t: return f"{head}型が無いので照らさない{mark(a)}", NA
    name, tf, _ = shape_of(t)
    m = re.search(r"照らした (\d+)/(\d+)", t)
    if m: return f"{head}{tf}の{name}の点{m[2]}個中{m[1]}個が合う(4分の3以上で○){mark(a)}", yn(4 * int(m[1]) >= 3 * int(m[2]))
    if "なので×" in t: return f"{head}{tf}の{name}は型の見分けが×なので×{mark(a)}", NG
    if "対象外" in t: return f"{head}{tf}の{name}は型の見分けが×なので照らさない{mark(a)}", NA
    c.miss("K39", "照らした結果"); return f"{head}{mark(a)}", None


def k40_src(c):
    """K40 の訳の元。帯が前と同じ行は step_fg_k40、帯を替えた行は step_gb_dep の K40_side2 の列。-> (言い添え, 訳, 足の時刻, 足の種類, 帯, 値段)"""
    g = c.X["gb"].get(c.i, {}); f = c.X["fg"].get(c.i, {})
    r = g.get("K40_side2_理由", "")
    if r and r != "戻りの帯は前と同じ":
        pre = "帯を取り直して、" if "取り直した" in r else "失効した波の帯を除いて、"
        why = r.split("。")[1] if "。" in r else ""
        lo, hi = g.get("K40_side2_帯_下", ""), g.get("K40_side2_帯_上", "")
        return pre, why, g.get("K40_side2_足の時刻", ""), "", g.get("K40_side2_帯の名前", ""), f"{lo}〜{hi}" if lo else ""
    px = f.get("線の値段", "") or (f"{f['帯_下']}〜{f['帯_上']}" if f.get("帯_下") else "")
    return "", f.get("理由_×", ""), f.get("足の時刻", ""), f.get("足の種類", ""), f.get("帯の名前", ""), px


@item("K40")
def k40(c):
    a = c.a("K40"); head = "根拠の帯の中で反転の足が出てから入る決まり。"; t = c.why("K40"); h2 = "帯の中で反転の足が出てから入る決まり。"      # step_gb2_cols の形
    m = re.search(r"(\d{4}-\d\d-\d\dT\d\d:\d\d)\(UTC\)の(?:\d+分足)の(.+?)が(.+?)\(([\d.]+)〜([\d.]+)\)に触れた", t)
    if m: return f"{h2}{jst(m[1])}の{m[2].split('・')[0]}が{m[3]}{m[4]}〜{m[5]}に触れた{mark(a)}", OK
    new = {"反転の足はあるが根拠の帯・線に触れない": "反転の足はあるが帯や線に触れていない", "反転の足が無い": "見た足に反転の足が無い", "触れたが終値が反対側": "帯に触れたが終値が反対側",
           "見る足が無い": "見る足が無い", "根拠の帯・線が1つも無い": "根拠の帯も線も無い", "入る時刻までに戻りが無い": "入る時刻までに線へ戻っていない"}
    for k, v in new.items():
        if t.startswith(k): return f"{h2}{v}{mark(a)}", NG if k != "根拠の帯・線が1つも無い" else UNK
    pre, why, t, kind, band, px = k40_src(c)
    head = "帯の中で反転の足が出てから入る決まり。" + pre
    if a == OK and t:
        return f"{head}{jst(t)}の{kind.split('・')[0] or '反転の足'}が{band}{px}で出た{mark(a)}", OK
    words = {"足が無い": "帯の中に反転の足が無い", "足はあるが線に触れない": "反転の足が線に触れていない", "線に触れない": "反転の足が線に触れていない", "触れたが反対側": "線に触れたが反対側で返した"}
    if why in words: return f"{head}{words[why]}{mark(a)}", NG
    if a == WAIT: return f"{head}入る時刻までに足がまだ決まらない{mark(a)}", WAIT
    c.miss("K40", "反転の足"); return f"{head}{mark(a)}", None


@item("K41")
def k41(c):
    a = c.a("K41"); t = c.why("K41") or ""
    m = re.search(r"K41_source=(\S*) K41_bar_t=(\S*) K41_name=(\S*)", t)
    head = "確かめの足は名前と形が決まった物を使う決まり。"
    n = re.search(r"見た足: (\S+?)\((\d+) 本\)。(?:(\S+) の (\S+) → ○|数える形の足が無い)", t)      # step_fr6_cols の形
    if n:
        place = {"K24の戻りの足": "戻りの足", "K40の足": "帯の中の足", "今の足": "今の足"}.get(n[1], "足")
        if n[3]: return f"{head}{place}は{jst(n[3])}の{n[4].split('・')[0]}{mark(a)}", OK
        return f"{head}{place}{n[2]}本に名前の付く形が無い{mark(a)}", NG
    if not m: c.miss("K41", "足の名前"); return f"{head}{mark(a)}", None
    src, when, name = m.groups()
    place = {"K24の戻りの足": "戻りの足", "K40の足": "帯の中の足", "今の足": "今の足"}.get(src, "足")
    if name:
        w = f"{jst(when)}の" if when else ""
        if not when: c.miss("K41", "足の時刻")
        return f"{head}{place}は{w}{name.split('・')[0]}{mark(a)}", OK
    return f"{head}{place}に名前の付く形が無い{mark(a)}", NG


@item("K42")
def k42(c):
    a = c.a("K42"); r = c.X["fo"].get(c.i, {}); v = c.vals("K42")
    head = "抜けた向きの実体が普段の値幅1本分以上の足で確かめる。"
    if not r: c.miss("K42", "確認の足"); return f"{head}{mark(a)}", None
    t = r["K42_確認の足の時刻"]
    if t:
        size = f"実体{float(v['実体の本数']):.1f}本分" if v else ""
        if not v: c.miss("K42", "確認の足の実体の本数")
        again = yn(float(v["実体の本数"]) >= 1 - 1e-9) if v else OK
        return f"{head}{jst(t)}の足が確認の足({size}){mark(a)}", again
    return f"{head}{jst(r['抜けの始まり'])}の抜けから入るまでに無い{mark(a)}", NG


@item("K43")
def k43(c):
    a = c.a("K43"); d = kv(c.det("K43")); head = "戻り1〜2回・深さATR0.3〜1.0で返す決まり。"
    if a == NA: return f"{head}抜けた足で入る形で戻りを待たないので当てない→対象外", NA
    t = c.why("K43"); m = re.search(r"戻った回数 (\d+) 回.*?深さ (-?[\d.]+) 本分", t)      # step_fr6_cols の形
    if m:
        dep = float(m[2]); edge = dep in (.3, 1.0)
        return f"{head}戻り{m[1]}回・深さ{m[2]}本分{'(丸める前は範囲の外)' if edge and a == NG else ''}{mark(a)}", None if edge else yn(m[1] in ("1", "2") and .3 <= dep <= 1.0)
    if "戻った足がまだ無い" in t: return f"{head}確かめの後、線の帯へ戻った足がまだ無い{mark(a)}", WAIT
    n, dep = d.get("K43_回数", ""), d.get("K43_深さ_ATR", "")
    if not n or not dep: c.miss("K43", "戻りの回数と深さ"); return f"{head}{mark(a)}", None
    edge = float(dep) in (.3, 1.0)
    return f"{head}戻り{n}回・深さ{dep}本分{'(丸める前は範囲の外)' if edge and a == NG else ''}{mark(a)}", None if edge else yn(n in ("1", "2") and .3 <= float(dep) <= 1.0)


@item("K44")
def k44(c):
    a = c.a("K44")
    return f"指標だけを根拠に入らない決まり。指標を止めても同じ場面と抜けの足が出る{mark(a)}", OK if a == OK else None


BB = {"収縮中(歩いていない)": "ボリンジャーの幅が狭まる", "収縮中": "ボリンジャーの幅が狭まる", "エクスパンション": "ボリンジャーの幅が広がる",
      "上へバンドウォーク": "値段がボリンジャー上端に沿う", "下へバンドウォーク": "値段がボリンジャー下端に沿う", "スクイーズ": "ボリンジャーの幅がとても狭い"}


@item("K45")
def k45(c):
    """決まり(items_text_indi.csv の K45)の通った枝だけを書く。材料は step_wd5_k45.py"""
    a = c.a("K45"); x = c.X["k45"].get(c.i)
    if x is None:
        if a == UNK: return f"指標を読む足が140本に足りないので分からない{mark(a)}", UNK
        c.miss("K45", "指標の値"); return f"指標の枝の材料が無い{mark(a)}", None
    st, tf, want = x["状態"], x["足"], x["枝の答え"]
    if st == "スクイーズ": return f"{tf}足:帯の幅が直近120本の下から2割以内(縮み切り)なので待つ{mark(a)}", want
    if st == "不明": return f"{tf}足:トレンドでもレンジでもなく、状態が決まらないので分からない{mark(a)}", want
    d = int(x["MACD差"])
    if st == "レンジ":
        if x["RSI帯"] != "真ん中":
            return f"{tf}足はレンジ({c.side})。RSI{x['RSI']}は{x['RSI帯']}なので逆向きに読む{mark(a)}", want
        pos = {1: "上", -1: "下", 0: "同じ所"}[d]
        return f"{tf}足はレンジ({c.side})。RSI{x['RSI']}は真ん中なのでMACDで見る。MACDが合図線の{pos}{mark(a)}", want
    side = {1: "上", -1: "下", 0: "同じ"}[int(x["終値の側"])]; slope = {1: "上向き", -1: "下向き", 0: "横ばい"}[int(x["平均の向き"])]
    head = f"{tf}足はトレンド。終値は20本平均の{side}・平均は{slope}・MACD3つ中{x['MACD味方数']}つが{c.side}向き"
    ma = c.sg * int(x["終値の側"]) > 0 and c.sg * int(x["平均の向き"]) > 0
    macd = int(x["MACD味方数"]) >= 2
    if ma and macd and x["逆の帯歩き"] == "1": tail = "。逆の帯の外を歩くので分からない"
    elif ma != macd: tail = "。片方だけで分からない"
    else: tail = mark(a)
    return head + tail, want


def marks8(t):
    m = re.search(r"8項目とも記録:\s*○(\d+) ×(\d+) 分からない(\d+)", t)
    return m


@item("K47")
def k47(c):
    a = c.a("K47"); t = c.why("K47"); m = marks8(t)
    if not m: c.miss("K47", "8項目の数"); return f"8項目を味方・逆・不明で記録する決まり{mark(a)}", None
    return f"入る前に8項目を味方・逆・不明で記録する決まり。8つとも記録(味方{m[1]}・逆{m[2]}・不明{m[3]}){mark(a)}", yn(sum(map(int, m.groups())) == 8)


@item("K48")
def k48(c):
    a = c.a("K48"); t = c.why("K48"); head = "迷ったら入らない決まり。"
    first = t.split("。型の抜け")[0]
    if first.startswith("割れている:"):
        v = first.split(":")[1].strip().split("、")
        s = "・".join(v[:3]) + (f"ほか{len(v) - 3}" if len(v) > 3 else "")
        return f"{head}8項目で逆がある({s}){mark(a)}", NG
    if "分からない項目がある" in first:
        v = re.findall(r"(上の足の向き|ダウの形|支え・抵抗|型|ローソク足|指標|ファンダ|損切りの位置)\(", first + "(")
        return f"{head}逆は無いが分からない: {'・'.join(dict.fromkeys(v)) or '一部'}{mark(a)}", UNK
    if "8項目とも○" in first: return f"{head}8項目すべて味方{mark(a)}", OK
    c.miss("K48", "割れ方"); return f"{head}{mark(a)}", None


@item("K49")
def k49(c):
    a = c.a("K49"); t = c.why("K49")
    m = re.search(r"区分=(\S+?)\(○の軸 (\d)/5\).*?ダウ(○|×|分からない) 線(○|×|分からない) 平均線(○|×|分からない) オシレーター(○|×|分からない) 値動き(○|×|分からない)", t)
    if not m: c.miss("K49", "5軸"); return f"5軸で○が3以上なら候補の決まり。この行は5軸の値が無い{mark(a)}", None
    names = ("ダウ", "線", "平均線", "振れ", "値動き"); v = m.groups()[2:]
    good = [x for x, y in zip(names, v) if y == OK]; un = [x for x, y in zip(names, v) if y == UNK]
    r = re.search(r"○は(\d)(?:〜(\d))?個", t)
    lo, hi = (int(r[1]), int(r[2] or r[1])) if r else (len(good), len(good) + len(un))
    again = OK if lo >= 3 else NG if hi < 3 else UNK
    body = f"5つのうち○は{lo}" + (f"({'・'.join(good)})" if good else "")
    if un: body += f"、分からないは{len(un)}({'・'.join(un)})"
    end = {OK: "3以上なので候補", NG: f"多くても{hi}で見送り" if hi > lo else "3未満で見送り", UNK: "3に届くか決まらない"}[again]
    return f"{body}。{end}{mark(a)}", again


@item("K50")
def k50(c):
    a = c.a("K50"); t = c.why("K50")
    q = dict(re.findall(r"問(\d)=(○|×|まだ|分からない)", t))
    names = {"1": "流れ", "2": "支える線", "3": "上下の足", "5": "反転の足", "6": "損切り場所"}
    head = "6問に×があれば待つ決まり(指標の問は記録だけ)。"
    if len(q) < 6: c.miss("K50", "6問の答え"); return f"{head}{mark(a)}", None
    ng = [names[k] for k in names if q[k] == NG]; un = [names[k] for k in names if q[k] == UNK]
    wait = [names[k] for k in names if q[k] == WAIT]
    again = NG if ng else WAIT if wait else UNK if un else OK
    body = f"×は{'・'.join(ng)}" if ng else f"まだは{'・'.join(wait)}" if wait else f"不明は{'・'.join(un)}" if un else "5問とも○"
    return f"{head}{body}{mark(a)}", again


@item("K52")
def k52(c):
    a = c.a("K52"); head = "損切りと利確は入る前に決めて動かさない。"
    ok = c.sg * (c.px - c.sl) > 0 and c.sg * (c.tp - c.px) > 0
    return f"{head}{c.side}{c.px:.3f}、損切り{c.sl:.3f}・利確{c.tp:.3f}を先に決定{mark(a)}", yn(ok)


@item("K53")
def k53(c):
    a = c.a("K53"); t = c.why("K53")
    m = re.search(r"K53_線の種類=(\S+) K53_線=([\d.]+) K53_外へpips=(-?[\d.]+) K53_要るpips=(-?[\d.]+)", t)
    head = "損切りは根拠が崩れる所の外へ。"
    if not m: c.miss("K53", "根拠の線"); return f"{head}{mark(a)}", None
    kind, line, out, need = m.groups()
    ok = float(out) >= float(need) - 1e-3 if float(need) > 0 else float(out) > 0
    nd = f"{need}pips以上" if float(need) > 0 else ":線の外ならよい"
    o = float(out); where = f"の{o:.1f}pips外" if o > 0 else f"より内側{-o:.1f}pips" if o < 0 else "のちょうど上(外でない)"
    return f"{head}{kind}{float(line):.3f}{where}(要{nd}){mark(a)}", yn(ok)


@item("K54")
def k54(c):
    a = c.a("K54"); v = c.vals("K54"); head = "固定幅だけの損切りは不可。"
    x = c.X["k54mark"].get(c.i)
    if x:                                        # 目印を越えていた行(PREREG_clean 50 行目)。step_wd4_k54mark.csv
        mk, end = float(x["目印"]), float(x["一番端"])
        hill, broke, not_ = ("谷", "割った", "割っていない") if c.sg > 0 else ("山", "越えた", "越えていない")
        close = c.X["k54close"][c.i]["終値で割った"]                      # step_wd11_mark.py(5分足の終値)
        how = f"目印の{hill}{mk:.3f}を5分足の終値でも{broke}" if close == OK else f"目印の{hill}{mk:.3f}はひげで{broke}だけ(5分足の終値は{not_})"
        return f"{how}。先の一番端{end:.3f}の1pip外{c.sl:.3f}が損切り{mark(a)}", yn(c.sg * (end - c.sl) > 1e-9)
    x = c.X["k54add"].get(c.i)
    if not v and x:                                                    # 後で足した 4 行(step_wd3_k54add)
        px, when = float(x["元の値段"]), jst(x["元の5分足"])
        if x["元は確定した5分足の山谷"] == OK: return f"{head}損切り{c.sl:.3f}は{when}の山谷{px:.3f}の外{mark(a)}", yn(c.sg * (px - c.sl) > 1e-9)
        return f"{head}損切り{c.sl:.3f}は{when}の足の端{px:.3f}の外。山谷はまだ未確定{mark(a)}", None
    if not v:
        c.miss("K54", "損切りの元の山谷の値段・時刻"); return f"{head}損切り{c.sl:.3f}の元の山谷の記録が無い{mark(a)}", None
    px = float(v["山谷の値段"])
    return f"{head}損切り{c.sl:.3f}は{jst(v['山谷の時刻'])}の山谷{px:.3f}の外{mark(a)}", yn(c.sg * (px - c.sl) > 1e-9)


@item("K56")
def k56(c):
    a = c.a("K56")
    risk, gain = abs(c.px - c.sl) * 100, abs(c.tp - c.px) * 100
    r = gain / risk if risk else 0
    return f"利確は損切りの2倍以上の決まり。損{risk:.1f}pips・得{gain:.1f}pipsで{r:.2f}倍{mark(a)}", yn(r >= 2 - 1e-9)


@item("K57")
def k57(c):
    a = c.a("K57"); v = c.vals("K57"); head = "利確は実際の節目に置く決まり。"
    if not v: c.miss("K57", "利確の節目"); return f"{head}利確{c.tp:.3f}{mark(a)}", None
    kinds = [x for x in c.X["m"].get(c.i, {}).get("利確の種類", "").split("・") if x and x != "1時間足の小さい山谷"]
    if v["節目"]:
        first = v["節目"].split(" / ")[0]
        return f"{head}利確{c.tp:.3f}の3pips以内に{first}{mark(a)}", OK
    if kinds: return f"{head}利確{c.tp:.3f}は{kinds[0]}に置いた{mark(a)}", OK
    return f"{head}利確{c.tp:.3f}の3pips以内に日足・週足・4時間足の山谷も1円も無い{mark(a)}", NG


@item("K59")
def k59(c):
    a = c.a("K59")
    return f"勝ち負けの後に振り返る決まり。まだ結果を見ていないので書けない{mark(a)}", WAIT


def tables_dir(tmp):
    """step_gb_dep に K09_main が空の行がある間だけ: 同じ行の K09_理由 から ○× を入れた写しを一時の場所に作る(元の表は変えない)"""
    p = TAB / "step_gb_dep.csv.gz"
    if not p.exists(): return TAB
    t = pd.read_csv(p, comment="#", dtype=str, keep_default_na=False)
    e = t.K09_main == ""
    if not e.any(): return TAB
    print("注意: step_gb_dep の K09_main が空", int(e.sum()), "行。理由の文から入れて読む:", list(t.id[e]))
    t.loc[e, "K09_main"] = ["○" if "届いた物:" in x else "×" for x in t.K09_理由[e]]
    for f in TAB.iterdir():
        if f.name != p.name: (Path(tmp) / f.name).symlink_to(f)
    t.to_csv(Path(tmp) / p.name, index=False, compression="gzip")
    return Path(tmp)


WORDS = (("陰の包み足", "前の足を包む陰線"), ("陽の包み足", "前の足を包む陽線"), ("包み足", "前の足を包む足"), ("上ヒゲピンバー", "長い上ひげの足"), ("下ヒゲピンバー", "長い下ひげの足"),
         ("ピンバー", "長いひげの足"), ("長い上ヒゲ", "長い上ひげの足"), ("長い下ヒゲ", "長い下ひげの足"), ("陰の確認サイズ", "大きめの陰線"), ("陽の確認サイズ", "大きめの陽線"),
         ("パワームーブ", "とても大きい足"), ("はらみ足", "前の足に収まる足"))


def plain(t):
    """分からない言葉を言い換える。ATR=普段の足の値幅"""
    for a, b in WORDS: t = t.replace(a, b)
    t = re.sub(r"(\d+分足|\d+時間足|日足)ATR([\d.]+)本", r"\1の普段の値幅\2本", t)
    t = t.replace("実体ATR", "実体が普段の値幅").replace("ATRの半分", "普段の値幅の半分")
    t = re.sub(r"ATR([\d.〜]+)(本分|本|以内|以上)?", lambda m: f"普段の値幅{m[1]}{m[2] or '本分'}", t)
    return t.replace("差普段", "差は普段")


BAD = re.compile(r"[?？]|(?<![A-Za-z])(?:nan|NaN|None)(?![A-Za-z])|[○×] ?/|/ ?[○×]")      # 最後の 2 つ = 表の値がそのまま並んだ形


def gate(rows):
    """置く前の点検。rows = (id, 項目, 文)。文に ? ? nan None があれば止める(表は書き換えない)。"""
    bad = [(i, k, s) for i, k, s in rows if BAD.search(s)]
    if bad: raise SystemExit(f"止めた: 文に ? nan None か「/ ○/」の並びがある {len(bad)}行 {bad[:3]}")


# 文の値を読む表。答え・理由の表は join が決める。表が新しくなったらここを直す
SRC = dict(bn="step_bn_items2", bg="step_bg2_table")     # 答えには使わない。つなぎの理由が「前の表の理由のまま」の行の文の元
FROM_PLAN = dict(fo=("K27", "理由の表"), m=("K56", "元の表"))   # 文の材料。表の名前はつなぎの設定(plan3)から取る


def use_k23(P, got):
    """決め70の K23(step_ck_swap.K23T)。つなぎがまだこの表を使っていない間だけ、答えと理由をこの表から取る(差し替えはここ 1 か所)"""
    SW = J.SW; p = TAB / f"{SW.K23T}.csv.gz"
    mine = [x for x in P if x["項目"] == "K23" and x["種類"] == "答え"]
    if not p.exists() or all(x["元の表"] == SW.K23T for x in mine): return
    t = pd.read_csv(p, comment="#", dtype=str, keep_default_na=False)
    got["K23"] = dict(zip(t.id, t.K23)); got["K23_理由"] = dict(zip(t.id, t.K23_理由))
    for x in mine: x["理由の表"] = SW.K23T
    K23_FROM_TABLE.append(SW.K23T)


def load(argv):
    with tempfile.TemporaryDirectory() as tmp:
        orig = J.module                                             # 理由の直し(step_ck_plainwhy)は言葉の表を読むので、作る側では通さない(循環する)
        J.module = lambda tab, name: types.SimpleNamespace(plain=lambda got, tab: ({}, [])) if name == "step_ck_plainwhy" else orig(tab, name)
        global PLAN
        P, ids, got, moved, bad = J.build(tables_dir(tmp)); PLAN = P
        J.module = orig
    use_k23(P, got)
    if argv:
        t = pd.read_csv(argv[0], comment="#", dtype=str, keep_default_na=False)
        for col in t.columns:
            if re.match(r"K\d\d(_理由|_内訳)?$", col): got[col] = dict(zip(t.id, t[col]))
    return got, bad


OUT = TAB / "step_wd_words_v7.csv.gz"
SHA = TAB / "step_wd_words_v7_sha.csv"


def sha(p):
    import hashlib
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def check():
    """文を作った時の表と今の表が同じか。違えば止まる(古い表で作った文を使わない)"""
    if not SHA.exists(): sys.exit("止める: sha の記録が無い。作り直す")
    old = [x.split(",") for x in SHA.read_text().splitlines()[1:]]
    ng = [n for n, h in old if not (HERE / n).exists() or sha(HERE / n) != h]
    if ng: sys.exit("止める: 文を作った後に変わった表・文がある " + " ".join(ng))
    print("sha 一致", len(old), "個")


def jst_mark(s):
    """時刻(足は終わりの時刻)のある文に「日本時間」と 1 回だけ書く。80 字を超える時は頭の決まりの 1 文を落とす"""
    if not re.search(r"\d+/\d+ \d\d?:\d\d", s): return s
    head, ans = s.rsplit("→", 1)
    out = f"{head}(日本時間)→{ans}"
    if len(out) > LIMIT and "。" in head: out = f"{head.split('。', 1)[1]}(日本時間)→{ans}"
    return out


def main(argv):
    if argv == ["--check"]: return check()
    import subprocess
    for f in ("step_wd4_k54mark.py", "step_wd11_mark.py", "step_wd12_k25.py", "step_wd13_neck.py", "step_wd15_once.py", "step_wd9_wk.py"):            # K54 と K41 の材料を今の表で作り直す
        subprocess.run([sys.executable, "-B", "-"], input=(HERE / "code" / f).read_text(), text=True, cwd=HERE / "code", check=True)
    read0, seen = pd.read_csv, {}

    def read1(p, *a, **k):                                           # 読んだ表の sha を控える
        if isinstance(p, (str, Path)) and Path(p).resolve().is_relative_to(HERE): seen.setdefault(Path(p).resolve(), sha(p))
        return read0(p, *a, **k)
    pd.read_csv = read1
    got, bad = load(argv)
    spn = importlib.util.spec_from_file_location("wd_new", HERE / "code/step_wd6_new.py"); N = importlib.util.module_from_spec(spn); spn.loader.exec_module(N)
    newT = N.load(TAB, PLAN, got); N.register(F, sys.modules[__name__])
    X = dict({k: rd(n) for k, n in SRC.items()}, v={})
    for key, (item, col) in FROM_PLAN.items():
        names = {p[col] for p in PLAN if p["項目"] == item and p["種類"] == "答え"}; assert len(names) == 1, (item, names)
        X[key] = rd(names.pop())
    X["new"] = newT
    X["k54add"] = {r["id"]: r for r in pd.read_csv(TAB / "step_wd3_k54add.csv", comment="#", dtype=str, keep_default_na=False).to_dict("records")}
    for r in pd.read_csv(TAB / "step_wd2_values.csv.gz", comment="#", dtype=str, keep_default_na=False).itertuples():
        X["v"].setdefault((r.id, r.項目), {})[r.値の名前] = r.値
    for key, fn in (("k54mark", "step_wd4_k54mark.csv"), ("k54close", "step_wd11_mark.csv")):
        X[key] = {r["id"]: r for r in pd.read_csv(TAB / fn, comment="#", dtype=str, keep_default_na=False).to_dict("records")}
    sp9 = importlib.util.spec_from_file_location("wd_fs9", HERE / "code/step_fs9_read.py"); FS9 = importlib.util.module_from_spec(sp9); sp9.loader.exec_module(FS9)
    ids = list(got["K01"])
    rows, diff, nochk = [], collections.defaultdict(list), collections.Counter()
    for i in ids:
        c = C(i, got, X)
        for k, f in F.items():
            if i not in got.get(k, {}):
                MISS[(k, "答えそのもの(つなぎの表に無い)")].add(i)
                rows.append((i, k, "", "答えがまだ無いので理由も書けない")); continue
            if not got[k][i]:                                   # 作り直しの途中で答えが空の行
                MISS[(k, "答えが空")].add(i)
                rows.append((i, k, "", "答えを作り直している途中で、まだ空")); continue
            s, again = f(c)
            if k == "K22" and c.tri and re.search(FS9.TYPE, s): s = re.sub(FS9.TYPE, FS9.tri(i), s)
            s = plain(re.sub(r"\s+", " ", s).strip())
            s = jst_mark(s)
            rows.append((i, k, got[k][i], s))
            if again is None: nochk[k] += 1
            elif again != got[k][i]: diff[(k, got[k][i], again)].append(i)
    gate((i, k, s) for i, k, _a, s in rows)
    out = pd.DataFrame(rows, columns=["id", "項目", "答え", "理由_言葉"])
    ch = [str(p.relative_to(HERE)) for p, h in seen.items() if sha(p) != h]
    if ch: sys.exit("止める: 作っている間に表が書き替わった " + " ".join(ch))
    with open(OUT, "wb") as fh:
        import gzip
        with gzip.GzipFile(fileobj=fh, mode="wb", mtime=0) as z:
            head = "# 実験。観測専用 / 売買未使用。手順WD。45項目の理由を読める言葉にした。答えは変えていない。勝ち負けは無い。作り方 code/step_wd_words.py\n"
            z.write((head + out.to_csv(index=False)).encode())
    for f in [HERE / "code" / n for n in ("step_wd_words.py", "step_wd6_new.py", "step_wd9_wk.py", "step_wd11_mark.py", "step_wd12_k25.py", "step_wd13_neck.py", "step_wd15_once.py", "step_wd4_k54mark.py", "step_ck_join3.py", "step_ck_swap.py")] + [TAB / "step_ck_plan3.csv", OUT]: seen[f.resolve()] = sha(f)
    SHA.write_text("file,sha256\n" + "".join(f"{p.relative_to(HERE)},{h}\n" for p, h in sorted(seen.items())))
    names = re.compile(r"step_|K\d\d|\.csv|_[a-z]{2,}|列")
    empty = out[(out.理由_言葉.str.len() < 12)]
    named = out[out.理由_言葉.str.contains(names)]
    long_ = out[out.理由_言葉.str.len() > LIMIT]
    print("行", len(out), "id", len(ids), "項目", len(F), "空", len(empty), "表や列の名前", len(named), "80字超", len(long_))
    for x in (named, long_):
        for k, g in x.groupby("項目"): print("  ", k, len(g), g.id.iloc[0], len(g.理由_言葉.iloc[0]), g.理由_言葉.iloc[0])
    print("違い", sum(map(len, diff.values())))
    for (k, a, b), v in sorted(diff.items()): print("  ", k, "表", a, "作り直し", b, len(v), v[:4])
    print("作り直せない", dict(sorted(nochk.items())))
    print("値が無い")
    for (k, w), v in sorted(MISS.items()): print("  ", k, w, len(v), sorted(v)[:3])
    print("K23 はつなぎを通さず表から", K23_FROM_TABLE)
    print("join", bad)
    print("K25 どれにも当てはまらない", sorted(K25_ODD))


if __name__ == "__main__":
    main(sys.argv[1:])
