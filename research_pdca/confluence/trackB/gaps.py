"""data-hole check: calendar weekdays with no M1 bar, per pair (counts only)."""
import numpy as np, tb
data = tb.load_all(); cal = tb.calendar(data)
for p, d in data.items():
    miss = cal[~np.isin(cal, np.unique(d['tl'] // 1440))]
    days = [str(x) for x in tb.dates(miss)]
    print(p, len(days), 'weekdays without data:', ' '.join(days))
