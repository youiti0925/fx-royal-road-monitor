"""CONFIRM lock test on the operator's loader (variable NOT set)."""
import os, sys
assert "PDCA_OPEN_CONFIRM" not in os.environ
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1]))
import pandas as pd, numpy as np
import data, sim, methods
m1 = data.load_m1()
print("load_m1 max", m1.index.max(), "rows", len(m1))
assert m1.index.max() < data.LOCK
d, st = data._load(False)
assert d.index.max() < data.LOCK
print("files read:", [f[0] for f in st["files"]])
assert not any("2026" in f[0] for f in st["files"])
mk = sim.Market()
assert pd.Timestamp(mk.ts.max()) < data.LOCK
ctx = methods.Context(mk)
assert ctx.h1.index.max() < data.LOCK and ctx.d1.index.max() <= pd.Timestamp("2025-07-01")
print("d1 last label", ctx.d1.index.max(), "(label = NY date on which the day ends; rows all < lock)")
for name, f in methods.METHODS.items():
    s = f(ctx); print(name, "last signal_close", max(x["signal_close"] for x in s))
# a frame containing locked rows must be refused by Market
fake = m1.iloc[-5:].copy(); fake.index = fake.index + pd.Timedelta(days=30)
try:
    sim.Market(pd.concat([m1.iloc[-100:], fake])); print("FAIL: Market accepted locked rows")
except RuntimeError as e:
    print("Market refuses locked rows:", e)
# other values of the variable do not open
for v in ("0", "true", "yes", ""):
    os.environ["PDCA_OPEN_CONFIRM"] = v
    assert data.confirm_open() is False
del os.environ["PDCA_OPEN_CONFIRM"]
print("LOCK OK")
