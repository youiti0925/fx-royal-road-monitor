"""危険な指標・会合の予定表(2022-01-01 から 2025-06-30)を、公開ページから作る。CORE K02。
日付は1件ずつ開いたページに書いてある物だけ。型(毎月第1金曜など)や記憶では埋めない。確かめられない物は入れない。
使い方: python event_calendar_build.py <ページを置く一時フォルダ>   → ../data/calendar.csv、calendar_coverage.csv"""
import csv
import html
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

OUT = Path(__file__).resolve().parents[1] / "data"
FIRST, LAST = date(2022, 1, 1), date(2025, 6, 30)
NY, LDN, FFM, TYO = (ZoneInfo(z) for z in ("America/New_York", "Europe/London", "Europe/Berlin", "Asia/Tokyo"))
MONTHS = "january february march april may june july august september october november december".split()
CACHE = Path(sys.argv[1])
CACHE.mkdir(parents=True, exist_ok=True)
ROWS, NOTES = [], []


def get(url, name):
    """ページを取る(取れた物は一時フォルダに残す)。200 以外は None。"""
    path = CACHE / name
    if not path.exists():
        r = subprocess.run(["curl", "-sS", "-L", "-m", "40", "-o", str(path) + ".part", "-w", "%{http_code}", url],
                           capture_output=True, text=True)
        if r.stdout.strip() != "200":
            Path(str(path) + ".part").unlink(missing_ok=True)
            return None
        Path(str(path) + ".part").rename(path)
    return path


def page(url, name):
    p = get(url, name)
    return None if p is None else p.read_text(encoding="utf-8", errors="replace")


def plain(t):
    t = re.sub(r"<(script|style).*?</\1>", " ", t, flags=re.S)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", t)))


def add(event, local, url, basis, note=""):
    if not FIRST <= local.date() <= LAST:
        return
    u = local.astimezone(timezone.utc)
    ROWS.append(dict(date_utc=u.strftime("%Y-%m-%d"), time_utc=u.strftime("%H:%M"), event=event,
                     local_time=local.strftime("%Y-%m-%d %H:%M"), time_zone=str(local.tzinfo), time_basis=basis,
                     source_url=url, note=note))
    if note == "時刻未確認":
        ROWS[-1].update(date_utc=local.strftime("%Y-%m-%d"), time_utc="", local_time=local.strftime("%Y-%m-%d"))


def parallel(fn, items):
    with ThreadPoolExecutor(8) as ex:
        return list(ex.map(fn, items))


def clock(h, m, ap):
    return int(h) % 12 + (12 if ap.lower().startswith("p") else 0), int(m or 0)


def fomc():
    base = "https://www.federalreserve.gov"
    cal = page(base + "/monetarypolicy/fomccalendars.htm", "fomc.html")
    ids = sorted(set(re.findall(r"/newsevents/pressreleases/monetary(202[2-5]\d{4})a\.htm", cal)))

    def one(d):
        url = f"{base}/newsevents/pressreleases/monetary{d}a.htm"
        t = page(url, f"fomc{d}.html")
        m = t and re.search(r"For release at (\d+)(?::(\d\d))? ([ap])\.m\. E[SD]T", plain(t))
        if not m or "FOMC" not in plain(t) and "Federal Open Market Committee" not in plain(t):
            NOTES.append(f"FOMC {d}: 時刻が読めない {url}")
            return
        h, mi = clock(*m.groups())
        add("FOMC", datetime(int(d[:4]), int(d[4:6]), int(d[6:]), h, mi, tzinfo=NY), url, "声明のページの公表時刻")

    parallel(one, ids)


def boe():
    def one(ym):
        y, m = ym
        url = f"https://www.bankofengland.co.uk/monetary-policy-summary-and-minutes/{y}/{MONTHS[m - 1]}-{y}"
        t = page(url, f"boe{y}{m:02d}.html")
        if t is None:
            return
        d = re.search(r"Published on (\d\d? \w+ \d{4})", plain(t))
        if not d or "Monetary Policy Summary" not in plain(t):
            NOTES.append(f"BOE {y}-{m}: 日付が読めない {url}")
            return
        day = datetime.strptime(d[1], "%d %B %Y")
        add("BOE", day.replace(hour=12, tzinfo=LDN), url, "日付は各回のページ、12時は https://www.bankofengland.co.uk/monetary-policy")

    top = page("https://www.bankofengland.co.uk/monetary-policy", "boetop.html")
    assert "at 12 noon on the day of the announcement" in plain(top)
    parallel(one, [(y, m) for y in range(2022, 2026) for m in range(1, 13) if date(y, m, 1) <= LAST])


def ecb():
    notice = "https://www.ecb.europa.eu/press/pr/date/2022/html/ecb.pr220627~73acedf868.en.html"
    assert "published at 14:15 CET (instead of 13:45)" in plain(page(notice, "ecbtime.html"))
    for y in range(2022, 2026):
        src = f"https://www.ecb.europa.eu/press/govcdec/mopo/{y}/html/index_include.en.html"
        t = page(src, f"ecb{y}.html")
        for iso, block in re.findall(r'<dt isoDate="(\d{4}-\d\d-\d\d)">.*?</dt>\s*<dd>(.*?)</dd>', t, re.S):
            m = re.search(r'<div class="title"><a href="([^"]+)"[^>]*>\s*Monetary policy decisions\s*</a>', block)
            if not m:
                continue
            day = datetime.fromisoformat(iso)
            new = day.date() >= date(2022, 7, 21)
            add("ECB", day.replace(hour=14 if new else 13, minute=15 if new else 45, tzinfo=FFM),
                "https://www.ecb.europa.eu" + m[1], f"日付は一覧 {src}、時刻は {notice}")


def boj():
    src = "https://www.boj.or.jp/en/mopo/mpmsche_minu/past.htm"
    t = page(src, "bojpast.html")
    days = sorted(set(re.findall(r'href="/en/mopo/mpmdeci/mpr_(202[2-5])/k(\d{6})a\.pdf">', t)))

    def one(item):
        y, d = item
        day = date(2000 + int(d[:2]), int(d[2:4]), int(d[4:]))
        if not FIRST <= day <= LAST:
            return
        url = f"https://www.boj.or.jp/en/mopo/mpmsche_minu/minu_{y}/g{d}.pdf"
        p = get(url, f"boj{d}.pdf")
        text = "" if p is None else subprocess.run(["pdftotext", "-layout", str(p), "-"], capture_output=True, text=True).stdout
        # 本文の最初の段落「... from 2:00 p.m. to 3:55 p.m., and on <2日目>, from 9:00 a.m. to 11:39 a.m.」の最後の終了時刻
        first = re.search(r"A (?:Unscheduled )?Monetary Policy Meeting of the Bank of Japan Policy Board.{0,400}", re.sub(r"\s+", " ", text))
        m = re.findall(r"to (\d\d?):(\d\d) ([ap])\.m\.", first[0]) if first else []
        if not m:
            NOTES.append(f"BOJ {day}: 議事要旨から終了時刻が読めないので入れていない {url}")
            return
        h, mi = clock(*m[-1])
        add("BOJ", datetime(day.year, day.month, day.day, h, mi, tzinfo=TYO), url, "議事要旨の会合終了時刻(発表はこの前後)")

    parallel(one, days)


# 公表文を開けなかった回のうち、OMB の 2022 年の予定表(PDF)の CPI の行「12 10 10 12 …」で日付を読んだ物
OMB = "https://bidenwhitehouse.archives.gov/wp-content/uploads/2021/09/pfei_schedule_release_dates_2022.pdf"
SCHEDULE_ONLY = {}


def omb_cpi_2022():
    p = get(OMB, "omb2022.pdf")
    text = subprocess.run(["pdftotext", "-layout", str(p), "-"], capture_output=True, text=True).stdout
    row = re.search(r"Consumer Price Index +((?:\d\d? +){11}\d\d?)", text)
    SCHEDULE_ONLY["CPI"] = {date(2022, i + 1, int(x)) for i, x in enumerate(row[1].split())}


def bls():
    """日付の候補は ALFRED(セントルイス連銀)の公表日。米労働省に置かれた公表文そのものを開き、日付と時刻を読めた物だけ入れる。
    www.bls.gov は自動の取得を断る(403)ので開かない。"""
    for event, rid, stem, title in (("NFP", 50, "empsit", "THE EMPLOYMENT SITUATION"), ("CPI", 10, "cpi", "CONSUMER PRICE INDEX")):
        lst = page(f"https://alfred.stlouisfed.org/release/downloaddates?rid={rid}&ff=txt", f"alfred{rid}.txt")
        days = sorted({date.fromisoformat(x) for x in re.findall(r"\b20\d\d-\d\d-\d\d\b", lst)})

        def one(d, event=event, stem=stem, title=title):
            url = f"https://www.dol.gov/newsroom/economicdata/{stem}_{d:%m%d%Y}.pdf"
            p = get(url, f"{stem}_{d:%m%d%Y}.pdf")
            if p is None:
                return d
            head = subprocess.run(["pdftotext", "-l", "2", "-layout", str(p), "-"], capture_output=True, text=True).stdout
            head = re.sub(r"\s+", " ", head)
            when = re.search(r"(\d\d?):(\d\d) ([ap])\.m\. \(E[SDT]+\),? (?:\w+day, )?(\w+) (\d\d?), (\d{4})", head)
            ref = re.search(title + r" ?[—–-]+ ?([A-Z]+) (\d{4})", head)
            if not when or not ref:
                NOTES.append(f"{event} {d}: 公表文の日付か対象の月が読めない {url}")
                return
            day = datetime.strptime(f"{when[4]} {when[5]} {when[6]}", "%B %d %Y")
            if day.date() != d:
                NOTES.append(f"{event} {d}: 公表文の日付 {day.date()} と合わない {url}")
                return
            h, mi = clock(when[1], when[2], when[3])
            add(event, day.replace(hour=h, minute=mi, tzinfo=NY), url, "公表文の冒頭の日付と時刻", f"対象 {ref[1].title()} {ref[2]}")

        none = [d for d in parallel(one, [d for d in days if FIRST <= d <= LAST]) if d]
        # 公表文が無い日: 別の回の公表文にある次回の予告(日付と時刻)で確かめる
        notice = {}
        for p in sorted(CACHE.glob(f"{stem}_*.pdf")):
            text = re.sub(r"\s+", " ", subprocess.run(["pdftotext", "-layout", str(p), "-"], capture_output=True, text=True).stdout)
            for m in re.finditer(r"scheduled (?:to be released|for release) on (?:\w+day), (\w+ \d\d?(?:, \d{4})?), at (\d\d?):(\d\d) ([ap])\.m\.", text):
                if re.search(r", \d{4}$", m[1]):
                    notice[datetime.strptime(m[1], "%B %d, %Y").date()] = (clock(m[2], m[3], m[4]), p.stem)
        left = []
        for d in none:
            if d in notice:
                (h, mi), src = notice[d]
                add(event, datetime(d.year, d.month, d.day, h, mi, tzinfo=NY), f"https://www.dol.gov/newsroom/economicdata/{src}.pdf",
                    "別の回の公表文にある予告(ALFRED の公表日とも一致)")
            elif d in SCHEDULE_ONLY.get(event, ()):
                add(event, datetime(d.year, d.month, d.day, tzinfo=NY), OMB, "日付だけ(OMB の年間予定表と ALFRED が一致)。時刻は未確認",
                    "時刻未確認")
            else:
                left.append(d)
        if left:
            NOTES.append(f"{event}: ALFRED の日付のうち公表文も予告も無い物(改定の日などの可能性。入れていない): " + " ".join(map(str, left)))


def bea():
    """BEA の公表の一覧(1件ごとに日時と時差つき)。"""
    for event, query, keep in (
            ("GDP", "gross+domestic", r"^(Gross Domestic Product(?! by| for)|GDP).*(Estimate)"),
            ("PCE", "personal+income+and+outlays", r"^Personal Income and Outlays")):
        for n in range(40):
            url = f"https://www.bea.gov/news/archive?field_related_product_target_id=All&created_1=All&title={query}&page={n}"
            t = page(url, f"bea_{event}{n}.html")
            rows = re.findall(r'<tr class="release-row">(.*?)</tr>', t, re.S)
            days = []
            for r in rows:
                when = datetime.fromisoformat(re.search(r'datetime="([^"]+)"', r)[1])
                a = re.search(r'<a href="([^"]+)"[^>]*>(.*?)</a>', r, re.S)
                name = re.sub(r"\s+", " ", html.unescape(re.sub("<[^>]+>", "", a[2]))).strip()
                days.append(when.date())
                if re.search(keep, name, re.I):
                    add(event, when.astimezone(NY), "https://www.bea.gov" + a[1], f"BEA の一覧の日時 {url}", name)
            if not rows or max(days) < FIRST:
                break


for f in (fomc, boe, ecb, boj, omb_cpi_2022, bls, bea):
    f()
ROWS.sort(key=lambda r: (r["date_utc"], r["time_utc"], r["event"]))
OUT.mkdir(exist_ok=True)
with open(OUT / "calendar.csv", "w", encoding="utf-8-sig", newline="") as fh:
    w = csv.DictWriter(fh, list(ROWS[0]))
    w.writeheader()
    w.writerows(ROWS)
for r in ROWS:
    r["year"] = r["date_utc"][:4]
with open(OUT / "calendar_notes.txt", "w", encoding="utf-8") as fh:
    fh.write("\n".join(sorted(NOTES)) + "\n")
for e in ("FOMC", "BOJ", "ECB", "BOE", "CPI", "PCE", "NFP", "GDP"):
    g = [r for r in ROWS if r["event"] == e]
    print(e, len(g), g[0]["date_utc"] if g else "", g[-1]["date_utc"] if g else "",
          " ".join(f"{y}:{sum(r['year'] == y for r in g)}" for y in ("2022", "2023", "2024", "2025")))
print("\n".join(sorted(NOTES)))
