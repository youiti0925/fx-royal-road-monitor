"""実験。観測専用 / READY通知不可 / 売買未使用。手順BG: 控え(公式ページ)から発言の記録を作る(通信なし)。
元の official_remarks は変えない。足すのは 2022-02-11〜2022-08-31 と 2023-03-01〜2024-01-31 だけ。全文は書かない(1文120字まで・1会見6文まで)。
python3 -B step_bg_build.py -> tables/step_bg_remarks.csv, step_bg_fx_words.csv, step_bg_coverage.csv"""
import csv
import datetime as dt
import html
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from zoneinfo import ZoneInfo
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
RP = HERE.parent
sys.path.insert(0, str(HERE / "code")); sys.path.insert(0, str(RP / "official_remarks/code"))
import step_bg_fetch as F
import step_bg_collect as C
import fed
import fsa
TAB = HERE / "tables"
UTC, JST = ZoneInfo("UTC"), ZoneInfo("Asia/Tokyo")
OLD = ("2022-09-01", "2023-02-28")                              # 元の記録の期間(ここは足さない)
new_period = lambda d: C.A <= d <= C.B and not OLD[0] <= d <= OLD[1]
Z = str.maketrans("０１２３４５６７８９", "0123456789")
CITY = (("ワシントン", "America/New_York"), ("ボン", "Europe/Berlin"), ("ケーニヒス", "Europe/Berlin"), ("ベンガルール", "Asia/Kolkata"), ("ガンディナガル", "Asia/Kolkata"),
        ("アーメダバード", "Asia/Kolkata"), ("仁川", "Asia/Seoul"), ("マラケシュ", "Africa/Casablanca"))
F_REM = "event_id,org,speaker,kind,title,date_local,time_local,tz,datetime_utc,datetime_jst,time_basis,known_from_utc,url,time_end_local,datetime_end_utc".split(",")
HEAD = "# 実験。観測専用 / READY通知不可 / 売買未使用。手順BG。出どころは url の列(mof.go.jp / boj.or.jp / federalreserve.gov を加工)。\n"


def row(org, speaker, kind, title, date, time, tz, url):
    r = dict(org=org, speaker=speaker, kind=kind, title=title, date_local=date, time_local=time, tz=tz, datetime_utc="", datetime_jst="",
             time_basis="不明", known_from_utc="", url=url, time_end_local="", datetime_end_utc="")
    if time:
        t = dt.datetime.fromisoformat(f"{date}T{time}").replace(tzinfo=ZoneInfo(tz))
        r.update(datetime_utc=t.astimezone(UTC).strftime("%Y-%m-%d %H:%M"), datetime_jst=t.astimezone(JST).strftime("%Y-%m-%d %H:%M"), time_basis="ページに書いてある")
        r["known_from_utc"] = r["datetime_utc"]
    return r


def fed_rows():
    tmp = Path(tempfile.mkdtemp(prefix="bgfed_"))
    for y, m in C.FED_MONTHS:
        shutil.copy(F.get(f"{C.FED}{y}-{C.MONTHS[m - 1]}.htm")[1], tmp / f"fed_{y}-{C.MONTHS[m - 1]}.html")
    fed.C, fed.MONTHS = str(tmp), C.FED_MONTHS
    for p in fed.rows():
        text = p.get("text") or []
        sec = p.get("sec")
        presser = sec == "FOMC Meetings" and "Press Conference" in " ".join(text)
        if not (sec in ("Speeches", "Testimony") or presser) or not p.get("days"):
            continue
        date = "%04d-%02d-%02d" % (p["y"], p["m"], int(p["days"].split()[0]))
        if not new_period(date):
            continue
        url = f"{C.FED}{p['y']}-{C.MONTHS[p['m'] - 1]}.htm"
        if presser:                                            # 予定表の時刻は会合の欄(会見の開始ではない)= 時刻不明(元の作りと同じ)
            yield row("FED", "Chair Jerome H. Powell", "press_conference", "FOMC press conference; page shows only the meeting entry time", date, "", "America/New_York", url)
            continue
        m = re.match(r"(\d+):(\d+) ([ap])\.m\.", p["time"])
        time = "%02d:%s" % (int(m[1]) % 12 + (12 if m[3] == "p" else 0), m[2]) if m else ""
        speaker = text[0].split("--", 1)[1].strip() if "--" in text[0] else text[0]
        title = " / ".join(text[1:2]) if len(text) > 2 else " / ".join(text[1:])
        yield row("FED", speaker, "testimony" if sec == "Testimony" else "speech", title, date, time, "America/New_York", url)


def fed_list_rows(have):
    """年ごとの講演・証言の一覧(公式)。予定表に無い物だけを時刻不明で足す(元の作りの old-only と同じ扱い)。"""
    base = "https://www.federalreserve.gov"
    last = lambda n: re.sub(r",? (Jr|III)\.?$", "", n.strip()).split()[-1]
    seen = {(r["date_local"], last(r["speaker"])) for r in have}
    for d, kind in (("speech", "speech"), ("testimony", "testimony")):
        for y in (2022, 2023, 2024):
            s = C.read(F.get(f"{base}/newsevents/{d}/{y}-{'speeches' if d == 'speech' else d}.htm")[1])
            for part in s.split("<time>")[1:]:
                m = re.match(r"\s*(\d+)/(\d+)/(\d{4})", part)
                a = re.search(r'href="(/newsevents/%s/[^"]+\.htm)"[^>]*>(.*?)</a>' % d, part, re.S)
                who = re.search(r"news__speaker['\"]>(.*?)</p>", part, re.S)
                if not (m and a and who):
                    continue
                date = "%s-%02d-%02d" % (m[3], int(m[1]), int(m[2]))
                speaker = html.unescape(re.sub(r"<[^>]+>|\s+", " ", who[1])).strip()
                if not new_period(date) or (date, last(speaker)) in seen:
                    continue
                title = html.unescape(re.sub(r"<[^>]+>|\s+", " ", a[2])).strip()
                yield row("FED", speaker, kind, title, date, "", "America/New_York", base + a[1])


def boj_time(url):
    f = F.get(url)[1]
    if url.endswith(".pdf"):
        s = subprocess.run(["pdftotext", "-l", "1", f, "-"], capture_output=True, text=True).stdout
    else:
        s = C.read(f); s = html.unescape(re.sub(r"<[^>]+>", "", s[s.find("<h1"):]))
    s = re.sub(r"[ \t　]+", "", s.translate(Z))
    head = s[:700]
    m = re.search(r"(午前|午後)(\d+)時(半|(\d+)分)?(?=から)", head)
    if not m:
        return "", "Asia/Tokyo", "時刻の行が読めない"
    h = int(m[2]) % 12 + (12 if m[1] == "午後" else 0); mi = 30 if m[3] == "半" else int(m[4] or 0)
    tz = next((z for k, z in CITY if k in head), "")
    if not tz:
        if "現地時間" in head:
            return "", "Asia/Tokyo", "現地時間だが開催地が読めない"
        tz = "Asia/Tokyo"
    return "%02d:%02d" % (h, mi), tz, ""


def boj_rows():
    for p in C.boj_list():
        if not new_period(p["date"]) or "理事" in p["speaker"]:
            continue
        if p["kind"] == "kaiken":
            name = re.sub(r"（\d+月\d+日分?）.*", "", p["title"])
            time, tz, note = boj_time(p["url"])
            if note:
                print("BOJ 時刻不明", p["date"], note, p["url"])
            yield row("BOJ", name, "press_conference", p["title"], p["date"], time, tz, p["url"])
        else:
            yield row("BOJ", p["speaker"], "speech", p["title"], p["date"], "", "Asia/Tokyo", p["url"])


def mof_blocks(page):
    s = C.read(page); s = s[s.find("<h1"):]
    s = s[:s.find("<footer")] if "<footer" in s else s
    s = re.sub(r"<!--.*?-->|<script.*?</script>", "", s, flags=re.S)
    i = s.find("【")
    out, sec, who = [], "opening", ""
    for para in re.split(r"<br\s*/?>|</p>|</div>|</dd>|</h\d>", s[i:] if i >= 0 else s):
        t = re.sub(r"\s+", "", html.unescape(re.sub(r"<[^>]+>", "", para)))
        if not t:
            continue
        if t.startswith("【"):
            sec, who = ("qa" if "質疑" in t else "opening"), ""
            continue
        m = re.match(r"[（(]?(大臣|総裁|財務官|問|答)[）)]", t)
        if m:
            who, t = m[1], t[m.end():]
        role = "question" if who == "問" else "other" if who == "総裁" else "opening" if sec == "opening" else "answer" if who in ("大臣", "答", "財務官") else "other"
        out.append((role, who, t))
    return out


def mof_rows():
    for date, title, url in C.mof_list():
        u = url or f"{C.MOF}my{date.replace('-', '')}.html"
        if not new_period(date):
            continue
        _c, page = F.get(u)
        if page is None:
            yield dict(missing=True, date=date, title=title, url=u)
            continue
        r = row("MOF", title.split("大臣")[0] + "大臣", "minister_conference", title, date, "", "Asia/Tokyo", u)
        r["_blocks"] = mof_blocks(page)
        yield r


if __name__ == "__main__":
    mof = list(mof_rows())
    missing = [r for r in mof if r.get("missing")]
    rows = [r for r in mof if not r.get("missing")] + list(fed_rows()) + list(boj_rows())
    extra = list(fed_list_rows([r for r in rows if r["org"] == "FED"]))
    print("予定表に無く一覧にある FED", len(extra), [(r["date_local"], r["speaker"][-12:]) for r in extra])
    rows += extra
    rows.sort(key=lambda r: (r["date_local"], r["datetime_utc"] or r["date_local"], r["org"], r["speaker"]))
    for n, r in enumerate(rows, 1):
        r["event_id"] = f"N{n:04d}"
    assert all(new_period(r["date_local"]) for r in rows)
    with open(TAB / "step_bg_remarks.csv", "w", newline="", encoding="utf-8") as f:
        f.write(HEAD); w = csv.DictWriter(f, F_REM, extrasaction="ignore", lineterminator="\n"); w.writeheader(); w.writerows(rows)
    lost = []
    with open(TAB / "step_bg_fx_words.csv", "w", newline="", encoding="utf-8") as f:
        f.write(HEAD); w = csv.writer(f, lineterminator="\n")
        w.writerow("event_id,datetime_jst,speaker,quote_ja,topic,url,answer_or_opening,cut,question_without_answer".split(","))
        for r in rows:
            if "_blocks" not in r:
                continue
            q, asked = fsa.quotes(dict(blocks=r["_blocks"]))
            said = "".join(t for role, _w, t in r["_blocks"] if role in ("opening", "answer"))
            for word in ("断固", "スタンバイ", "最後の警告", "退避勧告", "憂慮"):       # 抜いた文に入らなかった強い言葉が無いか
                if word in said and not any(word in x[1] for x in q):
                    k = said.find(word); lost.append((r["date_local"], word, said[max(0, k - 40):k + 30]))
            for who, s, role, cut in q:
                w.writerow([r["event_id"], "", "神田財務官" if who == "財務官" else "鈴木大臣", s, fsa.topic(s), r["url"], role, cut, ""])
            if not q:
                w.writerow([r["event_id"], "", "鈴木大臣", "", "質問あり・為替の答の文なし" if asked else "為替の話なし", r["url"], "", "", "質問はあったが中身を答えず(問に為替あり、答に為替の語の文なし)" if asked else ""])
    # 集めた範囲と、集めていない日
    import collections
    n = collections.Counter((r["org"], r["kind"], "時刻あり" if r["time_local"] else "時刻不明") for r in rows)
    with open(TAB / "step_bg_coverage.csv", "w", newline="", encoding="utf-8") as f:
        f.write(HEAD); w = csv.writer(f, lineterminator="\n"); w.writerow(["org", "from", "to", "state", "note"])
        w.writerow(["MOF", C.A, "2022-08-31", "集めていない", "財務省の本体に無い(過去分は国会図書館の保存版への案内=取らない所)。元の記録の出どころの金融庁は今回の指定外(2027-01-01 確認)"])
        for r in missing:
            w.writerow(["MOF", r["date"], r["date"], "集めていない", f"目次にあるがリンクが無く 404(2027-01-01): {r['title']}"])
        w.writerow(["MOF", "2023-03-01", C.B, "集めた(下の日を除く)", "会見の開始時刻はページに無い=全部 時刻不明"])
        for o, a in (("FED", "予定表の講演・議会証言・FOMC会見(会見は時刻不明)と、年ごとの一覧にだけある講演・証言(時刻不明)。地区連銀・議事要旨は集めていない"), ("BOJ", "総裁ほかの会見と講演の一覧(講演は時刻不明)。理事の講演・国会答弁は集めていない")):
            for a0, b0 in ((C.A, "2022-08-31"), ("2023-03-01", C.B)):
                w.writerow([o, a0, b0, "集めた", a])
        for k, v in sorted(n.items()):
            w.writerow([k[0], C.A, C.B, f"件数 {v}", f"{k[1]} {k[2]}(2022-09〜2023-02 を除く)"])
    print("rows", len(rows), dict(n), "\nmissing", len(missing), "\n抜いた文に無い強い言葉", lost)
