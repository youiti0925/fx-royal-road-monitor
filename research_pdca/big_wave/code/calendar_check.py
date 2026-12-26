"""予定表(data/calendar.csv)の抜けの点検。CORE K02。何が何件あるか、何が無いかを出すだけで、無い物を「安全」とは数えない。
使い方: python calendar_check.py"""
import sys

sys.dont_write_bytecode = True
import pandas as pd

import record as Rc
import rules as Q

PER_YEAR = {"FOMC": 8, "BOJ": 8, "ECB": 8, "BOE": 8}                     # 定例会合の数(予定表の元のページの2022〜2024年の数と同じ)
MONTHLY = ("CPI", "NFP", "PCE", "GDP")
NOT_COLLECTED = ("要人発言", "臨時の会合・介入", "PMI(資料 doctrine 40行の一覧にある)")


def gaps(c):
    """種類ごとの、件数・足りない月・時刻の無い回。"""
    day = pd.to_datetime(c.date_utc)
    rows = []
    for name in (*PER_YEAR, *MONTHLY):
        d = day[c.event == name]
        if name in MONTHLY:
            have = d.dt.strftime("%Y-%m").value_counts()
            months = [str(m) for m in pd.period_range(Rc.CAL_FROM, Rc.CAL_TO - pd.Timedelta("1D"), freq="M")]
            missing = [m for m in months if m not in have.index]
            want = len(months)
        else:
            years = d.dt.year.value_counts()
            missing = [f"{y}年 {years.get(y, 0)}/{n}" for y, n in ((2022, 8), (2023, 8), (2024, 8), (2025, 4)) if years.get(y, 0) < n]
            want = 28
        rows.append({"種類": name, "件数": len(d), "あるはずの数": want, "足りない所": " ".join(missing) or "なし",
                     "時刻の無い回": " ".join(c.date_utc[(c.event == name) & (c.time_utc == "")]) or "なし",
                     "一番長い間(日)": int(d.sort_values().diff().dt.days.max())})
    return pd.DataFrame(rows)


if __name__ == "__main__":
    cal = pd.read_csv(Rc.CAL, encoding="utf-8-sig", keep_default_na=False)
    print(gaps(cal).to_string(index=False))
    print("表に無い種類:", "、".join(NOT_COLLECTED))
    judge = Q.load()
    d = judge.choose(False)
    outside = [t for t in d.time if not Rc.CAL_FROM <= pd.Timestamp(t) < Rc.CAL_TO]
    print("予定表の期間の外の入り:", len(outside), "/", len(d))
    for n, r in enumerate(d.itertuples(), 1):
        T = pd.Timestamp(r.time)
        dist = [(abs((pd.Timestamp(f"{e.date_utc} {e.time_utc}") - T).total_seconds()) / 60, e.event) for e in cal.itertuples() if e.time_utc]
        near = min(dist)
        blind = [e.event for e in cal.itertuples() if not e.time_utc and abs((pd.Timestamp(e.date_utc) - T.normalize()).days) <= 1]
        print(f"{n}番 {r.time}: 一番近い発表 {near[1]} {near[0]:.0f}分" + (f" / 時刻の無い回が近い {blind}" if blind else ""))
