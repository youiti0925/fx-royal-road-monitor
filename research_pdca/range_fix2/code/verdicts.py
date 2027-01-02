"""python -B verdicts.py : the designer-AI's eye verdict on every E box (typed by hand after opening every sheet)."""
from e import *
TB = Path(__file__).resolve().parents[1] / "tables"
# H4 box number -> verdict, one-line reason
H4 = {1: ("unclear", "sideways W but second half higher"), 2: ("not", "rising trend with one spike"),
 3: ("range", "sideways after a rise"), 4: ("not", "one dip then one hill"), 5: ("unclear", "saucer: down, flat, up"),
 6: ("range", "sideways with one push"), 7: ("range", "same as ref 2"), 8: ("not", "one hill"), 9: ("not", "big V and recovery"),
 10: ("not", "incoming rise inside the box"), 11: ("not", "rise, spike, decline"), 12: ("not", "one hill"),
 13: ("range", "same as ref 5"), 14: ("unclear", "edges set by big candles"), 15: ("unclear", "two large waves"),
 16: ("unclear", "ceiling from a wick"), 17: ("not", "pause in an uptrend (ref 7)"), 18: ("range", "same as ref 8"),
 19: ("not", "falling staircase"), 20: ("unclear", "two large waves"), 21: ("not", "down then up"),
 22: ("range", "flat band, several swings"), 23: ("unclear", "flat with one dip"), 24: ("range", "ref 9, but includes the incoming rise"),
 25: ("not", "big V"), 26: ("range", "two swings, flat"), 27: ("unclear", "ceiling from one spike"),
 28: ("unclear", "second half higher"), 29: ("range", "repeated swings"), 30: ("not", "quiet drift then one swing"),
 31: ("not", "V"), 32: ("unclear", "down, up, down"), 33: ("unclear", "three levels"), 34: ("not", "large fall, rise, fall"),
 35: ("not", "rise with a pause"), 36: ("range", "same as ref 12")}
D = {1: ("range", "several swings, flat"), 2: ("not", "rise, dip, recovery"), 3: ("not", "one hill"), 4: ("not", "V / saucer"),
 5: ("unclear", "very wide swings"), 6: ("unclear", "hill with a double top")}
B = bars(); rows = []
for tf, V in (("H4", H4), ("D", D)):
    b = B[tf]; bx = recognise(b, MINLEN["E"]); assert len(bx) == len(V)
    for j, x in enumerate(bx, 1):
        a, z = span(x, len(b["c"]))
        rows.append(dict(frame=tf, box=j, verdict=V[j][0], why=V[j][1], start=clock(b)[a], known=clock(b)[x["start"]],
                         whole_box_fails=" ".join(fails(measure(b, a, z), 0))))
g = pd.DataFrame(rows); g.to_csv(TB / "verdicts.csv", index=False)
print(g.groupby(["frame", "verdict"]).size().to_string())
g["whole_fails"] = g.whole_box_fails != ""
print(g.groupby(["verdict", "whole_fails"]).size().to_string())
