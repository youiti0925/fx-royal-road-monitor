"""実験。観測専用 / READY通知不可 / 売買未使用。手順BG 2回目: 金融庁の大臣会見を足し、「介入を実施した」と言った文を全期間から抜く(通信なし)。
出典: 金融庁ウェブサイト(https://www.fsa.go.jp/common/conference/minister/、各 URL は表の url)を加工して作成。
時刻の読み方は元の official_remarks/code/build.py と同じ(ページの時刻=日本時間。共同会見は日銀ページの地名+現地時間。場所が分からない海外の分は時刻不明)。
python3 -B step_bg2_build.py -> tables/step_bg2_{remarks,fx_words,coverage,announced,strong,kainyu_all}.csv"""
import csv
import datetime as dt
import difflib
import re
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
RP = HERE.parent
sys.path.insert(0, str(HERE / "code"))
import step_bg_build as B
import step_bg_fetch as F
import step_bg_collect as C
import step_bg_fsa_fetch as FF
fsa, TAB, A, Z9 = B.fsa, B.TAB, C.A, C.B
rd = lambda p: list(csv.DictReader(l for l in open(p, encoding="utf-8") if not l.startswith("#")))
# 海外に出ていた日(AI の仮。G7/G20/IMF の会合の日)。この間の共同でない非閣議の会見は、どの時計か分からないので時刻不明
TRIPS = (("2022-04-19", "2022-04-22"), ("2022-05-18", "2022-05-20"), ("2022-07-14", "2022-07-16"), ("2023-02-23", "2023-02-25"),
         ("2023-04-11", "2023-04-14"), ("2023-07-16", "2023-07-18"), ("2023-10-11", "2023-10-14"))
HEAD = "# 実験。観測専用 / READY通知不可 / 売買未使用。手順BG 2回目。出典: 金融庁ウェブサイト(url の列)を加工して作成。ほかは mof.go.jp / boj.or.jp / federalreserve.gov を加工。\n"
STRONG = ("断固", "スタンバイ", "最後の警告", "退避勧告", "憂慮")
WHEN = r"本日|今日(?!まで|の|も)|先ほど|先程|さきほど|先刻|昨日|昨夜|今朝"
DID = r"介入(?:を|に)?[^。]{0,14}?(?:実施(?:をいた|いた)?し(?:まし)?た|(?:行|おこな)(?:い(?:まし)?|っ)た|踏み切(?:り(?:まし)?|っ)た)"
NOT = r"昨年|去年|一昨年|先月|先週|先般|過去|これまで|かつて|当時|コメント|かどうか|か否か"


def text_of(blocks):
    return "".join(t for role, who, t in blocks if role in ("opening", "answer") and who != "財務官")


def announced(blocks):
    return [s for s in re.findall(r"[^。]+。?", text_of(blocks)) if re.search(DID, s) and re.search(WHEN, s) and not re.search(NOT, s)]


def fsa_page(url):
    code, p = F.get(url)
    if p is None:
        return None
    b = fsa.body(C.read(p))
    title = fsa.strip(re.search(r"<h1[^>]*>(.*?)</h1>", b, re.S)[1])
    line = fsa.strip(re.search(r"<p[^>]*a-center[^>]*>(.*?)</p>", b, re.S)[1]).translate(fsa.Z)
    m = re.search(r"(\d+)時(\d+)分～(\d+)時(\d+)分", line)
    return dict(title=title, url=url, blocks=fsa.blocks(b), start="%02d:%s" % (int(m[1]), m[2].zfill(2)) if m else "", end="%02d:%s" % (int(m[3]), m[4].zfill(2)) if m else "")


def new_fsa():
    for d in FF.days():
        for n in (1, 2, 3, 4):
            u = FF.url(d, n)
            p = fsa_page(u) if (Path(F.CACHE) / F.name_of(u)).exists() else None
            if p:
                p["date"] = str(d); yield p


def main():
    first = [r for r in rd(TAB / "step_bg_remarks.csv")]
    first_w = rd(TAB / "step_bg_fx_words.csv")
    joint_tz = {r["date_local"]: (r["tz"] if r["time_local"] else "") for r in first if r["org"] == "BOJ" and r["kind"] == "press_conference" and "総裁" in r["title"]}
    pages = list(new_fsa())
    rows, notz = [], []
    for p in pages:
        joint = "共同記者会見" in p["title"] or "Ｇ７" in p["title"]
        trip = any(a <= p["date"] <= b for a, b in TRIPS)
        tz = joint_tz.get(p["date"], "Asia/Tokyo") if joint else "" if trip and "閣議" not in p["title"] else "Asia/Tokyo"
        m = re.match(r"鈴木[^・、]*?大臣(兼内閣府特命担当大臣)?", p["title"])
        r = B.row("MOF", m[0] if m else "鈴木大臣", "minister_conference", p["title"], p["date"], p["start"] if tz else "", tz or "Asia/Tokyo", p["url"])
        if tz and p["start"]:
            r.update(time_end_local=p["end"], datetime_end_utc=B.row("", "", "", "", p["date"], p["end"], tz, "")["datetime_utc"])
        else:
            notz.append((p["date"], p["title"][-20:], p["start"]))
        r["_blocks"] = p["blocks"]; rows.append(r)
    # 財務省のページのうち、金融庁に同じ会見が無い物だけ残す(時刻不明のまま)
    key = lambda bl: re.sub(r"\W", "", text_of(bl))[:600]
    mof_only, paired = [], []
    for r in first:
        if r["org"] != "MOF":
            continue
        bl = B.mof_blocks(F.get(r["url"])[1])
        same = [(difflib.SequenceMatcher(None, key(bl), key(q["_blocks"]), autojunk=False).ratio(), q) for q in rows if q["date_local"] == r["date_local"]]
        best = max(same, key=lambda x: x[0], default=(0, None))
        if best[0] >= 0.5:
            paired.append(best[0])
        else:
            r.update(_blocks=bl); mof_only.append(r)
            print("財務省だけ", r["date_local"], r["title"][-30:], "似方", round(best[0], 2))
    rows += mof_only
    rows += [r for r in first if r["org"] != "MOF"]
    rows.sort(key=lambda r: (r["date_local"], r["datetime_utc"] or r["date_local"], r["org"], r["speaker"]))
    for n, r in enumerate(rows, 1):
        r["event_id"] = f"G{n:04d}"
    assert all(B.new_period(r["date_local"]) for r in rows)
    with open(TAB / "step_bg2_remarks.csv", "w", newline="", encoding="utf-8") as f:
        f.write(HEAD); w = csv.DictWriter(f, B.F_REM, extrasaction="ignore", lineterminator="\n"); w.writeheader(); w.writerows(rows)
    with open(TAB / "step_bg2_fx_words.csv", "w", newline="", encoding="utf-8") as f:
        f.write(HEAD); w = csv.writer(f, lineterminator="\n")
        w.writerow("event_id,datetime_jst,speaker,quote_ja,topic,url,answer_or_opening,cut,question_without_answer".split(","))
        for r in rows:
            if "_blocks" not in r:
                continue
            q, asked = fsa.quotes(dict(blocks=r["_blocks"]))
            for who, s, role, cut in q:
                w.writerow([r["event_id"], "", "神田財務官" if who == "財務官" else "鈴木大臣", s, fsa.topic(s), r["url"], role, cut, ""])
            if not q:
                w.writerow([r["event_id"], "", "鈴木大臣", "", "質問あり・為替の答の文なし" if asked else "為替の話なし", r["url"], "", "", ""])
    # 全期間(元の記録の期間も)の会見の全文に、同じ決まりを当てる
    old = [r for r in rd(RP / "official_remarks/data/remarks.csv") if r["org"] == "MOF"]
    for r in old:
        p = fsa_page(r["url"]); assert p, r["url"]; r["_blocks"] = p["blocks"]
    confs = sorted(old + [r for r in rows if "_blocks" in r], key=lambda r: (r["date_local"], r["datetime_utc"]))
    F2 = "event_id,date_local,time_start,time_end,tz,datetime_end_utc,url,sentence".split(",")
    ann, allk, strong = [], [], []
    for r in confs:
        base = dict(event_id=r["event_id"], date_local=r["date_local"], time_start=r["time_local"], time_end=r["time_end_local"], tz=r["tz"],
                    datetime_end_utc=r["datetime_end_utc"], url=r["url"])
        a = announced(r["_blocks"])
        ann += [dict(base, sentence=s.strip()[:120]) for s in a]
        for s in re.findall(r"[^。]+。?", text_of(r["_blocks"])):
            if re.search(DID, s) or ("介入" in s and re.search(WHEN, s)):
                allk.append(dict(base, picked=int(s in a), sentence=s.strip()[:120]))
        if r["event_id"].startswith("G"):
            said = "".join(t for role, _w, t in r["_blocks"] if role in ("opening", "answer"))
            for word in STRONG:
                for m in re.finditer(word, said):
                    strong.append(dict(base, word=word, around=said[max(0, m.start() - 45):m.end() + 35]))
    for name, cols, data in (("announced", F2, ann), ("kainyu_all", F2 + ["picked"], allk), ("strong", F2[:-1] + ["word", "around"], strong)):
        with open(TAB / f"step_bg2_{name}.csv", "w", newline="", encoding="utf-8") as f:
            f.write(HEAD); w = csv.DictWriter(f, cols, lineterminator="\n"); w.writeheader(); w.writerows(data)
    # 集めた範囲と穴
    have = {r["date_local"] for r in rows if r["org"] == "MOF"}
    mar = [d for d in ("2023-03-03", "2023-03-07", "2023-03-10", "2023-03-14", "2023-03-17", "2023-03-22", "2023-03-24", "2023-03-28")]
    nopage = []
    d = dt.date(2022, 2, 11)
    while d <= dt.date(2022, 8, 31):
        if d.weekday() in (1, 4) and str(d) not in have:
            nopage.append(str(d))
        d += dt.timedelta(1)
    cov = [r for r in rd(TAB / "step_bg_coverage.csv") if r["org"] != "MOF" and not r["state"].startswith("件数")]
    cov.insert(0, dict(org="MOF", **{"from": A, "to": Z9}, state="集めた", note="金融庁の大臣会見の URL にある物と財務省のページ。404 は「この URL に無い」だけ"))
    cov += [dict(org="MOF", **{"from": x, "to": x}, state="集めていない", note="財務省の目次にあるが財務省にも金融庁にもページが無い") for x in mar if x not in have]
    with open(TAB / "step_bg2_coverage.csv", "w", newline="", encoding="utf-8") as f:
        f.write(HEAD); w = csv.DictWriter(f, ["org", "from", "to", "state", "note"], lineterminator="\n"); w.writeheader(); w.writerows(cov)
    mofr = [r for r in rows if r["org"] == "MOF"]
    print("全部", len(rows), "金融庁", len(pages), "大臣会見", len(mofr), "時刻あり", sum(bool(r["time_local"]) for r in mofr), "財務省と対", len(paired), "財務省だけ", len(mof_only))
    print("金融庁で時刻不明", notz)
    print("3月の8日で埋まった", [x for x in mar if x in have])
    print("2022-02〜08 の火金でページなし", nopage)
    print("介入の文(実施した系・今の日を指す系)", len(allk), "K05_announced に使う", len(ann))
    for x in allk:
        print(x["picked"], x["event_id"], x["date_local"], x["sentence"])
    print("強い言葉(足した会見)")
    for x in strong:
        print(x["word"], x["event_id"], x["date_local"], x["around"])


if __name__ == "__main__":
    main()
