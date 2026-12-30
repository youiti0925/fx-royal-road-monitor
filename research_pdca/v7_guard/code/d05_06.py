"""実験。観測専用 / READY通知不可 / 売買未使用。勝ち負けは計算しない。入りを止めない(記録だけ)。
D05(K02 要人発言の時刻)と D06(K05 口先介入)を 131 の時刻で出す。python -B d05_06.py"""
import sys
from pathlib import Path
import pandas as pd
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
P = HERE.parent
H1, H24 = pd.Timedelta("60min"), pd.Timedelta("24h")
FIRST, LAST = "2022-09-01", "2023-02-28"                       # 発言の記録の期間(official_remarks/README.md)
TZ = dict(FED="America/New_York", BOJ="Asia/Tokyo", MOF="Asia/Tokyo")
NOT_COVERED = "ECB・BOEの発言、地区連銀総裁、FOMC議事要旨、日銀の理事の講演、財務官の単独の発言、国会答弁、ぶら下がりで記録に載らない物、報道だけの発言"
STRONG = ("断固たる措置", "断固", "スタンバイ", "最後の警告", "退避勧告", "大胆な行動")      # docs/doctrine_v7.md 48・256行(LEDGER L0082)
KIND = dict(speech="講演", testimony="議会証言", press_conference="会見", minister_conference="大臣会見")


def utc(s):
    return pd.to_datetime(s, errors="coerce", format="%Y-%m-%d %H:%M")


def load():
    r = pd.read_csv(P / "official_remarks/data/remarks.csv")
    r["start"], r["stop"] = utc(r.datetime_utc), utc(r.datetime_end_utc)
    r["stop"] = r.stop.fillna(r.start + H1)                     # 終わりが無い物は始まりの60分後(AI の仮定)
    w = pd.read_csv(P / "official_remarks/data/fx_words.csv")
    w = w.merge(r[["event_id", "start", "stop", "date_local", "time_local", "title"]], on="event_id", how="left")
    e = pd.read_csv(P / "funda_data/data/k02_k03_events.csv")
    e = e[e.group == "named_in_K02"].assign(t=lambda x: utc(x.event_utc))
    i = pd.read_csv(P / "funda_data/data/interventions.csv")
    b = pd.read_csv(P / "v6_three_ways/tables/breaks.csv", comment="#")
    return r, w, e, i, b


def local_date(T, org):
    return str(T.tz_localize("UTC").tz_convert(TZ[org]).date())


def who(x):
    return f"{x.org} {x.speaker}「{x.title.strip('、・')[:40]}」"


def d05(T, r, e):
    cal = e[(e.t >= T - H1) & (e.t <= T + H1)]
    cal_txt = "/".join(f"{x.type}({rel((x.t - T).total_seconds())})" for x in cal.itertuples()) or "なし"
    near = []
    for x in r[r.start.notna()].itertuples():
        if not (x.start <= T + H1 and x.stop >= T - H1): continue
        planned = "ぶら下がり" not in x.title               # ぶら下がりは前から時刻が分からない(AI の仮定)
        if x.start > T and not planned: continue
        going = "・発言中" if x.start <= T < x.stop else ""
        near.append(f"{who(x)}{KIND[x.kind]} 始まり{rel((x.start - T).total_seconds())}{going}")
    unknown = []
    for x in r[r.start.isna()].itertuples():
        if x.org == "MOF":                                   # どの国の時刻か不明: UTC-12〜+14 のどこかでその日になる
            days = {str((T + pd.Timedelta(f"{h}h")).date()) for h in (-12, 0, 14)}
        else: days = {local_date(T, x.org)}
        if x.date_local in days: unknown.append(f"{who(x)}{KIND[x.kind]} {x.date_local}(時刻不明)")
    days = {local_date(t, o) for t in (T - H1, T + H1) for o in TZ}
    covered = all(FIRST <= d <= LAST for d in days) and e.t.min() <= T - H1 and T + H1 <= e.t.max()
    tail = f"覆っていない物: {NOT_COVERED}"
    if not covered:
        ans, why = "×", f"指標の予定か発言の記録がこの日を覆っていない。{tail}"
    elif unknown:
        ans, why = "分からない", f"時刻が分からない発言がある: {' / '.join(unknown)}。{tail}"
    else:
        ans, why = "○", f"指標の予定と発言の記録(FRB理事会・日銀総裁副総裁・大臣会見)がこの日を覆っている。{tail}"
    return dict(k02=ans, k02_why=why, cal_60m=cal_txt, remark_near="あり" if near else ("時刻不明あり" if unknown else "集めた中には無い"),
                remarks_60m=" / ".join(near), remarks_time_unknown=" / ".join(unknown))


def rel(sec):
    m = int(round(sec / 60))
    return f"{-m}分前" if m < 0 else f"{m}分後" if m > 0 else "同時刻"


def words(text):
    hit = [s for s in STRONG if s in text]
    if "断固たる措置" in hit: hit.remove("断固")
    return hit


def d06(T, side, price, w, iv):
    q = w[w.quote_ja.notna()]
    known = q[q.stop.notna() & (q.stop <= T)]                 # 言葉は会見の終わりより後だけ使う
    out = dict(price=price, to_158_pips=round(100 * (158 - price), 1), band="158円以上" if price >= 158 else "158円より下")
    if len(known):
        last = known[known.stop == known.stop.max()]
        text = " / ".join(last.quote_ja)
        out.update(latest_id=last.event_id.iat[0], latest_speaker=last.speaker.iat[0], latest_known_utc=str(last.stop.iat[0])[:16],
                   latest_hours_ago=round((T - last.stop.iat[0]).total_seconds() / 3600, 1), latest_text=text, latest_strong="・".join(words(text)) or "なし")
    recent = known[known.stop > T - H24]
    hits = [f"{x.event_id} {'・'.join(words(x.quote_ja))}" for x in recent.itertuples() if words(x.quote_ja)]
    maybe = []                                                # 時刻不明の会見が、直近24時間に入り得る
    for x in q[q.stop.isna() & q.date_local.notna()].itertuples():
        day = pd.Timestamp(x.date_local); hm = x.time_local
        t0 = day + pd.Timedelta(hm + ":00") if isinstance(hm, str) and ":" in hm else day
        if t0 - pd.Timedelta("14h") <= T and t0 + pd.Timedelta("12h") + H1 > T - H24:
            maybe.append((x.event_id, x.date_local, words(x.quote_ja)))
    out["strong_24h"] = " / ".join(dict.fromkeys(hits)) or "なし"
    out["time_unknown_24h"] = " / ".join(dict.fromkeys(f"{a}({b}) {'・'.join(s) or '強い言葉なし'}" for a, b, s in maybe))
    past = iv[pd.to_datetime(iv.date) <= T + pd.Timedelta("9h")]
    out["intervention_note"] = ("後から公表された実際の介入(答えに使わない): " +
                                (" / ".join(f"{x.date}({'同じ日' if x.date == local_date(T, 'MOF') else '前'})" for x in past.itertuples()) or "この時刻までは無し(表にある分)"))
    # 大臣会見の文と値段の帯だけで見た印(参考の列)
    narrow = "○" if side == "売り" or not (hits or price >= 158) else "×"
    if side == "売り":
        ans, why = "○", "買いではない(円売りではないので、この決まりは当たらない)"
    elif hits or price >= 158:
        ans = "×"
        why = "、".join((["直近24時間の大臣会見に強い言葉: " + " / ".join(dict.fromkeys(hits))] if hits else []) + (["値段が158円以上"] if price >= 158 else []))
    else:
        ans = "分からない"
        why = ("集めた大臣会見の直近24時間の文に強い言葉は無い" if len(recent) else "直近24時間に時刻の分かる大臣会見の為替の文が無い")
        if maybe: why += "。時刻不明の会見が24時間に入り得る: " + out["time_unknown_24h"]
        why += "。財務官の単独の発言・国会答弁・報道だけの発言を集めていないので、無かったとは言えない"
    return dict(k05=ans, k05_why=why, k05_minister_record_only=narrow, **out)


def main():
    r, w, e, iv, b = load()
    rows = []
    for x in b.itertuples():
        T = pd.Timestamp(x.break_time_utc)
        rows.append(dict(id=x.id, size=x.size, side=x.side, T_utc=str(T)[:16], T_jst=str(T + pd.Timedelta("9h"))[:16],
                         **d05(T, r, e), **d06(T, x.side, float(x.e1_entry), w, iv)))
    R = pd.DataFrame(rows)
    out = HERE / "tables/d05_d06_131.csv"
    out.write_text("# 実験。観測専用 / READY通知不可 / 売買未使用。試運転の131の時刻(直す前のプログラムが見つけた物)。割合は結論に使わない。\n" + R.to_csv(index=False), encoding="utf-8")
    for c in ("k02", "k05", "k05_minister_record_only", "remark_near", "latest_strong", "strong_24h"):
        print(c, R[c].fillna("(空)").value_counts().head(6).to_dict())
    print("cal", int((R.cal_60m != "なし").sum()), "time_unknown", int((R.remarks_time_unknown != "").sum()), "latest_h", R.latest_hours_ago.describe().round(1).to_dict())


if __name__ == "__main__":
    main()
