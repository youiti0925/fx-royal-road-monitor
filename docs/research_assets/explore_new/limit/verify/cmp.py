import sys; sys.dont_write_bytecode=True
from v import *
df=load(); d=prep(df)
g=d["daytab"]; print(g[g.n<12])
# previous-day bars count around differences
