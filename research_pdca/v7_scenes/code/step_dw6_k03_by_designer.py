"""実験。観測専用 / READY通知不可 / 売買未使用。K03(大事な発表の前後60分は入らない)を、入る時刻で全部の行に付け直す(FIX 298・F655)。
前の K03_fix は step_cy_trades の K03(場面を見つけた時刻)を引き継いでいた。勝ち負けは読まない。
発表 = k02_k03_events.csv の named_in_K02 + PMI(資料 doctrine 40 行に名前がある。ISM の日付は news_surprise/events.csv)。
会見 = FOMC は始まり60分前〜終わり60分後(FRB の予定表)。日銀(会合の日 15:30 日本時間)・ECB(14:45、2022-07 より前は 14:30 中央欧州)は終わりの時刻が無いので始まりの前後60分。
python3 -B step_dw6_k03_by_designer.py"""
import sys
from pathlib import Path
import pandas as pd
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]; TAB = ROOT / "research_pdca/v7_scenes/tables"
H = pd.Timedelta("60min")
rd = lambda f: pd.read_csv(TAB / f, dtype=str, keep_default_na=False, comment="#").set_index("id")
utc = lambda d, hm, tz: pd.Timestamp(f"{d} {hm}").tz_localize(tz).tz_convert("UTC").tz_localize(None)


def windows():
    e = pd.read_csv(ROOT / "research_pdca/funda_data/data/k02_k03_events.csv", dtype=str, keep_default_na=False); W = []
    g = e[(e.group == "named_in_K02") & (e.date_local >= "2022-02-01") & (e.date_local <= "2024-02-01")]
    assert (g.event_utc != "").all()
    for x in g.itertuples():
        t = pd.Timestamp(x.event_utc[:16]); W.append(("発表", x.type, t, t))
        if x.type == "BOJ": s = utc(x.date_local, "15:30", "Asia/Tokyo"); W.append(("会見", "日銀総裁の会見", s, s))
        if x.type == "ECB": s = utc(x.date_local, "14:30" if x.date_local < "2022-07-01" else "14:45", "Europe/Berlin"); W.append(("会見", "ECB総裁の会見", s, s))
    for x in pd.read_csv(TAB / "step_cx2a_fomc_times.csv", comment="#", dtype=str).itertuples():
        W.append(("会見FOMC", "FOMCの会見", utc(x.date_local, x.time_local, x.tz), utc(x.date_local, x.time_end_local, x.tz)))
    n = pd.read_csv(ROOT / "research_pdca/news_surprise/data/events.csv", dtype=str)
    for x in n[n.kind.isin(["ISMm", "ISMs"])].itertuples():
        s = utc(x.date, x.ny_time, "America/New_York"); W.append(("PMI", "ISM製造業PMI" if x.kind == "ISMm" else "ISMサービス業PMI", s, s))
    return W


def main():
    W = windows(); m = rd("step_dw6_main.csv.gz"); c = rd("step_cx2b_cols.csv.gz")["K03_fix"]; t3 = rd("step_cx2_trirows5.csv.gz")["K03"]; out = []
    for i, x in m.iterrows():
        T = pd.Timestamp(x["入る時刻_utc"][:16]); hit = {}
        for k, name, a, b in W:
            if a - H <= T <= b + H: hit.setdefault(k, []).append(f"{name} {a:%Y-%m-%d %H:%M} UTC({'中' if a <= T <= b and b > a else f'{abs((a - T).total_seconds()) / 60:.0f}分' + ('前に入る' if T < a else '後に入る')})")  # K04
        sq = lambda *ks: "×" if any(k in hit for k in ks) else "○"
        out.append(dict(id=i, 入る時刻_utc=x["入る時刻_utc"], K03=sq(*hit) if hit else "○", K03_理由=" / ".join(s for v in hit.values() for s in v) or "前後60分に名前のある発表・会見が無い",
                        K03_発表とFOMC会見=sq("発表", "会見FOMC"), K03_発表だけ=sq("発表"), K03_前=c.get(i, t3.get(i, ""))))
    O = pd.DataFrame(out); f = TAB / "step_dw6_k03.csv.gz"
    with pd.io.common.get_handle(f, "w", compression={"method": "gzip", "mtime": 0}) as h:
        h.handle.write("# 実験。観測専用 / 売買未使用。K03 を入る時刻で付け直した(FIX 298)。K03=主(発表・PMI・会見)。勝ち負けは読んでいない\n"); O.to_csv(h.handle, index=False)
    M = (m["組_合わせ"] == "主").values
    for a in ("K03_発表とFOMC会見", "K03"): print(a, "主", pd.crosstab(O["K03_前"][M], O[a][M]).to_dict(), "全部の×", (O[a] == "×").sum())
    d = O[(O.K03 != O["K03_前"]) & M]; print(len(d)); print(d[["id", "入る時刻_utc", "K03_前", "K03_発表とFOMC会見", "K03", "K03_理由"]].to_string())


if __name__ == "__main__": main()
