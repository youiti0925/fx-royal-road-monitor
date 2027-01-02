"""実験。観測専用。言葉の表の時刻(日本時間)を、元の表の世界時と別の書き方(zoneinfo)で照らす。勝ち負けは読まない。
照らすこと: 文の時刻が同じ行の元の時刻のどれかと一致するか・入る時刻より後が無いか(K03 の予定の発表は別に数える)・「日本時間」が 1 回か。"""
import re, sys, collections
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]; TAB = ROOT / "tables"; JST = ZoneInfo("Asia/Tokyo")
rd = lambda n: pd.read_csv(TAB / f"{n}.csv.gz", comment="#", dtype=str, keep_default_na=False)
by = lambda n: rd(n).set_index("id").to_dict("index")
utc = lambda s: datetime.strptime(s.replace("T", " ")[:16], "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc)


def main(broken=False):
    sys.path.insert(0, str(ROOT / "code")); import step_ck_swap as SW
    w = rd(SW.WORDS); v43 = by("step_wd17_k43"); M = by("step_dw7_main"); sys.path.insert(0, str(ROOT / "code")); import step_ck_swap as SW
    wk = by(SW.WK); fr, fr5, fs, gb = by(SW.FR), by("step_fr5_brk"), by(SW.FS), by(SW.GB)
    V = rd("step_wd2_values"); hill = {r.id: r.値 for r in V.itertuples() if r.項目 == "K54" and r.値の名前 == "山谷の時刻"}
    ev = pd.read_csv(ROOT.parent / "funda_data/data/k02_k03_events.csv", dtype=str)
    evs = {utc(u) for u in ev.event_utc}; evbad = sum(utc(u).astimezone(JST).strftime("%Y-%m-%d %H:%M") != j for u, j in zip(ev.event_utc, ev.event_jst))
    for r in pd.read_csv(TAB / "step_cx2a_fomc_times.csv", comment="#", dtype=str).itertuples():
        evs.add(datetime.strptime(f"{r.date_local} {r.time_local}", "%Y-%m-%d %H:%M").replace(tzinfo=ZoneInfo(r.tz)).astimezone(timezone.utc))
    for r in pd.read_csv(ROOT.parent / "news_surprise/data/events.csv", dtype=str).itertuples():
        if isinstance(r.ny_time, str) and re.fullmatch(r"\d\d?:\d\d", r.ny_time):
            evs.add(datetime.strptime(f"{r.date} {r.ny_time}", "%Y-%m-%d %H:%M").replace(tzinfo=ZoneInfo("America/New_York")).astimezone(timezone.utc))
    for r in ev.itertuples():                  # 日銀の会見は会合の日の 15:30 日本時間(step_dw6 の決まり)。時刻の列ではなく日付から
        if r.type == "BOJ": evs.add(datetime.strptime(r.date_local + " 15:30", "%Y-%m-%d %H:%M").replace(tzinfo=JST).astimezone(timezone.utc))
        if r.type == "ECB": evs.add(datetime.strptime(r.date_local + (" 14:30" if r.date_local < "2022-07" else " 14:45"), "%Y-%m-%d %H:%M").replace(tzinfo=ZoneInfo("Europe/Berlin")).astimezone(timezone.utc))
    sys.path.insert(0, str(ROOT / "code"))
    import step_ck_join3 as J, types
    orig = J.module; J.module = lambda tab, name: types.SimpleNamespace(plain=lambda g, t: ({}, [])) if name == "step_ck_plainwhy" else orig(tab, name)
    got = J.build(TAB)[2]

    once = {}
    for r in pd.read_csv(TAB / "step_wd15_once.csv", dtype=str, keep_default_na=False).itertuples():
        once[r.id, r.項目] = once.get((r.id, r.項目), "") + f" {r.越えた_utc} {r.初めて戻った_utc}"

    def full(s, entry):                       # 月日だけの時刻: 入る時刻より後にならない年
        t = utc(f"{entry.year}-{s}")
        return t if t <= entry + timedelta(days=1) else utc(f"{entry.year - 1}-{s}")

    def sources(i, k, entry):
        out = []
        take = lambda s: out.extend([utc(x) for x in re.findall(r"\d{4}-\d\d-\d\d[T ]\d\d:\d\d", s)] + [full(x, entry) for x in re.findall(r"(?<![\d-])\d\d-\d\d \d\d:\d\d", s)])
        if k in ("K02", "K03"): out.append(entry)
        if k == "K14":
            s = got["K14_理由"].get(i, ""); take(s)
            for mo, d, h, mi in re.findall(r"(\d+)月(\d+)日(\d+)時(\d+)分\(UTC\)", s): out.append(datetime(entry.year, int(mo), int(d), int(h), int(mi), tzinfo=timezone.utc))
        if k == "K24": take(" ".join(fr[i][c] for c in ("抜けの始まり", "確かめた足", "戻りの始まり")) + " " + wk[i]["K24_時刻"])
        if k == "K28": take(" ".join((fr[i]["K28_足の時刻"], fr5.get(i, {}).get("抜けの始まり", ""), fr[i]["K28_理由"])))
        if k == "K41": take(wk[i]["K41_足の時刻"] + " " + wk[i]["K41_理由"])
        if k == "K42": take(fr5[i]["K42_確認の足の時刻"] + " " + fr5[i]["抜けの始まり"])
        if k in ("K25", "K33"): take(fs[i][f"{k}_理由"])
        if k == "K36": take(gb[i]["K36_理由"])
        if k == "K40": take(gb[i]["K40_足の時刻"] + " " + gb[i]["K40_理由"] + " " + wk[i]["K24_時刻"])
        if k in ("K09", "K40") and (i, k) in once: take(once[i, k] + " " + gb[i]["K09_届いた物_時刻"])
        if k == "K54" and i in hill: take(hill[i])
        if k == "K43" and i in v43: take(v43[i]["一番先の時刻_utc"] + " " + v43[i]["戻りの時刻_utc"])
        return out

    n = collections.Counter(); bad = collections.defaultdict(list); later = collections.Counter()
    rows = list(zip(w["id"], w["項目"], w["理由_言葉"]))
    if broken:                                # わざと 3 行を壊す(9 時間ずれ・入る時刻より後・印の抜け)
        hit = [j for j, r in enumerate(rows) if r[1] == "K14"][:3]
        shift = lambda s, h: re.sub(r"(\d+/\d+ )(\d\d?)(:\d\d)", lambda m: f"{m[1]}{(int(m[2]) + h) % 24}{m[3]}", s, count=1)
        rows[hit[0]] = (*rows[hit[0]][:2], shift(rows[hit[0]][2], -9)); rows[hit[1]] = (*rows[hit[1]][:2], re.sub(r"\d+/\d+ ", "12/31 ", rows[hit[1]][2], count=1))
        rows[hit[2]] = (*rows[hit[2]][:2], rows[hit[2]][2].replace("(日本時間)", ""))
    for i, k, s in rows:
        entry = utc(M[i]["入る時刻_utc"]); ej = entry.astimezone(JST)
        full_s = re.sub(r"(先 ?(\d+/\d+) \d\d:\d\d ?から戻り ?)(\d\d:\d\d)", r"\1\2 \3", s) if k == "K43" else s          # 同じ日は日付を 1 回だけ書く
        times = re.findall(r"(\d+)/(\d+) (\d\d?):(\d\d)", full_s)
        if s.count("日本時間") != (1 if times else 0): bad["印"].append((i, k, s))
        for mo, d in re.findall(r"(?<![\d/.])(\d{1,2})/(\d{1,2})(?![\d/ ]| \d\d:)", s) if k in ("K02", "K05") else []:
            n["日付だけ"] += 1
            if (int(mo), int(d)) > (ej.month, ej.day) and entry.year == 2022 and ej.month >= 3:
                n["日付が後(言い添えあり)"] += 1
                if "入る前か後か言えない" not in s: bad["日付が後"].append((i, k, s))
        if not times: continue
        src = sources(i, k, entry)
        for mo, d, h, mi in times:
            n[k] += 1
            hits = [y for y in (entry.year - 1, entry.year, entry.year + 1) if (int(mo), int(d)) != (2, 29) or y % 4 == 0]
            cand = [datetime(y, int(mo), int(d), int(h), int(mi), tzinfo=JST) for y in hits]
            t = min(cand, key=lambda c: abs(c - entry))
            if k == "K03" and t != entry:
                if t not in evs: bad["元に無い"].append((i, k, s))
                if t > entry: later["K03 予定の発表"] += 1
                continue
            if t not in src: bad["元に無い"].append((i, k, s))
            if t > entry: bad["入る時刻より後"].append((i, k, s))
    print("照らした時刻", sum(v for x, v in n.items() if not x.startswith("日付")), "日付だけ", n["日付だけ"], "入る日より後の日付(言い添えあり)", n["日付が後(言い添えあり)"], "発表の表の UTC+9 違い", evbad)
    print("K03 の入る時刻より後の予定", later["K03 予定の発表"])
    print("違い", {x: len(v) for x, v in bad.items()})
    for x, v in bad.items(): print(x, v[:3])


if __name__ == "__main__": main("--break" in sys.argv)
