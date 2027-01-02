import os, sys, time
sys.dont_write_bytecode = True
os.environ["PDCA_OPEN_CONFIRM"] = "1"
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(ROOT/"research_pdca"/"code"/"xpair"), str(ROOT/"research_pdca"/"recog"/"code"), str(ROOT/"src")]
import numpy as np, pandas as pd
import xlib
from xlib import data
import rec
rec.N_PLACEBO = 0
xlib.use_pair("EURUSD")
t=time.time(); m1 = data.load_m1(); print(len(m1), m1.index[0], m1.index[-1], time.time()-t)
from run import h1_frame
t=time.time(); h1 = h1_frame(m1); print(len(h1), time.time()-t)
t=time.time()
r = rec.Recogniser(h1.bo.values, h1.bh.values, h1.bl.values, h1.bc.values, h1.atr.values, pd.DatetimeIndex(h1.day), h1.seg.values, 0); r.run(); print("rec", time.time()-t)
from fx_monitor.market.bars import BarArray
from fx_monitor.structure.waves import WaveParams, compute_waves
import inspect; print(inspect.signature(BarArray)); print(inspect.signature(compute_waves))
T = pd.read_csv(ROOT/"research_pdca/royal/out/trades_royal.csv.gz")
print(T.columns.tolist()); print(T.head(3).T)
print(T.groupby(["rule","pair","period"]).size().unstack())
