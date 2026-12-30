"""実験。観測専用 / READY通知不可 / 売買未使用。勝ち負けは計算しない。入りを止めない(記録だけ)。
D05(K02 要人発言の時刻)と D06(K05 口先介入)を 131 の時刻で出す。python -B d05_06.py"""
import sys
from pathlib import Path
import re
import pandas as pd
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
P = HERE.parent
H1, H24 = pd.Timedelta("60min"), pd.Timedelta("24h")
FIRST, LAST = "2022-09-01", "2023-02-28"                       # 発言の記録の期間(official_remarks/README.md)
TZ = dict(FED="America/New_York", BOJ="Asia/Tokyo", MOF="Asia/Tokyo")
NOT_COVERED = "ECB・BOEの発言、地区連銀総裁、FOMC議事要旨、日銀の理事の講演、財務官の単独の発言、国会答弁、ぶら下がりで記録に載らない物、報道だけの発言"
STRONG = ("断固", "スタンバイ", "最後の警告", "退避勧告")                    # K05 で×にする言葉(設計の指定。docs/doctrine_v7.md 48・256行)
# 段階の順は docs/doctrine_v7.md 584行。順に無い言葉に順位は付けない。当て方は assumptions.csv A15
LADDER = ((1, "注視", r"注視"), (2, "憂慮", r"憂慮"), (3, "過度な変動は望ましくない", r"過度[なの]変動[^。、]{0,8}(?:望ましくな|好ましくな)"),
          (4, "断固たる措置", r"断固"), (5, "スタンバイ", r"スタンバイ"), (6, "最後の警告", r"最後の警告"), (7, "最後の退避勧告", r"退避勧告"))
NAME = {n: k for n, k, _ in LADDER}
TAIL = "財務官の発言・報道だけの発言は集めていない"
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
    return [s for s in STRONG if s in text]


def stage(text):
    """文の段階。順にある言葉が無ければ 0。"""
    return max((n for n, _, pat in LADDER if re.search(pat, text)), default=0)


def label(n):
    return f"{n} {NAME[n]}" if n else "順の言葉なし"


def may_be_between(x, lo, hi):
    """時刻不明の会見が lo〜hi に知れた物であり得るか(どの国の時刻か不明: UTC-12〜+14)。"""
    day = pd.Timestamp(x.date_local); hm = x.time_local
    known_time = isinstance(hm, str) and ":" in hm
    t0 = day + pd.Timedelta(hm + ":00") if known_time else day
    t1 = t0 if known_time else day + pd.Timedelta("24h")
    return t0 - pd.Timedelta("14h") <= hi and t1 + pd.Timedelta("12h") + H1 >= lo


def d06(T, side, price, w, iv):
    q = w[w.quote_ja.notna()]
    known = q[q.stop.notna() & (q.stop <= T)]                 # 言葉は会見の終わりより後だけ使う
    out = dict(price=price, to_158_pips=round(100 * (158 - price), 1), band="158円以上" if price >= 158 else "158円より下",
               latest_id="", latest_speaker="", latest_known_utc="", latest_hours_ago=None, latest_text="", latest_strong="")
    if len(known):
        last = known[known.stop == known.stop.max()]
        text = " / ".join(last.quote_ja)
        out.update(latest_id=last.event_id.iat[0], latest_speaker=last.speaker.iat[0], latest_known_utc=str(last.stop.iat[0])[:16],
                   latest_hours_ago=round((T - last.stop.iat[0]).total_seconds() / 3600, 1), latest_text=text, latest_strong="・".join(words(text)) or "なし")
    recent = known[known.stop >= T - H24]                     # ちょうど24時間前は中に入れる
    before = known[known.stop < T - H24]
    before = before[before.stop == before.stop.max()]
    now_st = max(map(stage, recent.quote_ja), default=0)
    prev_st = max(map(stage, before.quote_ja), default=0)
    unknown = q[q.stop.isna() & q.date_local.notna()]
    maybe = {x.event_id: (x.date_local, " ".join(unknown.quote_ja[unknown.event_id == x.event_id]))
             for x in unknown.itertuples() if may_be_between(x, T - H24, T)}
    since = before.stop.iat[0] if len(before) else T - H24
    gap = any(may_be_between(x, since, T) for x in unknown.itertuples())   # 比べる2つの間に時刻不明の会見があり得る
    change = ("比べられない" if gap or not now_st or not prev_st else
              "上がった" if now_st > prev_st else "下がった" if now_st < prev_st else "同じ")
    out.update(stage_24h=label(now_st) if len(recent) else "24時間に為替の文なし", stage_prev=label(prev_st) if len(before) else "前の文なし",
               prev_id=before.event_id.iat[0] if len(before) else "", stage_change=change)
    hits = [f"{x.event_id} {'・'.join(words(x.quote_ja))}" for x in recent.itertuples() if words(x.quote_ja)]
    out["strong_24h"] = " / ".join(dict.fromkeys(hits)) or "なし"
    out["time_unknown_24h"] = " / ".join(f"{k}({d}) {'・'.join(words(t)) or '強い言葉なし'}" for k, (d, t) in maybe.items())
    past = iv[pd.to_datetime(iv.date) <= T + pd.Timedelta("9h")]
    out["intervention_note"] = ("後から公表された実際の介入(答えに使わない): " +
                                (" / ".join(f"{x.date}({'同じ日' if x.date == local_date(T, 'MOF') else '前'})" for x in past.itertuples()) or "この時刻までは無し(表にある分)"))
    days = {local_date(T - H24, "MOF"), local_date(T, "MOF")}
    covered = all(FIRST <= d <= LAST for d in days)           # 大臣会見を集めた期間が直近24時間の日を含む
    if side == "売り":
        ans, why = "○", "買いではない(円売りではないので、この決まりは当たらない)"
    elif hits or price >= 158:
        ans = "×"
        why = "、".join((["直近24時間の大臣会見に強い言葉: " + " / ".join(dict.fromkeys(hits))] if hits else []) + (["値段が158円以上"] if price >= 158 else []))
    elif any(words(t) for _, t in maybe.values()):
        ans, why = "分からない", "強い言葉のある時刻不明の会見が直近24時間に入り得る: " + out["time_unknown_24h"]
    elif not covered:
        ans, why = "分からない", "大臣の会見の記録が直近24時間の日を覆っていない"
    else:
        ans, why = "○", "集めた大臣会見の直近24時間の文に 断固・スタンバイ・最後の警告・退避勧告 は無く、値段は158円より下"
    return dict(k05=ans, k05_why=f"{why}。{TAIL}", **out)


def stage_table(w):
    rows = []
    for x in w[w.quote_ja.notna()].itertuples():
        n = stage(x.quote_ja)
        if not n: continue
        known = str(x.stop + pd.Timedelta("9h"))[:16] if pd.notna(x.stop) else f"{x.date_local}(時刻不明)"
        rows.append(dict(event_id=x.event_id, known_jst=known, speaker=x.speaker, stage=n, stage_name=NAME[n],
                         matched="・".join(dict.fromkeys(m for _, _, p in LADDER for m in re.findall(p, x.quote_ja))), quote=x.quote_ja))
    return pd.DataFrame(rows)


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
    head = "# 実験。観測専用 / READY通知不可 / 売買未使用。大臣の為替の文のうち、段階の順(doctrine_v7.md 584行)の言葉がある物の全部。\n"
    (HERE / "tables/d06_stage_sentences.csv").write_text(head + stage_table(w).to_csv(index=False), encoding="utf-8")
    for c in ("k02", "k05", "stage_24h", "stage_prev", "stage_change", "remark_near", "latest_strong", "strong_24h"):
        print(c, R[c].fillna("(空)").value_counts().head(6).to_dict())
    print("cal", int((R.cal_60m != "なし").sum()), "time_unknown", int((R.remarks_time_unknown != "").sum()), "latest_h", R.latest_hours_ago.describe().round(1).to_dict())


if __name__ == "__main__":
    main()
