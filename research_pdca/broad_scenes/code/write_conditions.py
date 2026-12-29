"""python -B write_conditions.py : CONDITIONS_USED.csv (here "in" = recorded as a fact per scene; nothing except direction and the trigger selects scenes)."""
import csv, sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
S = {
 "K01": ("part", "only the US-JP 10y gap; central-bank stance, currency strength, risk mood not collected"),
 "K02": ("part", "third-party US release times only; no BOJ, Japan, PCE, GDP, speeches"),
 "K03": ("part", "US releases within 60 min recorded; Japan unknown"),
 "K05": ("part", "158-162 band recorded; official statements not collected"),
 "K06": ("part", "24h range / daily ATR and direction recorded; the materials give no crisis threshold"),
 "K07": ("in", ""),
 "K08": ("part", "required only against the direction bars (BIG H4, SMALL H1); daily / weekly / H4(SMALL) opposite scenes are kept and marked"),
 "K09": ("part", "zone and level at the pullback are recorded; reaching them is not required"),
 "K10": ("part", "distance and 3xATR flags for H1 / H4 / daily recorded; which ATR is undecided; scenes not removed"),
 "K13": ("part", "Dow up / down by the M166 rule; it has no range state, and the swings are not drawn (no picture)"),
 "K14": ("in", ""),
 "K15": ("part", "side follows the direction bars' Dow state; other timeframes recorded"),
 "K17": ("in", ""), "K18": ("in", ""),
 "K20": ("in", ""),
 "K22": ("part", "slanted line, horizontal bands, necklines of M5 doubles recorded; no other line types; nothing drawn"),
 "K23": ("part", "touch count, flip and round-number distance recorded; higher-timeframe drawability and break count not recorded for the pullback band"),
 "K24": ("part", "zone is not required; the trigger bar is a break of the previous bar"),
 "K25": ("no", "converging formations are not detected"),
 "K27": ("no", "the three breakout signs (build-up, stops beyond the line) are not computed"),
 "K28": ("part", "M5 neckline: body close by 0.3 ATR and next bar; not applied to the slanted line"),
 "K29": ("part", "three axes recorded; B is double top/bottom only, price-band overlap by my widths"),
 "K30": ("part", "axis count 0-3 recorded, not used to size or skip"),
 "K31": ("in", ""),
 "K33": ("part", "double top/bottom with broken neckline only; no triple or head-and-shoulders"),
 "K34": ("in", ""),
 "K36": ("in", ""),
 "K38": ("part", "only double top/bottom recognised; head-and-shoulders, flags, triangles, wedge, break-and-return, second wave not built"),
 "K39": ("no", "no check against the old app and nothing shown to the owner"),
 "K40": ("part", "the trigger candle is after a pullback; being inside a reason zone is recorded, not required"),
 "K41": ("no", "candle types are not named; only the body size of the trigger bar is recorded"),
 "K42": ("part", "body >= 1 ATR of the trigger bar recorded; long opposite wick not recorded"),
 "K43": ("part", "gap to the neckline after the break recorded; breakout / retest label not assigned"),
 "K44": ("in", ""),
 "K45": ("part", "MACD and RSI recorded raw; not read by market state; no Bollinger"),
 "K47": ("part", "material for direction, Dow, level, shape, candle, indicators, yields, risk is recorded; no agree / disagree per item"),
 "K48": ("no", "no hold rule: this task records, it does not decide"),
 "K49": ("no", "five-axis count not computed"),
 "K50": ("no", "six yes/no answers not computed"),
 "K52": ("in", ""),
 "K53": ("part", "only the stop beyond the pullback extreme (+0.1 ATR); other structure stops not computed; 78.6% recorded"),
 "K54": ("in", ""),
 "K56": ("part", "reward/risk and >= 2 flag recorded for two targets; scenes below 2 are kept"),
 "K57": ("part", "nearest major level and leg extreme; no measured move"),
 "K59": ("no", "no results, so no review"),
}
core = ROOT = HERE.parent / "materials/CORE.csv"
rows = [r for r in csv.DictReader(open(core, encoding="utf-8")) if r["step"] != "process" and r["kind"] != "show_owner"]
with open(HERE / "CONDITIONS_USED.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(["id", "in_reading", "note", "requirement"])
    for r in rows:
        st, note = S[r["id"]]
        w.writerow([r["id"], st, note, r["requirement"]])
assert len(S) == len(rows), (len(S), len(rows), set(S) - {r["id"] for r in rows})
