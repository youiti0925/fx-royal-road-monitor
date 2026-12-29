"""python -B columns.py : tables/columns.csv = which CORE id each fact column informs."""
import csv, sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
RULES = [("K07_", "K07 K08 K11"), ("atr_dir", "K10 K28"), ("counter_move", "K24"), ("pullback_extreme", "K24 K53"), ("trigger_body", "K42"), ("K42", "K42"),
         ("whole_leg", "K31 K32"), ("K31", "K31"), ("K53", "K53"), ("depth_last", "K31 K32"), ("last_in", "K31 K32"), ("K36", "K36"), ("flip_", "K36"), ("K23", "K23"),
         ("K17", "K17 K22"), ("round", "K23"), ("pullback_to_round", "K23"), ("K10", "K10"), ("stop", "K52 K53"), ("risk", "K52"), ("target", "K52 K57"), ("rr", "K56"), ("K56", "K56"),
         ("K34", "K33 K34 K38"), ("K28", "K28 K33"), ("K43", "K43"), ("break_body", "K42"), ("next_body", "K42"), ("K29", "K29"), ("K30", "K30"), ("h1_", "K44 K45"), ("h4_", "K44 K45"),
         ("K06", "K06"), ("range24h", "K06"), ("move24h", "K06"), ("K03", "K03"), ("us_events", "K02 K03"), ("K05", "K05"), ("yield", "K01"), ("K01", "K01"),
         ("hour", "K68"), ("weekday", "K68")]
head = next(csv.reader(open(HERE / "tables/scenes_BIG.csv")))
with open(HERE / "tables/columns.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["column", "core_id"])
    for c in head:
        w.writerow([c, next((v for k, v in RULES if c.startswith(k)), "")])
