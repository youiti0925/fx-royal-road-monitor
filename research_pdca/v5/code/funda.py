"""research_pdca/funda_data/data/ の表を読む(別の作業者が 2026-12-29 に公式ページから集めた物。README はそのフォルダ)。
無い表は「まだ無い」と返すだけ。値は作らない。
events: k02_k03_events.csv の全部の行(米・日・欧・英の発表。小売や日本の CPI・GDP・短観も含む = AI の仮定)。
stance: 中銀の決定は発表時刻から。通貨の強さは usable_from(翌日)から。講演は時刻が無いので翌日から。
interventions.csv は後から公表される数字なので、判定には使わない(先読みになる)。"""
from pathlib import Path
import pandas as pd

DIR = Path(__file__).resolve().parents[2] / "funda_data" / "data"
FILES = ("k02_k03_events", "us_releases", "jp_releases", "boj_stance", "fed_stance", "speeches", "interventions", "currency_strength_daily")


def load():
    out = dict(status={f: "ある" if (DIR / f"{f}.csv").is_file() else "まだ無い" for f in FILES}, events=[], stance={}, strength=None, speeches=None)
    read = lambda n: pd.read_csv(DIR / f"{n}.csv", comment="#") if out["status"][n] == "ある" else None
    x = read("k02_k03_events")
    if x is not None:
        out["events"] = [(t, str(n)) for t, n in zip(pd.to_datetime(x.event_utc), x.type) if pd.notna(t)]
    for bank in ("boj", "fed"):
        x = read(f"{bank}_stance")
        if x is not None:
            out["stance"][bank] = sorted((pd.Timestamp(t), str(l), str(d)[:10]) for t, l, d in zip(x.datetime_utc, x.label, x.date) if pd.notna(t))
    x = read("currency_strength_daily")
    if x is not None:
        out["strength"] = pd.DataFrame(dict(known=pd.to_datetime(x.usable_from), usd=x.strength_USD, jpy=x.strength_JPY, day=x.date)).sort_values("known")
    x = read("speeches")
    if x is not None:
        out["speeches"] = pd.DataFrame(dict(known=pd.to_datetime(x.date_local) + pd.Timedelta("1D"), bank=x.bank)).sort_values("known")
    return out
