"""実験。観測専用 / READY通知不可 / 売買未使用。手順BG: 2022-02-11〜2024-01-31 の発言の一覧を公式ページから取る。
取り方は step_bg_fetch.py。読み取りは official_remarks/code の読み方に合わせる。期間の外の行は捨てる。
python3 -B step_bg_collect.py fetch   (通信あり)"""
import re
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "code"))
import step_bg_fetch as F
A, B = "2022-02-11", "2024-01-31"
MOF = "https://www.mof.go.jp/public_relations/conference/"
BOJ = "https://www.boj.or.jp"
FED = "https://www.federalreserve.gov/newsevents/"
MONTHS = ["january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december"]
# 月の目次(令和5年10〜12月は、公式の目次のリンク先の名前が 201010〜201012)
MOF_INDEX = [f"2023{m:02d}" for m in range(3, 10)] + ["201010", "201011", "201012", "202401"]
FED_MONTHS = [(2022, m) for m in range(2, 13)] + [(2023, m) for m in range(1, 13)] + [(2024, 1)]


def read(p):
    return open(p, encoding="utf-8", errors="replace").read()


def clean(x):
    import html
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", x))).strip()


def mof_list():
    """-> [(日付, 題, URL か '')] 目次にある大臣(財務大臣)の会見だけ。"""
    out = []
    for ym in MOF_INDEX:
        _c, p = F.get(f"{MOF}{ym}.html")
        s = read(p); s = s[s.find("<h1"):]
        h1 = clean(re.search(r"<h1[^>]*>(.*?)</h1>", s, re.S)[1])
        z = str.maketrans("０１２３４５６７８９", "0123456789")
        y, m = re.search(r"令和\s*(\d+)年\s*(\d+)月", h1.translate(z)).groups()
        y, m = 2018 + int(y), int(m)
        for u, t in re.findall(r'<li[^>]*>\s*<a href="([^"]*)"[^>]*>(.*?)</li>', s, re.S):
            t = clean(t).translate(z)
            d = re.match(r"(\d+)月\s*(\d+)日\s*(.*)", t)
            if not d or "財務大臣" not in d[3] or "副大臣" in d[3] or "政務官" in d[3]:
                continue
            date = f"{y}-{int(d[1]):02d}-{int(d[2]):02d}"
            if A <= date <= B:
                out.append((date, d[3], MOF + u[2:] if u.startswith("./") else u))
    return out


def boj_list():
    out = []
    for kind in ("kaiken", "koen"):
        for y in (2022, 2023, 2024):
            _c, p = F.get(f"{BOJ}/about/press/{kind}_{y}/index.htm")
            for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", read(p), re.S):
                td = re.findall(r"<td[^>]*>(.*?)</td>", tr, re.S); u = re.findall(r'href="([^"]+)"', tr)
                if not td or not u:
                    continue
                c = [clean(x) for x in td]
                d = re.match(r"(\d{4})年\s*(\d+)月\s*(\d+)日", c[0])
                if not d:
                    continue
                date = "%04d-%02d-%02d" % tuple(map(int, d.groups()))
                title = re.sub(r"\s*\[PDF.*?\]", "", c[-1])
                if kind == "kaiken":                       # 一覧の日付は公表の日。会見の日は題にある
                    m = re.search(r"（(\d+)月(\d+)日分?）", title)
                    if not m:
                        print("題に日付が無い", date, title)
                        continue
                    yy = int(date[:4]) - (1 if int(m[1]) == 12 and date[5:7] == "01" else 0)
                    date = "%04d-%02d-%02d" % (yy, int(m[1]), int(m[2]))
                if A <= date <= B:
                    out.append(dict(kind=kind, date=date, speaker=c[1] if kind == "koen" else "", title=title, url=BOJ + u[0]))
    return out


if __name__ == "__main__" and sys.argv[1:] == ["fetch"]:
    mof = mof_list()
    bad = []
    for date, title, url in mof:
        u = url or f"{MOF}my{date.replace('-', '')}.html"
        code, p = F.get(u)
        if p is None:
            bad.append((date, code, u, "目次にリンク無し" if not url else ""))
    print("MOF 目次", len(mof), "取れない", len(bad), bad)
    boj = boj_list()
    bad = [(r["date"], c, r["url"]) for r in boj if r["kind"] == "kaiken" for c, p in [F.get(r["url"])] if p is None]
    print("BOJ", {k: sum(r["kind"] == k for r in boj) for k in ("kaiken", "koen")}, "取れない", bad)
    bad = [(y, m, c) for y, m in FED_MONTHS for c, p in [F.get(f"{FED}{y}-{MONTHS[m - 1]}.htm")] if p is None]
    print("FED 月", len(FED_MONTHS), "取れない", bad)
