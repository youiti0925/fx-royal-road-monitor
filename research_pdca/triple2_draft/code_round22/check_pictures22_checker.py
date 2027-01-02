"""点検役: round22/pictures の絵ごとに、判断の足の終わりより後の足を全部消したデータで描き直し、
置いてある絵と1バイトも違わないか、描かれた足の最後が判断の時より前かを見る。python mypic.py <版>"""
import sys, re, time
from pathlib import Path
sys.dont_write_bytecode = True
REPO = Path("/home/user/fx-royal-road-monitor")
sys.path.insert(0, str(REPO / "research_pdca/triple2_draft/code_round22"))
import numpy as np, pandas as pd
import plain22 as PL
D = PL.D
FULL = dict(D.BARS)
variant = sys.argv[1]
SCR = Path("/tmp/claude-0/s/297670254253/scratchpad/chk22")
out = SCR / "redraw"; out.mkdir(exist_ok=True)
BASE = {"C1": 100, "C2_6": 200, "C3": 300}[variant]
files = sorted(PL.PNG.glob(f"{variant}_S*_entry.webp"))
scenes = sorted((re.match(rf"{variant}_(S\d)_(\d+)_entry", f.name).groups() for f in files), key=lambda x: (x[0] != "S1", int(x[1])))
drawn_last = {}
orig_candles = D.candles
def spy(ax, d):
    drawn_last["t"] = pd.Timestamp(d.t.max()); drawn_last["n"] = len(d)
    return orig_candles(ax, d)
D.candles = spy
rows, t0 = [], time.time()
for number, (lad, sc) in enumerate(scenes, 1):
    idx = int(sc) - 1
    ref = pd.read_csv(PL.E.OUT / f"scenes_{lad}.csv", encoding="utf-8-sig")
    ref = ref[ref.variant == variant].reset_index(drop=True)
    ref["types"] = ref.types.fillna("")
    r = next(ref.iloc[[idx]].itertuples())
    when = pd.Timestamp(r.time)
    cut = {}
    for tf, d in FULL.items():
        n = int(np.searchsorted(d.end.values, np.datetime64(when), side="right"))
        cut[tf] = d.iloc[:n].reset_index(drop=True)
        assert n == 0 or cut[tf].end.max() <= when
    assert cut["M1"].t.max() < when
    D.BARS.clear(); D.BARS.update(cut)
    assert PL.BARS is D.BARS and PL.R21.BARS is D.BARS
    D.M1 = cut["M1"]; D.M1T = cut["M1"].t.values
    fs = PL.files_of(out, variant, lad, idx)
    D.CHECKS.append(dict(variant=variant, ladder=lad, number=BASE + number, decision_utc=r.time))
    head = f"{BASE + number}番 {D.side_words(r)[0]}"
    for kind, f in zip(("big", "mid", "entry"), fs):
        err = ""
        try:
            if kind == "big": PL.R21.big_picture(head, lad, r, f)
            elif kind == "mid": PL.R21.middle_picture(head, lad, r, f)
            else: PL.entry_picture(head, lad, PL.DRAW_V[variant], r, f)
        except Exception as e:
            err = repr(e)[:90]
        same = (not err) and f.read_bytes() == (PL.PNG / f.name).read_bytes()
        rows.append(dict(picture=f.name, decision_utc=r.time, last_minute_kept=str(cut["M1"].t.max()), candles=drawn_last.get("n"),
                         last_candle_start_utc=str(drawn_last.get("t")), bar_after_decision=not (drawn_last["t"] < when),
                         same_bytes=same, error=err))
o = pd.DataFrame(rows)
o.to_csv(SCR / f"mypic_{variant}.csv", index=False)
print(variant, len(o), "same", int(o.same_bytes.sum()), "after", int(o.bar_after_decision.sum()), "sec", round(time.time() - t0))
print(o[~o.same_bytes].to_string())
