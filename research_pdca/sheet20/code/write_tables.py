"""python -B write_tables.py : CONDITIONS_USED.csv (from one_sample's, adjusted to what these sheets hold) and ASSUMPTIONS.csv."""
import csv, sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
with open(HERE.parent / "one_sample/CONDITIONS_USED.csv", encoding="utf-8") as f:
    rows = list(csv.DictReader(f))
# "in" = the sheet shows the chart / numbers a reader needs to mark the item. The marks themselves are not on the sheets.
CHANGE = {
    "K23": ("part", "当たり回数・実体の行き来・きりのいい値段は出す。日足の山谷との一致は利確②の帯だけ確かめる。帯の幅と窓はAIの仮定"),
    "K25": ("no", "狭まる形（上下の線）は計算していない"),
    "K29": ("part", "根拠Aの戻し%と根拠Bは出す。根拠C（入れ替わり）は帯の当たり回数だけで判定していない"),
    "K30": ("part", "根拠の数は読む人が数える。大きさ・結果の分けはない"),
    "K31": ("in", ""),
    "K36": ("part", "帯が天井として何回・底として何回かは出す。割れて入れ替わったかは判定していない"),
    "K38": ("part", "二つ底・二つ天井だけ見分ける。他の形は見分けていないと絵に書いた"),
    "K39": ("no", "前のアプリの方法との照合と持ち主の確認がまだ"),
    "K47": ("part", "8項目の欄はない。材料（向き・ダウ・線・形・足・指標・金利・壁）を出し、読む人が記録する"),
    "K48": ("part", "迷いの判断は読む人。絵では判定しない"),
    "K49": ("part", "5軸の数は読む人が数える。ボリンジャーなし"),
    "K50": ("part", "6つの質問の欄はない。読む人が答える。ボリンジャーなし"),
    "K59": ("no", "結果は読む人に見せないので振り返りはこの絵にない。印の後で行う"),
}
with open(HERE / "CONDITIONS_USED.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["id", "in_reading", "note", "requirement"]); w.writeheader()
    for r in rows:
        if r["id"] in CHANGE: r["in_reading"], r["note"] = CHANGE[r["id"]]
        w.writerow(r)
A = [  # (thing, value, note)
 ("data window", "bars from 2022-02-11 (same as eye_test2 and v2)", "early scenes have very few weekly/daily bars; the sheet prints the count"),
 ("daily / weekly bars", "built from closed H1 bars, day starts 07:00 JST, weekend crumbs to the next/previous weekday; the current day/week is partial", "as v2"),
 ("swing points (zigzag)", "reversal of k x ATR14: weekly 2, daily 3, H4 2, H1 2", "as v2"),
 ("Dow state", "latest HH or LL decides; ends only when a body close passes the pullback before it", "K14 is from the materials; the 'latest HH or LL' rule is mine; no separate range state"),
 ("panel windows", "weekly all, daily last 110, H4 last 35 days, H1 last 140 bars, M5 last 120 (more if the pattern is older)", "about the v2 sample's windows"),
 ("daily leg", "from the last confirmed daily swing to the furthest price since", "may point against the candidate side; the sheet says which"),
 ("H4 pivot for horizontal bands", "high/low that is the extreme of 2 bars each side, last 35 days; highs and lows together", "chosen so the v2 ceiling band comes out (fitted on 1 scene)"),
 ("band width", "0.25 x H4 ATR, densest group first; touches counted when at least 4 bars apart", "mine"),
 ("major level (target 2, wall)", "H4 band with 3+ touches AND a daily swing point inside it (K23 'drawable on a higher timeframe'); 5 weeks, else 26 weeks, else nearest daily swing ahead", "CHOSEN ON THE v2 SCENE: with 3+ touches alone target 2 would be 147.75 (3 touches), not v2's hand-picked 147.87. Not evidence that it is right"),
 ("daily swing for walls", "extreme of 3 days each side, whole history; weekly 2 weeks each side", "mine"),
 ("wall (K10)", "nearest of: major band, daily swing, weekly swing, whole-yen round number, ahead of the entry", "ATR x3 (H4) is from the materials; which ATR is mine"),
 ("round numbers", "whole yen and half yen", "materials name round numbers; steps are mine"),
 ("trend line", "from the lowest low (buy) / highest high (sell) of the H4 window; end 20+ bars later; 2+ touches between (within 0.25 ATR, 4 bars apart); bodies not beyond by more than 0.02; steepest", "K17/K18 from the owner; tolerances and drawing only the candidate-side line are mine"),
 ("ATR", "14-bar exponential", "mine"),
 ("moving averages / MACD / RSI", "W20, D20/50, H1 20/75, MACD 12-26-9, RSI 14", "as v2; periods are mine"),
 ("targets", "1 = neckline + height from neckline to the further extreme; 2 = near edge of the major level", "K57 names both kinds"),
 ("entry", "open of the next minute (buy at ask, spread floor 0.4 pip), as eye_test2", "one quote after the decision time; none of the 20 has a time gap there"),
 ("stop", "eye_test2's mechanical stop: further extreme - 0.5 x M5 ATR at the second point", "as zone_shape"),
 ("candle types", "pin: wick > 2 x body; engulfing in the trade direction; inside bar; large: body >= ATR", "as v2"),
 ("yields", "US 10y daily value dated before the NY trading date; Japan 10y monthly average of the previous month", "as rates_direction; the Japan month may not yet be published in the first days of a month"),
 ("calendar", "news_surprise/data/events.csv (New York times) of 11 US release kinds; releases within 60 minutes, next 24 hours (time only), last one before (with values)", "no BOJ, no Japan, no speeches. The utc column of ff_usd_2022_2024jan.csv is wrong for many rows and is not used"),
 ("crisis fact", "high / low of the last 24 hours vs daily ATR", "the materials give no threshold"),
]
with open(HERE / "ASSUMPTIONS.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.writer(f); w.writerow(["thing", "value", "source_or_note", "status"])
    for a in A: w.writerow([*a, "AI の仮定"])
